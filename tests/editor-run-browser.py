"""Exercise the local Spectrum Run path with an externally supplied licensed ROM."""
import atexit
import hashlib
import os
from pathlib import Path
import tempfile
from playwright.sync_api import sync_playwright


BASE = os.environ.get("BATOCO_TEST_URL") or "https://" + os.environ["REPLIT_DEV_DOMAIN"]
ROM = Path(os.environ["BATOCO_SPECTRUM_ROM"]).expanduser().resolve()
if not ROM.is_file() or ROM.stat().st_size != 16_384:
    raise SystemExit("BATOCO_SPECTRUM_ROM must point to an existing 16 KiB ROM file.")

ROOT = Path(__file__).resolve().parents[1]
UPLOAD_NAME = f"task14-rom-check-{os.getpid()}.rom"
SAVED_ROM_NAME = (
    f"{Path(UPLOAD_NAME).stem}-{hashlib.sha256(ROM.read_bytes()).hexdigest()[:16]}.rom"
)
SAVED_ROM = ROOT / "batoco-editor" / "roms" / SAVED_ROM_NAME
if SAVED_ROM.exists():
    raise SystemExit("The unique temporary ROM test file already exists; remove it before retrying.")
atexit.register(lambda: SAVED_ROM.unlink(missing_ok=True))
external_requests = []

with sync_playwright() as playwright, tempfile.TemporaryDirectory() as temp:
    browser = playwright.chromium.launch(
        executable_path="/repl/tools/bin/chromium",
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    context = browser.new_context(viewport={"width": 1440, "height": 1000})
    page = context.new_page()
    browser_errors = []
    page.on("pageerror", lambda error: browser_errors.append(str(error)))
    page.on(
        "console",
        lambda message: browser_errors.append(message.text)
        if message.type == "error"
        else None,
    )
    page.add_init_script("""(() => {
      window.__emulatorWorkerMessages = [];
      window.__emulatorWorkerTerminations = 0;
      window.__emulatorWorkerCreations = 0;
      const NativeWorker = window.Worker;
      window.Worker = new Proxy(NativeWorker, {
        construct(target, args) {
          const worker = Reflect.construct(target, args);
          window.__emulatorWorkerCreations += 1;
          const postMessage = worker.postMessage.bind(worker);
          worker.postMessage = (message, transfer) => {
            window.__emulatorWorkerMessages.push(message?.message);
            return postMessage(message, transfer);
          };
          const terminate = worker.terminate.bind(worker);
          worker.terminate = () => {
            window.__emulatorWorkerTerminations += 1;
            return terminate();
          };
          return worker;
        }
      });
    })()""")
    page.on(
        "request",
        lambda request: external_requests.append(request.url)
        if not request.url.startswith(BASE)
        else None,
    )
    page.goto(BASE, wait_until="networkidle")
    page.locator("#source:not([disabled])").wait_for()
    page.locator("#machineSelect").select_option("SPECTRUM")
    page.locator("#formatSelect").select_option("tap")
    page.locator("#filename").fill("rom-verification.bas")
    page.locator("#source").fill(
        '10 PRINT "BATOCO ROM TEST"\n'
        "20 PAUSE 0\n"
        "30 GOTO 20\n"
    )

    upload_rom = Path(temp) / UPLOAD_NAME
    upload_rom.write_bytes(ROM.read_bytes())
    page.locator("#runButton").click()
    page.locator("#romDialog[open]").wait_for(timeout=30_000)
    with page.expect_file_chooser() as chooser_info:
        page.locator("#romUploadButton").click()
    chooser_info.value.set_files(str(upload_rom))
    page.locator("#emulatorDialog[open]").wait_for(timeout=30_000)
    page.locator("#emulatorHost canvas").wait_for(timeout=30_000)
    try:
        page.wait_for_function(
            "document.querySelector('#outputTitle')?.textContent === "
            "'Spectrum 48K started'",
            timeout=30_000,
        )
    except Exception:
        print("Run status:", page.locator("#outputTitle").inner_text())
        print("Run diagnostics:", page.locator("#diagnostics").inner_text())
        print("Browser errors:", browser_errors)
        page.screenshot(path="/tmp/batoco-rom-run-failure.png")
        raise
    page.wait_for_function(
        """() => {
          const canvas = document.querySelector('#emulatorHost canvas');
          if (!canvas) return false;
          const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
          let varied = 0;
          for (let i = 0; i < pixels.length; i += 4) {
            if (pixels[i] !== 255 || pixels[i + 1] !== 255 || pixels[i + 2] !== 255) varied++;
          }
          return varied > 100;
        }""",
        timeout=30_000,
    )
    page.wait_for_timeout(8000)
    screenshot = Path(os.environ.get(
        "BATOCO_RUN_SCREENSHOT",
        str(Path(temp) / "spectrum-run.png"),
    ))
    screenshot.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(screenshot))
    print(f"Emulator ran the TAP; BASIC output is visible in {screenshot}")

    page.locator("#emulatorHost").click()
    page.keyboard.press("A")
    page.wait_for_function(
        "window.__emulatorWorkerMessages.includes('keyDown') && "
        "window.__emulatorWorkerMessages.includes('keyUp')"
    )
    print("Keyboard input reached the local emulator worker.")

    page.locator("#emulatorClose").click()
    page.locator("#emulatorDialog").wait_for(state="hidden")
    page.wait_for_function("window.__emulatorWorkerTerminations === 1")
    page.locator("#emulatorHost canvas").wait_for(state="detached")

    page.locator("#runButton").click()
    page.locator("#emulatorDialog[open]").wait_for(timeout=30_000)
    page.locator("#emulatorHost canvas").wait_for(timeout=30_000)
    page.wait_for_function("window.__emulatorWorkerCreations === 2", timeout=30_000)
    page.wait_for_function(
        "document.querySelector('#outputTitle')?.textContent === "
        "'Spectrum 48K started'",
        timeout=30_000,
    )
    page.locator("#emulatorClose").click()
    page.locator("#emulatorDialog").wait_for(state="hidden")
    page.wait_for_function("window.__emulatorWorkerTerminations === 2")
    assert not browser_errors, f"Browser errors occurred: {browser_errors}"
    assert not external_requests, f"Unexpected external network requests: {external_requests}"
    print("Emulator closed and reopened cleanly; no external network requests were made.")
    browser.close()
    SAVED_ROM.unlink(missing_ok=True)
