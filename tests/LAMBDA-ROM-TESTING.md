# Lambda 8300 monochrome and colour verification

Run with separately supplied firmware:

```
python3 tests/lambda-run.py /path/to/lambda8300.rom /path/to/lambda8300characterset.bin
python3 tests/lambda-colour-run.py /path/to/lambda8300colour.rom /path/to/lambda8300characterset.bin
python3 tests/lambda-cassette.py /path/to/lambda8300.rom /path/to/lambda8300colour.rom /path/to/lambda8300characterset.bin
python3 tests/lambda-sound.py /path/to/lambda8300.rom /path/to/lambda8300colour.rom /path/to/lambda8300characterset.bin
node tests/lambda-cassette-formats.mjs
```

No firmware is bundled, fetched, or copied into the repository by the test.
The BASIC image is 8,192 bytes and the character generator is 512 bytes.
User-supplied test inputs do not establish redistribution rights.

The test proves results that are not merely visible source text:
`6*7` prints `RESULT=42`, FOR/NEXT prints `1`, `2`, `3`, and typing `41`
into INPUT produces `ANSWER=42`. It checks framebuffer glyph pixels against
the separate character image, invalid firmware rejection, the two-role
browser upload flow, automatic RUN, and saved firmware selection after reload.
All browser requests use a disposable local installation under `/editor/`.

## Implementation scope

The distinct Lambda machine reuses the MIT-licensed ZX84 Z80 core and physical
8x5 keyboard matrix. It does not substitute a Lambda ROM into a ZX81 machine.
The implementation provides a 16 KiB RAM expansion, a fixed expanded display
at $407D, BASIC at $4396, separate character-generator rendering, and the
Lambda ROM's INITIAL entry at $04C0. Firmware is checked for that entry's
instruction signature before it can be used. The real ROM establishes
RAMTOP before a native BATOCO Lambda image is restored. RUN is entered as
three letters and Enter, not the ZX81 single-key keyword.

Hardware facts were checked against:

- [Dave Curran's Lambda ROM analysis](http://blog.tynemouthsoftware.co.uk/2026/06/lambda-8300-reverse-engineering.html)
- [His annotated disassembly](https://github.com/tynemouthsoftware/Lambda8300)
- [EightyOne's character-generator selection](https://github.com/charlierobson/EightyOne/blob/master/Source/zx81/zx81.cpp)
- [Nocash Lambda hardware specifications](https://problemkaputt.de/zxdocs.htm#lambda8300)

These were references for hardware behaviour, not copied emulator code or
redistributed firmware.

## Boundaries

This is a BASIC-oriented implementation, not a cycle-perfect
Lambda or a claim of game compatibility. It renders the fixed display once
per emulated frame. High-resolution tricks, printer character-ROM readback,
cartridge hardware and cassette recording are not implemented.
Only native Lambda `.p` memory images are accepted; ZX81 programs are not
silently treated as Lambda programs. NF300 remains unchanged.

## Colour ROM and board

The colour model requires its own 8 KiB ROM, rejects the monochrome INITIAL
signature, and uses INITIAL at $0F63. It follows the ROM's post-LOAD VERSN
transition rather than leaving the saved $FF, which would select cartridge
startup. Tests use the supplied colour ROM without patching it.

The board has 1 KiB colour RAM at $2000-$23FF with low-window mirrors and
data-read mirrors at $C000-$DFFF. High mirrored display opcode fetches still
read the display file, not colour attributes. Writes in $3000-$3FFF select
the enable latch by A0. Attributes use bits 0-2 for ink and bits 4-6 for paper;
bits 3 and 7 do not affect colours. The renderer accounts for the colour ROM's
one-byte-ahead attribute writes, including its first character after a newline.
This was checked against its native CLS/character routines and pixel tests.
The colour model uses 208 T-states per scanline.

Colours follow the conventional B,G,R order used by EightyOne: black, blue,
green, cyan, red, magenta, yellow, white. Nocash's documentation does not
establish precise analogue RGB levels. This is a conventional digital palette,
not measured colour accuracy. The border is frame-based rather than raster
effects. Colour-disable falls back to the monochrome display.

The colour test runs INK/PAPER/BORDER through the real interpreter, checks
red-on-green glyph pixels and a blue border, then all eight ink/paper pairs.
It also covers arithmetic, FOR/NEXT, INPUT, board memory mirrors, latch
disable/re-enable, invalid firmware/images, model separation, the two-role
browser upload flow, saved-ROM reuse, close/cancel and offline subfolder use.

## Cassette input

Both models expose sample-timed WAV levels on bit 7 of FE keyboard-port reads,
using the 3.25 MHz CPU clock. The CPU runs the ROM's actual LOAD routine; the
cassette path neither decodes BASIC into RAM itself nor patches the ROM.
Lambda quote is SHIFT+5, so the panel types LOAD and two quote characters via
the physical matrix. WAV Run observes the ROM incrementing native tape VERSN
from $FF to $00 after full LOAD, then types RUN. Transport EOF does not certify
a successful LOAD. Imported tapes are load-only unless the user types RUN.

The real-ROM test verifies ordinary and inverted-polarity BATOCO WAVs on both
models, followed by calculated `RESULT=42` output. It tests pause/resume,
rewind, malformed/unsupported/oversized imports preserving the previous tape,
generated WAV Run through the browser, actual output glyph pixels, local file
import/eject and closing during asynchronous LOAD keystrokes. Temporary
firmware fixtures are removed afterward; browser requests are local-only.
The format test covers 20 combinations of PCM/float, mono/stereo and sample
rate, plus silent/invalid/truncated WAV rejection, EOF and disposal.

WAV input is limited to uncompressed PCM (8/16/24/32-bit) or float32,
mono/stereo, 8–192 kHz, 32 MiB and 20 minutes. Stereo is averaged. Cassette
input does not provide audible tape-monitor sound, SAVE or recording. The
independent Lambda speaker is implemented below.
Noisy recordings, ZX81 tape conversion, turbo loaders and other containers
are not certified by these native Lambda tests.

## Built-in speaker

The Lambda ROM toggles its built-in speaker on reads from low I/O port $F5.
Both supplied monochrome and colour ROMs have this same timed toggle loop.
The emulator records the line transitions at CPU time and mixes them through
ZX84's audio ring buffer and DC-blocked beeper path. BASIC `SOUND` and
`MUSIC` therefore remain ordinary unmodified ROM code; there are no BASIC
command traps. The ROM's BEEP/NOBEEP flags control keyboard clicks without
disabling explicit SOUND/MUSIC tones.

`tests/lambda-sound.py` runs the actual ROMs and confirms `SOUND 20,10`,
`MUSIC "C4D4E4"`, BEEP-enabled keyboard clicks and NOBEEP-suppressed clicks
through observed speaker-port transitions. It exercises the browser audio
control on both models: silent by default, explicit sound enable, volume,
mute/re-enable and iframe teardown. AudioContext creation is initiated only
by the user control; browser autoplay is not bypassed. It does not certify
analog amplifier response or a specific physical Lambda loudness/frequency.
