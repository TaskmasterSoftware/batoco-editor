<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#142a37">
  <title>Batoco Editor — BASIC workbench</title>
  <link rel="stylesheet" href="assets/editor.css">
  <script type="module" src="assets/app.js"></script>
</head>
<body>
  <div class="app-shell">
    <header class="topbar">
      <a class="brand" href="./" aria-label="Batoco Editor home">
        <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
        <span class="brand-name">batoco<span>editor</span></span>
      </a>
      <div class="top-context"><span class="context-dot"></span><span>LOCAL WORKSPACE</span><span class="context-sep">/</span><span id="machineContext">Connecting to catalog…</span></div>
      <div class="top-actions">
        <span class="local-badge"><span class="badge-dot"></span>OFFLINE-READY</span>
        <button class="icon-button" id="helpToggle" type="button" aria-label="Open editor help" title="Editor help"><span class="help-glyph">?</span></button>
      </div>
    </header>

    <main class="workbench">
      <section class="editor-column" aria-label="BASIC source editor">
        <div class="filebar">
          <div class="file-tab">
            <span class="file-icon" aria-hidden="true">B</span>
            <label class="sr-only" for="filename">Source filename</label>
            <input id="filename" class="filename-input" value="untitled.bas" spellcheck="false" aria-label="Source filename">
            <span class="dirty-mark" id="dirtyMark" aria-label="Unsaved changes"></span>
          </div>
          <div class="file-actions">
            <button class="tool-button" id="newButton" type="button" title="New source (Ctrl+N)"><span class="tool-icon plus">＋</span><span>New</span></button>
            <button class="tool-button" id="openButton" type="button" title="Open BASIC source (Ctrl+O)"><span class="tool-icon">↗</span><span>Open</span></button>
            <button class="tool-button" id="saveButton" type="button" title="Download source (Ctrl+S)"><span class="tool-icon">↓</span><span>Save source</span></button>
            <input id="fileInput" type="file" accept=".bas,.txt,.basic,text/plain" hidden>
          </div>
        </div>

        <div class="editor-heading">
          <div><div class="eyebrow">SOURCE / 01</div><h1>Program editor</h1></div>
          <div class="editor-heading-right"><span class="language-pill"><span class="pulse"></span><span id="languageLabel">BASIC</span></span><span class="version-tag" id="versionTag">CATALOG —</span><button class="reference-toggle" id="machineReferenceToggle" type="button" aria-controls="machineReferencePane" aria-expanded="false">Show machine notes</button></div>
        </div>
        <div class="source-workspace">
        <div class="editor-frame" id="editorFrame">
          <div class="editor-ruler"><span id="lineCount">01</span><span class="ruler-caption">LINES</span><span class="ruler-spacer"></span><span class="editor-lock">LOCAL · EDITABLE</span></div>
          <div class="code-area" id="codeArea">
            <div class="line-gutter" id="lineGutter" aria-hidden="true"><span>1</span></div>
            <div class="code-stage">
              <pre class="highlight-layer" id="highlightLayer" aria-hidden="true"></pre>
              <textarea id="source" aria-label="BASIC source code" aria-controls="completionList" aria-autocomplete="list" spellcheck="false" autocapitalize="off" autocomplete="off" autocorrect="off" wrap="off" disabled></textarea>
              <div id="completionList" class="completion-list" role="listbox" aria-label="BASIC keyword suggestions" hidden></div>
              <div class="editor-loading" id="editorLoading"><span class="skeleton-line wide"></span><span class="skeleton-line"></span><span class="skeleton-line short"></span></div>
            </div>
          </div>
          <div class="editor-foot">
            <span id="draftStatus"><span class="status-led"></span>Loading machine catalog</span>
            <span class="foot-spacer"></span>
            <span id="cursorStatus">Ln 1, Col 1</span>
            <span class="foot-divider"></span>
            <span id="charStatus">0 chars</span>
            <span class="foot-divider"></span><span>UTF-8</span>
          </div>
        </div>
        <aside class="machine-reference-pane" id="machineReferencePane" aria-label="Machine reference notes" hidden>
          <div class="machine-reference-heading"><div><div class="eyebrow">MACHINE / NOTES</div><h2 id="machineReferenceTitle">Machine notes</h2></div><span class="panel-index">LOCAL</span></div>
          <p class="machine-reference-summary" id="machineReferenceSummary">Select a computer to view its notes.</p>
          <div class="manual-notice">Original editor notes are provided for every computer. Full manuals appear only where redistribution permission is documented.</div>
          <div class="machine-reference-content" id="machineReferenceContent" aria-live="polite"><p class="reference-empty">Waiting for machine catalog…</p></div>
        </aside>
        </div>
        <div class="keyboard-hint"><span class="keycap">Ctrl</span> + <span class="keycap">Enter</span><span>to build</span><span class="hint-sep">·</span><span class="keycap">Tab</span><span>inserts spaces</span><span class="hint-sep">·</span><label class="completion-toggle"><input id="completionEnabled" type="checkbox" checked><span>Keyword suggestions</span></label><span class="keycap">Ctrl</span> + <span class="keycap">Space</span><span>to suggest</span><span class="hint-sep">·</span><button class="wrap-selection-button" id="wrapSelectionButton" type="button" disabled title="Select one or more BASIC lines to wrap them for chosen machines">Wrap selection for machines</button></div>
      </section>

      <aside class="side-column" aria-label="Build settings and reference">
        <section class="panel target-panel">
          <div class="panel-heading"><div><div class="eyebrow">BUILD TARGET</div><h2>Machine setup</h2></div><span class="panel-index">02</span></div>
          <label class="field-label" for="machineSelect">Computer</label>
          <div class="select-wrap"><select id="machineSelect" disabled aria-describedby="machineDescription"><option>Loading catalog…</option></select><span class="select-chevron" aria-hidden="true">⌄</span></div>
          <p class="field-description" id="machineDescription">Machine definitions load from the local Batoco catalog.</p>
          <div class="machine-warning" id="machineWarning" hidden><span class="warning-mark">!</span><span id="warningText"></span></div>
          <div class="field-row">
            <div class="field-group">
              <label class="field-label" for="formatSelect">Output format</label>
              <div class="select-wrap"><select id="formatSelect" disabled><option>—</option></select><span class="select-chevron" aria-hidden="true">⌄</span></div>
            </div>
            <div class="field-group" id="tapeNameGroup">
              <label class="field-label" id="tapeNameLabel" for="tapeName">Tape name</label>
              <input id="tapeName" class="text-input mono-input" value="PROGRAM" maxlength="10" spellcheck="false">
            </div>
          </div>
          <div class="field-group" id="diskNameGroup" hidden>
            <label class="field-label" for="diskName">D64 disk name</label>
            <input id="diskName" class="text-input mono-input" value="" maxlength="16" spellcheck="false">
            <p class="field-description">Optional label stored in the disk image.</p>
          </div>
          <label class="check-row" id="commodoreCaseGroup" for="commodoreCaseToggle" hidden title="Use the Commodore lowercase character set for lowercase text">
            <input id="commodoreCaseToggle" type="checkbox"><span class="check-box"></span><span>Render lowercase text in Commodore mode</span><span class="check-note">-cs</span>
          </label>
          <label class="check-row" for="labelsToggle" title="Use unnumbered BASIC with optional @LABEL: declarations"><input id="labelsToggle" type="checkbox"><span class="check-box"></span><span>Use label mode</span><span class="check-note">@LABEL:</span></label>
          <button id="convertButton" class="build-button" type="button" disabled>
            <span class="build-button-icon" aria-hidden="true">▶</span><span class="build-label">Build &amp; download</span><span class="build-shortcut">Ctrl ↵</span>
          </button>
          <button id="runButton" class="run-button" type="button" disabled>
            <span aria-hidden="true">▷</span><span class="run-label">Run in emulator</span>
          </button>
          <p class="run-requirement" id="runRequirement">Run supports ZX Spectrum TAP files and needs a 16 KiB 48K ROM you have permission to use.</p>
          <input id="romInput" type="file" accept=".rom,application/octet-stream" hidden>
          <div class="build-footnote"><span class="tiny-shield">◇</span>Processed by your PHP server. No external services.</div>
        </section>

        <section class="panel output-panel" aria-live="polite">
          <div class="panel-heading compact"><div><div class="eyebrow">BUILD OUTPUT</div><h2 id="outputTitle">Ready when you are</h2></div><span class="output-indicator" id="outputIndicator"></span></div>
          <div class="output-body" id="diagnostics" role="status">
            <div class="empty-output"><span class="output-mark">›_</span><span>Build messages will appear here.</span></div>
          </div>
        </section>

        <section class="panel reference-panel" id="referencePanel">
          <div class="panel-heading compact"><div><div class="eyebrow">AT A GLANCE</div><h2>Language reference</h2></div><span class="panel-index">03</span></div>
          <p class="reference-intro">Machine vocabulary, straight from the active catalog.</p>
          <div class="reference-tabs" role="tablist" aria-label="Reference category">
            <button class="reference-tab active" id="keywordsTab" type="button" role="tab" aria-selected="true">Keywords <span id="keywordCount">—</span></button>
            <button class="reference-tab" id="directivesTab" type="button" role="tab" aria-selected="false">Directives <span id="directiveCount">—</span></button>
          </div>
          <div class="reference-list" id="referenceList"><span class="reference-empty">Waiting for machine catalog…</span></div>
          <div class="future-note"><span class="future-symbol">↗</span><span>Suggestions use the active machine’s converter vocabulary. They are not a full BASIC parser.</span></div>
        </section>
      </aside>
    </main>
    <footer class="statusbar">
      <span class="statusbar-brand"><span class="mini-mark">B</span> BAT0CO EDITOR</span><span class="status-separator">/</span><span id="statusMachine">Catalog connecting</span>
      <span class="statusbar-fill"></span><span>Browser-local workspace</span><span class="status-separator">·</span><span id="byteStatus">0 / 65,536 bytes</span>
    </footer>
  </div>
  <dialog class="wrap-dialog" id="wrapDialog" aria-labelledby="wrapDialogTitle">
    <div class="wrap-dialog-header">
      <div><div class="eyebrow">SOURCE / CONDITIONAL BLOCK</div><h2 id="wrapDialogTitle">Wrap selected lines</h2></div>
      <button class="dialog-close" id="wrapDialogClose" type="button" aria-label="Close machine selection">Close</button>
    </div>
    <p class="wrap-line-summary" id="wrapLineSummary"></p>
    <fieldset class="wrap-machine-fieldset">
      <legend>Include these lines on</legend>
      <p class="wrap-machine-help">Choose one or more computers from the BATOCO catalog.</p>
      <div class="wrap-machine-options" id="wrapMachineOptions"></div>
    </fieldset>
    <p class="wrap-directive-note">This inserts BATOCO machine directives on their own lines. Machine blocks cannot be nested.</p>
    <div class="wrap-dialog-footer">
      <button class="wrap-cancel" id="wrapDialogCancel" type="button">Cancel</button>
      <button class="wrap-apply" id="wrapApply" type="button" disabled>Wrap selected lines</button>
    </div>
  </dialog>
  <dialog class="help-dialog" id="helpDialog" aria-labelledby="helpDialogTitle">
    <div class="help-dialog-header">
      <div><div class="eyebrow">BAT0CO / HELP</div><h2 id="helpDialogTitle">Machine reference</h2></div>
      <button class="dialog-close" id="helpDialogClose" type="button" aria-label="Close help">Close</button>
    </div>
    <p class="help-lede">Original notes for <strong id="helpMachineName">the selected computer</strong>, alongside your source.</p>
    <section class="help-instructions" aria-labelledby="helpInstructionsTitle">
      <h3 id="helpInstructionsTitle">Using the editor</h3>
      <p>Edit the BASIC program in the source pane. Open reads a local text file, Save source downloads a copy, and Build &amp; download converts the current source for the selected computer.</p>
      <p>Select one or more BASIC lines and choose <strong>Wrap selection for machines</strong> to add BATOCO machine directives. Partial-line selections expand to whole lines; machine blocks cannot be nested.</p>
      <p>Run currently supports ZX Spectrum TAP files. It asks for a 16 KiB 48K ROM you have permission to use; that file stays in browser memory and is not uploaded or saved. Build &amp; download remains separate.</p>
      <p>Show machine notes to read the selected computer’s local reference beside your code. Changing the computer updates notes and build options without replacing your source.</p>
    </section>
    <div class="manual-notice">Original editor notes are provided for every computer. Full manuals appear only where redistribution permission is documented.</div>
    <div class="help-dialog-content" id="helpDialogContent"><p class="reference-empty">Select a computer to view its notes.</p></div>
    <div class="help-dialog-footer"><span>Changing computers updates these notes and build options only.</span><button class="dialog-done" id="helpDialogDone" type="button">Done</button></div>
  </dialog>
  <dialog class="emulator-dialog" id="emulatorDialog" aria-labelledby="emulatorTitle">
    <div class="emulator-dialog-header">
      <div><div class="eyebrow">RUN / ZX SPECTRUM</div><h2 id="emulatorTitle">Spectrum 48K emulator</h2></div>
      <button class="dialog-close" id="emulatorClose" type="button" aria-label="Close emulator">Close</button>
    </div>
    <p class="emulator-notice">The program and ROM stay in this browser tab. JSSpeccy 3.2 is GPL-3.0 and provided without warranty. <a href="third-party/jsspeccy3/COPYING" target="_blank" rel="noreferrer">View license</a>.</p>
    <div class="emulator-host" id="emulatorHost" tabindex="0" aria-label="ZX Spectrum 48K emulator"></div>
  </dialog>
  <div id="toastRegion" class="toast-region" aria-live="polite" aria-atomic="true"></div>
</body>
</html>
