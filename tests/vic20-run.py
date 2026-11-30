"""Firmware-backed VIC-20 PRG Run and local browser lifecycle checks.

Usage: PLAYWRIGHT_NODEJS_PATH="$(command -v node)" python tests/vic20-run.py BASIC KERNAL CHARACTERS
Pass separately permitted VIC-20 ROM files. They are loaded only as local test
inputs, uploaded to a disposable PHP installation, and never copied to the app.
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
if len(sys.argv) != 4:
    raise SystemExit("Supply permitted VIC-20 BASIC, PAL KERNAL and character ROM paths.")

ROM_FILES = [
    ("basic", "VIC-20 BASIC ROM", Path(sys.argv[1]).resolve(), 8192, "vic20-basic.rom"),
    ("kernal", "VIC-20 PAL KERNAL ROM", Path(sys.argv[2]).resolve(), 8192, "vic20-kernal.rom"),
    ("characters", "VIC-20 character ROM", Path(sys.argv[3]).resolve(), 4096, "vic20-characters.rom"),
]
ROMS = {key: path.read_bytes() for key, _, path, _, _ in ROM_FILES}
for key, title, _, size, _ in ROM_FILES:
    assert len(ROMS[key]) == size, f"{title} must be exactly {size // 1024} KiB"

checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-vic20-run-") as temp:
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
            page.locator("#machineSelect").select_option("VIC20")
            check(page.locator("#formatSelect").input_value() == "prg",
                  "VIC-20 did not default to its supported PRG container")
            check(not page.locator("#runButton").is_disabled(),
                  "Verified VIC-20 PRG Run was unavailable")
            page.locator("#formatSelect").select_option("raw")
            check(page.locator("#runButton").is_disabled(),
                  "VIC-20 raw output incorrectly enabled Run")
            page.locator("#formatSelect").select_option("prg")

            catalog = page.request.get(base + "api.php?action=catalog").json()
            check(page.request.get(base + "assets/emulator/zx84/cores.js").status == 200,
                  "ZX84 module failed under the HTTP subfolder")
            for role, size in [("vic20basic", 4096), ("vic20kernal", 16384),
                               ("vic20characters", 8192)]:
                response = page.request.post(
                    base + "api.php?action=roms",
                    headers={"X-CSRF-Token": catalog["csrfToken"]},
                    multipart={"role": role, "rom": {
                        "name": "wrong.rom",
                        "mimeType": "application/octet-stream",
                        "buffer": bytes(size),
                    }},
                )
                check(response.status == 422, f"Wrong-size firmware was accepted for {role}")

            # Exercise the real converter PRG against the exact core and real
            # user ROMs; the synthetic-core suite is not BASIC evidence.
            built = page.evaluate("""async csrf => {
              const response = await fetch('api.php?action=convert', {
                method: 'POST',
                headers: {'Content-Type':'application/json', 'X-CSRF-Token':csrf},
                body: JSON.stringify({machine:'VIC20',format:'prg',filename:'vic20-test.bas',
                  source:'10 PRINT "VIC20 PASS"\\\\n20 GOTO 10\\\\n'})
              });
              return await response.json();
            }""", catalog["csrfToken"])
            check(built.get("ok") is True, "VIC-20 BASIC test program did not convert")
            encoded_roms = {key: base64.b64encode(value).decode() for key, value in ROMS.items()}
            actual = page.evaluate("""async ({firmware, prg}) => {
              const decode = value => Uint8Array.from(atob(value), char => char.charCodeAt(0));
              const {prepareVic20Program, inspectVic20Prg} = await import('./assets/vic20-loader.js');
              const bytes = decode(prg);
              const inspected = inspectVic20Prg(bytes);
              const images = Object.fromEntries(Object.entries(firmware).map(
                ([key, value]) => [key, decode(value)]));
              const prepared = await prepareVic20Program({firmware:images, programBytes:bytes});
              const machine = prepared.machine;
              let screen = '';
              for (let frame = 0; frame < 180; frame++) {
                machine.tick();
                screen = machine.ocrScreenStyled().text;
                if (screen.includes('VIC20 PASS')) break;
              }
              const result = {
                start: inspected.start, end: inspected.end, basicStart: machine.basicStart,
                frame: machine.frameNumber, screen,
                listing: machine.services.inspect.basicListing()
              };
              prepared.exit();
              return result;
            }""", {"firmware": encoded_roms, "prg": built["data"]})
            check(actual["start"] == 0x1001 and actual["basicStart"] == 0x1001,
                  "VIC-20 did not use unexpanded BASIC at $1001")
            check(actual["end"] <= 0x1E00, "VIC-20 PRG crossed the $1E00 screen-RAM boundary")
            check("VIC20 PASS" in actual["screen"],
                  "Permitted VIC-20 firmware did not execute the converted PRINT program")
            check("PRINT \"VIC20 PASS\"" in str(actual["listing"]),
                  "The running VIC-20 listing did not contain the generated program")

            # Same-sized BASIC and KERNAL images are not interchangeable.
            wrong_roles = page.evaluate("""async ({firmware, prg}) => {
              const decode = value => Uint8Array.from(atob(value), char => char.charCodeAt(0));
              const {prepareVic20Program} = await import('./assets/vic20-loader.js');
              const images = Object.fromEntries(Object.entries(firmware).map(
                ([key, value]) => [key, decode(value)]));
              let output = '', failed = false, prepared;
              try {
                prepared = await prepareVic20Program({
                  firmware:{basic:images.kernal,kernal:images.basic,characters:images.characters},
                  programBytes:decode(prg)
                });
                for (let frame = 0; frame < 90; frame++) {
                  prepared.machine.tick();
                  output = prepared.machine.ocrScreenStyled().text;
                  if (output.includes('VIC20 PASS')) break;
                }
              } catch { failed = true; }
              finally { prepared?.exit(); }
              return {failed, output};
            }""", {"firmware": encoded_roms, "prg": built["data"]})
            check(wrong_roles["failed"] or "VIC20 PASS" not in wrong_roles["output"],
                  "Swapped same-sized BASIC/KERNAL ROMs produced valid BATOCO output")

            # Cancelling the role picker must leave no emulator or source changes.
            original_source = '10 PRINT "VIC20 UI"\n20 GOTO 10\n'
            page.locator("#source").fill(original_source)
            page.locator("#runButton").click()
            page.locator("#romDialog[open]").wait_for()
            page.locator("#romClose").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check(page.locator("#emulatorHost iframe").count() == 0,
                  "Cancelling firmware selection left an emulator running")
            check(page.locator("#source").input_value() == original_source,
                  "Cancelling firmware selection changed the source")
            check(not page.locator("#runButton").is_disabled(),
                  "Cancelling firmware selection disabled VIC-20 Run")

            page.locator("#runButton").click()
            for key, title, _, _, filename in ROM_FILES:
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
                "document.querySelector('#outputTitle').textContent.includes('VIC-20 started')",
                timeout=30000)
            runner = page.frames[-1]
            runner.wait_for_function("document.activeElement.id === 'screen'")
            check(page.locator("#source").input_value() == original_source,
                  "Run changed the user's BASIC source")
            check(not page.locator("#runButton").is_disabled(),
                  "Run did not return to its ready state after emulator startup")
            runner.locator("#screen").press("Escape")
            page.wait_for_function("!document.querySelector('#emulatorDialog').open")
            page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length === 0")
            check(not page.locator("#runButton").is_disabled(),
                  "Closing the VIC-20 emulator did not restore Run")

            # Saved firmware can be reused after reload without changing source.
            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("VIC20")
            second_source = '10 PRINT "VIC20 REOPEN"\n20 GOTO 10\n'
            page.locator("#source").fill(second_source)
            page.locator("#romManageButton").click()
            for key, title, _, size, filename in ROM_FILES:
                page.wait_for_function(
                    "(title) => document.querySelector('#romDialog').open && "
                    "document.querySelector('#romDialogTitle').textContent === title",
                    arg=title)
                page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                options = page.locator("#savedRomSelect option")
                check(options.count() == (2 if size == 8192 else 1),
                      f"Saved ROMs were not filtered to the {title} size")
                option = options.filter(has_text=filename[:-4]).first
                page.locator("#savedRomSelect").select_option(option.get_attribute("value"))
                page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check("not selected" not in page.locator("#selectedRomStatus").inner_text(),
                  "Saved VIC-20 firmware roles could not be reused")
            check(page.locator("#source").input_value() == second_source,
                  "Reusing VIC-20 firmware changed the source")
            page.locator("#runButton").click()
            page.wait_for_function("document.querySelector('#emulatorDialog').open")
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('VIC-20 started')",
                timeout=30000)
            runner = page.frames[-1]
            runner.wait_for_function("document.activeElement.id === 'screen'")
            runner.locator("#screen").press("Escape")
            page.wait_for_function("!document.querySelector('#emulatorDialog').open")
            page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length === 0")
            check(page.locator("#source").input_value() == second_source,
                  "Running again with saved firmware changed the source")
            page.locator("#machineSelect").select_option("PLUS4")
            check(not page.locator("#runButton").is_disabled(),
                  "Verified Plus/4 PRG Run was disabled after changing machine")
            page.locator("#formatSelect").select_option("raw")
            check(page.locator("#runButton").is_disabled(),
                  "Plus/4 raw output incorrectly enabled Run")
            page.locator("#machineSelect").select_option("C128")
            check(page.locator("#runButton").is_disabled(), "Unverified C128 Run was enabled")
            page.locator("#machineSelect").select_option("VIC20")
            check(not page.locator("#runButton").is_disabled(),
                  "VIC-20 PRG Run regressed after changing machine")
            page.locator("#formatSelect").select_option("raw")
            check(page.locator("#runButton").is_disabled(),
                  "VIC-20 raw output incorrectly enabled Run after reload")

            # The release selection must omit all ROM files, even after upload.
            spec = importlib.util.spec_from_file_location("build_download", ROOT / "tools/build-download.py")
            builder = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(builder)
            builder.APP = app_root
            files = list(builder.download_files())
            check(not any(path.suffix.lower() == ".rom" for path in files),
                  "The download builder included user-supplied VIC-20 ROMs")

            check(not errors, "Browser errors: " + str(errors))
            check(not remote, "The emulator requested remote resources: " + str(remote))
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)

print(f"Passed {checks} VIC-20 firmware-backed BASIC, exact-container, role, reuse, focus, cancellation, subfolder, offline and ROM-exclusion checks.")
