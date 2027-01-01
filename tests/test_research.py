import csv
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "experiments" / "minutes-checker")]

import check_evidence  # noqa: E402
import check_minutes  # noqa: E402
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

    def test_published_tables_of_varied_wording(self):
        table = (ROOT / "experiments" / "minutes-checker" / "README.md").read_text(encoding="utf-8")
        for name, first in (("cases.json", {}), ("blind.json", {"reversed": "6, 0 | ", "swapped": "3, 0 | ", "clean": "-, 1 | "})):
            for kind, (cases, hits, alarms) in run.varied(name).items():
                self.assertIn(f"| {kind} | {cases} | {first.get(kind, '')}{hits if kind != 'clean' else '-'} | {alarms} |", table)

    def hints(self, talk, text):
        return [kind for kind, _ in check_minutes.check(talk, f"# M\n\n{text}\n") if kind in ("swap", "reversed")]

    def test_which_way_a_decision_points(self):
        for text, way in (("We agreed to renew the lease", True), ("We agreed not to renew the lease", False), ("We declined to renew the lease", False),
                          ("We refused to cancel the lease", True), ("We haven\u2019t approved the lease", False), ("Not only did we approve the lease", True)):
            self.assertEqual([d[1] for d in check_minutes.decisions(text)], [way], text)
        for text in ("Should we approve the lease?", "If they approve the lease", "We might cancel the lease"):
            self.assertEqual(check_minutes.decisions(text), [], text)

    def test_reversed_decision(self):
        talk = "You: We take the pilot and we agree to the pilot fee, but we reject the exclusive deal."
        self.assertEqual(self.hints(talk, "We agreed to the pilot fee and rejected the exclusive deal."), [])
        self.assertEqual(self.hints(talk, "We agreed to the exclusive deal."), ["reversed"])
        self.assertEqual(self.hints(talk, "We rejected the insurance."), [])  # never discussed, so nothing to compare
        self.assertEqual(self.hints("Ana: We accept the pilot.\nAna: Sorry, no. We decline the pilot.", "Ana accepted the pilot."), ["reversed"])

    def test_correct_minutes_that_once_gave_a_false_alarm(self):
        for talk, text in (("Ana: We cancel the trip.\nBen: Yes, agreed.", "The trip is cancelled."),
                           ("Ana: We keep the Porto office.\nBen: The Braga office will close.", "The Braga office was dropped."),
                           ("Ana: I can't believe they accepted the offer!", "They accepted the offer.")):
            self.assertEqual(self.hints(talk, text), [], text)

    def test_swapped_numbers(self):
        talk = "You: We have forty-five guides, the fee is $900 and 35 percent are new."
        self.assertEqual(self.hints(talk, "45 guides, 900 dollars, 35% new."), [])
        self.assertEqual(self.hints(talk, "35 guides, 45% new."), ["swap", "swap"])
        self.assertEqual(self.hints(talk, "45 people work there."), [])  # another word for the same thing

    def test_units_do_not_change_the_numbers(self):
        self.assertEqual(check_minutes.numbers("two hundred and ten vans, 1.5 million and 3,200, forty-five"), [210, 1500000, 3200, 45])
        self.assertEqual(check_minutes.measured("$40 for 3 new vans"), [(40, {"dollar"}), (3, {"new", "van"})])


if __name__ == "__main__":
    unittest.main()
