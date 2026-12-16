"""Check meeting minutes against the transcript they came from (standard library only).

Usage: python check_minutes.py transcript.txt minutes.md [--facts facts.json] [--speaker You]

Finds numbers the transcript does not contain, action items without an owner, due date or real quote,
owners and due dates that do not fit the quoted line, and statements by our side that conflict with approved facts. It cannot judge meaning; a person still
reviews the minutes. Exit code: 0 clean, 1 findings, 2 bad input.
"""
import argparse
import json
import re
import sys
from pathlib import Path

UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                    "fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SCALE = {"hundred": 100, "thousand": 1000, "k": 1000, "million": 10 ** 6, "m": 10 ** 6, "billion": 10 ** 9, "bn": 10 ** 9}


def numbers(text):
    """Numbers in digits or English words, as floats: "two and a half thousand" style is not supported."""
    out, total, current, seen = [], 0, 0, False
    tokens = re.findall(r"\d[\d,]*(?:\.\d+)?|[a-z]+|[^\sa-z\d]", text.lower().replace("-", " "))

    def flush():
        nonlocal total, current, seen
        if seen:
            out.append(float(total + current))
        total, current, seen = 0, 0, False
    prev_digit = False
    for i, t in enumerate(tokens):
        if t[0].isdigit():
            flush()
            current, seen, prev_digit = float(t.replace(",", "")), True, True
            continue
        if t in UNITS or t in TENS:
            if prev_digit:
                flush()
            current, seen = current + UNITS.get(t, TENS.get(t, 0)), True
        elif t in SCALE and seen and (len(t) > 2 or prev_digit):
            if SCALE[t] == 100:
                current *= 100
            else:
                total, current = total + current * SCALE[t], 0
        elif t == "and" and seen and not prev_digit and i + 1 < len(tokens) and (tokens[i + 1] in UNITS or tokens[i + 1] in TENS):
            continue
        else:
            flush()
        prev_digit = False
    flush()
    return out


def norm(text):
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


def actions(minutes):
    """Rows of the first table whose header has Action, Owner, Due and Evidence."""
    rows, head = [], None
    for line in minutes.splitlines():
        if not line.strip().startswith("|"):
            if head:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if head is None:
            if {"action", "owner", "due", "evidence"} <= set(low):
                head = low
        elif not all(re.fullmatch(r":?-+:?", c) for c in cells):
            rows.append(dict(zip(head, cells)))
    return head is not None, rows


def check(transcript, minutes, facts=(), speaker="You"):
    out = []
    spoken = set(numbers(transcript))
    # Dates, headings, list markers and table rules are layout, not claims.
    body = "\n".join(re.sub(r"^\s*(?:\d+[.)]|[-*])\s+", "", ln) for ln in minutes.splitlines()
                     if not ln.startswith("#") and not re.match(r"(?i)^\s*(date|time)\s*:", ln))
    body = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "", body)
    for n in sorted(set(numbers(body)) - spoken):
        out.append(("number", f"{n:g} is in the minutes but not in the transcript"))
    found, rows = actions(minutes)
    if not found:
        out.append(("actions", "no action table with Action, Owner, Due and Evidence columns"))
    said = norm(transcript)
    spoken_lines = [(m.group(1).strip(), m.group(2)) for ln in transcript.splitlines()
                    if (m := re.match(r"\s*(?:\[[^\]]*\]\s*)?([^:]{1,40}):\s*(.*)", ln))]
    for r in rows:
        name = r.get("action", "?")
        for field in ("owner", "due"):
            if not r.get(field):
                out.append(("actions", f"{name!r} has no {field}; write 'not stated' if nobody said"))
        quote = norm(r.get("evidence", ""))
        if not quote or quote not in said:
            out.append(("evidence", f"the quote for {name!r} is not in the transcript"))
            continue
        who, line = next(((w, ln) for w, ln in spoken_lines if quote in norm(ln)), ("", ""))
        owner, due = r.get("owner", ""), norm(r.get("due", ""))
        if due and due != "not stated" and not re.fullmatch(r"\d{4} \d\d \d\d", due) and due not in norm(line):
            out.append(("due", f"{name!r} is due {r['due']!r}, but the quoted line does not say so"))
        first_person = re.match(r"(i|we) (will|ll|can)\b", quote)
        ours_too = who.lower() == speaker.lower() and norm(owner) in {"us", "we", "our side", norm(speaker)}
        named = not re.match(r"(?i)(them|speaker|unknown|participant)\b", who)  # generic labels name nobody
        if owner and who and named and first_person and not ours_too and not set(norm(owner).split()) & set(norm(who).split()):
            out.append(("owner", f"{name!r} is given to {owner}, but {who} said the quoted line"))
    ours = [ln.split(":", 1)[1] for ln in transcript.splitlines() if re.match(rf"(?i)\s*(?:\[[^\]]*\]\s*)?{re.escape(speaker)}\s*:", ln)]
    for f in facts:
        for line in ours:
            for s in re.split(r"(?<=[.?!])\s+", line):
                if all(k.lower() in s.lower() for k in f["keywords"]):
                    bad = [n for n in numbers(s) if n not in [float(v) for v in f["allowed"]]]
                    if bad:
                        out.append(("conflict", f"{f['topic']}: we said {', '.join(f'{b:g}' for b in bad)}; "
                                                f"approved: {', '.join(f'{float(v):g}' for v in f['allowed'])}"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript")
    ap.add_argument("minutes")
    ap.add_argument("--facts")
    ap.add_argument("--speaker", default="You")
    a = ap.parse_args(argv)
    try:
        transcript, minutes = (Path(p).read_text(encoding="utf-8-sig") for p in (a.transcript, a.minutes))
        facts = json.loads(Path(a.facts).read_text(encoding="utf-8-sig")) if a.facts else []
        if not transcript.strip():
            raise ValueError("the transcript is empty")
        found = check(transcript, minutes, facts, a.speaker)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"Could not check the minutes: {e}", file=sys.stderr)
        return 2
    for kind, text in found:
        print(f"{kind.upper():9} {text}")
    print(f"{len(found)} finding(s)." if found else "Clean: every number and quote was found in the transcript.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
