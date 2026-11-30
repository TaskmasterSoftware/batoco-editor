/** SPDX-License-Identifier: GPL-3.0-or-later
 * Separate BBC Master 128 path; never inferred from Model B verification.
 * See third-party/jsbeeb/COPYING and INTEGRATION.md.
 */
import { Cpu6502 } from "../third-party/jsbeeb/src/6502.js";
import { findModel } from "../third-party/jsbeeb/src/models.js";
import { Video } from "../third-party/jsbeeb/src/video.js";
import { FakeSoundChip } from "../third-party/jsbeeb/src/soundchip.js";
import { Cmos } from "../third-party/jsbeeb/src/cmos.js";
import { BBC, stringToBBCKeys } from "../third-party/jsbeeb/src/utils.js";
import { loadTapeFromData } from "../third-party/jsbeeb/src/tapes.js";
import { Disc, DiscConfig, loadSsd } from "../third-party/jsbeeb/src/disc.js";

const MODEL_ID = "bbc-master128-mos320-basic4";
const TERMINAL_ROM_SLOT = 15;
const BASIC_ROM_SLOT = 12;
const DFS_ROM_SLOT = 9;
const MASTER_READY_TEXT = /BASIC[\s\S]*>$/i;
const UEF_HEADER = [0x55, 0x45, 0x46, 0x20, 0x46, 0x69, 0x6c, 0x65, 0x21, 0];
const MAX_UEF_BYTES = 64 * 1024 * 1024;
const DFS_IMAGE_SIZES = {
  ssd: new Set([100 * 1024, 200 * 1024]),
  dsd: new Set([200 * 1024, 400 * 1024])
};

function copyMasterModel() {
  const base = findModel("Master");
  if (!base || !base.isMaster || base._cpuModel !== 2 || base.os.length !== 1 ||
      base.os[0] !== "master/mos3.20" || base.swram[15]) {
    throw new Error("The bundled jsbeeb Master model does not match the expected MOS 3.20 / CMOS 65C12 profile.");
  }
  // Keep the exact upstream Master hardware and CMOS settings, but suppress all
  // jsbeeb ROM loading so the user-supplied images are the only firmware source.
  return Object.assign(Object.create(Object.getPrototypeOf(base)), base, { os: [] });
}

function containsAscii(bytes, text) {
  const expected = Array.from(text, character => character.charCodeAt(0));
  outer: for (let start = 0; start <= bytes.length - expected.length; start++) {
    for (let index = 0; index < expected.length; index++) {
      if (bytes[start + index] !== expected[index]) continue outer;
    }
    return true;
  }
  return false;
}

function requireMasterFirmware(firmware) {
  for (const [key, label] of [
    ["mos", "MOS 3.20"], ["terminal", "Terminal"],
    ["basic", "BASIC IV"], ["dfs", "1770 DFS"]
  ]) {
    if (!(firmware?.[key] instanceof Uint8Array) || firmware[key].byteLength !== 16384) {
      throw new Error(`BBC Master 128 ${label} requires its own 16 KiB ROM.`);
    }
  }
  for (const [key, label, marker] of [
    ["mos", "MOS 3.20", "OS 3.20"],
    ["terminal", "Terminal", "TERMINAL"],
    ["dfs", "1770 DFS", "DFS"]
  ]) {
    if (!containsAscii(firmware[key], marker)) {
      throw new Error(`The selected BBC Master ${label} ROM does not contain its expected identity marker.`);
    }
  }
  const basic = firmware.basic;
  const basicTitle = String.fromCharCode(...basic.subarray(9, 14));
  if (basic[0] !== 0xc9 || basic[1] !== 0x01 || basic[2] !== 0xf0 ||
      basic[8] !== 0x04 || basicTitle !== "BASIC") {
    throw new Error("BBC Master BASIC IV requires the 16 KiB Master BASIC 4.00 ROM layout.");
  }
}

