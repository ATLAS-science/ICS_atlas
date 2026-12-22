"""Write the data of the workshops held together with ICS, one small atlas per workshop.

A workshop with its own organizers and its own programme committee is a meeting of its own, so it gets a
galaxy of its own in the joint atlas (and a page of its own here). A workshop that was held only together
with this conference has no repository of its own: it lives in a folder of this repository, for example
physq/ for PhysQ, with its data in physq/data/ and its page in docs/physq/ (build: ATLAS_SUB=physq). Its
editions say `host: ics`, so in the joint atlas its galaxy lies inside the ICS galaxy.

Not made here: workshops that also met with other conferences (ROSS, WOLFHPC, HMEM, MCCSys, Arch4Health, WOCC,
QCCC, FTAC, SHDA). They have atlases of their own in other repositories.

Where the papers come from:
- dblp (the same file as for tools/import_dblp.py): the book of FutureHPC 2012 (conf/ics/2012futurehpc) and the
  book of all workshops of ICS 2026 (conf/ics/2026w), which is split by its pages (BOOKS below), read in the
  programmes of the workshops (2026-12-21);
- data/sources/workshop-papers.tsv: talks (and papers printed in no book) from the programmes of the workshops.

Run:  python3 tools/import_workshops.py --dblp dblp-ics-all.tsv
(TAB-separated: year, key, type, title, "Name#pid;...", pages, doi, book key; not kept in this repository).
It writes, for every workshop, <id>/data/atlas.yaml, workshops.yaml, programs/<id><year>.txt and the dblp
ids of its people at the end of <id>/data/people.yaml.
"""
import argparse
import collections
import html
import pathlib
import re

import yaml

from import_dblp import FRONT, SUFFIX, clean_title, code, pages_of, read_tsv

REPO = pathlib.Path(__file__).resolve().parent.parent
MARK = "# dblp ids, written by tools/import_workshops.py (do not edit by hand below this line)"
CONTACT = "ZGFuaWxhLmdvcm9kZWNreUBnbWFpbC5jb20="

# (book, first page, last page) -> (workshop id, year)
BOOKS = {
    ("conf/ics/2012futurehpc", 0, 10**9): ("futurehpc", 2012),
    ("conf/ics/2026w", 12, 23): ("rshpcbench", 2026),
    ("conf/ics/2026w", 34, 79): ("ai4hpcc", 2026),
    ("conf/ics/2026w", 109, 132): ("physq", 2026),
    ("conf/ics/2026w", 133, 159): ("nextaccel", 2026),
    ("conf/ics/2026w", 160, 179): ("ramulator", 2026),
}
# short invited texts in the workshop books: start of the title -> kind
TALKS = {}
# Editions whose papers are not found yet (known from the programmes of the conference)
LISTED = {}

S = {}


def series(wid, short, name, intro, first=None, days=None, web=None, gaps=None):
    """first = the number of the first edition here (None: numbers not printed); days = the workshop's own day."""
    S[wid] = {"short": short, "name": name, "intro": intro, "first": first or {}, "days": days or {},
              "web": web or {}, "gaps": gaps}


series("futurehpc", "FutureHPC", "Workshop on Future HPC Systems: the Challenges of Power-Constrained Performance",
       "a one-time workshop on supercomputers that must stay fast although their electric power is limited", None,
       {2012: "June 25, 2012"}, {2012: "https://dblp.org/db/conf/ics/futurehpc2012.html"},
       "the other talks of the workshop, its sessions and session chairs.")
series("sfwqhpc", "SFWQHPC", "International Workshop on Software Frameworks for Integrating Quantum and HPC Ecosystems",
       "a workshop on programs that let a quantum computer and a supercomputer work together", {2025: 1},
       {2025: "June 8, 2025"}, {2025: "https://sfwqhe.github.io/sfwqhpc/program-schedule.html"},
       "the session chairs.")
series("ai4hpcc", "AI4HPCC", "Workshop on AI for High Performance Compiler Construction",
       "a workshop on using artificial intelligence to build better compilers: programs that turn a text written by a "
       "person into fast instructions for a computer", None, {2026: "July 6, 2026"},
       {2026: "https://ai4hpcc.github.io/ai4hpcc-2026/"}, "the session chairs.")
series("physq", "PhysQ", "Workshop on Physics-Driven Approaches to Quantum Computing",
       "a workshop on quantum computers seen from the side of physics: how real devices behave and how to model them",
       {2026: 1}, {2026: "July 6, 2026"}, {2026: "https://sites.google.com/view/physq26/home"},
       "the programme of the workshop (invited talks, session chairs).")
series("nextaccel", "NextAccel", "International Workshop on Next-generation Accelerators for HPC, Data, and AI",
       "a workshop on new kinds of special chips that do one sort of work much faster than an ordinary processor",
       {2026: 1}, {2026: "July 6, 2026"}, {2026: "https://kth-scalab.github.io/events/nextaccel26"},
       "the session chairs.")
