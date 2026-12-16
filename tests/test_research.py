import csv
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "experiments" / "minutes-checker")]

import check_evidence  # noqa: E402
import run  # noqa: E402


class Research(unittest.TestCase):
    def test_every_note_matches_its_evidence(self):
        ledgers = sorted((ROOT / "notes").glob("*/evidence.csv"))
        self.assertTrue(ledgers)
        for path in ledgers:
            with open(path, encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            day = max(dt.date.fromisoformat(r["accessed"]) for r in rows)  # checked as of its research date
            note = (path.parent / "README.md").read_text(encoding="utf-8")
            self.assertEqual(check_evidence.check(note, rows, day, 365), [], path.parent.name)

    def test_published_experiment_table(self):
        n, out = run.run()
        table = (ROOT / "experiments" / "minutes-checker" / "README.md").read_text(encoding="utf-8")
        for name, hits in out.items():
            row = next(ln for ln in table.splitlines() if ln.startswith(f"| {name} "))
            self.assertEqual(row.split("|")[3].strip(), str(hits), name)


if __name__ == "__main__":
    unittest.main()
