# Batoco Editor

A local-first BASIC workbench for the BATOCO converter. Edit source, open and
download text files, select a retro computer, and build real program, tape,
disk or audio files. No account or internet connection is required.

## Install in XAMPP

1. Use a current XAMPP package with **64-bit PHP 8.1 or newer** and Apache.
2. Download the editor ZIP and extract its `batoco-editor` folder into XAMPP's
   `htdocs` folder. On Windows this is commonly `C:\xampp\htdocs\batoco-editor`.
3. Start **Apache** in the XAMPP control panel. MySQL is not needed.
4. Open **http://localhost/batoco-editor/** in a modern browser.

Do not open the PHP file by double-clicking it. PHP must be served by Apache.
You may rename the folder; URLs are relative and support subfolder installation.
PHP needs its normal writable system temporary directory and session storage.
You do **not** need Node.js, npm, Composer, a database, shell execution, a separate
PHP process, a build step, a CDN, or network fonts. The embedded Spectrum
emulator runs from local files; Run needs the selected machine's ROM files you have
permission to use.

For a PHP-only development server (optional):

```
php -S 127.0.0.1:5000 -t batoco-editor
```

## Use

- **Open** reads a local BASIC text file; it does not upload or overwrite the
  original file on disk. CRLF, CR and UTF-8 BOM are normalized.
- **Import from library** opens an editable copy of a bundled `.bas` test
  program. All 50 BASIC files from the supplied Test_Files collection are in
  `library/`, including its `Games/` subfolder. Choose the correct computer
  and label mode before building; some files deliberately test error handling.
  Add your own `.bas` files under `library/` and reopen the picker to refresh it.
  Importing never changes the library file and asks before replacing unsaved edits.
- **Save source** downloads a text copy. Browser downloads do not overwrite an
  existing file automatically; use the browser's normal download controls.
- Select **Computer** and **Output format**. Changing machine keeps your source;
  it changes the highlighted vocabulary, reference list and available containers.
- **Build & download** sends your source to local PHP, tokenizes it with BATOCO,
  and downloads the binary. Errors and warnings appear in Build output.
