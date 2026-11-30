"""Real Model B execution gate. No firmware download or synthetic fallback.

python tests/bbc-run.py /path/to/permitted-roms --permission-note "Permission covering test use"
Directory must contain separate os12.rom and basic2.rom (16 KiB each).
This is a developer test, not part of the XAMPP runtime.
"""
from pathlib import Path
import argparse
import base64
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("rom_directory", type=Path)
parser.add_argument("--permission-note", required=True,
                    help="Permission covering these firmware images for emulator testing")
args = parser.parse_args()
if not args.permission_note.strip():
    parser.error("A statement of test permission is required; public availability is not permission.")
firmware = {}
for key, name in [("os", "os12.rom"), ("basic", "basic2.rom")]:
    path = args.rom_directory / name
    if not path.is_file() or path.stat().st_size != 16384:
        parser.error(f"Supply a permitted, matching 16 KiB {name}; no ROM is bundled or fetched.")
    firmware[key] = base64.b64encode(path.read_bytes()).decode()

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="batoco-bbc-real-") as temp:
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
            remote, errors = [], []
            page.on("pageerror", lambda e: errors.append(str(e)))
            def local_only(route):
                if route.request.url.startswith(base):
                    route.continue_()
                else:
                    remote.append(route.request.url)
                    route.abort()
            page.route("**/*", local_only)
            page.goto(base, wait_until="networkidle")
            evidence = page.evaluate("""async firmware => {
              const {prepareBbcModelB} = await import('./assets/bbc-loader.js');
              const decode = s => Uint8Array.from(atob(s),c=>c.charCodeAt(0));
              const catalog = await(await fetch('api.php?action=catalog')).json();
              const source='10 MODE 7\\n20 S=0:FOR I=1 TO 5:S=S+I:NEXT\\n'+
                '30 IF S<>15 THEN PRINT "FAIL":END\\n40 PRINT "BBC PASS ";S\\n'+
                '50 ?&4000=123\\n60 END\\n'+
                Array.from({length:60},(_,i)=>`${100+i*10} REM MULTI BLOCK TAPE TEST\\n`).join('');
              const built = await(await fetch('api.php?action=convert',{method:'POST',
                headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'BBCMICRO',format:'bbc',filename:'real.bas',source})})).json();
              if(!built.ok)throw Error(JSON.stringify(built));
              const bytes=decode(built.runProgram.data);
              const m=await prepareBbcModelB({programBytes:bytes,
                firmware:Object.fromEntries(Object.entries(firmware).map(([k,v])=>[k,decode(v)]))});
              let output='';
              const capture=m.cpu.debugInstruction.add(address=>{
                const wrch=m.cpu.readmem(0x20e)|(m.cpu.readmem(0x20f)<<8);
                if(address===wrch)output+=String.fromCharCode(m.cpu.a);
                return false;
              });
              try {
                for(let frame=0;frame<1000;frame++) {
                  m.tick();
                  if(m.cpu.readmem(0x4000)===123 && /BBC PASS\\s+15/.test(output)) break;
                }
                if(m.cpu.readmem(0x4000)!==123 || !/BBC PASS\\s+15/.test(output))
                  throw Error('Real BASIC did not execute correctly: '+JSON.stringify(output));
                const loaded=m.cpu.ramRomOs.slice(0x1900,0x1900+bytes.length);
                if(!loaded.every((b,i)=>b===bytes[i]))throw Error('Native program changed');
                if(!m.pixels.some(pixel=>(pixel&0xffffff)!==0))throw Error('Framebuffer remained blank');
                return {model:m.model,page:m.cpu.readmem(0x18)<<8,bytes:bytes.length,
                  marker:m.cpu.readmem(0x4000),output:output.replace(/[^\\x20-\\x7e\\r\\n]/g,'')};
              } finally {capture.remove();m.exit();}
            }""", firmware)
            assert evidence["model"] == "bbc-model-b-os12-basic2"
            assert evidence["page"] == 0x1900
            # Exercise the shipped editor, not just the loader helper.
            page.select_option("#machineSelect", "BBCMICRO")
            page.locator("#source").fill(
                '10 MODE 7\n20 S=0:FOR I=1 TO 5:S=S+I:NEXT\n'
                '30 IF S<>15 THEN PRINT "FAIL":END\n40 PRINT "BBC PASS ";S\n'
                '50 ?&4000=123\n60 END\n')
            page.locator("#romManageButton").click()
            for key, role in [("os", "bbcbos12"), ("basic", "bbcbbasic2")]:
                page.wait_for_function(
                    "(role) => document.querySelector('#romDialog[open]') && "
                    "document.querySelector('#romDialogTitle').textContent.includes(role)",
                    arg="OS 1.2" if key == "os" else "BASIC II")
                assert page.locator("#savedRomSelect option").count() == 0
                page.locator("#romInput").set_input_files({
                    "name": f"{role}.rom", "mimeType": "application/octet-stream",
                    "buffer": base64.b64decode(firmware[key])})
            page.locator("#romDialog").wait_for(state="hidden")
            page.locator("#runButton").click()
            page.wait_for_function("document.querySelector('#outputTitle').textContent.includes('Model B started')")
            canvas = page.frame_locator("#emulatorHost iframe").locator("canvas")
            assert canvas.evaluate("(c)=>c.ownerDocument.activeElement===c")
            page.wait_for_timeout(600)
            before_input = canvas.evaluate("(c)=>c.toDataURL()")
            for key in ["p", "r", "i", "n", "t", "Space", "7", "Enter"]:
                canvas.press(key, delay=100)
            page.wait_for_timeout(300)
            assert canvas.evaluate("(c)=>c.toDataURL()") != before_input
            screenshot = ROOT / "generated-artifacts/bbc-model-b-run.png"
            screenshot.parent.mkdir(exist_ok=True)
            canvas.screenshot(path=str(screenshot))
            page.locator("#emulatorClose").click()
            page.locator("#emulatorHost iframe").wait_for(state="detached")
            # A fresh page must offer each saved role, never the other 16 KiB ROM.
            page.reload(wait_until="networkidle")
            page.select_option("#machineSelect", "BBCMICRO")
            page.locator("#romManageButton").click()
            for role in ["bbcbos12", "bbcbbasic2"]:
                page.wait_for_function(
                    "(role)=>document.querySelector('#savedRomSelect').options.length===1 && "
                    "document.querySelector('#savedRomSelect').value.split('/').pop().startsWith(role+'-')", arg=role)
                page.locator("#romUseButton").click()
            page.locator("#romDialog").wait_for(state="hidden")
            page.locator("#runButton").click()
            page.wait_for_function("document.querySelector('#outputTitle').textContent.includes('Model B started')")
            page.locator("#emulatorClose").click()
            page.locator("#emulatorHost iframe").wait_for(state="detached")
            # Closing while real firmware is booting must cancel startup cleanly.
            page.locator("#runButton").click()
            page.wait_for_selector("#emulatorHost iframe")
            page.locator("#emulatorClose").click()
            page.locator("#emulatorHost iframe").wait_for(state="detached")
            assert not errors, errors
            assert not remote, remote
            print(evidence)
            browser.close()
    finally:
        server.terminate()
        server.wait()
print("Real BATOCO BASIC II and editor Run passed: Model B only; role upload/reuse, focused keyboard, offline subfolder, close/reopen and boot cancellation. No proof for Model A, Master or Electron.")
