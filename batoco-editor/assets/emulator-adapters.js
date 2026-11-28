const runtimeUrl = new URL("./emulator/jsspeccy/jsspeccy.js", import.meta.url);
let runtimeReady;

const adapters = {
  "SPECTRUM:tap": {
    emulator: "jsspeccy3",
    model: 48,
    async run({ host, romBytes, programBytes }) {
      if (romBytes.byteLength !== 16384) {
        throw new Error("The ZX Spectrum 48K ROM file must be exactly 16 KiB.");
      }
      await loadRuntime();
      const emulator = window.JSSpeccy(host, {
        machine: 48,
        autoStart: false,
        autoLoadTapes: true,
        tapeAutoLoadMode: "default",
        tapeTrapsEnabled: true,
        sandbox: true
      });
      try {
        await new Promise((resolve, reject) => {
          emulator.onReady(async () => {
            try {
              emulator.loadRomData(romBytes);
              await emulator.openTAPFile(programBytes);
              emulator.start();
              resolve();
            } catch (error) {
              reject(error);
            }
          });
        });
        return emulator;
      } catch (error) {
        emulator.exit();
        throw error;
      }
    }
  }
};

function loadRuntime() {
  if (window.JSSpeccy) return Promise.resolve();
  if (!runtimeReady) {
    runtimeReady = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = runtimeUrl.href;
      script.onload = () => window.JSSpeccy
        ? resolve()
        : reject(new Error("The local JSSpeccy runtime did not initialize."));
      script.onerror = () => reject(new Error("Could not load the local JSSpeccy runtime."));
      document.head.append(script);
    }).catch(error => {
      runtimeReady = null;
      throw error;
    });
  }
  return runtimeReady;
}

export function findRunAdapter(machine, format) {
  const advertised = machine?.runAdapters?.find(item => item.format === format);
  if (!advertised || advertised.emulator !== "jsspeccy3") return null;
  const adapter = adapters[`${machine.id}:${format}`];
  return adapter && adapter.model === advertised.model ? adapter : null;
}

export function decodeBuildBytes(payload) {
  if (typeof payload?.data !== "string" || !payload.data) {
    throw new Error("The build response did not contain a binary program.");
  }
  const raw = atob(payload.data);
  const bytes = new Uint8Array(raw.length);
  for (let index = 0; index < raw.length; index++) {
    bytes[index] = raw.charCodeAt(index);
  }
  return bytes;
}
