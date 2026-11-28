# Batoco Editor development workspace

The portable application is in [`batoco-editor/`](batoco-editor/README.md).
Copy that folder to XAMPP's `htdocs` and open `http://localhost/batoco-editor/`.
There are no dependency installs or build steps for end users.

Development checks:

```
php tests/editor-backend.php
```

HTTP/subfolder/concurrency checks use only Python's standard library and PHP:
`python3 tests/editor-http.py`. Optional browser checks use Python Playwright
and a local Chromium browser: `python3 tests/editor-browser.py` with
`BATOCO_TEST_URL` pointing at the running editor (or the Replit dev domain).
These are developer tools only and are not needed by XAMPP.

The GitHub source branch excludes uploaded attachments, agent workspace
metadata, and generated downloads. Future edits are not pushed automatically.
