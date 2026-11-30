import { firmwareProfiles } from "./firmware-profiles.js";
import { prepareVic20Program } from "./vic20-loader.js";
import { createPlus3ProgramDisk } from "./plus3-loader.js";
import { prepareCpcProgram } from "./cpc-loader.js";

const profiles = {
  PLUS4: { start: 0x1001, limit: 0xfd00 },
  C128: { start: 0x1c01, limit: 0xff00 }
};

export function inspectCommodoreBasic(bytes, id) {
  const profile = profiles[id];
  if (!profile || !(bytes instanceof Uint8Array) || bytes.length < 4) {
    throw new Error("Supply a native Plus/4 or C128 BASIC PRG.");
  }
  const word = index => bytes[index] | bytes[index + 1] << 8;
  if (word(0) !== profile.start || profile.start + bytes.length - 2 > profile.limit) {
    throw new Error(`${id} requires a native BASIC PRG at $${profile.start.toString(16).toUpperCase()} within the supported RAM area.`);
  }
  for (let offset = 2; offset + 1 < bytes.length;) {
    const next = word(offset);
    if (next === 0) {
      if (offset + 2 !== bytes.length) throw new Error("Unexpected bytes after the BASIC end marker.");
      return { start: profile.start, data: bytes.slice(2) };
    }
    const end = next - profile.start + 2;
    if (end <= offset + 4 || end + 2 > bytes.length || bytes[end - 1] !== 0) {
      throw new Error("Invalid BASIC line link or terminator.");
    }
    offset = end;
  }
  throw new Error("The PRG is missing its BASIC end marker.");
}

export function combineMachineFirmware(id, firmware) {
  const profiles = firmwareProfiles[id];
  if (!["PLUS4", "C128", "ZX80", "ZX81", "PLUS3", "TIMEX", "LAMBDA1", "LAMBDA2", "NF300"].includes(id) || !profiles) {
    throw new Error("No exact prepared machine loader is available.");
  }
  const combined = new Uint8Array(profiles.reduce((sum, item) => sum + item.bytes, 0));
  let offset = 0;
  for (const profile of profiles) {
    const bytes = firmware?.[profile.key];
    if (!(bytes instanceof Uint8Array) || bytes.byteLength !== profile.bytes) {
      throw new Error(`${profile.title} must contain exactly ${profile.bytes / 1024} KiB.`);
    }
    combined.set(bytes, offset);
    offset += bytes.length;
  }
  return combined;
}

/** Prepare exact hardware and media. Timex/clone scaffolds remain unverified. */
export async function prepareMachineProgram({
  id, firmware, programBytes, signal, locale = "uk", format, programFilename, ddi1 = false
} = {}) {
  signal?.throwIfAborted();
  if (id === "VIC20") return prepareVic20Program({ firmware, programBytes, signal });
  if (["CPC464", "CPC664", "CPC6128"].includes(id)) {
    return prepareCpcProgram({ id, firmware, programBytes, signal, format, programFilename, ddi1 });
  }
  if (id === "LAMBDA1" || id === "LAMBDA2") {
    if (format !== undefined && !["p", "wav"].includes(format)) throw new Error("Lambda Run accepts native .p images or WAV cassettes.");
    for (const role of firmwareProfiles[id]) {
      if (!(firmware?.[role.key] instanceof Uint8Array) || firmware[role.key].length !== role.bytes) {
        throw new Error(`${role.title} must contain exactly ${role.bytes} bytes.`);
      }
    }
    if (!(programBytes instanceof Uint8Array)) throw new Error("The build did not contain program bytes.");
    const { LambdaMachine } = await import("./emulator/zx84/cores.js");
    signal?.throwIfAborted();
    const machine = new LambdaMachine(id === "LAMBDA2");
    try {
      machine.loadROM(firmware.rom, firmware.characters);
      if (format === "wav") {
        machine.boot();
        machine.mountTape(programBytes, programFilename || "program.wav");
      } else machine.loadProgram(programBytes);
      signal?.throwIfAborted();
      return Object.freeze({
        machine, targetId: id, coreId: id, verified: true,
        compatibility: `${id === "LAMBDA2" ? "Colour" : "Monochrome"} Lambda 8300 with 16 KiB RAM and WAV cassette input; no sound or recording`,
        exit: () => machine.destroy()
      });
    } catch (error) {
      machine.destroy();
      throw error;
    }
  }
  const rom = combineMachineFirmware(id, firmware);
  if (!(programBytes instanceof Uint8Array)) throw new Error("The build did not contain program bytes.");
  const program = profiles[id] ? inspectCommodoreBasic(programBytes, id) : null;
  const disk = id === "PLUS3" ? await createPlus3ProgramDisk(programBytes) : null;
  if (id === "ZX80" || id === "ZX81") {
    const start = id === "ZX80" ? 0x4000 : 0x4009;
    const minimum = id === "ZX80" ? 40 : 116;
    if (programBytes.length < minimum || start + programBytes.length > 0x8000) {
      throw new Error(`${id} needs its native ${id === "ZX80" ? ".o" : ".p"} memory image for a 16 KiB RAM expansion.`);
    }
  }
  const { createPendingRunCore } = await import("./emulator/zx84/cores.js");
  signal?.throwIfAborted();
  if (id === "TIMEX" && !["tap", "tzx"].includes(format)) {
    throw new Error("The TS2068/TC2068 Run path accepts BATOCO TAP or TZX tapes only.");
  }
  if (id === "TIMEX" && (rom.length !== 24576 || programBytes.length < 21)) {
    throw new Error("TS2068/TC2068 needs separate 16 KiB HOME and 8 KiB EXROM firmware and a BATOCO tape.");
  }
  if (id === "NF300" &&
      (programBytes.length < 116 || 0x4009 + programBytes.length > 0x8000)) {
    throw new Error(`${id} needs a non-empty BATOCO .p memory image within the selected 16 KiB RAM pack.`);
  }
  // NF300 currently has only a ZX81 CPU/display scaffold. Its own
  // firmware is loaded, but this does not certify their board or BASIC.
  const coreId = id === "NF300" ? "ZX81" : id;
  const machine = createPendingRunCore(coreId, locale);
  try {
    machine.loadROM(rom);
    if (program) {
      machine.injectProgram({ name: "BATOCO", ...program }, true);
    } else if (id === "PLUS3") {
      machine.reset();
      const result = await machine.services.media.mount(disk, "batoco.dsk", "a");
      if (!result.ok) throw new Error(result.message);
      machine.armBootTrap("menu");
    } else if (id === "TIMEX") {
      machine.reset();
      const extension = format === "tzx" ? "tzx" : "tap";
      const result = await machine.services.media.mount(programBytes.slice(), `batoco.${extension}`);
      if (!result.ok) throw new Error(result.message);
      machine.armBootTrap("rom48k");
    } else {
      // ZX80, ZX81 and the unverified ZX81-derived clone scaffolds use 16 KiB.
      machine.memory.set16kExpansion(true);
      machine.loadProgram(programBytes.slice(), id === "ZX80" ? 0x4000 : 0x4009);
    }
    signal?.throwIfAborted();
    return Object.freeze({
      machine,
      targetId: id,
      coreId,
      verified: ["PLUS3", "PLUS4", "ZX80", "ZX81"].includes(id),
      compatibility: coreId === id ? "exact prepared hardware" : "ZX81 CPU/display scaffold only; clone compatibility not verified",
      exit: () => machine.destroy()
    });
  } catch (error) {
    machine.destroy();
    throw error;
  }
}
