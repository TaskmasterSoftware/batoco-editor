"""VIC-20 firmware management with synthetic bytes; no BASIC execution claim."""
from pathlib import Path
import base64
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
ROMS = [
    ("VIC-20 BASIC ROM", "vic20basic", "vic20-basic.rom", bytes([42]) * 8192),
    ("VIC-20 PAL KERNAL ROM", "vic20kernal", "vic20-kernal.rom", bytes([238]) * 8192),
    ("VIC-20 character ROM", "vic20characters", "vic20-characters.rom", bytes([85]) * 4096),
]
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-vic20-") as temp:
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
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base, wait_until="networkidle")
            page.locator("#source").fill('10 PRINT "PRESERVE MY SOURCE"\n')
            page.locator("#machineSelect").select_option("VIC20")
            check(not page.locator("#runButton").is_disabled(), "Verified VIC-20 PRG Run unavailable")
            check("VIC-20 BASIC ROM" in page.locator("#runRequirement").inner_text(),
                  "VIC-20 firmware roles were not described")
            page.locator("#formatSelect").select_option("raw")
            check(page.locator("#runButton").is_disabled(), "VIC-20 raw output incorrectly enabled Run")
            page.locator("#formatSelect").select_option("prg")
            page.locator("#romManageButton").click()
            for title, role, filename, data in ROMS:
                page.wait_for_function("(title) => document.querySelector('#romDialog').open && document.querySelector('#romDialogTitle').textContent === title", arg=title)
                check(str(len(data) // 1024) in page.locator("#romPickerDescription").inner_text(), "Incorrect firmware size shown")
                with page.expect_file_chooser() as chooser:
                    page.locator("#romUploadButton").click()
                chooser.value.set_files({"name": filename, "mimeType": "application/octet-stream", "buffer": data})
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check("not selected" not in page.locator("#selectedRomStatus").inner_text(), "Roles were not selected")
            check(not page.locator("#runButton").is_disabled(), "Saving firmware disabled verified VIC-20 PRG Run")
            check(page.locator("#source").input_value() == '10 PRINT "PRESERVE MY SOURCE"\n', "Firmware selection changed source")
            saved = page.request.get(base + "api.php?action=roms").json()["roms"]
            check(len(saved) == 3, "Firmware not saved in the PHP folder")
            for _, _, filename, data in ROMS:
                file = next(item["filename"] for item in saved if item["filename"].startswith(filename[:-4]))
                fetched = page.request.get(base + "api.php?action=roms&file=" + file).json()["rom"]
                check(base64.b64decode(fetched["data"]) == data, "Stored bytes changed")
            csrf = page.request.get(base + "api.php?action=catalog").json()["csrfToken"]
            for role, size in [("vic20basic", 4096), ("vic20kernal", 16384), ("vic20characters", 8192)]:
                result = page.request.post(base + "api.php?action=roms",
                    headers={"X-CSRF-Token": csrf},
                    multipart={"role": role, "rom": {
                        "name": "wrong.rom", "mimeType": "application/octet-stream",
                        "buffer": bytes(size),
                    }})
                check(result.status == 422, f"Wrong firmware size accepted for {role}")

            page.reload(wait_until="networkidle")
            page.locator("#machineSelect").select_option("VIC20")
            page.locator("#romManageButton").click()
            for title, role, filename, data in ROMS:
                page.wait_for_function("(title) => document.querySelector('#romDialog').open && document.querySelector('#romDialogTitle').textContent === title", arg=title)
                page.wait_for_function("!document.querySelector('#romUseButton').disabled")
                options = page.locator("#savedRomSelect option")
                check(options.count() == (2 if len(data) == 8192 else 1), "Saved images not filtered by size")
                option = options.filter(has_text=filename[:-4]).first
                page.locator("#savedRomSelect").select_option(option.get_attribute("value"))
                page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check("not selected" not in page.locator("#selectedRomStatus").inner_text(), "Saved ROMs could not be reused")
            page.locator("#machineSelect").select_option("C64")
            check("vic20-" not in page.locator("#selectedRomStatus").inner_text(), "VIC firmware reused as C64 firmware")
            check(not page.locator("#runButton").is_disabled(), "C64 PRG Run regressed")
            page.locator("#machineSelect").select_option("VIC20")
            check("not selected" not in page.locator("#selectedRomStatus").inner_text(), "VIC-20 selection lost on target change")
            check(not page.locator("#runButton").is_disabled(), "VIC-20 PRG Run regressed on target change")
            check(not errors, f"Browser errors: {errors}")
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=5)
print(f"Passed {checks} VIC-20 synthetic firmware storage, safety, reuse and exact-container checks; no BASIC execution claim.")
