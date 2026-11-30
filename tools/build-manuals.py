"""Regenerate the offline HTML manuals using only Python's standard library.

Development tool only: distributed HTML is ready to read in default XAMPP.
Original text transcriptions are retained, including their permission notices.
"""
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MANUALS = ROOT / "batoco-editor/assets/manuals"
DOCUMENTS = {
    "zx-spectrum-basic": "ZX Spectrum BASIC Programming",
    "zx-spectrum-plus3-manual": "ZX Spectrum +3 Manual",
}
HEADING = re.compile(r"(?:CHAPTER \d+|APPENDIX [A-Z](?: \(Part \d+\))?|Chapter \d+|Part \d+)$")
LEGACY_NAV = re.compile(r"(?:\[(?:Back|Contents|Next)\]\s*)+$")


def clean_lines(text):
    """Drop only old transcription navigation; reader provides working links."""
    return [line for line in text.splitlines() if not LEGACY_NAV.fullmatch(line.strip())]


def sections_for(slug):
    lines = clean_lines((MANUALS / f"{slug}.txt").read_text(encoding="utf-8"))
    sections = [{"id": "notice", "heading": "", "title": "Copyright and source",
                 "part": False, "lines": []}]
    chapter = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        is_intro = slug == "zx-spectrum-plus3-manual" and line == "Introduction" and not chapter
        if HEADING.fullmatch(line) or is_intro:
            if line.lower().startswith("chapter"):
                chapter = re.search(r"\d+", line).group()
            if is_intro:
                anchor = "introduction"
            elif line.startswith("Part "):
                anchor = f"chapter-{chapter}-part-{line.split()[-1]}"
            else:
                anchor = re.sub(r"[^a-z0-9]+", "-", line.lower()).strip("-")
            title_index = index + 1
            while title_index < len(lines) and not lines[title_index].strip():
                title_index += 1
            # A following heading is not a subtitle.
            title = lines[title_index].strip() if title_index < len(lines) and not HEADING.fullmatch(lines[title_index]) else ""
            sections.append({"id": anchor, "heading": line, "title": title,
                             "part": line.startswith("Part "), "lines": []})
            index = title_index + 1 if title else index + 1
            continue
        sections[-1]["lines"].append(line)
        index += 1
    return sections


def render_blocks(lines):
    blocks = re.split(r"\n\s*\n", "\n".join(lines).strip())
    rendered = []
    for block in blocks:
        if not block.strip():
            continue
        # Retain alignment in code, ASCII diagrams and tables; reflow prose.
        preformatted = any(
            re.match(r"^\s*\d+\s+\S", line)
            or re.match(r"^\s*(?:LET|PRINT|INPUT|FOR|NEXT|IF|GO TO|GOTO|REM|POKE|RANDOMIZE|RUN|LOAD|SAVE)\b", line)
            or re.search(r"\S[ \t]{2,}\S", line)
            or line.startswith(("  ", "\t"))
            for line in block.splitlines()
        )
        if preformatted:
            rendered.append(f"<pre>{escape(block)}</pre>")
        else:
            rendered.append(f"<p>{escape(' '.join(line.strip() for line in block.splitlines()))}</p>")
    return "\n".join(rendered)


def render_manual(slug, title):
    sections = sections_for(slug)
    toc = []
    content = []
    for index, section in enumerate(sections):
        label = section["heading"] or section["title"]
        if section["heading"] and section["title"]:
            label += " — " + section["title"]
        part_class = ' class="subsection"' if section["part"] else ""
        toc.append(f'<li{part_class}><a href="#{section["id"]}">{escape(label)}</a></li>')
        source_heading = ""
        if section["heading"]:
            level = "h3" if section["part"] else "h2"
            source_heading = f'<{level}>{escape(section["heading"])}</{level}>'
            if section["title"]:
                source_heading += f'<p class="section-subtitle">{escape(section["title"])}</p>'
        navigation = []
        if index:
            navigation.append(f'<a href="#{sections[index - 1]["id"]}" rel="prev">Previous section</a>')
        navigation.append('<a href="#contents-title">Contents</a>')
        if index + 1 < len(sections):
            navigation.append(f'<a href="#{sections[index + 1]["id"]}" rel="next">Next section</a>')
        notice_heading = '<h2>Copyright and source</h2>' if index == 0 else ""
        content.append(f'''<section class="manual-section" id="{section["id"]}">
{notice_heading}<div class="source-content">{source_heading}
{render_blocks(section["lines"])}
</div><nav class="section-navigation" aria-label="Section navigation">{' '.join(navigation)}</nav>
</section>''')
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} — Batoco Editor</title>
<link rel="stylesheet" href="reader.css">
<script src="reader.js" defer></script>
</head>
<body id="top">
<a class="skip-link" href="#manual-content">Skip to manual</a>
<header class="reader-header">
<a class="reader-brand" href="../../index.php">BATOCO EDITOR / MANUALS</a>
<h1>{escape(title)}</h1>
<p class="reader-intro">An offline HTML reading edition of the bundled text transcription.
Original wording, credits and redistribution notices are retained. Diagrams missing from
the transcription remain unavailable; this edition does not reconstruct them.</p>
<div class="reader-actions"><a href="../../index.php">Back to editor</a>
<a href="{slug}.txt">Original plain text</a></div>
</header>
<div class="reader-layout">
<aside class="reader-sidebar">
<h2 id="contents-title" tabindex="-1">Contents</h2>
<label for="section-filter">Find a chapter or section</label>
<input id="section-filter" type="search" placeholder="e.g. strings, graphics, memory" autocomplete="off">
<p id="filter-status" role="status">{len(sections)} sections</p>
<nav aria-labelledby="contents-title"><ol id="contents-list">{''.join(toc)}</ol></nav>
<noscript><p>Section links work without JavaScript. Use your browser's Find command to search the manual.</p></noscript>
</aside>
<main id="manual-content">{''.join(content)}</main>
</div>
<footer class="reader-footer">HTML formatting by Batoco Editor. Original notices are at
<a href="#notice">Copyright and source</a>. <a href="#top">Back to top</a>.</footer>
</body>
</html>
'''


if __name__ == "__main__":
    for slug, title in DOCUMENTS.items():
        output = MANUALS / f"{slug}.html"
        output.write_text(render_manual(slug, title), encoding="utf-8")
        print(f"Built {output.relative_to(ROOT)} ({len(sections_for(slug))} sections)")
