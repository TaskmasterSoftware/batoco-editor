"""Copy only jsbeeb's JavaScript dependency closure, never its public ROMs.

Development-only: python tools/vendor-jsbeeb.py /path/to/jsbeeb-checkout
Review/reapply the documented utils.js local-only changes after refreshing.
The downloaded editor uses these source modules directly, without a build.
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

PIN = "4a8f2979d6d57309d8b07e69ebfeb5b5ed1a833e"
source = Path(sys.argv[1]).resolve()
assert subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip() == PIN
target = Path(__file__).resolve().parents[1] / "batoco-editor/third-party/jsbeeb"
pending = ["6502.js", "models.js", "video.js", "soundchip.js", "cmos.js", "tapes.js"]
seen = set()
while pending:
    relative = pending.pop()
    if relative in seen:
        continue
    seen.add(relative)
    path = source / "src" / relative
    text = path.read_text()
    for name in re.findall(r'^\s*import\b.*?from\s+["\']([^"\']+)["\']', text, re.M):
        if not name.startswith("."):
            assert relative == "utils.js" and name in ("pako", "fflate"), (relative, name)
            continue  # Removed by the local-only utils patch, not distributed.
        pending.append(str((Path(relative).parent / name).as_posix()).removeprefix("./"))
    destination = target / "src" / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, destination)
for name in ["COPYING", "README.md", "package.json"]:
    shutil.copyfile(source / name, target / name)
(target / "SOURCE-MANIFEST.txt").write_text(PIN + "\n" + "\n".join(sorted(seen)) + "\n")
print(f"Copied {len(seen)} source modules; no ROMs or external packages.")
