import { prepareMachineProgram } from "../../prepared-machine-loader.js";
import { createLambdaCassettePanel } from "./lambda-cassette.js";

const canvas = document.querySelector("#screen");
const status = document.querySelector("#status");
const context = canvas.getContext("2d");
const audioControls = document.querySelector("#cpcAudioControls");
const soundToggle = document.querySelector("#soundToggle");
const soundHelp = document.querySelector("#soundHelp");
const soundVolume = document.querySelector("#soundVolume");
const soundVolumeValue = document.querySelector("#soundVolumeValue");
const timexAudioControls = document.querySelector("#timexAudioControls");
const timexSoundToggle = document.querySelector("#timexSoundToggle");
const timexSoundHelp = document.querySelector("#timexSoundHelp");
const timexVolume = document.querySelector("#timexVolume");
const timexVolumeValue = document.querySelector("#timexVolumeValue");
const lambdaAudioControls = document.querySelector("#lambdaAudioControls");
const lambdaSoundToggle = document.querySelector("#lambdaSoundToggle");
const lambdaVolume = document.querySelector("#lambdaVolume");
const lambdaVolumeValue = document.querySelector("#lambdaVolumeValue");
const lambdaSoundHelp = document.querySelector("#lambdaSoundHelp");
const controller = new AbortController();
let instance, timer, channel, id, request;
let frames = 0;
let started = false;
let spectrumRunQueued = false;
let spectrumLoadFailed = false;
let lambdaTape;
let audioDriverActive = false;
let audioStartPromise = null;
let audioResuming = false;
let audioResumeError = "";
let soundEnabled = false;
let lambdaSoundEnabled = false;
let timexAudioDriverActive = false;
let timexAudioStartPromise = null;
let timexAudioResuming = false;
let timexAudioResumeError = "";
let timexSoundEnabled = false;
const cpc = () => ["CPC464", "CPC664", "CPC6128"].includes(id);
const lambda = () => id === "LAMBDA1" || id === "LAMBDA2";
const spectrumCassette = () => ["TIMEX", "TC2048", "TK90", "TK95"].includes(id);
const send = (type, extra = {}) => parent.postMessage({ type, channel, ...extra }, location.origin);
const dispose = () => {
  controller.abort();
  clearTimeout(timer);
  const current = instance;
  current?.exit();
  instance = null;
  if (audioStartPromise && current) {
    void audioStartPromise.then(() => current.exit(), () => current.exit());
  }
  if (timexAudioStartPromise && current) {
    void timexAudioStartPromise.then(() => current.exit(), () => current.exit());
  }
};
function updateSoundToggle(enabled) {
  soundEnabled = enabled;
  soundToggle.setAttribute("aria-pressed", String(enabled));
  soundToggle.setAttribute("aria-label", enabled ? "Mute CPC sound" : "Enable CPC sound");
  soundToggle.textContent = enabled ? "Sound on" : "Sound off";
}
function updateCpcAudioState() {
  if (controller.signal.aborted || !instance || !audioDriverActive || audioResuming) return;
  const state = instance.machine.audio.ctx?.state;
  updateSoundToggle(soundEnabled);
  if (state === "suspended" || state === "interrupted") {
    soundToggle.textContent = "Resume sound";
    soundToggle.setAttribute("aria-label", "Resume CPC audio playback");
    soundHelp.textContent = audioResumeError
      ? `CPC sound could not be resumed: ${audioResumeError} Click Resume sound to try again.`
      : `The browser paused CPC audio. Click Resume sound to restore playback.${soundEnabled ? "" : " Sound will stay muted."}`;
    if (audioResumeError) soundHelp.dataset.error = "";
  } else if (state === "running") {
    audioResumeError = "";
    delete soundHelp.dataset.error;
    soundHelp.textContent = soundEnabled
      ? "CPC sound is on. Click Sound on to mute it."
      : "CPC sound is muted. Click Sound off to enable it.";
  }
}
function applySoundVolume() {
  const volume = Number(soundVolume.value) / 100;
  soundVolumeValue.value = `${soundVolume.value}%`;
  soundVolume.setAttribute("aria-valuetext", `${soundVolume.value}%`);
  if (instance && audioDriverActive) {
    instance.machine.audio.setVolume(soundEnabled ? volume : 0);
  }
}
const volumePreferenceKey = "batoco.cpc.volume";
try {
  const saved = localStorage.getItem(volumePreferenceKey);
  const volume = saved === null || saved.trim() === "" ? NaN : Number(saved);
  if (Number.isInteger(volume) && volume >= 0 && volume <= 100) {
    soundVolume.value = String(volume);
  }
} catch {
  // Browser privacy settings can disable local preferences. Keep the default.
}
applySoundVolume();
soundVolume.addEventListener("input", () => {
  applySoundVolume();
  try {
    localStorage.setItem(volumePreferenceKey, soundVolume.value);
  } catch {
    // Volume controls must still work when local storage is unavailable or full.
  }
});
soundToggle.addEventListener("click", async () => {
  if (!cpc() || controller.signal.aborted || !instance || soundToggle.disabled) return;
  const machine = instance.machine;
  if (audioDriverActive) {
    const ctx = machine.audio.ctx;
    if (ctx?.state === "suspended" || ctx?.state === "interrupted") {
      const current = instance;
      audioResuming = true;
      soundToggle.disabled = true;
      soundHelp.textContent = "Resuming CPC audio…";
      try {
        // Resume the existing context only: start() would reinitialize the
        // mixer/driver, and a resume gesture must not change the mute choice.
        await ctx.resume();
        if (controller.signal.aborted || instance !== current) return;
        if (ctx.state !== "running") {
          throw new Error("The browser has not allowed audio playback.");
        }
        applySoundVolume();
        audioResumeError = "";
      } catch (error) {
        if (controller.signal.aborted || instance !== current) return;
        audioResumeError = error?.message || String(error);
      } finally {
        audioResuming = false;
        if (!controller.signal.aborted && instance === current) {
          soundToggle.disabled = false;
          updateCpcAudioState();
        }
      }
      return;
    }
    updateSoundToggle(!soundEnabled);
    applySoundVolume();
    updateCpcAudioState();
    return;
  }
  if (typeof AudioContext === "undefined") {
    soundHelp.textContent = "This browser does not provide audio output.";
    soundHelp.dataset.error = "";
    soundToggle.disabled = true;
    return;
  }
  audioDriverActive = true;
  soundToggle.disabled = true;
  const current = instance;
  // AudioContext initialization must not make sound audible before this
  // explicit user gesture has completed.
  try {
    machine.audio.setVolume(0);
    audioStartPromise = machine.start();
    await audioStartPromise;
    if (controller.signal.aborted || instance !== current) return;
    if (machine.audio.ctx?.state !== "running") {
      throw new Error("The browser has not allowed audio playback.");
    }
    machine.audio.setVolume(Number(soundVolume.value) / 100);
    soundToggle.disabled = false;
    updateSoundToggle(true);
    delete soundHelp.dataset.error;
    machine.audio.ctx.addEventListener("statechange", updateCpcAudioState, { signal: controller.signal });
    updateCpcAudioState();
  } catch (error) {
    if (controller.signal.aborted || instance !== current) return;
    // start() leaves the core's starting flag set on rejection. Stop only
    // its frame driver and discard partial audio, not the emulated program.
    machine.stop();
    machine.audio.setVolume(0);
    machine.audio.destroy();
    audioDriverActive = false;
    updateSoundToggle(false);
    soundHelp.textContent = `CPC sound could not be started: ${error?.message || String(error)} Click Retry sound to try again.`;
    soundHelp.dataset.error = "";
    soundToggle.textContent = "Retry sound";
    soundToggle.setAttribute("aria-label", "Retry CPC sound");
    soundToggle.disabled = false;
  } finally {
    audioStartPromise = null;
  }
});
const timexVolumeKey = "batoco.timex.volume";
try {
  const saved = localStorage.getItem(timexVolumeKey);
  if (saved !== null && /^\d{1,3}$/.test(saved) && Number(saved) <= 100) {
    timexVolume.value = saved;
  }
} catch {
  // Keep the default if browser privacy settings block local preferences.
}
function applyTimexVolume() {
  const volume = Number(timexVolume.value) / 100;
  timexVolumeValue.value = `${timexVolume.value}%`;
  timexVolume.setAttribute("aria-valuetext", `${timexVolume.value}%`);
  if (instance && timexAudioDriverActive) {
    instance.machine.audio.setVolume(timexSoundEnabled ? volume : 0);
  }
}
function updateTimexAudioState() {
  if (controller.signal.aborted || !instance || !timexAudioDriverActive || timexAudioResuming) return;
  const state = instance.machine.audio.ctx?.state;
  timexSoundToggle.setAttribute("aria-pressed", String(timexSoundEnabled));
  if (state === "suspended" || state === "interrupted") {
    timexSoundToggle.textContent = "Resume sound";
    timexSoundToggle.setAttribute("aria-label", "Resume Timex audio playback");
    timexSoundHelp.textContent = timexAudioResumeError
      ? `Timex sound could not be resumed: ${timexAudioResumeError} Click Resume sound to try again.`
      : `The browser paused Timex audio. Click Resume sound to restore playback.${timexSoundEnabled ? "" : " Sound will stay muted."}`;
    if (timexAudioResumeError) timexSoundHelp.dataset.error = "";
  } else if (state === "running") {
    timexAudioResumeError = "";
    delete timexSoundHelp.dataset.error;
    timexSoundToggle.textContent = timexSoundEnabled ? "Sound on" : "Sound off";
    timexSoundToggle.setAttribute("aria-label", timexSoundEnabled ? "Mute Timex sound" : "Enable Timex sound");
    timexSoundHelp.textContent = timexSoundEnabled
      ? "Timex AY sound is on. Click Sound on to mute it."
      : "Timex AY sound is muted. Click Sound off to enable it.";
  }
}
timexVolume.addEventListener("input", () => {
  applyTimexVolume();
  try {
    localStorage.setItem(timexVolumeKey, timexVolume.value);
  } catch {
    // Volume controls must still work when local storage is unavailable or full.
  }
});
timexSoundToggle.addEventListener("click", async () => {
  if (id !== "TIMEX" || controller.signal.aborted || !instance || timexSoundToggle.disabled) return;
  const machine = instance.machine;
  if (timexAudioDriverActive) {
    const ctx = machine.audio.ctx;
    if (ctx?.state === "suspended" || ctx?.state === "interrupted") {
      const current = instance;
      timexAudioResuming = true;
      timexSoundToggle.disabled = true;
      timexSoundHelp.textContent = "Resuming Timex audio…";
      try {
        // Resume the existing browser context without restarting the machine.
        await ctx.resume();
        if (controller.signal.aborted || instance !== current) return;
        if (ctx.state !== "running") {
          throw new Error("The browser has not allowed audio playback.");
        }
        applyTimexVolume();
        timexAudioResumeError = "";
      } catch (error) {
        if (controller.signal.aborted || instance !== current) return;
        timexAudioResumeError = error?.message || String(error);
      } finally {
        timexAudioResuming = false;
        if (!controller.signal.aborted && instance === current) {
          timexSoundToggle.disabled = false;
          updateTimexAudioState();
        }
      }
      return;
    }
    timexSoundEnabled = !timexSoundEnabled;
    applyTimexVolume();
    updateTimexAudioState();
    return;
  }
  if (typeof AudioContext === "undefined") {
    timexSoundHelp.textContent = "This browser does not provide audio output.";
    timexSoundHelp.dataset.error = "";
    timexSoundToggle.disabled = true;
    return;
  }
  const current = instance;
  // Keep the timed runner from stepping while start() installs its RAF driver.
  timexAudioDriverActive = true;
  timexSoundToggle.disabled = true;
  timexSoundHelp.textContent = "Starting Timex audio…";
  try {
    machine.audio.setVolume(0);
    timexAudioStartPromise = machine.start();
    await timexAudioStartPromise;
    if (controller.signal.aborted || instance !== current) return;
    if (machine.audio.ctx?.state !== "running") {
      throw new Error("The browser has not allowed audio playback.");
    }
    timexSoundEnabled = true;
    applyTimexVolume();
    timexSoundToggle.disabled = false;
    delete timexSoundHelp.dataset.error;
    machine.audio.ctx.addEventListener("statechange", updateTimexAudioState, { signal: controller.signal });
    updateTimexAudioState();
  } catch (error) {
    if (controller.signal.aborted || instance !== current) return;
    // A rejected core start leaves its start flag set; restore silent stepping.
    machine.stop();
    machine.audio.setVolume(0);
    machine.audio.destroy();
    timexAudioDriverActive = false;
    timexSoundEnabled = false;
    timexSoundToggle.setAttribute("aria-pressed", "false");
    timexSoundToggle.textContent = "Retry sound";
    timexSoundToggle.setAttribute("aria-label", "Retry Timex sound");
    timexSoundHelp.textContent = `Timex sound could not be started: ${error?.message || String(error)} Click Retry sound to try again.`;
    timexSoundHelp.dataset.error = "";
    timexSoundToggle.disabled = false;
  } finally {
    timexAudioStartPromise = null;
  }
});
const lambdaVolumeKey = "batoco.lambda.volume";
try {
  const saved = localStorage.getItem(lambdaVolumeKey);
  if (saved !== null && /^\d{1,3}$/.test(saved) && Number(saved) <= 100) lambdaVolume.value = saved;
} catch {}
function applyLambdaVolume() {
  const volume = Number(lambdaVolume.value) / 100;
  lambdaVolumeValue.value = `${lambdaVolume.value}%`;
  lambdaVolume.setAttribute("aria-valuetext", `${lambdaVolume.value}%`);
  if (instance?.machine.audioActive) instance.machine.setAudioVolume(lambdaSoundEnabled ? volume : 0);
}
lambdaVolume.addEventListener("input", () => {
  applyLambdaVolume();
  try { localStorage.setItem(lambdaVolumeKey, lambdaVolume.value); } catch {}
});
lambdaSoundToggle.addEventListener("click", async () => {
  if (!lambda() || controller.signal.aborted || !instance || lambdaSoundToggle.disabled) return;
  const machine = instance.machine;
  if (machine.audioActive && machine.audio.ctx?.state === "running") {
    lambdaSoundEnabled = !lambdaSoundEnabled;
    machine.setAudioVolume(lambdaSoundEnabled ? Number(lambdaVolume.value) / 100 : 0);
    lambdaSoundToggle.setAttribute("aria-pressed", String(lambdaSoundEnabled));
    lambdaSoundToggle.textContent = lambdaSoundEnabled ? "Sound on · mute" : "Sound off · enable";
    lambdaSoundHelp.textContent = lambdaSoundEnabled
      ? "Lambda speaker is on. Click to mute."
      : "Lambda speaker is muted. Click to enable.";
    return;
  }
  lambdaSoundToggle.disabled = true;
  lambdaSoundHelp.textContent = "Starting browser audio…";
  try {
    await machine.startAudio(Number(lambdaVolume.value) / 100);
    if (controller.signal.aborted || instance?.machine !== machine) return;
    lambdaSoundEnabled = true;
    lambdaSoundToggle.setAttribute("aria-pressed", "true");
    lambdaSoundToggle.textContent = "Sound on · mute";
    lambdaSoundHelp.textContent = "Lambda speaker is on. Click to mute.";
    delete lambdaSoundHelp.dataset.error;
  } catch (error) {
    lambdaSoundEnabled = false;
    lambdaSoundToggle.setAttribute("aria-pressed", "false");
    lambdaSoundToggle.textContent = "Retry sound";
    lambdaSoundHelp.textContent = `Lambda sound could not be started: ${error?.message || String(error)} Click Retry sound to try again.`;
    lambdaSoundHelp.dataset.error = "";
  } finally {
    if (!controller.signal.aborted) lambdaSoundToggle.disabled = false;
  }
});
const hostKey = event => ({
  code: event.code, key: event.key,
  shift: event.shiftKey, ctrl: event.ctrlKey, alt: event.altKey
});
for (const [name, method] of [["keydown", "keyDown"], ["keyup", "keyUp"]]) {
  canvas.addEventListener(name, event => {
    if (event.key === "Escape") {
      event.preventDefault();
      dispose();
      send("batoco-machine-close");
    } else if (instance?.machine.services.input[method](hostKey(event))) {
      event.preventDefault();
    }
  });
}
canvas.addEventListener("blur", () => instance?.machine.services.input.releaseAll());
window.addEventListener("pagehide", dispose, { once: true });
function frame() {
  if (controller.signal.aborted || !instance) return;
  try {
    const machine = instance.machine;
    // CPC and Timex audio opt-in use ZX84's frame driver to pace the mixer
    // against the AudioContext. Other adapters keep timer-driven stepping.
    if (!audioDriverActive && !timexAudioDriverActive) machine.tick();
    lambdaTape?.update();
    frames++;
    if (canvas.width !== machine.frameWidth || canvas.height !== machine.frameHeight) {
      canvas.width = machine.frameWidth;
      canvas.height = machine.frameHeight;
    }
    const pixels = machine.framePixels();
    context.putImageData(new ImageData(new Uint8ClampedArray(
      pixels.buffer, pixels.byteOffset, pixels.byteLength
    ), canvas.width, canvas.height), 0, 0);
    // Disk-backed machines acknowledge startup only after the real ROM has
    // loaded the generated BASIC into memory, not when a blank canvas appears.
    const listing = id === "PLUS3" || cpc() || spectrumCassette()
      ? machine.services.inspect.basicListing() : null;
    const tape = spectrumCassette() ? machine.services.tape : null;
    const spectrumLoaded = spectrumCassette() && tape?.blocks.length > 0 &&
      tape.position >= tape.blocks.length && listing?.length > 0;
    if (!started && spectrumCassette()) {
      started = true;
      status.textContent = `${request.title} emulator started. Loading the BATOCO tape through its ROM…`;
      send("batoco-machine-started");
    } else if (!started && !["ZX80", "ZX81", "TS1500", "TK85", "LAMBDA1", "LAMBDA2"].includes(id) &&
        ((id !== "PLUS3" && !cpc()) || listing?.length)) {
      started = true;
      status.textContent = cpc()
        ? request.format === "dsk"
          ? `${id} BASIC 1.1 loaded and ran the generated DSK file through AMSDOS. Sound is off until enabled.`
          : `${id} BASIC ${id === "CPC464" ? "1.0" : "1.1"} loaded the generated CDT cassette. RUN starts automatically. Sound is off until enabled.`
        : id === "PLUS3"
        ? "+3DOS BASIC loaded through the +3 disk controller. The Run-only copy starts automatically."
        : id === "VIC20"
          ? "Unexpanded VIC-20 PRG loaded at $1001. RUN queued."
        : id === "PLUS4"
          ? "Plus/4 BASIC 3.5 PRG loaded at $1001. RUN queued."
        : id === "TIMEX"
          ? "TS2068/TC2068 BASIC loaded through the ROM. Timex AY sound is off until enabled."
          : "Prepared integration only — genuine BASIC execution has not been verified.";
      send("batoco-machine-started");
    }
    if (!spectrumRunQueued && spectrumLoaded) {
      spectrumRunQueued = true;
      void startSpectrumBasic(machine);
    } else if (spectrumCassette() && !spectrumRunQueued && !spectrumLoadFailed &&
        frames >= (request.format === "wav" ? 12000 : 3600)) {
      spectrumLoadFailed = true;
      const message = `The ${request.title} ROM did not finish loading the BATOCO tape. Check its ROM and TAP/TZX file.`;
      status.textContent = message;
      status.dataset.error = "";
      send("batoco-machine-error", { message });
    }
    const startupFrameLimit = id === "TS1500" && request.format === "wav" ? 12000 : 1800;
    if (!started && frames >= startupFrameLimit) throw new Error(cpc()
      ? `${id} did not load the BASIC program. Check the matching OS, BASIC and (for disk models) AMSDOS ROM roles.`
      : id === "TS1500" && request.format === "wav"
        ? "The TS1500 ROM did not finish loading the generated WAV cassette. Check the ROM and WAV output."
        : "The +3 ROM did not load the BASIC disk. Check all four ROM roles and their order.");
    timer = setTimeout(frame, 20);
  } catch (error) {
    dispose();
    status.textContent = error.message;
    status.dataset.error = "";
    send("batoco-machine-error", { message: error.message });
  }
}
async function startSpectrumBasic(machine) {
  const wait = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds));
  const press = async (code, key) => {
    if (controller.signal.aborted) return false;
    machine.services.input.keyDown({ code, key });
    try {
      await wait(100);
    } finally {
      machine.services.input.keyUp({ code, key });
    }
    if (controller.signal.aborted) return false;
    await wait(100);
    return !controller.signal.aborted;
  };
  try {
    status.textContent = `${request.title} ROM completed cassette LOAD. Starting the BASIC program…`;
    await wait(500);
    if (!await press("KeyR", "r") || !await press("Enter", "Enter")) return;
    if (controller.signal.aborted) return;
    status.textContent = `${request.title} BASIC received RUN from the emulator keyboard.`;
  } catch (error) {
    if (controller.signal.aborted) return;
    status.textContent = `${request.title} BASIC could not be started: ${error?.message || String(error)}`;
    status.dataset.error = "";
    send("batoco-machine-error", { message: status.textContent });
  }
}
async function startSinclairBasic(machine) {
  const wait = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds));
  const press = async code => {
    if (controller.signal.aborted) return false;
    machine.services.input.keyDown({ code });
    await wait(80);
    machine.services.input.keyUp({ code });
    return !controller.signal.aborted;
  };
  try {
    if ((id === "LAMBDA1" || id === "LAMBDA2") && request.format === "wav") {
      await lambdaTape.startGenerated();
      if (controller.signal.aborted) return;
      started = true;
      send("batoco-machine-started");
      return;
    }
    await wait(700);
    if (id === "TS1500" && request.format === "wav") {
      // J enters the ZX81 LOAD token; Shift+P enters a quote on each press.
      if (!await press("KeyJ")) return;
      for (let count = 0; count < 2; count++) {
        machine.services.input.keyDown({ code: "ShiftLeft" });
        try {
          if (!await press("KeyP")) return;
        } finally {
          machine.services.input.keyUp({ code: "ShiftLeft" });
        }
      }
      if (!await press("Enter")) return;
      status.textContent = "TS1500 ROM is loading the generated WAV cassette…";
      // The ZX81 family reads WAV as real cassette pulses. This also starts
      // playback for TS1500 ROMs whose LOAD routine is not trap-compatible.
      machine.services.tape.play();
      const deadline = Date.now() + 210000;
      let loaded = false;
      while (!controller.signal.aborted && Date.now() < deadline) {
        const listing = machine.services.inspect.basicListing() || [];
        const tape = machine.services.tape;
        if (listing.length > 0 && tape.position >= tape.blocks.length) {
          loaded = true;
          break;
        }
        await wait(100);
      }
      if (controller.signal.aborted) return;
      if (!loaded) throw new Error("The TS1500 ROM did not finish loading the generated WAV cassette.");
      status.textContent = "TS1500 ROM completed cassette LOAD. Starting the BASIC program…";
      await wait(160);
    }
    // The original ZX80/ZX81 ROMs expect RUN from their keyboard, even after
    // the native memory image or cassette program has been loaded.
    if (!await press("KeyR")) return;
    if (id === "LAMBDA1" || id === "LAMBDA2") {
      await wait(160);
      if (!await press("KeyU")) return;
      await wait(160);
      if (!await press("KeyN")) return;
    }
    await wait(160);
    if (!await press("Enter")) return;
    await wait(120);
    if (controller.signal.aborted) return;
    status.textContent = `${id} BASIC received the native RUN command from the emulator keyboard.`;
    started = true;
    send("batoco-machine-started");
  } catch (error) {
    dispose();
    status.textContent = error.message;
    status.dataset.error = "";
    send("batoco-machine-error", { message: error.message });
  }
}
async function startMachine(locale = "uk") {
  const modes = document.querySelector("#timexModes");
  modes.setAttribute("aria-hidden", "true");
  try {
    instance = await prepareMachineProgram({
      id, firmware: request.firmware, programBytes: request.programBytes,
      signal: controller.signal, format: request.format,
      programFilename: request.programFilename, ddi1: request.ddi1, locale
    });
    canvas.setAttribute("aria-label", `${String(request.title)} emulator display`);
    if (id === "LAMBDA1" || id === "LAMBDA2") {
      lambdaAudioControls.hidden = false;
      lambdaSoundToggle.disabled = false;
      lambdaSoundToggle.setAttribute("aria-pressed", "false");
      lambdaSoundToggle.textContent = "Enable sound";
      lambdaSoundHelp.textContent = "Sound is off until you enable it.";
      lambdaSoundEnabled = false;
      applyLambdaVolume();
      lambdaTape = createLambdaCassettePanel(instance.machine, controller.signal,
        text => { status.textContent = text; });
    }
    if (cpc()) {
      audioControls.hidden = false;
      soundHelp.textContent = "CPC sound is off until you enable it.";
    }
    if (id === "TIMEX") {
      timexAudioControls.hidden = false;
      timexSoundToggle.disabled = false;
      timexSoundToggle.setAttribute("aria-pressed", "false");
      timexSoundToggle.textContent = "Sound off";
      timexSoundToggle.setAttribute("aria-label", "Enable Timex sound");
      timexSoundHelp.textContent = "Timex AY sound is off until you enable it.";
      timexSoundEnabled = false;
      timexAudioDriverActive = false;
      applyTimexVolume();
    }
    status.textContent = instance.verified
      ? "Starting the verified machine and loading the freshly built program…"
      : "Prepared machine only. Firmware-backed BASIC output has not been verified.";
    canvas.focus();
    frame();
    if (["ZX80", "ZX81", "TS1500", "TK85", "LAMBDA1", "LAMBDA2"].includes(id)) {
      void startSinclairBasic(instance.machine);
    }
  } catch (error) {
    dispose();
    if (error.name !== "AbortError") send("batoco-machine-error", { message: error.message });
  }
}
document.querySelectorAll("#timexModes button").forEach(button => {
  button.addEventListener("click", () => {
    if (!controller.signal.aborted && !instance) void startMachine(button.dataset.locale);
  });
});
window.addEventListener("message", async event => {
  if (channel || event.source !== parent || event.origin !== location.origin ||
      event.data?.type !== "batoco-machine-start" ||
      typeof event.data.channel !== "string") return;
  ({ channel, id } = event.data);
  request = event.data;
  if (id === "TIMEX") {
    status.textContent = "Choose PAL TC2068 or NTSC TS2068 timing.";
    document.querySelector("#timexModes").setAttribute("aria-hidden", "false");
  } else {
    void startMachine(event.data.locale || "uk");
  }
});
