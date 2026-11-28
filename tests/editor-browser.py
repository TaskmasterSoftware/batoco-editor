"""Optional developer browser check: Python Playwright + installed Chromium, not app dependencies."""
import os
from pathlib import Path
import tempfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("BATOCO_TEST_URL") or "https://" + os.environ["REPLIT_DEV_DOMAIN"]
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


with sync_playwright() as playwright, tempfile.TemporaryDirectory() as temp:
    browser = playwright.chromium.launch(executable_path="/repl/tools/bin/chromium",
        headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
    context = browser.new_context(accept_downloads=True, viewport={"width": 1440, "height": 1000})
    page = context.new_page()
    errors = []
    external = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: external.append(req.url) if not req.url.startswith(BASE) else None)
    page.goto(BASE, wait_until="networkidle")
    page.locator("#source:not([disabled])").wait_for()
    check("HELLO" in page.locator("#source").input_value(), "Catalog sample missing")
    check(page.locator("#highlightLayer .token-keyword").count() > 0, "Highlighting missing")
    check(not page.locator("#machineWarning").is_visible(), "Hidden warnings visible for Spectrum")
    sample = '10 PRINT "BROWSER CHECK"\n20 GOTO 10\n'
    local = Path(temp) / "opened.bas"
    local.write_text(sample)
    page.locator("#fileInput").set_input_files(str(local))
    page.wait_for_function("document.querySelector('#source').value.includes('BROWSER CHECK')")
    check(page.locator("#source").input_value() == sample, "Local file content changed")
    page.locator("#source").click()
    page.locator("#source").press("Control+End")
    page.locator("#source").press("Tab")
    check(page.locator("#source").input_value().endswith("  "), "Tab did not insert spaces")
    page.locator("#source").press("Control+z")
    check(page.locator("#source").input_value() == sample, "Tab undo failed")
    page.locator("#source").fill("10 P")
    options = page.locator("#completionList [role=option]")
    check(options.count() > 1, "Typing a BASIC prefix did not show keyword suggestions")
    first_option = page.locator("#source").get_attribute("aria-activedescendant")
    page.locator("#source").press("ArrowDown")
    second_option = page.locator("#source").get_attribute("aria-activedescendant")
    check(second_option != first_option, "ArrowDown did not change the active suggestion")
    selected_keyword = page.locator("#completionList [aria-selected=true]").inner_text()
    page.locator("#source").press("Enter")
    check(page.locator("#source").input_value() == f"10 {selected_keyword}", "Enter did not replace the BASIC word fragment")
    page.locator("#source").press("Control+z")
    check(page.locator("#source").input_value() == "10 P", "Undo did not revert keyword insertion")
    for protected_source in [
        '10 PRINT "PR',
        "10 REM PR",
        "10 DATA PR",
        "#!machine-not-sub-type: PR",
        "@LOOP: PR",
    ]:
        page.locator("#source").fill(protected_source)
        check(not page.locator("#completionList").is_visible(), f"Suggestions appeared in protected source: {protected_source}")
    page.locator("#source").fill("10 FR")
    page.locator("#machineSelect").select_option("SPECTRUM")
    page.locator("#source").press("Control+Space")
    check(not page.locator("#completionList").is_visible(), "Spectrum suggested a Timex-only keyword")
    page.locator("#machineSelect").select_option("TIMEX")
    page.locator("#source").press("Control+Space")
    check("FREE" in page.locator("#completionList").inner_text(), "Machine switch did not refresh completion vocabulary")
    page.locator("#completionEnabled").uncheck()
    check(not page.locator("#completionList").is_visible(), "Disabling keyword suggestions left the list open")
    page.locator("#completionEnabled").check()
    page.locator("#source").fill(sample + '30 PRINT "EDITED"\n')
    edited = page.locator("#source").input_value()
    with page.expect_download() as event:
        page.get_by_role("button", name="Save source").click()
    download = event.value
    check(download.suggested_filename == "opened.bas", "Source filename incorrect")
    check(Path(download.path()).read_text() == edited, "Downloaded source differs from editor")
    page.locator("#machineSelect").select_option("SPECTRUM")
    with page.expect_download() as event:
        page.locator("#convertButton").click()
    result = event.value
    check(result.suggested_filename == "opened.tap", "Spectrum download filename wrong")
    check(Path(result.path()).read_bytes()[:2] == b"\x13\x00", "Spectrum download is not a TAP")
    check(page.locator("#outputTitle").inner_text() == "Build complete", "Success status missing")
    page.locator("#machineSelect").select_option("C64")
    check(page.locator("#source").input_value() == edited, "Machine selection lost source")
    formats = page.locator("#formatSelect option").evaluate_all("(els) => els.map(e => e.value)")
    check(formats == ["prg", "d64", "raw"], "C64 formats wrong")
    with page.expect_download() as event:
        page.locator("#convertButton").click()
    check(Path(event.value.path()).read_bytes()[:2] == b"\x01\x08", "C64 PRG download invalid")
    page.locator("#formatSelect").select_option("d64")
    page.reload(wait_until="networkidle")
    page.locator("#source:not([disabled])").wait_for()
    check(page.locator("#source").input_value() == edited, "Draft lost on reload")
    check(page.locator("#machineSelect").input_value() == "C64", "Draft machine lost")
    check(page.locator("#formatSelect").input_value() == "d64", "Draft format lost")
    page.locator("#source").fill('PRINT "NO NUMBER"')
    page.locator("#convertButton").click()
    page.wait_for_function("document.querySelector('#outputTitle').textContent === 'Build failed'")
    check("line" in page.locator("#diagnostics").inner_text().lower(), "Actual converter error missing")
    dialogs = []
    def reject_dialog(dialog):
        dialogs.append(dialog.message)
        dialog.dismiss()
    page.on("dialog", reject_dialog)
    page.locator("#newButton").click()
    check(len(dialogs) == 1 and page.locator("#source").input_value() == 'PRINT "NO NUMBER"', "New silently discarded source")
    page.remove_listener("dialog", reject_dialog)
    # Directly inspect both scroll offsets after an actual user scroll.
    long_source = '10 PRINT "' + "X" * 240 + '"\n' + "\n".join(f"{i * 10} PRINT {i}" for i in range(2, 90))
    page.locator("#source").fill(long_source)
    page.locator("#source").evaluate("(el) => { el.scrollTop=240; el.scrollLeft=220; el.dispatchEvent(new Event('scroll')); }")
    aligned = page.evaluate("""() => {
      const t=document.querySelector('#source'), h=document.querySelector('#highlightLayer'), g=document.querySelector('#lineGutter');
      return {left:t.scrollLeft, top:t.scrollTop, gutter:g.scrollTop, transform:h.style.transform,
        width:t.clientWidth, stage:document.querySelector('.code-stage').clientWidth};
    }""")
    check(aligned["left"] > 0 and aligned["top"] > 0, "Editor could not scroll in both directions")
    check(aligned["gutter"] == aligned["top"], "Line numbers did not scroll with code")
    check(f'-{aligned["left"]}px' in aligned["transform"] and f'-{aligned["top"]}px' in aligned["transform"], "Highlight overlay did not scroll with editor")
    check(aligned["width"] <= aligned["stage"], "Long line expanded editor beyond viewport")
    check(page.locator("#lineGutter span").count() == 89, "Gutter line count is wrong")
    # No remote assets are permitted; the local PHP endpoint is the only network dependency.
    check(not external, "External requests detected: " + repr(external))
    check(not errors, "JavaScript errors: " + repr(errors))
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("#source").fill(sample)
    check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile page overflows horizontally")
    page.locator("#convertButton").scroll_into_view_if_needed()
    check(page.locator("#convertButton").is_visible(), "Mobile build control inaccessible")
    page.locator("#machineSelect").select_option("SPECTRUM")
    page.locator("#source").fill('10 PRINT "<img src=x onerror=alert(1)>"')
    check(page.locator("#highlightLayer img").count() == 0, "Source was rendered as executable HTML")
    # Browser engine tests for balanced string highlighting and multiword/function tokens.
    check(page.evaluate("""async () => {
      const {createLanguage}=await import('./assets/language.js');
      const h=createLanguage({keywords:['PRINT','REM','ON ERR','TAB('],directives:['machine']}).highlight;
      const text=h('10 PRINT "open\\n20 ON ERR TAB(1)');
      const doc=new DOMParser().parseFromString(text,'text/html');
      return doc.querySelectorAll('.token-string').length===1 &&
        text.includes('ON ERR</span>') && text.includes('TAB(</span>');
    }"""), "String/multiword/function highlighting failed")
    print(f"Passed {checks} browser checks: open/edit/undo/save, real binary downloads, target changes, errors, drafts, scroll alignment and mobile.")
    browser.close()
