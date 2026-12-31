"""The sheet of the club's people (bank/people.py), and the committee of the home page, which must agree with it."""
import datetime
import html
import os
import re
import sys
import tempfile
import unittest

from jinja2 import Environment, FileSystemLoader

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from bank import paths  # noqa: E402
from bank import people  # noqa: E402

HEAD = "name;post;from;to;source\n"
FOUNDERS = ("Co-founder", "Founding Member of the Association")      # one semester, no post that goes on: the home page may name them, and need not
TODAY = datetime.date(2028, 11, 1)


def load(text, encoding="utf-8", today=TODAY):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "people.csv")
        with open(path, "wb") as f:
            f.write(text.encode(encoding))
        return people.load(path, today)


def committee(page, posts):
    """{(post, name)} of a home page: the posts one person holds, then the list of the teams.  `posts`: those of the
    sheet, to tell "Co-founder & President", two posts, from one post with an & in its name."""
    shown = set()
    for kind in ("officers", "team"):
        block = re.search(rf'<dl class="{kind}">(.*?)</dl>', page, re.S).group(1)
        for title, names in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", block, re.S):
            title = " ".join(html.unescape(title).split())
            shown |= {(post, " ".join(html.unescape(name).split())) for post in ([title] if title in posts else title.split(" & "))
                      for name in re.sub(r"<[^>]*>", "", names).split(",")}
    return shown


def disagreement(page, rows):
    """None, or what the president or the maintainer has to do."""
    held = {(r["post"], r["name"]) for r in rows if not r["to"] or r["post"] in FOUNDERS}
    shown = committee(page, {r["post"] for r in rows})
    lines = [f"  only in the sheet:     {post}, {name}" for post, name in sorted(h for h in held - shown if h[0] not in FOUNDERS)]
    lines += [f"  only on the home page: {post}, {name}" for post, name in sorted(shown - held)]
    return "\n".join(["", "The committee is written in two places, and they do not agree:", *lines,
                      "Correct association-documents/people.csv (its lines with an empty \"to\") or website-code/templates/index.html",
                      "(\"Executive Committee\": the posts, the figure of the teams and the list under it). README.md, \"The committee changes\"."]) if lines else None


class Sheet(unittest.TestCase):
    def test_the_list_says_what_each_person_did_and_when(self):
        rows = load(HEAD + "Zoé A;Co-founder;Spring 2025;;\nAl B;Co-founder;Spring 2025;Spring 2025;\nZoé A;Reviewer;Autumn 2026;;\nDi D;President;Autumn 2026;;\n"
                    "Zoé A;President;Autumn 2025;Spring 2026;\nZoé A;Problem Finder;Autumn 2026;;\nDi D;Treasurer;Autumn 2025;Autumn 2025;\n")
        self.assertEqual([(p["name"], [(h["posts"], h["when"], h["now"]) for h in p["held"]]) for p in people.listed(rows)], [
            ("Di D", [(["Treasurer"], "Autumn 2025", False), (["President"], "Autumn 2026 –", True)]),
            ("Al B", [(["Co-founder"], "Spring 2025", False)]),
            ("Zoé A", [(["Co-founder"], "Spring 2025 –", True), (["President"], "Autumn 2025 – Spring 2026", False), (["Reviewer", "Problem Finder"], "Autumn 2026 –", True)]),
        ], "the first to come at the bottom; the earliest post first; one line for the posts of the same semesters")

    def test_the_semester_of_a_day(self):
        for day, name in (((2026, 9, 1), "Autumn 2026"), ((2027, 2, 14), "Autumn 2026"), ((2027, 2, 15), "Spring 2027"), ((2027, 8, 31), "Spring 2027")):
            self.assertEqual(people.semester_name(people.semester_of(datetime.date(*day))), name)

    def test_what_excel_saves_is_read(self):
        want = [{"name": "Zoé A", "post": "Reviewer", "from": "Autumn 2026", "to": "", "source": "minutes, page 2"}]
        line = "Zoé A;Reviewer;Autumn 2026;;minutes, page 2"
        for how, text in (("a mark at the start, Windows line ends", "\ufeff" + (HEAD + line).replace("\n", "\r\n")), ("old Mac line ends", (HEAD + line).replace("\n", "\r")),
                          ("commas, with the computer's region", HEAD.replace(";", ",") + 'Zoé A,Reviewer,Autumn 2026,,"minutes, page 2"\n'),
                          ("opened in one column where the separator is a comma, then saved", HEAD.strip() + ",\n" + line + "\n,\n"),
                          ("an accent typed as a letter of its own, small capitals, spaces", HEAD + "Zoe\u0301  A ; Reviewer;autumn 2026;;minutes,\u00a0page 2\n;;;;\n")):
            with self.subTest(how):
                self.assertEqual(load(text), want)
        with self.assertRaisesRegex(ValueError, "CSV UTF-8"):
            load(HEAD + line, encoding="mac-roman")

    def test_quoted_sources_are_read_as_whole_csv_fields(self):
        for sep in (";", ","):
            with self.subTest(separator=sep):
                line = sep.join(["Zoé A", "Reviewer", "Autumn 2026", "", '"minutes,\r\npage 2; item ""A"""'])
                rows = load(HEAD.replace(";", sep) + line + "\r\n")
                self.assertEqual(rows[0]["source"], 'minutes, page 2; item "A"')
                for ending in ('"missing end', '"missing end\n', '"minutes"oops'):
                    with self.assertRaisesRegex(ValueError, "people.csv, line 2:"):
                        load(HEAD.replace(";", sep) + sep.join(["Al", "Chair", "Autumn 2026", "", ending]))

    def test_many_rows_keep_a_trailing_comma_in_the_source(self):
        lines = [f"Member {i};Reviewer;Spring 2026;;minutes {i}," for i in range(2000)]
        rows = load(HEAD + "\n".join(lines))
        self.assertEqual(len(rows), len(lines))
        for i, row in enumerate(rows):
            self.assertEqual(row["source"], f"minutes {i},")

    def test_every_fault_is_named_with_its_line(self):
        for line, fault in (("Al;;Autumn 2025;;", "no post"), (";Reviewer;Autumn 2025;;", "no name"), ("Al;Reviewer;Oct-25;;", "not a semester, e.g. Autumn 2025"),
                            ("Al;Reviewer;Autumn 2025;now;", "not a semester, e.g. Spring 2026"), ("Al;Reviewer;Autumn 2025;Spring 2025;", "ends .* before it starts"),
                            ("Al;Reviewer;Autumn 2062;;", "in the future"), ("Al;Reviewer;Autumn 2015;;", "before the club began"),
                            ("Al;president;Autumn 2025;;", 'is written "President" elsewhere'), ("Zoe A;Reviewer;Autumn 2025;;", 'is written "Zoé A" elsewhere'),
                            ("Zoé A;President;Autumn 2026;;", "already on line 2"), ('Al;Reviewer;Autumn 2025;;"minutes\nBo;Reviewer;Autumn 2025;;', "never closed")):
            with self.subTest(line), self.assertRaisesRegex(ValueError, f"people.csv, line 3: .*{fault}"):
                load(HEAD + "Zoé A;President;Autumn 2025;;\n" + line + "\n")
        with self.assertRaisesRegex(ValueError, "first line"):
            load("who;what\n")
        # the same post again after a pause is no fault
        self.assertEqual(len(load(HEAD + "Al;President;Autumn 2025;Autumn 2025;\nAl;President;Autumn 2026;;\n")), 2)


