"""Check meeting minutes against the transcript they came from (standard library only).

Usage: python check_minutes.py transcript.txt minutes.md [--facts facts.json] [--speaker You]

Finds numbers the transcript does not contain, action items without an owner, due date or real quote,
owners and due dates that do not fit the quoted line, and statements by our side that conflict with approved facts.
Two findings are hints from word rules: a number that stands with another number's unit (SWAP), and a decision that the
transcript states the other way round (REVERSED). It cannot judge meaning; a person still reviews the minutes.
Exit code: 0 clean, 1 findings, 2 bad input.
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

CURRENCY = {"$": "dollar", "€": "euro", "£": "pound", "¥": "yuan"}
# Words that carry no topic, so two sentences that share only these are not about the same thing.
PLAIN = set("""a an the this that these those it its we our us you your they their them he she his her i my me to of in on at by for from
with and or but so as is are was were be been being has have had do does did will would can could shall should may might must just also
then now only about into over under than more less very all any some both each per there here what which who when where how why if not no
yes ok okay well please thanks thank today meeting team side everyone decided decide decision one plan to go get let lets""".split())

# Decisions: which way each word points. The idea of a trigger, its reach and the words that end it follows ConText.
FOR = r"sa(?:y|ys|id) yes|agree(?:d|s)?|approve[ds]?|accept(?:ed|s)?|confirm(?:ed|s)?|sign(?:ed|s)? off|go(?:ing|es)? ahead|went ahead|going with|go with|went with|" \
      r"proceed(?:ed|s)?|cho(?:ose|oses|se|sen)|adopt(?:ed|s)?|renew(?:ed|s)?|keep(?:ing|s)?|kept|in favou?r|happy with|move forward|moving forward"
AGAINST = r"declin(?:e|ed|es|ing)|reject(?:ed|s)?|refuse[ds]?|turn(?:ed|ing)? down|cancel(?:s|led|ed|ling)?|drop(?:ped|ping|s)?|rul(?:e|ed|ing) out|" \
          r"oppose[ds]?|against|scrap(?:ped|ping)?|abandon(?:ed)?|pull(?:ed|ing)? out|withdr[ae]wn?|withdrew|disagree[ds]?|postpon(?:e|ed|ing)|say no|said no"
DECISION = re.compile(rf"\b(?:(?P<yes>{FOR})|(?P<no>{AGAINST}))\b")
NOT = re.compile(r"\b(?:not(?! only)|never|cannot|no longer|(?!can't (?:believe|wait|help))\w+n't|nobody|no one|without|unable)\b")
OPEN = re.compile(r"\b(?:if|whether|unless|until|might|maybe|perhaps|could|would|may|should|before we|consider\w*|discuss\w*|ask\w*|wait\w*)\b|\?")
CLAUSE = re.compile(r"(?<=[.?!;])\s+|\n+|,?\s+\b(?:but|however|although|though|while|whereas|and)\b\s+|,\s+")


def stem(word):
    return re.sub(r"(?<=\w{3})(?:ies|es|s|ing|ed|e|y)$", "", word)


def decisions(text):
    """(topic words, True for and False against, clause) for each settled decision; questions and conditions are left out."""
    out, recent = [], [set(), set(), set()]
    for clause in CLAUSE.split(re.sub(r"[^\S\n]+", " ", text)):
        low = re.sub(r"\bMay\b", "month", clause).lower().replace("\u2019", "'")
        words = {stem(w) for w in re.findall(r"[a-z]{3,}", DECISION.sub(" ", NOT.sub(" ", low))) if w not in PLAIN}
        verbs = list(DECISION.finditer(low))
        echo = not words and all(v["yes"] and v["yes"].startswith(("agree", "confirm")) for v in verbs)  # "Yes, agreed." may support a no
        if verbs and not echo and not OPEN.search(low):
            # "agreed not to renew" and "declined to renew" are against, "refused to cancel" is for.
            turns = sum(bool(v["no"]) for v in verbs) + len(NOT.findall(low[:verbs[-1].start()]))
            out.append((words or set().union(*recent), turns % 2 == 0, clause.strip()))
        recent = [*recent[1:], words]  # "No, we decline it." is about what was said just before
    return out


def numbers(text):
    """Numbers in digits or English words, as floats: "two and a half thousand" style is not supported."""
    return [n for n, _ in measured(text)]


def measured(text):
    """Every number with the words it counts: "$40 for 3 new vans" gives (40, {"dollar"}) and (3, {"new", "van"})."""
    out, total, current, seen, start = [], 0, 0, False, 0
    tokens = re.findall(r"\d[\d,]*(?:\.\d+)?|[a-z]+|[^\sa-z\d]", text.lower().replace("-", " "))

    def flush(end):
        nonlocal total, current, seen
        if seen:
            units = {CURRENCY[t] for t in tokens[max(start - 1, 0):start] if t in CURRENCY}
            for t in tokens[end:end + 2]:
                if t in CURRENCY or t == "%":
                    units.add(CURRENCY.get(t, "percent"))
                elif len(t) < 3 or not t.isalpha() or t in PLAIN or t in UNITS or t in TENS:
                    break
                else:
                    units.add(stem(t))
            out.append((float(total + current), units))
        total, current, seen = 0, 0, False
    prev_digit = False
    for i, t in enumerate(tokens):
        if t[0].isdigit():
            flush(i)
            start = i
            current, seen, prev_digit = float(t.replace(",", "")), True, True
            continue
        if t in UNITS or t in TENS:
            if prev_digit:
                flush(i)
            start = start if seen else i
            current, seen = current + UNITS.get(t, TENS.get(t, 0)), True
        elif t in SCALE and seen and (len(t) > 2 or prev_digit):
            if SCALE[t] == 100:
                current *= 100
            else:
                total, current = total + current * SCALE[t], 0
        elif t == "and" and seen and not prev_digit and i + 1 < len(tokens) and (tokens[i + 1] in UNITS or tokens[i + 1] in TENS):
            continue
        else:
            flush(i)
        prev_digit = False
    flush(len(tokens))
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
    heard = [(n, u) for n, u in measured(transcript) if u]
    for n, units in measured(body):
        own = set().union(*(u for m, u in heard if m == n))
        other = sorted({m for m, u in heard if u & units and m != n})
        if own and other and not own & units:
            out.append(("swap", f"{n:g} {' '.join(sorted(units))}: the transcript has {', '.join(f'{m:g}' for m in other)} there, "
                                f"and {n:g} with {' '.join(sorted(own))}"))
    prose = "\n".join(ln for ln in minutes.splitlines() if not ln.lstrip().startswith(("|", "#")))
    talk = decisions(re.sub(r"(?m)^\s*(?:\[[^\]]*\]\s*)?[^:\n]{1,40}:\s*", "", transcript))
    for topic, way, clause in decisions(prose):
        same = [(len(topic & t), w, c) for t, w, c in talk if 2 * len(topic & t) > min(len(topic), len(t))]
        most = max((x[0] for x in same), default=0)
        best = [x for x in same if x[0] == most]
        if best and best[-1][1] != way:
            out.append(("reversed", f"{clause!r}, but the transcript says {best[-1][2]!r}"))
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
