"""Exercise CPC audio preferences, activation, resume, mute and cleanup without firmware files.

Generated SOUND execution is covered separately by cpc-run.py with permitted,
locally supplied CPC ROMs.

By default, try Chromium, Firefox and WebKit with a fresh browser context for
each engine. Install matching Playwright browser runtimes with
`python -m playwright install chromium firefox webkit` on a supported host.
Unavailable runtimes are reported as UNAVAILABLE, never PASS. Use
--require-all-browsers in CI to make any unavailable runtime a failure, or
--browsers firefox webkit to select engines explicitly.
WebKit checks the Safari engine, not the installed Safari application.
"""
import argparse
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request
from playwright.sync_api import Error as PlaywrightError, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def run_scenarios(browser, base, port):
    """Run the identical firmware-free assertions in each browser engine."""
    with browser.new_context() as browser_context:
        with browser_context.new_page() as page:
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
            page.locator("#machineSelect").select_option("CPC464")
            page.locator("#formatSelect").select_option("dsk")
            assert not page.locator("#cpcDdi1Group").is_hidden()
            assert not page.locator("#cpcDdi1Toggle").is_checked()
            assert page.locator("#runButton").is_disabled()
            page.locator("#cpcDdi1Group").click()
            assert not page.locator("#runButton").is_disabled()
            page.locator("#cpcDdi1Group").click()
            assert page.locator("#runButton").is_disabled()
            page.locator("#formatSelect").select_option("cdt")

            ddi1 = page.evaluate("""async () => {
              const catalog=await (await fetch('api.php?action=catalog')).json();
              const built=await (await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'CPC464',format:'dsk',filename:'ddi1-check.bas',
                  source:'10 PRINT "DDI1"\\\\n20 GOTO 10\\\\n'})
              })).json();
              if(!built.ok)throw Error(JSON.stringify(built));
              const decode=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
              const {prepareMachineProgram}=await import('./assets/prepared-machine-loader.js');
              const firmware={os:new Uint8Array(16384),basic:new Uint8Array(16384),
                amsdos:new Uint8Array(16384).fill(0xA5)};
              let rejected=false;
              try {
                await prepareMachineProgram({id:'CPC464',format:'dsk',
                  programFilename:built.filename,programBytes:decode(built.data),firmware});
              } catch(error) { rejected=/select the optional DDI-1/.test(error.message); }
              if(!rejected)throw Error('CPC464 DSK preparation did not require DDI-1 selection');
              const prepared=await prepareMachineProgram({id:'CPC464',format:'dsk',ddi1:true,
                programFilename:built.filename,programBytes:decode(built.data),firmware});
              try {
                const machine=prepared.machine;
                return {model:machine.model,hasFdc:machine.hasFdc,
                  mounted:Boolean(machine.services.disks.image('a')),
                  amsdos:machine.memory.getUpperRom(7)[0]};
              } finally { prepared.exit(); }
            }""")
            assert ddi1 == {"model": "cpc464", "hasFdc": True, "mounted": True, "amsdos": 0xA5}
            tape = page.evaluate("""async () => {
              const catalog=await (await fetch('api.php?action=catalog')).json();
              const response=await fetch('api.php?action=convert',{
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'CPC464',format:'cdt',filename:'sound.bas',
                  source:'10 SOUND 1,100,100\\\\n20 GOTO 10\\\\n'})
              });
              const result=await response.json();
              if(!response.ok||!result.ok)throw Error(JSON.stringify(result));
              return result.data;
            }""")
            scenarios = [("CPC464", None, None), ("CPC664", None, None), ("CPC6128", None, None),
                         ("CPC464", "resolve", None), ("CPC464", "reject", None),
                         ("CPC464", None, "resolve"), ("CPC464", None, "reject")]
            for scenario, (machine_id, pending_outcome, resume_outcome) in enumerate(scenarios):
                print(f"  {machine_id}: pending start={pending_outcome or 'normal'}, "
                      f"pending resume={resume_outcome or 'normal'}", flush=True)
                frame_name = f"cpc-audio-{machine_id}-{scenario}"
                page.evaluate("""({machineId, frameName, tape}) => {
                  const host=document.querySelector('#audioTestHost') ||
                    document.body.appendChild(document.createElement('div'));
                  host.id='audioTestHost';
                  window.__closedAudioFrames ||= [];
                  const frame=document.createElement('iframe');
                  frame.name=frameName;
                  frame.src='./assets/emulator/zx84/index.html';
                  host.append(frame);
                  addEventListener('message',event=>{
                    if(event.source===frame.contentWindow &&
                      event.data?.type==='batoco-machine-close') frame.remove();
                  });
                  frame.addEventListener('load',async ()=>{
                    const runner=frame.contentWindow;
                    const NativeAudioContext=runner.AudioContext;
                    runner.__audioAttempts=0;
                    runner.__audioContexts=[];
                    runner.__failureMode='constructor';
                    runner.AudioContext=function(...args) {
                      runner.__audioAttempts++;
                      if(runner.__failureMode==='constructor') throw Error('Audio permission denied');
                      const context=new NativeAudioContext(...args);
                      runner.__audioContexts.push(context);
                      return runner.__testAudioContext=context;
                    };
                    runner.AudioContext.prototype=NativeAudioContext.prototype;
                    const createGain=NativeAudioContext.prototype.createGain;
                    NativeAudioContext.prototype.createGain=function(...args) {
                      if(runner.__failureMode==='gain') throw Error('Audio setup failed');
                      const gain=createGain.apply(this,args);
                      this.__testGain=gain;
                      return gain;
                    };
                    const close=NativeAudioContext.prototype.close;
                    NativeAudioContext.prototype.close=function(...args) {
                      parent.postMessage({type:'cpc-test-audio-closed',machineId},location.origin);
                      return close.apply(this,args);
                    };
                    const {createPendingRunCore}=await runner.eval("import('./cores.js')");
                    const probe=createPendingRunCore(machineId);
                    const prototype=Object.getPrototypeOf(probe);
                    const start=prototype.start;
                    prototype.start=function(...args) {
                       runner.__machineStarts=(runner.__machineStarts||0)+1;
                      runner.__testMachine=this;
                      return start.apply(this,args).then(async ()=>{
                        if(runner.__failureMode==='suspended') await this.audio.ctx.suspend();
                        if(runner.__failureMode==='deferred') {
                          await new Promise((resolve,reject)=>{
                            runner.__settleAudio=outcome=>outcome==='reject'
                              ?reject(Error('Delayed audio rejection')):resolve();
                          });
                        }
                      });
                    };
                    probe.destroy();
                    runner.postMessage({
                      type:'batoco-machine-start',channel:frameName,id:machineId,title:machineId,
                      firmware:{
                        os:new Uint8Array(16384),basic:new Uint8Array(16384),
                        ...(machineId==='CPC464'?{}:{amsdos:new Uint8Array(16384)})
                      },
                      programBytes:Uint8Array.from(atob(tape),character=>character.charCodeAt(0)),
                      format:'cdt'
                    },location.origin);
                  },{once:true});
                  addEventListener('message',event=>{
                    if(event.data?.type==='cpc-test-audio-closed') {
                      window.__closedAudioFrames.push(event.data.machineId);
                    }
                  });
                }""", {"machineId": machine_id, "frameName": frame_name, "tape": tape})
                page.wait_for_function(
                    """name => {
                      const frame=[...document.querySelectorAll('#audioTestHost iframe')]
                        .find(item=>item.name===name);
                      return frame?.contentDocument?.querySelector('#cpcAudioControls')?.hidden===false;
                    }""", arg=frame_name, timeout=20000)
                runner = next(frame for frame in page.frames if frame.name == frame_name)
                sound = runner.locator("#soundToggle")
                volume = runner.locator("#soundVolume")
                assert runner.locator("#cpcAudioControls").is_visible()
                assert volume.get_attribute("min") == "0"
                assert volume.get_attribute("max") == "100"
                expected_volume = "70" if scenario == 0 else "55"
                assert volume.input_value() == expected_volume
                assert runner.locator("#soundVolumeValue").text_content() == expected_volume + "%"
                assert volume.get_attribute("aria-valuetext") == expected_volume + "%"
                assert sound.get_attribute("aria-pressed") == "false"
                assert sound.text_content() == "Sound off"
                assert runner.evaluate("window.__audioAttempts") == 0
                assert runner.evaluate("window.__testAudioContext === undefined")
                volume.evaluate("""element => {
                  element.value='30';
                  element.dispatchEvent(new Event('input',{bubbles:true}));
                }""")
                assert runner.locator("#soundVolumeValue").text_content() == "30%"
                assert page.evaluate("localStorage.getItem('batoco.cpc.volume')") == "30"
                assert runner.evaluate("window.__testAudioContext === undefined")
                for attempt, failure in enumerate(["constructor", "gain", "suspended"], 1):
                    runner.evaluate("(mode)=>window.__failureMode=mode", failure)
                    sound.click()
                    runner.wait_for_function(
                        "document.querySelector('#soundHelp').hasAttribute('data-error') &&"
                        "!document.querySelector('#soundToggle').disabled &&"
                        "document.querySelector('#soundToggle').textContent==='Retry sound'")
                    assert sound.get_attribute("aria-pressed") == "false"
                    assert sound.get_attribute("aria-label") == "Retry CPC sound"
                    assert "Click Retry sound" in runner.locator("#soundHelp").text_content()
                    assert runner.evaluate("window.__audioAttempts") == attempt
                    assert runner.evaluate("""window.__testMachine.starting===false &&
                        window.__testMachine.running===false &&
                        window.__testMachine.destroyed===false &&
                        window.__testMachine.audio.pendingVolume===0 &&
                        window.__testMachine.audio.ctx===null""")
                    runner.wait_for_function(
                        "window.__audioContexts.every(context=>context.state==='closed')")
                    # Neither a new volume nor elapsed frames may retry audio.
                    volume.fill("30")
                    runner.evaluate("""() => {
                      const machine=window.__testMachine;
                      const tick=machine.tick;
                      machine.tick=function(...args) {
                        window.__silentTicks=(window.__silentTicks||0)+1;
                        return tick.apply(this,args);
                      };
                      window.__silentTicks=0;
                    }""")
                    runner.wait_for_function("window.__silentTicks>=3")
                    assert runner.evaluate("window.__audioAttempts") == attempt
                    assert runner.locator("#soundHelp").get_attribute("data-error") == ""

                runner.evaluate("window.__failureMode='deferred'")
                sound.click()
                runner.wait_for_function("typeof window.__settleAudio==='function'")
                assert sound.is_disabled()
                assert sound.get_attribute("aria-pressed") == "false"
                assert runner.evaluate("window.__testAudioContext.__testGain.gain.value") == 0
                assert runner.locator("#soundHelp").get_attribute("data-error") == ""
                # Even programmatic duplicate clicks cannot overlap startup.
                sound.evaluate("element=>element.dispatchEvent(new MouseEvent('click'))")
                assert runner.evaluate("window.__audioAttempts") == 4
                if pending_outcome:
                    before = runner.locator("#soundHelp").text_content()
                    runner.evaluate("""outcome => {
                      dispatchEvent(new PageTransitionEvent('pagehide'));
                      window.__settleAudio(outcome);
                    }""", pending_outcome)
                    runner.wait_for_function(
                        "window.__testMachine.destroyed && window.__testAudioContext.state==='closed'")
                    # Let both the pending handler and disposal continuation settle.
                    runner.evaluate("()=>new Promise(resolve=>setTimeout(resolve,50))")
                    assert sound.get_attribute("aria-pressed") == "false"
                    assert sound.is_disabled()
                    assert runner.locator("#soundHelp").text_content() == before
                    assert runner.evaluate("window.__testMachine.audio.pendingVolume") == 0
                    page.evaluate("""name=>[...document.querySelectorAll('#audioTestHost iframe')]
                      .find(frame=>frame.name===name).remove()""", frame_name)
                    page.evaluate("localStorage.setItem('batoco.cpc.volume','55')")
                    continue
                runner.evaluate("window.__settleAudio('resolve')")
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='true'")
                assert runner.locator("#soundHelp").get_attribute("data-error") is None
                assert runner.evaluate("window.__testAudioContext.state") == "running"
                assert abs(runner.evaluate("window.__testAudioContext.__testGain.gain.value") - 0.3) < 0.001
                volume.evaluate("""element => {
                  element.value='100';
                  element.dispatchEvent(new Event('input',{bubbles:true}));
                }""")
                assert abs(runner.evaluate("window.__testAudioContext.__testGain.gain.value") - 1) < 0.001
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='false'")
                assert runner.evaluate("window.__testAudioContext.__testGain.gain.value") == 0
                volume.evaluate("""element => {
                  element.value='55';
                  element.dispatchEvent(new Event('input',{bubbles:true}));
                }""")
                assert runner.evaluate("window.__testAudioContext.__testGain.gain.value") == 0
                sound.click()
                runner.wait_for_function(
                    "document.querySelector('#soundToggle').getAttribute('aria-pressed')==='true'")
                assert abs(runner.evaluate("window.__testAudioContext.__testGain.gain.value") - 0.55) < 0.001
                runner.evaluate("""() => {
                  const ctx=window.__testAudioContext;
                  const resume=ctx.resume.bind(ctx);
                  const state=Object.getOwnPropertyDescriptor(BaseAudioContext.prototype,'state').get;
                  // Not every engine can produce Safari's "interrupted" state.
                  // Keep real suspend/resume underneath a controlled state getter.
                  Object.defineProperty(ctx,'state',{get() {
                    const actual=state.call(ctx);
                    return actual==='suspended' && window.__interrupted ? 'interrupted' : actual;
                  }});
                  window.__resumeAttempts=0;
                  window.__nativeResume=resume;
                  ctx.resume=async () => {
                    window.__resumeAttempts++;
                    if(window.__resumeMode==='reject') throw Error('Resume permission denied');
                    if(window.__resumeMode==='blocked') return;
                    if(window.__resumeMode==='deferred') await new Promise((resolve,reject)=>{
                      window.__settleResume=outcome=>outcome==='reject'
                        ?reject(Error('Delayed resume rejection')):resolve();
                    });
                    // A closed context cannot become active again.
                    if(state.call(ctx)!=='closed') await resume();
                  };
                  window.__ticksBeforeResume=window.__silentTicks;
                }""")
                for muted in [False, True]:
                    if muted:
                        sound.click()
                    pressed = "false" if muted else "true"
                    runner.evaluate("""async muted => {
                      window.__interrupted=muted;
                      await window.__testAudioContext.suspend();
                    }""", muted)
                    runner.wait_for_function(
                        "document.querySelector('#soundToggle').textContent==='Resume sound'")
                    assert sound.get_attribute("aria-pressed") == pressed
                    assert sound.get_attribute("aria-label") == "Resume CPC audio playback"
                    assert runner.evaluate("window.__testAudioContext.state") == (
                        "interrupted" if muted else "suspended")
                    if muted:
                        assert "stay muted" in runner.locator("#soundHelp").text_content()
                    attempts_before = runner.evaluate("window.__resumeAttempts")
                    # Changing volume and allowing frames must never resume automatically.
                    volume.fill("45")
                    runner.evaluate("()=>new Promise(resolve=>setTimeout(resolve,80))")
                    assert runner.evaluate("window.__resumeAttempts") == attempts_before
                    expected_gain = 0 if muted else 0.45
                    for mode in ["reject", "blocked"]:
                        runner.evaluate("mode=>window.__resumeMode=mode", mode)
                        sound.click()
                        runner.wait_for_function(
                            "document.querySelector('#soundHelp').hasAttribute('data-error') &&"
                            "!document.querySelector('#soundToggle').disabled")
                        assert "could not be resumed" in runner.locator("#soundHelp").text_content()
                        assert ("Resume permission denied" if mode == "reject" else
                                "has not allowed audio playback") in runner.locator("#soundHelp").text_content()
                        assert sound.text_content() == "Resume sound"
                        assert sound.get_attribute("aria-pressed") == pressed
                        assert abs(runner.evaluate(
                            "window.__testAudioContext.__testGain.gain.value") - expected_gain) < 0.001
                    runner.evaluate("window.__resumeMode='deferred'; window.__settleResume=null")
                    sound.click()
                    runner.wait_for_function("typeof window.__settleResume==='function'")
                    assert sound.is_disabled()
                    assert sound.get_attribute("aria-pressed") == pressed
                    assert runner.locator("#soundHelp").text_content() == "Resuming CPC audio…"
                    # Duplicate clicks cannot start another resume or frame driver.
                    sound.evaluate("element=>element.dispatchEvent(new MouseEvent('click'))")
                    assert runner.evaluate("window.__resumeAttempts") == attempts_before + 3
                    assert runner.evaluate("window.__machineStarts") == 4
                    assert runner.evaluate("window.__audioAttempts") == 4
                    assert runner.evaluate("window.__silentTicks===window.__ticksBeforeResume")
                    # Volume changes while awaiting resume must respect the mute choice.
                    volume.fill("55")
                    if resume_outcome and muted == (resume_outcome == "reject"):
                        before = runner.locator("#soundHelp").text_content()
                        runner.evaluate("""outcome => {
                          dispatchEvent(new PageTransitionEvent('pagehide'));
                          window.__settleResume(outcome);
                        }""", resume_outcome)
                        runner.wait_for_function(
                            "window.__testMachine.destroyed && window.__testAudioContext.state==='closed'")
                        runner.evaluate("()=>new Promise(resolve=>setTimeout(resolve,50))")
                        assert sound.is_disabled()
                        assert sound.get_attribute("aria-pressed") == pressed
                        assert runner.locator("#soundHelp").text_content() == before
                        # State events and clicks after close must not update or retry.
                        runner.evaluate("window.__testAudioContext.dispatchEvent(new Event('statechange'))")
                        sound.evaluate("element=>element.dispatchEvent(new MouseEvent('click'))")
                        assert runner.evaluate("window.__resumeAttempts") == attempts_before + 3
                        assert runner.evaluate("window.__testMachine.audio.ctx===null")
                        assert runner.evaluate("window.__machineStarts") == 4
                        break
                    runner.evaluate("window.__settleResume('resolve')")
                    runner.wait_for_function(
                        "window.__testAudioContext.state==='running' &&"
                        "!document.querySelector('#soundToggle').disabled")
                    assert runner.locator("#soundHelp").get_attribute("data-error") is None
                    assert sound.get_attribute("aria-pressed") == pressed
                    assert sound.text_content() == ("Sound off" if muted else "Sound on")
                    assert abs(runner.evaluate(
                        "window.__testAudioContext.__testGain.gain.value") - (0 if muted else 0.55)) < 0.001
                    assert runner.evaluate("window.__machineStarts") == 4
                    # Also handle an external browser recovery, without a button click.
                    runner.evaluate("()=>window.__testAudioContext.suspend()")
                    runner.wait_for_function(
                        "document.querySelector('#soundToggle').textContent==='Resume sound'")
                    runner.evaluate("()=>window.__nativeResume()")
                    runner.wait_for_function(
                        "document.querySelector('#soundToggle').textContent!=='Resume sound'")
                    assert sound.get_attribute("aria-pressed") == pressed
                    assert runner.evaluate("window.__resumeAttempts") == attempts_before + 3
                if resume_outcome:
                    page.evaluate("""name=>[...document.querySelectorAll('#audioTestHost iframe')]
                      .find(frame=>frame.name===name).remove()""", frame_name)
                    continue
                if machine_id == "CPC6128":
                    # Removing a running iframe models parent cancellation
                    # after audio has been unlocked.
                    page.evaluate(
                        "(name)=>document.querySelectorAll('#audioTestHost iframe')"
                        ".forEach(frame=>{if(frame.name===name)frame.remove()})",
                        frame_name)
                else:
                    runner.locator("#screen").press("Escape")
                page.wait_for_function(
                    "(id)=>window.__closedAudioFrames.includes(id)", arg=machine_id)
                page.wait_for_function(
                    "(name)=>![...document.querySelectorAll('#audioTestHost iframe')].some(f=>f.name===name)",
                    arg=frame_name)
                assert page.evaluate("localStorage.getItem('batoco.cpc.volume')") == "55"
                if scenario == 0:
                    # A new parent document must retain the preference too.
                    page.reload(wait_until="networkidle")

            # Isolated runner documents also exercise saved endpoints, corrupt
            # preferences and blocked storage without needing firmware or audio.
            preference_page = page.context.new_page()
            preference_page.on("pageerror", lambda error: errors.append(str(error)))
            preference_page.route("**/*", local_only)
            preference_page.add_init_script("""
              window.__audioContextCreations = 0;
              const NativeAudioContext = window.AudioContext;
              if (NativeAudioContext) {
                window.AudioContext = new Proxy(NativeAudioContext, {
                  construct(target, args) {
                    window.__audioContextCreations++;
                    return Reflect.construct(target, args);
                  }
                });
              }
              if (sessionStorage.getItem('cpc-test-block-storage') === 'yes') {
                Storage.prototype.getItem = function() { throw new DOMException('Blocked', 'SecurityError'); };
                Storage.prototype.setItem = function() { throw new DOMException('Full', 'QuotaExceededError'); };
              }
            """)
            runner_url = base + "assets/emulator/zx84/index.html"
            cases = [(None, "70"), ("0", "0"), ("100", "100"),
                     ("42", "42"), ("", "70"), (" ", "70"),
                     ("garbage", "70"), ("-1", "70"), ("101", "70"),
                     ("NaN", "70"), ("Infinity", "70"), ("1.5", "70")]
            for saved, expected in cases:
                page.evaluate("""value => {
                  if (value === null) localStorage.removeItem('batoco.cpc.volume');
                  else localStorage.setItem('batoco.cpc.volume', value);
                }""", saved)
                preference_page.goto(runner_url, wait_until="networkidle")
                # The accessible text is updated by the module, not just HTML.
                preference_page.wait_for_function(
                    "document.querySelector('#soundVolume').getAttribute('aria-valuetext')"
                    "===document.querySelector('#soundVolume').value+'%'")
                assert preference_page.locator("#soundVolume").input_value() == expected
                assert preference_page.locator("#soundVolumeValue").text_content() == expected + "%"
                assert preference_page.locator("#soundToggle").get_attribute("aria-pressed") == "false"
                assert preference_page.evaluate("window.__audioContextCreations") == 0

            preference_page.evaluate("sessionStorage.setItem('cpc-test-block-storage', 'yes')")
            preference_page.reload(wait_until="networkidle")
            assert preference_page.locator("#soundVolume").input_value() == "70"
            preference_page.locator("#soundVolume").evaluate("""element => {
              element.value='25';
              element.dispatchEvent(new Event('input', {bubbles:true}));
            }""")
            assert preference_page.locator("#soundVolumeValue").text_content() == "25%"
            assert preference_page.locator("#soundVolume").get_attribute("aria-valuetext") == "25%"
            assert preference_page.locator("#soundToggle").get_attribute("aria-pressed") == "false"
            assert preference_page.evaluate("window.__audioContextCreations") == 0
            preference_page.close()
            assert not errors, errors
            assert not remote, remote


