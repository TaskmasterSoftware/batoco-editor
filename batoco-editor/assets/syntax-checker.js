import { checkProgram } from "./api.js";
import { analyzeSyntax, converterIssueSourceLine } from "./syntax-rules.js";

/** Owns advisory UI only: this controller never changes build availability. */
export function createSyntaxChecker({ getState, onHighlights, onSelectLine }) {
  const status = document.querySelector("#syntaxStatus");
  const list = document.querySelector("#syntaxIssues");
  const panel = document.querySelector("#syntaxPanel");
  let timer = 0;
  let generation = 0;
  let abort = null;

  function cancel() {
    clearTimeout(timer);
    generation++;
    abort?.abort();
    abort = null;
  }

  function render(items, title, state = "") {
    status.textContent = title;
    panel.dataset.state = state;
    list.replaceChildren();
    for (const item of items) {
      const row = document.createElement("li");
      if (item.kind === "semantic-warning") row.className = "syntax-semantic-warning";
      if (Number.isInteger(item.sourceLine)) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = item.kind === "semantic-warning"
          ? "syntax-line-link syntax-semantic-link" : "syntax-line-link";
        button.textContent = `Line ${item.sourceLine}: ${item.message}`;
        button.addEventListener("click", () => onSelectLine(item.sourceLine));
        row.append(button);
      } else {
        row.textContent = item.message;
      }
      list.append(row);
    }
    list.hidden = !items.length;
  }

  function schedule(delay = 550) {
    cancel();
    onHighlights(new Set());
    const state = getState();
    if (!state.catalog || !state.machine) return;
    if (!state.source.trim()) {
      render([], "No code to check");
      return;
    }
    render([], `Check pending for ${state.machine.name}`);
    timer = window.setTimeout(run, delay);
  }

  async function run() {
    const state = getState();
    if (!state.catalog || !state.machine || !state.source.trim()) return;
    if (state.isBusy) {
      timer = window.setTimeout(run, 500);
      return;
    }
    const current = generation;
    const analysis = analyzeSyntax(state.source, state.machine, { labels: state.labels });
    const issues = [...analysis.issues];
    const warnings = [...(analysis.warnings || [])];
    const notes = [];
    abort = new AbortController();
    render([], `Checking ${state.machine.name}…`);
    try {
      // Syntax checks never generate large WAV or disk images just because a
      // user selected that download format. The first format is the native one.
      const format = state.machine.formats[0]?.id;
      if (format) {
        const result = await checkProgram({
          catalog: state.catalog, source: state.source, machine: state.machine.id,
          format, filename: "syntax-check.bas", tapeName: "", diskName: "",
          commodoreSwapCase: state.commodoreSwapCase, labels: state.labels,
          signal: abort.signal
        });
        for (const item of result.diagnostics || []) {
          const sourceLine = converterIssueSourceLine(String(item.message || ""), analysis);
          if (item.level === "error") {
            if (!sourceLine || !issues.some(issue => issue.sourceLine === sourceLine)) {
              issues.push({ sourceLine, message: item.message });
            }
          } else {
            notes.push({ sourceLine, message: item.message });
          }
        }
      } else {
        notes.push({ message: "Converter checks are not available for this target yet; basic advisory checks only." });
      }
    } catch (error) {
      if (error.name === "AbortError" || current !== generation) return;
      notes.push({ message: `Converter check unavailable: ${error.message}. Local advisory checks are shown.` });
    }
    if (current !== generation) return;
    abort = null;
    const latest = getState();
    if (state.source !== latest.source || state.machine.id !== latest.machine?.id) return;
    const marked = new Set(issues.map(issue => issue.sourceLine).filter(Number.isInteger));
    onHighlights(marked);
    const count = issues.length;
    const warningCount = warnings.length;
    const summary = [
      count ? `${count} potential ${count === 1 ? "issue" : "issues"}` : "",
      warningCount ? `${warningCount} possible missing jump ${warningCount === 1 ? "destination" : "destinations"}` : ""
    ].filter(Boolean).join(", ");
    render([...issues, ...warnings, ...notes], summary
      ? `${state.machine.name}: ${summary}`
      : `${state.machine.name}: no issues found by these checks`,
    count || warningCount || notes.length ? "warning" : "success");
  }

  return { schedule, cancel };
}
