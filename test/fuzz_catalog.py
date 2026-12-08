"""Atheris fuzz target for catalog search; run under Linux/WSL, not unittest."""

import os
import sys
import tempfile
from pathlib import Path

import atheris

with atheris.instrument_imports():
    if os.environ.get("FUZZ_VARIANT") == "seeded":
        from seeded_catalog import CatalogError, search_catalog
    else:
        from app.catalog import CatalogError, search_catalog

from app.cli import seed_demo
from app.db import connect


KEYWORDS = ("", "饭", "四季", "%", "_", "x")
CATEGORIES = ("", "主食", "饮品", "不存在")
MIN_PRICES = (0, 2000, 2001, -1, 5000)
MAX_PRICES = (None, 0, 2000, 2001, 5000, -1)


def choice(data: bytes, offset: int, options):
    value = data[offset] if len(data) > offset else ord("0")
    return options[(value - ord("0")) % len(options)]


def main():
    temporary = tempfile.TemporaryDirectory()
    database = Path(temporary.name) / "fuzz-catalog.sqlite3"
    seed_demo(database)
    with connect(database) as connection:
        connection.execute(
            "INSERT INTO menu_items VALUES ('fuzz-drink', 'store-demo', '茶', "
            "'饮品', 0, 0, 'listed')"
        )
        connection.execute(
            "INSERT INTO menu_items VALUES ('fuzz-side', 'store-demo', '小菜', "
            "'配菜', 2001, 3, 'listed')"
        )

    def test_one_input(data: bytes):
        keyword = choice(data, 0, KEYWORDS)
        if keyword == "x":
            keyword = data[4:68].decode("utf-8", errors="ignore").strip()
        category = choice(data, 1, CATEGORIES)
        minimum = choice(data, 2, MIN_PRICES)
        maximum = choice(data, 3, MAX_PRICES)
        invalid = minimum < 0 or (maximum is not None and maximum < minimum)

        if invalid:
            try:
                search_catalog(database, keyword, category, minimum, maximum)
            except CatalogError:
                return
            raise AssertionError("invalid price range was accepted")

        rows = search_catalog(database, keyword, category, minimum, maximum)
        ids = set()
        for row in rows:
            assert row["id"] not in ids, "duplicate menu item"
            ids.add(row["id"])
            assert row["price_cents"] >= minimum, "price below minimum"
            assert maximum is None or row["price_cents"] <= maximum, "price above maximum"
            assert not category or row["category"] == category, "category mismatch"
            assert bool(row["sold_out"]) == (row["available_quantity"] == 0), "sold-out mismatch"

    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
