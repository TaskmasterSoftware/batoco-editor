"""Advisory checker integration; no ROMs or external packages are needed by the app."""
import json
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BATOCO_TEST_URL") or "https://" + os.environ["REPLIT_DEV_DOMAIN"]
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
    errors = []
    requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(request)
            if "action=check" in request.url else None)
    page.goto(BASE, wait_until="networkidle")
    page.locator("#source:not([disabled])").wait_for()

    def settled():
        page.wait_for_function("""() => /potential issue|possible missing jump destination|no issues found/.test(
            document.querySelector('#syntaxStatus').textContent)""")

    def source(text):
        page.locator("#source").fill(text)
        settled()

    settled()
    check("no issues found" in page.locator("#syntaxStatus").inner_text(), "Initial sample is not checked")
    source("10 GOTO 999\n20 PRINT 1\n")
    check("1 possible missing jump destination" in page.locator("#syntaxStatus").inner_text(),
          "Missing jump destination was not shown as a separate semantic warning")
    check(page.locator(".syntax-error-line").count() == 0,
          "Semantic warning was marked as a syntax error")
    check(page.locator("#convertButton").is_enabled(),
          "Semantic warning disabled Build")
    page.locator(".syntax-semantic-link").click()
    check(page.locator("#source").evaluate("(el) => el.value.slice(el.selectionStart,el.selectionEnd)") == "10 GOTO 999",
          "Clicking a semantic warning does not select its source line")
    source('10 LET A=\n20 PRINT (1+2\n30 IF A PRINT A\n')
    check(page.locator(".syntax-error-line").count() == 3, "Errors throughout source are not highlighted")
    check(page.locator("#convertButton").is_enabled(), "Syntax warnings disable Build")
    check("Ready when you are" in page.locator("#outputTitle").inner_text(), "Advisory checks overwrite build results")
    page.locator(".syntax-line-link").filter(has_text="Line 2:").first.click()
    check(page.locator("#source").evaluate("(el) => el.value.slice(el.selectionStart,el.selectionEnd)") == "20 PRINT (1+2",
          "Clicking a warning does not select its source line")
    source('#!machine:C64, VIC20\n10 BEEP 1,2\n#!end-machine:\n#!machine:SPECTRUM\n10 PRINT "OK"\n#!end-machine:\n')
    check(page.locator(".syntax-error-line").count() == 0, "Foreign-machine code was checked")
    original = page.locator("#source").input_value()
    page.locator("#machineSelect").select_option("C64")
    settled()
    check("Commodore 64" in page.locator("#syntaxStatus").inner_text(), "Selected machine is not named")
    check(page.locator(".syntax-error-line").count() == 1, "C64 unsupported statement was not marked")
    check("Line 2:" in page.locator("#syntaxIssues").inner_text(), "Conditional warning maps to wrong source line")
    check(page.locator("#source").input_value() == original, "Machine check changed source")
    with page.expect_download() as download:
        page.locator("#convertButton").click()
    check(download.value.suggested_filename.endswith(".prg"), "Soft warning prevented an otherwise supported build")
    settled()
    check(page.locator("#outputTitle").inner_text() == "Build complete", "Background check removed build success")
    check(page.locator(".syntax-error-line").count() == 1, "Warnings were not restored after building")

    mixed_blocks = ('#!machine:C64\n10 PRINT 1\n#!end-machine:\n'
                    '#!machine-not:C64\n20 PRINT 2\n#!end-machine:\n'
                    '#!machine-sub-type:SPECTRUM\n30 PRINT 3\n#!end-machine:\n'
                    '#!machine-not-sub-type:SPECTRUM\n40 PRINT 4\n#!end-machine:\n')
    source(mixed_blocks)
    page.locator("#source").evaluate("(el) => el.setSelectionRange(5, 12)")
    c64_inactive = page.locator(".inactive-machine-line").all_text_contents()
    check(c64_inactive == ["20 PRINT 2", "30 PRINT 3"],
          "C64 did not dim the excluded negative-machine and subtype blocks")
    check(page.locator(".inactive-machine-line").first.evaluate(
        "(el) => getComputedStyle(el).opacity") == "0.48", "Inactive code is not visually subdued")
    check(page.locator(".syntax-error-line").count() == 0,
          "Inactive highlighting changed advisory diagnostics")
    selection = page.locator("#source").evaluate("(el) => [el.selectionStart, el.selectionEnd]")
    page.locator("#machineSelect").select_option("PLUS3")
    settled()
    check(page.locator(".inactive-machine-line").all_text_contents() == ["10 PRINT 1", "40 PRINT 4"],
          "Switching to a Spectrum subtype did not refresh inactive block styling")
    check(page.locator("#source").input_value() == mixed_blocks,
          "Switching targets changed source while updating inactive styling")
    check(page.locator("#source").evaluate("(el) => [el.selectionStart, el.selectionEnd]") == selection,
          "Switching targets changed selection offsets while updating inactive styling")

    page.locator("#machineSelect").select_option("C64")
    settled()
    source('#!machine-not:C64\nNOT NUMBERED\n#!end-machine:\n10 PRINT 1\n')
    check(page.locator(".syntax-error-line").count() == 0, "machine-not code was checked")
    check(page.locator(".inactive-machine-line").all_text_contents() == ["NOT NUMBERED"],
          "Excluded machine-not code was not shown as inactive")
    source('#!machine-not-sub-type:SPECTRUM\nBROKEN\n#!end-machine:\n10 PRINT 1\n')
    check(page.locator(".syntax-error-line").count() == 1, "Active negative-subtype block ignored")
    page.locator("#machineSelect").select_option("PLUS3")
    settled()
    check(page.locator(".syntax-error-line").count() == 0, "Converter subtype not used to skip code")
    source('10 PRINT \\\n(1+2)\n20 REM unmatched (\n30 DATA (hello,world):PRINT "("\n')
    check(page.locator(".syntax-error-line").count() == 0, "Comments, strings, DATA or continuations caused warnings")

    page.locator("label").filter(has=page.locator("#labelsToggle")).click()
    source('@LOOP:\nPRINT "HELLO"\nGOTO @LOOP\n')
    check(page.locator(".syntax-error-line").count() == 0, "Labels are not accepted in label mode")
    page.locator("label").filter(has=page.locator("#labelsToggle")).click()
    settled()
    check(page.locator(".syntax-error-line").count() == 3, "Label-mode change did not recheck source")

    source('10 PRINT "SAFE <img src=x onerror=alert(1)>"\n')
    check(page.locator("#highlightLayer img").count() == 0, "Source text was inserted as HTML")
    page.locator("#formatSelect").select_option("dos")
    page.locator("#machineSelect").select_option("SPECTRUM")
    page.locator("#formatSelect").select_option("wav")
    source('10 PRINT "CHECK NATIVE NOT WAV"\n')
    check(json.loads(requests[-1].post_data)["format"] == "tap", "Checker generated audio for selected WAV output")
    check(page.locator("#formatSelect").input_value() == "wav", "Checker changed download format")

    # Delayed stale results from an earlier machine must never appear under a new target.
    page.route("**/api.php?action=check", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"ok": True, "diagnostics": []})))
    page.locator("#source").fill('10 PRINT "ONE"\n')
    page.locator("#source").fill('10 PRINT "TWO"\n')
    page.locator("#machineSelect").select_option("BBCMASTER")
    settled()
    check("BBC Master" in page.locator("#syntaxStatus").inner_text(), "Old machine result replaced current result")
    page.unroute("**/api.php?action=check")
    page.locator("#source").fill("")
    page.wait_for_function("document.querySelector('#syntaxStatus').textContent === 'No code to check'")
    check(page.locator(".syntax-error-line").count() == 0, "Empty source retained stale highlights")
    check(not errors, "Browser errors: " + str(errors))
    browser.close()
print(f"Passed {checks} browser syntax-check, conditional, soft-build and safety checks.")