- **Run in emulator** supports ZX Spectrum 48K TAP, Spectrum +3 DOS BASIC,
  Timex TS2068/TC2068 TAP/TZX/WAV/raw, TC2048 TAP/TZX/WAV/raw,
  TS1500 `.p`/WAV, C64 BASIC PRG, ZX80 `.o`, ZX81 `.p`,
  and CPC cassette and disk files.
  For Timex, choose PAL (TC2068) or NTSC (TS2068). Supply separate 16 KiB HOME
  and 8 KiB EXROM images, or upload a combined 24 KiB HOME-then-EXROM image
  at the HOME prompt; the picker saves both parts in `roms/timex2068/`.
  The ROM loads the tape and the editor types RUN automatically. Arithmetic
  and ON ERR GO TO / ON ERR RESET have been tested with user-supplied TS2068
  firmware in both timing modes. WAV loads through the cassette input; raw
  Run wraps the bytes in a temporary TAP header without changing the download.
  A TS2068 AY tone program is also verified;
  sound stays off until enabled in the isolated runner. A separate TC2068
  firmware set has not been verified, and other sound features are not claimed.
  all ROMs stay user-supplied.
  For CPC, select **CDT cassette** to load through the exact model's cassette
  firmware. CPC664 and CPC6128 run generated **DSK disks** through their
  built-in AMSDOS and disk controller. CPC464 DSK Run is available after
  selecting its optional DDI-1 and supplying a separate AMSDOS ROM; without
  it, CPC464 remains cassette-only. The editor types the native `RUN"…"`
  command.
  CPC464 uses BASIC 1.0 and 64 KiB RAM; CPC664 uses BASIC 1.1 and 64 KiB;
  CPC6128 uses BASIC 1.1 and 128 KiB. Manage ROMs asks for separate 16 KiB
  OS and BASIC roles (plus AMSDOS for DDI-1 CPC464 disk Run and the built-in
  disk models); no ROMs are supplied. CPC
  sound starts off and can be enabled or muted with the in-run control.
  CPC AMSDOS files, raw and WAV remain download-only.
  The +3 needs four matching 16 KiB ROM pages
  (editor, syntax checker, +3DOS and 48K BASIC). Its own ROM loads the newly
  generated BASIC file from a temporary +3 disk; no manual save/load is needed.
  The initial +3 loader accepts BASIC files up to 40 KiB. Sound is not enabled.
  The temporary disk and autostart copy do not change Build & download files.
  For
  C64, select matching BASIC (8 KiB), KERNAL (8 KiB) and character (4 KiB)
  ROMs through Manage ROMs; the picker asks for each role separately.
  C64 loads the generated PRG after boot and queues RUN automatically.
  C64 emulation uses MIT-licensed c64js in an isolated frame: this is an
  incomplete core, with no SID audio, disk-drive emulation or promise of
  full game compatibility. D64 and raw C64 files remain download-only.
  For Spectrum, Run attaches and
  automatically loads the built tape with instant loading (no loading stripes
  are required). Do not type `LOAD ""`. The Run copy starts BASIC at its first
  line unless the tape already specifies an autostart line; downloads are unchanged.
  Use **Manage ROMs** to upload a firmware image you have permission to use,
  or select a saved image. Uploads are placed under `roms/<machine>/` on the
  PHP server (your own computer with XAMPP), not in browser storage. You can
  copy `.rom` or `.bin` files into the matching machine folder; role-specific
  names such as `basic.rom` and `kernal.rom` keep same-sized C64 images distinct.
  The folder must be writable by PHP. See `roms/README.txt` for all folder and
  filename requirements. Remove ROMs by deleting their files. Size validation
  is not proof of compatibility. The
  bundled JSSpeccy 3.2 emulator and all runtime files are local; no network
  dependency is fetched. Build & download remains available for every supported
  machine and format.
  Help includes the coverage and outstanding requirements for all 45 listed targets.
  **Timex Computer 2048** has its own 16 KiB ROM role and TC2048/SCLD core:
  Run loads TAP/TZX/WAV or raw through that ROM. **Timex Sinclair 1500** has a
  separate 8 KiB ROM role, built-in 16 KiB RAM and native `.p`/WAV Run. Both
  were tested with permitted user-supplied ROMs and calculated BASIC output;
  firmware is not bundled.
  **Microdigital TK85, TK90X and TK95** are separate related-machine targets,
  not Timex 2068 aliases. They offer standard-compatible BASIC downloads and
  machine-specific ROM storage, but their Run buttons remain disabled.
  Related-core calculation tests are not proof of exact clone compatibility:
  the TK85's extra 2 KiB ROM and TK90X/TK95 timing, ULA and BASIC extensions
  still require model-specific work.
  The exact ZX80 and ZX81 cores load their own native memory images with an
  explicit 16 KiB RAM pack and enter the ROM's `RUN` command automatically.
  Use matching ROMs you have permission to use; the app does not bundle them.
  Monochrome Lambda 8300 Run uses its own fixed display and BASIC startup,
  with a separate 8 KiB BASIC ROM and 512-byte character ROM under `roms/lambda1/`.
  Native Lambda `.p` programs run with 16 KiB RAM; `RUN` is typed in full.
  Calculations, FOR/NEXT loops and keyboard INPUT were tested with the supplied
  Lambda firmware. Colour output and arbitrary ZX81 game compatibility are
  not supported in the monochrome model.
  **Lambda 8300 Colour** has its own verified Run option with separate colour
  BASIC and character ROM roles in `roms/lambda2/`. It supports INK, PAPER and
  BORDER with eight conventional RGB colours; this is not an analogue palette
  calibration. General game compatibility remains unsupported.
  NF300 Run remains disabled.
  Both Lambda models also support **WAV cassette input through their real ROM
  LOAD routines**. Choose WAV output and Run to play the generated cassette
  and type RUN after loading. The cassette panel can import local native Lambda
  WAV recordings, play/pause, rewind and eject. **Reset & LOAD** clears only
  emulator memory and types `LOAD ""`; it does not change your editor source.
  Imported tapes load without an automatic RUN. Cassette tape-monitor audio,
  recording and saving tapes are not implemented; Lambda speaker output is
  separate and described below.
  WAV import accepts uncompressed mono/stereo PCM (8/16/24/32-bit) or 32-bit
  float, 8–192 kHz, up to 32 MiB and 20 minutes. Recordings remain in browser
  memory and are not uploaded. Loading uses real cassette time, not a fast trap.
  Both models also emulate the ROM-driven built-in speaker. The `BEEP` and
  `NOBEEP` commands control keyboard clicks; `SOUND` and `MUSIC` play through
  the same speaker. Enable sound with the emulator's **Lambda speaker** control;
  audio is off at startup, volume is adjustable, and sound is local to the
  browser. This does not add sound to cassette recordings or tape monitoring.
  PET BASIC 2 and PET/CBM BASIC 4 remain download-only: neither the VICE
  firmware-containing source tree nor the Masswerk browser candidate has
  established offline redistribution and firmware terms for this editor.
  Their separate firmware-backed PRG tests have not been performed.
  VIC-20 Run is available for unexpanded BASIC PRGs only, using separate
  user-provided BASIC, PAL KERNAL and character ROMs. Its tested PRG loads at
  `$1001` and ends below `$1E00`; raw output remains download-only. Plus/4 Run
  is enabled for BASIC 3.5 PRGs at `$1001` with four matching user ROM roles;
  raw output remains download-only. C128 firmware can be saved and reused,
  but BASIC 7 execution remains unverified and Run stays disabled.
  Testers can open **Report an issue** to review the complete report, download
  it, or open a prefilled GitHub issue for this project. Nothing is sent until
  the tester reviews and submits the issue on GitHub; sign-in may be required.
  The editor does not add BASIC source, ROM filenames or ROM bytes to reports
  or submissions.
  BBC Model B Run uses a local GPL JavaScript core and separate user OS 1.2 /
  BASIC II ROMs, verified with actual converter output on the 32 KiB model.
  Native BASIC loads at $1900; sound, UEF playback and disks are unavailable.
  Electron Run uses its separate GPL-2 core and separate user Electron OS /
  BASIC II ROMs. It types `CHAIN ""` and loads BATOCO's paired UEF cassette
  through the emulated tape interface. Tone sound starts from Run and can be
  muted; disk access is unavailable.
  BBC Master Run uses its separate MOS 3.20, Terminal, BASIC IV and DFS ROMs
  to mount generated UEF cassettes. Use **Load Master UEF cassette** to select
  another local UEF file. Master and Model B use separate jsbeeb runners;
  paired BBC/UEF downloads are unchanged.
  See [emulator coverage](docs/emulator-coverage.md) for the full status.

  No copyrighted ROM is bundled. User ROMs are excluded from Git and the
  download builder (`python tools/build-download.py`, development only).
  Keep the editor on a trusted local server; it is not an authenticated
  public ROM hosting service. On hosted installations, saving a ROM sends
  it to that server, where filesystem access and permissions are your responsibility.
