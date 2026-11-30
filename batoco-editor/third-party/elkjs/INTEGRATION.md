# ElkJS Acorn Electron core

Upstream: https://github.com/dmcoles/elkjs
Revision: `ff123355407f79a91f808e31222dcca5d51ea87f` (2024-11-11).
The upstream repository identifies ElkJS as a JavaScript Acorn Electron
emulator and includes `LICENSE`, which grants GPL version 2. The 6502 file
states that its implementation was adapted from Tom Walker's Elkulator; the
Elkulator project is also GPL-2.0. The full GPLv2 text is retained in
`LICENSE`.

This is a separate Electron core, not a BBC Model B alias. Its source has
distinct Electron Sheila/ULA register handling, 32 KiB RAM mapping, ROM
banking, keyboard matrix, display frame timing and RAM-access synchronization.
The runner is isolated in its own same-origin iframe. It does not import or
link against the GPL-3.0-or-later jsbeeb modules.

Only these upstream files are included:

- `src/processor.js`
- `src/memory.js`
- `src/sheila.js`
- `src/display.js`
- `src/keyboard.js`

The iframe-specific program loader and runner are local glue distributed under
GPL-2.0 with this core. They communicate with the GPL-3.0 editor only through
the existing same-origin `postMessage` interface; the core page does not import
editor modules.

`memory.js`, `keyboard.js` and `processor.js` include dated notices for the
local changes. The upstream `elkjs.js` application shell, UEF parser, sound,
sample programs, game files, ROM images, remote-loading code, fonts, and
third-party web libraries are not included. The local memory implementation
has no ROM fetch; the caller must provide two separate 16 KiB images.

The upstream repository contains `os.rom` and `basic.rom` files, among other
firmware and software. None of those files has been copied into this project,
used as a test fixture, or included in the editor download. A matching Electron
OS and BASIC II are separate firmware inputs; the emulator's GPL licence does
not grant rights to Acorn firmware. Test images must be supplied separately by
someone with permission to use them, and must remain outside Git and downloads.

Electroniq was reviewed as another browser candidate. Its published
`LICENSE.txt` restricts use to personal or educational purposes and expressly
prohibits redistribution; it is not included or used.

Source manifest: `SOURCE-MANIFEST.txt`. Firmware-backed execution evidence and
the separate offline/browser checks are recorded in `tests/ELECTRON-ROM-TESTING.md`.
Only ELECTRON is enabled for Run; Model A and Master remain disabled.
