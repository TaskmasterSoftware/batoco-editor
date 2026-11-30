"""Real Electron BASIC II proof. ROMs must be separately permitted inputs."""
import argparse
import base64
import io
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--os-rom", required=True, type=Path, help="Permitted 16 KiB Electron OS ROM outside the project")
parser.add_argument("--basic-rom", required=True, type=Path, help="Permitted 16 KiB Electron BASIC II ROM outside the project")
parser.add_argument("--permission-note", required=True,
                    help="Confirm that you have permission to use both exact ROM images for this test")
args = parser.parse_args()
if not args.permission_note.strip():
    parser.error("--permission-note must not be empty")

firmware = {}
for role, path in (("OS image", args.os_rom), ("BASIC II", args.basic_rom)):
    resolved = path.resolve(strict=True)
    if resolved == ROOT or ROOT in resolved.parents:
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", "--", str(resolved)],
            cwd=ROOT, check=False
        ).returncode == 0
        if not ignored:
            parser.error(f"{role} image inside the project must be ignored by Git")
    data = resolved.read_bytes()
    if role == "BASIC II" and len(data) != 16384:
        parser.error("BASIC II ROM must be exactly 16 KiB")
    firmware[role] = data

os_image = firmware["OS image"]
basic_image = firmware["BASIC II"]
if len(os_image) == 32768:
    halves = (os_image[:16384], os_image[16384:])
    matching_halves = [index for index, half in enumerate(halves) if half == basic_image]
    if len(matching_halves) != 1:
        parser.error("A 32 KiB OS image is accepted only when exactly one half matches the separate BASIC II ROM")
    firmware["OS"] = halves[1 - matching_halves[0]]
elif len(os_image) == 16384:
    firmware["OS"] = os_image
else:
    parser.error("Electron OS must be 16 KiB, or 32 KiB with one exact BASIC II half")
firmware.pop("OS image")

source = "\n".join([
    "10 MODE 1",
    "20 S=0:FOR I=1 TO 5:S=S+I:NEXT",
    '30 IF S<>15 THEN PRINT "ARITH FAIL":END',
    *[f"{line} REM MULTI BLOCK TAPE BOUNDARY FILLER 0123456789"
      for line in range(40, 190, 10)],
    '200 PRINT "ELECTRON PASS ";S',
    "205 ?&FE07=2:?&FE06=31",
    '210 INPUT "KEY?";K$',
    "215 ?&FE07=0",
    '220 IF K$<>"YES" THEN PRINT "KEY FAIL":END',
    "230 ?&4000=123",
    '240 IF ?&4000<>123 THEN PRINT "RAM FAIL":END',
    '250 PRINT "BLOCK TWO PASS"',
    '260 PRINT "INPUT RAM PASS"',
    "270 END",
])


def electron_uef_blocks(cassette):
    """Return Electron cassette data-block metadata and program payloads."""
    view = memoryview(cassette)
    assert cassette.startswith(b"UEF File!\x00\x0a\x00")
    offset = 12
    blocks = []
    while offset < len(view):
        assert offset + 6 <= len(view), "Truncated UEF chunk header"
        chunk_type = int.from_bytes(view[offset:offset + 2], "little")
        chunk_length = int.from_bytes(view[offset + 2:offset + 6], "little")
        offset += 6
        assert offset + chunk_length <= len(view), "Truncated UEF chunk"
        chunk = view[offset:offset + chunk_length]
        if chunk_type == 0x0100:
            assert chunk[0] == 0x2a, "Invalid Electron cassette data block"
            name_end = chunk[1:].tobytes().index(0) + 1
            fields_start = name_end + 1
            block_number = int.from_bytes(chunk[fields_start + 8:fields_start + 10], "little")
            data_length = int.from_bytes(chunk[fields_start + 10:fields_start + 12], "little")
            flags = chunk[fields_start + 12]
            payload_start = fields_start + 19
            payload = bytes(chunk[payload_start:payload_start + data_length])
            assert len(payload) == data_length, "Truncated Electron block payload"
            assert payload_start + data_length + 2 == len(chunk), "Unexpected Electron block trailer"
            blocks.append((block_number, flags, payload))
        offset += chunk_length
    return blocks