- **Keyword suggestions** are optional and use the selected machine's bundled
  converter vocabulary. Type a keyword prefix, use the arrow keys and Enter,
  or press `Ctrl/Cmd+Space` to request suggestions. Suggestions stay out of
  strings, `REM`, `DATA` and BATOCO directive lines; they are not a full parser.
- **Syntax check** runs when you change the computer, open source, change label
  mode, or pause after editing. It checks the active machine's conditional blocks,
  highlights suspect lines, and lists clickable warnings below the editor.
  Include/exclude groups and subtype directives use BATOCO's matching rules.
  The check combines common syntax rules and the bundled converter's diagnostics;
  it is not a complete interpreter or a guarantee that the program will run.
  Warnings never disable Build & download, and build messages remain separate.
  Machine vocabulary comes from the catalog; more detailed dialect rules can be
  added in `assets/syntax-rules.js`. All checking stays on your local installation.
- Select one or more BASIC lines and choose **Wrap selection for machines** to
  include them on one or more catalog machines. Partial selections expand to
  whole lines. BATOCO machine blocks cannot be nested.
- `Ctrl/Cmd+O`, `Ctrl/Cmd+S`, `Ctrl/Cmd+Enter` open, save and build. Tab inserts
  two spaces. Browser-reserved shortcuts may not be overridable.
