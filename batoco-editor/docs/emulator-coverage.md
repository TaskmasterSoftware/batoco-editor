# Browser emulator coverage

## Available now

| Target | Run format | Emulator | Required user firmware |
| --- | --- | --- | --- |
| Spectrum 48K | TAP | JSSpeccy 3.2, GPL-3.0 | 16 KiB 48K ROM |
| Timex TS2068 / TC2068 | TAP/TZX; NTSC or PAL timing | ZX84, MIT plus included dependency notices | Separate 16 KiB HOME and 8 KiB EXROM; combined 24 KiB upload supported. Verified with TS2068 firmware in both timing modes |
| Timex Computer 2048 | TAP/TZX | ZX84 TC2048 / SCLD | Separate 16 KiB TC2048 ROM; native tape loading and calculated BASIC output verified |
| Timex Sinclair 1500 | Native `.p` at $4009 | ZX84 TS1500, built-in 16 KiB RAM | Separate 8 KiB TS1500 ROM; calculated BASIC output verified |
| Commodore 64 | BASIC PRG at $0801 | c64js, MIT | 8 KiB BASIC, 8 KiB KERNAL, 4 KiB characters |
| VIC-20 | Unexpanded BASIC PRG at $1001, below $1E00 | ZX84, MIT plus included dependency notices | 8 KiB BASIC, 8 KiB PAL KERNAL, 4 KiB characters |
| Plus/4 | BASIC 3.5 PRG at $1001 | ZX84, MIT plus included dependency notices | Four matching 16 KiB ROMs: PAL KERNAL, BASIC 3.5, 3-plus-1 low/high |
| Spectrum +3 | +3DOS BASIC, wrapped in a native disk for Run | ZX84, MIT plus included dependency notices | Four matching 16 KiB pages: editor, syntax, +3DOS, 48K BASIC |
| ZX80 | Native `.o` at $4000 | ZX84, MIT plus included dependency notices | Matching 4 KiB ZX80 BASIC ROM; 16 KiB RAM pack |
| ZX81 | Native `.p` at $4009 | ZX84, MIT plus included dependency notices | Matching 8 KiB ZX81 BASIC ROM; 16 KiB RAM pack |
| Lambda 8300 monochrome | Native Lambda `.p` or WAV through ROM LOAD; speaker BEEP/SOUND/MUSIC | Distinct Lambda implementation using ZX84's Z80 and physical keyboard matrix | 8 KiB Lambda BASIC ROM and separate 512-byte character ROM; 16 KiB RAM expansion |
| Lambda 8300 Colour | Native Lambda `.p` or WAV through ROM LOAD; speaker BEEP/SOUND/MUSIC; 1 KiB colour RAM | Separate colour model in the Lambda implementation | 8 KiB colour BASIC ROM and separate 512-byte character ROM |
| CPC464 | CDT cassette, BASIC 1.0, 64 KiB | ZX84, MIT plus included dependency notices | Separate matching 16 KiB OS and BASIC 1.0 |
| CPC664 | CDT cassette and DSK disk, BASIC 1.1, 64 KiB | ZX84, MIT plus included dependency notices | Separate matching 16 KiB OS, BASIC 1.1 and AMSDOS |
| CPC6128 | CDT cassette and DSK disk, BASIC 1.1, 128 KiB | ZX84, MIT plus included dependency notices | Separate matching 16 KiB OS, BASIC 1.1 and AMSDOS |
| BBC Micro Model B | Native `.bbc` at $1900, BBC BASIC II, 32 KiB | jsbeeb 1.9.1, GPL-3.0-or-later | Separate matching 16 KiB OS 1.2 and BASIC II |
| Acorn Electron | UEF cassette, BBC BASIC II, 32 KiB | ElkJS, GPL-2.0, isolated iframe | Separate matching 16 KiB Electron OS and BASIC II |

C64 boots to BASIC READY, copies the actual converter's PRG bytes into RAM,
updates BASIC pointers and queues RUN. Each run gets a fresh iframe, including
fresh RAM and keyboard handlers. Closing during startup cancels it.
C64 SID sound and disk drives are not supported. D64 and raw remain downloads.
This is an early emulator core, not a claim of full C64/game compatibility.

VIC-20 Run is limited to unexpanded BASIC PRGs at `$1001`, below the `$1E00`
screen-RAM boundary. A permitted user firmware set ran a BATOCO-generated
`PRINT` loop on the exact VIC-20 core. Raw output and expanded-memory layouts
remain download-only/unsupported. Firmware is never bundled.

