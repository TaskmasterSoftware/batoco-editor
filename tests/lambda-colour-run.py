"""Real-ROM Lambda colour checks. Usage: python3 tests/lambda-colour-run.py COLOUR_ROM CHARACTER_ROM"""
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

with tempfile.TemporaryDirectory(prefix="batoco-lambda-colour-") as temp:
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
              const decode = data => Uint8Array.from(atob(data), c=>c.charCodeAt(0));
              const firmware={rom:decode(rom),characters:decode(characters)};
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const build = async source => {
                const response=await fetch('api.php?action=convert',{
                  method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body:JSON.stringify({machine:'LAMBDA2',format:'p',filename:'colour.bas',source})
                });
                const payload=await response.json();
                if(!response.ok||!payload.ok) throw new Error(JSON.stringify(payload));
                return decode(payload.data);
              };
              const source='10 BORDER 1\n20 PAPER 2\n30 INK 4\n40 CLS\n50 PRINT "RESULT=";6*7\n60 FOR I=1 TO 3\n70 PRINT I\n80 NEXT I\n90 STOP\n';
              const bytes=await build(source);
              const prepared=await prepareMachineProgram({id:'LAMBDA2',format:'p',firmware,programBytes:bytes});
              const machine=prepared.machine;
              if(!prepared.verified || prepared.coreId!=='LAMBDA2') throw new Error('Wrong colour model preparation.');
              const press=code=>{
                machine.services.input.keyDown({code});
                for(let i=0;i<5;i++)machine.tick();
                machine.services.input.keyUp({code});
                for(let i=0;i<5;i++)machine.tick();
              };
              const run=()=>{for(const code of ['KeyR','KeyU','KeyN','Enter'])press(code);
                for(let i=0;i<500;i++)machine.tick();};
              run();
              const output=machine.screenText();
              if(machine.model!=='lambda8300colour' || !output.includes('RESULT=42\n1\n2\n3'))
                throw new Error('Colour ROM did not execute calculated output and loop: '+output);
              const palette=[0xff000000,0xffff0000,0xff00ff00,0xffffff00,0xff0000ff,0xffff00ff,0xff00ffff,0xffffffff];
              const font=decode(characters);
              const checkCell=(row,col,code,ink,paper)=>{
                const pixels=new Uint32Array(machine.framePixels().buffer);
                for(let y=0;y<8;y++)for(let x=0;x<8;x++){
                  const on=Boolean(font[(code&63)*8+y]&(128>>>x)) !== Boolean(code&128);
                  const actual=pixels[(24+row*8+y)*320+32+col*8+x];
                  if(actual!==palette[on?ink:paper])
                    throw new Error(`Wrong pixel at cell ${row},${col} (${x},${y}): ${actual.toString(16)}; code=${machine.readByte(0x407e+row*33+col)}; attr=${machine.readByte(0x207f+row*33+col)}; screen=${machine.screenText()}`);
                }
              };
              checkCell(0,0,55,4,2); // R must be red on green, not border colours.
              if(new Uint32Array(machine.framePixels().buffer)[0]!==palette[1])
                throw new Error('BORDER 1 did not produce a blue border.');
              const result={model:machine.model,pc:machine.cpu.pc,output,
                attributes:Array.from({length:8},(_,i)=>machine.readByte(0x207d+i)),
                palette:Array.from(new Set(new Uint32Array(machine.framePixels().buffer))).map(x=>x.toString(16))};
              machine.loadProgram(await build('10 FOR I=0 TO 7\n20 INK I\n30 PAPER 7-I\n40 PRINT I\n50 NEXT I\n60 STOP\n'));
              run();
              for(let i=0;i<8;i++)checkCell(i,0,28+i,i,7-i);
              result.allEightColours=true;
              machine.loadProgram(await build('10 INPUT A\n20 INK 3\n30 PAPER 4\n40 PRINT "ANSWER=";A+1\n50 STOP\n'));
              run();
              for(const key of ['Digit4','Digit1','Enter'])press(key);
              for(let i=0;i<100;i++)machine.tick();
              if(!machine.screenText().includes('ANSWER=42'))throw new Error('Colour INPUT failed: '+machine.screenText());
              checkCell(0,0,38,3,4);
              result.inputOutput=machine.screenText();
              // Board mirrors must not turn opcode fetches in the mirrored
              // display into colour-attribute opcodes.
              machine.cpu.write8(0x2123,0x45);
              if(machine.readByte(0x2523)!==0x45 || machine.readByte(0xc123)!==0x45 ||
                  machine.readByte(0xc123,true)!==machine.readByte(0x4123))
                throw new Error('Colour RAM mirror/opcode mapping failed.');
              machine.cpu.write8(0x3000,0); machine.tick();
              if([...new Set(new Uint32Array(machine.framePixels().buffer))].some(c=>![palette[0],palette[7]].includes(c)))
                throw new Error('Colour-disable latch failed.');
              machine.cpu.write8(0x3001,0); machine.tick();
              checkCell(0,0,38,3,4);
              if(machine.readByte(0x2123)!==0x45)throw new Error('Colour-enable latch erased attributes.');
              for(const [romBytes,characterBytes,format,programBytes] of [
                [new Uint8Array(8192),firmware.characters,'p',bytes],
                [firmware.rom,new Uint8Array(511),'p',bytes],
                [firmware.rom,firmware.characters,'wav',bytes],
                [firmware.rom,firmware.characters,'p',new Uint8Array(20)],
                [firmware.rom,firmware.characters,'p',new Uint8Array(16384)]
              ]){
                let rejected=false;
                try{await prepareMachineProgram({id:'LAMBDA2',format,programBytes,
                  firmware:{rom:romBytes,characters:characterBytes}});}catch{rejected=true;}
                if(!rejected)throw new Error('Invalid colour firmware, image or container was accepted.');
              }
              const wrongModel=new LambdaMachine();
              let wrongModelRejected=false;
              try{wrongModel.loadROM(firmware.rom,firmware.characters);}catch{wrongModelRejected=true;}
              wrongModel.destroy();
              if(!wrongModelRejected)throw new Error('Colour ROM was accepted as monochrome firmware.');
              prepared.exit();
              return result;
            }""", dict(zip(["rom", "characters"],
                           [base64.b64encode(data).decode() for data in firmware])))
            print(json.dumps(result, indent=2))
            # A same-sized image under another machine must not appear in the
            # colour picker. These temporary files are removed with the fixture.
            mono = Path(temp) / "editor/roms/lambda1"
            (mono / "rom-wrong-machine.rom").write_bytes(firmware[0])
            (mono / "characters-wrong-machine.bin").write_bytes(firmware[1])
            page.locator("#machineSelect").select_option("LAMBDA2")
            page.locator("#formatSelect").select_option("wav")
            assert page.locator("#runButton").is_enabled()
            page.locator("#formatSelect").select_option("p")
            page.locator("#source").fill(
                '10 BORDER 1\n20 PAPER 2\n30 INK 4\n40 CLS\n50 PRINT "RESULT=";6*7\n60 STOP\n')
            page.locator("#runButton").click()
            page.locator("#romDialog[open]").wait_for()
            page.locator("#romClose").click()
            assert page.locator("#emulatorHost iframe").count() == 0
            page.locator("#runButton").click()
            for role, data in zip(["BASIC", "character"], firmware):
                page.wait_for_function(
                    "role=>document.querySelector('#romDialog').open&&document.querySelector('#romDialogTitle').textContent.toLowerCase().includes(role)",
                    arg=role.lower())
                page.wait_for_function("!document.querySelector('#romUploadButton').disabled")
                assert page.locator("#savedRomSelect option").count() == 0
                with page.expect_file_chooser() as chooser:
                    page.locator("#romUploadButton").click()
                chooser.value.set_files({"name": "lambda8300colour.rom" if role == "BASIC" else "lambda8300characterset.bin",
                                         "mimeType": "application/octet-stream", "buffer": data})
                page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
                page.locator("#romUseButton").click()
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent==='Lambda 8300 Colour started'", timeout=25000)
            frame = page.frames[-1]
            frame.wait_for_function("""({font})=>{
              const canvas=document.querySelector('canvas');
              const data=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
              if(data[0]!==0||data[1]!==0||data[2]!==255)return false;
              const codes=[55,42,56,58,49,57,20,32,30]; // RESULT=42
              for(let col=0;col<codes.length;col++)for(let y=0;y<8;y++)for(let x=0;x<8;x++){
                const ink=Boolean(font[codes[col]*8+y]&(128>>>x));
                const i=((24+y)*320+32+col*8+x)*4;
                if(data[i] !== (ink?255:0) || data[i+1] !== (ink?0:255) || data[i+2]!==0)return false;
              }
              return true;
            }""", arg={"font": list(firmware[1])}, timeout=20000)
            (ROOT / "generated-artifacts").mkdir(exist_ok=True)
            page.screenshot(path=str(ROOT / "generated-artifacts/lambda-colour-run.png"))
            page.locator("#emulatorClose").click()
            assert page.locator("#emulatorHost iframe").count() == 0
            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("LAMBDA2")
            page.locator("#runButton").click()
            for role in ["BASIC", "character"]:
                page.wait_for_function(
                    "role=>document.querySelector('#romDialog').open&&document.querySelector('#romDialogTitle').textContent.toLowerCase().includes(role)",
                    arg=role.lower())
                page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                options = page.locator("#savedRomSelect option")
                assert options.count() == 1 and options.first.get_attribute("value").startswith("lambda2/")
                page.locator("#romUseButton").click()
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent==='Lambda 8300 Colour started'", timeout=25000)
            page.locator("#emulatorClose").click()
            assert page.locator("#emulatorHost iframe").count() == 0
            assert not errors, errors
            assert not remote, remote
            print("Passed real colour ROM arithmetic, loops, all eight ink/paper colours, border, INPUT, memory mirrors, model isolation, Run UI, cancellation and saved-role reuse.")
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=5)