export function inspectBbcMasterUef(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.length < 18 || bytes.length > MAX_UEF_BYTES) {
    throw new Error("BBC Master Run needs a UEF cassette image between 18 bytes and 64 MiB.");
  }
  if (!UEF_HEADER.every((byte, index) => bytes[index] === byte) || bytes[11] !== 0) {
    throw new Error("BBC Master Run needs a valid UEF 0.x cassette image.");
  }
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let offset = 12;
  let hasData = false;
  let machineHint = null;
  while (offset < bytes.length) {
    if (offset + 6 > bytes.length) throw new Error("The UEF cassette has a truncated chunk header.");
    const type = view.getUint16(offset, true);
    const length = view.getUint32(offset + 2, true);
    offset += 6;
    if (length > bytes.length - offset) throw new Error("The UEF cassette contains a truncated chunk.");
    if (type === 0x0005) {
      if (length !== 1) throw new Error("The UEF cassette contains an invalid machine marker.");
      machineHint = bytes[offset];
    } else if ((type === 0x0100 || type === 0x0104) && length > 0) {
      hasData = true;
    }
    offset += length;
  }
  if (machineHint !== null && machineHint !== 0x30) {
    throw new Error("This UEF cassette is marked for a different Acorn computer, not the BBC Master.");
  }
  if (!hasData) throw new Error("The UEF cassette does not contain any data blocks.");
  return new Uint8Array(bytes);
}

function decodeDfsName(bytes) {
  return String.fromCharCode(...bytes).replace(/\s+$/, "");
}

export function inspectBbcMasterDfsDisk(bytes, filename = "") {
  const extension = String(filename).toLowerCase().split(".").pop();
  if (!Object.hasOwn(DFS_IMAGE_SIZES, extension) ||
      !(bytes instanceof Uint8Array) || !DFS_IMAGE_SIZES[extension].has(bytes.byteLength)) {
    throw new Error("BBC Master DFS Run needs a valid 40- or 80-track .ssd or .dsd disk image.");
  }
  const catalogueTitle = decodeDfsName(bytes.subarray(0, 8));
  const secondTitle = decodeDfsName(bytes.subarray(256, 264));
  if (!catalogueTitle || catalogueTitle !== secondTitle) {
    throw new Error("The DFS disk catalogue titles do not match.");
  }

  const fileCount = bytes[511] >>> 3;
  if (fileCount < 1 || fileCount > 31) {
    throw new Error("The DFS disk catalogue has no files or an invalid file count.");
  }

  const files = [];
  for (let index = 0; index < fileCount; index++) {
    const entryOffset = 8 + index * 8;
    const filenameBytes = bytes.subarray(entryOffset, entryOffset + 7);
    const name = decodeDfsName(filenameBytes);
    const directoryByte = bytes[entryOffset + 7] & 0x7f;
    const directory = String.fromCharCode(directoryByte).toUpperCase();
    if (!name || !/^[\x21-\x7e]{1,7}$/.test(name) || name.includes('"') ||
        [...name].some(character => stringToBBCKeys(character).length === 0) ||
        !/^[A-Z$]$/.test(directory)) {
      throw new Error(`The DFS disk catalogue contains an invalid file entry (${index + 1}).`);
    }
    const path = `${directory}.${name.toUpperCase()}`;
    if (files.some(file => file.path === path)) {
      throw new Error("The DFS disk catalogue contains duplicate file names.");
    }
    files.push({ name: name.toUpperCase(), directory, path });
  }
  return {
    format: extension,
    title: catalogueTitle,
    files
  };
}

