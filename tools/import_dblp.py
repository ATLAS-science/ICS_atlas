"""Write the programme files of the ICS atlas from dblp.

ICS, the ACM International Conference on Supercomputing, has met every year since 1987 (Athens).

The papers are not copied by hand: they come from dblp, which lists every paper with its authors and
gives every author a *dblp person id* ("pid"). Two people with the same name have different pids
(dblp prints them "Gang Li 0015", "Gang Li 0001"), so the pid tells people apart better than the name.

Input file (made once from the dblp XML dump https://dblp.org/xml/; it is not kept in this repository):
  dblp tsv   one line per dblp record, TAB-separated: year, dblp key, dblp type, title, authors, pages,
             doi, crossref (the dblp key of the book). Authors are "Name#pid" joined by ";".
             Records of the books conf/ics/ (https://dblp.org/db/conf/ics/).
The conference itself is in the books conf/ics/<year>. Left out: the books of the workshops held with the
conference (conf/ics/2012futurehpc, conf/ics/2012ross ..., conf/ics/2026w), which have their own organizers and
programme committees, and the 25th Anniversary Volume of 2014 (conf/ics/25a): 32 short texts in which authors
look back at their old ICS papers. They were not presented at a meeting of the conference.

Run:  python3 tools/import_dblp.py --dblp dblp-ics-all.tsv
It writes data/programs/ics<year>.txt and the dblp ids of all people at the end of data/people.yaml
(after the line "# dblp ids, written by tools/import_dblp.py").

How a person is written in a programme file: "Gang Li {Gang Li Dblpgcxccffyfb}".
The page shows the name as dblp prints it, without the number ("Gang Li").
The part in braces is the person's id: the name plus the dblp pid written in letters
(digits 0-9 -> a-j, "/" -> x, "-" -> y). So every dblp person is exactly one circle.

Kinds: SECTIONS says what the pages of a book are, read from the tables of contents: keynotes and invited
talks, and posters (written under "@session Posters" and counted as posters). Everything else is a paper.
"""
import argparse
import collections
import html
import pathlib
import re

from atlas_lib import DATA, PROGRAMS, config, name_key, title_key

MARK = "# dblp ids, written by tools/import_dblp.py (do not edit by hand below this line)"
CONF = config()["id"]
SUFFIX = re.compile(r"\s+\d{4}$")          # dblp homonym number: "Gang Li 0015"
BOOK = re.compile(r"^conf/ics/((?:19|20)\d{2})()$")
# book -> (first page from, to, kind): kind = keynote, invited, talk, poster, paper or out (a workshop)
SECTIONS = {
    "1988": [(525, 526, "invited")],
    "1995": [(237, 239, "invited")],
    "2002": [(1, 1, "keynote"), (96, 96, "keynote"), (209, 209, "keynote")],
    "2003": [(1, 1, "keynote"), (75, 75, "keynote")],
    "2006": [(1, 1, "keynote"), (156, 156, "keynote")],
    "2007": [(1, 2, "keynote")],
    "2008": [(1, 3, "keynote")],
    "2009": [(1, 3, "keynote"), (489, 524, "poster")],
    "2010": [(1, 3, "keynote")],
    "2011": [(1, 1, "keynote"), (151, 151, "keynote"), (213, 213, "keynote"), (369, 382, "poster")],
    "2012": [(1, 2, "keynote"), (245, 246, "keynote")],
    "2013": [(1, 2, "keynote"), (127, 128, "keynote"), (335, 336, "keynote"), (455, 496, "poster")],
    "2014": [(1, 1, "keynote"), (123, 123, "keynote"), (165, 180, "poster"), (261, 262, "keynote")],
    "2015": [(1, 1, "keynote"), (131, 131, "keynote"), (283, 283, "keynote")],
    "2020": [(14, 14, "keynote"), (32, 32, "keynote")],
    "2026": [(1, 3, "keynote")],
}
FRONT = re.compile(r"^(foreword|preface|front matter|message from|welcome|in memoriam|organi[sz]ing committee|"
                   r"program(me)? committee|author index|copyright|title page|table of contents)", re.I)


def code(pid):
    out = []
    for c in pid.lower():
        if c.isdigit():
            out.append("abcdefghij"[int(c)])
        elif c.isalpha():
            out.append(c)
        elif c == "/":
            out.append("x")
        else:
            out.append("y")
    return "Dblp" + "".join(out)


def clean_title(t):
    t = html.unescape(t).strip().replace("|", "/")
    t = re.sub(r"<[^>]+>", "", t)
    if "$" in t:             # "$\\mathrm{C}^{2} \\text{FL}$" -> "C²FL"
        t = t.replace("^{2}", "²")
        t = re.sub(r"\\(?:mathrm|text)|[${}]|(?<=²) ", "", t)
    t = re.sub(r"\s+", " ", t)
    if t.endswith(".") and not t.endswith(".."):
        t = t[:-1]
    if t and t[:1] in "@#":
        t = "\u200b" + t     # a title may not start like a command or a comment
    return t


