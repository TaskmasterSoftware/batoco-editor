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
        <button class="issue-report-trigger" id="issueReportToggle" type="button" aria-label="Report an issue" title="Report an issue"><span class="help-glyph" aria-hidden="true">!</span><span class="issue-report-trigger-label">Report issue</span></button>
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
            <button class="tool-button" id="libraryButton" type="button" disabled>Import from library</button>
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
        <section class="syntax-panel" id="syntaxPanel" aria-label="Advisory syntax check">
          <div class="eyebrow">SYNTAX CHECK</div>
          <p id="syntaxStatus" role="status" aria-live="polite">Waiting for the machine catalog…</p>
          <p class="syntax-help">Soft warnings only — Build &amp; download is never blocked by this check. Inactive machine blocks are skipped. Not a full BASIC interpreter.</p>
          <ul class="syntax-issues" id="syntaxIssues" hidden></ul>
        </section>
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
          <label class="check-row" id="cpcDdi1Group" for="cpcDdi1Toggle" hidden>
            <input id="cpcDdi1Toggle" type="checkbox"><span class="check-box"></span>
            <span>Fit optional DDI-1 disk interface</span><span class="check-note">CPC464</span>
          </label>
          <div class="field-group" id="diskNameGroup" hidden>
            <label class="field-label" for="diskName">D64 disk name</label>
            <input id="diskName" class="text-input mono-input" value="" maxlength="16" spellcheck="false">
            <p class="field-description">Optional label stored in the disk image.</p>
          </div>
          <label class="check-row" id="commodoreCaseGroup" for="commodoreCaseToggle" hidden title="Use the Commodore lowercase character set for lowercase text">
            <input id="commodoreCaseToggle" type="checkbox"><span class="check-box"></span><span>Render lowercase text in Commodore mode</span><span class="check-note">-cs</span>
          </label>
          <label class="check-row" for="labelsToggle" title="Use unnumbered BASIC with optional @LABEL: declarations"><input id="labelsToggle" type="checkbox"><span class="check-box"></span><span>Use labels instead of line numbers</span><span class="check-note">@LABEL:</span></label>
          <button id="convertButton" class="build-button" type="button" disabled>
            <span class="build-button-icon" aria-hidden="true">▶</span><span class="build-label">Build &amp; download</span><span class="build-shortcut">Ctrl ↵</span>
          </button>
          <button id="runButton" class="run-button" type="button" disabled>
            <span aria-hidden="true">▷</span><span class="run-label">Run in emulator</span>
          </button>
          <button id="runUefButton" class="run-button run-uef-button" type="button" hidden>
            <span aria-hidden="true">↥</span><span>Load Master UEF cassette</span>
          </button>
          <input id="masterUefInput" type="file" accept=".uef,application/octet-stream" hidden>
          <button id="runDfsButton" class="run-button run-uef-button" type="button" hidden>
            <span aria-hidden="true">▤</span><span>Load Master DFS disk</span>
          </button>
          <input id="masterDfsInput" type="file" accept=".ssd,.dsd,application/octet-stream" hidden>
      <p class="run-requirement" id="runRequirement">Run supports Spectrum TAP, C64, unexpanded VIC-20 and Plus/4 BASIC PRGs, ZX80 .o and ZX81 .p files using separately supplied firmware.</p>
          <button class="reference-toggle" id="romManageButton" type="button">Manage ROMs</button>
          <p class="field-description" id="selectedRomStatus">No ROM selected for this tab.</p>
      <input id="romInput" type="file" accept=".rom,.bin,application/octet-stream" hidden>
          <div class="build-footnote"><span class="tiny-shield">◇</span>Processed by your PHP server. No external services.</div>
        </section>

        <section class="panel output-panel" aria-live="polite">
          <div class="panel-heading compact"><div><div class="eyebrow">BUILD OUTPUT</div><h2 id="outputTitle">Ready when you are</h2></div><span class="output-indicator" id="outputIndicator"></span></div>
          <div class="output-body" id="diagnostics" role="status">
            <div class="empty-output"><span class="output-mark">›_</span><span>Build messages will appear here.</span></div>
          </div>
          <p class="electron-cassette-status" id="electronCassetteStatus" role="status" aria-live="polite" hidden></p>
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
  <dialog class="help-dialog" id="romDialog" aria-labelledby="romDialogTitle">
    <div class="help-dialog-header">
      <h2 id="romDialogTitle">Spectrum 48K ROM</h2>
      <button class="dialog-close" id="romClose" type="button">Close</button>
    </div>
    <p class="help-lede" id="romPickerDescription">Choose a matching image in the machine folder or upload a permitted .rom or .bin file. No ROM is supplied with the editor.</p>
    <p class="manual-notice">Uploads are saved in <strong>roms/&lt;machine&gt;</strong> on the computer running PHP. You can also copy permitted .rom or .bin files into that machine’s folder; the picker checks the folder before asking for an upload. To import a set, choose a ZIP with files named like <strong>c64/basic.rom</strong> and <strong>c64/kernal.rom</strong>; do not include an outer folder. With XAMPP, files stay on your local computer. ROMs are excluded from the official download package.</p>
    <p class="help-lede" id="romStatus" role="status" aria-live="polite"></p>
    <label class="field-label" id="savedRomLabel" for="savedRomSelect">Saved ROMs</label>
    <div class="select-wrap"><select id="savedRomSelect" disabled></select></div>
    <h3 class="rom-library-heading">All saved images by machine and role</h3>
    <p class="rom-library-note">ROM contents stay on the PHP server. Remove only images you no longer need.</p>
    <ul class="rom-library-list" id="savedRomLibrary" aria-label="Saved ROM images"></ul>
    <p class="rom-library-empty" id="romLibraryStatus" role="status" aria-live="polite"></p>
    <div class="help-dialog-footer">
      <button class="dialog-done" id="romArchiveButton" type="button">Import ZIP set</button>
      <button class="dialog-done" id="romUploadButton" type="button">Upload and save ROM</button>
      <button class="dialog-done" id="romUseButton" type="button" disabled>Use selected ROM</button>
    </div>
    <input id="romArchiveInput" type="file" accept=".zip,application/zip" hidden>
  </dialog>
  <dialog class="help-dialog" id="libraryDialog" aria-labelledby="libraryTitle">
    <div class="help-dialog-header">
      <h2 id="libraryTitle">Import from library</h2>
      <button class="dialog-close" id="libraryClose" type="button">Close</button>
    </div>
    <p class="help-lede">Open an editable copy from the local library folder. Choose the correct computer and label mode before building.</p>
    <p class="help-lede" id="libraryStatus" role="status"></p>
    <label class="field-label" for="librarySelect">BASIC program</label>
    <div class="select-wrap"><select id="librarySelect" disabled></select></div>
    <div class="help-dialog-footer">
      <span>Library files are never overwritten.</span>
      <button class="dialog-done" id="libraryImport" type="button" disabled>Open selected file</button>
    </div>
  </dialog>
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
      <p>Import from library opens the bundled test programs, including the Games subfolder. Add your own .bas files under library to include them. Choose the correct computer and label mode for each program.</p>
      <p>Select one or more BASIC lines and choose <strong>Wrap selection for machines</strong> to add BATOCO machine directives. Partial-line selections expand to whole lines; machine blocks cannot be nested.</p>
      <p>Run supports Spectrum 48K TAP, C64, unexpanded VIC-20 and Plus/4 BASIC PRGs, Spectrum +3 DOS BASIC, ZX80 .o and ZX81 .p files. CPC464, CPC664 and CPC6128 run CDT cassettes; CPC664 and CPC6128 run generated DSK files through their built-in disk hardware. CPC464 DSK Run requires selecting its optional DDI-1 interface and supplying a separate AMSDOS ROM; without that selection it remains cassette-only. Use Manage ROMs to select each required image. Spectrum 48K needs a 16 KiB ROM; C64 needs matching 8 KiB BASIC, 8 KiB KERNAL and 4 KiB characters; VIC-20 needs an 8 KiB BASIC ROM, 8 KiB PAL KERNAL and 4 KiB character ROM; Plus/4 needs separate 16 KiB PAL KERNAL, BASIC 3.5 and 3-plus-1 low/high ROMs; +3 needs four separate 16 KiB ROM pages in their labelled roles; ZX80 and ZX81 each need their exact BASIC ROM; each CPC disk model needs its own 16 KiB OS, BASIC and AMSDOS images. VIC-20 PRGs load at $1001 below $1E00 with no RAM expansion; Plus/4 PRGs load at $1001. The Sinclair adapters use a 16 KiB RAM pack and enter RUN automatically. PET BASIC 2 and PET/CBM BASIC 4 remain disabled because no offline emulator with established redistribution terms and no permitted firmware-backed tests are in place. BASIC 4 needs its own test, including its extensions; BASIC 2 is not a substitute. C128, TS2068/TC2068 and Lambda/NF300 remain disabled pending exact-machine tests. Upload only firmware you have permission to use. Programs load automatically; do not type LOAD. The +3 uses its own ROM and disk controller, not the 48K emulator. Sound is unavailable in the C64 and +3 integrations, and C64 disk drives are unsupported. Raw VIC-20 and Plus/4 output remains download-only. Build &amp; download remains separate.</p>
      <p><strong>Report issue</strong> shows the complete report before you act. You can download it or open a prefilled GitHub issue. Nothing is sent until you review and submit it on GitHub; you may need to sign in. The report does not read BASIC source or ROM filenames or bytes.</p>
      <p>Show machine notes to read the selected computer’s local reference beside your code. Changing the computer updates notes and build options without replacing your source.</p>
    </section>
    <div class="manual-notice">Original editor notes are provided for every computer. Full manuals appear only where redistribution permission is documented.</div>
    <div class="help-dialog-content" id="helpDialogContent"><p class="reference-empty">Select a computer to view its notes.</p></div>
    <div class="help-dialog-footer"><span>Changing computers updates these notes and build options only.</span><button class="dialog-done" id="helpDialogDone" type="button">Done</button></div>
  </dialog>
  <dialog class="help-dialog issue-report-dialog" id="issueReportDialog" aria-labelledby="issueReportTitle" data-issues-url="https://github.com/TaskmasterSoftware/batoco-editor/issues/new">
    <div class="help-dialog-header">
      <div><div class="eyebrow">TESTING / FEEDBACK</div><h2 id="issueReportTitle">Report an issue</h2></div>
      <button class="dialog-close" id="issueReportClose" type="button" aria-label="Close issue report">Close</button>
    </div>
    <p class="issue-report-notice">Review the complete report below before continuing. It includes the selected computer, format, firmware-role status and the notes you enter. It does not read your BASIC source or ROM filenames or bytes. Do not paste source or ROM details into your notes. Nothing is sent until you review and submit the issue on GitHub; you may need to sign in.</p>
    <pre class="issue-report-context" id="issueReportContext" aria-label="Complete issue report preview"></pre>
    <form id="issueReportForm">
      <label class="field-label" for="issueCategory">Issue type</label>
      <div class="select-wrap issue-report-select">
        <select id="issueCategory">
          <option value="run">Run or startup</option>
          <option value="display">Display or BASIC output</option>
          <option value="input">Keyboard or input</option>
          <option value="firmware">Firmware upload or selection</option>
          <option value="other">Other</option>
        </select>
        <span class="select-chevron" aria-hidden="true">⌄</span>
      </div>
      <label class="field-label issue-report-label" for="issueSummary">What happened?</label>
      <input class="text-input issue-report-input" id="issueSummary" name="summary" maxlength="240" required>
      <label class="field-label issue-report-label" for="issueSteps">Steps to reproduce</label>
      <textarea class="issue-report-textarea" id="issueSteps" name="steps" maxlength="6000" rows="5" placeholder="What did you do, and what did you expect to happen? Do not include BASIC source or ROM details."></textarea>
      <p class="issue-report-status" id="issueReportStatus" role="status" aria-live="polite"></p>
      <div class="help-dialog-footer issue-report-footer">
        <span>The report preview stays here if GitHub cannot open.</span>
        <div class="issue-report-actions">
          <button class="dialog-close" id="issueReportCancel" type="button">Cancel</button>
          <button class="dialog-done" id="issueReportSend" type="button">Continue to GitHub</button>
          <button class="dialog-done" type="submit">Download issue report</button>
        </div>
      </div>
      <a class="issue-report-fallback" id="issueReportFallback" target="_blank" rel="noopener noreferrer" hidden>Open the GitHub issue form</a>
    </form>
  </dialog>
  <dialog class="emulator-dialog" id="emulatorDialog" aria-labelledby="emulatorTitle">
    <div class="emulator-dialog-header">
      <div><div class="eyebrow">RUN / LOCAL EMULATOR</div><h2 id="emulatorTitle">Spectrum 48K emulator</h2></div>
      <button class="dialog-close" id="emulatorClose" type="button" aria-label="Close emulator">Close</button>
    </div>
    <p class="emulator-notice" id="emulatorInstructions">The program loads automatically. Uploaded ROMs are retained in roms/machine folders for later visits. Emulator software is provided without warranty; licence notices are included in third-party.</p>
    <div class="emulator-host" id="emulatorHost" tabindex="0" aria-label="Local computer emulator"></div>
  </dialog>
  <dialog class="help-dialog" id="masterDfsDialog" aria-labelledby="masterDfsTitle">
    <div class="help-dialog-header">
      <div><div class="eyebrow">BBC MASTER / DFS</div><h2 id="masterDfsTitle">Choose a BASIC file</h2></div>
      <button class="dialog-close" id="masterDfsClose" type="button" aria-label="Cancel disk loading">Close</button>
    </div>
    <p class="emulator-notice" id="masterDfsNotice">The image stays on your device. DFS does not record file types; select a tokenized BASIC program to CHAIN from the mounted disk.</p>
    <label class="field-label" for="masterDfsProgram">DFS catalogue entry</label>
    <div class="select-wrap">
      <select id="masterDfsProgram"></select>
      <span class="select-chevron" aria-hidden="true">⌄</span>
    </div>
    <div class="help-dialog-footer">
      <span id="masterDfsDiskName"></span>
      <div class="issue-report-actions">
        <button class="dialog-close" id="masterDfsCancel" type="button">Cancel</button>
        <button class="dialog-done" id="masterDfsRun" type="button">Run selected file</button>
      </div>
    </div>
  </dialog>
  <div id="toastRegion" class="toast-region" aria-live="polite" aria-atomic="true"></div>
</body>
</html>