series("rshpcbench", "RS-HPCBench", "Workshop on Reproducible and Sustainable HPC Benchmarking",
       "a workshop on measuring supercomputers so that other people can repeat the measurement and get the same result",
       None, {2026: "July 6, 2026"}, {2026: "https://software.llnl.gov/benchpark/ics.html"},
       "three of the authors of the talk on continuous benchmarking, and the speakers of the panel.")
series("ramulator", "Ramulator & DRAM Bender", "Workshop and Tutorial on Ramulator and DRAM Bender",
       "a meeting on two free tools for studying computer memory: Ramulator imitates a memory in a program, DRAM Bender "
       "tests real memory chips", {2026: 3}, {2026: "July 6, 2026"},
       {2026: "https://events.safari.ethz.ch/ics26-ramulator-drambender/"},
       "the first two meetings, and the co-authors of the talks.")


def editions():
    """year -> (dates, place, web, name of the conference that year)"""
    ws = yaml.safe_load((REPO / "data" / "workshops.yaml").read_text(encoding="utf-8"))
    return {w["year"]: (w["dates"], w["place"], w["web"], f"ICS {w['year']}") for w in ws}


def which(book, first, title):
    for (b, lo, hi), target in BOOKS.items():
        if b == book and lo <= first <= hi:
            return target
    return None


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dblp", action="append", required=True)
    args = ap.parse_args()
    recs = collections.defaultdict(list)       # (workshop, year) -> [(page, kind, title, people, source)]
    seen_keys = set()
    for path in args.dblp:
        for f in read_tsv(path):
            f = f + [""] * (8 - len(f))
            if f[1] in seen_keys or f[2] == "Editorship":
                continue
            seen_keys.add(f[1])
            first = pages_of(f[5])[0]
            w = which(f[7], first, f[3])
            if w:
                t = clean_title(f[3])
                kind = next((k for s, k in TALKS.items() if t.lower().startswith(s)), "")
                recs[w].append((first, kind, t, html.unescape(f[4]).split(";"), f[7]))
    for line in (REPO / "data" / "sources" / "workshop-papers.tsv").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and not line.startswith("workshop\t"):
            wid, year, kind, title, people, pages, source = line.split("\t")
            first = int(pages.split("-")[0]) if pages else 0
            recs[wid, int(year)].append((first, "" if kind == "paper" else f"@{kind} ", title, people.split(";"),
                                         source))
    eds_of = editions()
    total = 0
    for wid, s in S.items():
        sub = REPO / wid / "data"
        (sub / "programs").mkdir(parents=True, exist_ok=True)
        for old in (sub / "programs").glob("*.txt"):
            old.unlink()
        spellings = collections.defaultdict(collections.Counter)
        for (w, y), rows in recs.items():
            if w == wid:
                for r in rows:
                    for a in r[3]:
                        name, _, pid = a.rpartition("#")
                        if pid:
                            spellings[pid][SUFFIX.sub("", name).strip()] += 1
        main_name = {p: sorted(c.items(), key=lambda x: (-x[1], x[0]))[0][0] for p, c in spellings.items()}
        pid_of = {}

        def person(a):
            name, _, pid = a.rpartition("#")
            shown = SUFFIX.sub("", name).strip()
            if not pid:
                return shown
            full = f"{main_name[pid]} {code(pid)}"
            pid_of[full] = pid
            return f"{shown} {{{full}}}"

        eds = []
        for k, year in enumerate(sorted({y for (w, y) in recs if w == wid} | LISTED.get(wid, set())), start=1):
            rows = recs.get((wid, year), [])
            dates, place, web, conf = eds_of[year]
            dates = s["days"].get(year, dates)
            num = s["first"].get(year)
            left, body = [], []
            for first, kind, t, people, _ in sorted(rows, key=lambda r: (r[0], r[2])):
                people = [person(a) for a in people if a]
                if FRONT.search(t) or not people:
                    left.append(f"# front matter or no authors, left out: {t}")
                else:
                    body.append(f"{kind}{t} | {'; '.join(people)}")
            prog = ""
            if body:
                prog = f"{wid}{year}.txt"
                books = sorted({r[4] for r in rows if r[4].startswith("conf/")})
                other = any(not r[4].startswith("conf/") for r in rows)
                head = [f"# {s['short'].split(' (')[0]} {year}" + (f" (workshop no. {num})" if num else "")
                        + f", held with {conf}"]
                if books:
                    head.append(f"# source: https://dblp.org/ ({', '.join(books)}; dblp XML dump https://dblp.org/xml/ of"
                                " 2026-12-03, read 2026-12-21)")
                if other:
                    head.append("# source: data/sources/workshop-papers.tsv (the workshop's programme, read 2026-12-21)")
                (sub / "programs" / prog).write_text("\n".join(head + left + body) + "\n", encoding="utf-8")
                total += len(body)
            web = s["web"].get(year, web)
            eds.append({"n": k, "year": year, "num": num, "dates": dates, "place": place, "web": web,
                        "program": prog, "conf": conf})
        write_meta(wid, s, eds, sub)
        write_people(sub, pid_of)
        print(f"{wid}: {sum(1 for e in eds if e['program'])} of {len(eds)} editions with papers")
    print(f"{len(S)} workshops, {total} papers and talks")


