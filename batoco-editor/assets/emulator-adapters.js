import { runC64 } from "./c64-adapter.js";
import { runLocalMachine } from "./local-machine-adapter.js";
import {
  spectrumFirmware, c64Firmware, vic20Firmware, plus4Firmware, plus3Firmware, zx80Firmware, zx81Firmware, timex2068Firmware, tc2048Firmware, ts1500Firmware, lambda1Firmware, lambda2Firmware, cpcFirmware, cpc464Ddi1Firmware, bbcModelBFirmware, bbcMasterFirmware, electronFirmware
} from "./firmware-profiles.js";

const runtimeUrl = new URL("./emulator/jsspeccy/jsspeccy.js", import.meta.url);
let runtimeReady;

/** JSSpeccy's worker requires an ArrayBuffer, not a Uint8Array/DataView. */
export function prepareSpectrumRunTape(programBytes) {
  if (!(programBytes instanceof Uint8Array) || programBytes.byteLength < 21) {
    throw new Error("The build response did not contain a valid Spectrum BASIC tape.");
  }
  // Make an exact-length copy: a typed array may be a view into a larger buffer.
  const tape = new Uint8Array(programBytes);
  const view = new DataView(tape.buffer);
  let offset = 0;
  while (offset < tape.length) {
    if (offset + 2 > tape.length) throw new Error("The generated TAP file is truncated.");
    const length = view.getUint16(offset, true);
    if (length < 2 || offset + 2 + length > tape.length) {
      throw new Error("The generated TAP file contains an invalid block.");
    }
    offset += 2 + length;
  }
  if (view.getUint16(0, true) !== 19 || tape[2] !== 0 || tape[3] !== 0) {
    throw new Error("Run needs a Spectrum BASIC program tape.");
  }
  // Run only: make a normally non-autostarting BASIC tape run from its first line.
  // Leave an explicit valid autostart line intact. Downloads are not changed.
  if (view.getUint16(16, true) >= 0x8000) {
    view.setUint16(16, 0, true);
    let checksum = 0;
    for (let index = 2; index < 20; index++) checksum ^= tape[index];
    tape[20] = checksum;
  }
  return tape.buffer;
}

