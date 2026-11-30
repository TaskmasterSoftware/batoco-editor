/** SPDX-License-Identifier: GPL-3.0-or-later
 * Exact BBC Model B path, verified with user-supplied OS 1.2 and BASIC II.
 * See third-party/jsbeeb/COPYING and INTEGRATION.md.
 */
import { Cpu6502 } from "../third-party/jsbeeb/src/6502.js";
import { findModel } from "../third-party/jsbeeb/src/models.js";
import { Video } from "../third-party/jsbeeb/src/video.js";
import { FakeSoundChip } from "../third-party/jsbeeb/src/soundchip.js";
import { Cmos } from "../third-party/jsbeeb/src/cmos.js";
import { BBC, stringToBBCKeys } from "../third-party/jsbeeb/src/utils.js";

/** Check native BBC BASIC records, not a file extension or UEF signature. */
export function inspectBbcProgram(bytes, { modelName = "BBC Model B", memoryLimit = 0x7800 } = {}) {
  if (!(bytes instanceof Uint8Array) || bytes.length < 2) {
    throw new Error("Run needs a tokenized BBC BASIC program.");
  }
  let offset = 0, previous = -1;
  while (offset < bytes.length) {
    if (bytes[offset] !== 0x0d) throw new Error("Invalid BBC BASIC record marker.");
    if (bytes[offset + 1] === 0xff) {
      if (offset + 2 !== bytes.length) throw new Error("Trailing BBC BASIC program data.");
      // MODE 7 starts at $7C00. Leave space for BASIC workspace/variables.
      if (0x1900 + bytes.length > memoryLimit) {
        throw new Error(`BBC program exceeds the initial ${modelName} Run memory limit.`);
      }
      return new Uint8Array(bytes);
    }
    if (offset + 4 > bytes.length) throw new Error("Truncated BBC BASIC record.");
    const line = bytes[offset + 1] * 256 + bytes[offset + 2];
    const length = bytes[offset + 3];
    if (line > 32767 || line <= previous || length < 5 || offset + length > bytes.length - 2) {
      throw new Error("Invalid BBC BASIC line number or length.");
    }
    previous = line;
    offset += length;
  }
  throw new Error("BBC BASIC end marker is missing.");
}

export async function prepareBbcModelB({ id = "BBCMICRO", firmware, programBytes, signal, paint = () => {} }) {
  signal?.throwIfAborted();
  if (id !== "BBCMICRO") throw new Error("Only BBC Micro Model B is supported; other Acorn models are not interchangeable.");
  const program = inspectBbcProgram(programBytes);
  for (const key of ["os", "basic"]) {
    if (!(firmware?.[key] instanceof Uint8Array) || firmware[key].length !== 16384) {
      throw new Error(`BBC Model B ${key === "os" ? "OS 1.2" : "BASIC II"} requires its own 16 KiB ROM.`);
    }
  }
  // Clone the hardware profile: never modify the shared upstream model.
  // 32 KiB Model B, NMOS 6502, no sideways RAM, Tube, Econet or DFS ROM.
  const base = findModel("B-DFS1.2");
  const model = Object.assign(Object.create(Object.getPrototypeOf(base)), base, {
    os: [], swram: Array(16).fill(false), tube: null,
    hasEconet: false, hasMusic5000: false, hasTeletextAdaptor: false
  });
  const pixels = new Uint32Array(1024 * 625);
  const video = new Video(false, pixels, (...bounds) => paint(pixels, ...bounds));
  const cpu = new Cpu6502(model, {
    dbgr: { setCpu() {} }, video, soundChip: new FakeSoundChip(), cmos: new Cmos(),
    ddNoise: { seek: () => 0, spinUp() {}, spinDown() {} }
  });
  cpu.ramRomOs.fill(0xff, cpu.romOffset);
  cpu.ramRomOs.set(firmware.os, cpu.osOffset);
  cpu.ramRomOs.set(firmware.basic, cpu.romOffset + 15 * 16384);
  await cpu.initialise(); // os: [] ensures no upstream ROM requests.
  signal?.throwIfAborted();

  let bootCycles = 0, installed = false, stopped = false, keyIndex = 0, keyDown = false, keyCycles = 0;
  const keys = stringToBBCKeys("RUN\n");
  // OS 1.2's documented editor wait loop, not an arbitrary startup delay.
  let idle = false, hookRemoved = false;
  const hook = cpu.debugInstruction.add(address => {
    if (address === 0xe581) idle = true;
    return false;
  });
  const removeHook = () => {
    if (!hookRemoved) hook.remove();
    hookRemoved = true;
  };
  return {
    cpu, video, pixels, model: "bbc-model-b-os12-basic2",
    get loaded() { return installed; },
    get started() { return installed && keyIndex === keys.length; },
    tick(cycles = 40000) {
      if (stopped) return;
      signal?.throwIfAborted();
      cpu.execute(cycles);
      if (!installed) {
        bootCycles += cycles;
        if (idle) {
          // Native .bbc has no address header. Match BATOCO's Model B $1900 profile.
          cpu.writemem(0x18, 0x19);
          for (let i = 0; i < program.length; i++) cpu.writemem(0x1900 + i, program[i]);
          const end = 0x1900 + program.length;
          for (const address of [0x02, 0x12]) {
            cpu.writemem(address, end & 255);
            cpu.writemem(address + 1, end >> 8);
          }
          installed = true;
          removeHook();
        } else if (bootCycles > 12000000) {
          throw new Error("BBC Model B did not reach the OS 1.2 BASIC editor. Check the matching OS and BASIC II ROMs.");
        }
      } else if (keyIndex < keys.length) {
        keyCycles += cycles;
        if (keyCycles >= 120000) {
          keyCycles = 0;
          const key = keys[keyIndex];
          if (key === BBC.SHIFT || key === BBC.CAPSLOCK) {
            cpu.sysvia.keyToggleRaw(key);
            keyIndex++;
          } else if (!keyDown) {
            cpu.sysvia.keyDownRaw(key);
            keyDown = true;
          } else {
            cpu.sysvia.keyUpRaw(key);
            keyDown = false;
            keyIndex++;
          }
        }
      }
    },
    exit() {
      stopped = true;
      removeHook();
      cpu.sysvia.clearKeys();
      cpu.stop();
    }
  };
}
