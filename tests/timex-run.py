"""Real TS2068-ROM BASIC and offline editor Run checks.

Usage: PLAYWRIGHT_NODEJS_PATH="$(command -v node)" python tests/timex-run.py ROM
ROM must be a permitted 24 KiB HOME-then-EXROM image. Firmware is read only,
split in memory, and uploaded only to a disposable copy, never bundled.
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
rom = Path(sys.argv[1]).read_bytes()
assert len(rom) == 24576, "Supply the combined 16 KiB HOME + 8 KiB EXROM image"
source = '10 PRINT "TIMEX ROM OK"\n20 LET A=6*7\n30 PRINT A\n40 STOP\n'
sound_source = "10 SOUND 7,62;0,110;8,15\n20 PAUSE 60\n30 SOUND 8,0;7,63\n40 GOTO 10\n"

with tempfile.TemporaryDirectory(prefix="batoco-timex-") as temp:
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
            page.on("pageerror", lambda e: errors.append(str(e)))

            def local_only(route):
                if route.request.url.startswith(f"http://127.0.0.1:{port}/"):
                    route.continue_()
                else:
                    remote.append(route.request.url)
                    route.abort()

            page.route("**/*", local_only)
            page.goto(base, wait_until="networkidle")
            results = page.evaluate(r"""async ({rom64,source}) => {
              const catalog=await (await fetch('api.php?action=catalog')).json();
              const raw=Uint8Array.from(atob(rom64),c=>c.charCodeAt(0));
              const {prepareMachineProgram}=await import('./assets/prepared-machine-loader.js');
              const results=[];
              const programs=[
                {source,label:'TIMEX ROM OK',lines:4},
                {source:'10 ON ERR GO TO 100\n20 LET Z=1/0\n30 STOP\n100 LET A=6*7\n110 ON ERR RESET\n120 PRINT "TIMEX EXT OK"\n130 PRINT A\n140 STOP\n',
                 label:'TIMEX EXT OK',lines:8},
                {source:'10 SOUND 7,62;0,110;8,15\n20 PAUSE 60\n30 SOUND 8,0;7,63\n40 GOTO 10\n',
                 sound:true,lines:4}
              ];
              for(const program of programs)
              for(const format of ['tap','tzx','wav','raw'])
              for(const program of (['tap','tzx'].includes(format)?programs:programs.slice(0,1)))
              for(const locale of ['uk','us']){
                const response=await fetch('api.php?action=convert',{
                  method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body:JSON.stringify({machine:'TIMEX',format,filename:'timex.bas',source:program.source})
                });
                const build=await response.json();
                if(!response.ok||!build.ok)throw new Error('Conversion failed: '+JSON.stringify(build));
                const prepared=await prepareMachineProgram({id:'TIMEX',
                  firmware:{home:raw.slice(0,16384),exrom:raw.slice(16384)},
                  programBytes:Uint8Array.from(atob(build.data),c=>c.charCodeAt(0)),format,locale});
                const m=prepared.machine;
                try {
                  let loaded=false;
                  for(let i=0;i<3000;i++){
                    m.tick();
                    if(m.services.tape.position>=m.services.tape.blocks.length &&
                        m.services.inspect.basicListing()?.length===program.lines){loaded=true;break;}
                    if(i%100===99)await new Promise(r=>setTimeout(r,0));
                  }
                  if(!loaded)throw new Error('Timex ROM did not load all BASIC lines');
                  for(let i=0;i<30;i++)m.tick();
                  const press=(code,key)=>{
                    m.services.input.keyDown({code,key});for(let i=0;i<5;i++)m.tick();
                    m.services.input.keyUp({code,key});for(let i=0;i<5;i++)m.tick();
                  };
                  press('KeyR','r');press('Enter','Enter');
                  for(let i=0;i<80;i++)m.tick();
                  if(program.sound){
                    let samples=0,peak=0;
                    const push=m.audio.pushSample.bind(m.audio);
                    m.audio.pushSample=(left,right)=>{
                      if(left!==0||right!==0){samples++;peak=Math.max(peak,Math.abs(left),Math.abs(right));}
                      push(left,right);
                    };
                    let heardCoreOutput=false,registers=[];
                    m.services.probe.transcribe.activate();
                    for(let i=0;i<400;i++){
                      m.tick();
                      registers=m.ay.getRegisters();
                      if(samples>0&&registers[8]===15){heardCoreOutput=true;break;}
                      if(i%40===39)await new Promise(r=>setTimeout(r,0));
                    }
                    if(!heardCoreOutput||registers[0]!==110||registers[7]!==62||registers[8]!==15)
                      throw new Error('TS2068 SOUND did not produce expected AY registers and core samples: '+
                        JSON.stringify({samples,peak,registers:Array.from(registers),
                          listing:m.services.inspect.basicListing(),
                          screen:m.services.probe.transcribe.run().text}));
                    results.push(`TS2068 SOUND AY core/${format}/${locale}`);
                    continue;
                  }
                  const variables=m.services.inspect.basicVars();
                  m.services.probe.transcribe.activate();
                  const screen=m.services.probe.transcribe.run().text;
                  if(!variables.some(v=>v.name==='a'&&v.value==='42') ||
                      !screen.includes(program.label)||!screen.includes('42'))
                    throw new Error('BASIC did not execute '+program.label+': '+JSON.stringify({variables,screen}));
                  results.push(`${program.label}/${format}/${locale}`);
                } finally {prepared.exit();}
              }
              return results;
            }""", {"rom64": base64.b64encode(rom).decode(), "source": source})
            print("Real-ROM checks:", ", ".join(results), flush=True)

            page.locator("#machineSelect").select_option("TIMEX")
            page.locator("#formatSelect").select_option("tap")
            page.locator("#source").fill(source)
            assert page.locator("#runButton").is_enabled(), "Timex TAP Run disabled"
            page.locator("#romManageButton").click()
            page.wait_for_function("!document.querySelector('#romUploadButton').disabled")
            assert "combined 24 KiB" in page.locator("#romPickerDescription").inner_text()
            with page.expect_file_chooser() as chooser:
                page.locator("#romUploadButton").click()
            chooser.value.set_files({"name": "ts2068.rom", "mimeType": "application/octet-stream",
                                     "buffer": rom})
            page.wait_for_function("document.querySelector('#romStatus').textContent.includes('saved as HOME and EXROM')")
            page.locator("#romUseButton").click()
            page.wait_for_function("document.querySelector('#romDialogTitle').textContent==='TS2068/TC2068 EXROM'")
            page.wait_for_function("!document.querySelector('#romUseButton').disabled")
            page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            catalog = page.request.get(base + "api.php?action=catalog").json()
            saved = page.request.get(base + "api.php?action=roms").json()["roms"]
            assert len(saved) == 2
            for item in saved:
                assert item["machine"] == "timex2068"
                data = page.request.get(base + "api.php?action=roms&file=" + item["file"]).json()
                expected = rom[:16384] if item["role"] == "timex2068home" else rom[16384:]
                assert base64.b64decode(data["rom"]["data"]) == expected, "Combined import changed ROM bytes"

            # Check actual canvas glyphs, including calculated output rather
            # than only the echoed source listing.
            for locale, fmt in [("uk", "tap"), ("us", "tzx"), ("uk", "wav"), ("us", "raw")]:
                page.locator("#formatSelect").select_option(fmt)
                page.locator("#runButton").click()
                page.locator("#emulatorHost iframe").wait_for()
                runner = page.frames[-1]
                runner.locator(f'[data-locale="{locale}"]').click()
                runner.wait_for_function("document.querySelector('#status').textContent.includes('received RUN')", timeout=90000)
                metrics = runner.evaluate("""async () => {
                  const {createPendingRunCore}=await import('./cores.js');
                  const m=createPendingRunCore('TIMEX'), screen=m.descriptor.screen;
                  m.destroy();return screen;
                }""")

                def output_visible():
                    return runner.evaluate("""({font,metrics})=>{
                      const c=document.querySelector('#screen');
                      const img=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
                      const matches=(text,line)=>{
                        for(let col=0;col<text.length;col++)for(let row=0;row<8;row++)for(let bit=0;bit<8;bit++){
                          const expected=!!(font[0x3c00+text.charCodeAt(col)*8+row]&(128>>bit));
                          const x=metrics.borderLeft+col*8+bit,y=metrics.borderTop+line*8+row;
                          const off=(y*c.width+x)*4;
                          const black=img[off]<100&&img[off+1]<100&&img[off+2]<100;
                          if(expected!==black)return false;
                        }return true;
                      };
                      return matches('TIMEX ROM OK',0)&&matches('42',1);
                    }""", {"font": list(rom[:16384]), "metrics": metrics})

                for _ in range(100):
                    if output_visible():
                        break
                    page.wait_for_timeout(100)
                assert output_visible(), f"Automatic {locale}/{fmt} LOAD/RUN did not produce calculated output"
                assert page.locator("#source").input_value() == source, "Run changed source"
                page.locator("#emulatorClose").click()
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
                page.wait_for_function("!document.querySelector('#runButton').disabled")

            # Exercise the real ROM's SOUND command and the isolated runner's
            # browser audio path separately from BASIC screen/output checks.
            page.locator("#formatSelect").select_option("tap")
            page.locator("#source").fill(sound_source)
            page.locator("#runButton").click()
            page.locator("#emulatorHost iframe").wait_for()
            runner = page.frames[-1]
            runner.evaluate("""async () => {
              const {AudioMixer,createPendingRunCore}=await import('./cores.js');
              window.__timexCoreSamples=0;
              window.__timexAudibleSamples=0;
              window.__timexAYRegisters=[];
              window.__timexMachineStarts=0;
              const probe=createPendingRunCore('TIMEX');
              const prototype=Object.getPrototypeOf(probe);
              const start=prototype.start;
              prototype.start=function(...args) {
                window.__timexMachineStarts++;
                return start.apply(this,args);
              };
              probe.destroy();
              const generate=AudioMixer.prototype.generateSamples;
              AudioMixer.prototype.generateSamples=function(audio,ay,...rest) {
                if(ay?.getRegisters) window.__timexAYRegisters=Array.from(ay.getRegisters());
                window.__timexLastMixer={
                  ayGain:this.ayGain,
                  contextState:audio?.ctx?.state || null,
                  registers:ay?.getRegisters ? Array.from(ay.getRegisters()) : []
                };
                if(audio && !audio.__timexHooked) {
                  const push=audio.pushSample.bind(audio);
                  audio.pushSample=(left,right)=>{
                    if(left!==0 || right!==0) {
                      window.__timexCoreSamples++;
                      if(audio.ctx?.state==='running')
                        window.__timexAudibleSamples++;
                    }
                    return push(left,right);
                  };
                  audio.__timexHooked=true;
                }
                return generate.call(this,audio,ay,...rest);
              };
              const NativeAudioContext=window.AudioContext;
              window.__timexAudioContexts=[];
              window.__timexAudioAttempts=0;
              window.__timexFailFirstAudio=true;
              window.AudioContext=function(...args) {
                window.__timexAudioAttempts++;
                if(window.__timexFailFirstAudio) {
                  window.__timexFailFirstAudio=false;
                  throw new Error('Audio setup denied');
                }
                const context=new NativeAudioContext(...args);
                window.__timexAudioContexts.push(context);
                return context;
              };
              window.AudioContext.prototype=NativeAudioContext.prototype;
              const createGain=NativeAudioContext.prototype.createGain;
              const close=NativeAudioContext.prototype.close;
              NativeAudioContext.prototype.close=function(...args) {
                const result=close.apply(this,args);
                result.then(()=>window.parent.__timexAudioCloseState=this.state);
                return result;
              };
              NativeAudioContext.prototype.createGain=function(...args) {
                const gain=createGain.apply(this,args);
                this.__timexTestGain=gain;
                return gain;
              };
            }""")
            runner.locator('[data-locale="us"]').click()
            runner.wait_for_function(
                "document.querySelector('#status').textContent.includes('received RUN')", timeout=90000)
            toggle = runner.locator("#timexSoundToggle")
            volume = runner.locator("#timexVolume")
            assert runner.locator("#timexAudioControls").is_visible()
            assert toggle.get_attribute("aria-pressed") == "false"
            assert volume.input_value() == "70"
            assert runner.evaluate("window.__timexAudioAttempts") == 0
            runner.wait_for_function("window.__timexCoreSamples>0", timeout=15000)
            runner.wait_for_function(
                "window.__timexAYRegisters[0]===110 &&"
                "window.__timexAYRegisters[7]===62 && window.__timexAYRegisters[8]===15",
                timeout=15000)
            registers = runner.evaluate("window.__timexAYRegisters")
            assert registers[0] == 110 and registers[7] == 62 and registers[8] == 15, \
                f"TS2068 BASIC SOUND did not configure the AY tone: {registers}"
            toggle.click()
            runner.wait_for_function(
                "document.querySelector('#timexSoundHelp').hasAttribute('data-error') &&"
                "document.querySelector('#timexSoundToggle').textContent==='Retry sound'")
            assert runner.evaluate("window.__timexAudioAttempts") == 1
            assert toggle.get_attribute("aria-pressed") == "false"
            assert runner.evaluate("window.__timexAudioContexts.length") == 0
            runner.evaluate("window.__timexSamplesBeforeUnlock=window.__timexCoreSamples")
            toggle.click()
            runner.wait_for_function(
                "document.querySelector('#timexSoundToggle').getAttribute('aria-pressed')==='true'")
            page.wait_for_timeout(1000)
            audio_metrics = runner.evaluate("""() => ({
              coreSamples:window.__timexCoreSamples,
              coreSamplesBeforeUnlock:window.__timexSamplesBeforeUnlock,
              audibleSamples:window.__timexAudibleSamples,
              lastMixer:window.__timexLastMixer,
              contexts:window.__timexAudioContexts.map(context=>({
                state:context.state,gain:context.__timexTestGain?.gain.value
              }))
            })""")
            assert audio_metrics["audibleSamples"] > 0 and \
                audio_metrics["coreSamples"] > audio_metrics["coreSamplesBeforeUnlock"], audio_metrics
            assert runner.evaluate("window.__timexAudioAttempts") == 2
            assert runner.evaluate("window.__timexAudioContexts[0].state") == "running"
            assert abs(runner.evaluate(
                "window.__timexAudioContexts[0].__timexTestGain.gain.value") - 0.7) < 0.001
            volume.fill("35")
            assert abs(runner.evaluate(
                "window.__timexAudioContexts[0].__timexTestGain.gain.value") - 0.35) < 0.001
            runner.evaluate("window.__timexAudioContexts[0].suspend()")
            runner.wait_for_function(
                "document.querySelector('#timexSoundToggle').textContent==='Resume sound'")
            assert toggle.get_attribute("aria-pressed") == "true"
            toggle.click()
            runner.wait_for_function(
                "window.__timexAudioContexts[0].state==='running' &&"
                "document.querySelector('#timexSoundToggle').textContent==='Sound on'")
            assert abs(runner.evaluate(
                "window.__timexAudioContexts[0].__timexTestGain.gain.value") - 0.35) < 0.001
            toggle.click()
            assert toggle.get_attribute("aria-pressed") == "false"
            assert runner.evaluate("window.__timexAudioContexts[0].__timexTestGain.gain.value") == 0
            runner.evaluate("window.__timexAudioContexts[0].suspend()")
            runner.wait_for_function(
                "document.querySelector('#timexSoundToggle').textContent==='Resume sound'")
            assert toggle.get_attribute("aria-pressed") == "false"
            toggle.click()
            runner.wait_for_function(
                "window.__timexAudioContexts[0].state==='running' &&"
                "document.querySelector('#timexSoundToggle').textContent==='Sound off'")
            assert runner.evaluate("window.__timexAudioContexts[0].__timexTestGain.gain.value") == 0
            toggle.click()
            assert toggle.get_attribute("aria-pressed") == "true"
            assert abs(runner.evaluate(
                "window.__timexAudioContexts[0].__timexTestGain.gain.value") - 0.35) < 0.001
            assert runner.evaluate("window.__timexMachineStarts") == 2, \
                "Muting or recovering audio restarted the emulator frame driver"
            runner.locator("#screen").press("Escape")
            page.wait_for_function(
                "document.querySelectorAll('#emulatorHost iframe').length===0")
            page.wait_for_function("window.__timexAudioCloseState==='closed'")
            assert page.evaluate("localStorage.getItem('batoco.timex.volume')") == "35"

            for fmt in ["raw", "wav"]:
                page.locator("#formatSelect").select_option(fmt)
                assert page.locator("#runButton").is_disabled(), f"Unsupported {fmt} Run enabled"
            assert not errors, errors
            assert not remote, remote
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)

print("Passed Timex firmware-backed BASIC, ON ERR, TAP/TZX, PAL/NTSC, combined-ROM import and offline editor Run checks.")
