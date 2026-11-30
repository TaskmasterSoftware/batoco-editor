import { loadCatalog, loadLibrary, loadLibraryFile, convertProgram, downloadBase64, downloadText } from "./api.js";
import { createLanguage } from "./language.js";
import { getReferenceDocument } from "./reference-documents.js";
import { decodeBuildBytes, findRunAdapter } from "./emulator-adapters.js";
import { createRomPicker } from "./roms.js";
import { firmwareProfiles } from "./firmware-profiles.js";
import { createIssueReporter } from "./issue-report.js";
import { createSyntaxChecker } from "./syntax-checker.js";
import { createElectronAudio } from "./electron-audio.js";
import { inspectBbcMasterDfsDisk } from "./bbc-master-loader.js";

const $ = selector => document.querySelector(selector);
const source = $("#source");
const codeArea = $("#codeArea");
const codeStage = $(".code-stage");
const highlightLayer = $("#highlightLayer");
const completionList = $("#completionList");
const completionEnabled = $("#completionEnabled");
const lineGutter = $("#lineGutter");
const machineSelect = $("#machineSelect");
const formatSelect = $("#formatSelect");
const filenameInput = $("#filename");
const convertButton = $("#convertButton");
const runButton = $("#runButton");
const romPicker = createRomPicker();
const diagnostics = $("#diagnostics");
const outputTitle = $("#outputTitle");
const outputIndicator = $("#outputIndicator");
const editorLoading = $("#editorLoading");
const fileInput = $("#fileInput");
const libraryDialog = $("#libraryDialog");
const librarySelect = $("#librarySelect");
const libraryImport = $("#libraryImport");
let libraryLoading = false;
const wrapSelectionButton = $("#wrapSelectionButton");
const wrapDialog = $("#wrapDialog");
const wrapMachineOptions = $("#wrapMachineOptions");
const wrapApplyButton = $("#wrapApply");
const emulatorDialog = $("#emulatorDialog");
const emulatorHost = $("#emulatorHost");
const electronCassetteStatus = $("#electronCassetteStatus");
const masterDfsDialog = $("#masterDfsDialog");
const masterDfsProgram = $("#masterDfsProgram");
const STORAGE_KEY = `batoco-editor-draft-v1:${location.pathname.replace(/[^/]*$/, "")}`;
const MAX_SOURCE_BYTES = 65536;
const MAX_UEF_BYTES = 64 * 1024 * 1024;
const MAX_DFS_BYTES = 400 * 1024;

let catalog = null;
let machine = null;
let language = createLanguage(null);
let dirty = false;
let baseline = "";
let isBusy = false;
let toastTimer = 0;
let referenceMode = "keywords";
let draftStored = false;
let completionState = null;
let completionDismissed = false;
let syntaxErrorLines = new Set();
const syntaxChecker = createSyntaxChecker({
  getState: () => ({
    catalog, machine, source: source.value, isBusy,
    labels: $("#labelsToggle").checked,
    commodoreSwapCase: $("#commodoreCaseToggle").checked
  }),
  onHighlights: lines => { syntaxErrorLines = lines; syncEditor(); },
  onSelectLine: line => {
    const lines = source.value.split("\n");
    const start = lines.slice(0, line - 1).reduce((length, text) => length + text.length + 1, 0);
    source.focus();
    source.setSelectionRange(start, start + (lines[line - 1]?.length || 0));
    source.scrollTop = Math.max(0, (line - 3) * 24);
    syncEditor();
  }
});
let selectedRomBytes = null;
const firmwareByRole = new Map();
let pendingMasterDisk = null;
createIssueReporter({
  getContext: () => {
    const profiles = firmwareProfiles[machine?.id] || [];
    return {
      version: catalog?.version || "unknown",
      machineId: machine?.id || "unknown",
      machineName: machine?.name || "unknown",
      formatId: selectedFormat() || "unknown",
      formatName: formatSelect.selectedOptions[0]?.textContent || "unknown",
      runAvailable: Boolean(selectedRunAdapter()),
      firmwareRoles: profiles.map(profile => ({
        title: profile.title,
        selected: firmwareByRole.has(profile.role)
      }))
    };
  }
});
let emulatorAbort = null;
let emulatorInstance = null;
let electronCassetteMetrics = null;
let pendingWrapRange = null;

function selectedFormat() {
  return formatSelect.value;
}

function selectedRunAdapter() {
  return findRunAdapter(machine, selectedFormat());
}

function cpc464Ddi1Required() {
  return machine?.id === "CPC464" && selectedFormat() === "dsk";
}

function updateBuildControls() {
  convertButton.disabled = !machine || !machine.formats?.length || isBusy;
  const ddi1Required = cpc464Ddi1Required();
  const ddi1Selected = $("#cpcDdi1Toggle").checked;
  runButton.disabled = !selectedRunAdapter() || (ddi1Required && !ddi1Selected) || isBusy;
  const canLoadMasterUef = machine?.id === "BBCMASTER" && !!findRunAdapter(machine, "bbc");
  $("#runUefButton").hidden = !canLoadMasterUef;
  $("#runUefButton").disabled = !canLoadMasterUef || isBusy;
  $("#runDfsButton").hidden = !canLoadMasterUef;
  $("#runDfsButton").disabled = !canLoadMasterUef || isBusy;
  const adapter = selectedRunAdapter();
  $("#runRequirement").textContent = ddi1Required && !ddi1Selected
    ? "CPC464 DSK Run is disabled until you fit the optional DDI-1. Its AMSDOS ROM is required."
    : adapter
    ? `${adapter.title}: ${adapter.firmware.map(item => `${item.title} (${item.bytes / 1024} KiB)`).join(", ")} required.`
    : `${machine?.runCoverage?.reason || "Run is not available for this computer and output format."} Build & download remains available.`;
  const profiles = adapter?.firmware || firmwareProfiles[machine?.id] || [];
  $("#selectedRomStatus").textContent = profiles.map(item =>
    `${item.title}: ${firmwareByRole.get(item.role)?.filename || "not selected"}`).join(" · ") || "Firmware management is not yet available for this computer.";
}

function currentMachine() {
  return catalog?.machines.find(item => item.id === machineSelect.value) || null;
}

