"""Create an isolated copy of the lab project with three documented defects."""

import hashlib
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3] / "software-requirements-lab1"
SOURCE = ROOT / "code"
TARGET = Path(__file__).resolve().parent / "project"

if TARGET.exists():
    raise SystemExit(f"Target already exists: {TARGET}")

for name in ("app", "scripts"):
    shutil.copytree(
        SOURCE / name,
        TARGET / name,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )

changes = [
    {
        "id": "S1",
        "file": "app/access.py",
        "type": "unmasked phone disclosure",
        "before": 'return phone[:3] + "****" + phone[-4:]',
        "after": "return phone",
        "trigger": "mask_phone('13812345678')",
        "expected": "138****5678",
        "seeded_result": "13812345678",
    },
    {
        "id": "S2",
        "file": "app/map_points.py",
        "type": "delivery fee boundary",
        "before": "300 if distance <= 2 else 500 if distance <= 5 else None",
        "after": "300 if distance < 2 else 500 if distance <= 5 else None",
        "trigger": "delivery_fee({'x': 0, 'y': 0}, {'x': 2, 'y': 0})",
        "expected": "fee 300",
        "seeded_result": "fee 500",
    },
    {
        "id": "S3",
        "file": "app/after_sales.py",
        "type": "undefined variable",
        "before": 'target = "succeeded" if succeeded else "failed"',
        "after": 'target = "succeeded" if success else "failed"',
        "trigger": "apply_refund_result(path, order_id, True)",
        "expected": "refund result processed",
        "seeded_result": "NameError for success",
    },
]

for change in changes:
    source_file = SOURCE / change["file"]
    target_file = TARGET / change["file"]
    original = source_file.read_text(encoding="utf-8")
    if original.count(change["before"]) != 1:
        raise SystemExit(f"Expected one source occurrence: {change['id']}")
    seeded = original.replace(change["before"], change["after"], 1)
    target_file.write_text(seeded, encoding="utf-8")
    change["original_sha256"] = hashlib.sha256(source_file.read_bytes()).hexdigest()
    change["seeded_sha256"] = hashlib.sha256(target_file.read_bytes()).hexdigest()

manifest = {
    "base_commit": (ROOT / ".git" / "refs" / "heads" / "main").read_text().strip(),
    "source": str(SOURCE),
    "copy": str(TARGET),
    "changes": changes,
}
(TARGET.parent / "manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(f"Created {TARGET} with {len(changes)} seeded defects")
