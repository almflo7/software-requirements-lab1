"""Run manually to verify unexpected load-test failures retain diagnostics."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import load_test


class LoadDiagnosticsTest(unittest.TestCase):
    def test_unexpected_failure_is_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unused.sqlite3"
            with patch.object(load_test, "seed_performance"), patch.object(
                load_test, "connect", side_effect=RuntimeError("diagnostic probe")
            ):
                result = load_test.run_load(path, seconds=0.05, users=1, think_seconds=0.01)

        self.assertGreater(result["unexpected_error_count"]["store_query"], 0)
        error = next(item for item in result["unexpected_errors"]
                     if item["operation"] == "store_query")
        self.assertEqual(error["type"], "RuntimeError")
        self.assertEqual(error["message"], "diagnostic probe")
        self.assertIn("RuntimeError: diagnostic probe", error["traceback"])


if __name__ == "__main__":
    unittest.main()
