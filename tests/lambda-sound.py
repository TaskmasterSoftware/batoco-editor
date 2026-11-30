"""ROM-backed speaker tests: python3 tests/lambda-sound.py MONO_ROM COLOUR_ROM CHAR_ROM"""
import base64
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
firmware = [Path(path).read_bytes() for path in sys.argv[1:]]
assert len(firmware) == 3 and list(map(len, firmware)) == [8192, 8192, 512]
with tempfile.TemporaryDirectory(prefix="lambda-sound-") as temp:
    shutil.copytree(ROOT / "batoco-editor", Path(temp) / "editor",
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM", "*.bin", "*.BIN"))
    for folder, rom in [("lambda1", firmware[0]), ("lambda2", firmware[1])]:
        rom_dir = Path(temp) / "editor/roms" / folder
        rom_dir.mkdir(parents=True, exist_ok=True)
        (rom_dir / "rom-test.rom").write_bytes(rom)
        (rom_dir / "characters-test.bin").write_bytes(firmware[2])
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", temp],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              start_new_session=True)
    try:
        base = f"http://127.0.0.1:{port}/editor/"
        for _ in range(100):
            try:
                urllib.request.urlopen(base, timeout=1).close()
                break
            except OSError:
                time.sleep(.05)
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page()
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
            result = page.evaluate(r"""async ({mono,colour,characters})=>{
              const {LambdaMachine}=await import('./assets/emulator/zx84/cores.js');
              const {AudioMixer}=await import('./assets/emulator/zx84/cores.js');
              const catalog=await(await fetch('api.php?action=catalog')).json();
              const decode=data=>Uint8Array.from(atob(data),c=>c.charCodeAt(0));
              const roms={LAMBDA1:decode(mono),LAMBDA2:decode(colour)};
              const output=[];
              async function build(id,source){
                const res=await fetch('api.php?action=convert',{method:'POST',
                  headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body:JSON.stringify({machine:id,format:'p',filename:'sound.bas',source})});
                const data=await res.json();if(!res.ok||!data.ok)throw new Error(JSON.stringify(data));
                return decode(data.data);
              }
              const tick=(m,n)=>{for(let i=0;i<n;i++)m.tick()};
              const press=(m,code)=>{
                m.services.input.keyDown({code});tick(m,5);
                m.services.input.keyUp({code});tick(m,5);
              };
              const run=async(id,source,frames=120)=>{
                const m=new LambdaMachine(id==='LAMBDA2');
                m.loadROM(roms[id],decode(characters));
                m.loadProgram(await build(id,source));
                const baseline=m.speakerToggleCount;
                for(const c of ['KeyR','KeyU','KeyN','Enter'])press(m,c);
                tick(m,frames);
                tick(m,frames);
                const text=m.screenText(),toggles=m.speakerToggleCount-baseline;
                const answer={id,text,toggles};
                m.destroy();
                if(toggles<2)throw new Error(id+' ROM produced no audible F5 speaker edges: '+JSON.stringify({...answer,total:m.speakerToggleCount,pc:m.cpu.pc}));
                return answer;
              };
              for(const id of ['LAMBDA1','LAMBDA2']){
                // Tone and parsed melody are each executed by the real BASIC ROM.
                output.push(await run(id,'10 NOBEEP\n20 SOUND 20,10\n30 PRINT "SOUND OK"\n40 STOP\n',80));
                if(!output.at(-1).text.includes('SOUND OK'))throw new Error('SOUND BASIC command failed on '+id);
                output.push(await run(id,'10 NOBEEP\n20 MUSIC "C4D4E4"\n30 PRINT "MUSIC OK"\n40 STOP\n',180));
                if(!output.at(-1).text.includes('MUSIC OK'))throw new Error('MUSIC BASIC command failed on '+id+': '+JSON.stringify(output.at(-1)));
                // BEEP enables key-clicks; NOBEEP suppresses them. Reset BASIC
                // to its editor, send a normal key, and count actual ROM reads.
                for(const [token,expected]of [['BEEP',true],['NOBEEP',false]]){
                  const m=new LambdaMachine(id==='LAMBDA2');
                  m.loadROM(roms[id],decode(characters));
                  m.loadProgram(await build(id,`10 ${token}\n20 STOP\n`));
                  for(const c of ['KeyR','KeyU','KeyN','Enter'])press(m,c);
                  tick(m,80);
                  const before=m.speakerToggleCount;
                  press(m,'KeyA');
                  const clickEdges=m.speakerToggleCount-before;
                  if((clickEdges>0)!==expected)throw new Error(`${id} ${token} click state: ${clickEdges} edges`);
                  output.push({id,command:token,keyClickEdges:clickEdges});
                  m.destroy();
                }
              }
              const mixer=new AudioMixer(3250000);
              mixer.init(48000);
              const samples=[],sink={pushSample(left,right){samples.push([left,right]);}};
              let bit=0;
              for(let i=0;i<400;i++){
                mixer.accumulate(bit,500);
                mixer.generateSamples(sink,null,false);
                bit^=1;
              }
              const peak=Math.max(...samples.flat().map(Math.abs));
              if(samples.length<2000||peak<0.02)throw new Error(`Speaker mixer produced no usable samples: ${samples.length}, ${peak}`);
              return {commands:output,audioSamples:samples.length,audioPeak:peak};
            }""", {key: base64.b64encode(data).decode()
                     for key, data in zip(["mono", "colour", "characters"], firmware)})
            print(json.dumps(result, indent=2))

            for model in ["LAMBDA1", "LAMBDA2"]:
                page.locator("#machineSelect").select_option(model)
                page.locator("#formatSelect").select_option("p")
                page.locator("#source").fill('10 PAUSE 250\n20 SOUND 20,10\n30 MUSIC "C4D4E4"\n40 STOP\n')
                page.locator("#runButton").click()
                for role in ["BASIC", "character"]:
                    page.wait_for_function(
                        "r=>document.querySelector('#romDialog').open&&document.querySelector('#romDialogTitle').textContent.toLowerCase().includes(r)",
                        arg=role.lower())
                    page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                    page.locator("#romUseButton").click()
                frame = page.frame_locator("#emulatorHost iframe")
                frame.locator("#lambdaSoundToggle").wait_for(state="attached")
                assert frame.locator("#lambdaSoundToggle").get_attribute("aria-pressed") == "false"
                assert "off" in frame.locator("#lambdaSoundHelp").inner_text()
                frame.locator("#lambdaSoundToggle").click()
                assert frame.locator("#lambdaSoundToggle").get_attribute("aria-pressed") == "true"
                frame.locator("#lambdaSoundHelp").filter(has_text="speaker is on").wait_for()
                frame.locator("#lambdaVolume").evaluate("""el=>{
                  el.value='35';el.dispatchEvent(new Event('input',{bubbles:true}));
                }""")
                assert frame.locator("#lambdaVolumeValue").inner_text() == "35%"
                frame.locator("#lambdaSoundToggle").click()
                assert frame.locator("#lambdaSoundToggle").get_attribute("aria-pressed") == "false"
                frame.locator("#lambdaSoundToggle").click()
                assert frame.locator("#lambdaSoundToggle").get_attribute("aria-pressed") == "true"
                page.locator("#emulatorClose").click()
                assert page.locator("#emulatorHost iframe").count() == 0
            assert not errors, errors
            assert not remote, remote
            print("Passed explicit audio enable, volume, mute/re-enable and runner cleanup on both Lambda models.")
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=5)
