"""Offline Master firmware-role, paired-output, subfolder and iframe checks.

Uses synthetic firmware only. It does not prove Master BASIC IV execution.
"""
from pathlib import Path
import base64
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def synthetic_firmware():
    mos = bytearray([0xEA] * 16384)
    code = [0xA9, 0x00, 0x8D, 0x0E, 0x02, 0xA9, 0xC1, 0x8D, 0x0F, 0x02]
    for character in b"BASIC IV>":
        code.extend([0xA9, character, 0x20, 0x00, 0xC1])
    loop = len(code)
    code.extend([0x4C, loop & 0xFF, (loop >> 8) + 0xC0])
    mos[:len(code)] = code
    mos[0x2000:0x2007] = b"OS 3.20"
    mos[0x100] = 0x60
    mos[0x3FFA:0x4000] = bytes([0x00, 0xC0, 0x00, 0xC0, 0x00, 0xC0])

    basic = bytearray([0x42] * 16384)
    basic[:9] = bytes([0xC9, 0x01, 0xF0, 0x27, 0x60, 0xEA, 0x60, 0x0E, 0x04])
    basic[9:14] = b"BASIC"
    terminal = bytearray([0x54] * 16384)
    terminal[0x100:0x108] = b"TERMINAL"
    dfs = bytearray([0x44] * 16384)
    dfs[0x100:0x103] = b"DFS"
    return {"mos": bytes(mos), "terminal": bytes(terminal), "basic": bytes(basic), "dfs": bytes(dfs)}


def synthetic_dfs_disk():
    disk = bytearray(100 * 1024)
    disk[0:8] = b"TESTDISK"
    disk[256:264] = b"TESTDISK"
    disk[8:15] = b"DEMO   "
    disk[15] = ord("$")
    disk[511] = 1 << 3
    return bytes(disk)