function safeFilename(name) {
  const clean = name.trim().replace(/[\\/:*?"<>|]/g, "_");
  return clean || "untitled.bas";
}

function sourceFilename() {
  let name = safeFilename(filenameInput.value);
  if (!/\.[a-z0-9]{1,8}$/i.test(name)) name += ".bas";
  return name;
}

function setDirty(value) {
  dirty = value;
  $("#dirtyMark").classList.toggle("visible", value);
  $("#dirtyMark").setAttribute("aria-label", value ? "Unsaved changes" : "No unsaved changes");
  $("#draftStatus").textContent = value
    ? (draftStored ? "Browser draft · source not downloaded" : "Unsaved source · download a copy")
    : "Source unchanged · download to keep a copy";
}

function bytesLength(value) {
  return new TextEncoder().encode(value).length;
}

function updateStatus() {
  const text = source.value;
  const cursor = source.selectionStart;
  const before = text.slice(0, cursor);
  const line = before.split("\n").length;
  const column = before.length - before.lastIndexOf("\n");
  const count = text.split("\n").length;
  $("#lineCount").textContent = String(count).padStart(2, "0");
  $("#cursorStatus").textContent = `Ln ${line}, Col ${column}`;
  $("#charStatus").textContent = `${text.length.toLocaleString()} chars`;
  $("#byteStatus").textContent = `${bytesLength(text).toLocaleString()} / ${(catalog?.maxSourceBytes || MAX_SOURCE_BYTES).toLocaleString()} bytes`;
  $("#statusMachine").textContent = machine ? `${machine.family} / ${machine.name}` : "Catalog unavailable";
  $("#machineContext").textContent = machine ? machine.name : "Catalog unavailable";
  wrapSelectionButton.disabled = source.disabled || source.selectionStart === source.selectionEnd;
}

function syncEditor() {
  const text = source.value;
  highlightLayer.innerHTML = language.highlight(text, syntaxErrorLines);
  const lines = text.split("\n").length;
  lineGutter.innerHTML = Array.from({ length: lines }, (_, index) => `<span>${index + 1}</span>`).join("");
  highlightLayer.style.width = `${source.scrollWidth}px`;
  highlightLayer.style.transform = `translate(${-source.scrollLeft}px, ${-source.scrollTop}px)`;
  lineGutter.scrollTop = source.scrollTop;
  updateStatus();
}

function hideCompletions() {
  completionState = null;
  completionList.hidden = true;
  completionList.replaceChildren();
  source.removeAttribute("aria-activedescendant");
}

function positionCompletions(from) {
  const before = source.value.slice(0, from);
  const line = before.split("\n").length - 1;
  const column = before.length - before.lastIndexOf("\n") - 1;
  const style = getComputedStyle(source);
  const canvas = positionCompletions.canvas || (positionCompletions.canvas = document.createElement("canvas"));
  const context = canvas.getContext("2d");
  context.font = style.font;
  const characterWidth = context.measureText("M").width;
  const left = Number.parseFloat(style.paddingLeft) + column * characterWidth - source.scrollLeft;
  const top = Number.parseFloat(style.paddingTop) + (line + 1) * Number.parseFloat(style.lineHeight) - source.scrollTop;
  const maxLeft = Math.max(8, codeStage.clientWidth - completionList.offsetWidth - 8);
  completionList.style.left = `${Math.max(8, Math.min(left, maxLeft))}px`;
  completionList.style.top = `${Math.max(8, Math.min(top, codeStage.clientHeight - completionList.offsetHeight - 8))}px`;
}

function setCompletionSelection(index) {
  if (!completionState) return;
  const count = completionState.items.length;
  completionState.activeIndex = (index + count) % count;
  [...completionList.children].forEach((item, itemIndex) => {
    item.setAttribute("aria-selected", String(itemIndex === completionState.activeIndex));
  });
  const active = completionList.children[completionState.activeIndex];
  if (active) {
    source.setAttribute("aria-activedescendant", active.id);
    active.scrollIntoView({ block: "nearest" });
  }
}

function refreshCompletions({ explicit = false } = {}) {
  if (!completionEnabled.checked || document.activeElement !== source
      || source.selectionStart !== source.selectionEnd || completionDismissed) {
    hideCompletions();
    return;
  }
  const result = language.complete(source.value, source.selectionStart, { explicit });
  if (!result) {
    hideCompletions();
    return;
  }
  completionState = { ...result, activeIndex: 0 };
  completionList.replaceChildren(...result.items.map((word, index) => {
    const option = document.createElement("button");
    option.type = "button";
    option.id = `completion-option-${index}`;
    option.className = "completion-option";
    option.setAttribute("role", "option");
    option.setAttribute("aria-selected", String(index === 0));
    option.textContent = word;
    option.addEventListener("mousedown", event => event.preventDefault());
    option.addEventListener("click", () => acceptCompletion(index));
    return option;
  }));
  completionList.hidden = false;
  setCompletionSelection(0);
  positionCompletions(result.from);
}

function acceptCompletion(index = completionState?.activeIndex ?? 0) {
  if (!completionState) return;
  const { from, to, items } = completionState;
  const value = items[index];
  if (!value) return;
  source.focus();
  source.setSelectionRange(from, to);
  const inserted = document.execCommand("insertText", false, value);
  if (!inserted) {
    source.setRangeText(value, from, to, "end");
    source.dispatchEvent(new Event("input", { bubbles: true }));
  }
  source.setSelectionRange(from + value.length, from + value.length);
  completionDismissed = false;
  hideCompletions();
}

function storeDraft() {
  if (!machine) return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      machine: machine.id,
      filename: filenameInput.value,
      source: source.value,
      format: formatSelect.value,
      tapeName: $("#tapeName").value,
      diskName: $("#diskName").value,
      commodoreSwapCase: $("#commodoreCaseToggle").checked,
      labels: $("#labelsToggle").checked,
      updated: new Date().toISOString()
    }));
    draftStored = true;
    if (dirty) $("#draftStatus").textContent = "Browser draft · source not downloaded";
  } catch {
    draftStored = false;
    $("#draftStatus").textContent = "Browser storage unavailable · download to keep a copy";
    showToast("Browser storage is unavailable; edits remain in this tab.");
  }
}

function setSource(value, options = {}) {
  source.value = value;
  baseline = options.baseline ?? value;
  setDirty(Boolean(options.dirty));
  syncEditor();
  storeDraft();
  syntaxChecker.schedule();
}

function hasUnsavedChanges() {
  return dirty || source.value !== baseline;
}

function confirmReplace(action) {
  if (!hasUnsavedChanges()) return true;
  return window.confirm(`Replace the current source with ${action}? Your downloaded files are unaffected.`);
}

function showToast(message) {
  const region = $("#toastRegion");
  region.replaceChildren();
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.textContent = message;
  region.append(toast);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.remove(), 3400);
}