with tempfile.TemporaryDirectory(prefix="batoco-electron-real-") as temp:
    temp_path = Path(temp)
    app = temp_path / "editor"
    shutil.copytree(ROOT / "batoco-editor", app,
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM", "*.bin", "*.BIN"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", temp],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}/editor/"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base).close()
                break
            except OSError:
                time.sleep(.05)
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path="/repl/tools/bin/chromium", args=["--no-sandbox"])
            page = browser.new_page()
            errors, remote = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.add_init_script("""(() => {
              const NativeAudioContext = window.AudioContext;
              if (!NativeAudioContext) return;
              window.__electronAudioContexts = [];
              window.AudioContext = class extends NativeAudioContext {
                constructor(...args) {
                  super(...args);
                  window.__electronAudioContexts.push(this);
                  const createOscillator = this.createOscillator.bind(this);
                  this.createOscillator = (...oscillatorArgs) => {
                    const oscillator = createOscillator(...oscillatorArgs);
                    window.__electronOscillator = oscillator;
                    return oscillator;
                  };
                  const createGain = this.createGain.bind(this);
                  this.createGain = (...gainArgs) => {
                    const gain = createGain(...gainArgs);
                    window.__electronGain = gain;
                    return gain;
                  };
                }
              };
            })()""")

            def local_only(route):
                if route.request.url.startswith(base):
                    route.continue_()
                else:
                    remote.append(route.request.url)
                    route.abort()

            page.route("**/*", local_only)
            page.goto(base, wait_until="networkidle")
            page.select_option("#machineSelect", "ELECTRON")
            page.select_option("#formatSelect", "bbc")
            page.wait_for_function("document.querySelector('#languageLabel').textContent.includes('Electron')")
            assert page.locator("#runButton").is_enabled()
            built = page.evaluate("""async source => {
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const response = await fetch('api.php?action=convert', {
                method:'POST', headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({machine:'ELECTRON',format:'bbc',
                  filename:'electron-proof.bas',source})
              });
              return await response.json();
            }""", source)
            if not built.get("ok"):
                raise AssertionError(built)
            with zipfile.ZipFile(io.BytesIO(base64.b64decode(built["data"]))) as archive:
                assert len(archive.namelist()) == 2
                native = next(name for name in archive.namelist() if name.endswith(".bbc"))
                tape = next(name for name in archive.namelist() if name.endswith(".uef"))
                program = archive.read(native)
                cassette = archive.read(tape)
                assert program.startswith(b"\x0d") and program.endswith(b"\x0d\xff")
                assert program != cassette
                assert cassette.startswith(b"UEF File!\x00")
                assert archive.testzip() is None
                data_blocks = electron_uef_blocks(cassette)
                assert len(data_blocks) >= 2, "Electron proof cassette must span multiple UEF data blocks"
                assert [number for number, _, _ in data_blocks] == list(range(len(data_blocks)))
                assert [flags for _, flags, _ in data_blocks[:-1]] == [0] * (len(data_blocks) - 1)
                assert data_blocks[-1][1] == 0x80, "Final Electron tape block must carry the last-block flag"
                assert b"".join(payload for _, _, payload in data_blocks) == program, \
                    "UEF data blocks must preserve the paired .bbc program bytes"
                assert b"BLOCK TWO PASS" in b"".join(payload for _, _, payload in data_blocks[1:]), \
                    "The BASIC success marker must be stored after the first UEF data block"

            run_tape = base64.b64decode(built["runTape"]["data"])
            assert cassette == run_tape, "Electron Run must play the paired .uef download unchanged"
            assert "runProgram" not in built, "Electron Run must not inject native .bbc bytes"

            page.locator("#source").fill(source)
            page.locator("#romManageButton").click()
            for role, title, key in [
                ("electronos", "Acorn Electron OS", "OS"),
                ("electronbasic2", "Acorn Electron BASIC II", "BASIC II")
            ]:
                page.wait_for_function(
                    "(text) => document.querySelector('#romDialog[open]') && "
                    "document.querySelector('#romDialogTitle').textContent.includes(text)",
                    arg=title)
                page.locator("#romInput").set_input_files({
                    "name": f"{role}.rom", "mimeType": "application/octet-stream",
                    "buffer": firmware[key]})
                page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
                page.locator("#romUseButton").click()
            page.locator("#romDialog").wait_for(state="hidden")
            assert page.locator("#runButton").is_enabled()

            page.evaluate("""() => {
              window.__electronOutput = '';
              window.__electronMetrics = [];
              window.addEventListener('message', event => {
                if (event.source !== document.querySelector('#emulatorHost iframe')?.contentWindow) return;
                if (event.data?.type === 'batoco-electron-output') window.__electronOutput += event.data.character || '';
                if (event.data?.type === 'batoco-electron-metrics') window.__electronMetrics.push(event.data);
              });
            }""")
            assert page.evaluate("window.__electronAudioContexts.length") == 0, \
                "Electron audio must not start before the Run action"
            page.locator("#runButton").click()
            page.wait_for_function(
                "document.querySelector('#outputTitle').textContent.includes('Acorn Electron started')")
            try:
                page.wait_for_function("window.__electronOutput.includes('ELECTRON PASS')", timeout=60000)
            except Exception:
                print("Electron test state:", page.evaluate("""() => ({
                  output:window.__electronOutput,
                  error:window.__electronError,
                  firstMetrics:window.__electronMetrics.slice(0,3).map(item => ({
                    frameCount:item.frameCount, pc:item.pc, screenMode:item.screenMode,
                    tapeLoaded:item.tapeLoaded, tapeMotorOn:item.tapeMotorOn,
                    tapeBytesDelivered:item.tapeBytesDelivered, page:item.page, wrch:item.wrch
                  })),
                  metrics:window.__electronMetrics.slice(-3).map(item => ({
                    frameCount:item.frameCount, pc:item.pc, screenMode:item.screenMode,
                    displayOn:item.displayOn, tapeLoaded:item.tapeLoaded,
                    tapeMotorOn:item.tapeMotorOn,tapeBytesDelivered:item.tapeBytesDelivered,
                    tapeFinished:item.tapeFinished,
                    page:item.page, top:item.top, wrch:item.wrch,
                    unsupportedOpcodes:item.unsupportedOpcodes
                  })),
                  frameCount:document.querySelector('#emulatorHost iframe')?.contentWindow
                    ?.document.querySelector('#screen')?.getAttribute('aria-label')
                })"""))
                page.frame_locator("#emulatorHost iframe").locator("#screen").screenshot(path="/tmp/electron-run-failure.png")
                raise
            page.wait_for_function("window.__electronOutput.includes('KEY?')", timeout=30000)
            page.wait_for_function(
                "window.__electronMetrics.some(item => item.soundMode === 1 && item.soundFreq > 0)",
                timeout=30000)
            page.wait_for_function("""() => {
              const context = window.__electronAudioContexts?.[0];
              const oscillator = window.__electronOscillator;
              return context?.state === 'running' && oscillator?.type === 'square';
            }""")
            page.wait_for_function("""() => {
              const oscillator = window.__electronOscillator;
              return oscillator?.frequency.value === 1000000 / (16 * 32);
            }""")
            iframe = page.frame_locator("#emulatorHost iframe")
            sound_toggle = iframe.locator("#soundToggle")
            assert sound_toggle.is_enabled()
            assert sound_toggle.get_attribute("aria-pressed") == "false"
            sound_toggle.click()
            assert sound_toggle.get_attribute("aria-pressed") == "true"
            page.wait_for_function("window.__electronGain.gain.value === 0")
            assert page.evaluate("window.__electronGain.gain.value") == 0
            sound_toggle.click()
            assert sound_toggle.get_attribute("aria-pressed") == "false"
            page.wait_for_function("window.__electronGain.gain.value > 0")
            assert page.evaluate("window.__electronGain.gain.value") > 0
            screen = page.frame_locator("#emulatorHost iframe").locator("#screen")
            for key in ("y", "e", "s", "Enter"):
                screen.press(key, delay=100)
            page.wait_for_function("window.__electronOutput.includes('INPUT RAM PASS')", timeout=30000)
            output = page.evaluate("window.__electronOutput")
            assert "ARITH FAIL" not in output and "KEY FAIL" not in output and "RAM FAIL" not in output
            assert "ELECTRON PASS" in output and "BLOCK TWO PASS" in output and "INPUT RAM PASS" in output
            metrics = page.evaluate("window.__electronMetrics")
            assert metrics and any(item["screenMode"] == 1 for item in metrics), metrics[-5:]
            assert all(item["tapeLoaded"] for item in metrics), metrics[-5:]
            assert any(item["tapeMotorOn"] for item in metrics), metrics[-5:]
            assert max(item["tapeBytesDelivered"] for item in metrics) > 0, metrics[-5:]
            assert max(item["ramSyncWaitCount"] for item in metrics) > 0, metrics[-5:]
            assert any(item["soundMode"] == 1 and item["soundFreq"] > 0 for item in metrics), metrics[-5:]
            assert metrics[-1]["soundMode"] == 0 and metrics[-1]["soundFreq"] == 0, metrics[-5:]
            assert all(not item["unsupportedOpcodes"] for item in metrics), metrics[-5:]
            visible_pixels = page.frame_locator("#emulatorHost iframe").locator("#screen").evaluate(
                """canvas => {
                  const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
                  let visible = 0;
                  for (let i = 0; i < pixels.length; i += 4) {
                    if (pixels[i] || pixels[i + 1] || pixels[i + 2]) visible++;
                  }
                  return visible;
                }""")
            assert visible_pixels > 0, "Electron ULA framebuffer did not render any visible pixels"
            assert not errors, errors
            assert not remote, remote
            page.evaluate("""() => {
              window.__electronAudioContext = window.__electronAudioContexts?.[0];
              window.__electronAudioContextClosed = false;
              const close = window.__electronAudioContext?.close?.bind(window.__electronAudioContext);
              if (close) window.__electronAudioContext.close = (...args) => {
                window.__electronAudioContextClosed = true;
                return close(...args);
              };
            }""")
            page.locator("#emulatorClose").click()
            page.locator("#emulatorHost iframe").wait_for(state="detached")
            assert page.evaluate("window.__electronAudioContextClosed"), "Closing the Electron runner did not close audio"
            browser.close()
    finally:
        server.terminate()
        server.wait()

print("Real Electron BASIC II BATOCO output, tone output, mute control, keyboard input, screen mode, RAM contention and audio cleanup passed.")
