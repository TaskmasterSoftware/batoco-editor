# CPC Run verification

Run from the repository root:

    python tests/cpc-run.py /path/to/permitted/test-roms
    python tests/cpc-audio-controls.py

The first test needs the permitted CPC ROM files described below. The second
checks audio activation, mute and cleanup using synthetic firmware and needs no
ROM files. Both browser tests require development-only Python Playwright and Chromium.
The **downloaded editor does not**: it runs using ordinary PHP sessions and
static JavaScript in a default XAMPP folder, including a URL subfolder.
No Node, compiler, package installation, optional PHP ZIP extension, remote
service, special cross-origin headers or online asset is required.

## Core and firmware rights are separate

Core: ZX84 revision `230ea149ab18a37b4de62dd5641e3bcac458ff22`,
https://github.com/damieng-zx/zx84 , MIT with the included third-party notices.
The CPC dependency closure is retained as source alongside the prebuilt
browser module. It contains no manufacturer firmware or font pack.
Hardware reference citations in the CPC code are not imported emulator
binaries or embedded ROMs. The source input manifest records the closure.

Test firmware was obtained separately from
https://github.com/ColinPitrat/caprice32/tree/master/rom .
This is **not** treated as GPL-covered firmware merely because it accompanies
an open-source emulator. The rights statements are in the archived
[Amstrad ROM permissions thread](https://groups.google.com/g/comp.sys.amstrad.8bit/c/HtpBU2Bzv_U/m/HhNDSU3MksAJ):

- Cliff Lawson, Amstrad, 1999-08-31: Amstrad permits emulator use, retaining
  copyright, but expressly distinguishes Locomotive's rights to CPC BASIC.
- Howard Fisher, LocoScript Software, 1999-09-01: unmodified CPC BASIC may
  be provided for CPC emulators on a non-profit basis; distributors must
  request formal permission.

Here the unmodified images are used only as separate local, non-profit test
inputs, with original notices intact. They are **not distributed** in Git,
the app, deployment assets or the editor ZIP; no download/fetch facility for
them is included. Users must supply ROMs they have permission to use.
Do not use these statements to justify bundling CPC BASIC or charging for it.

Test input fingerprints (SHA-256; provenance, not a user-upload whitelist):

| File | Size | SHA-256 |
| --- | --- | --- |
| cpc464.rom | 32768 | `00960d9bf75b2b90856c970f1aa078e1e2aa028b2c104f1dded0262f5d37b15e` |
| cpc664.rom | 32768 | `1fcb20cf169f170774bf94954db9372c95edd038a5cb8e5199774552b93f8747` |
| cpc6128.rom | 32768 | `31c3668c67bea027dab698ece233c9434d9324f9ba7dac84db58f400b6689562` |
| amsdos.rom | 16384 | `ea65e0fb44ee93ede4b6c507509b7e5ddf497fb7155023bea91ef229469fa04d` |

The 32 KiB system images have the 16 KiB OS followed by the 16 KiB BASIC
image; a 48 KiB disk-model image may append the 16 KiB AMSDOS ROM. The test
splits combined inputs only in memory. Alternatively, provide separate 32 KiB
system images and a shared 16 KiB `amsdos.rom`. The UI requires separately
labelled 16 KiB roles and saves each under its explicit model/role prefix.
Equal size, equal version, or a label does not establish firmware compatibility.

## Scope

The test copies the distributed editor into a temporary folder with no ROMs,
serves it under `/editor/`, and blocks every browser request outside that
folder. It builds actual BASIC using the bundled PHP converter and runs the
resulting multi-block CDT, unchanged, through each exact machine's cassette
firmware, using ZX84's instant CAS READ trap rather than RAM injection.

Checks include distinct 64/64/128 KiB configurations, disk-controller
presence, BASIC 1.0 arithmetic/FOR/NEXT/IF/POKE/PRINT, BASIC 1.1 FILL/FRAME,
visible `CPC PASS 15`, a RAM side effect, non-silent AY samples from generated
`SOUND` code, and the full loaded listing. The browser test also exercises the
user-gesture sound toggle, mute, and audio cleanup on close. Disk tests build
native DSK output with the bundled converter, mount it through ZX84's CPC media
and FDC services, and execute the named AMSDOS BASIC file with the exact
machine's BASIC ROM. CPC464 is tested in both configurations: cassette mode has
no FDC, while selecting the optional DDI-1 loads a separate user-supplied
AMSDOS ROM and enables DSK Run. Tests check actual FDC activity, disk-backed
listing and output, exact RAM model, and unchanged DSK bytes.
Malformed and offset-view cassettes, cancellation, role-specific upload size,
saved-role isolation/reuse, download-only format gating and iframe
close/reopen are also checked.

This establishes generated BASIC cassette execution and non-silent generated
`SOUND` output on all three exact CPCs, plus generated BASIC DSK execution on
CPC664/6128 and CPC464 with DDI-1 selected; it does not establish complete CPC
hardware/game compatibility.
WAV, raw and AMSDOS
single-file execution are not advertised; their downloads remain available.
Other ROM languages/revisions and real-time pulse-only cassette loading
have not been certified by this test.