function selectedLineRange(text, selectionStart, selectionEnd) {
  if (selectionStart === selectionEnd) return null;
  const start = text.lastIndexOf("\n", selectionStart - 1) + 1;
  let end;
  if (selectionEnd > 0 && text[selectionEnd - 1] === "\n") {
    end = selectionEnd;
  } else {
    const nextLine = text.indexOf("\n", selectionEnd);
    end = nextLine === -1 ? text.length : nextLine + 1;
  }
  const selectedText = text.slice(start, end);
  const lineCount = selectedText.split("\n").length - Number(selectedText.endsWith("\n"));
  return {
    start,
    end,
    selectedText,
    firstLine: text.slice(0, start).split("\n").length,
    lineCount
  };
}

function machineDirectiveSelectionError(text, start, end) {
  const directivePattern = /^\s*#!(machine|machine-not|machine-sub-type|machine-not-sub-type|end-machine):/i;
  let insideBlock = false;
  let lineStart = 0;
  for (const line of text.split("\n")) {
    const match = line.match(directivePattern);
    if (match) {
      const kind = match[1].toLowerCase();
      if (lineStart >= start && lineStart < end) {
        return "The selection includes an existing machine directive. Select BASIC lines inside or outside the block instead.";
      }
      if (lineStart < start) {
        if (kind === "end-machine") {
          if (!insideBlock) return "An earlier #!end-machine: has no matching machine block.";
          insideBlock = false;
        } else {
          if (insideBlock) return "An earlier machine block is nested. BATOCO blocks cannot be nested.";
          insideBlock = true;
        }
      }
    }
    lineStart += line.length + 1;
    if (lineStart >= end) break;
  }
  if (insideBlock) return "The selection is already inside a machine block. BATOCO blocks cannot be nested.";
  return null;
}

function openMachineWrapDialog() {
  if (!catalog || source.selectionStart === source.selectionEnd) {
    showToast("Select one or more BASIC lines first.");
    return;
  }
  const range = selectedLineRange(source.value, source.selectionStart, source.selectionEnd);
  if (!range || !range.selectedText.trim()) {
    showToast("Select at least one non-empty BASIC line.");
    return;
  }
  const conditionalError = machineDirectiveSelectionError(source.value, range.start, range.end);
  if (conditionalError) {
    showToast(conditionalError);
    return;
  }
  pendingWrapRange = range;
  const lastLine = range.firstLine + range.lineCount - 1;
  const expanded = range.start !== source.selectionStart || range.end !== source.selectionEnd;
  $("#wrapLineSummary").textContent = expanded
    ? `Lines ${range.firstLine}–${lastLine} will be wrapped. The selection expands to whole lines so the directives stay on their own lines.`
    : `Lines ${range.firstLine}–${lastLine} will be wrapped.`;

  wrapMachineOptions.replaceChildren(...catalog.machines.map((item, index) => {
    const label = document.createElement("label");
    label.className = "wrap-machine-option";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.name = "wrapMachine";
    checkbox.value = item.id;
    checkbox.checked = item.id === machine?.id;
    checkbox.id = `wrap-machine-${index}`;
    const name = document.createElement("span");
    name.textContent = `${item.name} · ${item.id}`;
    label.htmlFor = checkbox.id;
    label.append(checkbox, name);
    return label;
  }));
  updateWrapApplyButton();
  wrapDialog.showModal();
}

function updateWrapApplyButton() {
  wrapApplyButton.disabled = !wrapMachineOptions.querySelector("input:checked");
}

function applyMachineWrap() {
  const range = pendingWrapRange;
  const machineIds = [...wrapMachineOptions.querySelectorAll("input:checked")].map(input => input.value);
  if (!range || !machineIds.length) return;
  if (source.value.slice(range.start, range.end) !== range.selectedText) {
    showToast("The source changed. Select the lines again before wrapping them.");
    pendingWrapRange = null;
    wrapDialog.close();
    return;
  }

  const suffix = source.value.slice(range.end);
  const wrappedText = `#!machine:${machineIds.join(",")}\n${range.selectedText}`
    + `${range.selectedText.endsWith("\n") ? "" : "\n"}#!end-machine:${suffix ? "\n" : ""}`;
  const updatedSource = source.value.slice(0, range.start) + wrappedText + suffix;
  if (bytesLength(updatedSource) > (catalog.maxSourceBytes || MAX_SOURCE_BYTES)) {
    showToast("The machine directives would exceed the editor's source-size limit.");
    return;
  }
  const cursor = range.start + wrappedText.length;
  pendingWrapRange = null;
  wrapDialog.close();
  source.focus();
  source.setSelectionRange(range.start, range.end);
  const inserted = document.execCommand("insertText", false, wrappedText);
  if (!inserted) {
    source.setRangeText(wrappedText, range.start, range.end, "end");
    source.dispatchEvent(new Event("input", { bubbles: true }));
  }
  source.setSelectionRange(cursor, cursor);
  completionDismissed = false;
  hideCompletions();
  updateStatus();
  showToast(`Wrapped lines for ${machineIds.length} ${machineIds.length === 1 ? "machine" : "machines"}.`);
}

function resetOutput() {
  outputTitle.textContent = "Ready when you are";
  outputIndicator.className = "output-indicator";
  diagnostics.innerHTML = '<div class="empty-output"><span class="output-mark">›_</span><span>Build messages will appear here.</span></div>';
}

function renderDiagnostics(items, title, state, summary) {
  outputTitle.textContent = title;
  outputIndicator.className = `output-indicator ${state}`;
  diagnostics.replaceChildren();
  if (summary) {
    const summaryLine = document.createElement("div");
    summaryLine.className = "build-summary";
    const name = document.createElement("span");
    name.textContent = summary.name;
    const detail = document.createElement("span");
    detail.textContent = summary.detail;
    summaryLine.append(name, detail);
    diagnostics.append(summaryLine);
  }
  const list = document.createElement("div");
  list.className = "diagnostic-list";
  const messages = Array.isArray(items) ? items : [];
  messages.forEach(item => {
    const row = document.createElement("div");
    const level = ["error", "warning", "info"].includes(item.level) ? item.level : "info";
    row.className = `diagnostic ${level}`;
    const label = document.createElement("span");
    label.className = "diag-level";
    label.textContent = level;
    const message = document.createElement("span");
    message.className = "diag-message";
    message.textContent = String(item.message || "");
    row.append(label, message);
    list.append(row);
  });
  if (!messages.length) {
    const row = document.createElement("div");
    row.className = "diagnostic info";
    row.textContent = state === "success" ? "No diagnostics." : "The server did not return diagnostic details.";
    list.append(row);
  }
  diagnostics.append(list);
}