Plus/4 Run accepts BASIC 3.5 PRGs at `$1001`. A matching user firmware set
produced BATOCO `PRINT` output on the exact Plus/4 core. All four ROM roles
remain separate, and raw output stays download-only. Firmware is never bundled.

The ZX80 and ZX81 receive their native memory images, then the isolated runner
enters the `RUN` keyword through each ROM's keyboard matrix. Their firmware-
backed tests verify actual BATOCO `PRINT` output on the exact model. Other
containers remain download-only. Test ROMs are never bundled.

### BBC Model B — verified native BASIC Run

A local GPL-3.0-or-later jsbeeb source closure and disposable browser runner
support the **32 KiB BBC Model B with OS 1.2 and BASIC II**. Separate
16 KiB ROM roles are available in Manage ROMs; saved names and selections
remain distinct from each other and every other machine. No Acorn firmware,
ROM fetcher or external package is included. The downloaded folder runs
these JavaScript source modules directly, without compilation or installation.

The native `.bbc` loader validates BASIC record boundaries, ordered line
numbers and the final marker before copying at BATOCO's `$1900` Model B
address. The paired `.bbc`/`.uef` ZIP remains unchanged; a separate native
Run payload prevents passing ZIP bytes to the machine. UEF playback, disk
access and sound are not claimed.

The user supplied matching images in response to the request for permitted
emulator-test firmware. Real BATOCO output printed `BBC PASS 15` after MODE 7,
FOR/NEXT, arithmetic and IF, and wrote the expected RAM marker.
See `tests/BBC-ROM-TESTING.md` in the source repository for separate
core/firmware rights and reproducible real execution and browser checks.
Model A and Master remain separately blocked; a Model B result does not enable
them. Sharing BBC BASIC syntax is not hardware equivalence.

### BBC Master 128 — separately verified BASIC IV Run

Master has a dedicated jsbeeb loader and iframe for the exact Master 128 CMOS
65C12 hardware and MOS 3.20. Four independently supplied 16 KiB ROM roles are
mapped to their actual system positions: Terminal in slot F, BASIC 4.00 in
slot C and 1770 DFS 2.45 in slot 9, with MOS in the OS region. Generated and
user-selected UEF cassettes mount through jsbeeb, and the runner types
`CHAIN ""`. Firmware-free tests cover cassette validation and playback,
offline subfolder use, cancellation, paired downloads and runner lifecycle.
The real-ROM BASIC IV test now exercises generated UEF execution, arithmetic,
screen mode, RAM writes and `EDIT 40`; it must be rerun with permitted Master
firmware to confirm the cassette path. Master verification is separate from
Model B. The paired `.bbc` and `.uef` downloads are unchanged; sound and disk
access are not provided.

The user supplied all four images and confirmed permission for emulator
testing. Firmware is not included in the project or downloads, and testing
permission does not establish redistribution rights. An earlier BASIC 4r32
image failed to reach the prompt and was not used as compatibility evidence.
See `tests/BBC-ROM-TESTING.md` for the role map, rights notes and repeatable
real-ROM command.

### Acorn Electron — UEF cassette Run

Electron Run uses a separate GPL-2.0 ElkJS core and isolated iframe, not the
Model B adapter. The test used separately supplied Electron OS and BASIC II
ROMs, required permission for their use, and left both files outside the
project and downloads. The runner mounts the generated `.uef`, waits for the
Electron OS's BASIC vectors, types `CHAIN ""` through the Electron keyboard,
and feeds UEF cassette bytes through Sheila's cassette register and receive
interrupt. Its larger BASIC program crosses multiple 256-byte UEF data blocks;
the real BASIC output confirms a marker stored after the first block. The test
also confirms the block payloads reconstruct the unchanged paired `.bbc`
program. Real BATOCO output, keyboard input, screen-mode changes and RAM
contention passed. The real-ROM test also exercises FE06/FE07 tone output,
checks the oscillator frequency and mute control, and verifies audio cleanup.
Sound starts from Run; the paired `.bbc` and `.uef` download is unchanged.
Disk access is not supported. See
`tests/ELECTRON-ROM-TESTING.md` for the rights audit and repeatable checks.

## Remaining emulator and Run work

