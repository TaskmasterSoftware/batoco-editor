"""Isolated HTTP checks for the local multi-ROM ZIP importer."""
import http.cookiejar
import importlib.util
import json
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDITOR = ROOT / "batoco-editor"
ROLES = [
    ("bbc-model-b", "bbcbos12", 16384), ("bbc-model-b", "bbcbbasic2", 16384),
    ("spectrum48", "spectrum48", 16384),
    ("c64", "c64basic", 8192), ("c64", "c64kernal", 8192), ("c64", "c64characters", 4096),
    ("vic20", "vic20basic", 8192), ("vic20", "vic20kernal", 8192), ("vic20", "vic20characters", 4096),
    ("plus4", "plus4kernal", 16384), ("plus4", "plus4basic", 16384),
    ("plus4", "plus4functionlow", 16384), ("plus4", "plus4functionhigh", 16384),
    ("c128", "c128basiclow", 16384), ("c128", "c128basichigh", 16384),
    ("c128", "c128kernal", 16384), ("c128", "c128characters", 8192),
    ("c128", "c128c64basic", 8192), ("c128", "c128c64kernal", 8192),
    ("zx80", "zx80", 4096), ("zx81", "zx81", 8192),
    ("spectrum-plus3", "plus3editor", 16384), ("spectrum-plus3", "plus3syntax", 16384),
    ("spectrum-plus3", "plus3dos", 16384), ("spectrum-plus3", "plus3basic", 16384),
    ("timex2068", "timex2068home", 16384), ("timex2068", "timex2068exrom", 8192),
    ("lambda1", "lambda1", 8192), ("lambda1", "lambda1characters", 512),
    ("lambda2", "lambda2", 8192), ("lambda2", "lambda2characters", 512), ("nf300", "nf300", 8192),
    ("cpc464", "cpc464os", 16384), ("cpc464", "cpc464basic", 16384),
    ("cpc464", "cpc464amsdos", 16384),
    ("cpc664", "cpc664os", 16384),
]


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def archive(entries):
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as result:
        for name, data in entries:
            result.writestr(name, data)
    return buffer.getvalue()


def main():
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / "batoco-editor"
        shutil.copytree(EDITOR, app)
        html = (app / "index.php").read_text()
        check('id="romArchiveButton"' in html and 'id="romArchiveInput"' in html,
              "The ROM manager has no ZIP import control")
        rom_root = app / "roms"
        for child in rom_root.iterdir():
            if child.is_dir():
                for item in child.iterdir():
                    if item.is_file() and item.name != ".gitkeep":
                        item.unlink()
        fixture_roms = [rom_root / "c64" / "private.rom", rom_root / "c64" / "private.bin"]
        for item in fixture_roms:
            item.write_bytes(b"test firmware")
        spec = importlib.util.spec_from_file_location("build_download", ROOT / "tools" / "build-download.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        builder.APP = app
        included = {path.relative_to(app).as_posix() for path in builder.download_files()}
        check(not any(path.relative_to(app).as_posix() in included for path in fixture_roms),
              "The editor download builder included a user ROM file")
        for item in fixture_roms:
            item.unlink()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        server = subprocess.Popen(
            ["php", "-S", f"127.0.0.1:{port}", "-t", str(app)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        base = f"http://127.0.0.1:{port}"
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        try:
            for _ in range(60):
                try:
                    with opener.open(base + "/index.php", timeout=2):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise AssertionError("Temporary PHP server did not start")

            with opener.open(base + "/api.php?action=catalog") as response:
                token = json.load(response)["csrfToken"]

            def post(data):
                boundary = "rom-import-test-boundary"
                body = (
                    f"--{boundary}\r\n"
                    'Content-Disposition: form-data; name="archive"; filename="set.zip"\r\n'
                    "Content-Type: application/zip\r\n\r\n"
                ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
                request = urllib.request.Request(
                    base + "/api.php?action=roms", data=body, method="POST",
                    headers={"Content-Type": f"multipart/form-data; boundary={boundary}",
                             "X-CSRF-Token": token},
                )
                try:
                    with opener.open(request) as response:
                        return response.status, json.load(response)
                except urllib.error.HTTPError as error:
                    return error.code, json.load(error)

            good_entries = [
                ("c64/basic.rom", b"A" * 8192),
                ("c64/kernal.rom", b"B" * 8192),
                ("spectrum48/spectrum48.rom", b"C" * 16384),
            ]
            status, payload = post(archive(good_entries))
            check(status == 200 and payload["import"]["imported"] == 3,
                  "Valid machine/role files were not imported")
            saved_paths = [rom_root / item["filename"] for item in payload["import"]["files"]]
            originals = [path.read_bytes() for path in saved_paths]
            status, payload = post(archive(good_entries))
            check(status == 200 and payload["import"]["alreadyPresent"] == 3,
                  "Reimporting identical images did not leave them unchanged")
            check([path.read_bytes() for path in saved_paths] == originals,
                  "An existing firmware image was overwritten")

            cases = [
                (archive([("outer/c64/basic.rom", b"A" * 8192)]), "Unsupported ZIP path"),
                (archive([("c64/basic.rom", b"A" * 8191)]), "exactly 8 KiB"),
                (archive([("c64/basic.rom", b"A" * 8192),
                          ("c64/basic-v2.bin", b"B" * 8192)]), "more than one file"),
                (archive([("c64/unknown.rom", b"A" * 8192)]), "does not identify a supported role"),
            ]
            for data, expected in cases:
                status, payload = post(data)
                check(status == 422 and expected in payload.get("error", ""),
                      f"Invalid archive was not clearly rejected: {expected}")

            # A later write failure must remove earlier files from the same set.
            spectrum_folder = rom_root / "spectrum48"
            shutil.rmtree(spectrum_folder)
            blocked_target = Path(temp) / "blocked-rom-target"
            blocked_target.mkdir()
            spectrum_folder.symlink_to(blocked_target, target_is_directory=True)
            c64_before = {item.name for item in (rom_root / "c64").iterdir()}
            status, payload = post(archive([
                ("c64/characters.rom", b"D" * 4096),
                ("spectrum48/spectrum48.rom", b"E" * 16384),
            ]))
            check(status == 422 and "Symbolic links" in payload.get("error", ""),
                  "An unsafe machine folder was not rejected during saving")
            check({item.name for item in (rom_root / "c64").iterdir()} == c64_before,
                  "A failed multi-machine import left a partially saved image")
            spectrum_folder.unlink()
            spectrum_folder.mkdir()
            before = sum(1 for folder in rom_root.iterdir() if folder.is_dir()
                         for item in folder.iterdir() if item.suffix.lower() in {".rom", ".bin"})
            status, payload = post(archive([
                (f"{machine}/{role}.rom", bytes([index % 251]) * size)
                for index, (machine, role, size) in enumerate(ROLES)
            ]))
            check(status == 413 and "at most 32" in payload.get("error", ""),
                  "More than 32 firmware files were not rejected")
            after = sum(1 for folder in rom_root.iterdir() if folder.is_dir()
                        for item in folder.iterdir() if item.suffix.lower() in {".rom", ".bin"})
            check(before == after, "A rejected archive left a partial import")
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
    print("ZIP ROM import checks passed")


if __name__ == "__main__":
    main()
