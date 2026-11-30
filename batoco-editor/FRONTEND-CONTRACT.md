# Frontend integration contract

This app is plain PHP/HTML/CSS/browser ES modules. No runtime dependencies, CDN, node tooling, or build step. All assets and URLs are relative for subdirectory installs.

## API

`GET api.php?action=catalog` returns JSON:

```
{
  "version": "0.2.0",
  "maxSourceBytes": 65536,
  "csrfToken": "...",
  "machines": [
    {
      "id": "SPECTRUM", "name": "ZX Spectrum", "family": "Sinclair",
      "description": "...", "warning": null,
      "keywords": ["PRINT", "LET", ...],
      "directives": ["basic-start", "machine", "machine-not", "end-machine", ...],
      "formats": [{"id": "tap", "name": "TAP · Tape image", "extension": "tap"}, ...],
      "sample": "10 REM HELLO FROM BATOCO\n20 PRINT \"HELLO, WORLD!\"\n"
    }
  ]
}
```

`POST api.php?action=convert` with Content-Type application/json and X-CSRF-Token from catalog:

```
{"source":"10 PRINT \"HELLO\"\n","machine":"SPECTRUM","format":"tap","filename":"hello.bas","tapeName":"HELLO","labels":false,"commodoreSwapCase":false,"diskName":""}
```

Successful JSON response (200):
```
{"ok":true,"filename":"hello.tap","mime":"application/octet-stream","bytes":42,"data":"BASE64...","diagnostics":[{"level":"warning","message":"..."}]}
```
Error response (400/413/422/500):
```
{"ok":false,"error":"Actionable message","diagnostics":[{"level":"error","message":"..."}]}
```

Download returned data using a Blob and object URL. Never display success on an error response. Display diagnostics using textContent, not unsafe HTML. No binary downloads saved on server after conversion.

## Starter user flows
- Single source editing with line-number gutter and machine-aware highlighting using catalog keywords/directives. Highlight strings and comments distinctly. Keep actual editing reliable including scrolling, tabs, selection, paste, undo.
- Open local BASIC text file, download edited source, filename editing.
- Select machine and valid format from catalog; show machine warning if present.
- Convert and download resulting binary, display real warnings/errors, show busy state.
- Initial sample source from catalog; do not discard unsaved edits without confirmation on New/Open/sample replacement.
- Remember changes only in browser if implementing drafts; show dirty/save state accurately.
- Local getting-started/reference information may explain existing keywords and directives. Full manuals and emulators are future features, not functional controls.
- No full completion or formatting in this scope.

Main agent owns api.php, engine/, server/, docs/, tests/, README and distribution tooling.
Design agent owns index.php and assets/ (including frontend JS).
Use separate ES modules for highlighting/language support and conversion client so future manuals/emulators can integrate without rewriting.
