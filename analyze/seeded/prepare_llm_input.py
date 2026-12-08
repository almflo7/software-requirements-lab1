"""Package the seeded project without the defect manifest for an independent review."""

import hashlib
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3] / "software-requirements-lab1"
HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "project_review_input.zip"

with zipfile.ZipFile(OUTPUT, "w", compression=zipfile.ZIP_DEFLATED) as archive:
    archive.write(ROOT / "requirements.md", "requirements.md")
    for path in sorted((HERE / "project").rglob("*")):
        if path.is_file() and path.suffix in {".py", ".sql"}:
            archive.write(path, path.relative_to(HERE / "project"))

digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
print(f"{OUTPUT.name}: {OUTPUT.stat().st_size} bytes; sha256={digest}")