const adapters = {
  // Verified Model B only; never reuse this for Model A, Master or Electron.
  "BBCMICRO:bbc": {
    emulator: "jsbeeb", model: "bbc-model-b-os12-basic2", title: "BBC Micro Model B",
    firmware: bbcModelBFirmware,
    instructions: "Native BBC BASIC loads at $1900 on the 32 KiB Model B with separate user OS 1.2 and BASIC II ROMs. RUN is typed automatically. No sound or disk access.",
    decodeProgram: payload => decodeBuildBytes(payload.runProgram),
    run: options => runLocalMachine({ ...options, id: "BBCMICRO", title: "BBC Micro Model B", format: "bbc", runner: "bbc" })
  },
  "BBCMASTER:bbc": {
    emulator: "jsbeeb", model: "bbc-master128-mos320-basic4", title: "BBC Master 128",
    firmware: bbcMasterFirmware,
    instructions: "The paired UEF cassette is mounted on the 128 KiB Master using separate user MOS 3.20, Terminal, BASIC IV and DFS ROMs. CHAIN \"\" is typed automatically. A separate disk action loads user-provided DFS images.",
    decodeProgram: payload => decodeBuildBytes(payload.runTape),
    run: options => runLocalMachine({
      ...options, id: "BBCMASTER", title: "BBC Master 128", format: "uef", runner: "bbc-master"
    }),
    runDfs: options => runLocalMachine({
      ...options, id: "BBCMASTER", title: "BBC Master 128", format: "dfs", runner: "bbc-master"
    })
  },
  "ELECTRON:bbc": {
    emulator: "elkjs", model: "electron-os-basic2", title: "Acorn Electron",
    firmware: electronFirmware,
    instructions: "The paired Electron UEF cassette is played through the Electron OS. CHAIN \"\" is typed through the keyboard; the BASIC program loads from tape. Electron tone sound is available and can be muted. No disk access.",
    decodeProgram: payload => decodeBuildBytes(payload.runTape),
    run: options => runLocalMachine({
      ...options, id: "ELECTRON", title: "Acorn Electron", format: "uef", runner: "electron"
    })
  },
  ...Object.fromEntries(["CPC464", "CPC664", "CPC6128"].map(id => [`${id}:cdt`, {
    emulator: "zx84", model: id.toLowerCase(), title: `Amstrad ${id}`,
    firmware: cpcFirmware[id],
    instructions: `The generated CDT cassette loads through the ${id} firmware and starts automatically. BASIC ${id === "CPC464" ? "1.0" : "1.1"} uses this model's own ROMs. Click the display to type. Sound is not enabled.`,
    run: options => runLocalMachine({ ...options, id, title: `Amstrad ${id}`, format: "cdt" })
  }])),
  "CPC464:dsk": {
    emulator: "zx84", model: "cpc464", title: "Amstrad CPC464 with DDI-1",
    firmware: cpc464Ddi1Firmware,
    instructions: "The generated DSK loads through the explicitly selected DDI-1 and its user-supplied AMSDOS ROM, then RUN starts the BASIC 1.0 program. The CPC464 remains cassette-only unless DDI-1 is selected.",
    run: options => runLocalMachine({
      ...options, id: "CPC464", title: "Amstrad CPC464 with DDI-1", format: "dsk"
    })
  },
  ...Object.fromEntries(["CPC664", "CPC6128"].map(id => [`${id}:dsk`, {
    emulator: "zx84", model: id.toLowerCase(), title: `Amstrad ${id}`,
    firmware: cpcFirmware[id],
    instructions: `The generated DSK loads through the ${id}'s built-in AMSDOS and disk controller, then RUN starts the BASIC 1.1 program. Use this model's own OS, BASIC and AMSDOS ROMs. Sound is not enabled.`,
    run: options => runLocalMachine({
      ...options, id, title: `Amstrad ${id}`, format: "dsk", programFilename: options.programFilename
    })
  }])),
  "PLUS3:dos": {
    emulator: "zx84", model: "zx128kplus3", title: "Spectrum +3",
    firmware: plus3Firmware,
    instructions: "The generated +3DOS BASIC file is placed on a local disk and loaded by the real +3 ROM. Do not type LOAD. Sound is not enabled.",
    run: options => runLocalMachine({ ...options, id: "PLUS3", title: "Spectrum +3" })
  },
  "SPECTRUM:tap": {
    emulator: "jsspeccy3",
    model: 48,
    title: "Spectrum 48K",
    firmware: spectrumFirmware,
    instructions: 'The built tape loads automatically. Do not type LOAD "". Instant loading may not show tape stripes.',
    async run({ host, romBytes, programBytes, signal }) {
      signal?.throwIfAborted();
      if (romBytes.byteLength !== 16384) {
        throw new Error("The ZX Spectrum 48K ROM file must be exactly 16 KiB.");
      }
      const tapeBuffer = prepareSpectrumRunTape(programBytes);
      if (signal) {
        let abort;
        try {
          await Promise.race([loadRuntime(), new Promise((resolve, reject) => {
            abort = () => reject(new DOMException("Emulator closed.", "AbortError"));
            signal.addEventListener("abort", abort, { once: true });
          })]);
        } finally {
          signal.removeEventListener("abort", abort);
        }
      } else {
        await loadRuntime();
      }
      signal?.throwIfAborted();
      const emulator = window.JSSpeccy(host, {
        machine: 48,
        autoStart: false,
        autoLoadTapes: true,
        tapeAutoLoadMode: "default",
        tapeTrapsEnabled: true,
        sandbox: true
      });
      try {
        await new Promise((resolve, reject) => {
          let finished = false;
          const settle = error => {
            if (finished) return;
            finished = true;
            clearTimeout(timeout);
            signal?.removeEventListener("abort", abort);
            if (error) reject(error); else resolve();
          };
          const abort = () => settle(new DOMException("Emulator closed.", "AbortError"));
          const timeout = setTimeout(() => settle(new Error(
            "The Spectrum emulator did not finish loading the tape. Check the ROM and local emulator files."
          )), 15000);
          signal?.addEventListener("abort", abort, { once: true });
          if (signal?.aborted) return abort();
          emulator.onReady(async () => {
            if (finished) return;
            try {
              emulator.loadRomData(romBytes);
              await emulator.openTAPFile(tapeBuffer);
              if (finished) return;
              emulator.start();
              settle();
            } catch (error) {
              settle(error);
            }
          });
        });
        return emulator;
      } catch (error) {
        emulator.exit();
        throw error;
      }
    }
  },
  "C64:prg": {
    emulator: "c64js",
    model: "c64",
    title: "Commodore 64 BASIC",
    firmware: c64Firmware,
    instructions: "The PRG loads after BASIC boots and RUN is queued automatically. Click the display to type. SID audio and disk drives are unavailable.",
    run: runC64
  },
  "VIC20:prg": {
    emulator: "zx84",
    model: "vic20",
    title: "Commodore VIC-20",
    firmware: vic20Firmware,
    instructions: "The unexpanded VIC-20 PRG loads at $1001 below $1E00, then RUN is queued automatically.",
    run: options => runLocalMachine({ ...options, id: "VIC20", title: "Commodore VIC-20" })
  },
  "PLUS4:prg": {
    emulator: "zx84",
    model: "plus4",
    title: "Commodore Plus/4",
    firmware: plus4Firmware,
    instructions: "The BASIC 3.5 PRG loads at $1001 with the four matching Plus/4 ROM roles, then RUN is queued automatically.",
    run: options => runLocalMachine({ ...options, id: "PLUS4", title: "Commodore Plus/4" })
  },
  "ZX80:o": {
    emulator: "zx84",
    model: "zx80",
    title: "Sinclair ZX80",
    firmware: zx80Firmware,
    instructions: "The native .o image loads at $4000 with a 16 KiB RAM pack. The emulator enters the ZX80 RUN command automatically.",
    run: options => runLocalMachine({ ...options, id: "ZX80", title: "Sinclair ZX80" })
  },
  "LAMBDA1:p": {
    emulator: "zx84",
    model: "lambda8300",
    title: "Lambda 8300",
    firmware: lambda1Firmware,
    instructions: "Monochrome Lambda with 16 KiB RAM. Supply the BASIC and 512-byte character ROMs. RUN is typed automatically. BEEP/key-clicks and SOUND/MUSIC use the Lambda speaker; enable audio explicitly. The cassette panel loads native Lambda WAV recordings through the ROM.",
    run: options => runLocalMachine({ ...options, id: "LAMBDA1", title: "Lambda 8300" })
  },
  "LAMBDA2:p": {
    emulator: "zx84",
    model: "lambda8300colour",
    title: "Lambda 8300 Colour",
    firmware: lambda2Firmware,
    instructions: "Colour Lambda with 16 KiB RAM. Supply the colour BASIC ROM and 512-byte character ROM. INK, PAPER, BORDER and ROM-driven speaker sounds are supported; RUN is typed automatically. Enable audio explicitly. The cassette panel supports native Lambda WAV input.",
    run: options => runLocalMachine({ ...options, id: "LAMBDA2", title: "Lambda 8300 Colour" })
  },
  "ZX81:p": {
    emulator: "zx84",
    model: "zx81",
    title: "Sinclair ZX81",
    firmware: zx81Firmware,
    instructions: "The native .p image loads at $4009 with a 16 KiB RAM pack. The emulator enters the ZX81 RUN command automatically.",
    run: options => runLocalMachine({ ...options, id: "ZX81", title: "Sinclair ZX81" })
  }
};

