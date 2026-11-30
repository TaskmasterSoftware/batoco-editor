# BBC Model B Run verification

## Actual state

The GPL JavaScript core and native-program loader are verified for a **32 KiB
BBC Micro Model B, NMOS 6502, OS 1.2 and BASIC II**, without sideways RAM,
Tube, Econet, disk files or sound. The user supplied matching images in
response to the explicit request for permitted firmware for emulator testing.
The real-output test passed. Model B and the separately tested Electron are
available; neither is used as an alias for the other.

Model A (16 KiB and BASIC I) remains blocked. The Master 128 now has its own
65C12/MOS 3.20/BASIC IV loader, labelled firmware roles and isolated runner,
but remains blocked until its separate, permitted-ROM real execution test
passes. Electron has different ULA/timing/keyboard hardware and uses its own
core, firmware roles and native loader.

See `tests/ELECTRON-ROM-TESTING.md` for Electron's separate core/firmware
rights audit and real output and browser checks.

## Rights

Core source: https://github.com/mattgodbolt/jsbeeb at
`4a8f2979d6d57309d8b07e69ebfeb5b5ed1a833e`, GPL-3.0-or-later.
The distributed dependency closure, source modifications and COPYING are in
`batoco-editor/third-party/jsbeeb/`; see its INTEGRATION.md for the audit,
including the stale MIT wording in the upstream README at this revision.