def run_browsers(playwright, names, base, port, require_all=False):
    """Only launch failures are unavailable; scenario failures always fail."""
    results = {}
    for name in names:
        options = {}
        if name == "chromium":
            executable = shutil.which("chromium")
            if executable:
                options["executable_path"] = executable
            options["args"] = ["--no-sandbox", "--disable-dev-shm-usage"]
        print(f"RUN {name}: CPC firmware-free audio controls", flush=True)
        try:
            browser = getattr(playwright, name).launch(**options)
        except PlaywrightError as error:
            results[name] = "UNAVAILABLE"
            print(f"UNAVAILABLE {name}: {error}", flush=True)
            continue
        try:
            run_scenarios(browser, base, port)
        except Exception:
            results[name] = "FAIL"
            print(f"FAIL {name}:", flush=True)
            traceback.print_exc()
        else:
            results[name] = "PASS"
            print(f"PASS {name}: silent startup, failed activation, explicit retry, "
                  "mute, resume, preferences and pending-start/resume cleanup", flush=True)
        finally:
            browser.close()
    print("CPC audio results: " + ", ".join(
        f"{name}={result}" for name, result in results.items()), flush=True)
    if "UNAVAILABLE" in results.values():
        print("Coverage incomplete: unavailable engines were NOT tested. Install matching "
              "Playwright browsers and their system dependencies on a supported host.",
              flush=True)
    return int("FAIL" in results.values()
               or "PASS" not in results.values()
               or (require_all and "UNAVAILABLE" in results.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browsers", nargs="+", choices=["chromium", "firefox", "webkit"],
                        default=["chromium", "firefox", "webkit"])
    parser.add_argument("--require-all-browsers", action="store_true",
                        help="Fail if any selected browser runtime is unavailable")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="batoco-cpc-audio-") as temp:
        shutil.copytree(ROOT / "batoco-editor", Path(temp) / "editor",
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
                    urllib.request.urlopen(base, timeout=1).close()
                    break
                except OSError:
                    if server.poll() is not None:
                        raise RuntimeError("CPC test PHP server exited before becoming ready")
                    time.sleep(.05)
            else:
                raise RuntimeError("CPC test PHP server did not become ready")
            with sync_playwright() as playwright:
                return run_browsers(playwright, list(dict.fromkeys(args.browsers)),
                                    base, port, args.require_all_browsers)
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    sys.exit(main())
