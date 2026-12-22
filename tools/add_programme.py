"""Add what the conference programmes show to the programme files (the same tool as in the FPL, SAC, VLSI-SoC and HPDC atlases).

dblp lists the papers of the proceedings only. The programme of the conference also shows the sessions
and their chairs, keynotes, invited talks, tutorials, panels and special sessions. They are read once
from the programme of each year (the conference web site, its copy on https://web.archive.org/, or the
printed programme) and saved as data/programme/ics<year>.json. This tool adds them to
data/programs/ics<year>.txt, which tools/import_dblp.py has written just before.

data/programme/ics<year>.json:
    {"year": 2011, "source": "<address of the programme>", "read": "<date>", "note": "...",
     "sessions": [{"title": "...", "chairs": ["Name {Main Name Dblp...}", ...],
                   "items": [{"kind": "paper|poster|keynote|invited|talk|panel", "title": "...",
                              "authors": ["Name {Main Name Dblp...}", "Name [organizer]", ...]}]}],
     "dblp": {"Dblp...": "<dblp person id>", ...}}
A name in braces is joined to a dblp person: an ICS author of the same or a nearby year with this
name (or the same surname and first initial), else the only person with this name in another
conference atlas, else the only dblp person with this full name. A name without braces is shown as
printed. For a paper or poster, "title" is the line of the programme (it may hold the authors too).

How a file is written:
- every paper of the proceedings that the programme names is moved into its session (the programme
  line starts with, or nearly equals, the title of the proceedings); the line from dblp is kept;
- a paper of the programme that the proceedings do not have is left out (it was not published); a
  poster presentation that the proceedings do not have is added as a poster;
- keynotes, invited talks, tutorials (written as talks) and panels are written from the programme;
  one that the proceedings print as a paper is moved there and marked as such;
- papers of the proceedings that the programme does not name stay at the top, outside the sessions
  (the posters of the proceedings stay in their own session);
- the dblp ids of the people in braces are added to data/people.yaml.

Run:  python3 tools/import_dblp.py ... && python3 tools/add_programme.py
"""
import difflib
import json
import re

from atlas_lib import DATA, PROGRAMS, name_key, title_key

KIND = {"paper": "", "poster": "", "keynote": "@keynote ", "invited": "@invited ", "talk": "@talk ",
        "panel": "@panel "}
MARK = "# dblp ids, written by tools/import_dblp.py (do not edit by hand below this line)"


def is_paper_line(line):
    return not line.startswith("@") or line.startswith(("@keynote ", "@invited ", "@talk ", "@panel "))


def title_of(line):
    t = line.split(" | ")[0]
    return title_key(t.split(" ", 1)[1] if t.startswith("@") else t)


def matches(prog, proc):
    """the programme line names the paper of the proceedings"""
    if len(proc) < 12:
        return prog == proc
    if prog.startswith(proc) or (len(proc) > 30 and proc in prog):
        return True
    head = prog[:len(proc) + 3]
    return difflib.SequenceMatcher(None, head, proc).ratio() >= 0.9


def surnames(line):
    """folded last words of the people of a programme line"""
    return {title_key(re.sub(r"\s*\{.*$", "", a).strip()).split()[-1]
            for a in line.split(" | ", 1)[-1].split(";") if title_key(re.sub(r"\s*\{.*$", "", a).strip())}


def same_paper(prog, who, proc, line):
    """retitled between programme and proceedings: a similar title and most of the same authors"""
    if difflib.SequenceMatcher(None, prog[:len(proc) + 10], proc).ratio() < 0.55:
        return False
    sn = surnames(line)
    return bool(sn) and sum(1 for x in sn if x in who) * 2 >= len(sn)


