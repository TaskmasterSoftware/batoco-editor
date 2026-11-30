"""Offline, firmware-backed CPC tests. No ROMs are bundled or fetched.

Usage: python tests/cpc-run.py DIRECTORY
DIRECTORY must contain permitted, unmodified cpc464.rom (32 KiB), plus
cpc664.rom and cpc6128.rom. Disk-model images may be OS+BASIC (32 KiB) with
one shared amsdos.rom (16 KiB), or OS+BASIC+AMSDOS (48 KiB) each.
See CPC-ROM-TESTING.md for rights, provenance and verification scope.
"""
from pathlib import Path
import base64
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2:
    raise SystemExit(__doc__)
romdir = Path(sys.argv[1])
raw_images = {name: (romdir / (name + ".rom")).read_bytes()
              for name in ["cpc464", "cpc664", "cpc6128"]}
assert len(raw_images["cpc464"]) == 32768, "cpc464.rom must contain OS+BASIC (32 KiB)"
firmware_by_model = {
    "CPC464": {"os": raw_images["cpc464"][:16384], "basic": raw_images["cpc464"][16384:]}
}
shared_amsdos = (romdir / "amsdos.rom").read_bytes() if (romdir / "amsdos.rom").is_file() else None
if shared_amsdos is not None:
    assert len(shared_amsdos) == 16384, "amsdos.rom must contain exactly 16 KiB"
for model in ["CPC664", "CPC6128"]:
    data = raw_images[model.lower()]
    assert len(data) in (32768, 49152), f"{model.lower()}.rom must contain 32 or 48 KiB"
    disk_rom = data[32768:] if len(data) == 49152 else shared_amsdos
    assert disk_rom is not None, f"{model.lower()}.rom needs an appended AMSDOS image or shared amsdos.rom"
    firmware_by_model[model] = {
        "os": data[:16384], "basic": data[16384:32768], "amsdos": disk_rom
    }
amsdos_for_cpc464 = shared_amsdos or next(
    (raw_images[model.lower()][32768:] for model in ["CPC664", "CPC6128"]
     if len(raw_images[model.lower()]) == 49152),
    None,
)
assert amsdos_for_cpc464 is not None, "CPC464 DDI-1 testing needs a permitted 16 KiB AMSDOS ROM"
disk_firmware_by_model = {
    model: ({**firmware, "amsdos": amsdos_for_cpc464} if model == "CPC464" else firmware)
    for model, firmware in firmware_by_model.items()
}

