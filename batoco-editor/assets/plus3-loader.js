/**
 * Keep the converter's +3DOS BASIC file intact inside a genuine +3 disk.
 * No ROMs, snapshots, or pre-tokenised example programs are embedded here.
 */
export function preparePlus3Basic(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.length < 128) {
    throw new Error("Supply a complete +3DOS BASIC file, including its 128-byte header.");
  }
  const word = offset => bytes[offset] | bytes[offset + 1] << 8;
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (String.fromCharCode(...bytes.subarray(0, 8)) !== "PLUS3DOS" ||
      bytes[8] !== 0x1a || bytes[9] !== 1 || bytes[10] !== 0 || bytes[15] !== 0) {
    throw new Error("This loader requires a version 1.0 +3DOS BASIC program.");
  }
  const sum = bytes.subarray(0, 127).reduce((total, byte) => total + byte, 0) & 255;
  if (sum !== bytes[127] || view.getUint32(11, true) !== bytes.byteLength ||
      word(16) !== bytes.byteLength - 128 || word(20) > word(16) || word(20) < 5) {
    throw new Error("The +3DOS header checksum or BASIC lengths are invalid.");
  }
  if (word(16) > 40960) throw new Error("This initial +3 loader supports BASIC files up to 40 KiB.");
  if (word(18) < 0x8000 && word(18) > 9999) throw new Error("Invalid BASIC autostart line.");
  // BASIC lines have a big-endian line number, little-endian length, and CR.
  const end = 128 + word(20);
  let previous = -1;
  for (let cursor = 128; cursor < end;) {
    if (cursor + 4 >= end) throw new Error("Incomplete +3 BASIC line.");
    const line = bytes[cursor] << 8 | bytes[cursor + 1];
    const length = word(cursor + 2);
    if (line > 9999 || line <= previous || length < 1 ||
        cursor + 4 + length > end || bytes[cursor + 3 + length] !== 13) {
      throw new Error("The file does not contain valid linked Sinclair BASIC lines.");
    }
    previous = line;
    cursor += 4 + length;
  }
  const copy = bytes.slice();
  // Run-only autostart: never change the user's saved/downloaded build.
  if (word(18) >= 0x8000) {
    copy[18] = copy[129];
    copy[19] = copy[128];
    copy[127] = copy.subarray(0, 127).reduce((total, byte) => total + byte, 0) & 255;
  }
  return copy;
}

export async function createPlus3ProgramDisk(programBytes) {
  const file = preparePlus3Basic(programBytes);
  const { createBlankDisk, DISK_FORMATS, serializeDSK } = await import("./emulator/zx84/cores.js");
  const disk = createBlankDisk(DISK_FORMATS[0]); // 40 tracks, SS, 9 × 512; 1 reserved track
  const sector = index => disk.tracks[Math.floor(index / 9)][0].sectors[index % 9].data;
  // CP/M allocation blocks are 1 KiB. Blocks 0 and 1 hold the 64-entry directory.
  // One file, named DISK with no extension: the +3 boot menu's Loader looks for it.
  const firstDataSector = 9;
  let offset = 0;
  let nextBlock = 2;
  for (let extent = 0; offset < file.length; extent++) {
    if (extent >= 64 || nextBlock >= 175) throw new Error("The BASIC file exceeds this +3 disk's capacity.");
    const entry = new Uint8Array(32);
    entry.fill(32, 1, 12);
    entry.set([68, 73, 83, 75], 1); // DISK
    entry[12] = extent & 31;
    entry[14] = extent >> 5;
    const extentSize = Math.min(16384, file.length - offset);
    entry[15] = Math.ceil(extentSize / 128);
    const blocks = Math.ceil(extentSize / 1024);
    for (let slot = 0; slot < blocks; slot++, nextBlock++) {
      entry[16 + slot] = nextBlock;
      for (let half = 0; half < 2; half++) {
        const target = sector(firstDataSector + nextBlock * 2 + half);
        target.fill(0x1a);
        const count = Math.min(512, file.length - offset);
        target.set(file.subarray(offset, offset + count));
        offset += count;
      }
    }
    const directoryOffset = extent * 32;
    sector(firstDataSector + Math.floor(directoryOffset / 512)).set(entry, directoryOffset % 512);
  }
  return serializeDSK(disk);
}
