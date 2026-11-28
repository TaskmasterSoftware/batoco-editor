import { loadCatalog, convertProgram, downloadBase64, downloadText } from "./api.js";
import { createLanguage } from "./language.js";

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
const diagnostics = $("#diagnostics");
const outputTitle = $("#outputTitle");
const outputIndicator = $("#outputIndicator");
const editorLoading = $("#editorLoading");
const fileInput = $("#fileInput");
const STORAGE_KEY = `batoco-editor-draft-v1:${location.pathname.replace(/[^/]*$/, "")}`;
const MAX_SOURCE_BYTES = 65536;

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

function selectedFormat() {
  return formatSelect.value;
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
}

function syncEditor() {
  const text = source.value;
  highlightLayer.innerHTML = language.highlight(text);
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
  syncEditor();
  convertButton.disabled = !machine || !machine.formats?.length || isBusy;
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
    convertButton.disabled = !first.formats?.length;
    drawReference();
    syncEditor();
    $("#machineSelect").value = first.id;
    $("#statusMachine").textContent = `${first.family} / ${first.name}`;
    storeDraft();
    if (saved?.machine === first.id && changed) showToast("Your local draft was restored.");
  } catch (error) {
    $("#editorLoading").classList.remove("active");
    source.disabled = false;
    machineSelect.disabled = true;
    machineSelect.replaceChildren(new Option("Catalog unavailable", ""));
    formatSelect.disabled = true;
    convertButton.disabled = true;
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

async function runBuild() {
  if (!catalog || !machine || isBusy) return;
  if (!source.value.trim()) {
    renderDiagnostics([{ level: "error", message: "Add a BASIC program before building." }], "Nothing to build", "error");
    return;
  }
  const size = bytesLength(source.value);
  const limit = catalog.maxSourceBytes || MAX_SOURCE_BYTES;
  if (size > limit) {
    renderDiagnostics([{ level: "error", message: `Source is ${size.toLocaleString()} bytes; the catalog limit is ${limit.toLocaleString()} bytes.` }], "Source is too large", "error");
    return;
  }
  isBusy = true;
  convertButton.disabled = true;
  convertButton.classList.add("busy");
  $(".build-label").textContent = "Building…";
  outputTitle.textContent = "Building locally";
  outputIndicator.className = "output-indicator busy";
  diagnostics.innerHTML = '<div class="empty-output"><span class="output-mark">›_</span><span>Waiting for conversion diagnostics…</span></div>';
  try {
    const result = await convertProgram({
      catalog,
      source: source.value,
      machine: machine.id,
      format: selectedFormat(),
      filename: sourceFilename(),
      tapeName: $("#tapeName").value.trim(),
      labels: $("#labelsToggle").checked
    });
    downloadBase64(result);
    renderDiagnostics(result.diagnostics, "Build complete", "success", {
      name: result.filename || "Download ready",
      detail: `${Number(result.bytes || 0).toLocaleString()} bytes`
    });
    showToast(`${result.filename || "Binary"} downloaded.`);
  } catch (error) {
    renderDiagnostics(error.diagnostics?.length ? error.diagnostics : [{ level: "error", message: error.message }], "Build failed", "error");
  } finally {
    isBusy = false;
    convertButton.disabled = !machine?.formats?.length;
    convertButton.classList.remove("busy");
    $(".build-label").textContent = "Build & download";
  }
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
  language = createLanguage(machine);
  fillFormats();
  $("#languageLabel").textContent = machine.name;
  $("#machineDescription").textContent = machine.description || "BASIC machine definition from the local catalog.";
  const warning = $("#machineWarning");
  warning.hidden = !machine.warning;
  if (machine.warning) $("#warningText").textContent = machine.warning;
  drawReference();
  hideCompletions();
  syncEditor();
  convertButton.disabled = !machine.formats?.length || isBusy;
  storeDraft();
  updateStatus();
  resetOutput();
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
  const draft = readDraft();
  if (draft) {
    draft.format = selectedFormat();
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(draft)); } catch {}
  }
});
filenameInput.addEventListener("input", storeDraft);
$("#tapeName").addEventListener("input", storeDraft);
$("#labelsToggle").addEventListener("change", storeDraft);
convertButton.addEventListener("click", runBuild);
$("#newButton").addEventListener("click", newSource);
$("#openButton").addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => openLocalFile(fileInput.files?.[0]));
$("#saveButton").addEventListener("click", saveSource);
$("#keywordsTab").addEventListener("click", () => selectReference("keywords"));
$("#directivesTab").addEventListener("click", () => selectReference("directives"));
$("#helpToggle").addEventListener("click", () => {
  $("#referencePanel").scrollIntoView({ behavior: "smooth", block: "center" });
  $("#keywordsTab").focus({ preventScroll: true });
});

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
