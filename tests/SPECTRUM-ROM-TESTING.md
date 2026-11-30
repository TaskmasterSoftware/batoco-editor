# ZX Spectrum ROM used by the Run browser check

The local browser check uses the 16 KiB `48.rom` from Debian's
`spectrum-roms` package, version `20081224-5`. The Debian copyright record
reproduces Amstrad's 31 August 1999 permission: emulator writers may include
the ROM image if its copyright message is not altered, and Amstrad asks for a
notice that it permitted redistribution while retaining copyright. The same
record says the ROM is for emulator use, not hardware. Debian classifies this
package as non-free; this is not a general open-source license.

This ROM is only a local test input. Do not add it to the app, repository, or
any distribution. The browser check temporarily uploads it to the local PHP
server's ignored `roms/` folder so the Run flow can select it, then removes
that uniquely named test copy when the check exits. It is not sent to an
external service. Sources:

- [Amstrad's public permission message](https://groups.google.com/g/comp.sys.amstrad.8bit/c/HtpBU2Bzv_U/m/HhNDSU3MksAJ)
- [Debian package copyright record](https://tracker.debian.org/media/packages/s/spectrum-roms/copyright-20081224-5)
- [Debian package tracker](https://tracker.debian.org/pkg/spectrum-roms)

For the package version used during verification, extract
`usr/share/spectrum-roms/48.rom` and pass its path to the browser check:

```sh
BATOCO_SPECTRUM_ROM=/path/to/48.rom python tests/editor-run-browser.py
```

## Spectrum +3

The same Debian copyright record specifically identifies `plus3-0.rom`
through `plus3-3.rom` as Amstrad-owned pages covered by the reproduced
permission. Amstrad have kindly given their permission for redistribution
of their copyrighted material but retain that copyright. Batoco nevertheless
does **not** bundle these pages: they are separate local emulator test inputs.
They are not sent to any external service.

`tests/plus3-core.py` boots the exact +3 model and its actual ROM Loader,
loads a freshly converted +3DOS BASIC file from a generated CP/M disk through
the +3 disk controller, and checks printed output. `tests/plus3-run.py`
exercises the editor, firmware-role persistence, isolated lifecycle, local
subfolder operation and offline resources. Pass the extracted package folder:

```sh
PLAYWRIGHT_NODEJS_PATH="$(command -v node)" python tests/plus3-core.py /path/to/spectrum-roms
PLAYWRIGHT_NODEJS_PATH="$(command -v node)" python tests/plus3-run.py /path/to/spectrum-roms
```

The second test uses a temporary PHP installation and removes its uploaded
test copies on exit. `48.rom` is also used there to test switching back to the
existing Spectrum Run adapter. No firmware is added to the real app folder.
