// BATOCO Electron program loader and keyboard timing glue.
// Copyright (C) 2026 Replit Agent
// Distributed under the GNU GPL version 2; see ../elkjs/LICENSE.

const ELECTRON_ROM_SIZE = 0x4000;
const ELECTRON_BOOT_FRAME_LIMIT = 6000;
const UEF_HEADER = [0x55, 0x45, 0x46, 0x20, 0x46, 0x69, 0x6c, 0x65, 0x21, 0];
const ELECTRON_TAPE_TICKS_PER_SECOND = 15600;

export function inspectElectronUef(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.length < 18) {
    throw new Error("Electron Run needs a BATOCO UEF cassette image.");
  }
  if (!UEF_HEADER.every((byte, index) => bytes[index] === byte) ||
      bytes[10] !== 0x0a || bytes[11] !== 0) {
    throw new Error("Electron Run needs a valid UEF 0.10 cassette image.");
  }

  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const events = [];
  let offset = 12;
  let targetFound = false;
  let blockCount = 0;
  while (offset < bytes.length) {
    if (offset + 6 > bytes.length) throw new Error("The Electron UEF has a truncated chunk header.");
    const type = view.getUint16(offset, true);
    const length = view.getUint32(offset + 2, true);
    offset += 6;
    if (length > bytes.length - offset) throw new Error("The Electron UEF contains a truncated chunk.");
    const data = bytes.subarray(offset, offset + length);
    switch (type) {
      case 0x0005:
        if (length !== 1 || data[0] !== 0x10) {
          throw new Error("Run needs a UEF cassette image marked for the Acorn Electron.");
        }
        targetFound = true;
        break;
      case 0x0100:
        if (length < 21 || data[0] !== 0x2a) {
          throw new Error("The Electron UEF contains an invalid Acorn cassette data block.");
        }
        if (data.indexOf(0, 1) < 2 || data.indexOf(0, 1) > 11) {
          throw new Error("The Electron cassette block has an invalid filename header.");
        }
        events.push({ type: "data", bytes: data });
        blockCount++;
        break;
      case 0x0110:
        if (length !== 2) throw new Error("The Electron UEF contains an invalid carrier chunk.");
        events.push({ type: "carrier", cycles: view.getUint16(offset, true) });
        break;
      case 0x0111:
        if (length !== 4) throw new Error("The Electron UEF contains an invalid carrier-with-dummy chunk.");
        events.push({
          type: "carrier",
          cycles: view.getUint16(offset, true) + view.getUint16(offset + 2, true)
        });
        break;
      case 0x0116:
        if (length !== 4) throw new Error("The Electron UEF contains an invalid tape-gap chunk.");
        events.push({ type: "gap", seconds: view.getFloat32(offset, true) });
        break;
    }
    offset += length;
  }
  if (!targetFound) throw new Error("The Electron UEF is missing its machine marker.");
  if (!blockCount) throw new Error("The Electron UEF does not contain a cassette data block.");
  return events;
}