def main():
    people = DATA / "people.yaml"
    pids = {}
    for src in sorted((DATA / "programme").glob("ics*.json")):
        prog = json.loads(src.read_text(encoding="utf-8"))
        pids.update(prog.get("dblp", {}))
        path = PROGRAMS / f"ics{prog['year']}.txt"
        lines = path.read_text(encoding="utf-8").splitlines()
        head = [l for l in lines if l.startswith("#")]
        body, phd = [], []
        in_phd = False
        for l in lines:
            if not l.strip() or l.startswith("#"):
                continue
            if l.startswith("@session "):
                if not l.startswith("@session Posters |"):
                    raise SystemExit(f"{path.name} has sessions already: run tools/import_dblp.py first")
                in_phd = True
                continue
            (phd if in_phd else body).append(l)
        keys = [title_of(l) for l in body + phd]
        used, out, moved, added, dropped = set(), [], 0, 0, []
        for s in prog["sessions"]:
            out.append(f"@session {s['title'].replace('|', '/')} | {'; '.join(s['chairs'])}")
            for it in s["items"]:
                k = title_key(it["title"])
                hit = next((i for i, kk in enumerate(keys) if i not in used and kk and matches(k, kk)), None)
                if hit is None and it["kind"] in ("paper", "poster"):
                    who = set((k + " " + title_key(" ".join(re.sub(r"\{.*?\}", "", a) for a in it["authors"]))).split())
                    hit = next((i for i, kk in enumerate(keys) if i not in used and kk
                                and same_paper(k, who, kk, (body + phd)[i])), None)
                if hit is not None and it["kind"] == "talk" and not (body + phd)[hit].startswith("@"):
                    hit = None         # a tutorial with the title of a paper stays a tutorial
                if hit is not None:
                    used.add(hit)
                    line = (body + phd)[hit]
                    if it["kind"] in ("keynote", "invited", "panel") and not line.startswith("@"):
                        line = KIND[it["kind"]] + line
                    out.append(line)
                    moved += 1
                    continue
                if it["kind"] == "paper":
                    dropped.append(it["title"])
                    print("   not in proceedings:", it["title"][:110])
                    continue
                title = it["title"].replace("|", "/").strip()
                out.append(f"{KIND[it['kind']]}{title} | {'; '.join(it['authors'])}")
                added += 1
        n = len(body)
        rest = [body[i] for i in range(n) if i not in used]
        phd_rest = [phd[i - n] for i in range(n, n + len(phd)) if i not in used]
        note = [f"# programme: {prog['source']} (read {prog['read']})",
                f"#   sessions, chairs, keynotes, tutorials and panels added by tools/add_programme.py:"
                f" {moved} papers of the proceedings placed in their sessions, {added} talks only in the programme,"
                f" {len(rest) + len(phd_rest)} papers of the proceedings not named in the programme"
                f" (kept at the top), {len(dropped)} papers of the programme not in the proceedings (left out)"]
        if prog.get("note"):
            note.append(f"#   {prog['note']}")
        if moved:   # the programme gives the sessions of the papers
            head = [h for h in head if not h.startswith("# GAP: no sessions")]
        tail = (["@session Posters |"] + phd_rest) if phd_rest else []
        path.write_text("\n".join(head + note + rest + out + tail) + "\n", encoding="utf-8")
        print(f"{path.name}: {moved} placed, {added} added, {len(rest) + len(phd_rest)} not in the programme,"
              f" {len(dropped)} programme papers not in the proceedings")
    # dblp ids of the people of the programmes
    text = people.read_text(encoding="utf-8")
    have = set(re.findall(r"id: (name:[a-z0-9-]+),", text))
    new = []
    for p in sorted((DATA / "programme").glob("ics*.json")):
        for m in re.finditer(r"\{([^{}]+ (Dblp[a-z0-9]+))\}", p.read_text(encoding="utf-8")):
            k = name_key(m.group(1))
            if k not in have and m.group(2) in pids:
                have.add(k)
                new.append(f"  - {{id: {k}, dblp: \"{pids[m.group(2)]}\"}}")
    if new:
        people.write_text(text.rstrip("\n") + "\n" + "\n".join(new) + "\n", encoding="utf-8")
    print(f"people.yaml: {len(new)} dblp ids added")


if __name__ == "__main__":
    main()
