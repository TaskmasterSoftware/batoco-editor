"""Real pulse-level LOAD: python3 tests/lambda-cassette.py MONO_ROM COLOUR_ROM CHARACTER_ROM"""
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
ui_only = "--ui-only" in sys.argv
firmware = [Path(path).read_bytes() for path in sys.argv[1:] if path != "--ui-only"]
assert len(firmware) == 3 and list(map(len, firmware)) == [8192, 8192, 512]
with tempfile.TemporaryDirectory(prefix="lambda-cassette-") as temp:
    shutil.copytree(ROOT / "batoco-editor", Path(temp) / "editor",
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM", "*.bin", "*.BIN"))
    for folder, rom in [("lambda1", firmware[0]), ("lambda2", firmware[1])]:
        (Path(temp) / "editor/roms" / folder / "rom-test.rom").write_bytes(rom)
        (Path(temp) / "editor/roms" / folder / "characters-test.bin").write_bytes(firmware[2])
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", temp],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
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
            result = page.evaluate(r"""async ({mono,colour,characters,uiOnly})=>{
              const {LambdaMachine}=await import('./assets/emulator/zx84/cores.js');
              const catalog=await(await fetch('api.php?action=catalog')).json();
              const decode=data=>Uint8Array.from(atob(data),c=>c.charCodeAt(0));
              const results=[],recordings={};
              for(const [id,rom]of [['LAMBDA1',mono],['LAMBDA2',colour]]){
                const built=await(await fetch('api.php?action=convert',{method:'POST',
                  headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body:JSON.stringify({machine:id,format:'wav',filename:'cassette.bas',source:
                    '10 LET A=6*7\n20 PRINT "RESULT=";A\n30 STOP\n'})})).json();
                if(!built.ok)throw new Error(JSON.stringify(built));
                const wav=decode(built.data);
                recordings[id]=built.data;
                if(uiOnly)continue;
                const machine=new LambdaMachine(id==='LAMBDA2');
                machine.loadROM(decode(rom),decode(characters));
                machine.boot();
                const press=(...codes)=>{
                  for(const code of codes)machine.services.input.keyDown({code});
                  for(let i=0;i<5;i++)machine.tick();
                  for(const code of codes.reverse())machine.services.input.keyUp({code});
                  for(let i=0;i<5;i++)machine.tick();
                };
                machine.mountTape(wav,'cassette.wav');
                for(const c of ['KeyL','KeyO','KeyA','KeyD'])press(c);
                press('ShiftLeft','Digit5');press('ShiftLeft','Digit5');
                const command=machine.screenText();
                press('Enter');
                if(machine.cassetteLoadCount!==0)throw new Error('LOAD was reported before playback.');
                machine.cassette.play(machine.cpu.tStates);
                for(let i=0;i<80;i++)machine.tick();
                machine.cassette.pause(machine.cpu.tStates);
                const paused=machine.cassette.seconds;
                for(let i=0;i<100;i++)machine.tick();
                if(machine.cassette.seconds!==paused || machine.cassette.level(machine.cpu.tStates)!==0)
                  throw new Error('Pause advanced the tape or left cassette input high.');
                machine.cassette.play(machine.cpu.tStates);
                const frames=Math.ceil(machine.cassette.duration*51)+100;
                for(let i=0;i<frames;i++)machine.tick();
                const loaded={pc:machine.cpu.pc,screen:machine.screenText(),
                  start:Array.from({length:16},(_,i)=>machine.readByte(0x4396+i)),
                  state:machine.cassette.state,duration:machine.cassette.duration};
                for(const c of ['KeyR','KeyU','KeyN','Enter'])press(c);
                for(let i=0;i<300;i++)machine.tick();
                const output=machine.screenText();
                results.push({id,command,loaded,output});
                if(!output.includes('RESULT=42'))throw new Error(JSON.stringify(results));
                if(machine.cassetteLoadCount!==1)throw new Error('Real ROM LOAD completion was not observed exactly once.');
                const invalidFormat=wav.slice();invalidFormat[20]=6;
                for(const invalid of [new Uint8Array(40),wav.slice(0,-100),invalidFormat,new Uint8Array(32*1024*1024+1)]){
                  let failed=false;
                  try{machine.mountTape(invalid,'bad.wav');}catch{failed=true;}
                  if(!failed || machine.cassette.name!=='cassette.wav' || machine.cassette.duration!==loaded.duration)
                    throw new Error('Bad WAV was accepted or replaced the previous cassette.');
                }
                machine.cassette.rewind(machine.cpu.tStates);
                if(machine.cassette.seconds!==0||machine.cassette.state!=='stopped')throw new Error('Rewind failed.');
                // Reversed recording polarity must still load through the ROM.
                const inverted=wav.slice();
                const view=new DataView(inverted.buffer);
                for(let at=12;at+8<inverted.length;){
                  const len=view.getUint32(at+4,true);
                  if(String.fromCharCode(...inverted.subarray(at,at+4))==='data'){
                    for(let i=at+8;i<at+8+len;i++)inverted[i]=255-inverted[i];
                    break;
                  }
                  at+=8+len+(len&1);
                }
                machine.boot();machine.mountTape(inverted,'inverted.wav');
                for(const c of ['KeyL','KeyO','KeyA','KeyD'])press(c);
                press('ShiftLeft','Digit5');press('ShiftLeft','Digit5');press('Enter');
                machine.cassette.play(machine.cpu.tStates);
                for(let i=0;i<frames;i++)machine.tick();
                for(const c of ['KeyR','KeyU','KeyN','Enter'])press(c);
                for(let i=0;i<300;i++)machine.tick();
                if(!machine.screenText().includes('RESULT=42') || machine.cassetteLoadCount!==1)
                  throw new Error('Inverted recording did not LOAD and execute on '+id);
                machine.destroy();
                if(machine.cassette.state!=='empty')throw new Error('Destroy retained a mounted tape.');
              }
              return {results,recordings};
            }""", {**dict(zip(["mono", "colour", "characters"], [
                base64.b64encode(data).decode() for data in firmware])), "uiOnly": ui_only})
            print(json.dumps(result["results"], indent=2))
            for model in ["LAMBDA1", "LAMBDA2"]:
                page.locator("#machineSelect").select_option(model)
                page.locator("#formatSelect").select_option("wav")
                page.locator("#source").fill('10 LET A=6*7\n20 PRINT "RESULT=";A\n30 STOP\n')
                assert page.locator("#runButton").is_enabled()
                page.locator("#runButton").click()
                for role in ["BASIC", "character"]:
                    page.wait_for_function(
                        "role=>document.querySelector('#romDialog').open&&document.querySelector('#romDialogTitle').textContent.toLowerCase().includes(role)",
                        arg=role.lower())
                    page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                    page.locator("#romUseButton").click()
                try:
                    page.wait_for_function("document.querySelector('#outputTitle').textContent.includes('started')", timeout=25000)
                except Exception:
                    print("STARTUP FAILURE:", page.locator("body").inner_text()[-5000:], errors)
                    for child in page.frames[1:]:
                        print("FRAME:", child.locator("body").inner_text())
                    raise
                frame = page.frames[-1]
                tape = frame.locator("#lambdaCassette")
                assert tape.is_visible()
                # Pausing must freeze emulated playback time, not just the label.
                tape.locator("[data-tape=play]").click()
                assert tape.locator("[data-tape=play]").inner_text() == "Play"
                position = tape.locator("progress").evaluate("(el)=>el.value")
                page.wait_for_timeout(300)
                assert tape.locator("progress").evaluate("(el)=>el.value") == position
                tape.locator("[data-tape=play]").click()
                tape.locator("[role=status]").filter(has_text="received RUN").wait_for(timeout=60000)
                # Verify real framebuffer output, not merely startup acknowledgement.
                frame.wait_for_function("""font=>{
                  const c=document.querySelector('canvas');
                  const pixels=c.getContext('2d').getImageData(0,0,320,240).data;
                  const codes=[55,42,56,58,49,57,20,32,30];
                  for(let col=0;col<codes.length;col++)for(let y=0;y<8;y++)for(let x=0;x<8;x++){
                    const v=font[codes[col]*8+y]&(128>>>x)?255:0;
                    if(pixels[((24+y)*320+32+col*8+x)*4]!==v)return false;
                  }
                  return true;
                }""", arg=list(firmware[2]), timeout=15000)
                if model == "LAMBDA2":
                    (ROOT / "generated-artifacts").mkdir(exist_ok=True)
                    page.screenshot(path=str(ROOT / "generated-artifacts/lambda-cassette.png"))
                # File import never calls the server and rejects bad WAVs without
                # replacing the loaded tape or terminating the emulator.
                file_input = tape.locator("input[type=file]")
                file_input.set_input_files({"name": "bad.wav", "mimeType": "audio/wav", "buffer": b"not a WAV"})
                tape.locator("[role=status]").filter(has_text="Could not import cassette").wait_for()
                assert tape.locator("[data-tape=load]").is_enabled()
                wav = base64.b64decode(result["recordings"][model])
                file_input.set_input_files({"name": "imported.wav", "mimeType": "audio/wav", "buffer": wav})
                tape.locator("output").filter(has_text="imported.wav").wait_for()
                assert tape.locator("progress").evaluate("(el)=>el.value") == 0
                tape.locator("[data-tape=play]").click()
                page.wait_for_timeout(120)
                tape.locator("[data-tape=rewind]").click()
                assert tape.locator("progress").evaluate("(el)=>el.value") == 0
                tape.locator("[data-tape=eject]").click()
                assert tape.locator("[data-tape=play]").is_disabled()
                file_input.set_input_files({"name": "again.wav", "mimeType": "audio/wav", "buffer": wav})
                tape.locator("output").filter(has_text="again.wav").wait_for()
                tape.locator("[data-tape=load]").click()
                # Close while asynchronous LOAD keystrokes are being sent.
                page.locator("#emulatorClose").click()
                page.wait_for_timeout(250)
                assert page.locator("#emulatorHost iframe").count() == 0
            assert not errors, errors
            assert not remote, remote
            print("Passed both real-ROM WAV loaders, inverted polarity, pause/rewind, malformed recordings, generated WAV Run, framebuffer, browser import/eject and closing during LOAD.")
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=5)
