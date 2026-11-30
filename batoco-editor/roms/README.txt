BBC Micro Model B (verified native BBC BASIC II Run):
  bbcbos12   - separate 16 KiB Model B OS 1.2 ROM
  bbcbbasic2 - separate 16 KiB Model B BASIC II ROM
These roles are not interchangeable with each other, Model A, Master, or
Electron firmware. Use only matching images you have permission to use.
Saved filenames retain the Model B role; all uploaded ROMs are excluded
from the editor download.

BBC Master 128 (Run pending separate real-ROM verification):
  bbcmastermos320  - separate 16 KiB Master MOS 3.20 image
  bbcmasterterminal - separate 16 KiB Master Terminal ROM for slot F
  bbcmasterbasic4  - separate 16 KiB Master BASIC IV image for slot C
  bbcmasterdfs     - separate 16 KiB Master 1770 DFS ROM for slot 9
These Master-specific roles are not interchangeable with Model B, Model A or
Electron firmware. The Master hardware profile uses jsbeeb's CMOS 65C12,
Master memory map, Master SWRAM layout and WD1770 controller. Its MOS and
BASIC IV ROMs remain user-supplied; the editor does not fetch or distribute
them. BBC ROM archives and the jsbeeb GPL licence do not establish firmware
rights. Use only matching images you have permission to use.

Acorn Electron (verified Run roles):
  electronos     - separate 16 KiB Electron OS ROM
  electronbasic2 - separate 16 KiB Electron BASIC II ROM
These are Electron-specific roles, not BBC Model B roles. Use only separate
matching images you have permission to use. Neither image is included in the
editor download.

User-provided machine ROMs
=========================

Monochrome Lambda 8300 Run uses two separate user-supplied images under lambda1/:
  rom.rom or basic.rom - 8,192-byte BASIC ROM
  characters.bin     - 512-byte character-generator ROM
Direct copies named lambda8300.rom and lambda8300characterset.bin also work.
The character ROM is not part of the BASIC ROM. Both remain excluded from
downloads. Run uses a 16 KiB RAM expansion and native Lambda .p programs.
No colour output or arbitrary ZX81 game compatibility is claimed for
monochrome Lambda.

Lambda 8300 Colour Run uses two images under lambda2/:
  rom.rom or basic.rom - 8,192-byte colour BASIC ROM
  characters.bin     - 512-byte character-generator ROM
Direct copies named lambda8300colour.rom and lambda8300characterset.bin work.
Use the colour BASIC ROM, not the monochrome ROM. Character data can be the
same image but is selected and stored separately for each machine.
INK, PAPER and BORDER support eight conventional RGB colours. The native
speaker supports BEEP/NOBEEP key-click control and SOUND/MUSIC.
Arbitrary game compatibility is not implemented.
All firmware remains excluded from Git and the download. NF300 is unverified.

Both Lambda models support WAV cassette input through their own ROM LOAD
routines. Native P images still load directly. The cassette panel supports
import, play/pause, rewind, eject and Reset & LOAD (clears only emulator memory).
No extra cassette ROM is required. WAV files stay in browser memory; saving or
recording tapes and audible tape-monitor output are not included. Lambda BASIC
speaker sounds are separate and require explicit browser audio enablement.

No ROM images are supplied with Batoco Editor.
Only store ROMs you have permission to use.

Use Manage ROMs in the editor to upload a ROM and reuse it on later visits.
Uploads are saved in a machine-specific folder below this directory. You can
also copy permitted .rom or .bin files directly into those folders; the picker
checks the selected machine and role before asking you to upload a file. ROMs
left in the older top-level roms folder are not offered because the editor
cannot determine which machine or role they belong to; move them into the
correct machine folder first.

To import several images at once, use “Import ZIP set” in Manage ROMs. Put each
file directly under its explicitly named machine folder, with the role as its
filename, for example c64/basic.rom, c64/kernal.rom, and c64/characters.rom.
Use the machine folder names listed below and a role name or role prefix such
as plus4/functionlow.rom or cpc664/amsdos.rom. Do not add an enclosing folder,
other file types, duplicate roles, or more than 32 firmware files. The archive
must be no larger than 1 MiB; each image must have the exact size for its role.
The whole archive is checked before anything is saved. Existing identical
images are left unchanged, and a failed import does not leave a partial set.
ZIP import uses PHP's built-in ZipArchive support (enabled in the standard
XAMPP PHP distribution); it adds no editor package or install step.