export async function prepareBbcMaster({
  id = "BBCMASTER", firmware, tapeBytes, diskBytes, diskFilename, diskProgram,
  format = "uef", signal, paint = () => {}
} = {}) {
  signal?.throwIfAborted();
  if (id !== "BBCMASTER") {
    throw new Error("Only BBC Master 128 is supported by this path; Model B, Model A and Electron are separate machines.");
  }
  requireMasterFirmware(firmware);
  let tape = null;
  let disk = null;
  let command;
  if (format === "uef") {
    const cassette = inspectBbcMasterUef(tapeBytes);
    tape = loadTapeFromData("BBC Master cassette", cassette);
    if (!tape) throw new Error("jsbeeb could not open this UEF cassette image.");
    command = 'CHAIN ""\n';
  } else if (format === "dfs") {
    const catalogue = inspectBbcMasterDfsDisk(diskBytes, diskFilename);
    if (!catalogue.files.some(file => file.path === diskProgram)) {
      throw new Error("Choose a BASIC file from the selected DFS disk catalogue.");
    }
    disk = loadSsd(
      new Disc(false, new DiscConfig(), diskFilename),
      new Uint8Array(diskBytes),
      catalogue.format === "dsd"
    );
    command = `CHAIN "${diskProgram}"\n`;
  } else {
    throw new Error("The Master runner supports UEF cassettes and DFS SSD/DSD disk images only.");
  }
  const model = copyMasterModel();
  const pixels = new Uint32Array(1024 * 625);
  const video = new Video(true, pixels, (...bounds) => paint(pixels, ...bounds));
  const cmos = new Cmos(undefined, model.cmosOverride);
  const cpu = new Cpu6502(model, {
    dbgr: { setCpu() {} },
    video,
    soundChip: new FakeSoundChip(),
    cmos,
    ddNoise: { seek: () => 0, spinUp() {}, spinDown() {} }
  });

  // Master 128's internal ROM layout: Terminal F, BASIC IV C, DFS 9.
  // Slots 4-7 remain SWRAM; MOS is mapped separately at the OS address space.
  cpu.ramRomOs.fill(0xff, cpu.romOffset);
  cpu.ramRomOs.set(firmware.terminal, cpu.romOffset + TERMINAL_ROM_SLOT * 16384);
  cpu.ramRomOs.set(firmware.basic, cpu.romOffset + BASIC_ROM_SLOT * 16384);
  cpu.ramRomOs.set(firmware.dfs, cpu.romOffset + DFS_ROM_SLOT * 16384);
  cpu.ramRomOs.set(firmware.mos, cpu.osOffset);
  let stopped = false;
  let hook;
  let hookRemoved = false;
  const removeHook = () => {
    if (hook && !hookRemoved) hook.remove();
    hookRemoved = true;
  };
  try {
    if (tape) cpu.acia.setTape(tape);
    if (disk) cpu.fdc.loadDisc(0, disk);
    await cpu.initialise(); // os: [] prevents upstream or network firmware access.
    signal?.throwIfAborted();

    let bootCycles = 0;
    let installed = false;
    let keyIndex = 0;
    let keyDown = false;
    let keyCycles = 0;
    let bootText = "";
    let idle = false;
    const keys = stringToBBCKeys(command);
    hook = cpu.debugInstruction.add(address => {
      const wrch = cpu.readmem(0x20e) | (cpu.readmem(0x20f) << 8);
      if (address === wrch) {
        const code = cpu.a & 0xff;
        if (code >= 0x20 && code <= 0x7e) bootText += String.fromCharCode(code);
        else if (code === 0x0d || code === 0x0a) bootText += "\n";
        if (bootText.length > 1024) bootText = bootText.slice(-1024);
        idle = MASTER_READY_TEXT.test(bootText);
      }
      return false;
    });

    return {
      cpu, video, pixels, model: MODEL_ID, command,
      get loaded() { return tape ? cpu.acia.tape === tape : cpu.fdc.drives[0].disc === disk; },
      get started() { return installed && keyIndex === keys.length; },
      tick(cycles = 40000) {
        if (stopped) return;
        signal?.throwIfAborted();
        cpu.execute(cycles);
        if (!installed) {
          bootCycles += cycles;
          if (idle) {
            installed = true;
            removeHook();
          } else if (bootCycles > 30000000) {
            const wrch = cpu.readmem(0x20e) | (cpu.readmem(0x20f) << 8);
            const diagnostics = `PC=$${cpu.pc.toString(16)}, ACCCON=$${cpu.acccon.toString(16)}, ` +
              `ROMSEL=$${cpu.romsel.toString(16)}, WRCHV=$${wrch.toString(16)}, ` +
              `output=${JSON.stringify(bootText.slice(-80))}`;
            removeHook();
            cpu.stop();
            throw new Error(`BBC Master 128 did not reach the BASIC IV prompt (${diagnostics}). Check the separate firmware images.`);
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
        if (stopped) return;
        stopped = true;
        removeHook();
        cpu.sysvia.clearKeys();
        if (disk) cpu.fdc.loadDisc(0, null);
        cpu.stop();
      }
    };
  } catch (error) {
    stopped = true;
    removeHook();
    if (disk) cpu.fdc.loadDisc(0, null);
    cpu.stop();
    throw error;
  }
}

export { MODEL_ID as BBC_MASTER_RUN_MODEL };
