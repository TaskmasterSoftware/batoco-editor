"""Firmware-backed Plus/4 BASIC 3.5 Run and lifecycle checks.

Usage: python3 tests/plus4-run.py KERNAL BASIC FUNCTION_LOW FUNCTION_HIGH
Pass separately permitted, matching 16 KiB images. They are used only as
temporary local test inputs and are never copied to the application.
"""
from pathlib import Path
import base64
import importlib.util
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
if len(sys.argv) != 5:
    raise SystemExit("Supply permitted Plus/4 KERNAL, BASIC 3.5, 3-plus-1 low and high ROM paths.")

ROM_FILES = [
    ("kernal", "Plus/4 PAL KERNAL ROM", Path(sys.argv[1]).resolve(), "plus4-kernal.rom"),
    ("basic", "Plus/4 BASIC 3.5 ROM", Path(sys.argv[2]).resolve(), "plus4-basic.rom"),
    ("functionLow", "Plus/4 3-plus-1 low ROM", Path(sys.argv[3]).resolve(), "plus4-3plus1-low.rom"),
    ("functionHigh", "Plus/4 3-plus-1 high ROM", Path(sys.argv[4]).resolve(), "plus4-3plus1-high.rom"),
]
ROMS = {key: path.read_bytes() for key, _, path, _ in ROM_FILES}
for key, title, _, _ in ROM_FILES:
    assert len(ROMS[key]) == 16384, f"{title} must be exactly 16 KiB"

checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-plus4-run-") as temp:
    app_root = Path(temp) / "editor"
    shutil.copytree(ROOT / "batoco-editor", app_root,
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

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                                args=["--no-sandbox", "--disable-dev-shm-usage"])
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
            page.locator("#source:not([disabled])").wait_for()
            page.locator("#machineSelect").select_option("PLUS4")
            check(page.locator("#formatSelect").input_value() == "prg",
                  "Plus/4 did not default to BASIC PRG")
            check(not page.locator("#runButton").is_disabled(),
                  "Verified Plus/4 BASIC PRG Run was unavailable")
            page.locator("#formatSelect").select_option("raw")
            check(page.locator("#runButton").is_disabled(),
                  "Plus/4 raw output incorrectly enabled Run")
            page.locator("#formatSelect").select_option("prg")

            catalog = page.request.get(base + "api.php?action=catalog").json()
            check(page.request.get(base + "assets/emulator/zx84/cores.js").status == 200,
                  "ZX84 runtime failed under the HTTP subfolder")
            for role in ["plus4kernal", "plus4basic", "plus4functionlow", "plus4functionhigh"]:
                response = page.request.post(
                    base + "api.php?action=roms",
                    headers={"X-CSRF-Token": catalog["csrfToken"]},
                    multipart={"role": role, "rom": {
                        "name": "wrong-size.rom",
                        "mimeType": "application/octet-stream",
                        "buffer": bytes(8192),
                    }},
                )
                check(response.status == 422, f"Wrong-size firmware was accepted for {role}")

            source = '10 PRINT "PLUS4 PASS"\n20 GOTO 10\n'
            built = page.evaluate("""async csrf => {
              const response = await fetch('api.php?action=convert', {
                method: 'POST',
                headers: {'Content-Type':'application/json', 'X-CSRF-Token':csrf},
                body: JSON.stringify({machine:'PLUS4',format:'prg',filename:'plus4-test.bas',
                  source:'10 PRINT "PLUS4 PASS"\\\\n20 GOTO 10\\\\n'})
              });
              return await response.json();
            }""", catalog["csrfToken"])
            check(built.get("ok") is True, "Plus/4 BASIC 3.5 test program did not convert")
            encoded_roms = {key: base64.b64encode(value).decode() for key, value in ROMS.items()}
            actual = page.evaluate("""async ({firmware, prg}) => {
              const decode = value => Uint8Array.from(atob(value), char => char.charCodeAt(0));
              const {prepareMachineProgram, inspectCommodoreBasic} =
                await import('./assets/prepared-machine-loader.js');
              const bytes = decode(prg);
              const inspected = inspectCommodoreBasic(bytes, 'PLUS4');
              const images = Object.fromEntries(Object.entries(firmware).map(
                ([key, value]) => [key, decode(value)]));
              const prepared = await prepareMachineProgram({id:'PLUS4',firmware:images,programBytes:bytes});
              const machine = prepared.machine;
              let screen = '';
              for (let frame=0; frame<240; frame++) {
                machine.tick();
                screen = machine.ocrScreenStyled().text;
                if (screen.includes('PLUS4 PASS')) break;
              }
              const result = {
                start: inspected.start, end: inspected.start + bytes.length - 2,
                listing: machine.services.inspect.basicListing(),
                screen, verified: prepared.verified
              };
              prepared.exit();
              return result;
            }""", {"firmware": encoded_roms, "prg": built["data"]})
            check(actual["start"] == 0x1001, "Plus/4 BASIC PRG did not load at $1001")
            check(actual["end"] <= 0xFD00, "Plus/4 PRG exceeded its supported RAM area")
            check("PLUS4 PASS" in actual["screen"],
                  "Permitted Plus/4 firmware did not execute converted BASIC output")
            check('PRINT "PLUS4 PASS"' in str(actual["listing"]),
                  "The Plus/4 BASIC listing omitted the generated source")
            check(actual["verified"] is True,
                  "The Plus/4 loader did not mark the tested machine as verified")

            # BASIC and KERNAL share the same size but are not interchangeable.
            wrong_roles = page.evaluate("""async ({firmware, prg}) => {
              const decode = value => Uint8Array.from(atob(value), char => char.charCodeAt(0));
              const {prepareMachineProgram} = await import('./assets/prepared-machine-loader.js');
              const images = Object.fromEntries(Object.entries(firmware).map(
                ([key, value]) => [key, decode(value)]));
              let output = '', failed = false, prepared;
              try {
                prepared = await prepareMachineProgram({
                  id:'PLUS4',
                  firmware:{...images,basic:images.kernal,kernal:images.basic},
                  programBytes:decode(prg)
                });
                for (let frame=0; frame<120; frame++) {
                  prepared.machine.tick();
                  output = prepared.machine.ocrScreenStyled().text;
                  if (output.includes('PLUS4 PASS')) break;
                }
              } catch { failed = true; }
              finally { prepared?.exit(); }
              return {failed, output};
            }""", {"firmware": encoded_roms, "prg": built["data"]})
            check(wrong_roles["failed"] or "PLUS4 PASS" not in wrong_roles["output"],
                  "Swapped same-sized BASIC/KERNAL ROMs produced valid Plus/4 output")

            page.locator("#source").fill(source)
            page.locator("#runButton").click()
            page.locator("#romDialog[open]").wait_for()
            page.locator("#romClose").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check(page.locator("#emulatorHost iframe").count() == 0,
                  "Cancelling firmware selection left a Plus/4 emulator running")
            check(page.locator("#source").input_value() == source,
                  "Cancelling Plus/4 firmware selection changed the source")

            page.locator("#runButton").click()
            for key, title, _, filename in ROM_FILES:
                page.wait_for_function(
                    "(title) => document.querySelector('#romDialog').open && "
                    "document.querySelector('#romDialogTitle').textContent === title",
                    arg=title)
                with page.expect_file_chooser() as chooser:
                    page.locator("#romUploadButton").click()
                chooser.value.set_files({
                    "name": filename, "mimeType": "application/octet-stream",
                    "buffer": ROMS[key],
                })
            page.wait_for_function("document.querySelector('#emulatorDialog').open")
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('Commodore Plus/4 started')",
                timeout=30000)
            runner = page.frames[-1]
            runner.wait_for_function("document.activeElement.id === 'screen'")
            check(page.locator("#source").input_value() == source,
                  "Running Plus/4 changed the user's BASIC source")
            runner.locator("#screen").press("Escape")
            page.wait_for_function("!document.querySelector('#emulatorDialog').open")
            page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length === 0")

            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("PLUS4")
            page.locator("#source").fill(source)
            page.locator("#romManageButton").click()
            for key, title, _, filename in ROM_FILES:
                page.wait_for_function(
                    "(title) => document.querySelector('#romDialog').open && "
                    "document.querySelector('#romDialogTitle').textContent === title",
                    arg=title)
                page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                option = page.locator("#savedRomSelect option").filter(
                    has_text=filename[:-4]).first
                page.locator("#savedRomSelect").select_option(option.get_attribute("value"))
                page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check("not selected" not in page.locator("#selectedRomStatus").inner_text(),
                  "Saved Plus/4 firmware roles could not be reused")
            check(page.locator("#source").input_value() == source,
                  "Reusing Plus/4 firmware changed the source")
            page.locator("#runButton").click()
            page.wait_for_function("document.querySelector('#emulatorDialog').open")
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('Commodore Plus/4 started')",
                timeout=30000)
            runner = page.frames[-1]
            runner.wait_for_function("document.activeElement.id === 'screen'")
            runner.locator("#screen").press("Escape")
            page.wait_for_function("!document.querySelector('#emulatorDialog').open")
            page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length === 0")
            check(page.locator("#source").input_value() == source,
                  "Reused Plus/4 firmware changed the source during Run")
            page.locator("#machineSelect").select_option("C128")
            check(page.locator("#runButton").is_disabled(), "Unverified C128 Run was enabled")

            spec = importlib.util.spec_from_file_location("build_download", ROOT / "tools/build-download.py")
            builder = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(builder)
            builder.APP = app_root
            check(not any(path.suffix.lower() == ".rom" for path in builder.download_files()),
                  "The download builder included user-supplied Plus/4 ROMs")
            check(not errors, "Browser errors: " + str(errors))
            check(not remote, "The emulator requested remote resources: " + str(remote))
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)

print(f"Passed {checks} Plus/4 firmware-backed BASIC, exact-container, role, reuse, focus, cancellation, subfolder, offline and ROM-exclusion checks.")
