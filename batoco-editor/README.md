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
emulator runs from local files; Run needs a ZX Spectrum 48K ROM file you have
permission to use.

For a PHP-only development server (optional):

```
php -S 127.0.0.1:5000 -t batoco-editor
```

## Use

- **Open** reads a local BASIC text file; it does not upload or overwrite the
  original file on disk. CRLF, CR and UTF-8 BOM are normalized.
- **Save source** downloads a text copy. Browser downloads do not overwrite an
  existing file automatically; use the browser's normal download controls.
- Select **Computer** and **Output format**. Changing machine keeps your source;
  it changes the highlighted vocabulary, reference list and available containers.
- **Build & download** sends your source to local PHP, tokenizes it with BATOCO,
  and downloads the binary. Errors and warnings appear in Build output.
- **Run in emulator** currently supports ZX Spectrum TAP only. Select a 16 KiB
  48K ROM image you have permission to use when prompted. The ROM stays in
  browser memory for the current tab, is not uploaded, and is not saved. The
  bundled JSSpeccy 3.2 emulator and all runtime files are local; no network
  dependency is fetched. Build & download remains available for every supported
  machine and format.
- **Keyword suggestions** are optional and use the selected machine's bundled
  converter vocabulary. Type a keyword prefix, use the arrow keys and Enter,
  or press `Ctrl/Cmd+Space` to request suggestions. Suggestions stay out of
  strings, `REM`, `DATA` and BATOCO directive lines; they are not a full parser.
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
  as text with their redistribution notices; other machines continue to show
  the original editor notes. Neither view changes your program when opened or
  when you change computers. See
  [the manual rights record](docs/manual-redistribution-rights.md) for sources
  and the reason each candidate is or is not bundled.
- A browser-local draft is stored for this installation path where browser
  storage permits. This is not a substitute for downloaded backups. Clearing
  browser data or private browsing can remove it; replacement prompts protect
  edited source and page-close warnings remind you to keep a copy.

## Supported targets

- Spectrum / Timex: TAP, TZX, WAV, raw program bytes.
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
- The Commodore lowercase option maps lowercase source text to the unshifted
  character set on every Commodore target. PET BASIC 2.0 and PET/CBM BASIC 4.0
  are separate targets. The converter also accepts `VIC-20` and `PLUS/4` as
  machine aliases; the editor lists their canonical names.
- Spectrum Next: **experimental and known incomplete** in this converter.
  Its ZX81 token table is not reliable for Next BASIC. Prefer Spectrum/+3 for
  compatible BASIC programs; the editor displays this limitation explicitly.

The converter also has existing ZX80/ZX81/Lambda autorun limitations. Outputs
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

The bundled engine follows the latest upstream BATOCO release (version 0.2.0)
and retains the existing WAV-file preservation fix. Editor integration changes
make its main routine reusable, keep temporary output per conversion, fail on
unclosed Sinclair strings, and correct label replacement, continuation
handling, machine-list whitespace, and ten-character Spectrum tape names.
The original uploaded source remains unmodified in the development workspace.

## License

GPL-3.0-only. The bundled BATOCO engine is copyright Taskmaster Software 2025
and credits the original contributors at its top. See [LICENSE](LICENSE).
All editor source is supplied in readable form with the distribution.