def pages_of(pages):
    """(first page, number of pages); pages may be "12-15", "127-" or "3"; for ACM article numbers
    ("49:1-49:5") the first "page" is the article number (49)."""
    p = (pages or "").strip()
    m = re.match(r"(\d+):(\d+)\s*-\s*\d+:(\d+)$", p)
    if m:
        return int(m.group(1)), int(m.group(3)) - int(m.group(2)) + 1
    m = re.match(r"(?:\d+:)?(\d+)\s*-\s*(?:\d+:)?(\d+)$", p)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return a, (b - a + 1 if b >= a else 99)
    m = re.match(r"(?:\d+:)?(\d+)", p)
    return (int(m.group(1)), 1 if re.fullmatch(r"\d+", p) else 99) if m else (10 ** 6, 99)


def read_tsv(path):
    return [l.split("\t") for l in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def kind_of(title, pages, book):
    first = pages_of(pages)[0]
    for lo, hi, kind in SECTIONS.get(book, []):
        if lo <= first <= hi:
            return kind
    return "paper"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dblp", required=True)
    args = ap.parse_args()
    lines = []
    for f in read_tsv(args.dblp):
        f = f + [""] * (8 - len(f))
        m = BOOK.match(f[7])
        if not m:
            continue
        if kind_of(clean_title(f[3]), f[5], m.group(1) + m.group(2)) == "out":
            continue
        lines.append(f)
    # one id per dblp person, even when papers print the name in two ways: the most used spelling
    spellings = collections.defaultdict(collections.Counter)
    for f in lines:
        for a in html.unescape(f[4]).split(";"):
            if a:
                name, _, pid = a.rpartition("#")
                if pid:
                    spellings[pid][SUFFIX.sub("", name).strip()] += 1
    main_name = {pid: sorted(c.items(), key=lambda x: (-x[1], x[0]))[0][0] for pid, c in spellings.items()}
    pid_of = {}

    def person(a):
        name, _, pid = a.rpartition("#")
        shown = SUFFIX.sub("", name).strip()
        if not pid:
            return shown
        full = f"{main_name[pid]} {code(pid)}"
        pid_of[name_key(full)] = pid
        return f"{shown} {{{full}}}"

    by_year = collections.defaultdict(list)
    for f in lines:
        by_year[int(BOOK.match(f[7]).group(1))].append(f)
    for year in sorted(by_year):
        recs = by_year[year]
        books = sorted({f[7] for f in recs})
        name = f"ICS {year}"
        head = [f"# {name}",
                "# source: https://dblp.org/ (" + ", ".join(books) + ")",
                "#   (dblp XML dump https://dblp.org/xml/ of 2026-12-03, read 2026-12-21)",
                "# checked 2026-12-21 against OpenAlex (the records of the proceedings): dblp lists every paper",
                "# All papers of the proceedings, in the order of their first pages."]
        if any(k == "out" for b in books for *_, k in SECTIONS.get(b.split("/")[-1], [])):
            head.append("# The book also holds the workshops held with the conference; they are left out here.")
        head.append("# GAP: no sessions or session chairs (the proceedings list the papers only).")
        body, left, seen, posters = [], [], set(), []
        for f in sorted(recs, key=lambda f: (f[7].endswith("c"), pages_of(f[5])[0], f[1])):
            key, typ, title, authors, pages = f[1], f[2], f[3], f[4], f[5]
            title = clean_title(title)
            if typ == "Editorship":
                continue
            people = [person(a) for a in html.unescape(authors).split(";") if a]
            if FRONT.search(title):
                left.append(f"# front matter, not a paper: {title}")
                continue
            if not people:
                left.append(f"# no authors, left out: {title}")
                continue
            tk = title_key(title)
            if tk in seen:
                left.append(f"# listed twice, kept once: {title}")
                continue
            seen.add(tk)
            kind = kind_of(title, pages, f[7].split("/")[-1])
            line = f"{'' if kind in ('paper', 'poster') else '@' + kind + ' '}{title} | {'; '.join(people)}"
            (posters if kind == "poster" else body).append(line)
        if posters:
            body += ["@session Posters |"] + posters
        (PROGRAMS / f"{CONF}{year}.txt").write_text("\n".join(head + left + body) + "\n", encoding="utf-8")
        print(f"{CONF}{year}.txt: {len(body) - (1 if posters else 0)} items ({len(posters)} posters), {len(left)} left out")
    # dblp ids of every person in every programme file
    path = DATA / "people.yaml"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    head = text.split(MARK)[0].rstrip() + "\n\n"
    old = {}
    for m in re.finditer(r"- \{id: (name:[a-z0-9-]+), dblp: \"([^\"]+)\"\}", text.split(MARK)[1] if MARK in text else ""):
        old[m.group(1)] = m.group(2)
    old.update(pid_of)
    used = set()
    for p in PROGRAMS.glob(f"{CONF}*.txt"):
        for m in re.finditer(r"\{([^}]+)\}", p.read_text(encoding="utf-8")):
            used.add(name_key(m.group(1)))
    body = [f"  - {{id: {k}, dblp: \"{old[k]}\"}}" for k in sorted(used) if k in old]
    if "info:" not in head:
        head += "info:\n"
    path.write_text(head + MARK + "\n" + "\n".join(body) + "\n", encoding="utf-8")
    print(f"people.yaml: {len(body)} dblp ids")


if __name__ == "__main__":
    main()
