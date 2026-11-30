"""Firmware-backed ZX80/ZX81 BATOCO Run and lifecycle checks.

Usage: python tests/sinclair-run.py ROM_DIR
ROM_DIR contains separately permitted zx80.rom and zx81-550-original.rom.
ROM copies are temporary local test inputs and are never bundled.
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
ROM_ROOT = Path(sys.argv[1]).resolve()
ROM_FILES = {
    "ZX80": ROM_ROOT / "zx80.rom",
    "ZX81": ROM_ROOT / "zx81-550-original.rom",
}
ROMS = {machine: path.read_bytes() for machine, path in ROM_FILES.items()}
assert len(ROMS["ZX80"]) == 4096, "ZX80 ROM must be 4 KiB"
assert len(ROMS["ZX81"]) == 8192, "ZX81 ROM must be 8 KiB"
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-sinclair-") as temp:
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
            encoded_roms = {machine: base64.b64encode(data).decode("ascii")
                            for machine, data in ROMS.items()}

            # Test the actual converter's native image and the exact core with
            # each original, separately permitted ROM. The ROM's own keyboard
            # matrix must accept RUN and then execute the BASIC PRINT loop.
            core_results = page.evaluate("""async ({roms}) => {
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const result = {};
              for (const id of ['ZX80', 'ZX81']) {
                const format = id === 'ZX80' ? 'o' : 'p';
                const marker = 'REAL' + id;
                const response = await fetch('api.php?action=convert', {
                  method: 'POST',
                  headers: {'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                  body: JSON.stringify({machine:id, format, filename:'firmware-test.bas',
                    source:`10 PRINT "${marker}"\\n20 GOTO 10\\n`})
                });
                const build = await response.json();
                if (!response.ok || !build.ok) throw new Error('BATOCO conversion failed: '+id);
                const payload = Uint8Array.from(atob(build.data), c=>c.charCodeAt(0));
                const firmware = {rom:Uint8Array.from(atob(roms[id]), c=>c.charCodeAt(0))};
                const {prepareMachineProgram} = await import('./assets/prepared-machine-loader.js');
                const prepared = await prepareMachineProgram({id, firmware, programBytes:payload});
                const machine = prepared.machine;
                if (!prepared.verified || prepared.targetId !== id || prepared.coreId !== id ||
                    !machine.memory.has16kExpansion || machine.memory.ramSize !== 16384) {
                  throw new Error('The exact verified model or 16 KiB RAM pack was not selected: '+id);
                }
                const expectedStart = id === 'ZX80' ? 0x4000 : 0x4009;
                const ramOffset = expectedStart - 0x4000;
                if (payload.length < (id === 'ZX80' ? 40 : 116) ||
                    payload.some((value, index) => machine.memory.ram[ramOffset + index] !== value)) {
                  throw new Error('Native memory image is missing: '+id);
                }
                for (let frame=0; frame<50; frame++) machine.tick();
                const press = (code, frames) => {
                  machine.services.input.keyDown({code});
                  for (let frame=0; frame<frames; frame++) machine.tick();
                  machine.services.input.keyUp({code});
                };
                press('KeyR', 2);
                for (let frame=0; frame<8; frame++) machine.tick();
                press('Enter', 2);
                for (let frame=0; frame<400; frame++) machine.tick();
                const listing = machine.services.inspect.basicListing();
                const output = machine.services.debug.ocr();
                if (!listing.some(line => line.text.includes(marker)) || !output.includes(marker)) {
                  throw new Error(id+' ROM did not run the generated BASIC program: '+output);
                }
                prepared.exit();
                let rejected = false;
                try {
                  await prepareMachineProgram({id,
                    firmware:{rom:new Uint8Array(id === 'ZX80' ? 8192 : 4096)},
                    programBytes:payload});
                } catch { rejected = true; }
                if (!rejected) throw new Error('Wrong-size firmware was accepted for '+id);
                result[id] = {format, expectedStart, marker, output};
              }
              return result;
            }""", {"roms": encoded_roms})
            check(set(core_results) == {"ZX80", "ZX81"}, "Missing firmware-backed machine result")
            for id, details in core_results.items():
                check(details["marker"] in details["output"], f"Real BASIC output missing for {id}")

            catalog = page.request.get(base + "api.php?action=catalog").json()
            check(catalog["machines"] and
                  all(next(m for m in catalog["machines"] if m["id"] == target)["runAdapters"]
                      for target in ["ZX80", "ZX81"]),
                  "The exact ZX80/ZX81 adapters were not published")
            for id in ["ZX80", "ZX81"]:
                page.locator("#machineSelect").select_option(id)
                expected_format = "o" if id == "ZX80" else "p"
                check(page.locator("#formatSelect").input_value() == expected_format,
                      f"{id} did not select its native container")
                check(not page.locator("#runButton").is_disabled(),
                      f"Verified native {id} Run is disabled")
                page.locator("#formatSelect").select_option("wav")
                check(page.locator("#runButton").is_disabled(),
                      f"Non-native {id} format incorrectly enabled Run")
                page.locator("#formatSelect").select_option(expected_format)
                page.locator("#source").fill(
                    f'10 PRINT "UI{id} FIRST"\n20 GOTO 10\n')
                if id == "ZX80":
                    # Closing the first firmware picker must cancel cleanly.
                    page.locator("#runButton").click()
                    page.locator("#romDialog[open]").wait_for()
                    page.locator("#romClose").click()
                    page.wait_for_function("!document.querySelector('#romDialog').open")
                    check(page.locator("#emulatorHost iframe").count() == 0,
                          "Cancelling firmware selection created a runner")
                    check(not page.locator("#runButton").is_disabled(),
                          "Cancelling firmware selection left Run disabled")

                page.locator("#runButton").click()
                if page.locator("#romDialog").get_attribute("open") is not None:
                    # Browser file chooser path exercises the same local ROM
                    # store used by Manage ROMs.
                    with page.expect_file_chooser() as chooser:
                        page.locator("#romUploadButton").click()
                    filename = ROM_FILES[id].name
                    chooser.value.set_files({
                        "name": filename, "mimeType": "application/octet-stream",
                        "buffer": ROMS[id],
                    })
                    page.wait_for_function(
                        "document.querySelector('#romStatus').textContent.includes('Upload complete')")
                    page.locator("#romUseButton").click()
                page.wait_for_function(
                    "(title)=>document.querySelector('#outputTitle').textContent===title",
                    arg=f"Sinclair {id} started", timeout=20000)
                frame = page.locator("#emulatorHost iframe")
                check(frame.count() == 1, f"{id} did not start in an isolated frame")
                runner = page.frames[-1]
                runner.wait_for_function(
                    "()=>document.querySelector('#status').textContent.includes('received the native RUN')",
                    timeout=10000)
                check(runner.evaluate("document.activeElement.id") == "screen",
                      f"{id} did not focus its keyboard display")
                check(page.locator("#source").input_value().endswith("20 GOTO 10\n"),
                      f"Run changed the {id} source")

                # The instance must be disposable; a new build must not reuse
                # a previous machine's CPU state or program.
                page.locator("#emulatorClose").click()
                page.wait_for_function("!document.querySelector('#emulatorDialog').open")
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
                check(page.locator("#emulatorHost iframe").count() == 0,
                      f"Closing {id} left its runner behind")
                page.locator("#source").fill(f'10 PRINT "UI{id} SECOND"\n20 GOTO 10\n')
                page.locator("#runButton").click()
                page.wait_for_function(
                    "(title)=>document.querySelector('#outputTitle').textContent===title",
                    arg=f"Sinclair {id} started", timeout=20000)
                runner = page.frames[-1]
                runner.wait_for_function(
                    "()=>document.querySelector('#status').textContent.includes('received the native RUN')",
                    timeout=10000)
                check(page.locator("#source").input_value().startswith('10 PRINT "UI'+id+' SECOND"'),
                      f"{id} reused a stale program after reopening")
                page.locator("#emulatorClose").click()
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")

                # Cancel while the local core is still starting.
                page.locator("#runButton").click()
                page.locator("#emulatorDialog[open]").wait_for()
                page.locator("#emulatorClose").click()
                page.wait_for_function("!document.querySelector('#emulatorDialog').open")
                page.wait_for_function("!document.querySelector('#runButton').disabled")
                page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
                check(page.locator("#emulatorHost iframe").count() == 0,
                      f"Closing during {id} startup leaked the isolated runner")

            # Saved firmware is filtered by byte size and can be reused after
            # reload, but does not leak into C64 or other firmware roles.
            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("ZX81")
            page.locator("#source").fill('10 PRINT "RELOAD ZX81"\n20 GOTO 10\n')
            page.locator("#runButton").click()
            page.locator("#romDialog[open]").wait_for()
            options = page.locator("#savedRomSelect option")
            page.wait_for_function("!document.querySelector('#romUseButton').disabled")
            check(options.count() == 1 and "zx81-550-original-" in options.first.inner_text()
                  and options.first.get_attribute("value").startswith("zx81/"),
                  "Reload did not filter to the saved ZX81 firmware role: " +
                  str([options.nth(index).inner_text() for index in range(options.count())]))
            page.locator("#savedRomSelect").select_option(options.first.get_attribute("value"))
            page.locator("#romUseButton").click()
            page.wait_for_function(
                "()=>document.querySelector('#outputTitle').textContent==='Sinclair ZX81 started'",
                timeout=20000)
            runner = page.frames[-1]
            runner.wait_for_function(
                "()=>document.querySelector('#status').textContent.includes('received the native RUN')",
                timeout=10000)
            page.locator("#emulatorClose").click()
            page.wait_for_function("document.querySelectorAll('#emulatorHost iframe').length===0")
            page.locator("#machineSelect").select_option("C64")
            check("zx81" not in page.locator("#selectedRomStatus").inner_text().lower(),
                  "ZX81 ROM was reused as C64 firmware")
            check(not page.locator("#runButton").is_disabled(),
                  "Existing C64 Run was disabled")
            page.locator("#machineSelect").select_option("SPECTRUM")
            check(not page.locator("#runButton").is_disabled(),
                  "Existing Spectrum Run was disabled")
            page.locator("#machineSelect").select_option("PLUS3")
            check(not page.locator("#runButton").is_disabled(),
                  "Existing +3 Run was disabled")

            # Uploading a wrong-size image must be rejected by PHP.
            wrong = page.request.post(base + "api.php?action=roms",
                headers={"X-CSRF-Token": catalog["csrfToken"]},
                multipart={"role": "zx80", "rom": {
                    "name": "wrong-zx80.rom", "mimeType": "application/octet-stream",
                    "buffer": bytes(8192),
                }})
            check(wrong.status == 422, "Wrong-size ZX80 firmware was accepted by storage")
            check(not errors, f"Browser errors: {errors}")
            check(not remote, f"External runtime requests: {remote}")
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)
print(f"Passed {checks} ZX80/ZX81 genuine-ROM BASIC, exact-container, reuse, focus, cancellation, offline and subfolder checks.")
