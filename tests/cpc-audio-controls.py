"""Exercise CPC audio preferences, activation, mute and cleanup without firmware files.

Generated SOUND execution is covered separately by cpc-run.py with permitted,
locally supplied CPC ROMs.
"""
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="batoco-cpc-audio-") as temp:
    shutil.copytree(ROOT / "batoco-editor", Path(temp) / "editor",
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM"))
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
            browser = p.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
            browser_context = browser.new_context()
            page = browser_context.new_page()
            errors, remote = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def local_only(route):
                if route.request.url.startswith(f"http://127.0.0.1:{port}/"):
                    route.continue_()
                else:
                    remote.append(route.request.url)
                    route.abort()

            page.route("**/*", local_only)
            page.goto(base, wait_until="networkidle")
            page.locator("#machineSelect").select_option("CPC464")
            page.locator("#formatSelect").select_option("dsk")
            assert not page.locator("#cpcDdi1Group").is_hidden()
            assert not page.locator("#cpcDdi1Toggle").is_checked()
            assert page.locator("#runButton").is_disabled()
            page.locator("#cpcDdi1Group").click()
            assert not page.locator("#runButton").is_disabled()
            page.locator("#cpcDdi1Group").click()
            assert page.locator("#runButton").is_disabled()
            page.locator("#formatSelect").select_option("cdt")

            ddi1 = page.evaluate("""async () => {
              const catalog=await (await fetch('api.php?action=catalog')).json();
              const built=await (await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'CPC464',format:'dsk',filename:'ddi1-check.bas',
                  source:'10 PRINT "DDI1"\\\\n20 GOTO 10\\\\n'})
              })).json();
              if(!built.ok)throw Error(JSON.stringify(built));
              const decode=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
              const {prepareMachineProgram}=await import('./assets/prepared-machine-loader.js');
              const firmware={os:new Uint8Array(16384),basic:new Uint8Array(16384),
                amsdos:new Uint8Array(16384).fill(0xA5)};
              let rejected=false;
              try {
                await prepareMachineProgram({id:'CPC464',format:'dsk',
                  programFilename:built.filename,programBytes:decode(built.data),firmware});
              } catch(error) { rejected=/select the optional DDI-1/.test(error.message); }
              if(!rejected)throw Error('CPC464 DSK preparation did not require DDI-1 selection');
              const prepared=await prepareMachineProgram({id:'CPC464',format:'dsk',ddi1:true,
                programFilename:built.filename,programBytes:decode(built.data),firmware});
              try {
                const machine=prepared.machine;
                return {model:machine.model,hasFdc:machine.hasFdc,
                  mounted:Boolean(machine.services.disks.image('a')),
                  amsdos:machine.memory.getUpperRom(7)[0]};
              } finally { prepared.exit(); }
            }""")
            assert ddi1 == {"model": "cpc464", "hasFdc": True, "mounted": True, "amsdos": 0xA5}
            tape = page.evaluate("""async () => {
              const catalog=await (await fetch('api.php?action=catalog')).json();
              const response=await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'CPC464',format:'cdt',filename:'sound.bas',
                  source:'10 SOUND 1,100,100\\\\n20 GOTO 10\\\\n'})
              });
              const result=await response.json();
              if(!response.ok||!result.ok)throw Error(JSON.stringify(result));
              return result.data;
            }""")
            for machine_id in ["CPC464", "CPC664", "CPC6128"]:
                frame_name = f"cpc-audio-{machine_id}"
                page.evaluate("""({machineId, frameName, tape}) => {
                  const host=document.querySelector('#audioTestHost') ||
                    document.body.appendChild(document.createElement('div'));
                  host.id='audioTestHost';
                  window.__closedAudioFrames ||= [];
                  const frame=document.createElement('iframe');
                  frame.name=frameName;
                  frame.src='./assets/emulator/zx84/index.html';
                  host.append(frame);
                  addEventListener('message',event=>{
                    if(event.source===frame.contentWindow &&
                      event.data?.type==='batoco-machine-close') frame.remove();
                  });
                  frame.addEventListener('load',()=>{
                    const runner=frame.contentWindow;
                    const NativeAudioContext=runner.AudioContext;
                    runner.AudioContext=function(...args) {
                      return runner.__testAudioContext=new NativeAudioContext(...args);
                    };
                    runner.AudioContext.prototype=NativeAudioContext.prototype;
                    const createGain=NativeAudioContext.prototype.createGain;
                    NativeAudioContext.prototype.createGain=function(...args) {
                      const gain=createGain.apply(this,args);
                      this.__testGain=gain;
                      return gain;
                    };
                    const close=NativeAudioContext.prototype.close;
                    NativeAudioContext.prototype.close=function(...args) {
                      parent.postMessage({type:'cpc-test-audio-closed',machineId},location.origin);
                      return close.apply(this,args);
                    };
                    runner.postMessage({
                      type:'batoco-machine-start',channel:frameName,id:machineId,title:machineId,
                      firmware:{
                        os:new Uint8Array(16384),basic:new Uint8Array(16384),
                        ...(machineId==='CPC464'?{}:{amsdos:new Uint8Array(16384)})
                      },
                      programBytes:Uint8Array.from(atob(tape),character=>character.charCodeAt(0)),
                      format:'cdt'
                    },location.origin);
                  },{once:true});
                  addEventListener('message',event=>{
                    if(event.data?.type==='cpc-test-audio-closed') {
                      window.__closedAudioFrames.push(event.data.machineId);
                    }
                  });
                }""", {"machineId": machine_id, "frameName": frame_name, "tape": tape})
                page.wait_for_function(
                    """name => {
                      const frame=[...document.querySelectorAll('#audioTestHost iframe')]
                        .find(item=>item.name===name);
                      return frame?.contentDocument?.querySelector('#cpcAudioControls')?.hidden===false;
                    }""", arg=frame_name, timeout=20000)
                runner = next(frame for frame in page.frames if frame.name == frame_name)
                sound = runner.locator("#soundToggle")
                volume = runner.locator("#soundVolume")
                assert runner.locator("#cpcAudioControls").is_visible()
                assert volume.get_attribute("min") == "0"
                assert volume.get_attribute("max") == "100"
                expected_volume = "70" if machine_id == "CPC464" else "55"
                assert volume.input_value() == expected_volume
                assert runner.locator("#soundVolumeValue").text_content() == expected_volume + "%"
                assert volume.get_attribute("aria-valuetext") == expected_volume + "%"
                assert sound.get_attribute("aria-pressed") == "false"
                assert sound.text_content() == "Sound off"
                assert runner.evaluate("window.__testAudioContext === undefined")
                volume.evaluate("""element => {
                  element.value='30';
                  element.dispatchEvent(new Event('input',{bubbles:true}));
                }""")
                assert runner.locator("#soundVolumeValue").text_content() == "30%"
                assert page.evaluate("localStorage.getItem('batoco.cpc.volume')") == "30"
                assert runner.evaluate("window.__testAudioContext === undefined")
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='true'")
                assert runner.evaluate("window.__testAudioContext.state") == "running"
                assert abs(runner.evaluate("window.__testAudioContext.__testGain.gain.value") - 0.3) < 0.001
                volume.evaluate("""element => {
                  element.value='100';
                  element.dispatchEvent(new Event('input',{bubbles:true}));
                }""")
                assert abs(runner.evaluate("window.__testAudioContext.__testGain.gain.value") - 1) < 0.001
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='false'")
                assert runner.evaluate("window.__testAudioContext.__testGain.gain.value") == 0
                volume.evaluate("""element => {
                  element.value='55';
                  element.dispatchEvent(new Event('input',{bubbles:true}));
                }""")
                assert runner.evaluate("window.__testAudioContext.__testGain.gain.value") == 0
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='true'")
                assert abs(runner.evaluate("window.__testAudioContext.__testGain.gain.value") - 0.55) < 0.001
                if machine_id == "CPC6128":
                    # Removing a running iframe models parent cancellation
                    # after audio has been unlocked.
                    page.evaluate(
                        "(name)=>document.querySelectorAll('#audioTestHost iframe')"
                        ".forEach(frame=>{if(frame.name===name)frame.remove()})",
                        frame_name)
                else:
                    runner.locator("#screen").press("Escape")
                page.wait_for_function(
                    "(id)=>window.__closedAudioFrames.includes(id)", arg=machine_id)
                page.wait_for_function(
                    "(name)=>![...document.querySelectorAll('#audioTestHost iframe')].some(f=>f.name===name)",
                    arg=frame_name)
                assert page.evaluate("localStorage.getItem('batoco.cpc.volume')") == "55"
                if machine_id == "CPC464":
                    # A new parent document must retain the preference too.
                    page.reload(wait_until="networkidle")

            # Isolated runner documents also exercise saved endpoints, corrupt
            # preferences and blocked storage without needing firmware or audio.
            preference_page = page.context.new_page()
            preference_page.on("pageerror", lambda error: errors.append(str(error)))
            preference_page.route("**/*", local_only)
            preference_page.add_init_script("""
              window.__audioContextCreations = 0;
              const NativeAudioContext = window.AudioContext;
              if (NativeAudioContext) {
                window.AudioContext = new Proxy(NativeAudioContext, {
                  construct(target, args) {
                    window.__audioContextCreations++;
                    return Reflect.construct(target, args);
                  }
                });
              }
              if (sessionStorage.getItem('cpc-test-block-storage') === 'yes') {
                Storage.prototype.getItem = function() { throw new DOMException('Blocked', 'SecurityError'); };
                Storage.prototype.setItem = function() { throw new DOMException('Full', 'QuotaExceededError'); };
              }
            """)
            runner_url = base + "assets/emulator/zx84/index.html"
            cases = [(None, "70"), ("0", "0"), ("100", "100"),
                     ("42", "42"), ("", "70"), (" ", "70"),
                     ("garbage", "70"), ("-1", "70"), ("101", "70"),
                     ("NaN", "70"), ("Infinity", "70"), ("1.5", "70")]
            for saved, expected in cases:
                page.evaluate("""value => {
                  if (value === null) localStorage.removeItem('batoco.cpc.volume');
                  else localStorage.setItem('batoco.cpc.volume', value);
                }""", saved)
                preference_page.goto(runner_url, wait_until="networkidle")
                # The accessible text is updated by the module, not just HTML.
                preference_page.wait_for_function(
                    "document.querySelector('#soundVolume').getAttribute('aria-valuetext')"
                    "===document.querySelector('#soundVolume').value+'%'")
                assert preference_page.locator("#soundVolume").input_value() == expected
                assert preference_page.locator("#soundVolumeValue").text_content() == expected + "%"
                assert preference_page.locator("#soundToggle").get_attribute("aria-pressed") == "false"
                assert preference_page.evaluate("window.__audioContextCreations") == 0

            preference_page.evaluate("sessionStorage.setItem('cpc-test-block-storage', 'yes')")
            preference_page.reload(wait_until="networkidle")
            assert preference_page.locator("#soundVolume").input_value() == "70"
            preference_page.locator("#soundVolume").evaluate("""element => {
              element.value='25';
              element.dispatchEvent(new Event('input', {bubbles:true}));
            }""")
            assert preference_page.locator("#soundVolumeValue").text_content() == "25%"
            assert preference_page.locator("#soundVolume").get_attribute("aria-valuetext") == "25%"
            assert preference_page.locator("#soundToggle").get_attribute("aria-pressed") == "false"
            assert preference_page.evaluate("window.__audioContextCreations") == 0
            preference_page.close()
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        server.terminate()
        server.wait()
print("CPC audio persistence, defaults, invalid/blocked storage, sound-off startup, mute/unmute and cleanup passed offline.")
