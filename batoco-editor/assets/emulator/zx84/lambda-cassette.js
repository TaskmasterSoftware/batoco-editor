/** Lambda-only UI; recordings stay in this iframe, not on the PHP server. */
export function createLambdaCassettePanel(machine, signal, announce) {
  const panel = document.querySelector("#lambdaCassette");
  const file = panel.querySelector("input");
  const load = panel.querySelector("[data-tape=load]");
  const play = panel.querySelector("[data-tape=play]");
  const rewind = panel.querySelector("[data-tape=rewind]");
  const eject = panel.querySelector("[data-tape=eject]");
  const progress = panel.querySelector("progress");
  const position = panel.querySelector("output");
  const message = panel.querySelector("[role=status]");
  let name = machine.cassette.name, busy = false, waiting = false, autoRun = false, observedLoads = 0;
  let lastPosition = "";
  panel.hidden = false;
  const clock = () => machine.cpu.tStates;
  const say = (text, error = false) => {
    if (signal.aborted) return;
    message.textContent = text;
    message.toggleAttribute("data-error", error);
  };
  const time = seconds => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  const check = () => signal.throwIfAborted();
  const press = async (...codes) => {
    check();
    for (const code of codes) machine.services.input.keyDown({ code });
    try { await wait(100); } finally {
      for (const code of codes.reverse()) machine.services.input.keyUp({ code });
    }
    check();
    await wait(120);
    check();
  };
  const typeRun = async () => {
    await wait(700);
    for (const code of ["KeyR", "KeyU", "KeyN", "Enter"]) await press(code);
  };
  function update() {
    if (signal.aborted) return;
    const tape = machine.cassette, mounted = tape.state !== "empty";
    file.disabled = busy;
    load.disabled = !mounted || busy;
    play.disabled = !mounted || busy;
    rewind.disabled = !mounted || busy;
    eject.disabled = !mounted || busy;
    play.textContent = tape.state === "playing" ? "Pause" : tape.state === "ended" ? "Replay" : "Play";
    play.setAttribute("aria-pressed", String(tape.state === "playing"));
    progress.max = Math.max(tape.duration, 1);
    progress.value = tape.seconds;
    const label = mounted ? `${name} — ${tape.state} · ${time(tape.seconds)} / ${time(tape.duration)}` : "No cassette mounted";
    if (label !== lastPosition) { position.textContent = label; lastPosition = label; }
    if (machine.cassetteLoadCount > observedLoads) {
      observedLoads = machine.cassetteLoadCount;
      waiting = false;
      if (autoRun) {
        autoRun = false;
        tape.pause(clock());
        busy = true;
        say("The ROM completed native cassette LOAD. Starting RUN…");
        void typeRun().then(() => {
          say("The ROM completed cassette LOAD and received RUN from the keyboard.");
          announce(message.textContent);
        }).catch(error => {
          if (!signal.aborted) say(error.message, true);
        }).finally(() => { busy = false; update(); });
      } else {
        say("The ROM completed native cassette LOAD. Type RUN on the screen to start the program.");
      }
    } else if (waiting && tape.state === "ended") {
      waiting = false;
      autoRun = false;
      say("Tape ended without a completed native Lambda LOAD. Check the recording, then use Reset & LOAD to retry.", true);
      announce(message.textContent);
    }
  }
  function mount(data, filename) {
    machine.mountTape(data, filename);
    name = filename;
    waiting = false; autoRun = false; observedLoads = 0;
    say("WAV mounted, stopped. Reset & LOAD restarts the emulator (not your editor) and types LOAD \"\". Or type LOAD yourself and press Play.");
    update();
  }
  async function loadAndPlay(runAfter = false) {
    if (machine.cassette.state === "empty" || busy || signal.aborted) return;
    busy = true; waiting = false; autoRun = false;
    update();
    try {
      say("Resetting the emulator and typing LOAD \"\"…");
      machine.boot(true);
      observedLoads = 0;
      await wait(700);
      for (const code of ["KeyL", "KeyO", "KeyA", "KeyD"]) await press(code);
      // Lambda punctuation differs from ZX81: quote is SHIFT+5, not SHIFT+P.
      await press("ShiftLeft", "Digit5");
      await press("ShiftLeft", "Digit5");
      await press("Enter");
      check();
      machine.cassette.play(clock());
      waiting = true;
      autoRun = runAfter;
      say("Playing WAV into the cassette input; waiting for the ROM to finish LOAD. Loading takes real cassette time.");
      announce(message.textContent);
    } finally { busy = false; update(); }
  }
  file.addEventListener("change", async () => {
    const selected = file.files?.[0];
    if (!selected || busy) return;
    busy = true;
    update();
    try {
      if (selected.size > 32 * 1024 * 1024) throw new Error("Lambda WAV tapes must be no larger than 32 MiB.");
      const data = new Uint8Array(await selected.arrayBuffer());
      check();
      mount(data, selected.name);
    } catch (error) {
      if (!signal.aborted) say(`Could not import cassette: ${error.message}`, true);
    } finally { file.value = ""; busy = false; update(); }
  }, { signal });
  load.addEventListener("click", () => {
    void loadAndPlay().catch(error => { if (!signal.aborted) say(error.message, true); });
  }, { signal });
  play.addEventListener("click", () => {
    if (machine.cassette.state === "playing") machine.cassette.pause(clock());
    else machine.cassette.play(clock());
    update();
  }, { signal });
  rewind.addEventListener("click", () => {
    machine.cassette.rewind(clock()); waiting = false; autoRun = false;
    say("Rewound and stopped. Reset & LOAD starts a fresh load; Play resumes an existing ROM LOAD.");
    update();
  }, { signal });
  eject.addEventListener("click", () => {
    machine.cassette.eject(); name = ""; waiting = false; autoRun = false;
    say("Cassette ejected. The emulated program is unchanged.");
    update();
  }, { signal });
  signal.addEventListener("abort", () => machine.services.input.releaseAll(), { once: true });
  update();
  return { update, mount, startGenerated: () => loadAndPlay(true) };
}
