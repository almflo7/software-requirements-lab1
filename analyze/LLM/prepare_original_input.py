"""Package only original requirements and application source for model review."""

import hashlib
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2] / "software-requirements-lab1"
OUTPUT = HERE / "original_source_only.zip"

with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
    archive.write(REPO / "requirements.md", "requirements.md")
    for folder in ("app", "scripts"):
        for path in sorted((REPO / "code" / folder).rglob("*")):
            if path.is_file() and path.suffix in {".py", ".sql"}:
                archive.write(path, path.relative_to(REPO / "code"))

with zipfile.ZipFile(OUTPUT) as archive:
    names = archive.namelist()
    assert all(not name.startswith("tests/") for name in names)
    assert all("__pycache__" not in name for name in names)

print(f"{OUTPUT.name}: {len(names)} files; sha256={hashlib.sha256(OUTPUT.read_bytes()).hexdigest()}")
