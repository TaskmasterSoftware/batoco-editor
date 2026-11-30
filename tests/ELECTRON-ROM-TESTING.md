# Acorn Electron Run verification

## Separate hardware and rights

The Electron is not the BBC Model B. Its ULA/Sheila, 32 KiB RAM mapping,
keyboard matrix, screen timing and RAM-access wait states need an Electron
implementation and separate tests.

The local browser core is a limited source subset of ElkJS at
`ff123355407f79a91f808e31222dcca5d51ea87f`. The vendored code and its
iframe-specific loader are GPL-2.0;
the 6502 implementation identifies its Elkulator adaptation, also GPL-2.0.
The separate `third-party/elkjs/INTEGRATION.md` records the source closure and
local-only changes. Its browser runner is isolated from jsbeeb in a separate
iframe. A visible Electron model type in another emulator is not evidence of
Electron hardware support.

Firmware rights are separate. No Electron OS or BASIC II bytes are bundled,
fetched, or used from a public archive. A source repository containing ROMs
does not grant rights to those ROMs. Use only separately supplied matching
16 KiB Electron OS and BASIC II images with permission covering emulator
testing. Uploading a file, its filename, size or role does not establish its
compatibility or permission. These files must stay out of Git and editor
downloads.

## Checks without original firmware

`tests/electron-core.mjs` and `tests/electron-prepared.py` verify ROM roles,
memory mapping, reset state, display wait hooks, keyboard dispatch, paired
downloads, offline subfolder operation and iframe startup/cleanup. Synthetic
firmware is not evidence that Electron BASIC II boots or runs BATOCO output.

## Real BATOCO UEF cassette test

Supply permitted, matching images outside the source tree:

- `electron-os.rom`: Electron OS, exactly 16 KiB.
- `electron-basic2.rom`: Electron BASIC II, exactly 16 KiB.

For a 32 KiB OS image that contains the separately supplied BASIC II image,
the real test can split it in memory only when exactly one 16 KiB half matches
the BASIC II image byte-for-byte. No split ROM is written to the project.

`tests/electron-run.py` uses the bundled converter and editor Run path with
separately permitted ROMs. It checks paired ZIP output and confirms that the
Run payload is byte-for-byte the downloaded `.uef`. After the Electron OS
initializes its BASIC vectors, it types `CHAIN ""` through the emulated
keyboard and plays the cassette's carrier, data and gap chunks through the
Sheila cassette register and receive interrupt. It verifies real BASIC output,
including `BLOCK TWO PASS` from a BASIC program deliberately larger than one
256-byte tape block. It checks sequential block numbers, the final-block flag,
reconstruction of the exact paired `.bbc` bytes, and that the success marker is
stored after the first block. The test also verifies screen mode, keyboard
input and RAM contention against a BASIC memory marker.
A BASIC tone test writes FE07 and FE06, confirms the square-wave oscillator
reaches its requested frequency, toggles mute, and checks audio cleanup without
changing BASIC text, keyboard input or the RAM marker.

The offline test runs from a copied subfolder with external requests blocked.
It verifies separate Electron firmware roles, keyboard focus, close/reopen and
cancellation. Both tests confirm that paired `.bbc` and `.uef` downloads remain
unchanged; the real BASIC test observes Electron frame and RAM wait-state
timing during execution.

The real-ROM test requires separately supplied Electron OS and BASIC II
images and a permission note. Only ELECTRON is enabled in the catalog; Model A
and Master remain disabled. No firmware is included in the project or its
downloads.