- **Label mode** accepts BATOCO labels such as `@LOOP:` on their own source line
  and `GOTO @LOOP` in a statement. Leave it off for numbered BASIC.
- The **Language reference** lists keywords and directives from the bundled
  converter. **Show machine notes** opens original, editor-authored notes beside
  the source; the separate Help view explains the editor and repeats the current
  machine notes. The ZX Spectrum BASIC and Spectrum +3 manuals are also bundled
  as readable HTML with linked chapter/section contents and a contents filter,
  alongside the original text and redistribution notices. The HTML readers
  work offline and have print layouts; use the browser's Find command to search
  the full manual. Other machines continue to show
  the original editor notes. Neither view changes your program when opened or
  when you change computers. See
  [the manual rights record](docs/manual-redistribution-rights.md) for sources
  and the reason each candidate is or is not bundled.
- A browser-local draft is stored for this installation path where browser
  storage permits. This is not a substitute for downloaded backups. Clearing
  browser data or private browsing can remove it; replacement prompts protect
  edited source and page-close warnings remind you to keep a copy.

## Supported targets

- Spectrum / Timex / TC2048: TAP, TZX, WAV and raw program bytes. Timex 2068
  and TC2048 Run supports all four; raw Run uses a temporary TAP wrapper.
- TS1500: ZX81-compatible P images and WAV; both formats are supported by Run.
- TK90X and TK95: Spectrum-compatible TAP, TZX, WAV and raw bytes; TK dialect
  extensions remain unverified and Run remains disabled.
- TK85: ZX81-compatible P images and WAV; extensions remain unverified and Run
  remains disabled.
- Spectrum +3: +3DOS file (downloaded with a `.bas` extension).
- ZX81: P image or WAV.
- ZX80: O image or WAV.
- Lambda 8300 variants and NF300: P image or WAV.
- Commodore 64: BASIC V2, PRG, D64, raw program bytes. D64 builds support
  separate program and disk names.
- VIC-20: BASIC V2, PRG or raw program bytes (default PRG load address `$1001`).
- PET: BASIC 2.0, PRG or raw program bytes (default load address `$0401`).
- PET/CBM: BASIC 4.0, PRG or raw program bytes (default load address `$0401`).
- Plus/4: BASIC 3.5, PRG or raw program bytes (default load address `$1001`).
- Commodore 128: BASIC 7.0, PRG or raw program bytes (standard text-mode load
  address `$1C01`).
- BBC Micro Model A (BASIC I), Model B (BASIC II), BBC Master (BASIC IV) and
  Acorn Electron (BASIC II): a ZIP containing the tokenized `.bbc` program and
  `.uef` cassette image.
- Acorn Atom: a ZIP containing the ASCII-keyword BASIC memory `.bin` image and
  its `.uef` cassette image. This is Atom BASIC, not BBC BASIC.
- MSX1 and MSX2: a ZIP containing tokenized `.bas` and `.cas` cassette files.
  MSX cassette names are stored as six characters.
