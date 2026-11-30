"""Real +3 editor Run, persistence, lifecycle and offline XAMPP-subfolder checks.

Usage: PLAYWRIGHT_NODEJS_PATH="$(command -v node)" python tests/plus3-run.py ROM_DIR
ROM_DIR is an external permitted spectrum-roms set; nothing is bundled.
All uploads go to a disposable PHP installation, never the actual app folder.
"""
from pathlib import Path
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
ROM_ROOT = Path(sys.argv[1]).resolve()
TITLES = [
    "Spectrum +3 ROM 0 — 128K editor",
    "Spectrum +3 ROM 1 — syntax checker",
    "Spectrum +3 ROM 2 — +3DOS",
    "Spectrum +3 ROM 3 — 48K BASIC",
]
roms = [(ROM_ROOT / f"plus3-{i}.rom").read_bytes() for i in range(4)]
assert all(len(data) == 16384 for data in roms)
font_rom = list(roms[3])
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-plus3-") as temp:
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
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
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
            page.locator("#machineSelect").select_option("PLUS3")
            check(page.locator("#formatSelect").input_value() == "dos", "Wrong +3 container")
            check(not page.locator("#runButton").is_disabled(), "Verified +3 Run disabled")
            source = '10 PRINT "EDITOR PLUS3 FIRST"\n20 GO TO 20\n'
            page.locator("#source").fill(source)
            page.locator("#filename").fill("plus3.bas")
            page.locator("#runButton").click()
            for i, title in enumerate(TITLES):
                page.wait_for_function("(title)=>document.querySelector('#romDialog').open && document.querySelector('#romDialogTitle').textContent===title", arg=title)
                check("16" in page.locator("#romPickerDescription").inner_text(), "Wrong page size")
                with page.expect_file_chooser() as chooser:
                    page.locator("#romUploadButton").click()
                chooser.value.set_files({"name": f"plus3-{i}.rom",
                                        "mimeType": "application/octet-stream", "buffer": roms[i]})
            page.wait_for_function("document.querySelector('#outputTitle').textContent==='Spectrum +3 started'", timeout=45000)
            check(page.locator("#emulatorHost iframe").count() == 1, "No isolated +3 runner")
            runner = page.frames[-1]
            # OCR the actual CPU-produced canvas using the actual ROM glyphs.
            metrics = runner.evaluate("""async () => {
              const {createPendingRunCore}=await import('./cores.js');
              const m=createPendingRunCore('PLUS3');const screen=m.descriptor.screen;m.destroy();return screen;
            }""")

            def screen_contains(text):
                return runner.evaluate("""({text,font,metrics})=>{
                  const canvas=document.querySelector('#screen');
                  const image=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
                  for(let col=0;col<text.length;col++)for(let row=0;row<8;row++)for(let bit=0;bit<8;bit++){
                    const expected=!!(font[0x3c00+text.charCodeAt(col)*8+row]&(128>>bit));
                    const x=metrics.borderLeft+col*8+bit,y=metrics.borderTop+row;
                    const offset=(y*canvas.width+x)*4;
                    const black=image[offset]<100&&image[offset+1]<100&&image[offset+2]<100;
                    if(expected!==black)return false;
                  }return true;
                }""", {"text": text, "font": font_rom, "metrics": metrics})

            for _ in range(100):
                if screen_contains("EDITOR PLUS3 FIRST"):
                    break
                time.sleep(.1)
            check(screen_contains("EDITOR PLUS3 FIRST"), "The real +3 CPU did not PRINT the editor's source")
            page.screenshot(path=str(ROOT / "generated-artifacts/plus3-editor-run.png"))
            check(page.locator("#source").input_value() == source, "Run changed source")
            saved = page.request.get(base + "api.php?action=roms").json()["roms"]
            check(len(saved) == 4, "Four ROM pages were not persisted")
            canvas = runner.locator("#screen")
            canvas.focus()
            check(runner.evaluate("document.activeElement.id==='screen'"), "Keyboard focus not on emulator")
            # Hold a real BREAK chord across several CPU frames.
            before = canvas.evaluate("(c)=>c.toDataURL()")
            page.keyboard.down("Shift")
            page.keyboard.down("Space")
            page.wait_for_timeout(200)
            page.keyboard.up("Space")
            page.keyboard.up("Shift")
            page.wait_for_timeout(200)
            check(canvas.evaluate("(c)=>c.toDataURL()") != before, "Keyboard BREAK did not reach the ROM")
            canvas.press("Escape")
            page.wait_for_function("!document.querySelector('#emulatorDialog').open")
            check(page.locator("#emulatorHost iframe").count() == 0, "Escape left a background iframe")
            page.wait_for_function("!document.querySelector('#runButton').disabled")

            # Existing Spectrum role remains separate and runs after +3 closes.
            page.locator("#machineSelect").select_option("SPECTRUM")
            check("not selected" in page.locator("#selectedRomStatus").inner_text(), "+3 page was inferred as Spectrum ROM")
            page.locator("#runButton").click()
            page.locator("#romDialog[open]").wait_for()
            with page.expect_file_chooser() as chooser:
                page.locator("#romUploadButton").click()
            chooser.value.set_files({"name": "spectrum48-test.rom", "mimeType": "application/octet-stream",
                                    "buffer": (ROM_ROOT / "48.rom").read_bytes()})
            page.wait_for_function("document.querySelector('#outputTitle').textContent==='Spectrum 48K started'", timeout=30000)
            page.locator("#emulatorClose").click()
            page.wait_for_function("!document.querySelector('#emulatorDialog').open")
            page.wait_for_function("document.querySelectorAll('#emulatorHost canvas').length === 0")
            check(page.locator("#emulatorHost canvas").count() == 0, "Spectrum display survived close")

            # Reload loses memory selections but not files; choose each labelled page again.
            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("PLUS3")
            second = '10 PRINT "EDITOR PLUS3 SECOND"\n20 GO TO 20\n'
            page.locator("#source").fill(second)
            page.locator("#romManageButton").click()
            for i, title in enumerate(TITLES):
                page.wait_for_function("(title)=>document.querySelector('#romDialog').open && document.querySelector('#romDialogTitle').textContent===title", arg=title)
                page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                option = page.locator("#savedRomSelect option").filter(has_text=f"plus3-{i}-").first
                page.locator("#savedRomSelect").select_option(option.get_attribute("value"))
                page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check(page.locator("#source").input_value() == second, "ROM reuse replaced source")
            page.locator("#runButton").click()
            page.wait_for_function("document.querySelector('#outputTitle').textContent==='Spectrum +3 started'", timeout=45000)
            runner = page.frames[-1]
            for _ in range(100):
                if screen_contains("EDITOR PLUS3 SECOND"):
                    break
                time.sleep(.1)
            check(screen_contains("EDITOR PLUS3 SECOND"), "Reopen replayed stale BASIC instead of freshly built source")
            page.locator("#emulatorClose").click()
            page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")

            # Cancel during startup; the app must become usable immediately.
            page.locator("#runButton").click()
            page.locator("#emulatorDialog[open]").wait_for()
            page.locator("#emulatorClose").click()
            page.wait_for_function("!document.querySelector('#runButton').disabled", timeout=3000)
            check(page.locator("#emulatorHost iframe").count() == 0, "Cancellation leaked a runner")

            # All prepared firmware profiles round-trip through PHP, but never enable Run.
            catalog = page.request.get(base + "api.php?action=catalog").json()
            profiles = page.evaluate("""async()=>{
              const {firmwareProfiles}=await import('./assets/firmware-profiles.js');return firmwareProfiles;
            }""")
            for id in ["VIC20", "PLUS4", "C128", "ZX80", "ZX81"]:
                for role in profiles[id]:
                    name = f"synthetic-{id.lower()}-{role['key'].lower()}.rom"
                    response = page.request.post(base + "api.php?action=roms",
                        headers={"X-CSRF-Token": catalog["csrfToken"]},
                        multipart={"role": role["role"], "rom": {
                            "name": name, "mimeType": "application/octet-stream",
                            "buffer": bytes(role["bytes"]),
                        }})
                    check(response.ok, f"Firmware storage rejected {role['role']}")
                    wrong = page.request.post(base + "api.php?action=roms",
                        headers={"X-CSRF-Token": catalog["csrfToken"]},
                        multipart={"role": role["role"], "rom": {
                            "name": "wrong.rom", "mimeType": "application/octet-stream",
                            "buffer": bytes(4096 if role["bytes"] != 4096 else 8192),
                        }})
                    check(wrong.status == 422, "Wrong firmware role size accepted")
                page.locator("#machineSelect").select_option(id)
                if id == "VIC20":
                    check(page.locator("#formatSelect").input_value() == "prg",
                          "VIC-20 did not select its verified PRG container")
                    check(not page.locator("#runButton").is_disabled(),
                          "Verified VIC-20 PRG Run was disabled")
                    page.locator("#formatSelect").select_option("raw")
                    check(page.locator("#runButton").is_disabled(),
                          "VIC-20 raw output incorrectly enabled Run")
                    page.locator("#formatSelect").select_option("prg")
                elif id == "PLUS4":
                    check(page.locator("#formatSelect").input_value() == "prg",
                          "Plus/4 did not select its verified PRG container")
                    check(not page.locator("#runButton").is_disabled(),
                          "Verified Plus/4 PRG Run was disabled")
                    page.locator("#formatSelect").select_option("raw")
                    check(page.locator("#runButton").is_disabled(),
                          "Plus/4 raw output incorrectly enabled Run")
                    page.locator("#formatSelect").select_option("prg")
                elif id == "C128":
                    check(page.locator("#runButton").is_disabled(), f"Unverified {id} enabled")
                else:
                    expected_format = "o" if id == "ZX80" else "p"
                    check(page.locator("#formatSelect").input_value() == expected_format,
                          f"Wrong native container selected for {id}")
                    check(not page.locator("#runButton").is_disabled(),
                          f"Verified native {id} Run was disabled")
                    page.locator("#formatSelect").select_option("wav")
                    check(page.locator("#runButton").is_disabled(),
                          f"Non-native {id} format incorrectly enabled Run")
                    page.locator("#formatSelect").select_option(expected_format)
                page.locator("#romManageButton").click()
                for role in profiles[id]:
                    page.wait_for_function("(t)=>document.querySelector('#romDialog').open && document.querySelector('#romDialogTitle').textContent===t", arg=role["title"])
                    page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                    option = page.locator("#savedRomSelect option").filter(
                        has_text=f"synthetic-{id.lower()}-{role['key'].lower()}-").first
                    page.locator("#savedRomSelect").select_option(option.get_attribute("value"))
                    page.locator("#romUseButton").click()
                page.wait_for_function("!document.querySelector('#romDialog').open")
                if id == "VIC20":
                    check(not page.locator("#runButton").is_disabled(),
                          "Saved VIC-20 firmware disabled the verified PRG adapter")
                elif id == "PLUS4":
                    check(not page.locator("#runButton").is_disabled(),
                          "Saved Plus/4 firmware disabled the verified PRG adapter")
                elif id == "C128":
                    check(page.locator("#runButton").is_disabled(), f"Saving firmware enabled {id}")
                else:
                    check(not page.locator("#runButton").is_disabled(),
                          f"Saving matching firmware disabled verified {id} Run")

            check(not errors, "Browser errors: " + str(errors))
            check(not remote, "External runtime requests: " + str(remote))
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)
print(f"Passed {checks} +3 editor/firmware/lifecycle checks with real permitted ROMs, local resources and an HTTP subfolder.")
