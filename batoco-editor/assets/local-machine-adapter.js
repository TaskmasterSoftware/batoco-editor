/** Isolate CPU state, display and keyboard in a disposable local iframe. */
export async function runLocalMachine({ host, firmware, programBytes, programFilename, diskProgram, signal, id, title, onError, onMetrics, format, ddi1 = false, locale = "uk", runner = "zx84", audio = null }) {
  signal?.throwIfAborted();
  const frame = document.createElement("iframe");
  frame.title = `${title} BASIC emulator`;
  if (!["zx84", "bbc", "bbc-master", "electron"].includes(runner)) throw new Error("Unknown local emulator runner.");
  frame.src = new URL(`./emulator/${runner}/index.html`, import.meta.url).href;
  frame.style.cssText = "width:100%;height:min(70vh,660px);border:0;display:block";
  const channel = Array.from(crypto.getRandomValues(new Uint32Array(4)), n => n.toString(16)).join("-");
  let listener, timer, abortListener;
  let closed = false;
  let started = false;
  const exit = () => {
    if (closed) return;
    closed = true;
    clearTimeout(timer);
    signal?.removeEventListener("abort", abortListener);
    window.removeEventListener("message", listener);
    frame.remove();
    audio?.close();
  };
  try {
    await new Promise((resolve, reject) => {
      abortListener = () => {
        exit();
        reject(new DOMException("Emulator closed.", "AbortError"));
      };
      signal?.addEventListener("abort", abortListener, { once: true });
      if (signal?.aborted) return abortListener();
      const startupTimeout = id === "TS1500" && format === "wav" ? 240000 : 45000;
      timer = setTimeout(() => {
        exit();
        reject(new Error(`${title} startup timed out. Check the selected firmware and local emulator files.`));
      }, startupTimeout);
      listener = event => {
        if (closed || event.source !== frame.contentWindow || event.origin !== location.origin ||
            event.data?.channel !== channel) return;
        if (runner === "electron" && audio && event.data.type === "batoco-electron-tone") {
          audio.setTone(event.data.enabled, event.data.frequency);
        } else if (runner === "electron" && audio && event.data.type === "batoco-electron-mute") {
          audio.setMuted(event.data.muted);
        } else if (runner === "electron" && audio && event.data.type === "batoco-electron-volume") {
          audio.setVolume(event.data.volume);
        } else if (runner === "electron" && event.data.type === "batoco-electron-metrics") {
          onMetrics?.(event.data);
        } else if (event.data.type === "batoco-machine-started") {
          clearTimeout(timer);
          started = true;
          resolve();
        } else if (event.data.type === "batoco-machine-error") {
          const message = String(event.data.message || "Local emulator failed.");
          exit();
          if (started) onError?.(new Error(message));
          else reject(new Error(message));
        } else if (event.data.type === "batoco-machine-close") {
          host.closest("dialog")?.close();
        }
      };
      window.addEventListener("message", listener);
      frame.addEventListener("load", () => {
        if (!closed) frame.contentWindow.postMessage({
          type: "batoco-machine-start", channel, id, title, firmware, programBytes, programFilename, diskProgram, format, ddi1, locale,
          audioAvailable: runner === "electron" && audio?.available === true,
          audioVolume: runner === "electron" ? audio?.volume ?? 1 : undefined,
          audioMessage: runner === "electron" ? audio?.message || "" : ""
        }, location.origin);
      }, { once: true });
      host.replaceChildren(frame);
    });
    return { exit };
  } catch (error) {
    exit();
    throw error;
  }
}
