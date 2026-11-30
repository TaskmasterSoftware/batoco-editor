"""Offline Electron firmware-role, subfolder and iframe checks. No Acorn ROMs."""
from pathlib import Path
import base64
import io
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


with tempfile.TemporaryDirectory(prefix="batoco-electron-") as temp:
    app = Path(temp) / "editor"
    shutil.copytree(ROOT / "batoco-editor", app, ignore=shutil.ignore_patterns("*.rom", "*.ROM"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", temp],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}/editor/"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base).close()
                break
            except OSError:
                time.sleep(.05)
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path="/repl/tools/bin/chromium", args=["--no-sandbox"])
            page = browser.new_page()
            page.app = str(app)
            errors, remote = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def local_only(route):
                if route.request.url.startswith(base):
                    route.continue_()
                else:
                    remote.append(route.request.url)
                    route.abort()

            page.route("**/*", local_only)
            page.goto(base, wait_until="networkidle")
            audio_supported = page.evaluate("""async () => {
              if (!window.AudioContext) return false;
              const NativeAudioContext = window.AudioContext;
              window.AudioContext = class extends NativeAudioContext {
                constructor(...args) {
                  super(...args);
                  window.__electronTestContext = this;
                  const createGain = this.createGain.bind(this);
                  this.createGain = (...args) => {
                    const node = createGain(...args);
                    window.__electronTestGain = node;
                    return node;
                  };
                  const createOscillator = this.createOscillator.bind(this);
                  this.createOscillator = (...args) => {
                    const node = createOscillator(...args);
                    window.__electronTestOscillator = node;
                    return node;
                  };
                }
              };
              const {createElectronAudio} = await import('./assets/electron-audio.js');
              const button = document.createElement('button');
              button.id = 'electronAudioGestureTest';
              button.textContent = 'test Run gesture';
              button.addEventListener('click', () => {
                window.__electronTestAudio = createElectronAudio();
              });
              document.body.append(button);
              return true;
            }""")
            if audio_supported:
                assert page.evaluate("window.__electronTestAudio === undefined")
                page.locator("#electronAudioGestureTest").click()
                page.wait_for_function("window.__electronTestContext?.state === 'running'")
                audio_state = page.evaluate("""() => {
                  const audio = window.__electronTestAudio;
                  audio.setTone(true, 1953.125);
                  const tone = {
                    type:window.__electronTestOscillator.type,
                    frequency:window.__electronTestOscillator.frequency.value,
                    gain:window.__electronTestGain.gain.value
                  };
                  audio.setMuted(true);
                  const mutedGain = window.__electronTestGain.gain.value;
                  audio.setMuted(false);
                  const unmutedGain = window.__electronTestGain.gain.value;
                  audio.close();
                  return {tone,mutedGain,unmutedGain};
                }""")
                assert audio_state["tone"]["type"] == "square", audio_state
                assert audio_state["tone"]["frequency"] == 1953.125, audio_state
                assert abs(audio_state["tone"]["gain"] - 0.18) < 0.001, audio_state
                assert audio_state["mutedGain"] == 0, audio_state
                assert abs(audio_state["unmutedGain"] - 0.18) < 0.001, audio_state
                page.wait_for_function("window.__electronTestContext.state === 'closed'")
                page.locator("#electronAudioGestureTest").evaluate("button => button.remove()")
            result = page.evaluate("""async () => {
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const electron = catalog.machines.find(item => item.id === 'ELECTRON');
              const {findRunAdapter} = await import('./assets/emulator-adapters.js');
              const {firmwareProfiles} = await import('./assets/firmware-profiles.js');
              if (!electron || electron.runAdapters.length !== 1 ||
                  findRunAdapter(electron, 'bbc')?.model !== 'electron-os-basic2')
                throw Error('Electron must use only its exact verified core adapter');
              if (electron.runCoverage.status !== 'available')
                throw Error('Electron coverage must reflect the verified real-ROM test');
              for (const id of ['BBCMODELA']) {
                const other = catalog.machines.find(item => item.id === id);
                if (!other || other.runCoverage.status !== 'blocked' || other.runAdapters.length)
                  throw Error(`${id} must remain disabled`);
              }
              const roles = firmwareProfiles.ELECTRON.map(item => [item.role, item.key, item.bytes]);
              if (JSON.stringify(roles) !== JSON.stringify([
                ['electronos','os',16384], ['electronbasic2','basic',16384]
              ])) throw Error('Electron firmware roles are not separate and correctly sized');
              const response = await fetch('api.php?action=convert', {
                method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'ELECTRON',format:'bbc',filename:'electron-test.bas',
                  source:'10 MODE 6\\n20 ?&FE07=2:?&FE06=31\\n30 ?&FE07=0\\n40 END'})
              });
              const built = await response.json();
              if (!built.ok || built.artifacts?.join(',') !== 'electron-test.bbc,electron-test.uef')
                throw Error(JSON.stringify(built));
              const {decodeBuildBytes} = await import('./assets/emulator-adapters.js');
              const tape = decodeBuildBytes(built.runTape);
              if (new TextDecoder().decode(tape.subarray(0, 9)) !== 'UEF File!')
                throw Error('Electron Run must receive the generated UEF cassette');
              return {built, roles, tapeData:btoa(String.fromCharCode(...tape))};
            }""")
            built = result["built"]
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(built["data"]))) as archive:
                assert len(archive.namelist()) == 2
                native_name = next(name for name in archive.namelist() if name.endswith(".bbc"))
                tape_name = next(name for name in archive.namelist() if name.endswith(".uef"))
                native_program = archive.read(native_name)
                assert native_program.startswith(b"\x0d") and native_program.endswith(b"\x0d\xff")
                cassette = archive.read(tape_name)
                assert cassette.startswith(b"UEF File!\x00")
                assert base64.b64decode(built["runTape"]["data"]) == cassette
                assert archive.testzip() is None

            page.select_option("#machineSelect", "ELECTRON")
            page.select_option("#formatSelect", "bbc")
            page.wait_for_function("document.querySelector('#languageLabel').textContent.includes('Electron')")
            page.locator("#machineSelect").dispatch_event("change")
            assert page.locator("#runButton").is_enabled()
            page.locator("#romManageButton").click()
            page.wait_for_function("document.querySelector('#romDialog').open")
            synthetic_os = bytearray([0xea]) * 16384
            synthetic_os[0x1000:0x101b] = bytes([
                0xa9,0x2d,0x8d,0x0e,0x02,0xa9,0xde,0x8d,0x0f,0x02,
                0xa9,0x0e,0x85,0x18,0xa9,0x02,0x8d,0x07,0xfe,0xa9,
                0x1f,0x8d,0x06,0xfe,0x4c,0x18,0xd0])
            synthetic_os[0x3ffa:0x4000] = bytes([0x00,0xd0,0x00,0xd0,0x00,0xd0])
            for role, title in [("electronos", "Electron OS"), ("electronbasic2", "BASIC II")]:
                page.wait_for_function(
                    "(text) => document.querySelector('#romDialogTitle').textContent.includes(text)",
                    arg=title)
                assert page.locator("#savedRomSelect option").count() == 0
                page.locator("#romInput").set_input_files({
                    "name": f"{role}-test.rom", "mimeType": "application/octet-stream",
                    "buffer": bytes(synthetic_os if role == "electronos" else bytes([0xff]) * 16384)})
                page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
                page.locator("#romUseButton").click()
            page.locator("#romDialog").wait_for(state="hidden")
            saved = list((app / "roms/electron").glob("*.rom"))
            assert len(saved) == 2, saved

            # Verify the editor keeps an accurate cassette state after closing Run.
            page.locator("#source").fill('10 MODE 6\n20 PRINT "STATUS TEST"\n30 END')
            page.locator("#runButton").click()
            page.locator("#emulatorDialog[open]").wait_for(timeout=30_000)
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('Acorn Electron started')",
                timeout=30_000)
            page.wait_for_function(
                "document.querySelector('#electronCassetteStatus').textContent.includes('Cassette')",
                timeout=10_000)
            page.locator("#emulatorClose").click()
            page.locator("#emulatorDialog").wait_for(state="hidden")
            page.wait_for_function("""() => {
              const status = document.querySelector('#electronCassetteStatus');
              return !status.hidden && (
                status.textContent.includes('playback complete') ||
                status.textContent.includes('playback stopped when the emulator closed') ||
                status.textContent.includes('closed before cassette playback started')
              );
            }""")
            assert page.locator("#emulatorHost iframe").count() == 0

            # Exercise the isolated core runner with synthetic-only firmware.
            # This verifies frame startup and cleanup, not ROM compatibility.
            assert page.evaluate("""async (tapeData) => {
              const {runLocalMachine} = await import('./assets/local-machine-adapter.js');
              const os = new Uint8Array(16384).fill(0xea);
              os.set([0xa9,0x2d,0x8d,0x0e,0x02,0xa9,0xde,0x8d,0x0f,0x02,
                0xa9,0x0e,0x85,0x18,0xa9,0x02,0x8d,0x07,0xfe,0xa9,0x1f,
                0x8d,0x06,0xfe,0x4c,0x18,0xd0],0x1000);
              os.set([0x00,0xd0,0x00,0xd0,0x00,0xd0],0x3ffa);
              const firmware = {os,basic:new Uint8Array(16384).fill(0xff)};
              const bytes = Uint8Array.from(atob(tapeData),c=>c.charCodeAt(0));
              const host = document.createElement('div'); document.body.append(host);
              let latestMetrics = null;
              let metricCount = 0;
              const audioForTest = () => ({
                available:true, message:'', tones:[], muted:[], closed:false,
                setTone(enabled,frequency){this.tones.push({enabled,frequency});},
                setMuted(muted){this.muted.push(muted);},
                close(){this.closed=true;}
              });
              for (let i=0;i<2;i++) {
                const audio = audioForTest();
                const options = {host,id:'ELECTRON',format:'uef',runner:'electron',
                  title:'Acorn Electron',firmware,programBytes:bytes,audio,
                  onMetrics(metrics){latestMetrics=metrics;metricCount++;}};
                const instance = await runLocalMachine(options);
                const frame = host.querySelector('iframe');
                const canvas = frame.contentDocument.querySelector('#screen');
                if (frame.contentDocument.activeElement !== canvas)
                  throw Error('Electron keyboard was not focused');
                await new Promise(resolve=>setTimeout(resolve,100));
                if (!latestMetrics?.tapeStatus?.startsWith('Cassette '))
                  throw Error('Electron cassette metrics did not reach the host');
                if (frame.contentDocument.querySelector('#cassetteStatus').textContent !== latestMetrics.tapeStatus)
                  throw Error('Electron cassette panel did not display the current cassette status');
                if (!audio.tones.some(tone=>tone.enabled && tone.frequency===1000000/(16*32)))
                  throw Error('Electron sound registers did not reach the host audio path');
                const toggle = frame.contentDocument.querySelector('#soundToggle');
                if (toggle.disabled) throw Error('Electron sound control was not enabled');
                toggle.click();
                toggle.click();
                await new Promise(resolve=>setTimeout(resolve,50));
                if (JSON.stringify(audio.muted)!=='[true,false]')
                  throw Error('Electron sound mute control did not reach the host');
                const finalMetrics = latestMetrics;
                const finalMetricCount = metricCount;
                instance.exit();
                if (host.children.length) throw Error('Electron runner was not removed on close');
                if (!audio.closed) throw Error('Closing Electron did not release host audio');
                await new Promise(resolve=>setTimeout(resolve,50));
                if (latestMetrics !== finalMetrics || metricCount !== finalMetricCount)
                  throw Error('Cassette status changed after the emulator closed');
              }
              const controller = new AbortController();
              const cancelledAudio = audioForTest();
              const pending = runLocalMachine({host,id:'ELECTRON',format:'uef',runner:'electron',
                title:'Acorn Electron',firmware,programBytes:bytes,audio:cancelledAudio,
                signal:controller.signal});
              controller.abort();
              try { await pending; throw Error('Electron startup cancellation was ignored'); }
              catch (error) { if (error.name !== 'AbortError') throw error; }
              if (!cancelledAudio.closed) throw Error('Cancelling Electron did not release host audio');
              host.remove(); return true;
            }""", result["tapeData"])
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        server.terminate()
        server.wait()

print("Electron prepared checks passed: exact roles, UEF Run payload, unchanged .bbc/.uef pair, offline subfolder and isolated runner lifecycle. NOT BASIC execution proof.")
