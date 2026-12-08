"""Adapt the existing verification inputs to the isolated seeded project."""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3] / "software-requirements-lab1"
ESBMC = Path(__file__).resolve().parent.parent / "ESBMC"
SEEDED = Path(__file__).resolve().parent

cases = (
    (
        "mask_phone_length.py",
        "S1_mask_phone_length_current.py",
        'return phone[:3] + "****" + phone[-4:]',
        "return phone",
        "mask_phone",
        "app/access.py",
    ),
    (
        "delivery_fee_boundaries.py",
        "S2_delivery_fee_boundaries.py",
        "300 if distance <= 2 else 500 if distance <= 5 else None",
        "300 if distance < 2 else 500 if distance <= 5 else None",
        "delivery_fee",
        "app/map_points.py",
    ),
)

for original, output, before, after, function, source in cases:
    content = (ESBMC / original).read_text(encoding="utf-8")
    if content.count(before) != 1:
        raise SystemExit(f"Expected one harness occurrence in {original}")
    generated = content.replace(before, after, 1)
    destination = SEEDED / output
    destination.write_text(generated, encoding="utf-8")
    seeded_source = (SEEDED / "project" / source).read_text(encoding="utf-8")
    def find_function(text):
        tree = ast.parse(text)
        return ast.dump(next(
            node for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == function
        ), include_attributes=False)
    if function == "mask_phone" and find_function(generated) != find_function(seeded_source):
        raise SystemExit("S1 harness function differs from seeded project")
    print(f"Created {destination}")
