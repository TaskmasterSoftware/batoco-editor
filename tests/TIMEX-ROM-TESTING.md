# Timex firmware-backed verification

Run from the source repository:

```sh
PLAYWRIGHT_NODEJS_PATH="$(command -v node)" \
  python tests/timex-run.py /path/to/permitted-ts2068.rom
```

Requires PHP, Python Playwright and Chromium at the same location used by the
other browser tests. These are development-test dependencies, not requirements
for users running the downloaded editor on XAMPP.

The input is a 24,576-byte TS2068 image: 16 KiB HOME followed by 8 KiB EXROM.
Use only firmware you have permission to use. The initial verification used
user-provided firmware with explicit permission for local tests; this does
not establish redistribution rights. No ROM or derived segment is bundled.

The test uses a disposable editor installation under a subfolder, blocks
external requests, and checks:

- Actual BATOCO TAP/TZX/WAV loading through the exact 2068 core, in both PAL
  and NTSC timing modes. Raw output is wrapped as a temporary standard TAP
  cassette for Run; the downloaded raw bytes remain unchanged.
- All BASIC lines loaded, then actual calculated variable A=42 and screen
  output; merely displaying source is not accepted as execution evidence.
- Timex ON ERR GO TO traps division by zero and ON ERR RESET disables trapping.
- The documented TS2068 SOUND register sequence writes AY tone/volume settings
  and produces nonzero core samples; the isolated runner also proves those
  samples reach the browser audio path only after explicit enable.
- Timex audio controls remain silent by default, handle a failed first start,
  mute and volume changes, resume after browser suspension, preserve mute on
  resume, and close the audio context when the emulator closes.
- Combined-image import saves byte-identical HOME and EXROM roles.
- The editor's PAL/TAP and NTSC/TZX/WAV/raw automatic LOAD/RUN produce the expected
  first two screen lines, including the calculated result.
- Closing removes the emulator frame, source is unchanged, and no external
  resources are required.

The supplied TS2068 firmware passed these checks in both timing modes. A
separate TC2068 ROM has not been tested. The sound check verifies one tone
sequence, not noise, envelopes, every BASIC sound feature, joystick input,
every screen mode or arbitrary games.
TC2048, TS1500 and TK-series ROMs must not be substituted for the 2068 roles.
Synthetic tests in `prepared-cores.py` check construction only.

References used while investigating TS2068 BASIC behavior:
https://github.com/timex-sinclair-projects/tspico-firmware-build/blob/main/docs/rom-analysis/ERROR_TRAPPING.md
https://timexsinclair.com/article/using-your-t-s-2068/index.html
