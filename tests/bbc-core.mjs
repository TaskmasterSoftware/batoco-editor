// Synthetic CPU/loader checks ONLY: these do not prove BBC BASIC execution.
import assert from "node:assert/strict";
import { prepareBbcModelB, inspectBbcProgram } from "../batoco-editor/assets/bbc-loader.js";
import { loadData } from "../batoco-editor/third-party/jsbeeb/src/utils.js";

const program = Uint8Array.of(13, 0, 10, 7, 0xf1, 49, 58, 13, 255);
assert.deepEqual(inspectBbcProgram(program), program);
const wrapped = new Uint8Array(program.length + 8);
wrapped.set(program, 4);
assert.deepEqual(inspectBbcProgram(wrapped.subarray(4, -4)), program);
for (const bad of [new Uint8Array(), program.slice(1), program.slice(0, -1),
  Uint8Array.from([...program, 0]), Uint8Array.of(13, 0, 10, 255, 13, 255),
  Uint8Array.of(13, 128, 0, 5, 0xe0, 13, 255),
  Uint8Array.of(13, 0, 20, 5, 0xe0, 13, 0, 10, 5, 0xe0, 13, 255)]) {
  assert.throws(() => inspectBbcProgram(bad));
}
await assert.rejects(() => loadData("https://example.invalid/roms/os.rom"), /disabled/);
const controller = new AbortController();
controller.abort();
await assert.rejects(() => prepareBbcModelB({signal: controller.signal}), { name: "AbortError" });
await assert.rejects(() => prepareBbcModelB({id: "ELECTRON", programBytes: program}), /Only BBC/);
await assert.rejects(() => prepareBbcModelB({programBytes: program, firmware: {os: new Uint8Array(8192)}}), /16 KiB/);

function syntheticFirmware(idle = false) {
  const os = new Uint8Array(16384).fill(0xea);
  // LDA #123 : STA $4000 : JMP $C005 (or the test-only editor loop).
  os.set([0xa9, 123, 0x8d, 0, 0x40, 0x4c, idle ? 0x81 : 0x05, idle ? 0xe5 : 0xc0]);
  if (idle) os.set([0x4c, 0x81, 0xe5], 0x2581);
  os.set([0, 0xc0, 0, 0xc0, 0, 0xc0], 0x3ffa);
  return { os, basic: new Uint8Array(16384).fill(0xff) };
}
const machine = await prepareBbcModelB({firmware: syntheticFirmware(), programBytes: program});
assert.equal(machine.cpu.model.isMaster, false);
assert.equal(machine.cpu.model.nmos, true);
assert(machine.cpu.model.swram.every(value => value === false));
machine.tick();
assert.equal(machine.cpu.readmem(0x4000), 123);
assert.equal(machine.loaded, false);
machine.exit();
const before = machine.cpu.currentCycles;
machine.tick();
assert.equal(machine.cpu.currentCycles, before);
const loader = await prepareBbcModelB({firmware: syntheticFirmware(true), programBytes: program});
for (let frame = 0; frame < 100; frame++) loader.tick();
assert.equal(loader.loaded, true);
assert.equal(loader.started, true);
assert.deepEqual(loader.cpu.ramRomOs.slice(0x1900, 0x1900 + program.length), program);
assert.equal(loader.cpu.readmem(0x18), 0x19);
assert.equal(loader.cpu.readmem(2) | loader.cpu.readmem(3) << 8, 0x1900 + program.length);
loader.exit();
console.log("BBC synthetic CPU, native record validation, injection, keyboard queue and cancellation passed. NOT BASIC execution proof.");