function drawReference() {
  const items = referenceMode === "keywords" ? language.keywords : language.directives;
  $("#keywordCount").textContent = String(language.keywords.length);
  $("#directiveCount").textContent = String(language.directives.length);
  const container = $("#referenceList");
  container.replaceChildren();
  if (!machine) {
    const empty = document.createElement("span");
    empty.className = "reference-empty";
    empty.textContent = "Machine vocabulary is unavailable.";
    container.append(empty);
    return;
  }
  if (!items.length) {
    const empty = document.createElement("span");
    empty.className = "reference-empty";
    empty.textContent = `No ${referenceMode} are listed for this machine.`;
    container.append(empty);
    return;
  }
  items.forEach(value => {
    const chip = document.createElement("span");
    chip.className = `reference-chip${referenceMode === "directives" ? " directive" : ""}`;
    chip.textContent = value;
    container.append(chip);
  });
}

function selectReference(mode) {
  referenceMode = mode;
  $("#keywordsTab").classList.toggle("active", mode === "keywords");
  $("#directivesTab").classList.toggle("active", mode === "directives");
  $("#keywordsTab").setAttribute("aria-selected", String(mode === "keywords"));
  $("#directivesTab").setAttribute("aria-selected", String(mode === "directives"));
  drawReference();
}

function renderMachineDocument(container) {
  const documentData = getReferenceDocument(machine?.id, machine);
  container.replaceChildren();
  if (!documentData) {
    const empty = document.createElement("p");
    empty.className = "reference-empty";
    empty.textContent = machine ? "No editor notes are available for this computer." : "Select a computer to view its notes.";
    container.append(empty);
    return documentData;
  }
  documentData.sections.forEach(section => {
    const article = document.createElement("section");
    article.className = "machine-note-section";
    const heading = document.createElement("h3");
    heading.textContent = section.heading;
    article.append(heading);
    section.paragraphs.forEach(text => {
      const paragraph = document.createElement("p");
      paragraph.textContent = text;
      article.append(paragraph);
    });
    container.append(article);
  });
  if (documentData.example) {
    const section = document.createElement("section");
    section.className = "machine-note-section machine-note-example";
    const heading = document.createElement("h3");
    heading.textContent = "Try this example";
    const code = document.createElement("pre");
    code.className = "machine-example-code";
    code.textContent = documentData.example.source;
    const instructions = document.createElement("p");
    instructions.textContent = documentData.example.instructions;
    section.append(heading, code, instructions);
    container.append(section);
  }
  if (documentData.manual) {
    const manual = documentData.manual;
    const section = document.createElement("section");
    section.className = "machine-note-section machine-manual-links";
    const heading = document.createElement("h3");
    heading.textContent = "Redistribution-cleared manual";
    const paragraph = document.createElement("p");
    paragraph.textContent = manual.rights;
    const manualLink = document.createElement("a");
    manualLink.href = manual.href;
    manualLink.target = "_blank";
    manualLink.rel = "noopener noreferrer";
    manualLink.textContent = manual.label;
    const sourceLink = document.createElement("a");
    sourceLink.href = manual.source;
    sourceLink.target = "_blank";
    sourceLink.rel = "noopener noreferrer";
    sourceLink.textContent = "View source and permission notice";
    section.append(heading, paragraph, manualLink, sourceLink);
    container.append(section);
  }
  return documentData;
}

function updateMachineReference() {
  const paneTitle = $("#machineReferenceTitle");
  const paneSummary = $("#machineReferenceSummary");
  const paneContent = $("#machineReferenceContent");
  const helpTitle = $("#helpMachineName");
  const helpContent = $("#helpDialogContent");
  const paneDoc = renderMachineDocument(paneContent);
  const helpDoc = renderMachineDocument(helpContent);
  paneTitle.textContent = paneDoc?.title || "Machine notes";
  paneSummary.textContent = paneDoc?.summary || "Notes are unavailable for the selected computer.";
  helpTitle.textContent = machine?.name || "the selected computer";
  $("#helpDialogTitle").textContent = helpDoc?.title || "Machine reference";
}

function setMachineReferenceVisible(visible) {
  const toggle = $("#machineReferenceToggle");
  const pane = $("#machineReferencePane");
  pane.hidden = !visible;
  $(".source-workspace").classList.toggle("with-machine-reference", visible);
  toggle.setAttribute("aria-expanded", String(visible));
  toggle.textContent = visible ? "Hide machine notes" : "Show machine notes";
}

function fillFormats(selected) {
  const formats = machine?.formats || [];
  formatSelect.replaceChildren();
  formats.forEach(format => {
    const option = document.createElement("option");
    option.value = format.id;
    option.textContent = format.name;
    formatSelect.append(option);
  });
  if (selected && formats.some(item => item.id === selected)) formatSelect.value = selected;
  formatSelect.disabled = !formats.length;
  updateMachineOptions();
}

function updateMachineOptions() {
  const isCommodore = machine?.family === "Commodore";
  const isD64 = machine?.id === "C64" && selectedFormat() === "d64";
  $("#cpcDdi1Group").hidden = !cpc464Ddi1Required();
  $("#commodoreCaseGroup").hidden = !isCommodore;
  $("#diskNameGroup").hidden = !isD64;
  $("#tapeNameGroup").hidden = (isCommodore && !isD64) || machine?.family === "Amstrad";
  $("#tapeNameLabel").textContent = isD64 ? "D64 program name" : "Tape name";
  $("#tapeName").maxLength = isD64 ? 16 : ({
    ACORNATOM: 13, ORIC1: 17, ATMOS: 17,
    ATARIBASICA: 255, ATARIBASICB: 255, ATARIBASICC: 255, ATARI400: 255,
    ATARI800: 255, ATARI600XL: 255, ATARI800XLB: 255, ATARI800XLC: 255,
    ATARI65XE: 255, ATARI130XE: 255, ATARI800XE: 255, ATARIXEGS: 255
  }[machine?.id] || 10);
}

function updateMachineUI() {
  machine = currentMachine();
  language = createLanguage(machine);
  $("#machineDescription").textContent = machine?.description || (machine ? "BASIC machine definition from the local catalog." : "No active machine.");
  const warning = $("#machineWarning");
  warning.hidden = !machine?.warning;
  if (machine?.warning) $("#warningText").textContent = machine.warning;
  fillFormats();
  $("#languageLabel").textContent = machine?.name || "BASIC";
  drawReference();
  updateMachineReference();
  syncEditor();
  updateBuildControls();
  updateStatus();
}

