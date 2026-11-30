"""Create the complete XAMPP download, always excluding user ROM images."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "batoco-editor"
OUTPUT = ROOT / "generated-artifacts/batoco-editor.zip"


def download_files():
    for path in sorted(APP.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        relative = path.relative_to(APP)
        # Allow only distributed documentation/access rules in the ROM folder.
        # Excluding by folder also protects ROMs with uppercase or odd extensions.
        if relative.parts[0] == "roms" and relative.as_posix() not in ("roms/README.txt", "roms/.htaccess") \
                and not (len(relative.parts) == 3 and relative.name == ".gitkeep"):
            continue
        if path.suffix.lower() == ".rom":
            continue
        yield path


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    files = list(download_files())
    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(OUTPUT) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(files)
        assert all(archive.read(p.relative_to(ROOT).as_posix()) == p.read_bytes() for p in files)
    print(f"Built and verified {OUTPUT.relative_to(ROOT)}: {len(files)} files, no user ROMs.")
