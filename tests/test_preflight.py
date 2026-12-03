import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PreflightTests(unittest.TestCase):
    def run_preflight(self, event_file):
        return subprocess.run(
            [sys.executable, "-B", "preflight.py", "--actions", "examples/actions.csv",
             "--clicks", "examples/clicks.csv", event_file],
            cwd=ROOT, capture_output=True, text=True, timeout=5,
        )

    def test_six_rows_classify_duplicates_and_other_errors(self):
        result = self.run_preflight("examples/events.csv")
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["ready"], 2)
        self.assertEqual(report["rejected"], 4)
        self.assertEqual(
            [(row["line"], row["code"]) for row in report["rows"]],
            [(3, "READY"), (4, "READY"), (5, "DUPLICATE_CONVERSION"),
             (6, "CONVERSION_BEFORE_CLICK"), (7, "MISSING_TIMEZONE"),
             (8, "UNKNOWN_ACTION")],
        )

    def test_missing_required_column_fails_as_file_error(self):
        result = self.run_preflight("examples/missing-header.csv")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Conversion Time", result.stderr)

    def run_preamble_case(self, raw_preamble):
        contents = "\r\n".join([
            raw_preamble,
            "Google Click ID,Conversion Name,Conversion Time",
            "",
            "synthetic-click-1,Lead qualified,2026-01-05 11:00:00+0000",
            "synthetic-click-1,Unknown name,2026-01-05 12:00:00+0000",
            "",
        ])
        with TemporaryDirectory(dir=ROOT / "tests") as directory:
            event_file = Path(directory) / "preamble.csv"
            event_file.write_bytes(contents.encode("utf-8-sig"))
            return self.run_preflight(str(event_file))

    def test_quoted_timezone_preamble_fails_as_file_error(self):
        result = self.run_preamble_case('"Parameters:TimeZone=+0000"')
        self.assertEqual(result.returncode, 1)
        self.assertIn("unquoted Parameters:TimeZone", result.stderr)
        self.assertFalse(result.stdout)

    def test_unquoted_preamble_preserves_physical_lines_with_bom_and_crlf(self):
        result = self.run_preamble_case('Parameters:TimeZone=+0000,,""')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "ready": 1,
            "rejected": 1,
            "rows": [
                {"line": 4, "code": "READY"},
                {"line": 5, "code": "UNKNOWN_ACTION"},
            ],
        })


if __name__ == "__main__":
    unittest.main()
