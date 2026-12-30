"""The people of the club: who held which post, and when.

association-documents/people.csv is a sheet (Excel, Numbers), one line per post held, so several lines per person:

    name;post;from;to;source

    from, to   semesters: Autumn 2025, Spring 2026.  `to` stays empty while the post is held; a founding is one semester.
    source     what proves the line (the minutes, the home page of a date); it is not shown.

No line is ever deleted: a post that ends gets its `to`, and the next holder a line of their own, anywhere in the sheet.
people.html lists everybody (listed).

The committee of the home page is written in templates/index.html: a test compares it with the lines that have no `to`.
README.md, "The committee changes", tells the club what to do.

    python3 -m bank.people          checks the sheet and prints the list
"""
import csv
import datetime
import io
import os
import re
import sys
import unicodedata

from . import paths

FIELDS = ["name", "post", "from", "to", "source"]
FIRST = "Spring 2025"      # the club's first semester
SEMESTER_RE = re.compile(r"(Spring|Autumn) (\d{4})", re.I)


def semester(text):
    """"Autumn 2025" as a number that grows by one each semester; None if it is not a semester."""
    m = SEMESTER_RE.fullmatch(text)
    return 2 * int(m[2]) + (m[1].lower() == "autumn") if m else None


def semester_name(n):
    return f"{'Autumn' if n % 2 else 'Spring'} {n // 2}"


def semester_of(day):
    """The semester of a date: autumn from September, spring from the middle of February."""
    if day.month >= 9:
        return 2 * day.year + 1
    return 2 * day.year if (day.month, day.day) >= (2, 15) else 2 * day.year - 1


def _plain(text):
    """`text` without capitals and accents: two spellings of one name are equal in it."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).casefold()


def _cells(raw, name):
    """The lines of the file as lists of cells: whatever Excel or Numbers saved, with the computer's region or system."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(f"{name} is not UTF-8, its accents would be lost: in Excel, save it as \"CSV UTF-8\"") from None
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    header = text.partition("\n")[0]
    separator = ";" if ";" in header else ","
    if separator == ";" and header.endswith(","):
        # A sheet saved in the wrong locale adds empty columns to the header
        # too. In an ordinary semicolon sheet final commas belong to the source.
        text = "\n".join(line.rstrip(",") for line in text.split("\n"))
    reader = csv.reader(io.StringIO(text), delimiter=separator, strict=True)
    lines = []
    try:
        for cells in reader:
            lines.append(cells)
    except csv.Error as exc:
        detail = "a quotation mark is opened and never closed" if str(exc) == "unexpected end of data" else str(exc)
        raise ValueError(f"{name}, line {len(lines) + 1}: {detail}") from exc
    return lines


def load(path=paths.PEOPLE_FILE, today=None):
    """The lines of the sheet as dicts, or ValueError with every fault found."""
    name = os.path.basename(path)
    with open(path, "rb") as f:
        lines = _cells(f.read(), name)
    if not lines or [c.strip().lower() for c in lines[0][:len(FIELDS)]] != FIELDS:
        raise ValueError(f"{name}: the first line must be {';'.join(FIELDS)}")
    first, soon = semester(FIRST), semester_of(today or datetime.date.today()) + 1
    rows, errors, held, spelling = [], [], {}, {}
    for n, cells in enumerate(lines[1:], 2):
        cells = [" ".join(c.split()) for c in cells] + [""] * len(FIELDS)
        if not any(cells):
            continue
        r = dict(zip(FIELDS, cells))
        faults = [f"no {k}" for k in ("name", "post") if not r[k]]
        for k in ("name", "post"):
            known = spelling.setdefault(_plain(r[k]), r[k])
            if known != r[k]:
                faults.append(f"\"{r[k]}\" is written \"{known}\" elsewhere")
        for k, example in (("from", "Autumn 2025"), ("to", "Spring 2026 (empty while the post is held)")):
            s = semester(r[k])
            if s is None and (r[k] or k == "from"):
                faults.append(f"{k}: \"{r[k]}\" is not a semester, e.g. {example}")
            elif s is not None and not first <= s <= soon:
                faults.append(f"{k}: {r[k]} is {'before the club began' if s < first else 'in the future'}")
            elif s is not None:
                r[k] = semester_name(s)
        start, end = semester(r["from"]), semester(r["to"])
        if not faults and end and end < start:
            faults.append(f"ends ({r['to']}) before it starts ({r['from']})")
        if not faults:
            for m, a, b in held.setdefault((r["name"], r["post"]), []):
                if start <= (b or soon) and a <= (end or soon):
                    faults.append(f"{r['name']} is {r['post']} already on line {m}: one line is enough for as long as the post is held")
            held[r["name"], r["post"]].append((n, start, end))
        errors += [f"{name}, line {n}: {fault}" for fault in faults]
        rows.append(r)
    if errors:
        raise ValueError("\n".join(errors))
    return rows


def period(start, end):
    """"Autumn 2025 – Spring 2026"; "Autumn 2025" for that semester alone; "Autumn 2025 –" while the post is held."""
    return start if start == end else f"{start} – {end}".rstrip()


def listed(rows):
    """What people.html shows: [{name, held: [{posts, when, now}]}], the first to come at the bottom, and for each person the
    earliest post first.  Posts held over the same semesters share a line."""
    people = {}
    for r in sorted(rows, key=lambda r: semester(r["from"])):          # the sheet's order within a semester
        people.setdefault(r["name"], {}).setdefault((r["from"], r["to"]), []).append(r["post"])
    return [{"name": name, "held": [{"posts": posts, "when": period(*span), "now": not span[1]} for span, posts in held.items()]}
            for name, held in reversed(people.items())]


def main():
    try:
        people = listed(load())
    except (OSError, ValueError) as err:
        print(err, file=sys.stderr)
        return 1
    for p in people:
        print(p["name"])
        for h in p["held"]:
            print(f"    {', '.join(h['posts'])}, {h['when']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
