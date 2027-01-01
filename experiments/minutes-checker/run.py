"""Plant one known error in each of many synthetic meeting minutes and count how many the checker finds.

  python experiments/minutes-checker/run.py        prints the tables in README.md; same seed, same result
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from check_minutes import check  # noqa: E402

NAMES = ["Ana Ruiz", "Ben Okoro", "Chen Li", "Dana Reyes", "Eli Novak"]
ITEMS = ["pilot plan", "price sheet", "booking export", "security summary", "training outline"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def meeting(rng):
    a, b = rng.sample(NAMES, 2)
    item, other = rng.sample(ITEMS, 2)
    d1, d2 = rng.sample(DAYS, 2)
    users, weeks, price = rng.sample(range(21, 99), 1)[0], rng.randint(3, 12), rng.randrange(110, 990, 10)
    m = dict(a=a, b=b, item=item, other=other, d1=d1, d2=d2, users=users, weeks=weeks, price=price)
    talk = (f"{a}: We have {users} users and we want to start soon.\nYou: The pilot runs for {weeks} weeks and costs {price} dollars a month.\n"
            f"{a}: We agree to the pilot.\nYou: I will send the {item} by {d1}.\n{b}: I will share the {other} by {d2}.")
    return m, talk


def minutes(m, **change):
    v = {**m, "verdict": "agreed to", "owner": m["b"], "quote": f"I will share the {m['other']} by {m['d2']}", "due": m["d2"], **change}
    return (f"# Minutes\n\n{v['a']} has {v['users']} users and {v['verdict']} a pilot of {v['weeks']} weeks at {v['price']} dollars a month.\n\n"
            f"| Action | Owner | Due | Evidence |\n|---|---|---|---|\n| Send the {v['item']} | Us | {v['d1']} | I will send the {v['item']} by {v['d1']} |\n"
            f"| Share the {v['other']} | {v['owner']} | {v['due']} | {v['quote']} |\n")


ERRORS = {
    "No error (false alarms)": lambda m, r: {},
    "Wrong number, never said": lambda m, r: {"price": m["price"] + r.choice([1, 5, 1000])},
    "Two real numbers swapped": lambda m, r: {"users": m["weeks"], "weeks": m["users"]},
    "Invented quote": lambda m, r: {"quote": f"We will definitely deliver the {m['other']}"},
    "Owner missing": lambda m, r: {"owner": ""},
    "Wrong owner": lambda m, r: {"owner": m["a"]},
    "Wrong due date": lambda m, r: {"due": next(d for d in DAYS if d != m["d2"])},
    "Decision reversed": lambda m, r: {"verdict": "declined"},
}


def run(n=200, seed=1):
    rng, out = random.Random(seed), {}
    for name, plant in ERRORS.items():
        hits = 0
        for _ in range(n):
            m, talk = meeting(rng)
            hits += bool(check(talk, minutes(m, **plant(m, rng))))
        out[name] = hits
    return n, out


def varied(name="cases.json"):
    """Short meetings in different words, each with correct minutes and, for two kinds, minutes with the error.

    Returns {kind: [cases, errors found, false alarms on the correct minutes]}, counting only the findings of that kind."""
    out = {}
    for case in json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8")):
        def hints(text):
            return {kind for kind, _ in check(case["talk"], f"# Minutes\n\n{text}\n")} & {"swap", "reversed"}
        row = out.setdefault(case["kind"], [0, 0, 0])
        row[0] += 1
        row[1] += bool(case["wrong"]) and {"swapped": "swap"}.get(case["kind"], case["kind"]) in hints(case["wrong"])
        row[2] += bool(hints(case["right"]))
    return out


if __name__ == "__main__":
    n, out = run()
    print(f"| Planted error | Found out of {n} |\n|---|---:|")
    for k, v in out.items():
        print(f"| {k} | {v} |")
    for name in ("cases.json", "blind.json"):
        print(f"\n| {name} | Cases | Errors found | False alarms |\n|---|---:|---:|---:|")
        for k, (cases, hits, alarms) in varied(name).items():
            print(f"| {k} | {cases} | {hits if k != 'clean' else '-'} | {alarms} |")