- Oric-1 (BASIC 1.0) and Atmos (BASIC 1.1): native Oric TAP or raw program data.
  Oric TAP is not a Spectrum TAP and must be loaded by an Oric-compatible reader.
- Atari BASIC revisions A/B/C; Atari 400, 800, 600XL, 800XL revision B/C,
  65XE, 130XE, 800XE and XEGS: a ZIP containing tokenized `.bas` and `.cas` files.
  The generic **Atari 800XL** entry is deliberately build-disabled: choose
  Revision B or C to match the machine's BASIC ROM.
- Amstrad CPC 464 (Locomotive BASIC 1.0), CPC 664 and 6128 (BASIC 1.1):
  AMSDOS `.bas`, headerless raw `.bin`, `.dsk` disk, `.cdt` cassette or WAV.
  CPC media uses the generated program filename; the Tape name field does not
  override CPC's embedded AMSDOS/cassette name.
- Except for verified CPC CDT, CPC664/6128 DSK, and BBC Model B native BASIC Run, these new families are **download-only**. Listing a target and generating
  its container does not establish firmware-backed execution compatibility,
  and no other new Run adapter or machine ROM is included.
- The Commodore lowercase option maps lowercase source text to the unshifted
  character set on every Commodore target. PET BASIC 2.0 and PET/CBM BASIC 4.0
  are separate targets. The converter also accepts `VIC-20` and `PLUS/4` as
  machine aliases; the editor lists their canonical names.
- Spectrum Next: **experimental and known incomplete** in this converter.
  Its ZX81 token table is not reliable for Next BASIC. Prefer Spectrum/+3 for
  compatible BASIC programs; the editor displays this limitation explicitly.

The converter also has existing Lambda autorun limitations. Outputs
should be loaded and started manually. This editor does not emulate hardware or
guarantee every valid BASIC dialect statement is accepted or every program runs.
Conversion errors are blocking; converter warnings remain visible with a download.
The original converter's tokenization is not a full BASIC syntax validator.

Source limit: 64 KiB, at most 4096 bytes per source line. WAV source limit:
8 KiB to bound audio generation. Generated downloads are capped at 64 MiB and
the HTTP conversion request is time limited. Prefer tape images for large programs.

## Privacy and local-use safety

Run this application on your own computer. **Do not expose XAMPP or this editor
directly to the public internet.** There are no user accounts, quotas or public
hosting controls. Conversion creates a random private directory in PHP's system
temporary storage, reads the result into the response, then removes source,
output and header temporary files on success or failure. Shutdown cleanup covers
normal PHP time/memory termination, but a forcibly killed server cannot run
cleanup. Source is sent only to the PHP server serving your editor.

The API does not evaluate PHP, execute the BASIC program, run shell commands, or
accept user-supplied filesystem paths. It requires a same-origin session token
for conversion. Apache access rules and a PHP guard prevent directly invoking
the engine as a web converter.

## Development and future features

See [docs/architecture.md](docs/architecture.md) for module boundaries, the API
contract, the limits of keyword suggestions, and the explicit Run adapter and
extension points for other machines.

The root project's `tests` directory contains development checks; it is not
required in a downloaded installation. A developer can run the PHP service
checks with `php tests/editor-backend.php` from the repository root.

The bundled engine incorporates upstream BATOCO's BBC, Atom, MSX, Oric, Atari
and CPC modules (version 0.2.0)
and retains the existing WAV-file preservation fix. Editor integration changes
make its main routine reusable, keep temporary output per conversion, fail on
unclosed Sinclair strings, and correct label replacement, continuation
handling, machine-list whitespace, and ten-character Spectrum tape names.
The original uploaded source remains unmodified in the development workspace.

## License

GPL-3.0-only. The bundled BATOCO engine is copyright Taskmaster Software 2025
and credits the original contributors at its top. See [LICENSE](LICENSE).
All editor source is supplied in readable form with the distribution.