with tempfile.TemporaryDirectory(prefix="batoco-bbc-master-") as temp:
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
            result = page.evaluate("""async () => {
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const master = catalog.machines.find(item => item.id === 'BBCMASTER');
              const {findRunAdapter} = await import('./assets/emulator-adapters.js');
              const {firmwareProfiles} = await import('./assets/firmware-profiles.js');
              const roles = firmwareProfiles.BBCMASTER.map(item => [item.role, item.key, item.title, item.bytes]);
              if (JSON.stringify(roles) !== JSON.stringify([
                ['bbcmastermos320','mos','BBC Master 128 MOS 3.20 ROM',16384],
                ['bbcmasterterminal','terminal','BBC Master Terminal ROM — slot F',16384],
                ['bbcmasterbasic4','basic','BBC Master BASIC IV ROM — slot C',16384],
                ['bbcmasterdfs','dfs','BBC Master 1770 DFS ROM — slot 9',16384]
              ])) throw Error('Master MOS, Terminal, BASIC IV and DFS must have separately labelled roles');
              if (master.runCoverage.status !== 'available' || master.runAdapters.length !== 1 ||
                  !findRunAdapter(master, 'bbc')) throw Error('Master Run must expose only its verified adapter');
              const response = await fetch('api.php?action=convert', {
                method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'BBCMASTER',format:'bbc',filename:'master-test.bas',
                  source:'10 MODE 7\\n20 PRINT "MASTER DOWNLOAD"\\n'})
              });
              const built = await response.json();
              if (!built.ok || !built.runTape?.data) throw Error(JSON.stringify(built));
              return {roles,built};
            }""")
            built = result["built"]
            assert built["artifacts"] == ["master-test.bbc", "master-test.uef"]
            with __import__("zipfile").ZipFile(
                __import__("io").BytesIO(base64.b64decode(built["data"]))
            ) as archive:
                assert archive.testzip() is None
                native = archive.read("master-test.bbc")
                cassette = archive.read("master-test.uef")
                assert cassette.startswith(b"UEF File!\x00")
                assert cassette == base64.b64decode(built["runTape"]["data"])

            page.select_option("#machineSelect", "BBCMASTER")
            assert not page.locator("#runButton").is_disabled()
            requirement = page.locator("#runRequirement").inner_text()
            assert all(role in requirement for role in ("MOS 3.20", "Terminal ROM", "BASIC IV", "1770 DFS"))
            page.locator("#romManageButton").click()
            fake_roms = synthetic_firmware()
            for role, title, key in [
                ("bbcmastermos320", "MOS 3.20", "mos"),
                ("bbcmasterterminal", "Terminal", "terminal"),
                ("bbcmasterbasic4", "BASIC IV", "basic"),
                ("bbcmasterdfs", "DFS", "dfs"),
            ]:
                page.wait_for_function(
                    "(text) => document.querySelector('#romDialog[open]') && "
                    "document.querySelector('#romDialogTitle').textContent.includes(text)",
                    arg=title)
                page.locator("#romInput").set_input_files({
                    "name": f"{role}.rom", "mimeType": "application/octet-stream",
                    "buffer": fake_roms[key]})
                page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
                page.locator("#romUseButton").click()
            page.locator("#romDialog").wait_for(state="hidden")
            saved = sorted(path.name for path in (app / "roms/bbc-master-128").glob("*.rom"))
            assert len(saved) == 4 and any(name.startswith("bbcmastermos320-") for name in saved), saved
            assert any(name.startswith("bbcmasterterminal-") for name in saved), saved
            assert any(name.startswith("bbcmasterbasic4-") for name in saved), saved
            assert any(name.startswith("bbcmasterdfs-") for name in saved), saved
            for role in ("bbcmastermos320", "bbcmasterterminal", "bbcmasterbasic4", "bbcmasterdfs"):
                listing = page.evaluate("""async role => (await (await fetch(
                  'api.php?action=roms&role=' + role)).json()).roms""", role)
                assert len(listing) == 1 and listing[0]["machine"] == "bbc-master-128"
                assert listing[0]["role"] == role
            page.reload(wait_until="networkidle")
            page.select_option("#machineSelect", "BBCMASTER")
            page.locator("#romManageButton").click()
            for title, role in [
                ("MOS 3.20", "bbcmastermos320"), ("Terminal", "bbcmasterterminal"),
                ("BASIC IV", "bbcmasterbasic4"), ("DFS", "bbcmasterdfs")
            ]:
                page.wait_for_function(
                    "(text) => document.querySelector('#romDialog[open]') && "
                    "document.querySelector('#romDialogTitle').textContent.includes(text)",
                    arg=title)
                page.wait_for_function("document.querySelector('#savedRomSelect').options.length === 1")
                assert page.locator("#savedRomSelect option").count() == 1
                assert page.locator("#savedRomSelect").input_value().split("/")[-1].startswith(role + "-")
                page.locator("#romUseButton").click()
            page.locator("#romDialog").wait_for(state="hidden")
            assert page.locator("#runUefButton").is_visible()
            assert page.locator("#runDfsButton").is_visible()

            page.locator("#runButton").click()
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('BBC Master 128 started') || "
                "document.querySelector('#outputTitle').textContent.includes('Run failed')",
                timeout=20000)
            assert "BBC Master 128 started" in page.locator("#outputTitle").inner_text(), \
                page.locator("#diagnostics").inner_text()
            generated_frame = page.locator("#emulatorHost iframe")
            assert "/emulator/bbc-master/index.html" in generated_frame.get_attribute("src")
            page.locator("#emulatorClose").click()
            page.locator("#emulatorDialog").wait_for(state="hidden")

            page.locator("#masterUefInput").set_input_files({
                "name": "user-master.uef",
                "mimeType": "application/octet-stream",
                "buffer": base64.b64decode(built["runTape"]["data"])
            })
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('BBC Master 128 started') || "
                "document.querySelector('#outputTitle').textContent.includes('UEF Run failed')",
                timeout=20000)
            assert "BBC Master 128 started" in page.locator("#outputTitle").inner_text(), \
                page.locator("#diagnostics").inner_text()
            custom_frame = page.locator("#emulatorHost iframe")
            assert "/emulator/bbc-master/index.html" in custom_frame.get_attribute("src")
            page.locator("#emulatorClose").click()
            page.locator("#emulatorDialog").wait_for(state="hidden")

            page.locator("#masterDfsInput").set_input_files({
                "name": "invalid.ssd",
                "mimeType": "application/octet-stream",
                "buffer": bytes(100 * 1024)
            })
            page.wait_for_function("document.querySelector('#outputTitle').textContent.includes('DFS Run failed')")
            assert not page.locator("#masterDfsDialog").is_visible()

            disk_image = synthetic_dfs_disk()
            page.locator("#masterDfsInput").set_input_files({
                "name": "user-master.ssd",
                "mimeType": "application/octet-stream",
                "buffer": disk_image
            })
            page.locator("#masterDfsDialog").wait_for(state="visible")
            assert "does not record file types" in page.locator("#masterDfsNotice").inner_text()
            assert page.locator("#masterDfsProgram option").all_text_contents() == ["$.DEMO"]
            page.select_option("#masterDfsProgram", "$.DEMO")
            page.locator("#masterDfsRun").click()
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('BBC Master 128 started') || "
                "document.querySelector('#outputTitle').textContent.includes('DFS Run failed')",
                timeout=30000)
            assert "BBC Master 128 started" in page.locator("#outputTitle").inner_text(), \
                page.locator("#diagnostics").inner_text()
            disk_frame = page.locator("#emulatorHost iframe")
            assert "/emulator/bbc-master/index.html" in disk_frame.get_attribute("src")
            page.locator("#emulatorClose").click()
            page.locator("#emulatorDialog").wait_for(state="hidden")

            # Browser-only synthetic firmware emits BASIC IV at the Master OSWRCH
            # vector. This tests the distinct iframe lifecycle, not real BASIC.
            assert page.evaluate("""async ({programData, diskData}) => {
              const {runLocalMachine} = await import('./assets/local-machine-adapter.js');
              const decode = value => Uint8Array.from(atob(value), c => c.charCodeAt(0));
              const mos = new Uint8Array(16384).fill(0xea);
              mos.set(new TextEncoder().encode('OS 3.20'),0x2000);
              const code = [0xa9,0x00,0x8d,0x0e,0x02,0xa9,0xc1,0x8d,0x0f,0x02];
              for (const ch of 'BASIC IV>') code.push(0xa9,ch.charCodeAt(0),0x20,0x00,0xc1);
              const loop = code.length;
              code.push(0x4c,loop&255,(loop>>8)+0xc0);
              mos.set(code); mos[0x100]=0x60;
              mos.set([0x00,0xc0,0x00,0xc0,0x00,0xc0],0x3ffa);
              const basic=new Uint8Array(16384).fill(0x42);
              basic.set([0xc9,1,0xf0,0x27,0x60,0xea,0x60,0x0e,4]);
              basic.set(new TextEncoder().encode('BASIC'),9);
              const terminal=new Uint8Array(16384).fill(0x54);
              terminal.set(new TextEncoder().encode('TERMINAL'),0x100);
              const dfs=new Uint8Array(16384).fill(0x44);
              dfs.set(new TextEncoder().encode('DFS'),0x100);
              const firmware={mos,basic,terminal,dfs};
              const host=document.createElement('div');document.body.append(host);
              const options={host,id:'BBCMASTER',format:'uef',runner:'bbc-master',
                title:'BBC Master 128',firmware,programBytes:decode(programData)};
              for(let attempt=0;attempt<2;attempt++) {
                const instance=await runLocalMachine(options);
                const frame=host.querySelector('iframe');
                if(!frame.src.includes('/emulator/bbc-master/index.html'))
                  throw Error('Master used the Model B runner');
                const canvas=frame.contentDocument.querySelector('canvas');
                if(frame.contentDocument.activeElement!==canvas)throw Error('Master keyboard not focused');
                instance.exit();
                if(host.children.length)throw Error('Master runner not removed on close');
              }
              const diskOptions={...options,format:'dfs',programBytes:decode(diskData),
                programFilename:'user-master.ssd',diskProgram:'$.DEMO'};
              const diskInstance=await runLocalMachine(diskOptions);
              if(!host.querySelector('iframe'))throw Error('DFS runner iframe was not mounted');
              diskInstance.exit();
              if(host.children.length)throw Error('DFS runner was not removed on close');
              const controller=new AbortController();
              const pending=runLocalMachine({...diskOptions,signal:controller.signal});
              controller.abort();
              try{await pending;throw Error('Master startup cancellation ignored');}
              catch(error){if(error.name!=='AbortError')throw error;}
              host.remove();return true;
            }""", {"programData": built["runTape"]["data"],
                     "diskData": base64.b64encode(disk_image).decode("ascii")})
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        server.terminate()
        server.wait()

print("BBC Master offline checks passed: separate firmware storage/persistence, unchanged paired outputs, user-selected cassette and DFS file loading, exact-model gate, local subfolder assets and isolated runner lifecycle. NOT BASIC IV execution proof.")
