"""Check Electron volume and audio cleanup without distributing firmware.

The loader is a test double; this verifies the real runner controls, parent
message bridge and Web Audio gain, not Electron BASIC compatibility.
"""
from pathlib import Path
import socket
import subprocess
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
LOADER = """
export function prepareAcornElectron() {
  return {
    ready:false, started:true, frameCount:0, loaded:true,
    sheila:{soundMode:1,soundFreq:440,getScreenAddress:()=>0},
    display:{}, memory:{readRam:(_,n)=>new Uint8Array(n)},
    cpu:{getRamSyncWaitCount:()=>0,getPC:()=>0,getUnknownOpcodes:()=>[]},
    keyboard:{getKeyStates:()=>[],keyDown(){},keyUp(){},releaseAll(){}},
    tick(){this.frameCount++}, exit(){}
  };
}
"""

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
server = subprocess.Popen(
    ["php", "-S", f"127.0.0.1:{port}", "-t", str(ROOT / "batoco-editor")],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
base = f"http://127.0.0.1:{port}/"
try:
    for _ in range(100):
        try:
            urllib.request.urlopen(base).close()
            break
        except OSError:
            time.sleep(.05)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                   args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("**/third-party/elkjs/batoco-loader.js",
                   lambda route: route.fulfill(content_type="text/javascript", body=LOADER))
        page.add_init_script("""
          const nativeInterval = window.setInterval;
          window.__intervals = [];
          window.setInterval = (callback, delay, ...args) => {
            window.__intervals.push(delay);
            return nativeInterval(callback, delay, ...args);
          };
        """)
        page.goto(base)
        audio_setup = """async () => {
          const NativeContext = window.AudioContext;
          window.__contexts = [];
          window.AudioContext = class extends NativeContext {
            constructor() { super(); window.__contexts.push(this); this.closeCalls=0; }
            createGain() {
              const gain = super.createGain();
              this.testGain = gain;
              return gain;
            }
            createOscillator() {
              const oscillator = super.createOscillator();
              const stop = oscillator.stop.bind(oscillator);
              this.stopCalls = 0;
              oscillator.stop = () => { this.stopCalls++; stop(); };
              return oscillator;
            }
            close() { this.closeCalls++; return super.close(); }
          };
          window.__otherAudio = new NativeContext();
          window.__otherGain = __otherAudio.createGain();
          __otherGain.gain.value = .63;
          window.__audioModule = await import('./assets/electron-audio.js');
          window.__adapter = await import('./assets/local-machine-adapter.js');
          window.__host = document.body.appendChild(document.createElement('div'));
          window.__start = async (available = true) => {
            window.__controller = new AbortController();
            window.__audio = __audioModule.createElectronAudio();
            if (!available) __audio.close();
            window.__instance = await __adapter.runLocalMachine({
              host:__host, firmware:{}, programBytes:new Uint8Array(), format:'uef',
              id:'ELECTRON', title:'Electron', runner:'electron', audio:__audio,
              signal:__controller.signal, onMetrics:m => window.__metrics=m
            });
          };
          await __start();
        }"""
        page.evaluate(audio_setup)
        runner = page.frames[-1]
        slider = runner.get_by_role("slider", name="Electron volume")
        mute = runner.get_by_role("button", name="Mute Electron sound")

        def gain_is(value):
            page.wait_for_function(
                "expected => Math.abs(__contexts.at(-1).testGain.gain.value-expected)<.00001",
                arg=value)

        def volume(value):
            slider.fill(str(value))
            assert slider.get_attribute("aria-valuetext") == f"{value}%"
            assert runner.locator("#soundVolumeValue").text_content() == f"{value}%"

        assert slider.input_value() == "100"
        gain_is(.18)
        assert page.evaluate("localStorage.getItem('batoco.electron.volume')") is None
        volume(25)
        gain_is(.045)
        assert page.evaluate("localStorage.getItem('batoco.electron.volume')") == "25"
        slider.press("ArrowRight")
        assert slider.input_value() == "26"
        assert page.evaluate("localStorage.getItem('batoco.electron.volume')") == "26"
        gain_is(.0468)
        mute.click()
        gain_is(0)
        volume(55)
        gain_is(0)
        assert mute.get_attribute("aria-pressed") == "true"
        runner.get_by_role("button", name="Unmute Electron sound").click()
        gain_is(.099)
        volume(0)
        gain_is(0)
        assert mute.get_attribute("aria-pressed") == "false"
        volume(100)
        gain_is(.18)
        # Invalid inputs cannot produce an invalid AudioParam or change loudness.
        page.evaluate("""() => {
          for (const value of [NaN, Infinity, '0', null, undefined])
            __audio.setVolume(value);
        }""")
        gain_is(.18)
        page.evaluate("__audio.setVolume(-2)")
        gain_is(0)
        page.evaluate("__audio.setVolume(2)")
        gain_is(.18)
        # A different channel must not control this audio context.
        runner.evaluate("""() => parent.postMessage({
          type:'batoco-electron-volume',channel:'wrong-channel',volume:0
        },location.origin)""")
        page.wait_for_function("window.__metrics?.frameCount >= 10")
        gain_is(.18)
        assert runner.evaluate("window.__intervals") == [20]
        assert abs(page.evaluate("__otherGain.gain.value") - .63) < .00001
        assert page.evaluate("__otherAudio.state") != "closed"

        # Both normal exit and abort release the context exactly once.
        for method in ["__instance.exit()", "__controller.abort()"]:
            page.evaluate(method)
            page.wait_for_function("__contexts.at(-1).state === 'closed'")
            assert page.locator("iframe").count() == 0
            assert page.evaluate("__contexts.at(-1).closeCalls") == 1
            assert page.evaluate("__contexts.at(-1).stopCalls") == 1
            page.evaluate("__audio.setVolume(.2); __audio.close()")
            assert page.evaluate("__contexts.at(-1).closeCalls") == 1
            page.evaluate("__start()")
        page.evaluate("__instance.exit()")
        # A new Run restores the saved volume before the first emulated tone.
        page.evaluate("__start()")
        runner = page.frames[-1]
        slider = runner.get_by_role("slider", name="Electron volume")
        assert slider.input_value() == "20"
        gain_is(.036)
        volume(37)
        page.evaluate("__instance.exit(); __start()")
        runner = page.frames[-1]
        slider = runner.get_by_role("slider", name="Electron volume")
        assert slider.input_value() == "37"
        assert slider.get_attribute("aria-valuetext") == "37%"
        assert runner.locator("#soundVolumeValue").text_content() == "37%"
        gain_is(.0666)
        page.evaluate("__instance.exit()")
        page.reload()
        page.evaluate(audio_setup)
        runner = page.frames[-1]
        slider = runner.get_by_role("slider", name="Electron volume")
        assert slider.input_value() == "37"
        assert slider.get_attribute("aria-valuetext") == "37%"
        gain_is(.0666)
        page.evaluate("__instance.exit()")
        # Invalid saved values are ignored; blocked storage cannot block Run
        # or prevent live volume changes.
        page.evaluate("""() => {
          localStorage.setItem('batoco.electron.volume', 'not-a-volume');
          __start();
        }""")
        runner = page.frames[-1]
        slider = runner.get_by_role("slider", name="Electron volume")
        assert slider.input_value() == "100"
        page.evaluate("""() => {
          Object.defineProperty(window, 'localStorage', {
            configurable:true, get() { throw new DOMException('Blocked', 'SecurityError'); }
          });
        }""")
        page.evaluate("__instance.exit(); __start()")
        runner = page.frames[-1]
        slider = runner.get_by_role("slider", name="Electron volume")
        assert slider.input_value() == "100"
        volume(42)
        gain_is(.0756)
        page.evaluate("__instance.exit()")
        # Cancellation before runner startup also releases its audio resources.
        page.evaluate("""async () => {
          const controller = new AbortController();
          const audio = __audioModule.createElectronAudio();
          const pending = __adapter.runLocalMachine({
            host:__host, firmware:{}, programBytes:new Uint8Array(), format:'uef',
            id:'ELECTRON', title:'Electron', runner:'electron', audio,
            signal:controller.signal
          });
          controller.abort();
          try { await pending; throw Error('Expected cancellation'); }
          catch (error) { if (error.name !== 'AbortError') throw error; }
        }""")
        page.wait_for_function("__contexts.at(-1).state === 'closed'")
        assert page.locator("iframe").count() == 0
        page.evaluate("__start(false)")
        runner = page.frames[-1]
        assert runner.get_by_role("slider", name="Electron volume").is_disabled()
        assert runner.locator("#soundToggle").is_disabled()
        page.evaluate("__instance.exit(); __otherAudio.close()")
        assert not errors, errors
        browser.close()
finally:
    server.terminate()
    server.wait()
print("Electron volume, keyboard control, mute, audio isolation and exit/abort cleanup passed.")