async function initialize() {
  try {
    catalog = await loadCatalog();
    $("#versionTag").textContent = `CATALOG ${catalog.version || "—"}`;
    machineSelect.replaceChildren();
    catalog.machines.forEach(item => {
      const option = document.createElement("option");
      option.value = item.id;
      option.textContent = item.name;
      machineSelect.append(option);
    });
    machineSelect.disabled = false;
    const saved = readDraft();
    const first = catalog.machines.find(item => item.id === saved?.machine) || catalog.machines[0];
    machineSelect.value = first.id;
    machine = first;
    language = createLanguage(first);
    fillFormats(saved?.machine === first.id ? saved.format : null);
    source.disabled = false;
    filenameInput.value = saved?.machine === first.id && saved.filename ? saved.filename : "untitled.bas";
    if (saved?.machine === first.id) {
      $("#tapeName").value = typeof saved.tapeName === "string" ? saved.tapeName : "PROGRAM";
      $("#diskName").value = typeof saved.diskName === "string" ? saved.diskName : "";
      $("#commodoreCaseToggle").checked = Boolean(saved.commodoreSwapCase);
      $("#labelsToggle").checked = Boolean(saved.labels);
    }
    const initial = saved?.machine === first.id && typeof saved.source === "string" ? saved.source : first.sample || "";
    source.value = initial;
    baseline = saved?.machine === first.id ? initial : first.sample || "";
    const changed = saved?.machine === first.id && initial !== (first.sample || "");
    setDirty(Boolean(changed));
    $("#draftStatus").innerHTML = changed
      ? '<span class="status-led" style="background:#d39a47"></span>Restored local browser draft'
      : '<span class="status-led"></span>Sample loaded from catalog';
    $("#editorLoading").classList.remove("active");
    $("#languageLabel").textContent = first.name;
    updateMachineUI();
    if (saved?.machine === first.id) fillFormats(saved.format);
    updateBuildControls();
    drawReference();
    syncEditor();
    $("#machineSelect").value = first.id;
    $("#statusMachine").textContent = `${first.family} / ${first.name}`;
    storeDraft();
    syntaxChecker.schedule(0);
    if (saved?.machine === first.id && changed) showToast("Your local draft was restored.");
  } catch (error) {
    $("#editorLoading").classList.remove("active");
    source.disabled = false;
    machineSelect.disabled = true;
    machineSelect.replaceChildren(new Option("Catalog unavailable", ""));
    formatSelect.disabled = true;
    updateBuildControls();
    $("#machineContext").textContent = "Catalog unavailable";
    $("#statusMachine").textContent = "Catalog unavailable";
    $("#machineDescription").textContent = "Could not load the local machine catalog.";
    $("#draftStatus").textContent = "Catalog connection failed";
    $("#versionTag").textContent = "OFFLINE ERROR";
    renderDiagnostics([{ level: "error", message: `${error.message} Make sure api.php is available from this folder, then reload.` }], "Catalog unavailable", "error");
    drawReference();
  }
}

function readDraft() {
  try {
    const draft = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    return draft && typeof draft === "object" ? draft : null;
  } catch {
    return null;
  }
}

function buildRequest() {
  if (!catalog || !machine || isBusy) return null;
  if (!source.value.trim()) {
    renderDiagnostics([{ level: "error", message: "Add a BASIC program before building." }], "Nothing to build", "error");
    return null;
  }
  const size = bytesLength(source.value);
  const limit = catalog.maxSourceBytes || MAX_SOURCE_BYTES;
  if (size > limit) {
    renderDiagnostics([{ level: "error", message: `Source is ${size.toLocaleString()} bytes; the catalog limit is ${limit.toLocaleString()} bytes.` }], "Source is too large", "error");
    return null;
  }
  const isCommodore = machine.family === "Commodore";
  const isD64 = machine.id === "C64" && selectedFormat() === "d64";
  return {
    catalog,
    source: source.value,
    machine: machine.id,
    format: selectedFormat(),
    filename: sourceFilename(),
    tapeName: (isCommodore && !isD64) || machine.family === "Amstrad" ? "" : $("#tapeName").value.trim(),
    diskName: isD64 ? $("#diskName").value.trim() : "",
    commodoreSwapCase: isCommodore && $("#commodoreCaseToggle").checked,
    labels: $("#labelsToggle").checked
  };
}

function beginBuild(label) {
  syntaxChecker.cancel();
  isBusy = true;
  updateBuildControls();
  convertButton.classList.add("busy");
  runButton.classList.add("busy");
  $(".build-label").textContent = label;
  $(".run-label").textContent = label;
  outputTitle.textContent = "Building locally";
  outputIndicator.className = "output-indicator busy";
  diagnostics.innerHTML = '<div class="empty-output"><span class="output-mark">›_</span><span>Waiting for conversion diagnostics…</span></div>';
}

function endBuild() {
  isBusy = false;
  updateBuildControls();
  convertButton.classList.remove("busy");
  runButton.classList.remove("busy");
  $(".build-label").textContent = "Build & download";
  $(".run-label").textContent = "Run in emulator";
  syntaxChecker.schedule(0);
}

async function launchAdapter(adapter, result, programBytes, audio = null, launchOptions = {}) {
  disposeEmulator();
  emulatorAbort = new AbortController();
  const isElectron = adapter.model === "electron-os-basic2";
  electronCassetteMetrics = null;
  electronCassetteStatus.hidden = !isElectron;
  if (isElectron) {
    electronCassetteStatus.textContent = "Cassette mounted. Waiting for the Electron OS to start playback.";
  }
  emulatorHost.textContent = "Starting local emulator…";
  $("#emulatorTitle").textContent = `${adapter.title} emulator`;
  $("#emulatorInstructions").textContent = adapter.instructions;
  emulatorDialog.showModal();
  const { run, ...adapterOptions } = launchOptions;
  const instance = await (run || adapter.run)({
    host: emulatorHost,
    romBytes: selectedRomBytes,
    firmware: Object.fromEntries(adapter.firmware.map(item => [item.key, firmwareByRole.get(item.role).bytes])),
    signal: emulatorAbort.signal,
    programBytes,
    programFilename: result.filename,
    ddi1: cpc464Ddi1Required() && $("#cpcDdi1Toggle").checked,
    audio,
    onMetrics: isElectron ? metrics => {
      electronCassetteMetrics = metrics;
      electronCassetteStatus.textContent = metrics.tapeStatus ||
        (metrics.tapeFinished
          ? `Cassette playback complete — ${Number(metrics.tapeBytesDelivered || 0).toLocaleString()} bytes delivered. BASIC may still be loading.`
          : metrics.tapeMotorOn
          ? `Cassette playing — ${Number(metrics.tapeBytesDelivered || 0).toLocaleString()} bytes delivered.`
          : metrics.tapeBytesDelivered > 0
          ? `Cassette paused — ${Number(metrics.tapeBytesDelivered).toLocaleString()} bytes delivered.`
          : "Cassette ready — waiting for the Electron OS to start playback.");
    } : undefined,
    onError: error => {
      if (emulatorDialog.open) emulatorDialog.close();
      renderDiagnostics([{ level: "error", message: error.message }], "Run failed", "error");
    },
    ...adapterOptions
  });
  if (!emulatorDialog.open) {
    instance.exit();
    return false;
  }
  emulatorInstance = instance;
  renderDiagnostics(result.diagnostics || [], `${adapter.title} started`, "success", {
    name: result.filename || "Cassette ready",
    detail: `${Number(result.bytes || programBytes.byteLength).toLocaleString()} bytes`
  });
  return true;
}