with tempfile.TemporaryDirectory(prefix="batoco-cpc-") as temp:
    app = Path(temp) / "editor"
    shutil.copytree(ROOT / "batoco-editor", app,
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
            page = browser.new_page()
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
            for id in ["CPC464", "CPC664", "CPC6128"]:
                firmware = firmware_by_model[id]
                encoded = {key: base64.b64encode(data).decode()
                           for key, data in firmware.items()}
                disk_firmware = disk_firmware_by_model[id]
                encoded_disk_firmware = {key: base64.b64encode(data).decode()
                                         for key, data in disk_firmware.items()}
                result = page.evaluate("""async ({id, firmware, encodedDiskFirmware}) => {
                  const decode = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
                  const catalog = await (await fetch('api.php?action=catalog')).json();
                  const source = '10 MODE 1:CLS\\n' +
                    (id==='CPC464' ? '' : '15 FILL 2:FRAME:CLS\\n') +
                    '20 S=0:FOR I=1 TO 5:S=S+I:NEXT I\\n30 IF S<>15 THEN PRINT "FAIL":END\\n40 SOUND 1,100,100\\n50 PRINT "CPC PASS";S\\n60 POKE &9000,123\\n70 GOTO 40\\n' +
                    Array.from({length:80},(_,i)=>`${100+i*10} REM ${'CASSETTE BLOCK TEST '.repeat(4)}\\n`).join('');
                  const built = await (await fetch('api.php?action=convert', {
                    method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                    body:JSON.stringify({machine:id,format:'cdt',filename:'cpc-test.bas',source})
                  })).json();
                  if (!built.ok) throw Error(JSON.stringify(built));
                  const {prepareMachineProgram} = await import('./assets/prepared-machine-loader.js');
                  const {inspectCpcTape,inspectCpcDisk} = await import('./assets/cpc-loader.js');
                  const bytes=decode(built.data), cassetteOriginal=bytes.slice(), wrapped=new Uint8Array(bytes.length+10);
                  wrapped.set(bytes,5);
                  inspectCpcTape(wrapped.subarray(5,-5));
                  for(const bad of [bytes.slice(0,12),bytes.slice(0,-1),new Uint8Array(20)]) {
                    let rejected=false;try{inspectCpcTape(bad);}catch{rejected=true;}
                    if(!rejected)throw Error('Malformed cassette accepted');
                  }
                  const adapters=Object.fromEntries(catalog.machines.find(m=>m.id===id).runAdapters.map(a=>[a.format,a.model]));
                  if(adapters.cdt!==id.toLowerCase() || adapters.dsk!==id.toLowerCase())
                    throw Error('Catalog advertised an incorrect CPC Run model/format');
                  if(id==='CPC464') {
                    let diskRejected=false;
                    try { await prepareMachineProgram({id,format:'dsk',programBytes:new Uint8Array(194816)}); }
                    catch(e) { diskRejected=/select the optional DDI-1/.test(e.message); }
                    if(!diskRejected)throw Error('CPC464 incorrectly accepted disk Run without selecting DDI-1');
                  }
                  const controller=new AbortController(); controller.abort();
                  let aborted=false;
                  try { await prepareMachineProgram({id,format:'cdt',signal:controller.signal}); }
                  catch(e){aborted=e.name==='AbortError';}
                  if(!aborted)throw Error('Cancellation ignored');
                  const prepared = await prepareMachineProgram({id,format:'cdt',
                    firmware:Object.fromEntries(Object.entries(firmware).map(([k,v])=>[k,decode(v)])),
                    programBytes:decode(built.data)});
                  let cassetteResult;
                  try {
                    const m=prepared.machine;
                    let screen='', soundSamples=0, soundPeak=0;
                    const pushSample=m.audio.pushSample.bind(m.audio);
                    m.audio.pushSample=(left,right)=>{
                      soundSamples++;
                      soundPeak=Math.max(soundPeak,Math.abs(left),Math.abs(right));
                      pushSample(left,right);
                    };
                    for(let frame=0;frame<1600;frame++) {
                      m.tick();
                      if(frame%20===0) {
                        screen=m.ocrScreenStyled().text;
                        if(screen.includes('CPC PASS') && soundPeak>0) break;
                      }
                    }
                    if(bytes.some((v,i)=>v!==cassetteOriginal[i]))
                      throw Error('Run changed the download cassette');
                    cassetteResult={model:m.model,config:m.config,hasFdc:m.hasFdc,screen,soundSamples,soundPeak,
                      listing:m.services.inspect.basicListing(),
                      marker:m.memory.ramSnapshot()[0x9000],tape:m.tape.position,
                      pc:m.cpu.pc, bytes:built.data};
                  } finally { prepared.exit(); }
                  {
                    const diskCases=[
                      {input:'Space Name.bas',download:'Space Name.dsk',entry:'SPACE_NA'},
                      {input:'CPC.Dot-Test.bas',download:'CPC.Dot-Test.dsk',entry:'CPC_DOT-'},
                      {input:'CPC-LONGER-PROGRAM.bas',download:'CPC-LONGER-PROGRAM.dsk',entry:'CPC-LONG'}
                    ];
                    const diskResults=[];
                    for(const testCase of diskCases) {
                      const diskBuild=await (await fetch('api.php?action=convert', {
                        method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                        body:JSON.stringify({machine:id,format:'dsk',filename:testCase.input,source})
                      })).json();
                      if(!diskBuild.ok || diskBuild.filename!==testCase.download)
                        throw Error(JSON.stringify(diskBuild));
                      const diskBytes=decode(diskBuild.data), original=diskBytes.slice();
                      inspectCpcDisk(diskBytes);
                      const directoryEntry=diskBytes.subarray(512,544);
                      if(String.fromCharCode(...directoryEntry.subarray(1,9))!==testCase.entry ||
                         String.fromCharCode(...directoryEntry.subarray(9,12))!=='BAS')
                        throw Error(`DSK directory name did not match ${testCase.entry}: `+
                          String.fromCharCode(...directoryEntry.subarray(1,12)));
                      for(const bad of [diskBytes.slice(0,-1),new Uint8Array(diskBytes.length)]) {
                        let rejected=false;try{inspectCpcDisk(bad);}catch{rejected=true;}
                        if(!rejected)throw Error('Malformed CPC DSK accepted');
                      }
                      const diskPrepared=await prepareMachineProgram({id,format:'dsk',programFilename:diskBuild.filename,
                        ddi1:id==='CPC464',
                        firmware:Object.fromEntries(Object.entries(encodedDiskFirmware).map(([k,v])=>[k,decode(v)])),
                        programBytes:diskBytes});
                      let diskResult;
                      try {
                        const m=diskPrepared.machine;
                        let screen='',fdcAccesses=0;
                        for(let frame=0;frame<2600;frame++) {
                          m.tick();
                          fdcAccesses=Math.max(fdcAccesses,m.activity.fdcAccesses);
                          if(frame%20===0) {
                            screen=m.ocrScreenStyled().text;
                            if(screen.includes('CPC PASS')) break;
                          }
                        }
                        if(diskBytes.some((v,i)=>v!==original[i]))
                          throw Error('Run changed the downloaded DSK bytes');
                        diskResult={filename:diskBuild.filename,entry:testCase.entry,model:m.model,hasFdc:m.hasFdc,
                          config:m.config,screen,listing:m.services.inspect.basicListing(),
                          marker:m.memory.ramSnapshot()[0x9000],fdcAccesses,
                          mounted:Boolean(m.services.disks.image('a'))};
                      } finally { diskPrepared.exit(); }
                      diskResults.push(diskResult);
                    }
                    return {...cassetteResult,disk:diskResults};
                  }
                }""", {"id": id, "firmware": encoded,
                       "encodedDiskFirmware": encoded_disk_firmware})
                print(id, result["config"]["ramKB"], "KiB;", result["screen"].splitlines()[0],
                      ";", len(result["listing"]), "loaded lines", flush=True)
                assert result["model"] == id.lower()
                assert result["config"]["ramKB"] == (128 if id == "CPC6128" else 64)
                assert result["config"]["hasFDC"] == (id != "CPC464")
                assert result["hasFdc"] == (id != "CPC464"), \
                    "CPC464 cassette mode must not fit the optional DDI-1"
                assert "CPC PASS" in result["screen"] and "15" in result["screen"]
                assert "FAIL" not in result["screen"] and "Syntax error" not in result["screen"]
                assert result["marker"] == 123
                assert result["soundSamples"] > 0 and result["soundPeak"] > 0, \
                    f"{id} generated SOUND BASIC did not produce non-silent AY samples"
                assert len(result["listing"]) >= 86, "Multi-block cassette did not load completely"
                disk = result["disk"]
                assert len(disk) == 3, "DSK filename edge cases did not all run"
                for disk_case in disk:
                    print(id, "DSK", disk_case["filename"], disk_case["entry"], ";",
                          disk_case["config"]["ramKB"], "KiB;", disk_case["screen"].splitlines()[0],
                          ";", len(disk_case["listing"]), "loaded lines; FDC",
                          disk_case["fdcAccesses"], flush=True)
                    assert disk_case["model"] == id.lower()
                    assert disk_case["config"]["ramKB"] == (128 if id == "CPC6128" else 64)
                    assert disk_case["hasFdc"]
                    assert disk_case["mounted"] and disk_case["fdcAccesses"] > 0
                    assert "CPC PASS" in disk_case["screen"] and "15" in disk_case["screen"]
                    assert "FAIL" not in disk_case["screen"] and "Syntax error" not in disk_case["screen"]
                    assert disk_case["marker"] == 123
                    assert len(disk_case["listing"]) >= 86, "DSK program did not load completely"

                # Public editor flow: only exact model/format adapters are
                # runnable, roles never mix, and closing discards the iframe.
                page.locator("#machineSelect").select_option(id)
                for fmt in ["bas", "raw", "wav"]:
                    page.locator("#formatSelect").select_option(fmt)
                    assert page.locator("#runButton").is_disabled()
                page.locator("#formatSelect").select_option("dsk")
                if id == "CPC464":
                    assert not page.locator("#cpcDdi1Group").is_hidden()
                    assert not page.locator("#cpcDdi1Toggle").is_checked()
                    assert page.locator("#runButton").is_disabled()
                else:
                    assert not page.locator("#runButton").is_disabled()
                page.locator("#formatSelect").select_option("cdt")
                assert not page.locator("#runButton").is_disabled()
                source = '10 SOUND 1,100,100\n20 PRINT "UI CPC PASS"\n30 GOTO 10\n'
                page.locator("#source").fill(source)
                page.locator("#runButton").click()
                page.locator("#romDialog[open]").wait_for()
                page.locator("#romClose").click()
                assert page.locator("#emulatorHost iframe").count() == 0
                page.locator("#runButton").click()
                catalog = page.request.get(base + "api.php?action=catalog").json()
                for key, data in firmware.items():
                    role = id.lower() + key
                    title = f"{id} " + (f"BASIC {'1.0' if id == 'CPC464' else '1.1'} ROM"
                                         if key == "basic" else f"{key.upper()} ROM")
                    page.wait_for_function(
                        "(title)=>document.querySelector('#romDialog').open && "
                        "document.querySelector('#romDialogTitle').textContent===title", arg=title)
                    page.wait_for_function("!document.querySelector('#romUploadButton').disabled")
                    assert all(name.startswith(role + "-") for name in
                               page.locator("#savedRomSelect option").all_text_contents())
                    wrong = page.request.post(base + "api.php?action=roms",
                        headers={"X-CSRF-Token": catalog["csrfToken"]},
                        multipart={"role": role, "rom": {"name": "wrong.rom",
                            "mimeType": "application/octet-stream", "buffer": bytes(8192)}})
                    assert wrong.status == 422
                    with page.expect_file_chooser() as chooser:
                        page.locator("#romUploadButton").click()
                    chooser.value.set_files({"name": "test.rom", "mimeType": "application/octet-stream",
                                             "buffer": data})
                page.wait_for_function(
                    "document.querySelector('#outputTitle').textContent.includes('started')",
                    timeout=45000)
                assert page.locator("#source").input_value() == source
                runner = page.frames[-1]
                runner.wait_for_function("document.activeElement.id==='screen'")
                runner.wait_for_function(
                    "!document.querySelector('#soundToggle').hidden")
                page.evaluate("""() => {
                  window.__cpcAudioClosed = false;
                  window.addEventListener('message', event => {
                    if (event.data?.type === 'cpc-test-audio-closed') window.__cpcAudioClosed = true;
                  });
                }""")
                runner.evaluate("""() => {
                  const close = AudioContext.prototype.close;
                  AudioContext.prototype.close = function(...args) {
                    parent.postMessage({type:'cpc-test-audio-closed'}, location.origin);
                    return close.apply(this, args);
                  };
                }""")
                sound = runner.locator("#soundToggle")
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='true'")
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='false'")
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='true'")
                runner.locator("#screen").press("Escape")
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
                page.wait_for_function("window.__cpcAudioClosed")
                page.reload(wait_until="networkidle")
                page.locator("#machineSelect").select_option(id)
                page.locator("#formatSelect").select_option("cdt")
                page.locator("#romManageButton").click()
                for key in firmware:
                    role = id.lower() + key
                    page.wait_for_function(
                        "(role)=>document.querySelector('#romDialog').open && "
                        "document.querySelector('#savedRomSelect option')?.textContent.startsWith(role+'-')",
                        arg=role)
                    assert all(name.startswith(role + "-") for name in
                               page.locator("#savedRomSelect option").all_text_contents())
                    page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                    page.locator("#romUseButton").click()
                page.wait_for_function("!document.querySelector('#romDialog').open")
                page.locator("#runButton").click()
                page.wait_for_function(
                    "document.querySelector('#outputTitle').textContent.includes('started')",
                    timeout=45000)
                page.frames[-1].locator("#screen").press("Escape")
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
                page.locator("#formatSelect").select_option("dsk")
                if id == "CPC464":
                    assert page.locator("#runButton").is_disabled()
                    page.locator("#cpcDdi1Group").click()
                    assert not page.locator("#runButton").is_disabled()
                else:
                    assert not page.locator("#runButton").is_disabled()
                disk_source = '10 PRINT "UI CPC DSK PASS"\n20 GOTO 10\n'
                page.locator("#source").fill(disk_source)
                page.locator("#filename").fill("ui-disk-test.bas")
                page.locator("#runButton").click()
                if id == "CPC464":
                    page.wait_for_function(
                        "document.querySelector('#romDialog[open]') && " +
                        "document.querySelector('#romDialogTitle').textContent==='CPC464 DDI-1 AMSDOS ROM'")
                    page.wait_for_function("!document.querySelector('#romUploadButton').disabled")
                    with page.expect_file_chooser() as chooser:
                        page.locator("#romUploadButton").click()
                    chooser.value.set_files({"name": "amsdos.rom", "mimeType": "application/octet-stream",
                                             "buffer": amsdos_for_cpc464})
                expected_title = (f"Amstrad {id} with DDI-1 started"
                                  if id == "CPC464" else f"Amstrad {id} started")
                page.wait_for_function(
                    "(title)=>document.querySelector('#outputTitle').textContent===title",
                    arg=expected_title, timeout=45000)
                page.frames[-1].wait_for_function(
                    "document.querySelector('#status').textContent.includes('generated DSK')",
                    timeout=45000)
                page.frames[-1].locator("#screen").press("Escape")
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
            cancelled = page.evaluate("""async ({firmware,program}) => {
              const {runLocalMachine}=await import('./assets/local-machine-adapter.js');
              const host=document.createElement('div'); document.body.append(host);
              const controller=new AbortController();
              setTimeout(()=>controller.abort(),100);
              try {
                const decode=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
                await runLocalMachine({host,signal:controller.signal,id:'CPC6128',
                  title:'CPC6128',format:'cdt',
                  firmware:Object.fromEntries(Object.entries(firmware).map(([k,v])=>[k,decode(v)])),
                  programBytes:decode(program)});
                return false;
              } catch(e) {
                return e.name==='AbortError' && !host.querySelector('iframe');
              } finally { host.remove(); }
            }""", {"firmware": encoded, "program": result["bytes"]})
            assert cancelled, "Cancelling startup left an emulator frame or ignored abort"
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        server.terminate()
        server.wait()
print("CPC464 BASIC 1.0 CDT and DDI-1 DSK, plus CPC664/CPC6128 BASIC 1.1 CDT and DSK cases, executed offline.")