export function prepareAcornElectron({
  firmware, tapeBytes, signal, canvasId = "screen"
} = {}) {
  signal?.throwIfAborted();
  const tapeEvents = inspectElectronUef(tapeBytes);
  for (const key of ["os", "basic"]) {
    if (!(firmware?.[key] instanceof Uint8Array) || firmware[key].byteLength !== ELECTRON_ROM_SIZE) {
      throw new Error(`Electron ${key === "os" ? "OS" : "BASIC II"} requires its own 16 KiB ROM.`);
    }
  }
  const core = globalThis.ElkJs;
  if (!core?.Sheila || !core?.Keyboard || !core?.Memory || !core?.Display || !core?.Processor) {
    throw new Error("The local Acorn Electron core did not load.");
  }

  const sheila = core.Sheila();
  const keyboard = core.Keyboard();
  const memory = core.Memory({ sheila, keyboard });
  memory.setFirmware(firmware.os, firmware.basic);
  const display = core.Display({ sheila, memory, output: canvasId });
  const processor = core.Processor({ memory, sheila, display });
  processor.initialise();
  processor.reset6502();

  let stopped = false;
  let frameCount = 0;
  let keyIndex = 0;
  let keyTicks = 0;
  let tapeEventIndex = 0;
  let tapeTicks = 0;
  let tapeDataOffset = 0;
  let tapeDataBit = -1;
  let cassetteBytesDelivered = 0;
  const tapeEventLimit = Math.max(1, tapeEvents.length);
  const keySequence = [];
  const appendKey = keyCode => keySequence.push({ down: [keyCode] }, { up: [keyCode] });
  for (const keyCode of [67, 72, 65, 73, 78, 32]) appendKey(keyCode); // CHAIN and a space.
  for (let quote = 0; quote < 2; quote++) {
    keySequence.push({ down: [16, 50] }, { up: [50, 16] }); // Shift+2 is a quote.
  }
  appendKey(13);

  function tapeTick() {
    if (!sheila.tapeMotor || tapeEventIndex >= tapeEventLimit) return;
    const event = tapeEvents[tapeEventIndex];
    tapeTicks++;
    if (event.type === "carrier") {
      if (tapeTicks === 1) sheila.trigger_hightone();
      if (tapeTicks >= event.cycles * 13 / 4) {
        tapeEventIndex++;
        tapeTicks = 0;
      }
      return;
    }
    if (event.type === "gap") {
      if (tapeTicks >= event.seconds * ELECTRON_TAPE_TICKS_PER_SECOND) {
        tapeEventIndex++;
        tapeTicks = 0;
      }
      return;
    }
    if (tapeTicks < 13) return;
    tapeTicks = 0;
    const previousBit = tapeDataBit++;
    if (previousBit === 8) {
      tapeDataBit = 0;
      sheila.clear_receive();
      if (++tapeDataOffset >= event.bytes.length) {
        tapeEventIndex++;
        tapeDataOffset = 0;
        tapeDataBit = -1;
      }
    } else if (tapeDataBit === 7) {
      sheila.setTapeData(event.bytes[tapeDataOffset]);
      sheila.casetteDataRead = false;
      sheila.trigger_receive();
      cassetteBytesDelivered++;
    }
  }

  function basicReady() {
    const wrch = memory.readRam(0x20e, 2);
    const writeCharacter = wrch[0] | (wrch[1] << 8);
    const page = memory.readRam(0x18, 1)[0];
    return writeCharacter >= 0xc000 && page >= 0x0e && page < 0x80;
  }

  return {
    cpu: processor,
    memory,
    keyboard,
    sheila,
    display,
    get loaded() { return true; },
    get ready() { return basicReady(); },
    get started() { return keyIndex === keySequence.length; },
    get frameCount() { return frameCount; },
    get tapeMotorOn() { return sheila.tapeMotor; },
    get cassetteBytesDelivered() { return cassetteBytesDelivered; },
    get tapeFinished() { return tapeEventIndex >= tapeEventLimit; },
    tick() {
      if (stopped) return;
      signal?.throwIfAborted();
      display.startFrame();
      for (let row = 0; row < 312; row++) {
        display.startRow();
        processor.runCode();
        display.processRow();
        tapeTick();
        if (display.beamRow === 99) sheila.trigger_rtc();
        if (display.beamRow === 255) sheila.trigger_vbl();
      }
      frameCount++;

      if (keyIndex < keySequence.length && basicReady()) {
        keyTicks++;
        if (keyTicks >= 5) {
          keyTicks = 0;
          const action = keySequence[keyIndex++];
          for (const keyCode of action.down || []) keyboard.keyDown(keyCode);
          for (const keyCode of action.up || []) keyboard.keyUp(keyCode);
        }
      }
      if (!basicReady() && frameCount >= ELECTRON_BOOT_FRAME_LIMIT) {
        throw new Error("Electron OS did not initialize BASIC before the Run startup limit.");
      }
    },
    exit() {
      stopped = true;
      keyboard.releaseAll();
    }
  };
}
