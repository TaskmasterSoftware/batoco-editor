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
    check(not page.locator("#runButton").is_disabled(), "Spectrum TAP Run adapter was not enabled")
    page.locator("#formatSelect").select_option("tzx")
    check(page.locator("#runButton").is_disabled(), "Unsupported Spectrum TZX Run format was enabled")
    page.locator("#formatSelect").select_option("tap")
    page.locator("#machineSelect").select_option("C64")
    check(page.locator("#runButton").is_disabled(), "Unsupported C64 Run adapter was enabled")
    check(page.locator("#commodoreCaseGroup").is_visible(), "Commodore lowercase option did not appear")
    check(page.locator("#tapeNameGroup").is_hidden(), "Tape name was shown for a Commodore PRG")
    page.locator("#formatSelect").select_option("d64")
    check(page.locator("#diskNameGroup").is_visible(), "C64 D64 disk-name field did not appear")
    check(page.locator("#tapeNameLabel").inner_text() == "D64 program name", "D64 program-name label was not updated")
    page.locator("#machineSelect").select_option("VIC20")
    check(page.locator("#formatSelect option").evaluate_all("(els) => els.map(e => e.value)") == ["prg", "raw"],
          "VIC-20 output formats wrong")
    check(page.locator("#commodoreCaseGroup").is_visible(), "VIC-20 lowercase option was hidden")
    page.locator("#machineSelect").select_option("SPECTRUM")
    with page.expect_file_chooser() as chooser_info:
        page.locator("#runButton").click()
    chooser_info.value.set_files({
        "name": "not-a-rom.rom",
        "mimeType": "application/octet-stream",
        "buffer": b"not a ROM"
    })
    page.wait_for_function("document.querySelector('#outputTitle').textContent === 'ROM not loaded'")
    check("16 KiB" in page.locator("#diagnostics").inner_text(), "Run did not reject an incorrectly sized ROM")
    check(page.locator("#emulatorDialog").is_hidden(), "Invalid ROM opened the emulator")
    page.add_script_tag(url="/assets/emulator/jsspeccy/jsspeccy.js")
    check(page.evaluate("typeof window.JSSpeccy === 'function'"), "Bundled JSSpeccy runtime did not load locally")
    original_source = page.locator("#source").input_value()
    page.locator("#machineReferenceToggle").click()
    check(page.locator("#machineReferencePane").is_visible(), "Machine reference pane did not open")
    check("ZX Spectrum BASIC notes" in page.locator("#machineReferencePane").inner_text(), "Spectrum notes were not loaded")
    check("Full manuals appear only where redistribution permission is documented" in page.locator("#machineReferencePane").inner_text(),
          "Manual rights notice missing")
    spectrum_manual = page.locator("#machineReferenceContent a", has_text="full ZX Spectrum BASIC manual")
    check(spectrum_manual.count() == 1, "Spectrum manual link was not shown")
    check(spectrum_manual.get_attribute("href").endswith("assets/manuals/zx-spectrum-basic.txt"),
          "Spectrum manual link did not point to the local bundled text")
    check(page.locator("#machineReferenceContent a", has_text="source and permission notice").count() == 1,
          "Spectrum manual permission source was not linked")
    page.locator("#source").fill('10 PRINT "REFERENCE CHECK"\n')
    reference_source = page.locator("#source").input_value()
    page.locator("#machineSelect").select_option("C64")
    check(page.locator("#source").input_value() == reference_source, "Machine switch changed the source")
    check("Commodore 64 BASIC V2 notes" in page.locator("#machineReferencePane").inner_text(), "Machine switch did not update notes")
    check(page.locator("#commodoreCaseGroup").is_visible(), "Commodore lowercase option was not shown for C64")
    page.locator("#formatSelect").select_option("d64")
    check(page.locator("#diskNameGroup").is_visible(), "D64 disk-name field was not shown")
    check(page.locator("#tapeNameGroup").is_visible(), "D64 program-name field was not shown")
    page.locator("#formatSelect").select_option("prg")
    check(page.locator("#diskNameGroup").is_hidden(), "D64 disk-name field remained visible for PRG")
    check(page.locator("#machineReferenceContent a", has_text="manual").count() == 0,
          "Uncleared C64 manual was shown as bundled")
    page.locator("#machineSelect").select_option("PLUS3")
    check("ZX Spectrum +3 BASIC notes" in page.locator("#machineReferencePane").inner_text(),
          "Spectrum +3 notes were not loaded")
    check(page.locator("#machineReferenceContent a", has_text="full ZX Spectrum +3 manual").count() == 1,
          "Spectrum +3 manual link was not shown")
    page.locator("#machineSelect").select_option("C64")
    check(page.locator("#helpToggle").get_attribute("aria-label") == "Open editor help", "Help button label missing")
    page.locator("#helpToggle").click()
    check(page.locator("#helpDialog").is_visible(), "Separate Help view did not open")
    check("Using the editor" in page.locator("#helpDialog").inner_text(), "Help instructions missing")
    check("Run currently supports ZX Spectrum TAP" in page.locator("#helpDialog").inner_text(), "Run requirements were omitted from Help")
    check("Commodore 64 BASIC V2 notes" in page.locator("#helpDialog").inner_text(), "Help view did not use selected machine notes")
    page.locator("#helpDialogDone").click()
    check(page.locator("#helpDialog").is_hidden(), "Help view did not close")
    page.locator("#machineReferenceToggle").click()
    check(page.locator("#machineReferencePane").is_hidden(), "Machine reference pane did not close")
    page.locator("#machineSelect").select_option("SPECTRUM")
    page.locator("#source").fill(original_source)
    check(page.locator("#referenceList").inner_text().count("PRINT") > 0, "Converter-backed keyword reference disappeared")
    check(page.evaluate("""async () => {
      const { getReferenceDocument } = await import('./assets/reference-documents.js');
      const catalog = await (await fetch('./api.php?action=catalog')).json();
      return catalog.machines.every(machine => Boolean(getReferenceDocument(machine.id)));
    }"""), "A catalog machine has no local reference document")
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
    page.locator("#source").fill("10 ON FR")
    page.locator("#machineSelect").select_option("SPECTRUM")
    page.locator("#source").press("Control+Space")
    check(not page.locator("#completionList").is_visible(), "Spectrum suggested a Timex-only keyword")
    page.locator("#machineSelect").select_option("TIMEX")
    page.locator("#source").press("Control+Space")
    check("FREE" in page.locator("#completionList").inner_text(), "Machine switch did not refresh completion vocabulary")
    page.locator("#completionEnabled").uncheck()
    check(not page.locator("#completionList").is_visible(), "Disabling keyword suggestions left the list open")
    page.locator("#completionEnabled").check()
    syntax_cases = page.evaluate("""async () => {
      const {createLanguage}=await import('./assets/language.js');
      const language=createLanguage({keywords:[
        'PRINT','LET','IF','THEN','ELSE','GOTO','ON','ABS','SIN','STOP','PEEK','POKE'
      ]});
      const complete=(source)=>language.complete(source,source.length,{explicit:true})?.items||[];
      return {
        statement:complete('10 P'),
        colonStatement:complete('10 PRINT 1:PR'),
        quotedColon:complete('10 PRINT "A:B":PR'),
        expression:complete('10 PRINT S'),
        assignment:complete('10 LET A=S'),
        thenStatement:complete('10 IF X=1 THEN G'),
        ambiguousFallback:complete('10 ON P')
      };
    }""")
    check("PRINT" in syntax_cases["statement"] and "POKE" in syntax_cases["statement"]
          and "SIN" not in syntax_cases["statement"] and "STOP" not in syntax_cases["statement"],
          "Recognized statement position did not limit suggestions to statement words")
    check(syntax_cases["colonStatement"] == ["PRINT"], "Colon did not start a new statement context")
    check(syntax_cases["quotedColon"] == ["PRINT"], "Colon inside a string was treated as a statement separator")
    check("SIN" in syntax_cases["expression"] and "STOP" not in syntax_cases["expression"]
          and "POKE" not in syntax_cases["expression"],
          "PRINT expression context included non-expression suggestions")
    check("SIN" in syntax_cases["assignment"] and "STOP" not in syntax_cases["assignment"],
          "Assignment expression context did not limit suggestions")
    check(syntax_cases["thenStatement"] == ["GOTO"], "THEN did not start a statement context")
    check("POKE" in syntax_cases["ambiguousFallback"] and "PEEK" in syntax_cases["ambiguousFallback"],
          "Ambiguous ON syntax did not safely fall back to the machine vocabulary")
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
    wrap_button = page.locator("#wrapSelectionButton")
    check(wrap_button.is_disabled(), "Wrap action was enabled without a selection")
    wrap_source = '10 PRINT "BEFORE"\n20 PRINT "CHOSEN BLOCK"\n30 PRINT "AFTER"\n'
    page.locator("#source").fill(wrap_source)
    page.locator("#source").evaluate("""el => {
      const start=el.value.indexOf('CHOSEN')+2;
      el.setSelectionRange(start,start+4);
      el.dispatchEvent(new Event('select'));
    }""")
    check(not wrap_button.is_disabled(), "Selecting BASIC text did not enable the wrap action")
    wrap_button.click()
    check(page.locator("#wrapDialog").is_visible(), "Machine picker did not open")
    check("Lines 2–2" in page.locator("#wrapLineSummary").inner_text(), "Partial selection did not expand to its complete line")
    check(page.locator("#wrapMachineOptions input").count() == 15, "Machine picker did not use the complete converter catalog")
    c64_option = page.locator('#wrapMachineOptions input[value="C64"]')
    spectrum_option = page.locator('#wrapMachineOptions input[value="SPECTRUM"]')
    check(c64_option.is_checked(), "Current machine was not preselected")
    spectrum_option.check()
    c64_option.uncheck()
    spectrum_option.uncheck()
    check(page.locator("#wrapApply").is_disabled(), "No-machine selection could still apply")
    check(page.locator("#source").input_value() == wrap_source, "Opening the picker changed source")
    page.locator("#wrapDialogCancel").click()
    check(page.locator("#source").input_value() == wrap_source, "Cancelling the picker changed source")
    # Reopen and select a two-machine group.
    wrap_button.click()
    spectrum_option = page.locator('#wrapMachineOptions input[value="SPECTRUM"]')
    c64_option = page.locator('#wrapMachineOptions input[value="C64"]')
    spectrum_option.check()
    c64_option.check()
    page.locator("#wrapApply").click()
    wrapped_source = ('10 PRINT "BEFORE"\n#!machine:SPECTRUM,C64\n'
                      '20 PRINT "CHOSEN BLOCK"\n#!end-machine:\n30 PRINT "AFTER"\n')
    check(page.locator("#source").input_value() == wrapped_source, "Group directives or full-line selection were incorrect")
    page.locator("#source").press("Control+z")
    check(page.locator("#source").input_value() == wrap_source, "Undo did not restore the selected source")
    page.locator("#source").evaluate("""el => {
      const start=el.value.indexOf('CHOSEN')+1;
      el.setSelectionRange(start,start+2);
      el.dispatchEvent(new Event('select'));
    }""")
    wrap_button.click()
    page.locator("#wrapApply").click()
    single_wrapped_source = ('10 PRINT "BEFORE"\n#!machine:C64\n'
                             '20 PRINT "CHOSEN BLOCK"\n#!end-machine:\n30 PRINT "AFTER"\n')
    check(page.locator("#source").input_value() == single_wrapped_source, "Single-machine wrapper was incorrect")
    page.locator("#source").press("Control+z")
    check(page.locator("#source").input_value() == wrap_source, "Single-machine wrapper could not be undone")
    conditional_source = ('10 PRINT "OUTSIDE"\n#!machine:C64\n'
                          '20 PRINT "INSIDE"\n#!end-machine:\n30 PRINT "OUTSIDE"\n')
    page.locator("#source").fill(conditional_source)
    page.locator("#source").evaluate("""el => {
      const start=el.value.indexOf('INSIDE')+1;
      el.setSelectionRange(start,start+3);
      el.dispatchEvent(new Event('select'));
    }""")
    wrap_button.click()
    check(page.locator("#wrapDialog").is_hidden(), "Wrapping inside an existing machine block was allowed")
    check("already inside" in page.locator("#toastRegion").inner_text(), "Nested-block warning was not shown")
    page.locator("#source").evaluate("""el => {
      const start=el.value.indexOf('#!machine:C64');
      el.setSelectionRange(start,start+8);
      el.dispatchEvent(new Event('select'));
    }""")
    wrap_button.click()
    check(page.locator("#wrapDialog").is_hidden(), "Selecting existing conditional directives was allowed")
    check("existing machine directive" in page.locator("#toastRegion").inner_text(), "Directive-selection warning was not shown")
    near_limit_source = "\n".join(f"{index * 10} REM {'X' * 78}" for index in range(746))
    check(len(near_limit_source.encode("utf-8")) == 65536, "Oversize-wrap fixture is not exactly at the source limit")
    check(page.locator("#wrapDialog").is_hidden(), "Machine picker remained open after rejecting an unsafe selection")
    check(not page.locator("#source").is_disabled(), "Source editor became disabled after rejecting an unsafe selection")
    page.locator("#source").evaluate("(el, value) => { el.value=value; el.dispatchEvent(new Event('input', {bubbles:true})); }", near_limit_source)
    page.locator("#source").evaluate("(el) => { el.setSelectionRange(0, 2); el.dispatchEvent(new Event('select')); }")
    wrap_button.click()
    page.locator("#wrapApply").click()
    check(page.locator("#wrapDialog").is_visible(), "Oversize wrap unexpectedly closed its dialog")
    check("source-size limit" in page.locator("#toastRegion").inner_text(), "Oversize wrap did not explain the size limit")
    check(page.locator("#source").input_value() == near_limit_source, "Oversize wrap changed the source")
    page.locator("#wrapDialogCancel").click()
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
    print(f"Passed {checks} browser checks: open/edit/undo/save, real binary downloads, Run compatibility gating, target changes, errors, drafts, scroll alignment and mobile.")
    browser.close()
