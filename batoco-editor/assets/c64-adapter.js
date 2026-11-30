export async function runC64({ host, firmware, programBytes, signal }) {
  const frame = document.createElement("iframe");
  frame.title = "Commodore 64 BASIC emulator";
  frame.src = new URL("./emulator/c64/index.html", import.meta.url).href;
  frame.style.cssText = "width:100%;height:100%;border:0;display:block";
  // getRandomValues also works on plain HTTP LAN/XAMPP origins; randomUUID
  // unnecessarily requires a secure context in browsers.
  const channel = Array.from(crypto.getRandomValues(new Uint32Array(4)), value => value.toString(16)).join("-");
  let listener;
  let timer;
  let cancelled = false;
  let abortListener;
  const exit = () => {
    cancelled = true;
    clearTimeout(timer);
    signal?.removeEventListener("abort", abortListener);
    window.removeEventListener("message", listener);
    frame.remove();
    host.classList.remove("commodore-emulator-host");
  };
  try {
    await new Promise((resolve, reject) => {
      abortListener = () => reject(new DOMException("Emulator closed.", "AbortError"));
      if (signal?.aborted) return abortListener();
      signal?.addEventListener("abort", abortListener, { once: true });
      timer = setTimeout(() => reject(new Error("C64 startup timed out. Check your saved firmware and local emulator files.")), 30000);
      listener = event => {
        if (event.source !== frame.contentWindow || event.origin !== location.origin || event.data?.channel !== channel) return;
        if (event.data.type === "batoco-c64-started") {
          clearTimeout(timer);
          resolve();
        } else if (event.data.type === "batoco-c64-error") {
          reject(new Error(event.data.message));
        } else if (event.data.type === "batoco-c64-close") {
          host.closest("dialog")?.close();
        }
      };
      window.addEventListener("message", listener);
      frame.addEventListener("load", () => {
        if (!cancelled) frame.contentWindow.postMessage({
          type: "batoco-c64-start", channel, firmware, program: programBytes
        }, location.origin);
      }, { once: true });
      host.classList.add("commodore-emulator-host");
      host.replaceChildren(frame);
    });
    return { exit };
  } catch (error) {
    exit();
    throw error;
  }
}
