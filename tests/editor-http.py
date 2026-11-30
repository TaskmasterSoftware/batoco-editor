"""Development-only integration checks. Requires Python standard library and PHP CLI."""
import base64
import concurrent.futures
import http.cookiejar
import json
import io
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-release-test-") as root:
    shutil.copytree(ROOT / "batoco-editor", Path(root) / "batoco-editor")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = subprocess.Popen(
        ["php", "-S", f"127.0.0.1:{port}", "-t", root],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
        env={**os.environ, "PHP_CLI_SERVER_WORKERS": "4"},
    )
    base = f"http://127.0.0.1:{port}/batoco-editor/"
    client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(path, data=None, token=None, content_type="application/json"):
        headers = {}
        if data is not None:
            headers["Content-Type"] = content_type
        if token is not None:
            headers["X-CSRF-Token"] = token
        req = urllib.request.Request(base + path, data=data, headers=headers)
        try:
            response = client.open(req, timeout=30)
        except urllib.error.HTTPError as error:
            response = error
        return response.status, response.headers, response.read()

    try:
        for attempt in range(100):
            try:
                status, _, body = request("")
                break
            except OSError:
                time.sleep(0.05)
        else:
            raise RuntimeError("Temporary PHP server did not start")
        check(status == 200 and b"Program editor" in body, "Subfolder editor did not load")
        for asset in ["assets/app.js", "assets/language.js", "assets/api.js", "assets/editor.css", "assets/reference-documents.js",
                      "assets/manuals/zx-spectrum-basic.txt", "assets/manuals/zx-spectrum-plus3-manual.txt",
                      "assets/manuals/zx-spectrum-basic.html", "assets/manuals/zx-spectrum-plus3-manual.html",
                      "assets/manuals/reader.css", "assets/manuals/reader.js"]:
            check(request(asset)[0] == 200, "Subfolder asset failed: " + asset)
        check(b"freely distributable" in request("assets/manuals/zx-spectrum-basic.txt")[2],
              "Spectrum manual redistribution notice missing from bundle")
        check(b"Amstrad have given permission" in request("assets/manuals/zx-spectrum-plus3-manual.txt")[2],
              "Spectrum +3 permission notice missing from bundle")
        status, headers, body = request("api.php?action=catalog")
        check(status == 200, "Subfolder catalog failed")
        check("no-store" in headers["Cache-Control"], "Catalog session token should not be cached")
        catalog = json.loads(body)
        token = catalog["csrfToken"]
        check(len(catalog["machines"]) == 40, "Catalog machine list wrong")
        status, headers, body = request("api.php?action=library")
        library = json.loads(body)["files"]
        check(status == 200 and len(library) == 50, "Library did not list the 50 supplied BASIC files")
        check("no-store" in headers["Cache-Control"], "Library should refresh without caching")
        check(any(item["filename"] == "Games/SuperBreakout.bas" for item in library),
              "Nested Games files were not listed")
        for item in library:
            status, _, body = request("api.php?action=library&file=" + urllib.parse.quote(item["filename"]))
            opened = json.loads(body)["file"]
            original = (ROOT / "batoco-editor/library" / item["filename"]).read_bytes().decode("utf-8")
            check(status == 200 and opened["source"] == original, "Library file content changed: " + item["filename"])
        for name in ["../api.php", "/etc/passwd", "Games/../../api.php", "absent.bas", "README.txt", "Games\\asteroids.bas"]:
            check(request("api.php?action=library&file=" + urllib.parse.quote(name))[0] == 422,
                  "Library accepted an invalid file: " + name)
        check(request("api.php?action=library&file[]=test.bas")[0] == 422, "Array library filename accepted")
        check(request("api.php?action=library", b"{}")[0] == 405, "Library accepted POST")
        library_root = Path(root) / "batoco-editor/library"
        (library_root / "too-large.bas").write_bytes(b"A" * 65537)
        check(request("api.php?action=library&file=too-large.bas")[0] == 413, "Oversized library file accepted")
        (library_root / "binary.bas").write_bytes(b"A\x00B")
        check(request("api.php?action=library&file=binary.bas")[0] == 422, "Binary library file accepted")
        (library_root / "link.bas").symlink_to(library_root / "PRINT_Test_labels.bas")
        (library_root / "linked-games").symlink_to(library_root / "Games", target_is_directory=True)
        listed = json.loads(request("api.php?action=library")[2])["files"]
        check(not any(item["filename"].startswith(("link.bas", "linked-games/")) for item in listed),
              "Library followed symbolic links")
        check(request("api.php?action=library&file=link.bas")[0] == 422, "Library opened a symbolic link")
        program = {"source": '10 PRINT "SUBFOLDER"\n', "machine": "SPECTRUM", "format": "tap", "filename": "subfolder.bas"}
        data = json.dumps(program).encode()
        check(request("api.php?action=convert", data)[0] == 403, "Missing CSRF token accepted")
        check(request("api.php?action=convert", data, "invalid")[0] == 403, "Invalid CSRF token accepted")
        check(request("api.php?action=convert")[0] == 405, "Conversion GET accepted")
        check(request("api.php?action=convert", data, token, "text/plain")[0] == 415, "Non-JSON body accepted")
        check(request("api.php?action=convert", b"{", token)[0] == 422, "Invalid JSON accepted")
        check(request("api.php?action=check")[0] == 405, "Syntax check GET accepted")
        check(request("api.php?action=check", data)[0] == 403, "Syntax check without CSRF token accepted")
        conditional_check = {
            **program,
            "source": '#!machine:SPECTRUM\n10 PRINT "ACTIVE"\n#!end-machine:\n'
                '#!machine:C64\nNOT A NUMBERED LINE\n#!end-machine:\n',
        }
        status, _, body = request("api.php?action=check", json.dumps(conditional_check).encode(), token)
        checked = json.loads(body)
        check(status == 200 and checked["ok"] and "data" not in checked,
              "Advisory syntax check failed or returned a compiled download")
        invalid_check = {**program, "source": '10 PRINT "ACTIVE"\n10 PRINT "DUPLICATE"\n'}
        status, _, body = request("api.php?action=check", json.dumps(invalid_check).encode(), token)
        checked = json.loads(body)
        check(status == 422 and checked["diagnostics"][0]["level"] == "error",
              "Advisory syntax check did not return converter errors")
        status, _, body = request("api.php?action=convert", data, token)
        result = json.loads(body)
        check(status == 200 and result["ok"], "Subfolder conversion failed")
        expected = base64.b64decode(result["data"])
        status, headers, body = request("api.php?action=convert&download=1", data, token)
        check(body == expected, "Binary download differs from JSON output")
        check(headers["Content-Type"] == "application/octet-stream", "Binary MIME type wrong")
        check(headers["Content-Disposition"] == 'attachment; filename="subfolder.tap"', "Binary filename wrong")
        check(int(headers["Content-Length"]) == len(body), "Binary Content-Length wrong")
        for machine, format_id, members in [
            ("BBCMICRO", "bbc", ["subfolder.bbc", "subfolder.uef"]),
            ("BBCMASTER", "bbc", ["subfolder.bbc", "subfolder.uef"]),
            ("ACORNATOM", "atom", ["subfolder.bin", "subfolder.uef"]),
            ("MSX2", "msx", ["subfolder.bas", "subfolder.cas"]),
            ("ATARI800XLC", "atari", ["subfolder.bas", "subfolder.cas"]),
        ]:
            payload = json.dumps({**program, "machine": machine, "format": format_id}).encode()
            status, headers, body = request("api.php?action=convert&download=1", payload, token)
            check(status == 200 and headers["Content-Type"] == "application/zip",
                  machine + " paired download failed")
            check(headers["Content-Disposition"] == 'attachment; filename="subfolder.zip"',
                  machine + " ZIP download filename wrong")
            with zipfile.ZipFile(io.BytesIO(body)) as archive:
                check(archive.testzip() is None and archive.namelist() == members,
                      machine + " ZIP is corrupt or lost an output")
                check(all(archive.read(name) for name in members), machine + " ZIP contains empty output")
        commodore = {
            "source": '10 print "hello world"\n', "machine": "VIC20", "format": "prg",
            "filename": "vic20.bas", "commodoreSwapCase": True,
        }
        status, _, body = request("api.php?action=convert", json.dumps(commodore).encode(), token)
        result = json.loads(body)
        commodore_bytes = base64.b64decode(result["data"])
        check(status == 200 and result["filename"] == "vic20.prg", "VIC-20 HTTP conversion failed")
        check(commodore_bytes[:2] == b"\x01\x10" and b"\x99\x20\x22HELLO WORLD\x22" in commodore_bytes,
              "VIC-20 load address or lowercase option was lost over HTTP")
        disk_request = {
            "source": '10 PRINT "DISK"\n', "machine": "C64", "format": "d64",
            "filename": "disk.bas", "tapeName": "PROGRAM", "diskName": "WORK DISK",
        }
        status, _, body = request("api.php?action=convert", json.dumps(disk_request).encode(), token)
        disk_result = json.loads(body)
        disk_bytes = base64.b64decode(disk_result["data"])
        check(status == 200 and disk_result["filename"] == "disk.d64" and len(disk_bytes) == 174848,
              "C64 D64 HTTP conversion failed")
        bam_name_offset = 17 * 21 * 256 + 144
        check(disk_bytes[bam_name_offset:bam_name_offset + 9] == b"WORK DISK",
              "D64 disk name was lost over HTTP")
        bad = json.dumps({**program, "source": 'PRINT "NO LINE NUMBER"'}).encode()
        status, _, body = request("api.php?action=convert", bad, token)
        check(status == 422 and not json.loads(body)["ok"], "Malformed BASIC produced success")
        bad_name = json.dumps({**program, "filename": "../../outside.php"}).encode()
        check(request("api.php?action=convert", bad_name, token)[0] == 422, "Filesystem path accepted")
        check(request("engine/batoco.php")[0] == 403, "Converter exposed directly over HTTP")
        check(request("api.php?action=convert", b"x" * 400001, token)[0] == 413, "Oversized request accepted")
        # Multiple real PHP workers, distinct source, same output stem: catches filename cross-talk.
        def simultaneous(index):
            source = f'10 PRINT "CONCURRENT {index}"\n'
            payload = json.dumps({**program, "source": source, "format": "raw"}).encode()
            response = request("api.php?action=convert", payload, token)
            output = json.loads(response[2])
            return response[0] == 200 and f"CONCURRENT {index}".encode() in base64.b64decode(output["data"])
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            check(all(executor.map(simultaneous, range(12))), "Concurrent conversion crossed request outputs")
        check(not list(Path(root).rglob("*.prepend.tmp")), "Header files leaked into install folder")
        print(f"Passed {checks} HTTP, subfolder, download-header and concurrent-request checks.")
    finally:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)