async function runBuild() {
  const request = buildRequest();
  if (!request) return;
  beginBuild("Building…");
  try {
    const result = await convertProgram(request);
    downloadBase64(result);
    renderDiagnostics(result.diagnostics, "Build complete", "success", {
      name: result.filename || "Download ready",
      detail: `${Number(result.bytes || 0).toLocaleString()} bytes`
    });
    showToast(`${result.filename || "Binary"} downloaded.`);
  } catch (error) {
    renderDiagnostics(error.diagnostics?.length ? error.diagnostics : [{ level: "error", message: error.message }], "Build failed", "error");
  } finally {
    endBuild();
  }
}

async function runProgram() {
  const adapter = selectedRunAdapter();
  if (!adapter || isBusy || (cpc464Ddi1Required() && !$("#cpcDdi1Toggle").checked)) return;
  if (!adapter.firmware.every(item => firmwareByRole.has(item.role))) {
    await chooseSavedRom(true);
    return;
  }
  const request = buildRequest();
  if (!request) return;
  const electronAudio = adapter.model === "electron-os-basic2" ? createElectronAudio() : null;
  let audioTransferred = false;
  beginBuild("Building and starting…");
  try {
    const result = await convertProgram(request);
    const programBytes = adapter.decodeProgram ? adapter.decodeProgram(result) : decodeBuildBytes(result);
    audioTransferred = await launchAdapter(adapter, result, programBytes, electronAudio) && !!electronAudio;
  } catch (error) {
    if (error.name === "AbortError") return;
    if (emulatorDialog.open) emulatorDialog.close();
    renderDiagnostics(error.diagnostics?.length ? error.diagnostics : [{ level: "error", message: error.message }], "Run failed", "error");
  } finally {
    if (electronAudio && !audioTransferred) electronAudio.close();
    endBuild();
  }
}

async function selectMissingFirmware(adapter) {
  for (let index = 0; index < adapter.firmware.length; index++) {
    const profile = adapter.firmware[index];
    if (firmwareByRole.has(profile.role)) continue;
    const selected = await romPicker.choose(catalog.csrfToken, {
      ...profile, firmwareStep: index + 1, firmwareTotal: adapter.firmware.length
    });
    if (!selected) return false;
    firmwareByRole.set(profile.role, selected);
    updateBuildControls();
  }
  return true;
}

async function runMasterUef(file) {
  const adapter = machine?.id === "BBCMASTER" ? findRunAdapter(machine, "bbc") : null;
  if (!adapter || isBusy) return;
  try {
    if (!file.name.toLowerCase().endsWith(".uef")) {
      throw new Error("Choose a BBC Master UEF cassette image.");
    }
    if (!file.size || file.size > MAX_UEF_BYTES) {
      throw new Error("The UEF cassette must be between 1 byte and 64 MiB.");
    }
    const tapeBytes = new Uint8Array(await file.arrayBuffer());
    if (!adapter.firmware.every(item => firmwareByRole.has(item.role))) {
      const selected = await selectMissingFirmware(adapter);
      if (!selected) return;
    }
    beginBuild("Loading cassette…");
    await launchAdapter(adapter, {
      filename: file.name,
      bytes: tapeBytes.byteLength,
      diagnostics: []
    }, tapeBytes);
  } catch (error) {
    if (error.name === "AbortError") return;
    if (emulatorDialog.open) emulatorDialog.close();
    renderDiagnostics([{ level: "error", message: error.message }], "UEF Run failed", "error");
  } finally {
    if (isBusy) endBuild();
  }
}

async function chooseMasterDfsDisk(file) {
  const adapter = machine?.id === "BBCMASTER" ? findRunAdapter(machine, "bbc") : null;
  if (!adapter || isBusy) return;
  try {
    const filename = file.name;
    const extension = filename.toLowerCase().split(".").pop();
    if (!["ssd", "dsd"].includes(extension)) {
      throw new Error("Choose a BBC Master DFS .ssd or .dsd disk image.");
    }
    if (!file.size || file.size > MAX_DFS_BYTES) {
      throw new Error("The DFS disk image must be between 1 byte and 400 KiB.");
    }
    const bytes = new Uint8Array(await file.arrayBuffer());
    const catalogue = inspectBbcMasterDfsDisk(bytes, filename);
    if (!adapter.firmware.every(item => firmwareByRole.has(item.role))) {
      const selected = await selectMissingFirmware(adapter);
      if (!selected) return;
    }
    pendingMasterDisk = { bytes, filename, catalogue };
    masterDfsProgram.replaceChildren(...catalogue.files.map(fileEntry => {
      const option = document.createElement("option");
      option.value = fileEntry.path;
      option.textContent = fileEntry.path;
      return option;
    }));
    $("#masterDfsDiskName").textContent = `${filename} · ${catalogue.title}`;
    masterDfsDialog.showModal();
    masterDfsProgram.focus();
  } catch (error) {
    if (error.name === "AbortError") return;
    renderDiagnostics([{ level: "error", message: error.message }], "DFS Run failed", "error");
  }
}

async function runMasterDfsProgram() {
  const adapter = machine?.id === "BBCMASTER" ? findRunAdapter(machine, "bbc") : null;
  const pending = pendingMasterDisk;
  if (!adapter || !pending || isBusy) return;
  const diskProgram = masterDfsProgram.value;
  if (!pending.catalogue.files.some(fileEntry => fileEntry.path === diskProgram)) {
    renderDiagnostics([{ level: "error", message: "Choose a file from the DFS disk catalogue." }], "DFS Run failed", "error");
    return;
  }
  masterDfsDialog.close();
  pendingMasterDisk = null;
  beginBuild("Loading DFS disk…");
  try {
    await launchAdapter(adapter, {
      filename: pending.filename,
      bytes: pending.bytes.byteLength,
      diagnostics: []
    }, pending.bytes, null, {
      run: adapter.runDfs,
      diskProgram
    });
  } catch (error) {
    if (error.name === "AbortError") return;
    if (emulatorDialog.open) emulatorDialog.close();
    renderDiagnostics([{ level: "error", message: error.message }], "DFS Run failed", "error");
  } finally {
    if (isBusy) endBuild();
  }
}

