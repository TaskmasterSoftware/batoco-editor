"""Exercise user-supplied Lambda firmware without copying it into the app.

Usage: python3 tests/lambda-run.py BASIC_ROM CHARACTER_ROM
"""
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
assert len(firmware) == 2 and list(map(len, firmware)) == [8192, 512]

with tempfile.TemporaryDirectory(prefix="batoco-lambda-") as temp:
    shutil.copytree(ROOT / "batoco-editor", Path(temp) / "editor",
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM", "*.bin", "*.BIN"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", temp],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              start_new_session=True)
    base = f"http://127.0.0.1:{port}/editor/"
    try:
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
            result = page.evaluate(r"""async ({rom, characters}) => {
              const {LambdaMachine} = await import('./assets/emulator/zx84/cores.js');
              const {prepareMachineProgram} = await import('./assets/prepared-machine-loader.js');
              const decode = data => Uint8Array.from(atob(data), c => c.charCodeAt(0));
              const catalog = await (await fetch('api.php?action=catalog')).json();
              let machine = new LambdaMachine();
              machine.loadROM(decode(rom), decode(characters));
              for(let i=0;i<100;i++) machine.tick();
              const boot = {text:machine.screenText(),pc:machine.cpu.pc,
                ramtop:machine.readByte(0x4004)|(machine.readByte(0x4005)<<8)};
              const source = '10 LET A=6*7\n20 PRINT "RESULT=";A\n30 FOR I=1 TO 3\n40 PRINT I\n50 NEXT I\n60 STOP\n';
              const response = await fetch('api.php?action=convert', {
                method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'LAMBDA1',format:'p',filename:'lambda-test.bas',source})
              });
              const built = await response.json();
              if(!response.ok || !built.ok) throw new Error(JSON.stringify(built));
              machine.destroy();
              const prepared = await prepareMachineProgram({id:'LAMBDA1',format:'p',
                firmware:{rom:decode(rom),characters:decode(characters)},programBytes:decode(built.data)});
              machine = prepared.machine;
              if(machine.model !== 'lambda8300' || prepared.coreId !== 'LAMBDA1' || !prepared.verified)
                throw new Error('Lambda was aliased to ZX81 or was not verified.');
              const before = machine.screenText();
              const press = code => {
                machine.services.input.keyDown({code});
                for(let i=0;i<5;i++) machine.tick();
                machine.services.input.keyUp({code});
                for(let i=0;i<5;i++) machine.tick();
              };
              for(const key of ['KeyR','KeyU','KeyN','Enter']) press(key);
              for(let i=0;i<200;i++) machine.tick();
              const output = machine.screenText();
              if(!output.includes('RESULT=42\n1\n2\n3')) throw new Error('Calculated output or FOR/NEXT failed: '+output);
              // Verify actual framebuffer glyphs against the separate ROM,
              // not just the textual interpretation of display memory.
              const pixels = machine.framePixels();
              const chars = decode(characters);
              for(let y=0;y<8;y++) for(let x=0;x<8;x++) {
                const expected = chars[55*8+y] & (128>>>x) ? 255 : 0; // R
                const offset = ((24+y)*320+32+x)*4;
                if(pixels[offset] !== expected || pixels[offset+3] !== 255)
                  throw new Error('Framebuffer did not use Lambda character ROM.');
              }
              const inputResponse = await fetch('api.php?action=convert', {
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'LAMBDA1',format:'p',filename:'input.bas',
                  source:'10 INPUT A\n20 PRINT "ANSWER=";A+1\n30 STOP\n'})
              });
              const inputBuild = await inputResponse.json();
              if(!inputBuild.ok) throw new Error('Input test conversion failed.');
              machine.loadProgram(decode(inputBuild.data));
              for(const key of ['KeyR','KeyU','KeyN','Enter']) press(key);
              for(let i=0;i<40;i++) machine.tick();
              for(const key of ['Digit4','Digit1','Enter']) press(key);
              for(let i=0;i<100;i++) machine.tick();
              const inputOutput = machine.screenText();
              if(!inputOutput.includes('ANSWER=42')) throw new Error('Keyboard INPUT failed: '+inputOutput);
              const nf300 = catalog.machines.find(m=>m.id==='NF300');
              if(nf300.runAdapters.length) throw new Error('Unverified NF300 was enabled.');
              for(const bad of [
                {rom:new Uint8Array(8192),characters:decode(characters)},
                {rom:decode(rom),characters:new Uint8Array(511)}
              ]) {
                let rejected=false;
                try {await prepareMachineProgram({id:'LAMBDA1',format:'p',firmware:bad,programBytes:decode(built.data)});}
                catch {rejected=true;}
                if(!rejected) throw new Error('Invalid firmware was accepted.');
              }
              for(const options of [
                {format:'wav',programBytes:decode(built.data)},
                {format:'p',programBytes:new Uint8Array(20)},
                {format:'p',programBytes:new Uint8Array(16384)}
              ]) {
                let rejected=false;
                try {await prepareMachineProgram({id:'LAMBDA1',firmware:{rom:decode(rom),characters:decode(characters)},...options});}
                catch {rejected=true;}
                if(!rejected) throw new Error('Unsupported container or invalid memory image was accepted.');
              }
              const cancelled = new AbortController(); cancelled.abort();
              let cancelledCleanly = false;
              try {await prepareMachineProgram({id:'LAMBDA1',signal:cancelled.signal});}
              catch(error) {cancelledCleanly = error.name==='AbortError';}
              if(!cancelledCleanly) throw new Error('Cancelled Lambda preparation was not stopped.');
              const result = {boot,before,output,pc:machine.cpu.pc};
              result.inputOutput = inputOutput;
              prepared.exit();
              return result;
            }""", dict(zip(["rom", "characters"],
                           [base64.b64encode(data).decode() for data in firmware])))
            print(json.dumps(result, indent=2))
            page.locator("#machineSelect").select_option("LAMBDA1")
            page.locator("#formatSelect").select_option("wav")
            assert page.locator("#runButton").is_enabled()
            page.locator("#formatSelect").select_option("p")
            page.locator("#runButton").click()
            page.locator("#romDialog[open]").wait_for()
            page.locator("#romClose").click()
            assert page.locator("#emulatorHost iframe").count() == 0
            page.locator("#source").fill(
                '10 LET A=6*7\n20 PRINT "RESULT=";A\n30 FOR I=1 TO 3\n40 PRINT I\n50 NEXT I\n60 STOP\n')
            page.locator("#runButton").click()
            for role, data in zip(["BASIC", "character"], firmware):
                page.locator("#romDialog[open]").wait_for()
                page.wait_for_function(
                    "role=>document.querySelector('#romDialogTitle').textContent.toLowerCase().includes(role)",
                    arg=role.lower())
                with page.expect_file_chooser() as chooser:
                    page.locator("#romUploadButton").click()
                chooser.value.set_files({"name": "lambda8300.rom" if role == "BASIC" else "lambda8300characterset.bin",
                                         "mimeType": "application/octet-stream", "buffer": data})
                page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
                page.locator("#romUseButton").click()
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent==='Lambda 8300 started'", timeout=25000)
            frame = page.frames[-1]
            displayed = frame.wait_for_function("""({font}) => {
              const canvas=document.querySelector('canvas');
              const data=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
              const chars='           " $  ()><=+-*/;,.0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ';
              const rows=[];
              for(let row=0;row<24;row++){
                let text='';
                for(let col=0;col<32;col++){
                  const bits=[];
                  for(let y=0;y<8;y++){
                    let byte=0;
                    for(let x=0;x<8;x++) if(data[((24+row*8+y)*320+32+col*8+x)*4]>127) byte|=128>>>x;
                    bits.push(byte);
                  }
                  let code=font.findIndex((v,i)=>i%8===0&&bits.every((b,y)=>font[i+y]===b));
                  text+=code<0?'?':chars[code/8]||'?';
                }
                rows.push(text.trimEnd());
              }
              const text=rows.join('\\n');
              return text.includes('RESULT=42\\n1\\n2\\n3') ? text : false;
            }""", arg={"font": list(firmware[1])}, timeout=20000).json_value()
            assert "RESULT=42\n1\n2\n3" in displayed, displayed
            (ROOT / "generated-artifacts").mkdir(exist_ok=True)
            page.screenshot(path=str(ROOT / "generated-artifacts/lambda-run.png"))
            page.locator("#emulatorClose").click()
            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("LAMBDA1")
            page.locator("#runButton").click()
            for role in ["BASIC", "character"]:
                page.locator("#romDialog[open]").wait_for()
                page.wait_for_function(
                    "role=>document.querySelector('#romDialogTitle').textContent.toLowerCase().includes(role)",
                    arg=role.lower())
                page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                assert page.locator("#savedRomSelect option").count() == 1
                page.locator("#romUseButton").click()
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent==='Lambda 8300 started'", timeout=25000)
            page.locator("#emulatorClose").click()
            assert page.locator("#emulatorHost iframe").count() == 0
            assert not errors, errors
            assert not remote, remote
            print("Passed Lambda calculated output, loops, framebuffer, keyboard INPUT, firmware checks, Run UI and saved-role reuse.")
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=5)
