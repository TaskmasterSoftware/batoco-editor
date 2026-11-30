# Batoco Editor development workspace

The portable application is in [`batoco-editor/`](batoco-editor/README.md).
Copy that folder to XAMPP's `htdocs` and open `http://localhost/batoco-editor/`.
There are no dependency installs or build steps for end users.

Development checks:

```
php tests/editor-backend.php
php tests/new-targets.php
php tests/wav-output.php
node tests/syntax-rules.mjs
```

HTTP/subfolder/concurrency checks use only Python's standard library and PHP:
`python3 tests/editor-http.py`. Optional browser checks use Python Playwright
and a local Chromium browser: `python3 tests/editor-browser.py` with
`BATOCO_TEST_URL` pointing at the running editor (or the Replit dev domain).
These are developer tools only; nothing in `pyproject.toml` is needed by XAMPP.
`python3 tests/cpc-audio-controls.py` runs the firmware-free CPC sound controls
in Chromium, Firefox and WebKit (the Safari engine). On a supported host, install
matching runtimes with `python3 -m playwright install chromium firefox webkit`
and the browsers' system dependencies. Chromium can also use a local `chromium`
executable. Each engine reports `PASS`, `FAIL`, or `UNAVAILABLE`; missing runtimes
are not passes. Use `--require-all-browsers` in CI to reject incomplete coverage,
or `--browsers firefox webkit` to select engines. A scenario failure or having no
available browsers always exits unsuccessfully.
`python3 tests/cpc-audio-controls-harness.py` checks these result/exit rules
without launching browsers.
`python3 tests/syntax-browser.py` checks automatic machine-aware syntax warnings,
conditional exclusions, source-line navigation, and non-blocking builds.
`python3 tests/native-token-streams.py` checks documented Atari string and numeric
bytes, whole MSX variable names, quote-aware Oric DATA/REM, linked-line pointers
and matching cassette payloads with independent readers.
The VIC-20 firmware-backed check takes three permitted local ROM files:
`python3 tests/vic20-run.py /path/to/vic20-basic.rom /path/to/vic20-kernal.rom /path/to/vic20-characters.rom`.
Those files are test inputs only and are not copied into the application or
its download package.
The Plus/4 check takes four matching permitted 16 KiB local images:
`python3 tests/plus4-run.py /path/to/plus4-kernal.rom /path/to/plus4-basic.rom /path/to/3plus1-low.rom /path/to/3plus1-high.rom`.

The original supplied prototypes remain in `attached_assets/` for provenance.
They are not deployed or included in editor releases. This workspace does not
push automatically to either GitHub repository.