async function chooseSavedRom(runAfterSelection = false) {
  if (!catalog || isBusy) return;
  try {
    const profiles = selectedRunAdapter()?.firmware || firmwareProfiles[machine?.id] || [];
    if (!profiles.length) {
      showToast("Firmware management is not yet available for this computer.");
      return;
    }
    for (let index = 0; index < profiles.length; index++) {
      const profile = profiles[index];
      if (runAfterSelection && firmwareByRole.has(profile.role)) continue;
      const selected = await romPicker.choose(catalog.csrfToken, {
        ...profile, firmwareStep: index + 1, firmwareTotal: profiles.length
      });
      if (!selected) return;
      firmwareByRole.set(profile.role, selected);
      if (profile.role === "spectrum48") selectedRomBytes = selected.bytes;
      updateBuildControls();
    }
    showToast("Saved ROM selected. You can reuse it on later visits.");
    if (runAfterSelection) await runProgram();
  } catch (error) {
    renderDiagnostics([{ level: "error", message: error.message }], "ROM not loaded", "error");
  }
}

function disposeEmulator() {
  if (!electronCassetteStatus.hidden) {
    const metrics = electronCassetteMetrics;
    if (metrics?.tapeFinished) {
      electronCassetteStatus.textContent = metrics.tapeStatus ||
        `Cassette playback complete — ${Number(metrics.tapeBytesDelivered || 0).toLocaleString()} bytes delivered. BASIC may still be loading.`;
    } else if (metrics) {
      electronCassetteStatus.textContent =
        `Cassette playback stopped when the emulator closed — ${Number(metrics.tapeBytesDelivered || 0).toLocaleString()} bytes delivered; playback did not finish.`;
    } else {
      electronCassetteStatus.textContent = "Emulator closed before cassette playback started.";
    }
  }
  emulatorAbort?.abort();
  emulatorAbort = null;
  if (emulatorInstance) {
    emulatorInstance.exit();
    emulatorInstance = null;
  }
  emulatorHost.replaceChildren();
}

function newSource() {
  if (!confirmReplace("a new blank program")) return;
  filenameInput.value = "untitled.bas";
  setSource("", { baseline: "", dirty: false });
  resetOutput();
  source.focus();
}

function openLocalFile(file) {
  if (!file) return;
  if (file.size > (catalog?.maxSourceBytes || MAX_SOURCE_BYTES)) {
    showToast("That source file exceeds the 64 KiB editor limit.");
    fileInput.value = "";
    return;
  }
  if (!confirmReplace(`“${file.name}”`)) {
    fileInput.value = "";
    return;
  }
  const reader = new FileReader();
  reader.addEventListener("load", () => {
    if (typeof reader.result !== "string") {
      showToast("That file could not be read as text.");
      return;
    }
    if (reader.result.includes("\0")) {
      showToast("This appears to be a binary file. Open a BASIC text file instead.");
      return;
    }
    filenameInput.value = file.name;
    const normalized = reader.result.replace(/^\uFEFF/, "").replace(/\r\n?|\n/g, "\n");
    setSource(normalized, { baseline: normalized, dirty: false });
    resetOutput();
    showToast(`Opened ${file.name}.`);
    source.focus();
  });
  reader.addEventListener("error", () => showToast("Could not open that local file."));
  reader.readAsText(file);
  fileInput.value = "";
}

async function showLibrary() {
  libraryDialog.showModal();
  librarySelect.replaceChildren();
  librarySelect.disabled = true;
  libraryImport.disabled = true;
  $("#libraryStatus").textContent = "Loading local library…";
  try {
    const files = await loadLibrary();
    for (const file of files) {
      const option = document.createElement("option");
      option.value = file.filename;
      option.textContent = file.filename;
      librarySelect.append(option);
    }
    librarySelect.disabled = !files.length;
    libraryImport.disabled = !files.length;
    $("#libraryStatus").textContent = files.length
      ? `${files.length} BASIC files available.`
      : "No .bas files found. Add files to the library folder, then reopen this window.";
  } catch (error) {
    $("#libraryStatus").textContent = error.message;
  }
}

async function importLibraryFile() {
  if (libraryLoading || !librarySelect.value) return;
  libraryLoading = true;
  libraryImport.disabled = true;
  librarySelect.disabled = true;
  try {
    const file = await loadLibraryFile(librarySelect.value);
    if (file.source.includes("\0") || bytesLength(file.source) > (catalog?.maxSourceBytes || MAX_SOURCE_BYTES)) {
      throw new Error("That library file is not valid BASIC text within the editor size limit.");
    }
    if (!libraryDialog.open || !confirmReplace(`“${file.filename}” from the library`)) return;
    filenameInput.value = file.filename.split("/").pop();
    const normalized = file.source.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
    setSource(normalized, { baseline: normalized, dirty: false });
    resetOutput();
    libraryDialog.close();
    showToast(`Opened ${file.filename} from the library.`);
    source.focus();
  } catch (error) {
    $("#libraryStatus").textContent = error.message;
  } finally {
    libraryLoading = false;
    libraryImport.disabled = false;
    librarySelect.disabled = false;
  }
}

function saveSource() {
  downloadText(source.value, sourceFilename());
  baseline = source.value;
  setDirty(false);
  showToast(`Source downloaded as ${sourceFilename()}.`);
}

function changeMachine() {
  if (!catalog) return;
  const next = currentMachine();
  if (!next) return;
  machine = next;
  $("#cpcDdi1Toggle").checked = false;
  language = createLanguage(machine);
  fillFormats();
  $("#languageLabel").textContent = machine.name;
  $("#machineDescription").textContent = machine.description || "BASIC machine definition from the local catalog.";
  const warning = $("#machineWarning");
  warning.hidden = !machine.warning;
  if (machine.warning) $("#warningText").textContent = machine.warning;
  drawReference();
  updateMachineReference();
  hideCompletions();
  syncEditor();
  updateBuildControls();
  storeDraft();
  updateStatus();
  resetOutput();
  syntaxChecker.schedule(0);
}

function handleEditorKeydown(event) {
  if ((event.ctrlKey || event.metaKey) && !event.altKey && event.code === "Space") {
    event.preventDefault();
    completionDismissed = false;
    refreshCompletions({ explicit: true });
    return;
  }
  if (completionState) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      setCompletionSelection(completionState.activeIndex + (event.key === "ArrowDown" ? 1 : -1));
      return;
    }
    if (event.key === "Enter") {
      event.preventDefault();
      acceptCompletion();
      return;
    }
    if (event.key === "Escape") {
      event.preventDefault();
      completionDismissed = true;
      hideCompletions();
      return;
    }
  }
  if (event.key === "Tab") {
    event.preventDefault();
    const start = source.selectionStart;
    const end = source.selectionEnd;
    if (!document.execCommand("insertText", false, "  ")) {
      source.setRangeText("  ", start, end, "end");
      source.dispatchEvent(new Event("input", { bubbles: true }));
    }
  }
}