The exact C128 core is distributed locally, with corresponding source and
notices. It comes from
[ZX84](https://github.com/damieng-zx/zx84), pinned to revision
230ea149ab18a37b4de62dd5641e3bcac458ff22. Its main licence is MIT;
all additional notices accompany the source in third-party/zx84.

The dependency closure is bundled into a standalone browser ES module. It
does not include machine ROMs, remote ROM fetching, fonts, hosted services,
games or the original SolidJS UI. The downloaded application needs no npm,
TypeScript compiler, special headers or build tool.

`createPendingRunCore(id)` constructs those exact machines, the verified
ZX80/ZX81 models, the separately verified Spectrum +3 (`zx128kplus3`) and exact
Timex-family models already represented by the Spectrum core. It does not
advertise a Run adapter for any of them solely because its constructor exists.
Synthetic firmware tests execute a real frame in every core. That verifies
core construction, CPU stepping, ROM installation and local dependency
resolution, **not** BASIC compatibility or a completed Run integration.

The remaining work is ordered by the current roadmap: **Timex, Commodore,
BBC family, then other micros**. ZX80/ZX81 and both Lambda 8300 models are
already verified and available; they are not new roadmap gaps.

| Priority | Target | Remaining work before Run can be enabled |
| --- | --- | --- |
| 1 — Timex | TS2068/TC2068 follow-on checks | TAP/TZX Run is available with TS2068 firmware tested in both timing modes, including ON ERR and one explicitly enabled AY tone sequence. A separate TC2068 ROM, other sound features and other Timex model profiles need separate verification. |
| 2 — Commodore | PET BASIC 2 | Establish an offline core's redistribution terms and firmware separation; then verify a labelled, matching BASIC 2 set and real $0401 PRG execution. |
| 2 — Commodore | PET BASIC 4 / CBM | Establish an offline core's redistribution terms and firmware separation; then verify a separately labelled, matching BASIC 4 set, its extensions and real $0401 PRG execution. |
| 2 — Commodore | C128 | Six-ROM storage, native $1C01 loader and isolated runner are prepared; verify BASIC 7 output and C128 mode with permitted matching firmware. |
| 3 — BBC family | BBC Model A | Add the exact Model A hardware and BASIC I firmware path; Model B results do not establish Model A compatibility. |
| 4 — Other micros | NF300 | A separate firmware role and `.p` loader scaffold exist; exact hardware and READ/DATA/RESTORE execution remain unverified. Do not treat ZX81 or Lambda firmware as equivalent. |
| 4 — Other micros | Acorn Atom | Add an emulator adapter and verify BASIC execution against matching, permitted Atom firmware. |
| 4 — Other micros | MSX1/2 | Add emulator adapters and verify supported BASIC output against each target's firmware. |
| 4 — Other micros | Oric-1/Atmos | Add emulator adapters and verify each target's BASIC and firmware requirements. |
| 4 — Other micros | Atari BASIC and model variants | Add exact target-specific Run adapters and verify each selected BASIC revision and model. |
| 4 — Other micros | Spectrum Next | Resolve converter output first: NEXT currently uses ZX81 token tables, so it is not valid Next BASIC. |

The same matrix is exposed in Help and the selected machine's Run explanation.
Core preparation alone never implies that Run is available.

## Newly added converter targets

Acorn Atom, MSX1/2, Oric-1/Atmos, Atari BASIC A/B/C and the Atari model
variants are download-only. No adapter or firmware-backed BASIC execution is
claimed for these targets. Their Help entries show blocked Run status; existing
verified adapters are unchanged. Generic Atari 800XL builds also remain
disabled until the user selects the explicit Revision B or Revision C target.

CPC464/664/6128 have verified CDT Run on their separate hardware models.
CPC664/6128 mount BATOCO DSK output through their exact AMSDOS and uPD765A
services. CPC464 can run DSK output after the user selects its optional DDI-1
and supplies a separate AMSDOS ROM; without that option its hardware remains
cassette-only. Each disk path receives the native `RUN"filename"` command and
loads through the exact model's BASIC and AMSDOS firmware. The cassette path
remains unchanged and uses ZX84's instant CAS READ support (no RAM injection or
ROM patches). The isolated runner acknowledges startup only after BASIC lines
are present.
CPC AY sound is available after the user enables it in the runner; the same
control mutes it. Audio is closed with the runner. AMSDOS `.bas`, raw and WAV downloads are unchanged and
do not advertise Run. Each saved CPC firmware filename includes its machine
and role; the picker never offers another CPC model's or role's same-size ROM.
Size and role labels are not proof that a user selected a compatible ROM.
See `tests/CPC-ROM-TESTING.md` in the source repository for test evidence,
firmware rights and reproduction instructions. No firmware is distributed.

