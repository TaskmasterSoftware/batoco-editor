"""Firmware-backed Timex/related-clone BASIC checks; ROMs stay in memory only.

Usage: python tests/timex-models-run.py TC2048.rom TS1500.rom TK85.rom TK90.rom TK95.rom
The five ROM files are read locally, passed to a disposable browser test, and
never copied into the application, Git, or the downloadable editor package.
"""
from pathlib import Path
import base64
import os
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
if len(sys.argv) != 6:
    raise SystemExit("Supply TC2048, TS1500, TK85, TK90X and TK95 ROM files.")

ids = ["TC2048", "TS1500", "TK85", "TK90", "TK95"]
sizes = [16384, 8192, 10240, 16384, 16384]
roms = [Path(path).read_bytes() for path in sys.argv[1:]]
for machine, rom, size in zip(ids, roms, sizes):
    if len(rom) != size:
        raise SystemExit(f"{machine} ROM must be exactly {size} bytes, got {len(rom)}.")

with tempfile.TemporaryDirectory(prefix="batoco-timex-models-") as temp:
    shutil.copytree(
        ROOT / "batoco-editor", Path(temp) / "editor",
        ignore=shutil.ignore_patterns("*.rom", "*.ROM", "*.bin", "*.BIN"),
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(
        ["php", "-S", f"127.0.0.1:{port}", "-t", temp],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    base = f"http://127.0.0.1:{port}/editor/"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base, timeout=1).close()
                break
            except OSError:
                time.sleep(.05)
        else:
            raise RuntimeError("Temporary PHP server did not start.")

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/repl/tools/bin/chromium",
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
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
            results = page.evaluate(r"""async ({roms}) => {
              const catalog=await (await fetch('api.php?action=catalog')).json();
              const {prepareMachineProgram}=await import('./assets/prepared-machine-loader.js');
              const decode=data=>Uint8Array.from(atob(data),c=>c.charCodeAt(0));
              const tests=[
                {id:'TC2048',format:'tap',formats:['tap','tzx','wav','raw'],model:'tc2048',rom:roms[0]},
                {id:'TS1500',format:'p',formats:['p','wav'],model:'ts1500',rom:roms[1]},
                {id:'TK85',format:'p',model:'ts1500',rom:roms[2]},
                {id:'TK90',format:'tap',model:'zx48k',rom:roms[3]},
                {id:'TK95',format:'tap',model:'zx48k',rom:roms[4]}
              ];
              const results=[], frames={};
              for(const test of tests){
              for(const format of (test.formats||[test.format])){
                const source='10 PRINT "MODEL BASIC OK"\n20 LET A=6*7\n30 PRINT A\n40 STOP\n';
                const response=await fetch('api.php?action=convert',{
                  method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body:JSON.stringify({machine:test.id,format,filename:test.id+'.bas',source})
                });
                const build=await response.json();
                if(!response.ok||!build.ok)throw new Error(test.id+' conversion failed: '+JSON.stringify(build));
                const prepared=await prepareMachineProgram({
                  id:test.id,format,firmware:{rom:decode(test.rom)},
                  programBytes:decode(build.data)
                });
                const machine=prepared.machine;
                try{
                  if(machine.model!==test.model)
                    throw new Error(test.id+' used '+machine.model+' instead of '+test.model);
                  const exact=['TC2048','TS1500'].includes(test.id);
                  if(prepared.verified!==exact)throw new Error(test.id+' verification must distinguish exact models from scaffolds');
                  if(test.id==='TS1500'&&format==='wav'){
                    const press=(code,key)=>{
                      machine.services.input.keyDown({code,key});
                      for(let i=0;i<5;i++)machine.tick();
                      machine.services.input.keyUp({code,key});
                      for(let i=0;i<5;i++)machine.tick();
                    };
                    press('KeyJ','j');
                    for(let count=0;count<2;count++){
                      machine.services.input.keyDown({code:'ShiftLeft'});
                      press('KeyP','p');
                      machine.services.input.keyUp({code:'ShiftLeft'});
                    }
                    press('Enter','Enter');
                    machine.services.tape.play();
                    let loaded=false;
                    for(let i=0;i<12000;i++){
                      machine.tick();
                      if(machine.services.tape.position>=machine.services.tape.blocks.length&&
                         (machine.services.inspect.basicListing()?.length||0)>=4){loaded=true;break;}
                      if(i%100===99)await new Promise(resolve=>setTimeout(resolve,0));
                    }
                    if(!loaded)throw new Error('TS1500 ROM did not load the generated WAV cassette: '+JSON.stringify({
                      tape:machine.services.tape.position,
                      blocks:machine.services.tape.blocks.length,
                      listing:machine.services.inspect.basicListing()
                    }));
                    press('KeyR','r');press('Enter','Enter');
                  }else if(['TC2048','TK90','TK95'].includes(test.id)){
                    let loaded=false;
                    for(let i=0;i<6000;i++){
                      machine.tick();
                      if(machine.services.tape.position>=machine.services.tape.blocks.length&&
                         (machine.services.inspect.basicListing()?.length||0)>=4){loaded=true;break;}
                      if(i%100===99)await new Promise(resolve=>setTimeout(resolve,0));
                    }
                    if(!loaded)throw new Error(test.id+' ROM did not load the TAP program: '+JSON.stringify({
                      tape:machine.services.tape.position,
                      blocks:machine.services.tape.blocks.length,
                      listing:machine.services.inspect.basicListing()
                    }));
                    const press=(code,key)=>{
                      machine.services.input.keyDown({code,key});
                      for(let i=0;i<5;i++)machine.tick();
                      machine.services.input.keyUp({code,key});
                      for(let i=0;i<5;i++)machine.tick();
                    };
                    press('KeyR','r');press('Enter','Enter');
                  }else{
                    for(let i=0;i<40;i++)machine.tick();
                    const press=code=>{
                      machine.services.input.keyDown({code});
                      for(let i=0;i<5;i++)machine.tick();
                      machine.services.input.keyUp({code});
                      for(let i=0;i<5;i++)machine.tick();
                    };
                    press('KeyR');press('Enter');
                  }
                  for(let i=0;i<500;i++)machine.tick();
                  const variables=machine.services.inspect.basicVars();
                  // Transcribe replaces bitmap glyphs with an overlay by
                  // blanking those cells. Preserve pixels before requesting it.
                  const pixels=machine.framePixels().slice();
                  machine.services.probe.transcribe.activate();
                  const screen=machine.services.probe.transcribe.run().text;
                  if(!variables.some(v=>String(v.name).toLowerCase()==='a'&&v.value==='42')||
                     !screen.includes('MODEL BASIC OK')||!screen.includes('42'))
                    throw new Error(test.id+' did not calculate and display BASIC output: '+JSON.stringify({variables,screen}));
                  const screenInfo=machine.descriptor.screen;
                  const bits=[];
                  for(let y=screenInfo.borderTop;y<screenInfo.borderTop+16;y++)
                    for(let x=screenInfo.borderLeft;x<screenInfo.borderLeft+256;x++)
                      bits.push(pixels[(y*machine.frameWidth+x)*4]<100?1:0);
                  frames[test.id]={bits,screen:screenInfo};
                  results.push(test.id+'/'+format+': loaded and printed 42'+(exact?'':' (related-core diagnostic only)'));
                }finally{prepared.exit();}
              }
              }
              for(const test of tests){
                const machine=catalog.machines.find(item=>item.id===test.id);
                const exact=['TC2048','TS1500'].includes(test.id);
                if(!machine||!!machine.runAdapters.length!==exact||
                   machine.runCoverage.status!==(exact?'available':'blocked'))
                  throw new Error(test.id+' coverage must not enable related-core diagnostic results');
              }
              return {results,frames};
            }""", {"roms": [base64.b64encode(rom).decode() for rom in roms]})
            print("Firmware-backed results:", ", ".join(results["results"]), flush=True)
            for machine, fmt, rom in [
                ("TC2048", "tap", roms[0]), ("TC2048", "tzx", roms[0]),
                ("TC2048", "wav", roms[0]), ("TC2048", "raw", roms[0]),
                ("TS1500", "p", roms[1]), ("TS1500", "wav", roms[1])
            ]:
                page.locator("#machineSelect").select_option(machine)
                page.locator("#formatSelect").select_option(fmt)
                page.locator("#source").fill(
                    '10 PRINT "MODEL BASIC OK"\n20 LET A=6*7\n30 PRINT A\n40 STOP\n'
                )
                assert page.locator("#runButton").is_enabled(), f"{machine} Run button stayed disabled"
                page.locator("#runButton").click()
                if fmt in ("tap", "p"):
                    page.wait_for_function(
                        "title => document.querySelector('#romDialog').open && "
                        "document.querySelector('#romDialogTitle').textContent.toLowerCase().includes(title)",
                        arg=machine.lower(),
                    )
                    page.locator("#romInput").set_input_files({
                        "name": f"{machine.lower()}.rom",
                        "mimeType": "application/octet-stream",
                        "buffer": rom,
                    })
                    page.wait_for_function(
                        "document.querySelector('#romStatus').textContent.includes('Upload complete')"
                    )
                    page.locator("#romUseButton").click()
                page.locator("#emulatorHost iframe").wait_for()
                runner = page.frames[-1]
                runner.wait_for_function(
                    "/received.*RUN/.test(document.querySelector('#status').textContent)",
                    timeout=90000,
                )
                print(f"Checking {machine}/{fmt} rendered output", flush=True)
                runner.wait_for_function("""({bits,screen})=>{
                  const canvas=document.querySelector('#screen');
                  const pixels=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
                  let i=0;
                  for(let y=screen.borderTop;y<screen.borderTop+16;y++)
                    for(let x=screen.borderLeft;x<screen.borderLeft+256;x++)
                      if((pixels[(y*canvas.width+x)*4]<100?1:0)!==bits[i++])return false;
                  return true;
                }""", arg=results["frames"][machine], timeout=15000)
                page.locator("#emulatorClose").click()
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
                page.wait_for_function("!document.querySelector('#runButton').disabled")
            for machine in ["TK85", "TK90", "TK95"]:
                page.locator("#machineSelect").select_option(machine)
                assert page.locator("#runButton").is_disabled(), f"{machine} scaffold incorrectly enabled Run"
            for machine, fmt in [("TS1500", "raw")]:
                page.locator("#machineSelect").select_option(machine)
                page.locator("#formatSelect").select_option(fmt)
                assert page.locator("#runButton").is_disabled(), f"{machine}/{fmt} Run incorrectly enabled"
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)

print("Passed TC2048 TAP/TZX/WAV/raw and TS1500 P/WAV Run, framebuffer checks, and disabled TK scaffold checks.")
