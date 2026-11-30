/* Batoco integration for the unmodified MIT-licensed c64js core. */
"use strict";
// Upstream's I/O module calls these SID hooks. Audio is explicitly unsupported.
var sid = { play() {} };
var sidPlayer = { synth: { poke() {}, pokeDigi() {} } };
// Disable upstream's optional fixed-address KERNAL load hook; we inject PRG bytes.
var fileLoad = { data: new Uint8Array(0) };

(() => {
  const canvas = document.querySelector("#screen");
  const status = document.querySelector("#status");
  let running = false;
  let loaded = false;
  let frameCount = 0;
  let cpuCycles = 0;
  let badLine = false;
  let program;
  let channel;
  const screenText = () => Array.from({ length: 1000 }, (_, i) => {
    const value = memoryManager.ram.onReadByte(0x400 + i) & 0x7f;
    return String.fromCharCode(value < 32 ? value + 64 : value);
  }).join("");

  function notify(type, message = "") {
    parent.postMessage({ type: `batoco-c64-${type}`, channel, message }, location.origin);
  }

  function fail(error) {
    running = false;
    status.textContent = error.message;
    status.dataset.error = "true";
    notify("error", error.message);
  }

  function loadProgram() {
    const start = program[0] | program[1] << 8;
    const end = start + program.length - 2;
    if (start !== 0x0801 || end >= 0xa000 || program.length < 5) {
      throw new Error("This runner supports standard C64 BASIC PRGs loaded at $0801.");
    }
    for (let i = 2; i < program.length; i++) memoryManager.ram.onWriteByte(start + i - 2, program[i]);
    for (const [pointer, value] of [[0x2b, start], [0x2d, end], [0x2f, end], [0x31, end]]) {
      memoryManager.ram.onWriteByte(pointer, value & 255);
      memoryManager.ram.onWriteByte(pointer + 1, value >> 8);
    }
    for (const [index, value] of [..."RUN\r"].map((value, index) => [index, value.charCodeAt(0)])) {
      memoryManager.ram.onWriteByte(631 + index, value);
    }
    memoryManager.ram.onWriteByte(198, 4);
    loaded = true;
    status.textContent = "BASIC PRG loaded. RUN queued. SID audio is unavailable.";
    notify("started");
    canvas.focus();
  }

  function frame() {
    if (!running) return;
    try {
      for (let cycle = 0; cycle < 19656; cycle++) {
        if (!badLine) {
          if (cpuCycles <= 0) {
            cpuCycles = mos6510.process();
            if (!cpuCycles) throw new Error("The C64 core encountered an unsupported CPU instruction.");
          }
          cpuCycles--;
        }
        badLine = vic2.process(cycle, 0);
      }
      memoryManager.cia1.process(19656);
      memoryManager.cia2.process(19656);
      frameCount++;
      if (!loaded && screenText().includes("READY.")) loadProgram();
      if (!loaded && frameCount > 600) {
        throw new Error("The selected firmware did not reach BASIC READY. Check that BASIC, KERNAL and character ROMs are a matching C64 set.");
      }
      if (running) setTimeout(frame, 20);
    } catch (error) {
      fail(error);
    }
  }

  window.addEventListener("message", event => {
    if (event.source !== parent || event.origin !== location.origin || event.data?.type !== "batoco-c64-start" || running) return;
    channel = event.data.channel;
    try {
      const { firmware } = event.data;
      for (const [role, size] of [["basic", 8192], ["kernal", 8192], ["characters", 4096]]) {
        if (!(firmware?.[role] instanceof Uint8Array) || firmware[role].byteLength !== size) {
          throw new Error(`C64 ${role} firmware must contain exactly ${size} bytes.`);
        }
      }
      if (!(event.data.program instanceof Uint8Array)) throw new Error("No PRG bytes were supplied.");
      program = event.data.program;
      memoryManager.ram.memory = new Uint8Array(65536);
      memoryManager.kernel = new Rom(0xe000, firmware.kernal);
      memoryManager.basic = new Rom(0xa000, firmware.basic);
      memoryManager.character = new Rom(0, firmware.characters);
      cpuMemoryManager.init();
      mos6510.init(cpuMemoryManager);
      vic2.init(vicMemoryManager);
      vic2.setScreenCanvas(canvas);
      running = true;
      status.textContent = "Booting the selected C64 firmware…";
      frame();
    } catch (error) {
      fail(error);
    }
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      event.preventDefault();
      notify("close");
    }
  });
})();
