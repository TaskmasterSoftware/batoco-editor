"""Prepared cores: real CPU/frame checks with synthetic, non-BASIC firmware.

This deliberately does NOT certify BASIC execution or enable any Run adapter.
No manufacturer's ROMs are used, downloaded or bundled.
"""
from pathlib import Path
import json
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="batoco-core-check-") as temp:
    shutil.copytree(ROOT / "batoco-editor", Path(temp) / "editor",
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM"))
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
            errors = []
            remote = []
            page.on("pageerror", lambda e: errors.append(str(e)))

            def local_only(route):
                if route.request.url.startswith(f"http://127.0.0.1:{port}/"):
                    route.continue_()
                else:
                    remote.append(route.request.url)
                    route.abort()

            page.route("**/*", local_only)
            page.goto(base, wait_until="networkidle")
            results = page.evaluate("""async () => {
              const { createPendingRunCore, validationStatus } = await import('./assets/emulator/zx84/cores.js');
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const results = [];
              for (const [id, size] of [['VIC20', 20480], ['PLUS4',65536], ['C128',73728], ['ZX80',4096], ['ZX81',8192]]) {
                const machine = createPendingRunCore(id);
                const rom = new Uint8Array(size);
                if (id === 'VIC20') {
                  rom.set([0x4c,0,0xe0],8192); // JMP $E000
                  rom.set([0,0xe0],16380); // KERNAL reset vector
                } else if (id === 'PLUS4') {
                  rom.set([0x4c,0,0xe0],8192); // JMP $E000
                  rom.set([0,0xe0],16380);
                } else if (id === 'ZX80' || id === 'ZX81') {
                  rom.set([0xc3,0,0]); // JP $0000
                }
                machine.loadROM(rom);
                machine.reset();
                machine.tick();
                if (machine.frameNumber !== 1 || machine.cpu.tStates <= 0) {
                  throw new Error(id + ' did not execute a real CPU frame');
                }
                machine.destroy?.();
                results.push(id);
              }
              for (const [id,model] of [
                ['TC2048','tc2048'],['TS1500','ts1500'],['TK85','ts1500'],
                ['TK90','zx48k'],['TK95','zx48k']
              ]) {
                const machine=createPendingRunCore(id);
                if(machine.model!==model)throw new Error(id+' did not use its documented hardware profile');
                machine.tick();
                if(machine.frameNumber!==1)throw new Error(id+' did not execute a CPU frame');
                machine.destroy();
                results.push(id+' ('+model+' profile)');
              }
              const {findRunAdapter}=await import('./assets/emulator-adapters.js');
              for(const [id,formats] of [
                ['TC2048',['tap','tzx','wav','raw']],['TS1500',['p','wav']]
              ]){
                const target=catalog.machines.find(item=>item.id===id);
                for(const format of formats){
                  if(!findRunAdapter(target,format))
                    throw new Error(id+'/'+format+' was advertised without a matching Run adapter');
                }
              }
              for (const id of ['PET','CBM','LAMBDA1','LAMBDA2','NF300','NEXT']) {
                let rejected=false;
                try { createPendingRunCore(id); } catch { rejected=true; }
                if (!rejected) throw new Error(id + ' was incorrectly aliased to another model');
              }
              const timexPal=createPendingRunCore('TIMEX','uk');
              const timexNtsc=createPendingRunCore('TIMEX','us');
              if(timexPal.model!=='ts2068'||timexNtsc.model!=='ts2068'||
                timexPal.variant.timing.tStatesPerFrame===timexNtsc.variant.timing.tStatesPerFrame) {
                throw new Error('Timex region selection did not create the TS2068/TC2068 timings');
              }
              timexPal.destroy();timexNtsc.destroy();
              const { inspectVic20Prg, prepareVic20Program } = await import('./assets/vic20-loader.js');
              const response = await fetch('api.php?action=convert', {
                method:'POST',
                headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'VIC20',format:'prg',filename:'vic20.bas',
                  source:'10 PRINT "VIC-20"\\n20 GOTO 10\\n'})
              });
              const build = await response.json();
              if (!response.ok || !build.ok) throw new Error('Real VIC-20 conversion failed');
              const prg = Uint8Array.from(atob(build.data), c=>c.charCodeAt(0));
              const view = new Uint8Array(prg.length+10);
              view.fill(255);
              view.set(prg,5);
              const inspected = inspectVic20Prg(view.subarray(5,-5));
              if (inspected.start !== 0x1001 || inspected.end !== 0x1001+prg.length-2 ||
                  inspected.data.some((v,i)=>v!==prg[i+2])) {
                throw new Error('VIC-20 PRG/header/view bytes changed');
              }
              const bad = [];
              bad.push(new Uint8Array(), prg.slice(0,-1));
              const wrongStart=prg.slice();wrongStart[0]=1;wrongStart[1]=4;bad.push(wrongStart);
              const loop=prg.slice();loop[2]=1;loop[3]=16;bad.push(loop);
              const far=prg.slice();far[2]=255;far[3]=255;bad.push(far);
              const unterminated=prg.slice();unterminated[(prg[2]|prg[3]<<8)-0x1001+1]=1;bad.push(unterminated);
              const extra=new Uint8Array(prg.length+1);extra.set(prg);bad.push(extra);
              const tooLarge=new Uint8Array(3586);tooLarge.set([1,16]);bad.push(tooLarge);
              for (const bytes of bad) {
                let rejected=false;try {inspectVic20Prg(bytes);} catch {rejected=true;}
                if (!rejected) throw new Error('Invalid VIC-20 PRG was accepted');
              }
              if (inspectVic20Prg(Uint8Array.of(1,16,0,0)).data.length!==2) {
                throw new Error('Empty BASIC PRG end marker was rejected');
              }
              const limit=new Uint8Array(3585).fill(32);
              limit.set([1,16,0xfe,0x1d,10,0,0x8f]); // One long REM ending at $1E00
              limit.fill(0,limit.length-3);
              if (inspectVic20Prg(limit).end!==0x1e00) {
                throw new Error('Valid unexpanded memory boundary was rejected');
              }
              const basic=new Uint8Array(8192).fill(0x2a);
              const kernal=new Uint8Array(8192).fill(0xee);
              kernal.set([0x4c,0,0xe0]);kernal.set([0,0xe0],8192-4);
              const characters=new Uint8Array(4096).fill(0x55);
              const firmware={basic,kernal,characters};
              for (const key of ['basic','kernal','characters']) {
                let rejected=false;
                try { await prepareVic20Program({firmware:{...firmware,[key]:new Uint8Array(3)},programBytes:prg});}
                catch {rejected=true;}
                if (!rejected) throw new Error('Invalid firmware size was accepted: '+key);
              }
              const abort=new AbortController();abort.abort();
              let aborted=false;
              try { await prepareVic20Program({firmware,programBytes:prg,signal:abort.signal});}
              catch(error) {aborted=error.name==='AbortError';}
              if (!aborted) throw new Error('Aborted VIC-20 load was accepted');
              const loaded=await prepareVic20Program({firmware,programBytes:view.subarray(5,-5)});
              const m=loaded.machine;
              if (loaded.verified!==false || m.frameNumber!==0 || m.cpu.tStates!==0 ||
                  m.memory.peekByte(0xc000)!==0x2a || m.memory.peekByte(0xe000)!==0x4c ||
                  m.memory.peekByte(0x8000)!==0x55 ||
                  m.pendingProgram?.prog.start!==0x1001 || m.pendingProgram?.run!==true ||
                  m.pendingProgram.prog.data.some((v,i)=>v!==prg[i+2])) {
                throw new Error('VIC-20 firmware mapping or pending PRG did not match');
              }
              m.tick();
              if (m.frameNumber!==1 || m.cpu.tStates<=0) throw new Error('Installed synthetic VIC-20 firmware did not step');
              loaded.exit();
              if (btoa(String.fromCharCode(...prg))!==build.data || basic[0]!==0x2a || characters[0]!==0x55) {
                throw new Error('Preparation mutated caller-owned firmware or PRG');
              }
              const {prepareMachineProgram, inspectCommodoreBasic} =
                await import('./assets/prepared-machine-loader.js');
              const {firmwareProfiles} = await import('./assets/firmware-profiles.js');
              const {runLocalMachine}=await import('./assets/local-machine-adapter.js');
              async function checkPreparedRunner(id, firmware, programBytes) {
                const host=document.createElement('div');document.body.append(host);
                const abort=new AbortController();
                try {
                  const runner=await runLocalMachine({id,title:id,host,firmware,programBytes,signal:abort.signal});
                  const frame=host.querySelector('iframe');
                  const canvas=frame?.contentDocument.querySelector('canvas');
                  const status=frame?.contentDocument.querySelector('#status')?.textContent||'';
                  const soundControls=frame?.contentDocument.querySelector('#cpcAudioControls');
                  const realRunTarget=id==='ZX80'||id==='ZX81';
                  const vic20Startup=id==='VIC20'&&status.includes('Unexpanded VIC-20 PRG loaded at $1001');
                  const plus4Startup=id==='PLUS4'&&status.includes('Plus/4 BASIC 3.5 PRG loaded at $1001');
                  if(!canvas || canvas.width<100 || canvas.height<100 ||
                     !soundControls || !soundControls.hidden ||
                    (id==='VIC20' ? !vic20Startup : id==='PLUS4' ? !plus4Startup :
                      (realRunTarget ? !status.includes('native RUN') : !status.includes('not been verified')))) {
                    throw new Error('Prepared runner/framebuffer startup status was incorrect: '+id);
                  }
                  canvas.focus();
                  canvas.blur(); // exercises per-model releaseAll
                  abort.abort();
                  runner.exit(); // idempotent cleanup, including after abort
                  if(host.children.length)throw new Error('Prepared runner survived abort: '+id);
                  let rejected=false;
                  try {
                    await runLocalMachine({id,title:id,host,firmware,programBytes:new Uint8Array([0])});
                  } catch {rejected=true;}
                  if(!rejected||host.children.length)throw new Error('Malformed media did not clean up: '+id);
                } finally {abort.abort();host.remove();}
              }
              const {timex2068Firmware} = await import('./assets/firmware-profiles.js');
              const timexFixture=await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'TIMEX',format:'tap',filename:'timex.bas',
                  source:'10 PRINT "TIMEX"\\n20 GOTO 10\\n'})
              });
              const timexBuild=await timexFixture.json();
              if(!timexFixture.ok||!timexBuild.ok)throw new Error('Timex converter fixture failed');
              const timexTape=Uint8Array.from(atob(timexBuild.data),c=>c.charCodeAt(0));
              const timexFirmware={home:new Uint8Array(16384).fill(0x31),
                exrom:new Uint8Array(8192).fill(0x72)};
              const preparedTimex=await prepareMachineProgram({id:'TIMEX',firmware:timexFirmware,
                programBytes:timexTape,format:'tap',locale:'uk'});
              if(preparedTimex.machine.model!=='ts2068'||
                preparedTimex.machine.locale!=='uk'||!preparedTimex.machine.services.tape.loaded||
                preparedTimex.machine.services.tape.blocks.length<1) {
                throw new Error('Timex tape or exact PAL model was not prepared');
              }
              const timexTStates=preparedTimex.machine.variant.timing.tStatesPerFrame;
              preparedTimex.exit();
              const preparedNtsc=await prepareMachineProgram({id:'TIMEX',firmware:timexFirmware,
                programBytes:timexTape,format:'tap',locale:'us'});
              if(preparedNtsc.machine.locale!=='us'||
                preparedNtsc.machine.variant.timing.tStatesPerFrame===timexTStates) {
                throw new Error('Timex NTSC timing did not differ from TC2068 PAL');
              }
              preparedNtsc.exit();
              let badTimexFormat=false;
              try{await prepareMachineProgram({id:'TIMEX',firmware:timexFirmware,
                programBytes:timexTape,format:'csw'});}catch{badTimexFormat=true;}
              if(!badTimexFormat)throw new Error('Timex accepted an unsupported output format');
              const rawBuildResponse=await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'TIMEX',format:'raw',filename:'timex.bas',
                  source:'10 PRINT "RAW TIMEX"\\n20 LET A=6*7\\n30 STOP\\n'})
              });
              const rawBuild=await rawBuildResponse.json();
              if(!rawBuildResponse.ok||!rawBuild.ok)throw new Error('Timex raw fixture failed');
              const rawBytes=Uint8Array.from(atob(rawBuild.data),c=>c.charCodeAt(0));
              const {prepareSpectrumRawRunTape}=await import('./assets/spectrum-raw-tape.js');
              const wrapped=prepareSpectrumRawRunTape(rawBytes);
              const tapView=new DataView(wrapped.buffer);
              if(tapView.getUint16(0,true)!==19||tapView.getUint16(21,true)!==rawBytes.length+2||
                wrapped[23]!==0xff||tapView.getUint16(18,true)<1)
                throw new Error('Raw BASIC was not wrapped in valid standard TAP blocks');
              const rawPrepared=await prepareMachineProgram({id:'TIMEX',firmware:timexFirmware,
                programBytes:rawBytes,format:'raw',locale:'uk'});
              if(rawPrepared.machine.services.tape.blocks.length!==2)
                throw new Error('Raw Run did not prepare two ROM-loadable TAP blocks');
              rawPrepared.exit();
              let malformedRawRejected=false;
              try{prepareSpectrumRawRunTape(new Uint8Array([0,10,2,0,0xf5,0x80]));}
              catch{malformedRawRejected=true;}
              if(!malformedRawRejected)throw new Error('Malformed raw BASIC was accepted');
              const ts1500WavResponse=await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'TS1500',format:'wav',filename:'ts1500.bas',
                  source:'10 PRINT "WAV TS1500"\\n20 LET A=6*7\\n30 STOP\\n'})
              });
              const ts1500WavBuild=await ts1500WavResponse.json();
              if(!ts1500WavResponse.ok||!ts1500WavBuild.ok)throw new Error('TS1500 WAV fixture failed');
              const ts1500Wav=Uint8Array.from(atob(ts1500WavBuild.data),c=>c.charCodeAt(0));
              const ts1500Prepared=await prepareMachineProgram({id:'TS1500',
                firmware:{rom:new Uint8Array(8192).fill(0x31)},programBytes:ts1500Wav,format:'wav'});
              if(!ts1500Prepared.machine.services.tape.loaded||
                ts1500Prepared.machine.services.tape.blocks.length<1)
                throw new Error('TS1500 WAV cassette was not mounted');
              ts1500Prepared.exit();
              for(const role of timex2068Firmware){
                let rejected=false;
                try{await prepareMachineProgram({id:'TIMEX',firmware:{...timexFirmware,
                  [role.key]:new Uint8Array(role.bytes-1)},programBytes:timexTape,format:'tap'});}
                catch{rejected=true;}
                if(!rejected)throw new Error('Wrong Timex firmware role size accepted: '+role.key);
              }
              // This suite uses synthetic firmware and therefore checks only
              // Timex core construction. Real BASIC and Run UI are covered by
              // tests/timex-run.py with a permitted user-supplied ROM.
              for(const id of ['NF300']){
                const response=await fetch('api.php?action=convert',{
                  method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body:JSON.stringify({machine:id,format:'p',filename:id+'.bas',
                    source:'10 PRINT "CLONE"\\n20 GOTO 10\\n'})
                });
                const built=await response.json();
                if(!response.ok||!built.ok)throw new Error('Clone conversion failed: '+id);
                const payload=Uint8Array.from(atob(built.data),c=>c.charCodeAt(0));
                const firmware=Object.fromEntries(firmwareProfiles[id].map(role=>
                  [role.key,new Uint8Array(role.bytes).fill(0x44)]));
                const prepared=await prepareMachineProgram({id,firmware,programBytes:payload});
                if(prepared.verified||prepared.targetId!==id||prepared.coreId!=='ZX81'||
                  !prepared.compatibility.includes('not verified')||prepared.machine.model!=='zx81'||
                  !prepared.machine.memory.has16kExpansion||
                  payload.some((value,index)=>prepared.machine.memory.ram[index+9]!==value)){
                  throw new Error('Clone preparation obscured its ZX81 scaffold or lost the .p payload: '+id);
                }
                prepared.machine.tick();
                if(prepared.machine.cpu.tStates<=0)throw new Error('Clone scaffold CPU did not step: '+id);
                prepared.exit();
                await checkPreparedRunner(id,firmware,payload);
              }
              await checkPreparedRunner('VIC20',Object.fromEntries(firmwareProfiles.VIC20.map(
                role=>[role.key,new Uint8Array(role.bytes)])),prg);
              for (const id of ['PLUS4','C128','ZX80','ZX81']) {
                const response = await fetch('api.php?action=convert', {
                  method:'POST',
                  headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body:JSON.stringify({machine:id,format:id==='ZX80'?'o':id==='ZX81'?'p':'prg',
                    filename:'prepared.bas',source:'10 PRINT "PREPARED"\\n20 GOTO 10\\n'})
                });
                const built=await response.json();
                if (!response.ok || !built.ok) throw new Error('Conversion failed: '+id);
                const payload=Uint8Array.from(atob(built.data),c=>c.charCodeAt(0));
                const padded=new Uint8Array(payload.length+8);
                padded.set(payload,4);
                const firmware=Object.fromEntries(firmwareProfiles[id].map((role,i)=>
                  [role.key,new Uint8Array(role.bytes).fill(i+1)]));
                const prep=await prepareMachineProgram({id,firmware,programBytes:padded.subarray(4,-4)});
                const hasVerifiedAdapter=id==='PLUS4'||id==='ZX80'||id==='ZX81';
                if (prep.verified!==hasVerifiedAdapter) {
                  throw new Error('Unexpected exact-model Run support flag: '+id);
                }
                if (id==='PLUS4'||id==='C128') {
                  const start=id==='PLUS4'?0x1001:0x1c01;
                  if(prep.machine.pendingProgram.prog.start!==start ||
                    prep.machine.pendingProgram.prog.data.some((v,i)=>v!==payload[i+2])) {
                    throw new Error('Native PRG payload/address changed: '+id);
                  }
                  for (const invalid of [new Uint8Array(),payload.slice(0,-1),
                    Uint8Array.from([1,8,...payload.subarray(2)])]) {
                    let rejected=false;try{inspectCommodoreBasic(invalid,id);}catch{rejected=true;}
                    if(!rejected)throw new Error('Invalid/cross-model PRG accepted: '+id);
                  }
                } else {
                  const offset=id==='ZX80'?0:9;
                  if(!prep.machine.memory.has16kExpansion ||
                    payload.some((v,i)=>prep.machine.memory.ram[offset+i]!==v)) {
                    throw new Error('Incorrect native .o/.p memory image: '+id);
                  }
                }
                prep.machine.tick();
                if(prep.machine.cpu.tStates<=0)throw new Error('CPU did not run: '+id);
                prep.exit();
                await checkPreparedRunner(id,firmware,payload);
                if(btoa(String.fromCharCode(...payload))!==built.data)throw new Error('Caller data mutated');
                for (const role of firmwareProfiles[id]) {
                  const badFirmware={...firmware,[role.key]:new Uint8Array(role.bytes-1)};
                  let rejected=false;
                  try{await prepareMachineProgram({id,firmware:badFirmware,programBytes:payload});}catch{rejected=true;}
                  if(!rejected)throw new Error('Wrong role size accepted: '+id+' '+role.key);
                }
                const abort=new AbortController();abort.abort();
                try {
                  await prepareMachineProgram({id,firmware,programBytes:payload,signal:abort.signal});
                  throw new Error('Abort was ignored');
                } catch(error) {if(error.name!=='AbortError')throw error;}
              }
              // Spectrum must also cancel while waiting for onReady, without
              // starting a stale tape after the dialog has already closed.
              const tapResponse=await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'SPECTRUM',format:'tap',filename:'abort.bas',
                  source:'10 PRINT "ABORT"\\n'})
              });
              const tap=await tapResponse.json();
              if(!tapResponse.ok||!tap.ok)throw new Error('Spectrum abort fixture failed');
              const nativeFactory=window.JSSpeccy;
              let ready, starts=0, exits=0;
              window.JSSpeccy=()=>({onReady:callback=>{ready=callback;},exit:()=>exits++,
                loadRomData:()=>{},openTAPFile:async()=>{},start:()=>starts++});
              try {
                const abort=new AbortController();
                const waiting=findRunAdapter(catalog.machines.find(m=>m.id==='SPECTRUM'),'tap').run({
                  host:document.createElement('div'),romBytes:new Uint8Array(16384),
                  programBytes:Uint8Array.from(atob(tap.data),c=>c.charCodeAt(0)),signal:abort.signal
                });
                for(let i=0;!ready&&i<50;i++)await new Promise(r=>setTimeout(r,0));
                if(!ready)throw new Error('Spectrum startup mock did not reach onReady');
                abort.abort();
                let rejected=false;try{await waiting;}catch(error){rejected=error.name==='AbortError';}
                await ready();
                if(!rejected||starts!==0||exits!==1)throw new Error('Aborted Spectrum started late or leaked');
              } finally {
                if(nativeFactory)window.JSSpeccy=nativeFactory;else delete window.JSSpeccy;
              }
              return { results, validationStatus, vic20Loader: 'passed' };
            }""")
            assert results["results"] == [
                "VIC20", "PLUS4", "C128", "ZX80", "ZX81",
                "TC2048 (tc2048 profile)", "TS1500 (ts1500 profile)",
                "TK85 (ts1500 profile)", "TK90 (zx48k profile)", "TK95 (zx48k profile)"
            ]
            assert results["vic20Loader"] == "passed"
            catalog = page.request.get(base + "api.php?action=catalog").json()
            assert len(catalog["machines"]) == 45
            enabled = {m["id"] for m in catalog["machines"] if m["runAdapters"]}
            assert enabled == {"SPECTRUM", "TIMEX", "TC2048", "TS1500",
                               "C64", "VIC20", "PLUS4", "PLUS3", "ZX80", "ZX81", "LAMBDA1", "LAMBDA2",
                               "BBCMICRO", "BBCMASTER", "ELECTRON", "CPC464", "CPC664", "CPC6128"}, \
                "A Run adapter was enabled without exact firmware-backed checks"
            for m in catalog["machines"]:
                assert m["runCoverage"]["reason"], f"Missing coverage reason: {m['id']}"
                if m["id"] not in enabled:
                    page.locator("#machineSelect").select_option(m["id"])
                    assert page.locator("#runButton").is_disabled(), m["id"] + " Run was enabled"
                    assert m["runCoverage"]["reason"] in page.locator("#runRequirement").inner_text()
            page.locator("#helpToggle").click()
            assert page.locator("#runCoverageList li").count() == 45
            assert "undefined" not in page.locator("#runCoverageList").inner_text()
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=5)
print("Checked prepared cores with converter files, synthetic firmware, malformed PRGs, wrong ROM sizes and cancellation. Synthetic tests do not certify BASIC execution; VIC-20 and Plus/4 availability have separate real-firmware checks.")