### Timex Run and ZX81-derived clones

TC2048 and TS1500 now have distinct converter targets, firmware roles and Run
paths. TC2048 uses its own Spectrum-compatible ROM and SCLD model, not the
2068's extended BASIC/EXROM configuration. TS1500 uses the ZX81-compatible
token set with built-in 16 KiB RAM and NTSC timing. Both passed matching-ROM
calculated BASIC tests.

The related Microdigital TK85, TK90X and TK95 have separate download targets and
ROM folders, but **Run remains disabled**. Each supplied ROM produced a BASIC
calculation on a related core; that is not sufficient evidence of exact model
support. TK85 needs its extra 2 KiB ROM mapping; TK90X/TK95 need accurate timing,
ULA behavior and dialect-extension verification. Completion and syntax advice
cover only their standard compatible BASIC subset. See
`tests/TIMEX-MODELS-ROM-TESTING.md` in the source repository for test scope.

The bundled ZX84 Spectrum model implements the TS2068/TC2068 SCLD, Timex
screen modes and the 24 KiB HOME+EXROM memory arrangement. Its `ts2068` model
uses NTSC timing for TS2068 and PAL timing for TC2068; the Run view
offers both standards. `TIMEX` has its own labelled 16 KiB HOME and 8 KiB
EXROM roles and accepts converter TAP/TZX through the model's cassette service.
The picker also splits a combined 24 KiB HOME-then-EXROM upload at the HOME
prompt. The loader arms the exact Timex 2068 ROM key-wait path, waits for all
cassette blocks and a BASIC listing, then enters RUN through the keyboard.
Run is enabled for TAP/TZX following local user-authorized tests with a
TS2068 ROM: PRINT, calculated A=42, ON ERR GO TO and ON ERR RESET passed in
PAL and NTSC modes. This is not verification of separate TC2068 firmware,
every Timex extension, sound or full game compatibility. WAV/raw remain
download-only. The 16 KiB TC2048 is not a substitute for the 24 KiB image.
TS1500, TK85, TK90 and TK95 are also separate, unverified model profiles.
See `tests/TIMEX-ROM-TESTING.md` for reproducible checks and firmware handling.

Lambda 1 has a distinct monochrome implementation, with separate BASIC and
512-byte character firmware roles. Its fixed display starts at $407D, BASIC
starts at $4396, and the ROM's own INITIAL routine prepares the loaded program.
RUN is typed in full through the physical keyboard matrix. The renderer uses
the separate character generator with white-on-black output, not the ZX81 font.
See `tests/LAMBDA-ROM-TESTING.md` for evidence and reproduction.

Lambda 2 uses a separate colour model, matching ROM entry at $0F63 and
post-LOAD state, 1 KiB attribute RAM with its board mirrors and enable latch,
and an external character generator. The ROM's attribute-write pipeline is
accounted for so each character receives its own INK/PAPER rather than the
previous cell's colour. BORDER, calculations, loops, INPUT and all eight
ink/paper colours are tested against actual framebuffer pixels. The palette
uses conventional full-intensity B,G,R bit order, not calibrated analogue
hardware colours. Rendering is frame-based, not raster/cycle-perfect; cassette
recording and arbitrary ZX81/Lambda game compatibility are not claimed.

Both Lambda models have sample-timed WAV cassette input at the FE port's bit 7.
The CPU and unmodified ROM decode the actual signal; this is not a LOAD trap.
Generated WAV Run types `LOAD ""`, plays the recording, and types RUN only
after observing native ROM load completion. Transport EOF alone is not success.
The panel also imports recordings without sending them to PHP and provides
play/pause, rewind, eject and Reset & LOAD. Reset & LOAD clears emulator memory,
not the source editor. Imported tapes are not automatically run.
PCM 8/16/24/32-bit and float32 mono/stereo WAV at 8–192 kHz are accepted, up to
32 MiB/20 minutes. Stereo channels are averaged; phase-cancelled/silent or
malformed files fail explicitly without replacing the previous tape. Testing
covers generated native Lambda WAVs and inverted recording polarity on both
models. This does not certify arbitrary noisy recordings, ZX81 tape conversion,
turbo loaders, TZX/TAP import, SAVE, microphone capture or tape-monitor audio.

