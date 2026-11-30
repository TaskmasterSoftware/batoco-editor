# Sinclair ZX80/ZX81 test firmware

`tests/sinclair-run.py` runs actual BATOCO-generated `.o` and `.p` programs
against the matching original ZX80 and ZX81 BASIC ROMs. It needs:

- `zx80.rom` — 4 KiB original ZX80 Integer BASIC ROM
- `zx81-550-original.rom` — 8 KiB original ZX81 floating-point BASIC ROM

The [Spectrum for Everyone Sinclair ROM repository](https://github.com/spectrumforeveryone/zx-roms/tree/main/zx80-81)
identifies the images and states that Nine Tiles' rights holder permits their
use. Its maintainer's [ROM repository notice](https://spectrumforeveryone.com/technical/rom-repository)
reports that the files are permitted for distribution by their author or
rights holder. Andrew Owen separately reports that John Grant, who retains
the rights to the ZX80 and ZX81 ROMs, gave permission to distribute them under
an open-source licence in his [history of Sinclair BASIC](https://andrewowen.net/blog/retro-spotlight-john-grant-and-sinclair-basic).

Keep test images outside the application and repository. For example, download
the two named files from the repository above into a temporary test folder,
then run:

```sh
python tests/sinclair-run.py /path/to/rom-folder
```

The test uses a disposable local PHP installation under `/editor/`, uploads
only to its temporary ignored ROM folder, and removes it at exit. The download
builder excludes ROM files regardless of name or extension. No test firmware
is part of the editor distribution.