source.addEventListener("input", () => {
  setDirty(source.value !== baseline);
  syncEditor();
  storeDraft();
  completionDismissed = false;
  refreshCompletions();
  syntaxChecker.schedule();
});
source.addEventListener("scroll", syncEditor, { passive: true });
source.addEventListener("click", () => {
  updateStatus();
  completionDismissed = false;
  refreshCompletions();
});
source.addEventListener("keyup", event => {
  updateStatus();
  if (event.key !== "Escape"
      && !(completionState && ["ArrowDown", "ArrowUp"].includes(event.key))
      && !(event.code === "Space" && (event.ctrlKey || event.metaKey))) {
    completionDismissed = false;
    refreshCompletions();
  }
});
source.addEventListener("keydown", handleEditorKeydown);
window.addEventListener("resize", syncEditor);
source.addEventListener("select", () => {
  updateStatus();
  if (source.selectionStart !== source.selectionEnd) hideCompletions();
  else refreshCompletions();
});
completionEnabled.addEventListener("change", () => {
  completionDismissed = false;
  refreshCompletions();
});
completionList.addEventListener("mousedown", event => event.preventDefault());
source.addEventListener("blur", () => setTimeout(hideCompletions, 0));
machineSelect.addEventListener("change", changeMachine);
formatSelect.addEventListener("change", () => {
  updateMachineOptions();
  updateBuildControls();
  const draft = readDraft();
  if (draft) {
    draft.format = selectedFormat();
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(draft)); } catch {}
  }
});
$("#cpcDdi1Toggle").addEventListener("change", updateBuildControls);
filenameInput.addEventListener("input", storeDraft);
$("#tapeName").addEventListener("input", storeDraft);
$("#diskName").addEventListener("input", storeDraft);
$("#commodoreCaseToggle").addEventListener("change", () => { storeDraft(); syntaxChecker.schedule(0); });
$("#labelsToggle").addEventListener("change", () => { storeDraft(); syntaxChecker.schedule(0); });
convertButton.addEventListener("click", runBuild);
runButton.addEventListener("click", runProgram);
$("#runUefButton").addEventListener("click", () => $("#masterUefInput").click());
$("#masterUefInput").addEventListener("change", event => {
  const file = event.currentTarget.files?.[0];
  event.currentTarget.value = "";
  if (file) runMasterUef(file);
});
$("#masterUefInput").addEventListener("cancel", event => {
  event.currentTarget.value = "";
});
$("#runDfsButton").addEventListener("click", () => $("#masterDfsInput").click());
$("#masterDfsInput").addEventListener("change", event => {
  const file = event.currentTarget.files?.[0];
  event.currentTarget.value = "";
  if (file) chooseMasterDfsDisk(file);
});
$("#masterDfsInput").addEventListener("cancel", event => {
  event.currentTarget.value = "";
});
$("#masterDfsRun").addEventListener("click", runMasterDfsProgram);
$("#masterDfsClose").addEventListener("click", () => masterDfsDialog.close());
$("#masterDfsCancel").addEventListener("click", () => masterDfsDialog.close());
masterDfsDialog.addEventListener("close", () => { pendingMasterDisk = null; });
$("#romManageButton").addEventListener("click", () => chooseSavedRom());
$("#emulatorClose").addEventListener("click", () => emulatorDialog.close());
emulatorDialog.addEventListener("close", disposeEmulator);
emulatorDialog.addEventListener("click", event => {
  if (event.target === emulatorDialog) emulatorDialog.close();
});
wrapSelectionButton.addEventListener("click", openMachineWrapDialog);
wrapMachineOptions.addEventListener("change", updateWrapApplyButton);
wrapApplyButton.addEventListener("click", applyMachineWrap);
$("#wrapDialogClose").addEventListener("click", () => wrapDialog.close());
$("#wrapDialogCancel").addEventListener("click", () => wrapDialog.close());
wrapDialog.addEventListener("click", event => {
  if (event.target === wrapDialog) wrapDialog.close();
});
wrapDialog.addEventListener("close", () => {
  if (!pendingWrapRange) return;
  const { start, end } = pendingWrapRange;
  pendingWrapRange = null;
  source.focus();
  source.setSelectionRange(start, end);
  updateStatus();
});
$("#newButton").addEventListener("click", newSource);
$("#openButton").addEventListener("click", () => fileInput.click());
$("#libraryButton").disabled = false;
$("#libraryButton").addEventListener("click", showLibrary);
$("#libraryClose").addEventListener("click", () => libraryDialog.close());
libraryImport.addEventListener("click", importLibraryFile);
fileInput.addEventListener("change", () => openLocalFile(fileInput.files?.[0]));
$("#saveButton").addEventListener("click", saveSource);
$("#keywordsTab").addEventListener("click", () => selectReference("keywords"));
$("#directivesTab").addEventListener("click", () => selectReference("directives"));
$("#machineReferenceToggle").addEventListener("click", () => {
  setMachineReferenceVisible($("#machineReferencePane").hidden);
});
$("#helpToggle").addEventListener("click", () => {
  updateMachineReference();
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = "Emulator coverage for all target computers";
  const list = document.createElement("ul");
  list.id = "runCoverageList";
  for (const item of catalog?.machines || []) {
    const entry = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = `${item.name} — ${item.runCoverage.status === "available" ? "Run available" : `Phase ${item.runCoverage.phase}: ${item.runCoverage.status}`}. `;
    entry.append(title, document.createTextNode(item.runCoverage.reason));
    list.append(entry);
  }
  details.append(summary, list);
  $("#helpDialogContent").append(details);
  $("#helpDialog").showModal();
  $("#helpDialogClose").focus();
});
$("#helpDialogClose").addEventListener("click", () => $("#helpDialog").close());
$("#helpDialogDone").addEventListener("click", () => $("#helpDialog").close());
$("#helpDialog").addEventListener("click", event => {
  if (event.target === $("#helpDialog")) $("#helpDialog").close();
});
$("#helpDialog").addEventListener("close", () => $("#helpToggle").focus());

window.addEventListener("keydown", event => {
  if (!(event.ctrlKey || event.metaKey) || event.altKey) return;
  const key = event.key.toLowerCase();
  if (key === "s") {
    event.preventDefault();
    saveSource();
  } else if (key === "o") {
    event.preventDefault();
    fileInput.click();
  } else if (key === "n") {
    event.preventDefault();
    newSource();
  } else if (key === "enter") {
    event.preventDefault();
    runBuild();
  }
});

initialize();

window.addEventListener("beforeunload", event => {
  if (hasUnsavedChanges()) {
    event.preventDefault();
    event.returnValue = "";
  }
});
