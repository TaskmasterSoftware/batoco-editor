/** Wrap BATOCO's headerless Spectrum BASIC bytes in standard ROM-loadable TAP blocks. */
export function prepareSpectrumRawRunTape(programBytes) {
  if (!(programBytes instanceof Uint8Array) || programBytes.length < 6 || programBytes.length > 0xffff - 2) {
    throw new Error("The raw Spectrum output is empty or too large for a tape block.");
  }

  let offset = 0;
  let previousLine = -1;
  while (offset + 4 <= programBytes.length) {
    const line = programBytes[offset] * 256 + programBytes[offset + 1];
    const length = programBytes[offset + 2] | programBytes[offset + 3] << 8;
    const end = offset + 4 + length;
    if (line > 9999 || line <= previousLine || length < 1 || end > programBytes.length ||
        programBytes[end - 1] !== 0x0d) break;
    previousLine = line;
    offset = end;
  }
  if (offset === 0) {
    throw new Error("The raw Spectrum output does not contain a complete BASIC line.");
  }
  if (offset + 4 <= programBytes.length) {
    const nextLine = programBytes[offset] * 256 + programBytes[offset + 1];
    if (nextLine <= 9999) {
      throw new Error("The raw Spectrum output contains an invalid BASIC line.");
    }
  }
  const programLength = offset;

  const header = new Uint8Array(19);
  header[0] = 0x00; // TAP flag: header
  header[1] = 0x00; // BASIC file
  header.set([..."BATOCO"].map(character => character.charCodeAt(0)), 2);
  header.fill(0x20, 8, 12);
  header[12] = programBytes.length & 0xff;
  header[13] = programBytes.length >>> 8;
  header[14] = 0x00; // Run the first line explicitly, as the regular editor does.
  header[15] = 0x80; // No autostart line in a headerless source file.
  header[16] = programLength & 0xff;
  header[17] = programLength >>> 8;
  for (let index = 0; index < 18; index++) header[18] ^= header[index];

  const data = new Uint8Array(programBytes.length + 2);
  data[0] = 0xff;
  data.set(programBytes, 1);
  for (let index = 0; index < data.length - 1; index++) data[data.length - 1] ^= data[index];

  const appendBlock = (block, output, offset) => {
    output[offset] = block.length & 0xff;
    output[offset + 1] = block.length >>> 8;
    output.set(block, offset + 2);
  };
  const tape = new Uint8Array(header.length + data.length + 4);
  appendBlock(header, tape, 0);
  appendBlock(data, tape, header.length + 2);
  return tape;
}
