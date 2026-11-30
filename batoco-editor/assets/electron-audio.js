/** Start Electron's silent-until-used Web Audio path from the Run click. */
export function createElectronAudio() {
  const volumePreferenceKey = "batoco.electron.volume";
  let volume = 1;
  try {
    const savedVolume = window.localStorage.getItem(volumePreferenceKey);
    const percent = savedVolume === null || savedVolume.trim() === "" ? NaN : Number(savedVolume);
    if (Number.isInteger(percent) && percent >= 0 && percent <= 100) {
      volume = percent / 100;
    }
  } catch {
    // Browser privacy settings can disable local preferences. Keep the default.
  }

  let context, oscillator, gain;
  let closed = false;
  let muted = false;
  let toneEnabled = false;
  let frequency = 0;
  let message = "";

  try {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) throw new Error("This browser does not provide audio output.");

    context = new AudioContextClass();
    gain = context.createGain();
    gain.gain.value = 0;
    oscillator = context.createOscillator();
    oscillator.type = "square";
    oscillator.connect(gain);
    gain.connect(context.destination);
    oscillator.start();
    // This call happens synchronously in the user's Run click, before the
    // conversion request and iframe startup can consume transient activation.
    void context.resume().catch(error => {
      if (!closed) message = `Audio could not be started: ${error.message}`;
    });
  } catch (error) {
    message = error.message || "Audio could not be started.";
    context = null;
  }

  function updateGain() {
    if (!gain || closed) return;
    gain.gain.value = toneEnabled && !muted ? 0.18 * volume : 0;
  }

  return {
    get available() {
      return !!context && !closed;
    },
    get message() {
      return message;
    },
    get volume() {
      return volume;
    },
    setTone(enabled, nextFrequency) {
      if (!context || closed) return;
      toneEnabled = enabled === true && Number.isFinite(nextFrequency) && nextFrequency > 0;
      if (toneEnabled && nextFrequency !== frequency) {
        frequency = nextFrequency;
        oscillator.frequency.value = frequency;
      }
      updateGain();
    },
    setMuted(nextMuted) {
      muted = nextMuted === true;
      updateGain();
    },
    setVolume(nextVolume) {
      if (!Number.isFinite(nextVolume)) return;
      volume = Math.round(Math.max(0, Math.min(1, nextVolume)) * 100) / 100;
      try {
        window.localStorage.setItem(volumePreferenceKey, String(Math.round(volume * 100)));
      } catch {
        // Volume controls must still work when local storage is unavailable or full.
      }
      updateGain();
    },
    close() {
      if (closed) return;
      closed = true;
      toneEnabled = false;
      try {
        oscillator?.stop();
      } catch {}
      oscillator?.disconnect();
      gain?.disconnect();
      if (context && context.state !== "closed") void context.close().catch(() => {});
      oscillator = null;
      gain = null;
      context = null;
    }
  };
}