Firmware is a separate rights question. A GPL emulator is not a licence for
the Acorn ROMs accompanying its repository. The
[BBC Lives FAQ](https://archive.retro-kit.co.uk/bbc.nvg.org/faq.php3.html#roms)
states that Acorn did not permit the ROMs outside its hardware; its comment
that nobody seems to care is **not permission**. The
[BBC Micro Games ROM page](https://www.bbcmicrogames.com/roms.html) likewise
warns that the ROMs remain copyrighted. Neither source establishes a grant.
No manufacturer images have been copied from those sources for this task.
The user-provided files are used only as separate local test inputs.
Their supply for this test is not a licence to redistribute them; no broader
rights or independent verification of the user's permission are asserted.

Test input fingerprints (SHA-256; provenance, not an upload whitelist):

| Role | Size | SHA-256 |
| --- | --- | --- |
| OS 1.2 | 16384 | `2d9fea69017864f6962704481829f95fee08446c8c3a13826d5d4e44000ac9de` |
| BASIC II | 16384 | `45bd55dc0f6f0f8f1fe9e2481de7def206565eec8f600ba3068b849ca4132079` |

Use only separately supplied matching images with permission covering their
test use. Do not treat a filename, role, byte count, public download,
ownership assumption, or the emulator's source licence as such permission.
User-uploaded ROMs are excluded from Git and the downloadable editor.
No ROM fetcher, embedded firmware, prebuilt machine snapshot or synthetic
replacement BASIC is distributed.

## Checks requiring no original firmware

    node tests/bbc-core.mjs
    python tests/bbc-prepared.py
    php tests/new-targets.php
    php tests/editor-backend.php
    python tools/build-download.py

The synthetic test executes a small original 6502 test program, checks
native BBC line lengths/order/terminators, offset views, memory limits,
program injection, keyboard queuing, cancellation and stopped-machine
cleanup. The browser test checks separate labelled ROM sizes/storage,
role-isolated reuse, paired `.bbc`/`.uef` ZIP and native Run payload,
blocked model gates, focus, disposable-iframe reopen/cancel, subfolder PHP
and local-only browser requests. **None proves real BBC BASIC execution.**

## Real execution test

Place permitted matching images outside the application and source control:

- `os12.rom`: separate 16 KiB BBC Model B OS 1.2.
- `basic2.rom`: separate 16 KiB BBC BASIC II.

Then run:

    python tests/bbc-run.py /path/to/permitted-roms --permission-note "Permission covering test use"

This test has no download or synthetic fallback. It builds actual BASIC
using the bundled converter, installs the native `.bbc` at `$1900`, verifies
the complete unchanged listing in RAM and exercises real MODE 7, arithmetic,
FOR/NEXT, IF, PRINT and a `?&4000` write. It captures the real MOS output
vector, checks `BBC PASS 15` and a nonblank emulated framebuffer, with all
browser requests restricted to the self-contained subfolder.

The native file has no address header. With no DFS firmware, OS 1.2 normally
boots at PAGE `$0E00`; the loader sets PAGE to BATOCO's Model B `$1900` and
sets TOP/VARTOP after the token stream. It waits for the OS 1.2 editor loop
and types `RUN` through the emulated keyboard. This is direct native-file
loading, **not verification of UEF cassette playback**. Downloads retain
both original outputs unchanged.

The test also exercises actual Run through the editor with role uploads,
saved-role isolation and reuse after reload, focused keyboard input,
close/reopen and boot cancellation. Test output and an emulated-screen
capture are written only as ignored development results.
`jsbeeb` / `bbc-model-b-os12-basic2` / `bbc` is enabled for BBCMICRO.
Keep BBCMODELA disabled until separate firmware-backed tests pass. BBCMASTER
has its own separately verified four-ROM path. A test script existing is not evidence it passed; any future
core/loader change must rerun the real test with permitted matching inputs.

The editor runtime needs only default PHP/XAMPP and a modern browser.
Python, Chromium/Playwright and Node are development checks only.

## BBC Master 128 — separate BASIC IV Run

The editor uses jsbeeb's exact `BBC Master 128 (DFS)` model: CMOS 65C12
opcodes, Master memory/IO mapping, Master SWRAM layout, WD1770 controller and
the upstream `master/mos3.20` profile. The loader does not ask jsbeeb to fetch
firmware. It installs separate 16 KiB user ROMs in the verified Master layout:

| Editor role | Firmware role | Master location |
| --- | --- | --- |
| `bbcmastermos320` | MOS 3.20 | OS address space |
| `bbcmasterterminal` | Terminal 1.20 | sideways slot F (15) |
| `bbcmasterbasic4` | BASIC 4.00 | sideways slot C (12) |
| `bbcmasterdfs` | Acorn 1770 DFS 2.45 | sideways slot 9 |

The Master CMOS DFS override is retained. The dedicated iframe mounts a UEF
cassette with jsbeeb's cassette reader, waits for the BASIC IV prompt, then
types `CHAIN ""`. Generated Run uses the paired UEF output; **Load Master UEF
cassette** also accepts a local UEF file. The separate **Load Master DFS disk**
action accepts user-provided 40- or 80-track `.ssd` and `.dsd` images, validates
the on-disk catalogue, lets the user select an entry, mounts the image
read-only in drive 0 and types `CHAIN` for the selected DFS path. It does not
change the native `.bbc` Run path or load a disk from the network. Paired
`.bbc`/`.uef` downloads stay unchanged.

These labels and lengths neither identify nor license ROMs. The user supplied
the four exact images and confirmed permission for local emulator testing. That
permission is not a redistribution licence: ROMs stay outside Git and editor
downloads, and no firmware from a public archive or dependency closure is used.
The earlier BASIC 4r32 image did not reach the prompt and was discarded as
incompatible test evidence; the separate BASIC 4.00 image was used for the
prior native-loading test. That result does not verify UEF playback.

Firmware-free checks:

    node tests/bbc-master-core.mjs
    python tests/bbc-master-prepared.py
    php tests/new-targets.php
    php tests/editor-backend.php
    python tests/editor-http.py

The synthetic loader check covers the exact Master model properties, firmware
slot map including DFS slot 9, UEF and DFS catalogue validation, ACIA cassette
playback, read-only SSD/DSD mounting, selected `CHAIN` command, boot prompt
contract and stopped-machine cleanup. The browser check covers four separate
role uploads and persistence, role isolation, user-selected cassette and DFS
file loading, intact paired ZIP, offline subfolder assets, keyboard focus,
close/reopen and cancellation. Synthetic firmware and images do not establish
real BASIC IV disk execution.

With the four permitted images kept outside the project, run:

    python tests/bbc-master-run.py --mos-rom /path/to/mos3.20.rom \
      --terminal-rom /path/to/terminal.rom --basic4-rom /path/to/basic4.rom \
      --dfs-rom /path/to/dfs.rom --permission-note "Permission for emulator testing"

This builds actual BATOCO BBCMASTER BASIC IV output and checks the exact ROM
slot map, 65C12 model, boot prompt, cassette loading, arithmetic, screen mode,
RAM write and framebuffer. It then waits for the program to return to BASIC
and confirms the BASIC IV-specific `EDIT 40` command enters the line editor.
This is the real-ROM verification for the cassette path; it has not been run
in the current workspace because the external ROM files are not present. ROM
labels or firmware-free checks alone are not compatibility evidence.
