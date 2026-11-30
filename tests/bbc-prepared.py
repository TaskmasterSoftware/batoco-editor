"""Offline browser/API checks for BBC Model B. Uses NO Acorn ROMs."""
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


def check(base, page):
    result = page.evaluate("""async () => {
      const catalog = await (await fetch('api.php?action=catalog')).json();
      const ids = ['BBCMODELA'];
      const {findRunAdapter} = await import('./assets/emulator-adapters.js');
      const {firmwareProfiles} = await import('./assets/firmware-profiles.js');
      for (const id of ids) {
        const machine = catalog.machines.find(m => m.id === id);
        if (machine.runAdapters.length || findRunAdapter(machine,'bbc'))
          throw Error('Unverified model advertised Run: ' + id);
      }
      const electron=catalog.machines.find(m=>m.id==='ELECTRON');
      if(electron.runAdapters.length!==1 ||
        findRunAdapter(electron,'bbc')?.model!=='electron-os-basic2')
        throw Error('Electron must use its separately verified hardware adapter');
      const bbc=catalog.machines.find(m=>m.id==='BBCMICRO');
      if(!findRunAdapter(bbc,'bbc') || findRunAdapter(bbc,'uef'))
        throw Error('Model B native Run gate is incorrect');
      const master=catalog.machines.find(m=>m.id==='BBCMASTER');
      if(master.runCoverage.status!=='available' ||
        findRunAdapter(master,'bbc')?.model!=='bbc-master128-mos320-basic4' ||
        firmwareProfiles.BBCMASTER.length!==4)
        throw Error('Master must use its separately verified four-ROM Run path');
      const response = await fetch('api.php?action=convert', {
        method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
        body: JSON.stringify({machine:'BBCMICRO',format:'bbc',filename:'bbc-test.bas',
          source:'10 MODE 7\\n20 S=0:FOR I=1 TO 5:S=S+I:NEXT\\n30 IF S=15 THEN PRINT "BBC PASS"\\n40 ?&4000=123\\n50 END'})
      });
      const built = await response.json();
      if (!built.ok || !built.runProgram?.data) throw Error(JSON.stringify(built));
      const {inspectBbcProgram} = await import('./assets/bbc-loader.js');
      inspectBbcProgram(Uint8Array.from(atob(built.runProgram.data),c=>c.charCodeAt(0)));
      return {built, profiles:firmwareProfiles.BBCMICRO};
    }""")
    built = result["built"]
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(built["data"]))) as archive:
        assert len(archive.namelist()) == 2
        bbc = next(n for n in archive.namelist() if n.endswith(".bbc"))
        uef = next(n for n in archive.namelist() if n.endswith(".uef"))
        assert archive.read(bbc) == base64.b64decode(built["runProgram"]["data"])
        assert archive.read(uef).startswith(b"UEF File!\x00")
        assert archive.testzip() is None
    roles = [p["role"] for p in result["profiles"]]
    assert roles == ["bbcbos12", "bbcbbasic2"]
    page.select_option("#machineSelect", "BBCMICRO")
    assert page.locator("#runButton").is_enabled()
    assert "OS 1.2" in page.locator("#runRequirement").inner_text()
    page.locator("#romManageButton").click()
    page.wait_for_selector("#romDialog[open]")
    assert "OS 1.2" in page.locator("#romDialogTitle").inner_text()
    page.locator("#romInput").set_input_files(
        {"name": "wrong.rom", "mimeType": "application/octet-stream", "buffer": bytes(8192)})
    assert "16 KiB" in page.locator("#romStatus").inner_text()
    page.locator("#romInput").set_input_files(
        {"name": "synthetic-test.rom", "mimeType": "application/octet-stream", "buffer": bytes(16384)})
    page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
    page.locator("#romUseButton").click()
    page.wait_for_function("document.querySelector('#romDialogTitle').textContent.includes('BASIC II')")
    assert page.locator("#savedRomSelect option").count() == 0, "OS file offered for BASIC"
    page.locator("#romClose").click()
    page.locator("#romDialog").wait_for(state="hidden")
    assert len(list((Path(page.app) / "roms/bbc-model-b").glob("bbcbos12-*.rom"))) == 1
    # Isolated runner lifecycle with test-only firmware jumping to the editor
    # loop. It does NOT implement BASIC and cannot establish compatibility.
    assert page.evaluate("""async () => {
      const {runLocalMachine} = await import('./assets/local-machine-adapter.js');
      const catalog=await(await fetch('api.php?action=catalog')).json();
      const built=await(await fetch('api.php?action=convert',{method:'POST',
        headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
        body:JSON.stringify({machine:'BBCMICRO',format:'bbc',filename:'x.bas',source:'10 PRINT "X"'})})).json();
      const os=new Uint8Array(16384).fill(0xea);
      os.set([0x4c,0x81,0xe5]); os.set([0x4c,0x81,0xe5],0x2581);
      os.set([0,0xc0,0,0xc0,0,0xc0],0x3ffa);
      const firmware={os,basic:new Uint8Array(16384).fill(255)};
      const host=document.createElement('div');document.body.append(host);
      const options={host,id:'BBCMICRO',format:'bbc',runner:'bbc',title:'BBC Model B',
        firmware,programBytes:Uint8Array.from(atob(built.runProgram.data),c=>c.charCodeAt(0))};
      for(let i=0;i<2;i++) {
        const instance=await runLocalMachine(options);
        const frame=host.querySelector('iframe');
        const canvas=frame.contentDocument.querySelector('canvas');
        if(frame.contentDocument.activeElement!==canvas)throw Error('Keyboard not focused');
        instance.exit();if(host.children.length)throw Error('Runner not removed');
      }
      const controller=new AbortController();
      const pending=runLocalMachine({...options,signal:controller.signal});
      controller.abort();
      try{await pending;throw Error('Cancellation ignored');}catch(e){if(e.name!=='AbortError')throw e;}
      host.remove();return true;
    }""")


with tempfile.TemporaryDirectory(prefix="batoco-bbc-") as temp:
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
            page.on("pageerror", lambda e: errors.append(str(e)))
            def local_only(route):
                if route.request.url.startswith(base):
                    route.continue_()
                else:
                    remote.append(route.request.url)
                    route.abort()
            page.route("**/*", local_only)
            page.goto(base, wait_until="networkidle")
            check(base, page)
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        server.terminate()
        server.wait()
print("BBC integration: paired downloads, native payload, ROM role isolation, exact-model gates, subfolder/offline assets and lifecycle passed. NOT BASIC execution proof.")