for (const format of ["tap", "tzx", "wav", "raw"]) {
  adapters[`TIMEX:${format}`] = {
    emulator: "zx84",
    model: "ts2068",
    title: "Timex TS2068 / TC2068",
    firmware: timex2068Firmware,
    instructions: format === "raw"
      ? "Choose PAL (TC2068) or NTSC (TS2068). Supply matching HOME and EXROM firmware. Run wraps this headerless BASIC output in a temporary standard tape header, loads it through the ROM, and types RUN; your download remains raw."
      : `Choose PAL (TC2068) or NTSC (TS2068). Supply matching HOME and EXROM firmware; a combined 24 KiB image can be uploaded at the HOME prompt. The ${format.toUpperCase()} cassette loads through the ROM and RUN is typed automatically. Timex AY sound is off until explicitly enabled.`,
    run: options => runLocalMachine({ ...options, id: "TIMEX", title: "Timex TS2068 / TC2068", format })
  };
}

const spectrumCloneProfiles = {
  TC2048: {
    title: "Timex Computer 2048",
    firmware: tc2048Firmware,
    instructions: "The TC2048's own ROM loads generated TAP/TZX/WAV through its SCLD-based Spectrum-compatible core. No sound or complete game compatibility is claimed."
  }
};
for (const [id, profile] of Object.entries(spectrumCloneProfiles)) {
  for (const format of ["tap", "tzx", "wav", "raw"]) {
    adapters[`${id}:${format}`] = {
      emulator: "zx84",
      model: id.toLowerCase(),
      title: profile.title,
      firmware: profile.firmware,
      instructions: format === "raw"
        ? "Run wraps the headerless BASIC bytes in a temporary standard tape header and loads them through the TC2048 ROM; your raw download is unchanged."
        : `${profile.instructions} ${format === "wav" ? "Generated WAV loads through the ROM's cassette input." : ""}`,
      run: options => runLocalMachine({
        ...options, id, title: profile.title, format
      })
    };
  }
}

