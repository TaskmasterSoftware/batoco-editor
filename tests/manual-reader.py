"""Check generated manual fidelity, local links and offline reader interactions."""
import importlib.util
import os
from pathlib import Path
import re
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_manuals", ROOT / "tools/build-manuals.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
checks = 0


def check(value, message):
    global checks
    assert value, message
    checks += 1


class ManualParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.source_text = []
        self.source_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a":
            self.links.append(attrs.get("href", ""))
        if self.source_depth:
            self.source_depth += 1
        elif "source-content" in attrs.get("class", "").split():
            self.source_depth = 1

    def handle_endtag(self, tag):
        if self.source_depth:
            self.source_depth -= 1

    def handle_data(self, data):
        if self.source_depth:
            self.source_text.append(data)


normalize = lambda text: re.sub(r"\s+", "", text)
for slug, title in builder.DOCUMENTS.items():
    path = builder.MANUALS / f"{slug}.html"
    generated = path.read_text()
    check(generated == builder.render_manual(slug, title), "HTML not regenerated: " + slug)
    parser = ManualParser()
    parser.feed(generated)
    check(len(parser.ids) == len(set(parser.ids)), "Duplicate section ids: " + slug)
    check(all(link[1:] in parser.ids for link in parser.links if link.startswith("#")),
          "Broken section link: " + slug)
    expected = "\n".join(builder.clean_lines((builder.MANUALS / f"{slug}.txt").read_text()))
    check(normalize("".join(parser.source_text)) == normalize(expected),
          "Manual text was lost or changed: " + slug)
    check(all((path.parent / link).is_file() for link in parser.links if not link.startswith("#")),
          "Broken local source/editor link: " + slug)

# These browser tools are developer-only, never dependencies of the editor.
from playwright.sync_api import sync_playwright

base = os.environ.get("BATOCO_TEST_URL") or "https://" + os.environ["REPLIT_DEV_DOMAIN"]
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path="/repl/tools/bin/chromium",
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    external = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: external.append(req.url) if not req.url.startswith(base) else None)
    for slug, expected_count in [("zx-spectrum-basic", 33), ("zx-spectrum-plus3-manual", 45)]:
        page.goto(base + f"/assets/manuals/{slug}.html", wait_until="networkidle")
        check(page.locator("#contents-list li").count() == expected_count, "Incorrect contents count")
        page.locator("#section-filter").fill("graphics")
        check(page.locator("#contents-list li:visible").count() == 1, "Section filtering failed")
        check(page.locator(".manual-section:visible").count() == expected_count, "Filter hid manual text")
        page.locator("#contents-list li:visible a").click()
        check(page.evaluate("location.hash").endswith(("-17", "-part-17")), "Graphics link did not navigate")
        page.locator("#section-filter").fill("no-such-section-xyz")
        check(page.locator(".reader-filter-empty").is_visible(), "Missing no-matches feedback")
        page.get_by_role("button", name="Clear search").click()
        check(page.locator("#contents-list li:visible").count() == expected_count, "Clear search failed")
        page.locator("#contents-list a[href='#chapter-2']").click()
        check(page.locator("#chapter-2").evaluate("(el) => Math.abs(el.getBoundingClientRect().top) < 150"),
              "Section anchor did not scroll to content")
        check(page.locator("#chapter-2 .section-navigation a[rel='next']").count() == 1,
              "Next section navigation missing")
        page.set_viewport_size({"width": 390, "height": 844})
        check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Reader overflowed mobile viewport")
        page.set_viewport_size({"width": 1280, "height": 900})
    check(not errors, "Reader JavaScript errors: " + repr(errors))
    check(not external, "Reader fetched external dependencies: " + repr(external))
    no_js = browser.new_context(java_script_enabled=False)
    page = no_js.new_page()
    page.goto(base + "/assets/manuals/zx-spectrum-plus3-manual.html#chapter-8-part-27", wait_until="networkidle")
    check(page.locator("#chapter-8-part-27").is_visible(), "Reader needs JavaScript to display sections")
    check("Guide to +3DOS" in page.locator("#chapter-8-part-27").inner_text(), "Deep linked part missing")
    check(page.locator("#chapter-8-part-27").evaluate("(el) => Math.abs(el.getBoundingClientRect().top) < 150"),
          "Direct section link did not immediately reach its target")
    browser.close()

print(f"Passed {checks} manual fidelity, navigation, filter, mobile and offline checks.")