Supported images include Spectrum 48K (16,384 bytes), C64 BASIC (8,192 bytes),
C64 KERNAL (8,192 bytes) and C64 characters (4,096 bytes).
VIC-20 BASIC (8,192 bytes), PAL KERNAL (8,192 bytes) and characters
(4,096 bytes) are required for its unexpanded BASIC PRG Run at $1001.
VIC-20 supports PRG Run only; raw output remains download-only.
Select each C64 and VIC-20 role separately; BASIC and KERNAL have the same
size but are not interchangeable. Use a matching firmware set, not mixed ROM
versions. VIC-20 and C64 firmware images must not be interchanged.
File size alone does not prove that a ROM is compatible with the emulator.

Plus/4 BASIC 3.5 PRG Run at $1001 needs four separate 16,384-byte images:
PAL KERNAL, BASIC 3.5, 3-plus-1 low and 3-plus-1 high. Use matching firmware
roles and versions; low/high function images are separate. Raw output remains
download-only.

Spectrum +3 needs four separate 16,384-byte pages in this order:
ROM 0 editor, ROM 1 syntax checker, ROM 2 +3DOS, ROM 3 48K BASIC.
Use the labelled roles; four equal-sized files are not interchangeable.
Do not select a single combined 64 KiB image or mix language/version sets.

Prepared (Run still disabled) roles can also be saved and reused:
- C128 PAL: 16 KiB each BASIC 7 low/high and system/KERNAL; 8 KiB each
  characters, C64-mode BASIC and C64-mode KERNAL. Native BASIC 7 is intended,
  not C64 mode; the C64-mode ROMs remain separate roles.
- ZX80: exact 4 KiB BASIC ROM. ZX81: exact 8 KiB BASIC ROM.
  Run accepts only ZX80 .o and ZX81 .p images, loads them at their native
  addresses with a 16 KiB RAM pack and enters RUN automatically. Use matching
  images you have permission to use; size alone does not prove compatibility.

PET BASIC 2 and PET/CBM BASIC 4 currently have no ROM upload roles. Their
Run adapters are disabled because no offline core with established
redistribution terms and no permitted, matching firmware-backed execution
tests are in place. The two targets require separate labelled ROM sets; BASIC
4 must be tested on its own, including BASIC 4-only commands. Do not upload a
PET ROM under another machine's role or assume that equal-sized images are
interchangeable. The required chip layout and sizes must be verified for the
selected exact emulator model before adding PET roles.

The Timex and clone roles are also available for development and testing:
- TS2068/TC2068: 16 KiB HOME ROM and 8 KiB EXROM.
- TC2048: a separate 16 KiB Spectrum-compatible ROM.
- TS1500: a separate 8 KiB ZX81-family ROM with 16 KiB built-in RAM.
- TK85: a separate 10 KiB ROM image; the TK85 is a Microdigital TS1500-compatible clone.
- TK90X and TK95: separate 16 KiB Spectrum-clone ROM images.
- Lambda 1: 8 KiB BASIC plus a separate 512-byte character image (see above).
- Lambda 2: 8 KiB colour BASIC plus a separate 512-byte character image.
- NF300: a separate 8 KiB image.
Timex TAP/TZX/WAV/raw Run uses the TS2068/TC2068 core and PAL/NTSC selector.
Generated WAV loads through the cassette input; raw Run uses a temporary TAP
wrapper while leaving the raw download unchanged. At the HOME
prompt you may upload a combined 24 KiB TS2068 image: its first 16 KiB is saved
as HOME and its final 8 KiB as EXROM, without changing the original file.
Both roles remain separate in timex2068/. The supplied TS2068 firmware passed
calculated BASIC output and ON ERR handling in both timing modes. A separate
TC2068 firmware set remains unverified. One TS2068 AY tone sequence is verified;
sound is off until enabled in the isolated runner. Other sound features are not
verified. NF300 currently uses only a ZX81 CPU/display loading scaffold;
its Run adapter remains disabled. Lambda 1 and 2 have their own Run modes.
TC2048 and TS1500 have verified BASIC Run using their own cores and ROMs:
TC2048 accepts TAP/TZX/WAV/raw; TS1500 accepts native P images and WAV cassette
output with built-in 16 KiB RAM.
The three Microdigital models have separate folders and roles, but their Run
adapters remain disabled. Related-core BASIC calculations succeeded; that does
not establish exact hardware support. TK85 needs its extra 2 KiB ROM mapping,
and TK90X/TK95 need model-specific timing, ULA and extension verification.
The TK-series files are not interchangeable with Timex firmware.