const zx81CloneProfiles = {
  TS1500: {
    title: "Timex Sinclair 1500",
    firmware: ts1500Firmware,
    instructions: "Loads the native .p image at $4009 using the TS1500's built-in 16 KiB RAM, then types RUN automatically."
  }
};
for (const [id, profile] of Object.entries(zx81CloneProfiles)) {
  adapters[`${id}:p`] = {
    emulator: "zx84",
    model: id.toLowerCase(),
    title: profile.title,
    firmware: profile.firmware,
    instructions: profile.instructions,
    run: options => runLocalMachine({ ...options, id, title: profile.title, format: "p" })
  };
}
adapters["TS1500:wav"] = {
  ...adapters["TS1500:p"],
  instructions: "The generated ZX81-style WAV is decoded as a cassette and loaded by the TS1500 ROM. RUN is typed automatically after the BASIC listing appears.",
  run: options => runLocalMachine({
    ...options, id: "TS1500", title: zx81CloneProfiles.TS1500.title, format: "wav"
  })
};

for (const id of ["LAMBDA1", "LAMBDA2"]) {
  adapters[`${id}:wav`] = {
    ...adapters[`${id}:p`],
    run: options => runLocalMachine({ ...options, id, title: adapters[`${id}:p`].title, format: "wav" }),
    instructions: "The generated WAV loads through the Lambda ROM's LOAD routine, then RUN is typed automatically. This takes real cassette time. Pause, rewind or import another native Lambda WAV in the cassette panel. Enable speaker audio explicitly. Cassette recording and tape-monitor sound are not included."
  };
}

function loadRuntime() {
  if (window.JSSpeccy) return Promise.resolve();
  if (!runtimeReady) {
    runtimeReady = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = runtimeUrl.href;
      script.onload = () => window.JSSpeccy
        ? resolve()
        : reject(new Error("The local JSSpeccy runtime did not initialize."));
      script.onerror = () => reject(new Error("Could not load the local JSSpeccy runtime."));
      document.head.append(script);
    }).catch(error => {
      runtimeReady = null;
      throw error;
    });
  }
  return runtimeReady;
}

export function findRunAdapter(machine, format) {
  const advertised = machine?.runAdapters?.find(item => item.format === format);
  if (!advertised) return null;
  const adapter = adapters[`${machine.id}:${format}`];
  return adapter && adapter.model === advertised.model && adapter.emulator === advertised.emulator ? adapter : null;
}

export function decodeBuildBytes(payload) {
  if (typeof payload?.data !== "string" || !payload.data) {
    throw new Error("The build response did not contain a binary program.");
  }
  const raw = atob(payload.data);
  const bytes = new Uint8Array(raw.length);
  for (let index = 0; index < raw.length; index++) {
    bytes[index] = raw.charCodeAt(index);
  }
  return bytes;
}