Both ROMs toggle the built-in speaker on reads from low port $F5. Edges are
timed against the 3.25 MHz CPU and mixed through ZX84's audio ring buffer and
DC-blocked beeper path. No BASIC commands are trapped: SOUND, MUSIC and
BEEP/NOBEEP keyboard clicks run in the supplied ROM. The `Lambda speaker`
control starts audio only after a user gesture; it has volume and mute controls.
There is no cassette recording or audible tape-monitor signal.

NF300 retains an unverified ZX81-based development scaffold; its
READ/DATA/RESTORE and Run remain unverified/disabled.
JSZeddy's manual documents Lambda and ZX80 modes
but also attributes its Z80/display work to JSSpeccy and SZ81; those mixed
provenance terms were not established here, so its code was not copied.

Real Timex, Lambda and NF300 tests need lawful, matching user-supplied images.
Do not obtain ROMs from emulator packages or upstream source archives unless
the specific firmware redistribution rights have been cleared. The PHP ROM
store accepts only the exact byte sizes for the named role and the download
builder excludes every uploaded `.rom` file.

### VIC-20 Run limits and test evidence

Manage ROMs can store and reuse separate VIC-20 BASIC (8 KiB), PAL KERNAL
(8 KiB) and character (4 KiB) images. Its selections are distinct from C64
firmware even though the file sizes are the same. The role picker does not
prove a ROM's identity or origin; use a matching set you have permission to use.

`assets/vic20-loader.js` validates a BASIC PRG's linked lines, load address
and end marker before installing any bytes. It accepts only the unexpanded
5 KiB VIC-20 layout, starting at $1001 and ending no later than $1E00 where
screen RAM begins. Expanded-memory layouts are not claimed as supported.
It copies the three user ROM images into the exact core's expected order
and queues the actual converter payload using that core's program loader.

The preparation helper returns a stopped core. The shared runner loads the
generated PRG, focuses the display, forwards keyboard input and cleans up on
close/cancel. A separate permitted firmware-backed browser test checks actual
BATOCO `PRINT` output, `$1001` loading below `$1E00`, role sizes, persistence,
focus, cancellation, subfolder HTTP and offline assets. The firmware test files
remain outside the application and release ZIP.

### Other prepared native loaders

Manage ROMs supports all the labelled Plus/4, C128, ZX80 and ZX81 roles
listed in `roms/README.txt`, separately from C64/Spectrum/VIC-20 selections.
`prepared-machine-loader.js` validates ROM roles and sizes before creating a
core. Plus/4 PRGs start at $1001 and stop before $FD00; C128 PRGs start at
$1C01 and stop before $FF00. C64-mode PRGs are rejected for C128. Linked-line
pointers, terminators and exact end markers are checked before injection.
ZX80 `.o` and ZX81 `.p` use their different load bases and post-load CPU states
in the upstream exact model, with an explicit 16 KiB RAM expansion. For these
two models the runner waits for the ROM editor, sends the native `RUN` keyword
and Enter through the focused keyboard matrix, and then announces startup.

The shared disposable-iframe runner renders the CPU's framebuffer, handles
only focused-canvas keys, releases held keys on blur and destroys its machine
on close. Sound is intentionally not enabled. C128 still needs genuine
firmware-backed BASIC, input and lifecycle checks; synthetic tests cannot
supply that proof.

### Spectrum +3 — verified native disk path

The +3 adapter uses the genuine `zx128kplus3` model, not Spectrum 48K/128K as
a substitute. It validates the converter's +3DOS BASIC header (signature,
version, checksum, lengths and type), program line structure and a 40 KiB
initial loader limit. The Run-only copy gets a first-line autostart if needed;
an explicit valid autostart is preserved. Ordinary downloads stay unchanged.

A local CP/M filesystem wrapper places the complete +3DOS file, named DISK,
on a 40-track, single-sided disk. The actual +3 boot menu's Loader reads this
through the emulated uPD765A disk controller. It is not a fabricated screen,
prebuilt snapshot, or TAP passed to the 48K adapter. All four user ROM pages
are required in labelled order. Sound is not enabled in this initial integration.

Developer tests use the four +3 pages from Debian `spectrum-roms` 20081224-5.
Its copyright record reproduces Amstrad's emulator-use permission. Amstrad
retains copyright; the package is non-free, not open-source firmware.
The ROMs are local test inputs only and are absent from source control and
the complete editor ZIP. See `tests/SPECTRUM-ROM-TESTING.md` in the repository.

