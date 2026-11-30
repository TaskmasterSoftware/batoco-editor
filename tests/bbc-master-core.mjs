// Synthetic Master CPU/loader checks only; these do not prove BASIC IV execution.
import assert from "node:assert/strict";
import {
  BBC_MASTER_RUN_MODEL, inspectBbcMasterDfsDisk, inspectBbcMasterUef, prepareBbcMaster
} from "../batoco-editor/assets/bbc-master-loader.js";
import { loadData } from "../batoco-editor/third-party/jsbeeb/src/utils.js";

function chunk(id, data) {
  const bytes = new Uint8Array(6 + data.length);
  const view = new DataView(bytes.buffer);
  view.setUint16(0, id, true);
  view.setUint32(2, data.length, true);
  bytes.set(data, 6);
  return bytes;
}
function masterUef(machine = 0x30) {
  const chunks = [
    chunk(0x0005, Uint8Array.of(machine)),
    chunk(0x0111, Uint8Array.of(1, 0, 1, 0)),
    chunk(0x0100, Uint8Array.of(0x2a, 0x41, 0x42, 0x43)),
    chunk(0x0116, Uint8Array.of(0, 0, 0x80, 0x3f))
  ];
  const bytes = new Uint8Array(12 + chunks.reduce((sum, item) => sum + item.length, 0));
  bytes.set(new TextEncoder().encode("UEF File!\0"));
  bytes[10] = 10;
  let offset = 12;
  for (const item of chunks) {
    bytes.set(item, offset);
    offset += item.length;
  }
  return bytes;
}
function masterDfsDisk(name = "DEMO", size = 100 * 1024) {
  const bytes = new Uint8Array(size).fill(0);
  bytes.set(Buffer.from("TESTDISK"), 0);
  bytes.set(Buffer.from("TESTDISK"), 256);
  const entry = Buffer.from(name.padEnd(7, " "));
  bytes.set(entry, 8);
  bytes[15] = "$".charCodeAt(0);
  bytes[264] = 0x00; // Load address, low byte.
  bytes[265] = 0x19;
  bytes[268] = 3; // Three-byte tokenized BASIC file.
  bytes[511] = 1 << 3;
  return bytes;
}
const tapeBytes = masterUef();
const firmware = () => {
  const mos = new Uint8Array(16384).fill(0xea);
  const code = [0xa9, 0x00, 0x8d, 0x0e, 0x02, 0xa9, 0xc1, 0x8d, 0x0f, 0x02];
  for (const character of "BASIC IV>") {
    code.push(0xa9, character.charCodeAt(0), 0x20, 0x00, 0xc1);
  }
  const loop = code.length;
  code.push(0x4c, loop & 0xff, (loop >> 8) + 0xc0);
  mos.set(code);
  mos.set(Buffer.from("OS 3.20"), 0x2000);
  mos[0x100] = 0x60; // Test-only OSWRCH vector target.
  mos.set([0x00, 0xc0, 0x00, 0xc0, 0x00, 0xc0], 0x3ffa);
  const basic = new Uint8Array(16384).fill(0x42);
  basic.set([0xc9, 0x01, 0xf0, 0x27, 0x60, 0xea, 0x60, 0x0e, 0x04]);
  basic.set(Buffer.from("BASIC"), 9);
  const terminal = new Uint8Array(16384).fill(0x54);
  terminal.set(Buffer.from("TERMINAL"), 0x100);
  const dfs = new Uint8Array(16384).fill(0x44);
  dfs.set(Buffer.from("DFS"), 0x100);
  return {
    mos,
    terminal,
    basic,
    dfs
  };
};

assert.equal(BBC_MASTER_RUN_MODEL, "bbc-master128-mos320-basic4");
await assert.rejects(() => loadData("https://example.invalid/roms/master.rom"), /disabled/);
assert.equal(inspectBbcMasterUef(tapeBytes).byteLength, tapeBytes.byteLength);
assert.throws(() => inspectBbcMasterUef(masterUef(0x20)), /different Acorn computer/);
assert.throws(() => inspectBbcMasterUef(new Uint8Array([1, 2, 3])), /UEF cassette image/);
const truncatedUef = tapeBytes.slice(0, -1);
assert.throws(() => inspectBbcMasterUef(truncatedUef), /truncated chunk/);
const aborted = new AbortController();
aborted.abort();
await assert.rejects(
  () => prepareBbcMaster({ signal: aborted.signal }),
  { name: "AbortError" }
);
await assert.rejects(
  () => prepareBbcMaster({ id: "BBCMICRO", firmware: firmware(), tapeBytes }),
  /Only BBC Master/
);
await assert.rejects(
  () => prepareBbcMaster({ firmware: { mos: new Uint8Array(8192) }, tapeBytes }),
  /MOS 3\.20/
);
const wrongTerminal = firmware();
wrongTerminal.terminal.fill(0);
await assert.rejects(
  () => prepareBbcMaster({ firmware: wrongTerminal, tapeBytes }),
  /Terminal ROM/
);
await assert.rejects(
  () => prepareBbcMaster({ firmware: firmware(), tapeBytes: new Uint8Array([1, 2]) }),
  /UEF cassette image/
);
const diskBytes = masterDfsDisk();
const catalogue = inspectBbcMasterDfsDisk(diskBytes, "test.ssd");
assert.equal(catalogue.title, "TESTDISK");
assert.deepEqual(catalogue.files, [{ name: "DEMO", directory: "$", path: "$.DEMO" }]);
assert.equal(inspectBbcMasterDfsDisk(masterDfsDisk("SIDE", 200 * 1024), "double.dsd").format, "dsd");
const invalidTitle = masterDfsDisk();
invalidTitle[256] = "X".charCodeAt(0);
assert.throws(() => inspectBbcMasterDfsDisk(invalidTitle, "bad.ssd"), /catalogue titles/);
assert.throws(() => inspectBbcMasterDfsDisk(diskBytes, "wrong.uef"), /valid 40- or 80-track/);
assert.throws(() => inspectBbcMasterDfsDisk(new Uint8Array(99 * 1024), "short.ssd"), /valid 40- or 80-track/);
const invalidCount = masterDfsDisk();
invalidCount[511] = 0;
assert.throws(() => inspectBbcMasterDfsDisk(invalidCount, "empty.ssd"), /no files or an invalid file count/);
const invalidEntry = masterDfsDisk();
invalidEntry[15] = "?".charCodeAt(0);
assert.throws(() => inspectBbcMasterDfsDisk(invalidEntry, "entry.ssd"), /invalid file entry/);
const quotedEntry = masterDfsDisk('A"B');
assert.throws(() => inspectBbcMasterDfsDisk(quotedEntry, "quoted.ssd"), /invalid file entry/);
await assert.rejects(
  () => prepareBbcMaster({ firmware: firmware(), format: "dfs", diskBytes, diskFilename: "demo.ssd", diskProgram: "$.OTHER" }),
  /Choose a BASIC file/
);