Machine folders:
- spectrum48/: Spectrum 48K
- spectrum-plus3/: editor, syntax, +3DOS and BASIC ROM pages
- c64/: basic.rom, kernal.rom and characters.rom
- vic20/: basic.rom, kernal.rom and characters.rom
- plus4/: kernal.rom, basic.rom, functionlow.rom and functionhigh.rom
- c128/: basiclow.rom, basichigh.rom, kernal.rom, characters.rom,
  c64basic.rom and c64kernal.rom
- zx80/ and zx81/: the matching single BASIC ROM
- timex2068/: home.rom and exrom.rom
- tc2048/, ts1500/, tk85/, tk90/ and tk95/: each model's separate ROM image
- lambda1/, lambda2/ and nf300/: one matching ROM for each target
- cpc464/, cpc664/ and cpc6128/: os.rom, basic.rom and (where supported)
  amsdos.rom. Existing role-prefixed CPC names also work.
- electron/: os.rom and basic.rom, each saved and selected as its own role.
- bbc-master-128/: MOS 3.20 and BASIC IV, each saved and selected as its own role.

For machines with multiple ROM roles, the filename must begin with the role
name shown above (hyphens and underscores are accepted), for example
roms/c64/basic.bin. The same-size C64 BASIC and KERNAL files must be named
separately. A single-ROM machine accepts any safe .rom or .bin filename.

Uploads are saved on the computer running PHP. With XAMPP this is your local
computer; on a hosted installation this is the host, not the browser. PHP must
have permission to create machine folders and write files. ROM folders are
protected from direct web access. Do not put firmware here unless you have
permission to use it. ROM images are excluded from Git and the download ZIP.

CPC Run supports CDT cassettes on three separate models, and generated DSK
disks on CPC464, CPC664 and CPC6128:
- CPC464: 16 KiB OS plus 16 KiB Locomotive BASIC 1.0 (64 KiB RAM); optional DDI-1
  disk Run also needs a separate 16 KiB AMSDOS ROM.
- CPC664: 16 KiB OS, 16 KiB BASIC 1.1 and 16 KiB AMSDOS (64 KiB RAM).
- CPC6128: 16 KiB OS, 16 KiB BASIC 1.1 and 16 KiB AMSDOS (128 KiB RAM).
The CPC664 and CPC6128 use their built-in AMSDOS and FDC. CPC464 DSK Run is
available only after selecting the optional DDI-1 hardware and using a
permitted AMSDOS ROM; otherwise CPC464 remains cassette-only.
Use each model's matching unmodified ROMs which you have permission to use.
Do not substitute a 6128 OS/BASIC pair for the CPC664 just because both
use BASIC 1.1. A combined 32 KiB OS+BASIC image must be split into two
16 KiB roles before uploading; the editor does not guess ROM order.
Uploaded CPC filenames begin with their explicit role, e.g. cpc664basic-.
Only that role's saved files appear in its picker. For manual copies,
use that same role prefix (cpc464os-, cpc464basic-, cpc464amsdos-, cpc664os-,
cpc664basic-, cpc664amsdos-, cpc6128os-, cpc6128basic-, cpc6128amsdos-).
CDT Run selects cassette input and starts the generated program automatically.
DSK Run mounts the original disk and types `RUN"filename"` through BASIC.
AMSDOS .BAS, raw and WAV remain download-only. AY sound is off until enabled
from the runner's CPC sound control, and that control can mute it.

Use simple filenames containing letters, numbers, hyphens or underscores
(maximum 64 characters before .rom or .bin). The editor does not follow
symbolic links.

Use Manage ROMs in the editor to review saved images by machine and role and
remove one image at a time after confirming. You can also delete a file directly
from its machine folder. Copies already in an open browser tab remain there
until the tab is reloaded.

ROM files are excluded from Git and from the official download-builder tool.
Keep this editor on a trusted local server; it has no account-based security.