### Evidence for remaining blockers

The preceding table is a coverage audit, not a claim of all-target execution.
As checked on 28 November 2026:

- VICE/libretro provides PET BASIC-family models but contains manufacturer
  ROM arrays under `include/embedded`. Its emulator licence does not clear
  those firmware arrays, and no ROM-free browser build has been integrated.
  [Masswerk PET](https://www.masswerk.at/pet/) is a browser candidate with
  separate BASIC 2 and 4 modes. Its credits say the rewritten implementation
  is by Norbert Landsteiner and describe the original Thomas Skibo code as
  used with kind permission; the page does not state redistribution terms for
  the rewritten implementation or establish rights for its Commodore ROM
  images. The hosted page is not a self-contained offline integration.
  Neither candidate is bundled. PET and CBM have no Run adapters or ROM-upload
  roles until a legally distributable, ROM-free implementation is selected
  and the exact, separately labelled user firmware requirements are verified.
  Then test actual BATOCO PRGs at `$0401` on both BASIC versions, including
  BASIC 4-only commands; do not treat a BASIC 2 result as evidence for BASIC 4.
- [MEGA65 Open ROMs](https://github.com/MEGA65/open-roms) documents C64/C65
  focus, not a verified VIC-20/Plus/4/C128 replacement. Its generic build
  targets a C64-compatible ROM layout and does not provide the native C128
  BASIC 7 or Plus/4 BASIC 3.5 images required here.
- The ZX80 and ZX81 original ROMs are identified as used with permission in
  [Spectrum for Everyone's Sinclair ROM repository](https://github.com/spectrumforeveryone/zx-roms/tree/main/zx80-81).
  John Grant, the rights holder, separately gave Andrew Owen permission to
  distribute these ROMs under an open-source licence. The local test copies
  are not bundled; see `tests/SINCLAIR-ROM-TESTING.md`.
- The converter's TIMEX extension set must be matched to exact Timex hardware,
  not TC2048/48K compatibility by assumption. A licensed firmware-backed
  extended-keyword test and exact model integration remain missing.
- [81-libretro's own README](https://github.com/libretro/81-libretro) lists
  Lambda among desktop EightyOne's machines, then explicitly says the
  libretro port supports **only ZX81 with 16 KiB RAM**. Its GPL licence and
  .p support do not establish Lambda, colour Lambda or NF300 compatibility.
  No exact redistributable browser integration and permitted firmware-backed
  execution proof was established for those three machines in this audit.
- NEXT remains blocked by the bundled converter's ZX81 token-table selection;
  correcting that dialect/output is upstream converter work, outside this task.

## Firmware and redistribution checks

- No original manufacturer ROM is included in source control or the download.
- ROM files saved by users are excluded by the download builder even when
  they are in the application's roms folder.
- C64 BASIC and KERNAL are the same size but are not interchangeable. The
  picker labels each role explicitly. A byte count cannot prove the role,
  origin or compatibility of a ROM.
- [VICE/libretro](https://github.com/libretro/vice-libretro) covers the other
  Commodore families, including PET, but its source contains manufacturer ROM
  arrays in include/embedded. Do not ship a prebuilt core without checking
  whether those arrays are embedded. A ROM-free build must require user ROMs
  and fail explicitly if they are missing.
- JtyOne derivatives are GPL-licensed ZX81 candidates, but their model or file
  extension alone is not evidence for ZX80, Lambda or NF300 compatibility.

## Verification and known gaps

`tests/c64-run.py` uses a separately supplied, matching MEGA65 Open ROMs set.
It verifies generated, multi-line quoted PRINT output, storage and reuse of
all three firmware roles, offline resources, cancellation and fresh reopens.
That test firmware is never bundled. Its unfinished BASIC reports NOT
IMPLEMENTED for numeric PRINT and FOR; it is not a full BASIC 2 regression
suite. Manufacturer-ROM compatibility and broader graphics/sound behaviour
have not been certified by this test.

`tests/prepared-cores.py` uses only synthetic firmware. Its passing result
does not certify BASIC execution. Separate permitted firmware-backed tests
verify VIC-20 and Plus/4 BASIC output, and exercise firmware reuse, focus,
close/cancel, offline resources, subfolder HTTP and ROM-free downloads. C128
remains disabled until its own six-role set passes those checks. Test ROMs are
not distributed.
