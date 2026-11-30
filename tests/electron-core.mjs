// Synthetic core checks only. These do not prove Electron BASIC compatibility.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { prepareAcornElectron, inspectElectronUef } from "../batoco-editor/third-party/elkjs/batoco-loader.js";

function chunk(type, data) {
  const bytes = new Uint8Array(6 + data.length);
  const view = new DataView(bytes.buffer);
  view.setUint16(0, type, true);
  view.setUint32(2, data.length, true);
  bytes.set(data, 6);
  return bytes;
}

function electronUef({ timing = false, blocks = 1 } = {}) {
  const dataBlocks = Array.from({ length: blocks }, (_, index) => {
    const block = new Uint8Array(28);
    block.set([0x2a, 84, 69, 83, 84, 0], 0);
    const blockView = new DataView(block.buffer);
    blockView.setUint32(6, 0xffff0e00, true);
    blockView.setUint32(10, 0xffff0e00, true);
    blockView.setUint16(14, index, true);
    blockView.setUint16(16, 1, true);
    block[18] = index === blocks - 1 ? 0x80 : 0;
    block[25] = 0x0d + index;
    return block;
  });
  const parts = [
    Uint8Array.of(0x55, 0x45, 0x46, 0x20, 0x46, 0x69, 0x6c, 0x65, 0x21, 0, 0x0a, 0),
    chunk(0x0005, Uint8Array.of(0x10))
  ];
  if (timing) parts.push(chunk(0x0111, Uint8Array.of(4, 0, 0xdc, 0x2e)));
  for (const [index, block] of dataBlocks.entries()) {
    parts.push(chunk(0x0100, block));
    if (timing) parts.push(chunk(0x0110, Uint8Array.of(0xe0, 0x2e)));
    if (index < dataBlocks.length - 1) {
      const gap = new Uint8Array(4);
      new DataView(gap.buffer).setFloat32(0, 0.25, true);
      parts.push(chunk(0x0116, gap));
    }
  }
  if (timing) {
    const gap = new Uint8Array(4);
    new DataView(gap.buffer).setFloat32(0, 0.25, true);
    parts.push(chunk(0x0116, gap));
  }
  const bytes = new Uint8Array(parts.reduce((sum, part) => sum + part.length, 0));
  let offset = 0;
  for (const part of parts) {
    bytes.set(part, offset);
    offset += part.length;
  }
  return bytes;
}

const tapeBytes = electronUef();
assert.equal(inspectElectronUef(tapeBytes).filter(event => event.type === "data").length, 1);
assert.deepEqual(inspectElectronUef(electronUef({ timing: true })).map(event => event.type),
  ["carrier", "data", "carrier", "gap"]);
const multiBlockTape = electronUef({ blocks: 2 });
assert.equal(inspectElectronUef(multiBlockTape).filter(event => event.type === "data").length, 2,
  "Electron UEF parser must retain each data block across a boundary");
assert.deepEqual(inspectElectronUef(multiBlockTape).map(event => event.type),
  ["data", "gap", "data"], "Electron UEF playback must preserve the inter-block gap");
assert.throws(() => inspectElectronUef(tapeBytes.slice(1)), /UEF/);
assert.throws(() => inspectElectronUef(new Uint8Array()), /UEF/);

const context = {
  createImageData(width, height) {
    return { data: new Uint8ClampedArray(width * height * 4) };
  },
  putImageData() {}
};
globalThis.document = {
  getElementById: () => ({ getContext: () => context })
};
globalThis.ElkJs = {};
for (const file of ["sheila.js", "keyboard.js", "memory.js", "display.js", "processor.js"]) {
  vm.runInThisContext(readFileSync(new URL(`../batoco-editor/third-party/elkjs/src/${file}`, import.meta.url), "utf8"), {
    filename: file
  });
}

const os = new Uint8Array(16384).fill(0xea);
const basic = new Uint8Array(16384).fill(0xff);
basic[0x2000] = 0x5a;
os[0] = 0xa5;
os.set([0xee, 0x00, 0x20, 0x4c, 0x00, 0xd0], 0x1000); // INC $2000; JMP $D000
os.set([0x00, 0xd0, 0x00, 0xd0, 0x00, 0xd0], 0x3ffa);
const sheila = ElkJs.Sheila();
sheila.write(0xfe06, 31);
sheila.write(0xfe07, 2);
assert.equal(sheila.soundMode, 1, "Electron FE07 did not select tone output");
assert.equal(sheila.soundFreq, 1000000 / (16 * 32), "Electron FE06 tone frequency is incorrect");
sheila.write(0xfe07, 0);
assert.equal(sheila.soundMode, 0, "Electron FE07 did not stop tone output");
assert.equal(sheila.soundFreq, 0, "Electron tone remained active after switching back to cassette input");
const keyboard = ElkJs.Keyboard();
const memory = ElkJs.Memory({ sheila, keyboard });
assert.throws(() => memory.setFirmware(new Uint8Array(8192), basic), /16 KiB/);
memory.setFirmware(os, basic);
assert.equal(memory.loaded, 2);
assert.equal(memory.readmem(0xc000), 0xa5);
assert.equal(memory.readmem(0xa000), 0x5a);
assert.throws(() => memory.loadRam(0x7fff, Uint8Array.of(1, 2)), /32 KiB/);

