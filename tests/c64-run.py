"""Full C64 Run smoke test using a separately obtained, lawful ROM set.

Usage: PLAYWRIGHT_NODEJS_PATH="$(command -v node)" python tests/c64-run.py FOLDER
FOLDER must contain basic_generic.rom, kernal_generic.rom and chargen_openroms.rom
from one matching MEGA65 Open ROMs build. This test does not download firmware
and the ROMs are never copied into the application or distributable ZIP.
"""
from pathlib import Path
import json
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
if len(sys.argv) != 2:
    raise SystemExit("Supply the folder containing a lawful, matching Open ROMs test set.")
ROM_ROOT = Path(sys.argv[1]).resolve()
ROMS = [
    ("c64basic", "C64 BASIC ROM", "basic_generic.rom", 8192),
    ("c64kernal", "C64 KERNAL ROM", "kernal_generic.rom", 8192),
    ("c64characters", "C64 character ROM", "chargen_openroms.rom", 4096),
]
for _, _, filename, size in ROMS:
    assert (ROM_ROOT / filename).stat().st_size == size, f"Wrong firmware size: {filename}"
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-c64-") as temp:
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
            csrf = page.request.get(base + "api.php?action=catalog").json()["csrfToken"]
            for role, size in [("c64basic", 4096), ("c64kernal", 8193), ("c64characters", 8192), ("unknown", 8192)]:
                response = page.request.post(base + "api.php?action=roms",
                    headers={"X-CSRF-Token": csrf},
                    multipart={"role": role, "rom": {
                        "name": "wrong.rom", "mimeType": "application/octet-stream",
                        "buffer": bytes(size),
                    }})
                check(response.status == 422, f"Invalid firmware role/size accepted: {role}")
            page.locator("#machineSelect").select_option("C64")
            # Open ROMs implements quoted PRINT, but numeric PRINT and FOR are
            # intentionally unfinished in this firmware. Do not mistake that
            # ROM limitation for a CPU/converter regression.
            page.locator("#source").fill('10 PRINT "BATOCOTEST"\n20 PRINT "SECOND LINE"\n')
            check(not page.locator("#runButton").is_disabled(), "C64 PRG Run is unavailable")
            check("KERNAL" in page.locator("#runRequirement").inner_text(), "C64 firmware roles not described")
            page.locator("#runButton").click()
            for _, title, filename, size in ROMS:
                page.wait_for_function("(title) => document.querySelector('#romDialog').open && document.querySelector('#romDialogTitle').textContent === title", arg=title)
                check(str(size // 1024) in page.locator("#romPickerDescription").inner_text(), "Wrong role size")
                with page.expect_file_chooser() as chooser:
                    page.locator("#romUploadButton").click()
                chooser.value.set_files(str(ROM_ROOT / filename))
            page.locator("#emulatorDialog").wait_for(state="visible")
            frame = page.frame_locator('iframe[title="Commodore 64 BASIC emulator"]')
            frame.locator("#status").filter(has_text="RUN queued").wait_for(timeout=30000)
            emulator = next(f for f in page.frames if f.url.endswith("/c64/index.html"))
            screen_expression = """Array.from(memoryManager.ram.memory.slice(1024,2024),
              v=>String.fromCharCode((v&127)<32?(v&127)+64:v&127)).join('')"""
            try:
                emulator.wait_for_function(f"{screen_expression}.includes('SECOND LINE')", timeout=10000)
            except Exception:
                print("C64 display:", emulator.evaluate(screen_expression))
                raise
            text = emulator.evaluate(screen_expression)
            check("BATOCOTEST" in text and "SECOND LINE" in text, "Generated BASIC did not execute")
            check("ERROR" not in text, "Test BASIC reported a runtime error")
            check(page.locator("#emulatorTitle").inner_text() == "Commodore 64 BASIC emulator", "Wrong emulator title")
            emulator.locator("#screen").press("Escape")
            page.wait_for_function("!document.querySelector('#emulatorDialog').open")
            page.wait_for_function("document.querySelector('#emulatorHost iframe') === null")
            check(page.locator("#emulatorHost iframe").count() == 0, "C64 iframe survived close")

            # All three roles can be selected again without uploading after a reload.
            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("C64")
            page.locator("#romManageButton").click()
            for _, title, filename, size in ROMS:
                page.wait_for_function("(title) => document.querySelector('#romDialog').open && document.querySelector('#romDialogTitle').textContent === title", arg=title)
                page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                options = page.locator("#savedRomSelect option")
                check(options.count() == (2 if size == 8192 else 1), "Saved ROMs not filtered by role size")
                # Normalization preserves underscores; identify by the original stem.
                option = options.filter(has_text=filename.removesuffix(".rom")).first
                page.locator("#savedRomSelect").select_option(option.get_attribute("value"))
                page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check("not selected" not in page.locator("#selectedRomStatus").inner_text(), "Saved firmware roles not selected")

            # Close during startup, then open a second clean emulator instance.
            page.locator("#runButton").click()
            page.locator("#emulatorDialog").wait_for(state="visible")
            page.locator("#emulatorClose").click()
            page.wait_for_function("!document.querySelector('#runButton').disabled")
            check(page.locator("#emulatorHost iframe").count() == 0, "Cancelled emulator survived")
            page.locator("#source").fill('10 PRINT "SECOND RUN"\n20 PRINT "SECOND LINE"\n')
            page.locator("#runButton").click()
            frame.locator("#status").filter(has_text="RUN queued").wait_for(timeout=30000)
            emulator = next(f for f in page.frames if f.url.endswith("/c64/index.html"))
            emulator.wait_for_function(f"{screen_expression}.includes('SECOND RUN')", timeout=10000)
            check("SECOND RUN" in emulator.evaluate(screen_expression), "Reopened C64 retained old RAM")
            page.locator("#emulatorClose").click()
            page.locator("#formatSelect").select_option("d64")
            check(page.locator("#runButton").is_disabled(), "C64 D64 Run was incorrectly advertised")
            page.locator("#machineSelect").select_option("SPECTRUM")
            check(not page.locator("#runButton").is_disabled(), "Spectrum Run regressed")
            check(not errors, f"Browser errors: {errors}")
            check(not remote, f"Emulator required remote resources: {remote}")
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=5)
print(f"Passed {checks} C64 checks, including actual BASIC execution with separate Open ROMs, reuse, cancellation, reopen and offline assets.")