const instance = await prepareBbcMaster({ firmware: firmware(), tapeBytes });
assert.equal(instance.model, BBC_MASTER_RUN_MODEL);
assert.equal(instance.cpu.model.isMaster, true);
assert.equal(instance.cpu.model.nmos, false);
assert.equal(instance.cpu.model._cpuModel, 2); // CMOS 65C12
assert.deepEqual(instance.cpu.model.os, []); // no upstream or fetched firmware
assert.deepEqual(instance.cpu.model.swram.slice(4, 8), [true, true, true, true]);
assert.equal(instance.cpu.model.swram[15], false);
assert.deepEqual(
  instance.cpu.ramRomOs.slice(instance.cpu.osOffset, instance.cpu.osOffset + 16384),
  firmware().mos
);
assert.deepEqual(
  instance.cpu.ramRomOs.slice(instance.cpu.romOffset + 15 * 16384, instance.cpu.romOffset + 16 * 16384),
  firmware().terminal
);
assert.deepEqual(
  instance.cpu.ramRomOs.slice(instance.cpu.romOffset + 12 * 16384, instance.cpu.romOffset + 13 * 16384),
  firmware().basic
);
assert.deepEqual(
  instance.cpu.ramRomOs.slice(instance.cpu.romOffset + 9 * 16384, instance.cpu.romOffset + 10 * 16384),
  firmware().dfs
);
for (let frame = 0; frame < 100; frame++) instance.tick();
assert.equal(instance.loaded, true);
assert.equal(instance.started, true);
assert.equal(instance.cpu.acia.tape !== null, true);
const received = [];
const testAcia = { setTapeCarrier() {}, tone() {}, receive: byte => received.push(byte) };
for (let poll = 0; poll < 100 && received.length < 3; poll++) instance.cpu.acia.tape.poll(testAcia);
assert.ok(received.includes(0x2a), "UEF bytes should be played through jsbeeb's cassette ACIA");
const cycles = instance.cpu.currentCycles;
instance.exit();
instance.tick();
assert.equal(instance.cpu.currentCycles, cycles);
assert.equal(instance.cpu.fdc.drives[0].disc, undefined);

const diskInstance = await prepareBbcMaster({
  firmware: firmware(), format: "dfs", diskBytes, diskFilename: "user-disk.ssd", diskProgram: "$.DEMO"
});
assert.equal(diskInstance.model, BBC_MASTER_RUN_MODEL);
assert.equal(diskInstance.cpu.model._cpuModel, 2);
assert.deepEqual(diskInstance.cpu.model.os, []);
assert.deepEqual(diskInstance.cpu.ramRomOs.slice(
  diskInstance.cpu.romOffset + 9 * 16384,
  diskInstance.cpu.romOffset + 10 * 16384
), firmware().dfs);
assert.equal(diskInstance.loaded, true);
assert.equal(diskInstance.cpu.acia.tape, undefined);
assert.equal(diskInstance.cpu.fdc.drives[0].disc.writeProtected, true);
assert.equal(diskInstance.command, 'CHAIN "$.DEMO"\n');
for (let frame = 0; frame < 300; frame++) diskInstance.tick();
assert.equal(diskInstance.started, true);
const diskCycles = diskInstance.cpu.currentCycles;
diskInstance.exit();
diskInstance.tick();
assert.equal(diskInstance.cpu.currentCycles, diskCycles);
assert.equal(diskInstance.cpu.fdc.drives[0].disc, null);
console.log("BBC Master synthetic 65C12/MOS 3.20 profile, DFS slot 9, SSD/DSD catalogue validation, offline disk mount, cassette playback and cleanup checks passed. NOT BASIC IV execution proof.");
