"""Development-only integration checks. Requires Python standard library and PHP CLI."""
import base64
import concurrent.futures
import http.cookiejar
import json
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
        for asset in ["assets/app.js", "assets/language.js", "assets/api.js", "assets/editor.css"]:
            check(request(asset)[0] == 200, "Subfolder asset failed: " + asset)
        status, headers, body = request("api.php?action=catalog")
        check(status == 200, "Subfolder catalog failed")
        check("no-store" in headers["Cache-Control"], "Catalog session token should not be cached")
        catalog = json.loads(body)
        token = catalog["csrfToken"]
        check(len(catalog["machines"]) == 10, "Catalog machine list wrong")
        program = {"source": '10 PRINT "SUBFOLDER"\n', "machine": "SPECTRUM", "format": "tap", "filename": "subfolder.bas"}
        data = json.dumps(program).encode()
        check(request("api.php?action=convert", data)[0] == 403, "Missing CSRF token accepted")
        check(request("api.php?action=convert", data, "invalid")[0] == 403, "Invalid CSRF token accepted")
        check(request("api.php?action=convert")[0] == 405, "Conversion GET accepted")
        check(request("api.php?action=convert", data, token, "text/plain")[0] == 415, "Non-JSON body accepted")
        check(request("api.php?action=convert", b"{", token)[0] == 422, "Invalid JSON accepted")
        status, _, body = request("api.php?action=convert", data, token)
        result = json.loads(body)
        check(status == 200 and result["ok"], "Subfolder conversion failed")
        expected = base64.b64decode(result["data"])
        status, headers, body = request("api.php?action=convert&download=1", data, token)
        check(body == expected, "Binary download differs from JSON output")
        check(headers["Content-Type"] == "application/octet-stream", "Binary MIME type wrong")
        check(headers["Content-Disposition"] == 'attachment; filename="subfolder.tap"', "Binary filename wrong")
        check(int(headers["Content-Length"]) == len(body), "Binary Content-Length wrong")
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
