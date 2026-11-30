"""ROM storage and real JSSpeccy-worker integration, using synthetic ROM bytes.

No copyrighted ROMs are needed or included. This verifies tape attachment and
loader snapshot handling, not a particular manufacturer's ROM compatibility.
"""
import base64
import hashlib
import http.cookiejar
import importlib.util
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
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with tempfile.TemporaryDirectory(prefix="batoco-rom-check-") as temp:
    root = Path(temp)
    shutil.copytree(ROOT / "batoco-editor", root / "batoco-editor",
                    ignore=shutil.ignore_patterns("*.rom", "*.ROM"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", temp],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              start_new_session=True)
    base = f"http://127.0.0.1:{port}/batoco-editor/"
    client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def request(path, body=None, headers=None, method=None):
        req = urllib.request.Request(base + path, data=body, headers=headers or {}, method=method)
        try:
            response = client.open(req, timeout=30)
        except urllib.error.HTTPError as error:
            response = error
        return response.status, json.loads(response.read())

    def upload(name, data, csrf=None, role="spectrum48"):
        boundary = "BatocoTestBoundary"
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="role"\r\n\r\n{role}\r\n'
                f'--{boundary}\r\nContent-Disposition: form-data; name="rom"; filename="{name}"\r\n'
                'Content-Type: application/octet-stream\r\n\r\n').encode() + data
        body += f"\r\n--{boundary}--\r\n".encode()
        return request("api.php?action=roms", body, {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "X-CSRF-Token": token if csrf is None else csrf,
        })

    try:
        for _ in range(100):
            try:
                _, catalog = request("api.php?action=catalog")
                break
            except OSError:
                time.sleep(.05)
        else:
            raise RuntimeError("Temporary PHP server did not start")
        token = catalog["csrfToken"]
        check(request("api.php?action=roms")[1]["roms"] == [], "New installation contained ROMs")
        synthetic = bytes(range(256)) * 64
        check(upload("test.rom", synthetic, csrf="bad")[0] == 403, "ROM upload accepted invalid CSRF")
        check(upload("test.php", synthetic)[0] == 422, "ROM upload accepted executable extension")
        check(upload("test.rom", b"small")[0] == 422, "ROM upload accepted short file")
        check(upload("test.rom", synthetic + b"X")[0] == 422, "ROM upload accepted oversized ROM")
        check(upload("../escape.rom", synthetic)[0] == 422, "ROM upload accepted a filesystem path")
        status, saved = upload("Spectrum 48.ROM", synthetic)
        check(status == 200 and saved["ok"], "Valid synthetic ROM upload failed")
        filename = saved["rom"]["filename"]
        check(filename.endswith(".rom") and " " not in filename, "Stored ROM filename was not normalized")
        rom_path = root / "batoco-editor/roms" / filename
        check(filename.startswith("spectrum48/"), "Spectrum ROM was not stored in its machine folder")
        check(rom_path.read_bytes() == synthetic, "Saved ROM bytes changed")
        check(len(request("api.php?action=roms")[1]["roms"]) == 1, "Saved ROM was not listed")
        status, opened = request("api.php?action=roms&file=" + urllib.parse.quote(filename) + "&role=spectrum48")
        check(status == 200 and base64.b64decode(opened["rom"]["data"]) == synthetic,
              "Saved ROM could not be read on a later request")
        check(upload("Spectrum 48.ROM", synthetic)[1]["rom"]["filename"] == filename,
              "Identical ROM upload did not reuse existing file")
        for bad in ["../api.php", "/etc/passwd", "missing.rom", "README.txt", "..\\escape.rom"]:
            check(request("api.php?action=roms&file=" + urllib.parse.quote(bad))[0] == 422,
                  "Invalid ROM read accepted: " + bad)
        check(request("api.php?action=roms&file[]=test.rom")[0] == 422, "ROM filename array accepted")
        check(request("api.php?action=roms", method="DELETE")[0] == 403,
              "ROM deletion did not require a CSRF token")
        (rom_path.parent / "linked.rom").symlink_to(rom_path)
        check(request("api.php?action=roms&file=" + urllib.parse.quote("spectrum48/linked.rom"))[0] == 422,
              "ROM API followed symlink")
        check(len(request("api.php?action=roms")[1]["roms"]) == 1, "ROM list included symbolic link")

        # TK85 is the only current 10 KiB image; it must remain machine-scoped.
        tk85_data = bytes([0x85]) * 10240
        status, tk85_saved = upload("tk85.rom", tk85_data, role="tk85")
        check(status == 200 and tk85_saved["ok"], "10 KiB TK85 ROM upload failed")
        tk85_file = tk85_saved["rom"]["filename"]
        check(tk85_file.startswith("tk85/"), "TK85 image was not stored in its own folder")
        tk85_path = root / "batoco-editor/roms" / tk85_file
        check(tk85_path.read_bytes() == tk85_data, "TK85 image bytes changed on upload")
        tk85_read = request("api.php?action=roms&file=" + urllib.parse.quote(tk85_file) +
                            "&role=tk85")[1]["rom"]
        check(base64.b64decode(tk85_read["data"]) == tk85_data, "10 KiB TK85 image could not be reused")

        # C64 roles share sizes, so machine-folder names must keep them separate.
        c64_root = root / "batoco-editor/roms/c64"
        c64_root.mkdir(exist_ok=True)
        c64_data = {
            "basic.bin": bytes([1]) * 8192,
            "kernal.rom": bytes([2]) * 8192,
            "characters.bin": bytes([3]) * 4096,
        }
        for name, payload in c64_data.items():
            (c64_root / name).write_bytes(payload)
        for role, name, payload in [
            ("c64basic", "basic.bin", c64_data["basic.bin"]),
            ("c64kernal", "kernal.rom", c64_data["kernal.rom"]),
            ("c64characters", "characters.bin", c64_data["characters.bin"]),
        ]:
            status, listing = request("api.php?action=roms&role=" + role)
            check(status == 200 and len(listing["roms"]) == 1 and listing["roms"][0]["filename"] == name,
                  "Machine-folder lookup did not isolate " + role)
            saved = request("api.php?action=roms&file=" + urllib.parse.quote("c64/" + name) +
                            "&role=" + role)[1]["rom"]
            check(base64.b64decode(saved["data"]) == payload, "C64 role bytes changed: " + role)
        check(request("api.php?action=roms&role=c64kernal&file=c64/basic.bin")[0] == 422,
              "C64 BASIC was accepted as the same-sized KERNAL")
        check(request("api.php?action=roms&role[]=c64basic")[0] == 422, "ROM role array accepted")
        (c64_root / "basic-extra.bin").write_bytes(bytes([4]) * 8192)
        managed = request("api.php?action=roms&manage=1")[1]["roms"]
        check(any(item["machine"] == "c64" and item["role"] == "c64basic" and
                  item["file"] == "c64/basic-extra.bin" and "data" not in item for item in managed),
              "ROM management listing omitted role metadata or exposed ROM bytes")
        delete_query = urllib.parse.urlencode({
            "action": "roms", "file": "c64/basic-extra.bin", "role": "c64basic"
        })
        check(request("api.php?" + delete_query, method="DELETE")[0] == 403,
              "ROM deletion accepted a request without a CSRF token")
        check(request("api.php?action=roms&file=c64%2Fbasic-extra.bin&role=c64kernal",
                      headers={"X-CSRF-Token": token}, method="DELETE")[0] == 422,
              "ROM deletion accepted a sibling firmware role")
        status, removed = request("api.php?" + delete_query,
                                  headers={"X-CSRF-Token": token}, method="DELETE")
        check(status == 200 and removed["ok"] and removed["deleted"]["role"] == "c64basic",
              "ROM deletion failed for the selected machine and role")
        check(not (c64_root / "basic-extra.bin").exists() and (c64_root / "basic.bin").exists() and
              (c64_root / "kernal.rom").exists() and
              (c64_root / "characters.bin").exists(),
              "ROM deletion removed a sibling role")

        # Old flat-folder files have no trustworthy machine/role metadata.
        # Do not offer a random 16 KiB Spectrum image as a Plus/4 ROM.
        (root / "batoco-editor/roms/48-d55daa439b673b0e.rom").write_bytes(bytes(16384))
        plus4_root = root / "batoco-editor/roms/plus4"
        (plus4_root / "functionlow-3plus1.rom").write_bytes(bytes([10]) * 16384)
        (plus4_root / "functionhigh-3plus1.rom").write_bytes(bytes([11]) * 16384)
        plus4_high = request("api.php?action=roms&role=plus4functionhigh")[1]["roms"]
        check(not any(item["filename"].startswith("48-") for item in plus4_high),
              "Ambiguous flat-folder ROM was offered as a Plus/4 role")
        check([item["filename"] for item in plus4_high] == ["functionhigh-3plus1.rom"],
              "Plus/4 high-role picker offered the low ROM or missed the matching file")
        plus4_low = request("api.php?action=roms&role=plus4functionlow")[1]["roms"]
        check([item["filename"] for item in plus4_low] == ["functionlow-3plus1.rom"],
              "Plus/4 low-role picker offered the high ROM")
        check(request("api.php?action=roms&file=48-d55daa439b673b0e.rom&role=plus4functionhigh")[0] == 422,
              "Role-specific read accepted a flat-folder ROM")

        # Verify distribution exclusion using the builder's actual selection logic.
        spec = importlib.util.spec_from_file_location("build_download", ROOT / "tools/build-download.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        builder.APP = root / "batoco-editor"
        check(not any(p.suffix.lower() == ".rom" for p in builder.download_files()),
              "Download builder included user ROMs")
        check(any(p.name == "README.txt" and p.parent.name == "roms" for p in builder.download_files()),
              "Download builder omitted roms folder instructions")

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                                args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base, wait_until="networkidle")
            page.locator("#source:not([disabled])").wait_for()
            page.locator("#romManageButton").click()
            page.locator("#savedRomSelect:not([disabled])").wait_for()
            check(page.locator("#savedRomSelect option").count() == 1, "ROM picker did not list saved ROM")
            page.locator("#savedRomLibrary").get_by_text("c64 / c64kernal", exact=False).wait_for()
            page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            page.wait_for_function(
                "(filename) => document.querySelector('#selectedRomStatus').textContent.includes(filename)",
                arg=filename,
            )
            selected_status = page.locator("#selectedRomStatus").inner_text()
            check(filename in selected_status, "Saved ROM selection was not shown: " + selected_status)
            page.reload(wait_until="networkidle")
            page.locator("#source:not([disabled])").wait_for()
            page.locator("#romManageButton").click()
            page.locator("#savedRomSelect:not([disabled])").wait_for()
            check(page.locator("#savedRomSelect option").count() == 1, "ROM did not persist after reload")
            page.locator("#romInput").set_input_files({
                "name": "second.bin", "mimeType": "application/octet-stream", "buffer": synthetic
            })
            page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
            check("roms/spectrum48/" in page.locator("#romStatus").inner_text(),
                  "Upload confirmation did not show its destination folder")
            page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            check("second-" in page.locator("#selectedRomStatus").inner_text(), "ROM upload UI did not save/select")
            check((root / "batoco-editor/roms/spectrum48").exists(), "Upload UI did not save into a machine folder")
            page.locator("#romManageButton").click()
            page.locator("#savedRomLibrary").get_by_text("rom-second-", exact=False).wait_for()
            uploaded_rom = next((root / "batoco-editor/roms/spectrum48").glob("rom-second-*.rom"))
            page.once("dialog", lambda dialog: dialog.dismiss())
            page.locator("#savedRomLibrary button[aria-label*='rom-second-']").click()
            check(uploaded_rom.exists(), "Cancelling ROM removal deleted the saved image")
            check(page.locator("#savedRomLibrary").get_by_text("rom-second-", exact=False).count() == 1,
                  "Cancelled ROM removal removed the image from the saved-image library")
            saved_rom_options = page.locator("#savedRomSelect option").all_text_contents()
            check(any(uploaded_rom.name in option for option in saved_rom_options),
                  "Cancelled ROM removal removed the image from the saved ROM picker")
            page.once("dialog", lambda dialog: dialog.accept())
            page.locator("#savedRomLibrary button[aria-label*='rom-second-']").click()
            page.locator("#savedRomLibrary").get_by_text("rom-second-", exact=False).wait_for(state="detached")
            check(not uploaded_rom.exists(),
                  "ROM removal control did not delete the confirmed image")
            page.locator("#romClose").click()

            # Exercise the actual C64 file-picker path, including two same-sized roles.
            page.locator("#machineSelect").select_option("C64")
            page.locator("#romManageButton").click()
            for index, (title, name, size) in enumerate([
                ("C64 BASIC ROM", "basic.bin", 8192),
                ("C64 KERNAL ROM", "kernal.rom", 8192),
                ("C64 character ROM", "characters.bin", 4096),
            ]):
                page.wait_for_function(
                    "(title) => document.querySelector('#romDialog').open && "
                    "document.querySelector('#romDialogTitle').textContent === title",
                    arg=title,
                )
                check(f"ROM {index + 1} of 3" in page.locator("#romPickerDescription").inner_text(),
                      "C64 firmware sequence was not explained to the user")
                page.locator("#romInput").set_input_files({
                    "name": name, "mimeType": "application/octet-stream",
                    "buffer": bytes([size // 1024]) * size,
                })
                page.wait_for_function("document.querySelector('#romStatus').textContent.includes('Upload complete')")
                page.locator("#romUseButton").click()
            page.wait_for_function("!document.querySelector('#romDialog').open")
            for filename in ["c64/basic-", "c64/kernal-", "c64/characters-"]:
                check(filename in page.locator("#selectedRomStatus").inner_text(),
                      "C64 upload did not select the correct machine/role: " + filename)
            check(all((c64_root / name).exists() for name in [
                "basic-basic-" + hashlib.sha256(bytes([8]) * 8192).hexdigest()[:16] + ".rom",
                "kernal-kernal-" + hashlib.sha256(bytes([8]) * 8192).hexdigest()[:16] + ".rom",
                "characters-characters-" + hashlib.sha256(bytes([4]) * 4096).hexdigest()[:16] + ".rom",
            ]), "C64 upload dialog did not persist each firmware role")

            # Intercept messages passively; the actual bundled worker and WASM run.
            await_result = page.evaluate("""async () => {
              const {prepareSpectrumRunTape,findRunAdapter,decodeBuildBytes} = await import('./assets/emulator-adapters.js');
              const catalog = await (await fetch('api.php?action=catalog')).json();
              const response = await fetch('api.php?action=convert', {
                method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':catalog.csrfToken},
                body:JSON.stringify({source:'10 PRINT "RUN CHECK"\\n',machine:'SPECTRUM',format:'tap',filename:'run.bas'})
              });
              const program=decodeBuildBytes(await response.json());
              const original=new Uint8Array(program);
              const padded=new Uint8Array(program.length+10); padded.set(program,5);
              const buffer=prepareSpectrumRunTape(padded.subarray(5,5+program.length));
              const prepared=new Uint8Array(buffer);
              const originalUnchanged=program.every((v,i)=>v===original[i]);
              const autoStart=new DataView(buffer).getUint16(16,true);
              let checksum=0; for(let i=2;i<=20;i++)checksum^=prepared[i];
              const explicit=new Uint8Array(program);new DataView(explicit.buffer).setUint16(16,123,true);
              const explicitPreserved=new DataView(prepareSpectrumRunTape(explicit)).getUint16(16,true)===123;
              let rejected=false;try{prepareSpectrumRunTape(new Uint8Array([1,2,3]));}catch{rejected=true;}
              const NativeWorker=window.Worker, sent=[],received=[],workerErrors=[];
              window.Worker=class extends NativeWorker {
                constructor(...args){super(...args);
                  this.addEventListener('message',e=>received.push(e.data.message+':'+(e.data.mediaType||'')));
                  this.addEventListener('error',e=>workerErrors.push(e.message));
                }
                postMessage(message,...rest) {
                  if(message.message==='openTAPFile')sent.push({type:message.data.constructor.name,length:message.data.byteLength});
                  return super.postMessage(message,...rest);
                }
              };
              const host=document.createElement('div');document.body.append(host);
              const adapter=findRunAdapter(catalog.machines.find(m=>m.id==='SPECTRUM'),'tap');
              const emulator=await adapter.run({host,romBytes:new Uint8Array(16384),programBytes:program});
              const deadline=performance.now()+10000;
              while((!received.includes('fileOpened:snapshot')||!received.includes('frameCompleted:'))&&performance.now()<deadline)
                await new Promise(resolve=>setTimeout(resolve,50));
              emulator.exit();host.remove();window.Worker=NativeWorker;
              return {originalUnchanged,autoStart,checksum,explicitPreserved,rejected,
                      exactLength:buffer.byteLength===program.byteLength,sent,received,workerErrors};
            }""")
            check(await_result["originalUnchanged"], "Run changed original download bytes")
            check(await_result["autoStart"] == 0 and await_result["checksum"] == 0, "Run autostart/checksum incorrect")
            check(await_result["explicitPreserved"], "Run overwrote explicit BASIC autostart")
            check(await_result["rejected"], "Run accepted an invalid tape")
            check(await_result["exactLength"], "Run included bytes outside the selected typed-array view")
            check(await_result["sent"][0]["type"] == "ArrayBuffer", "Worker received a typed-array view")
            check("fileOpened:tape" in await_result["received"], "Actual worker did not attach the TAP")
            check("fileOpened:snapshot" in await_result["received"], "Actual worker did not load auto-loader snapshot")
            check("frameCompleted:" in await_result["received"], "Emulator did not run frames")
            check(not await_result["workerErrors"], "Emulator worker errors: " + repr(await_result["workerErrors"]))
            check(not errors, "Browser errors: " + repr(errors))
            browser.close()
        for role, size in [
            ("timex2068home", 16384), ("timex2068exrom", 8192),
            ("lambda1", 8192), ("lambda2", 8192), ("nf300", 8192),
        ]:
            payload = bytes([len(role)]) * size
            status, saved = upload(role + ".rom", payload, role=role)
            check(status == 200 and saved["rom"]["bytes"] == size,
                  "Firmware role rejected its exact size: " + role)
            opened = request("api.php?action=roms&file=" + saved["rom"]["filename"])[1]
            check(base64.b64decode(opened["rom"]["data"]) == payload,
                  "Firmware role changed bytes after upload: " + role)
            check(upload(role + "-short.rom", payload[:-1], role=role)[0] == 422,
                  "Firmware role accepted a truncated image: " + role)
        # Capacity checks cannot evict or corrupt an existing image.
        for index in range(26):
            (rom_path.parent / f"manual-{index}.rom").write_bytes(synthetic)
        check(upload("over-capacity.rom", synthetic)[0] == 413, "ROM capacity limit not enforced")
        check(rom_path.read_bytes() == synthetic, "Capacity failure altered existing ROM")
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)

print(f"Passed {checks} ROM persistence, safety, packaging and actual-worker tape checks.")
