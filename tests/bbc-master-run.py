"""Real BBC Master 128 BASIC IV test. No firmware is bundled or downloaded.

python tests/bbc-master-run.py --mos-rom /outside/mos3.20.rom \
  --terminal-rom /outside/terminal.rom --basic4-rom /outside/basic4.rom \
  --dfs-rom /outside/dfs.rom --permission-note "Permission for emulator testing"
All four source images must be separate 16 KiB files outside the project.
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

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--mos-rom", required=True, type=Path, help="Permitted 16 KiB Master MOS 3.20 image")
parser.add_argument("--terminal-rom", required=True, type=Path, help="Permitted 16 KiB Master Terminal image")
parser.add_argument("--basic4-rom", required=True, type=Path, help="Permitted 16 KiB Master BASIC IV image")
parser.add_argument("--dfs-rom", required=True, type=Path, help="Permitted 16 KiB Master 1770 DFS image")
parser.add_argument("--permission-note", required=True,
                    help="Confirm permission to use all four images for this emulator test")
args = parser.parse_args()
if not args.permission_note.strip():
    parser.error("--permission-note must not be empty")

firmware = {}
for key, path in (
    ("mos", args.mos_rom), ("terminal", args.terminal_rom),
    ("basic", args.basic4_rom), ("dfs", args.dfs_rom)
):
    resolved = path.resolve(strict=True)
    if ROOT == resolved or ROOT in resolved.parents:
        parser.error(f"{key} ROM must remain outside the project and source control")
    data = resolved.read_bytes()
    if len(data) != 16384:
        parser.error(f"{key} ROM must be exactly 16 KiB; no combined or guessed layout is accepted")
    firmware[key] = base64.b64encode(data).decode("ascii")

source = '''10 MODE 7
20 S=0:FOR I=1 TO 5:S=S+I:NEXT
30 IF S<>15 THEN PRINT "ARITH FAIL":END
40 PRINT "MASTER BASIC IV PASS ";S
50 ?&4000=123
60 IF ?&4000<>123 THEN PRINT "RAM FAIL":END
70 END'''

with tempfile.TemporaryDirectory(prefix="batoco-bbc-master-real-") as temp:
    app = Path(temp) / "editor"
    shutil.copytree(ROOT / "batoco-editor", app,
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM", "*.bin", "*.BIN"))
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
            evidence = page.evaluate("""async ({source, encodedFirmware}) => {
              const {prepareBbcMaster} = await import('./assets/bbc-master-loader.js');
              const {BBC, stringToBBCKeys} = await import('./third-party/jsbeeb/src/utils.js');
              const decode = value => Uint8Array.from(atob(value), c => c.charCodeAt(0));
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const built = await (await fetch('api.php?action=convert', {
                method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'BBCMASTER',format:'bbc',filename:'master-proof.bas',source})
              })).json();
              if (!built.ok || !built.runTape?.data) throw Error(JSON.stringify(built));
              const bytes = decode(built.runTape.data);
              const firmware = Object.fromEntries(Object.entries(encodedFirmware)
                .map(([key,value]) => [key,decode(value)]));
              const machine = await prepareBbcMaster({id:'BBCMASTER',firmware,tapeBytes:bytes});
              if (!machine.cpu.model.isMaster || machine.cpu.model.nmos ||
                  machine.cpu.model._cpuModel !== 2 || machine.cpu.model.os.length !== 0)
                throw Error('The run did not use the exact Master MOS 3.20 / CMOS 65C12 profile');
              for (const [key,slot] of [['terminal',15],['basic',12],['dfs',9]]) {
                const actual = machine.cpu.ramRomOs.slice(
                  machine.cpu.romOffset + slot * 16384,
                  machine.cpu.romOffset + (slot + 1) * 16384);
                if (!actual.every((byte,index) => byte === firmware[key][index]))
                  throw Error('Master ' + key + ' ROM is not installed in slot ' + slot);
              }
              const output = [];
              const capture = machine.cpu.debugInstruction.add(address => {
                const wrch = machine.cpu.readmem(0x20e) | (machine.cpu.readmem(0x20f) << 8);
                if (address === wrch) output.push(machine.cpu.a & 0xff);
                return false;
              });
              const text = () => String.fromCharCode(...output.filter(byte => byte >= 0x20 && byte <= 0x7e));
              try {
                for (let frame=0; frame<1800; frame++) {
                  machine.tick();
                  if (machine.cpu.readmem(0x4000) === 123 && text().includes('MASTER BASIC IV PASS')) break;
                }
                if (!machine.loaded || !machine.started || !machine.cpu.acia.tape ||
                    machine.cpu.readmem(0x4000) !== 123 || !text().includes('MASTER BASIC IV PASS'))
                  throw Error('Real Master BASIC IV did not run the BATOCO program: ' + text());
                if (!machine.pixels.some(pixel => (pixel & 0xffffff) !== 0))
                  throw Error('The Master framebuffer remained blank');
                for (let frame=0; frame<400 && !/>\\s*$/.test(text()); frame++) machine.tick();
                if (!/>\\s*$/.test(text()))
                  throw Error('BASIC IV did not return to its prompt after the BATOCO program: ' + text());
                const beforeEdit = text();
                output.length = 0;
                for (const key of stringToBBCKeys('EDIT 40\\n')) {
                  if (key === BBC.SHIFT || key === BBC.CAPSLOCK) {
                    machine.cpu.sysvia.keyToggleRaw(key);
                    machine.tick(120000);
                  } else {
                    machine.cpu.sysvia.keyDownRaw(key);
                    machine.tick(120000);
                    machine.cpu.sysvia.keyUpRaw(key);
                    machine.tick(120000);
                  }
                }
                for (let frame=0; frame<100; frame++) {
                  machine.tick();
                  if (text().includes('MASTER BASIC IV PASS')) break;
                }
                const editOutput = text();
                if (!beforeEdit.includes('MASTER BASIC IV PASS') ||
                    !editOutput.includes('EDIT 40') || />\\s*$/.test(editOutput) ||
                    /MISTAKE|SYNTAX ERROR/i.test(editOutput))
                  throw Error('BASIC IV EDIT did not enter the line editor: ' + editOutput);
                return {
                  model:machine.model,
                  cpu:machine.cpu.model._cpuModel,
                  master:machine.cpu.model.isMaster,
                  cassetteMounted:machine.cpu.acia.tape !== null,
                  marker:machine.cpu.readmem(0x4000),
                  output:beforeEdit + '\\n' + editOutput,
                  editOutput
                };
              } finally { capture.remove(); machine.exit(); }
            }""", {"source": source, "encodedFirmware": firmware})
            assert evidence["model"] == "bbc-master128-mos320-basic4"
            assert evidence["cpu"] == 2 and evidence["master"] is True
            assert evidence["cassetteMounted"] and evidence["marker"] == 123
            assert "MASTER BASIC IV PASS" in evidence["output"]
            assert "EDIT 40" in evidence["editOutput"]
            assert not evidence["editOutput"].rstrip().endswith(">")
            assert not any(word in evidence["output"].upper() for word in ("MISTAKE", "SYNTAX ERROR"))
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        server.terminate()
        server.wait()

print("Real Master BASIC IV BATOCO execution from UEF cassette, EDIT line editor, MOS/Terminal/BASIC/DFS layout and framebuffer checks passed.")
