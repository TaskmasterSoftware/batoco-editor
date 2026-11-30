// BATOCO glue for the isolated GPL-2.0 Electron runner; see third-party/elkjs/LICENSE.
import { prepareAcornElectron } from "../../../third-party/elkjs/batoco-loader.js";

const canvas = document.querySelector("#screen");
const soundToggle = document.querySelector("#soundToggle");
const soundVolume = document.querySelector("#soundVolume");
const soundVolumeValue = document.querySelector("#soundVolumeValue");
const soundHelp = document.querySelector("#soundHelp");
const cassetteStatus = document.querySelector("#cassetteStatus");
let machine, channel, timer, received = false, stopped = false;
let outputHookInstalled = false;
let lastSoundMode = null, lastSoundFreq = null, soundMuted = false;

const send = (type, extra = {}) => parent.postMessage({ type, channel, ...extra }, location.origin);

function describeCassette(metrics) {
  const bytes = Number(metrics.tapeBytesDelivered || 0).toLocaleString();
  if (!metrics.tapeLoaded) return "Cassette is not mounted.";
  if (metrics.tapeFinished) {
    return `Cassette playback complete — ${bytes} bytes delivered. BASIC may still be loading.`;
  }
  if (metrics.tapeMotorOn) return `Cassette playing — ${bytes} bytes delivered.`;
  if (metrics.tapeBytesDelivered > 0) return `Cassette paused — ${bytes} bytes delivered.`;
  return "Cassette ready — waiting for the Electron OS to start playback.";
}

function stop() {
  stopped = true;
  clearInterval(timer);
  machine?.exit();
}

function fail(error) {
  stop();
  send("batoco-machine-error", { message: error.message });
}

window.addEventListener("message", event => {
  if (received || event.source !== parent || event.origin !== location.origin ||
      event.data?.type !== "batoco-machine-start" || typeof event.data.channel !== "string") return;
  received = true;
  channel = event.data.channel;
  try {
    if (event.data.id !== "ELECTRON" || event.data.format !== "uef") {
      throw new Error("The Electron runner requires an Electron UEF cassette image.");
    }
    const initialVolume = Number.isFinite(event.data.audioVolume) &&
      event.data.audioVolume >= 0 && event.data.audioVolume <= 1
      ? Math.round(event.data.audioVolume * 100)
      : 100;
    soundVolume.value = String(initialVolume);
    soundVolumeValue.textContent = `${initialVolume}%`;
    soundVolume.setAttribute("aria-valuetext", `${initialVolume}%`);
    machine = prepareAcornElectron({ ...event.data, tapeBytes: event.data.programBytes });
    soundToggle.disabled = !event.data.audioAvailable;
    soundVolume.disabled = !event.data.audioAvailable;
    soundToggle.textContent = event.data.audioAvailable ? "Sound on" : "Sound unavailable";
    if (!event.data.audioAvailable) soundToggle.setAttribute("aria-label", "Sound unavailable");
    soundHelp.textContent = event.data.audioAvailable
      ? "Sound starts with Run. Adjust Electron volume or click Sound on to mute it."
      : event.data.audioMessage || "Audio output is not available in this browser.";
    canvas.focus();
    let announced = false;
    timer = setInterval(() => {
      try {
        machine.tick();
        const soundMode = machine.sheila.soundMode;
        const soundFreq = machine.sheila.soundFreq;
        if (soundMode !== lastSoundMode || soundFreq !== lastSoundFreq) {
          lastSoundMode = soundMode;
          lastSoundFreq = soundFreq;
          send("batoco-electron-tone", {
            enabled: soundMode === 1 && soundFreq > 0,
            frequency: soundFreq
          });
        }
        if (!outputHookInstalled && machine.ready) {
          const vector = machine.memory.readRam(0x20e, 2);
          const writeCharacter = vector[0] | vector[1] << 8;
          if (writeCharacter < 0xc000) return;
          machine.cpu.setInstructionObserver((address, accumulator) => {
            if (address === writeCharacter) {
              const character = accumulator >= 32 && accumulator < 127
                ? String.fromCharCode(accumulator) : accumulator === 13 ? "\n" : "";
              if (character) send("batoco-electron-output", { character });
            }
          });
          outputHookInstalled = true;
        }
        if (!announced && machine.started) {
          announced = true;
          send("batoco-machine-started");
        }
        if (machine.frameCount % 10 === 0) {
          const metrics = {
            frameCount: machine.frameCount,
            soundMode: machine.sheila.soundMode,
            soundFreq: machine.sheila.soundFreq,
            screenMode: machine.sheila.screenMode,
            displayOn: machine.display.displayOn,
            beamRow: machine.display.beamRow,
            tapeLoaded: machine.loaded,
            tapeMotorOn: machine.tapeMotorOn,
            tapeBytesDelivered: machine.cassetteBytesDelivered,
            tapeFinished: machine.tapeFinished,
            ramSyncWaitCount: machine.cpu.getRamSyncWaitCount(),
            pc: machine.cpu.getPC(),
            romBank: machine.sheila.romBank,
            keyStates: Array.from(machine.keyboard.getKeyStates()),
            page: machine.memory.readRam(0x18, 1)[0],
            top: Array.from(machine.memory.readRam(0x02, 2)),
            wrch: Array.from(machine.memory.readRam(0x20e, 2)),
            screenAddress: machine.sheila.getScreenAddress(),
            unsupportedOpcodes: machine.cpu.getUnknownOpcodes()
          };
          cassetteStatus.textContent = describeCassette(metrics);
          send("batoco-electron-metrics", { ...metrics, tapeStatus: cassetteStatus.textContent });
        }
      } catch (error) {
        fail(error);
      }
    }, 20);
  } catch (error) {
    fail(error);
  }
});

soundToggle.addEventListener("click", () => {
  if (soundToggle.disabled || stopped) return;
  soundMuted = !soundMuted;
  soundToggle.setAttribute("aria-pressed", String(soundMuted));
  soundToggle.setAttribute("aria-label", soundMuted ? "Unmute Electron sound" : "Mute Electron sound");
  soundToggle.textContent = soundMuted ? "Sound muted" : "Sound on";
  soundHelp.textContent = soundMuted
    ? "Electron sound is muted. Click Sound muted to enable it."
    : "Electron sound is on. Click Sound on to mute it.";
  send("batoco-electron-mute", { muted: soundMuted });
});

soundVolume.addEventListener("input", () => {
  if (soundVolume.disabled || stopped) return;
  const percent = soundVolume.valueAsNumber;
  soundVolumeValue.textContent = `${percent}%`;
  soundVolume.setAttribute("aria-valuetext", `${percent}%`);
  send("batoco-electron-volume", { volume: percent / 100 });
});

canvas.addEventListener("keydown", event => {
  if (!machine || event.ctrlKey || event.metaKey || event.altKey) return;
  event.preventDefault();
  machine.keyboard.keyDown(event.keyCode);
});
canvas.addEventListener("keyup", event => {
  event.preventDefault();
  machine?.keyboard.keyUp(event.keyCode);
});
canvas.addEventListener("blur", () => machine?.keyboard.releaseAll());
canvas.addEventListener("click", () => canvas.focus());
window.addEventListener("pagehide", stop, { once: true });