sheila.romBank = 8;
const rowAddress = 0xbfff ^ (1 << 9);
keyboard.keyDown(82); // R, row 9
assert.equal(memory.readmem(rowAddress), 0x02);
keyboard.keyUp(82);
assert.equal(memory.readmem(rowAddress), 0);
sheila.romBank = 0;

const display = ElkJs.Display({ sheila, memory, output: "screen" });
const cpu = ElkJs.Processor({ memory, sheila, display });
cpu.initialise();
cpu.reset6502();
assert.equal(cpu.getPC(), 0xd000);
assert.equal(cpu.makeSnapshotData()[5], 0xfd, "6502 reset must leave the stack pointer at $FD");

function runVisibleMemoryWrites(displayOn) {
  memory.reset();
  cpu.reset6502();
  display.displayOn = displayOn;
  const waitsBefore = cpu.getRamSyncWaitCount();
  for (let frame = 0; frame < 80; frame++) {
    cpu.runCode();
  }
  return { writes: memory.readRam(0x2000, 1)[0], waits: cpu.getRamSyncWaitCount() - waitsBefore };
}
const visible = runVisibleMemoryWrites(true);
const blanked = runVisibleMemoryWrites(false);
assert(visible.writes > 0, "Electron CPU test did not write RAM");
assert(visible.waits > 0, "Electron CPU RAM accesses did not observe display contention");
assert.equal(blanked.waits, 0, "RAM accesses should not contend while the display is blanked");

os.set([0xa2, 0x00, 0xa9, 0x01, 0x1f, 0x00, 0x20, 0x4c, 0x07, 0xd0], 0x1000);
memory.setFirmware(os, basic);
memory.reset();
memory.loadRam(0x2000, Uint8Array.of(2));
cpu.reset6502();
cpu.runCode();
assert.equal(memory.readRam(0x2000, 1)[0], 4, "NMOS SLO absolute,X did not update memory");
assert.equal(cpu.getA(), 5, "NMOS SLO absolute,X did not update the accumulator");
assert.deepEqual(cpu.getUnknownOpcodes(), [], "Supported SLO opcode was counted as unknown");

let observed = false;
cpu.setInstructionObserver((address, accumulator) => {
  if (address === 0xd000 && accumulator === 0) observed = true;
});
cpu.reset6502();
cpu.runCode();
cpu.setInstructionObserver(null);
assert(observed, "Read-only CPU instruction observer was not called");

const machine = prepareAcornElectron({
  firmware: { os, basic },
  tapeBytes: multiBlockTape
});
assert.equal(machine.loaded, true, "Electron UEF was not mounted");
machine.memory.loadRam(0x20e, Uint8Array.of(0x2d, 0xde));
machine.memory.loadRam(0x18, Uint8Array.of(0x0e));
machine.sheila.write(0xfe07, 0x40);
for (let frame = 0; frame < 120; frame++) machine.tick();
assert.equal(machine.frameCount, 120);
assert.equal(machine.cassetteBytesDelivered, 56,
  "Electron UEF playback must deliver bytes from both data blocks");
assert(machine.tapeFinished, "Electron UEF playback did not advance past the second data block");
assert(machine.started, "Electron did not type CHAIN \"\" through the keyboard");
assert.equal(machine.memory.readRam(0x18, 1)[0], 0x0e, "Electron PAGE must be a page number, not a little-endian address");
assert.equal(machine.memory.readRam(0x19, 1)[0], 0, "Electron loader clobbered the adjacent zero-page variable");
assert.deepEqual(machine.memory.readRam(0x0e00, 1), Uint8Array.of(0), "Electron Run must not inject native .bbc bytes into RAM");
machine.exit();
assert.throws(() => prepareAcornElectron({
  firmware: { os, basic: new Uint8Array(8192) },
  tapeBytes
}), /16 KiB/);

delete globalThis.document;
delete globalThis.ElkJs;
console.log("Electron synthetic core checks passed (ROM, RAM, keyboard matrix and display wait states). NOT BASIC execution proof.");
