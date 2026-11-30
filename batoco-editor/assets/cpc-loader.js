import { cpcFirmware } from "./firmware-profiles.js";

/** Validate the exact turbo-record CDT emitted by BATOCO, not arbitrary TZX. */
export function inspectCpcTape(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.length < 13 ||
      String.fromCharCode(...bytes.subarray(0, 8)) !== "ZXTape!\x1a") {
    throw new Error("CPC Run needs a BATOCO CDT cassette.");
  }
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let records = 0;
  for (let offset = 10; offset < bytes.length;) {
    const type = bytes[offset++];
    if (type === 0x20) {
      if (offset + 2 > bytes.length) throw new Error("Truncated CDT pause.");
      offset += 2;
    } else if (type === 0x11) {
      if (offset + 18 > bytes.length) throw new Error("Truncated CDT record.");
      const length = view.getUint8(offset + 15) | view.getUint8(offset + 16) << 8 |
        view.getUint8(offset + 17) << 16;
      offset += 18;
      if (length < 263 || offset + length > bytes.length ||
          bytes[offset] !== (records % 2 ? 0x16 : 0x2c)) {
        throw new Error("Invalid CPC cassette header/data record.");
      }
      offset += length;
      records++;
    } else {
      throw new Error("CPC Run accepts only BATOCO CDT pause and turbo records.");
    }
  }
  if (!records || records % 2) throw new Error("The CPC cassette is missing program data.");
}

/** Accept only the standard DSK container emitted by the bundled CPC builder. */
export function inspectCpcDisk(bytes) {
  const signature = "MV - CPCEMU Disk-File\r\nDisk-Info\r\n";
  if (!(bytes instanceof Uint8Array) || bytes.length !== 194816 ||
      String.fromCharCode(...bytes.subarray(0, signature.length)) !== signature) {
    throw new Error("CPC disk Run needs a BATOCO DSK image.");
  }
}

function cpcDiskProgramName(filename) {
  if (typeof filename !== "string" || !/\.dsk$/i.test(filename)) {
    throw new Error("CPC disk Run needs the generated DSK filename.");
  }
  const leaf = filename.replace(/^.*[\\/]/, "");
  const stem = leaf.slice(0, -4);
  const name = stem.toUpperCase()
    .replace(/[^A-Z0-9_!#$%&'()@^{}~-]/g, "_")
    .slice(0, 8);
  if (!name) throw new Error("The generated DSK has no AMSDOS program name.");
  return name;
}

/** Use each real model's ROM loader, never RAM injection or a model alias. */
export async function prepareCpcProgram({
  id, firmware, programBytes, signal, format = "cdt", programFilename, ddi1 = false
}) {
  const profiles = cpcFirmware[id];
  if (!profiles) throw new Error("Choose an exact CPC model.");
  const diskRun = format === "dsk";
  if (diskRun && id === "CPC464" && !ddi1) {
    throw new Error("CPC464 has no built-in disk controller; select the optional DDI-1 before DSK Run.");
  }
  if (!diskRun && format !== "cdt") {
    throw new Error("CPC Run supports verified CDT cassette and disk formats only.");
  }
  const requiredProfiles = diskRun && id === "CPC464"
    ? [...profiles, { key: "amsdos", title: "CPC464 DDI-1 AMSDOS ROM", bytes: 16384 }]
    : profiles;
  signal?.throwIfAborted();
  if (diskRun) inspectCpcDisk(programBytes);
  else inspectCpcTape(programBytes);
  const rom = new Uint8Array(profiles.length * 16384);
  profiles.forEach((profile, index) => {
    const bytes = firmware?.[profile.key];
    if (!(bytes instanceof Uint8Array) || bytes.length !== profile.bytes) {
      throw new Error(`${profile.title} must contain exactly 16 KiB.`);
    }
    rom.set(bytes, index * 16384);
  });
  let amsdos;
  if (requiredProfiles.length > profiles.length) {
    const profile = requiredProfiles[requiredProfiles.length - 1];
    amsdos = firmware?.[profile.key];
    if (!(amsdos instanceof Uint8Array) || amsdos.length !== profile.bytes) {
      throw new Error(`${profile.title} must contain exactly 16 KiB.`);
    }
  }
  const { createPendingRunCore } = await import("./emulator/zx84/cores.js");
  signal?.throwIfAborted();
  const machine = createPendingRunCore(id);
  const tick = async count => {
    for (let frame = 0; frame < count; frame++) {
      signal?.throwIfAborted();
      machine.tick();
      if (frame % 16 === 15) await new Promise(resolve => setTimeout(resolve, 0));
    }
  };
  const type = async text => {
    for (const char of text) {
      const enter = char === "\n";
      if (enter) machine.services.input.keyDown({ code: "Enter", key: "Enter" });
      else machine.services.input.charDown(char);
      try { await tick(3); } finally {
        if (enter) machine.services.input.keyUp({ code: "Enter", key: "Enter" });
        else machine.services.input.charUp(char);
      }
      await tick(3);
    }
  };
  try {
    if (id === "CPC464") {
      machine.fit({
        crtcType: 0, ramExpansionKb: 0, ddi1: diskRun && ddi1,
        manufacturerCode: 7, fiftyHz: true
      });
    }
    machine.loadROM(rom);
    machine.reset();
    if (amsdos) machine.memory.setUpperRom(7, amsdos);
    await tick(150);
    const mounted = await machine.services.media.mount(
      programBytes.slice(), diskRun ? "batoco.dsk" : "batoco.cdt", "a"
    );
    if (!mounted.ok) throw new Error(mounted.message);
    if (diskRun) {
      // AMSDOS patches the exact disk-model BASIC's RUN command to load the
      // named .BAS file through the built-in uPD765A and execute it.
      await type(`RUN"${cpcDiskProgramName(programFilename)}"\n`);
    } else {
      // Disk models boot with AMSDOS as their default device. Select the actual
      // cassette device via its RSX command, then let BASIC RUN the native tape.
      if (id !== "CPC464") await type("|TAPE\n");
      await type('RUN"\n');
      await type(" "); // firmware's "Press PLAY then any key" prompt
    }
    signal?.throwIfAborted();
    return Object.freeze({
      machine, targetId: id, coreId: id, mediaFormat: format, verified: true,
      exit: () => machine.destroy()
    });
  } catch (error) {
    machine.destroy();
    throw error;
  }
}
