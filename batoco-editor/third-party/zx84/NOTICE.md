# Prepared ZX84 cores

Upstream: https://github.com/damieng-zx/zx84
Revision: 230ea149ab18a37b4de62dd5641e3bcac458ff22
Copyright (c) 2025–2026 Damien Guard. MIT licence: LICENSE.
Additional notices are reproduced in full in THIRD_PARTY.md.

Only the dependency closure of the VIC-20, Plus/4, C128, ZX80, ZX81, CPC and Spectrum-family cores
classes is included. Existing upstream source files under src/ are unmodified;
Batoco adds the distinct monochrome/colour Lambda implementation under machines/lambda/.
Batoco's entry.ts
exports exact core factories; it does not treat related machines as aliases.
The prebuilt browser module is assets/emulator/zx84/cores.js.

No machine firmware, font packs, games, library databases, cloud services,
SolidJS application, or external ROM-fetching host is included. These classes
can be constructed and stepped without an application server beyond PHP's
ordinary static file serving. Node and esbuild are development tools only;
the downloaded editor never compiles TypeScript or needs npm.

**Enabled Run adapters:** Spectrum +3, ZX80 and ZX81. The +3 native +3DOS
disk loading and BASIC output use permitted test-only firmware. ZX80 and ZX81
native program loading, RUN-key startup and BASIC output use matching ROMs
used with the rights holder's permission. None of this test firmware is
distributed.
Monochrome Lambda 8300 Run uses Batoco's separate machine implementation with
the upstream Z80 and physical keyboard matrix. It passed real user-supplied
firmware tests for calculated output, FOR/NEXT, framebuffer characters and
keyboard INPUT. It neither redistributes those BASIC/character ROMs nor copies
EightyOne or JSZeddy code. It is BASIC-oriented, not cycle-perfect, and does not
implement sound, printer output, cassette recording or game-specific video
tricks. The separate colour model adds the colour ROM startup, attribute RAM,
INK/PAPER/BORDER and an eight-colour conventional RGB palette. Real-ROM tests
verify all eight ink/paper colours, border pixels, calculations, loops and
keyboard INPUT. This is not an analogue hardware palette calibration.
See tests/LAMBDA-ROM-TESTING.md in the source repository.

Batoco's Lambda cassette input reuses the bundled RIFF/WAVE reader and presents
sample-timed levels on FE bit 7. Both supplied ROMs decode WAV recordings using
their own LOAD routines, without fast traps or memory injection. Cassette
controls and PCM/float WAV input are included. Both Lambda ROMs also generate
BEEP/key-click and SOUND/MUSIC speaker toggles on F5. The optional browser audio
output requires an explicit user gesture. Cassette recording, saving tapes and
audible tape-monitoring are not included.
The Spectrum-family core contains TS2068/TC2068 and TC2048 hardware variants.
TS2068 firmware-backed TAP/TZX BASIC tests passed in both PAL and NTSC modes;
the distinct TC2048 and TS1500 models also passed their own permitted-ROM BASIC
tests. TC2048 uses TAP/TZX and TS1500 native P images with built-in 16 KiB RAM.
TK85, TK90X and TK95 remain download-only despite successful related-core BASIC
diagnostics: their exact ROM mapping/hardware has not been implemented. Their
core factories explicitly expose development scaffolds only, not Run adapters.
No firmware images were added to the dependency closure or distributed bundle.
VIC-20 and Plus/4 Run are enabled only for their exact PRG containers. Separate
permitted firmware tests verify unexpanded VIC-20 output at $1001 below $1E00
and Plus/4 BASIC 3.5 output at $1001. Their role-labelled ROMs are not
distributed. C128 remains a prepared core with Run disabled until its own
firmware-backed BASIC 7 checks pass. Synthetic CPU/frame tests alone do not
prove that a generated BASIC file loads and executes with correct firmware.

CPC464, CPC664 and CPC6128 CDT Run passed separate firmware-backed tests:
BASIC 1.0 on the 64 KiB 464, and BASIC 1.1 on the 64 KiB 664 and 128 KiB 6128
(both with AMSDOS). CPC664/6128 DSK Run loads generated BATOCO AMSDOS files
through each exact model's built-in FDC. CPC464 DSK Run is separately verified
with its optional DDI-1 selected and a user-supplied AMSDOS ROM; otherwise it
remains cassette-only. No models are aliased. The additional
CPC source closure was audited: the CRTC, Gate Array, PPI, keyboard, cassette,
memory, FDC services and OCR contain code and hardware tables, not ROM bytes.
Descriptor ROM paths are inert metadata; this integration never supplies an
upstream ROM-fetching host, calls prepare(), or fetches those paths.
The native CDT path uses the ROM's cassette loader with instant CAS READ
support. Test-only unmodified firmware is not included in the source, browser
bundle or editor ZIP. See tests/CPC-ROM-TESTING.md in the repository.

Rebuild from this directory with esbuild (tested with 0.25.4 and 0.28.2):

    esbuild entry.ts --bundle --format=esm --platform=browser --minify --alias:@=./src --outfile=../../assets/emulator/zx84/cores.js

The original dependency input list is in source-inputs.json. No unrelated
upstream assets should be added when refreshing this subset.
