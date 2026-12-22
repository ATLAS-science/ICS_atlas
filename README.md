# ICS Authors Atlas

**Open the atlas: https://atlas-science.github.io/ICS_atlas/**

A map of the people of **ICS, the ACM International Conference on Supercomputing**: the meeting on very fast
computers, how to build them and how to write programs for them (for example, how to cut one long calculation
into pieces that a thousand processors do at the same time).

- Every circle is a person who wrote a paper at the conference.
- A line joins two people who wrote a paper together. A thicker line means more joint papers.
- People linked by a chain of co-authors (a co-author of a co-author, and so on) form a *group*.
  The colours show the largest groups.

Click a circle to see the person's papers and co-authors.
Type a name or a word of a title in the search box.

ICS began in 1987 in Athens and met every year since then: ICS 2026 in Belfast was the 40th. It is not the same
conference as SC (Supercomputing), which has [an atlas of its own](https://github.com/ATLAS-science/SC_atlas).

## What is inside

The atlas has the papers of every meeting from 1987 to 2026.
The exact numbers of the current build are in [`data/stats.json`](data/stats.json).

- **Papers**: the papers of the proceedings.
- **Posters**: the short texts of the poster sessions are counted as **posters**, apart from the papers.
- **Talks**: keynotes, invited talks, tutorials and panels are shown with a label and counted apart from the papers.
- **Workshops**: workshops with their own organizers and programme committee are not counted here; see below.
- The book for the 25th anniversary (2014) prints chosen papers of 1987-2011 again, so it is left out:
  every paper is shown once, in its own year.

## Where the data come from

- **Papers and authors**: from **dblp**, the computer science bibliography: https://dblp.org/db/conf/ics/,
  read from the dblp XML dump (https://dblp.org/xml/). `tools/import_dblp.py` turns
  this into one text file per year in [`data/programs/`](data/programs/).
- **Completeness check**: every year was compared once with OpenAlex (https://openalex.org/, all records whose DOI
  belongs to the proceedings of the year). dblp lists every paper.
- **Programmes**: sessions, session chairs, keynotes, tutorials and panels from the programme pages of each year
  (the conference sites, or their copies on https://web.archive.org/), one file per year in [`data/programme/`](data/programme/), added to the year files by `tools/add_programme.py`.
- **Dates and places**: the dblp records of the proceedings. They are in [`data/workshops.yaml`](data/workshops.yaml).

## How a person is found

dblp gives every author an id of their own and keeps people with the same name apart
("Gang Li 0001", "Gang Li 0015"). The atlas follows dblp exactly: one dblp person is one circle,
and the circle links to the person's dblp page. If dblp is wrong (one person split in two, or two
people joined), the fix is a line in [`data/people.yaml`](data/people.yaml). Even better, tell dblp,
so that every user of dblp gets the fix.

## Workshops held together with the conference

Every workshop with its own organizers and programme committee that was held only together with ICS
has a small atlas of its own, in a folder of this repository (data in `<folder>/data/`, page in
`docs/<folder>/`, built with `ATLAS_SUB=<folder> python3 tools/build_atlas.py`). The data are written by
`tools/import_workshops.py` from dblp (the workshop books, split by their pages) and from
`data/sources/workshop-papers.tsv` (the programmes on the workshop sites).
In the joint atlas of all conferences each workshop is a galaxy of its own inside the ICS galaxy.
Workshops that also met with other conferences (ROSS, WOLFHPC, HMEM, MCCSys, Arch4Health, WOCC, QCCC, FTAC)
have atlases of their own in other repositories.

| Workshop | Full name | Years | Folder |
|---|---|---|---|
| [FutureHPC](https://atlas-science.github.io/ICS_atlas/futurehpc/) | Workshop on Future HPC Systems: the Challenges of Power-Constrained Performance | 2012 | [`futurehpc/`](futurehpc/) |
| [SFWQHPC](https://atlas-science.github.io/ICS_atlas/sfwqhpc/) | International Workshop on Software Frameworks for Integrating Quantum and HPC Ecosystems | 2025 | [`sfwqhpc/`](sfwqhpc/) |
| [AI4HPCC](https://atlas-science.github.io/ICS_atlas/ai4hpcc/) | Workshop on AI for High Performance Compiler Construction | 2026 | [`ai4hpcc/`](ai4hpcc/) |
| [PhysQ](https://atlas-science.github.io/ICS_atlas/physq/) | Workshop on Physics-Driven Approaches to Quantum Computing | 2026 | [`physq/`](physq/) |
| [NextAccel](https://atlas-science.github.io/ICS_atlas/nextaccel/) | International Workshop on Next-generation Accelerators for HPC, Data, and AI | 2026 | [`nextaccel/`](nextaccel/) |
| [RS-HPCBench](https://atlas-science.github.io/ICS_atlas/rshpcbench/) | Workshop on Reproducible and Sustainable HPC Benchmarking | 2026 | [`rshpcbench/`](rshpcbench/) |
| [Ramulator & DRAM Bender](https://atlas-science.github.io/ICS_atlas/ramulator/) | Workshop and Tutorial on Ramulator and DRAM Bender | 2026 | [`ramulator/`](ramulator/) |

## Not in yet

- Sessions, session chairs, invited talks and tutorials of 1987-1994, 1996 and 1997 (programmes not found). For 1998,
  2000, 2001, 2004-2008 and 2014 the programme does not name the session chairs.
- Workshops whose papers are in no bibliography (WHIST 2012, PAPAH 2012, AER 2013, the workshops of 2018 and others).
- Affiliations.

## One of several conference atlases

This atlas is built with the same tools and the same data format as the other conference atlases
(for example the [IWLS Authors Atlas](https://github.com/ATLAS-science/IWLS_ATLAS)). Every build also writes
[`docs/exchange.json`](docs/exchange.json) in the shared format described in
[`CONFERENCE-ATLAS.md`](CONFERENCE-ATLAS.md), so that a combined atlas can follow one person
across conferences.

## Files

| File | What it is |
|---|---|
| `data/atlas.yaml` | settings of this atlas: name, links, texts of the page |
| `data/programs/ics<year>.txt` | the papers of one conference ([format](data/programs/README.md)) |
| `data/programme/ics<year>.json` | sessions, chairs, keynotes, tutorials and panels read from the programme of one conference |
| `data/workshops.yaml` | number, year, dates and place of every meeting |
| `data/people.yaml` | fixes to dblp, and the dblp id of every person |
| `data/authors.csv` | one line per person: name, papers, co-authors, group |
| `data/papers.csv` | one line per paper |
| `data/layout.json` | positions of the circles (kept between builds) |
| `docs/index.html`, `docs/atlas.js` | the web page (served by GitHub Pages) |
| `docs/exchange.json` | all data in the shared format of the conference atlases |
| `tools/` | the scripts below |

## Building it again

```
pip install -r requirements.txt
python3 tools/import_dblp.py --dblp dblp-ics-all.tsv
                                       # the papers (see the top of the script for the input file)
python3 tools/add_programme.py         # the sessions, chairs, keynotes, tutorials and panels
python3 tools/check_atlas.py           # are the data files correct?
python3 tools/build_atlas.py           # build docs/atlas.js, docs/exchange.json, data/*.csv, data/stats.json
python3 tools/build_atlas.py --layout  # the same, with new positions for everyone
```

The page uses [vis-network](https://visjs.github.io/vis-network/) for the drawing.

## Visit counter

The page counts visits with [GoatCounter](https://www.goatcounter.com/). It sets no cookies and
stores no personal data: only the page, the site a visitor came from, the country, the browser
and the screen size.
