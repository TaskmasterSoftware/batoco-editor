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
        <button class="icon-button" id="helpToggle" type="button" aria-label="Open quick reference" title="Quick reference"><span class="help-glyph">?</span></button>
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
          <div class="editor-heading-right"><span class="language-pill"><span class="pulse"></span><span id="languageLabel">BASIC</span></span><span class="version-tag" id="versionTag">CATALOG —</span></div>
        </div>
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
        <div class="keyboard-hint"><span class="keycap">Ctrl</span> + <span class="keycap">Enter</span><span>to build</span><span class="hint-sep">·</span><span class="keycap">Tab</span><span>inserts spaces</span><span class="hint-sep">·</span><label class="completion-toggle"><input id="completionEnabled" type="checkbox" checked><span>Keyword suggestions</span></label><span class="keycap">Ctrl</span> + <span class="keycap">Space</span><span>to suggest</span></div>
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
            <div class="field-group">
              <label class="field-label" for="tapeName">Tape name</label>
              <input id="tapeName" class="text-input mono-input" value="PROGRAM" maxlength="10" spellcheck="false">
            </div>
          </div>
          <label class="check-row" for="labelsToggle" title="Use unnumbered BASIC with optional @LABEL: declarations"><input id="labelsToggle" type="checkbox"><span class="check-box"></span><span>Use label mode</span><span class="check-note">@LABEL:</span></label>
          <button id="convertButton" class="build-button" type="button" disabled>
            <span class="build-button-icon" aria-hidden="true">▶</span><span class="build-label">Build &amp; download</span><span class="build-shortcut">Ctrl ↵</span>
          </button>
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
          <div class="future-note"><span class="future-symbol">↗</span><span>Suggestions use the active machine’s converter vocabulary. They are not a full BASIC parser; formatting and emulation are not available.</span></div>
        </section>
      </aside>
    </main>
    <footer class="statusbar">
      <span class="statusbar-brand"><span class="mini-mark">B</span> BAT0CO EDITOR</span><span class="status-separator">/</span><span id="statusMachine">Catalog connecting</span>
      <span class="statusbar-fill"></span><span>Browser-local workspace</span><span class="status-separator">·</span><span id="byteStatus">0 / 65,536 bytes</span>
    </footer>
  </div>
  <div id="toastRegion" class="toast-region" aria-live="polite" aria-atomic="true"></div>
</body>
</html>