class TheClub(unittest.TestCase):
    def test_the_sheet_and_the_home_page_name_the_same_committee(self):
        with open(os.path.join(paths.TEMPLATES_DIR, "index.html"), encoding="utf-8") as f:
            wrong = disagreement(f.read(), people.load())
        if wrong:
            self.fail(wrong)

    def test_a_handover_must_be_written_in_both(self):
        page = '<dl class="officers"><div><dt>%s</dt>\n<dd>%s</dd></div></dl><dl class="team"><div><dt>Press &amp; Radio</dt><dd><span class="nm">Bo</span>, <span class="nm">Cy</span></dd></div></dl>'
        rest = "Bo;Press & Radio;Autumn 2025;;\nCy;Press & Radio;Autumn 2025;;\nAl;Co-founder;Spring 2025;Spring 2025;\n"
        before, after = load(HEAD + "Al;President;Autumn 2025;;\n" + rest), load(HEAD + "Al;President;Autumn 2025;Autumn 2026;\nDi;President;Spring 2027;;\n" + rest)
        self.assertIsNone(disagreement(page % ("Co-founder &amp; President", "Al"), before))
        self.assertIsNone(disagreement(page % ("President", "Di"), after), "the co-founder is on the home page only while they hold a post")
        said = disagreement(page % ("Co-founder &amp; President", "Al"), after)
        self.assertIn("only in the sheet:     President, Di", said)
        self.assertIn("only on the home page: President, Al", said)

    def test_the_page_lists_every_line_of_the_sheet(self):
        rows = people.load()
        page = Environment(loader=FileSystemLoader(paths.TEMPLATES_DIR)).get_template("people.html").render(members=people.listed(rows), url_for=lambda *a, **k: "", page="people")

        def words(part):
            return " ".join(html.unescape(re.sub(r"<[^>]*>", "", part)).split())
        said = {words(name): [words(line) for line in re.findall(r"<dd>(.*?)</dd>", rest, re.S)] for name, rest in re.findall(r"<dt>(.*?)</dt>(.*?)</div>", page, re.S)}
        self.assertEqual(set(said), {r["name"] for r in rows})
        for r in rows:
            when = " " + (r["from"] if r["from"] == r["to"] else f"{r['from']} – {r['to'] or 'today'}")
            self.assertTrue(any(line.endswith(when) and r["post"] in line.removesuffix(when).split(", ") for line in said[r["name"]]), f"{r['name']}, {r['post']},{when}: {said[r['name']]}")


if __name__ == "__main__":
    unittest.main()
