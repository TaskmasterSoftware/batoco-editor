/** Start Electron's silent-until-used Web Audio path from the Run click. */
export function createElectronAudio() {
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
    gain.gain.value = toneEnabled && !muted ? 0.18 : 0;
  }

  return {
    get available() {
      return !!context && !closed;
    },
    get message() {
      return message;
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