def write_meta(wid, s, eds, sub):
    short = s["short"]
    one = short.split(" (")[0]
    years = [e["year"] for e in eds]
    span = str(years[0]) if len(years) == 1 else f"{years[0]}-{years[-1]}"
    empty = [str(e["year"]) for e in eds if not e["program"]]
    gaps = s["gaps"] or "the programmes (sessions, session chairs, keynotes) of the workshops."
    if empty:
        gaps = f"the papers of {', '.join(empty)}; {gaps}"
    atlas = (
        f"# Settings of the {short} atlas. The workshop was held only together with ICS, so it has no\n"
        f"# repository of its own: it lives in the folder {wid}/ of the ICS atlas, and its page is docs/{wid}/\n"
        f"# (build: ATLAS_SUB={wid}). Made by tools/import_workshops.py.\n"
        f"id: {wid}\n"
        f"short: {yaml.safe_dump(short, default_style='\"').strip()}\n"
        f"name: {yaml.safe_dump(s['name'], default_style='\"', width=1000).strip()}\n"
        "edition_word: workshop\n"
        "repo: https://github.com/ATLAS-science/ICS_atlas\n"
        f"site: https://atlas-science.github.io/ICS_atlas/{wid}/\n"
        "intro: >-\n"
        f"  Every circle is a person who gave a paper or a talk at {one}, the {s['name']}:\n"
        f"  {s['intro']}.\n"
        f"  It was held together with ICS, the ACM International Conference on Supercomputing, in {span},\n"
        "  and has its own organizers and programme committee.\n"
        "  A line joins two people who wrote a paper together; a thicker line means more joint papers.\n"
        "  The authors have the ids of dblp, the computer science bibliography, where dblp knows them.\n"
        "# e-mail for suggestions and corrections, coded (base64) so that robots do not collect it;\n"
        "# the page shows it only when the button \"Suggestions & corrections\" is pressed\n"
        f"contact_code: {CONTACT}\n"
        "gaps: >-\n"
        f"  Not complete yet: {gaps}\n"
        "talks_note: >-\n"
        "  Keynotes and invited talks are shown with a label and counted apart from the papers; turn them off\n"
        "  with the box “talks, panels and session chairs”.\n")
    (sub / "atlas.yaml").write_text(atlas, encoding="utf-8")
    lines = [f"# All {short} workshops, held together with ICS, at the same place, in the same week.",
             "#",
             "# n        entry number here (1, 2, 3...); the workshop's own number, where known, is in the comment",
             "# year     year it took place",
             "# dates    the workshop's own day where known, else the days of the conference",
             "# place    city and country: the place of the conference that year",
             "# web      the page of the conference or of the proceedings",
             "# program  the file in data/programs/ with its papers (\"\" = not in yet)",
             "# checked  true when dates and papers were read in the proceedings or the programme",
             "# host     the conference it was held together with: always ICS (ics), so in the joint atlas",
             "#          its galaxy lies inside the ICS galaxy",
             ""]
    for e in eds:
        lines.append("- {n: %d, year: %d, dates: \"%s\", place: \"%s\", web: \"%s\", program: \"%s\", checked: %s, host: ics}"
                     % (e["n"], e["year"], e["dates"], e["place"], e["web"], e["program"],
                        str(bool(e["program"])).lower())
                     + f"   # {ordinal(e['num']) + ' ' + one + ', ' if e['num'] else ''}with {e['conf']}")
    (sub / "workshops.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_people(sub, pid_of):
    from atlas_lib import name_key
    path = sub / "people.yaml"
    text = path.read_text(encoding="utf-8") if path.exists() else (
        "# Our own checked decisions about people. Read by tools/build_atlas.py.\n"
        "# Almost every person here is a dblp person (tools/import_workshops.py writes the dblp id of every\n"
        "# author), so write here only what dblp gets wrong.\n#\n"
        "# same:      these ids are ONE person\n# different: these ids are DIFFERENT people\n"
        "# info:      extra facts for one person\n\nsame: []\ndifferent: []\ninfo:\n")
    head = text.split(MARK)[0].rstrip() + "\n"
    used = set()
    for p in (sub / "programs").glob("*.txt"):
        for m in re.finditer(r"\{([^}]+)\}", p.read_text(encoding="utf-8")):
            used.add(m.group(1))
    body = [f"  - {{id: {name_key(full)}, dblp: \"{pid}\"}}"
            for full, pid in sorted(pid_of.items(), key=lambda x: name_key(x[0])) if full in used]
    path.write_text(head + MARK + "\n" + "\n".join(body) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
