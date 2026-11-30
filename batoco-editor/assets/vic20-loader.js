import { vic20Firmware } from "./firmware-profiles.js";

const BASIC_START = 0x1001;
const BASIC_LIMIT = 0x1e00; // Screen RAM begins here on the unexpanded 5 KiB VIC.

/** Validate a standard, linked BASIC PRG, not a raw file or disk image. */
export function inspectVic20Prg(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.length < 4) {
    throw new Error("Supply a VIC-20 BASIC PRG containing its two-byte load address.");
  }
  const word = offset => bytes[offset] | (bytes[offset + 1] << 8);
  const start = word(0);
  if (start !== BASIC_START) {
    throw new Error("This prepared loader supports only unexpanded VIC-20 BASIC PRGs at $1001.");
  }
  const end = start + bytes.length - 2;
  if (end > BASIC_LIMIT) {
    throw new Error("This PRG does not fit the unexpanded VIC-20 BASIC area before screen RAM at $1E00.");
  }
  let cursor = 2;
  while (cursor + 1 < bytes.length) {
    const next = word(cursor);
    if (next === 0) {
      if (cursor + 2 !== bytes.length) throw new Error("Unexpected bytes after the BASIC end marker.");
      return { start, end, data: bytes.slice(2) };
    }
    const nextOffset = next - start + 2;
    if (nextOffset <= cursor + 4 || nextOffset + 2 > bytes.length || bytes[nextOffset - 1] !== 0) {
      throw new Error("The PRG contains an invalid BASIC line link or terminator.");
    }
    cursor = nextOffset;
  }
  throw new Error("The PRG is missing its two-byte BASIC end marker.");
}

/**
 * Install user-supplied firmware and queue an actual converter PRG in the
 * exact VIC-20 core. Does NOT start a display loop or enable the Run button.
 * The result is deliberately unverified until firmware-backed BASIC tests
 * and the complete display/input/lifecycle integration have passed.
 */
export async function prepareVic20Program({ firmware, programBytes, signal } = {}) {
  signal?.throwIfAborted();
  const program = inspectVic20Prg(programBytes);
  let total = 0;
  for (const profile of vic20Firmware) {
    if (!(firmware?.[profile.key] instanceof Uint8Array) ||
        firmware[profile.key].byteLength !== profile.bytes) {
      throw new Error(`${profile.title} must contain exactly ${profile.bytes / 1024} KiB.`);
    }
    total += profile.bytes;
  }
  const rom = new Uint8Array(total);
  let offset = 0;
  for (const profile of vic20Firmware) {
    rom.set(firmware[profile.key], offset);
    offset += profile.bytes;
  }
  const { createPendingRunCore } = await import("./emulator/zx84/cores.js");
  signal?.throwIfAborted();
  const machine = createPendingRunCore("VIC20");
  try {
    if (machine.basicStart !== BASIC_START) throw new Error("Unexpected VIC-20 RAM configuration.");
    machine.loadROM(rom);
    machine.injectProgram({ name: "BATOCO", start: program.start, data: program.data }, true);
    return Object.freeze({
      machine,
      verified: false,
      loadAddress: program.start,
      programBytes: program.data.byteLength,
      exit: () => machine.destroy(),
    });
  } catch (error) {
    machine.destroy();
    throw error;
  }
}
