"""Access audit for original manuscripts and bibliographic discovery at the cutoff."""

import concurrent.futures as cf, csv, difflib, hashlib, json, re, subprocess, urllib.request as rq, urllib.parse as uq
from pathlib import Path

here = Path(__file__).resolve().parent
cache = Path("/tmp/p7-papers")
cache.mkdir(exist_ok=True)


def get(url):
    with rq.urlopen(rq.Request(url, headers={"User-Agent": "EDA-study/1.0"}), timeout=35) as r:
        return r.read(), r.geturl()


def cross(params):
    return json.loads(get("https://api.crossref.org/works?" + uq.urlencode(params))[0])["message"][
        "items"
    ]


def normalized(s):
    return re.sub("[^a-z0-9]", "", s.lower())


def fetch(r):
    key, title, url = r["key"], r["title"], r["url"]
    row = dict(r)
    try:
        hits = cross({"query.title": title, "rows": 4, "filter": "until-pub-date:2026-12-02"})
        match = max(
            hits,
            key=lambda x: difflib.SequenceMatcher(
                None, normalized(title), normalized(x["title"][0])
            ).ratio(),
        )
        score = difflib.SequenceMatcher(
            None, normalized(title), normalized(match["title"][0])
        ).ratio()
        row["metadata_score"] = score
        if score > 0.82:
            row.update(
                doi=match["DOI"],
                authors="; ".join(
                    " ".join(filter(None, [a.get("given"), a.get("family")]))
                    for a in match.get("author", [])
                ),
                year=match["published"]["date-parts"][0][0],
                venue=" ".join(match.get("container-title", [])),
            )
    except Exception as e:
        row["metadata_error"] = str(e)
    try:
        data, target = get(url)
        row.update(final_url=target, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))
        if data.startswith(b"%PDF"):
            p = cache / (key + ".pdf")
            p.write_bytes(data)
            subprocess.run(["pdftotext", "-layout", p, cache / (key + ".txt")], check=True)
            row["access"] = "full PDF"
        else:
            row["access"] = "HTML; manuscript not established"
    except Exception as e:
        row["access"] = str(e)
    return row


jobs = list(csv.DictReader((here / "targets.tsv").open(), delimiter="\t"))
old = list(
    csv.DictReader((here.parents[1] / "phase5/literature/manuscripts.tsv").open(), delimiter="\t")
)
jobs.extend(
    r
    for r in old
    if r["key"] in {"powerRush", "gta", "instant", "signal", "interval", "serpens", "speed"}
)
with cf.ThreadPoolExecutor(10) as pool:
    rows = list(pool.map(fetch, jobs))
(here / "access.json").write_text(json.dumps(rows, indent=2) + "\n")
venues = [
    "Design Automation Conference",
    "International Conference on Computer-Aided Design",
    "Design, Automation and Test in Europe",
    "Asia and South Pacific Design Automation Conference",
    "International Symposium on Physical Design",
    "International Symposium on Field-Programmable Gate Arrays",
    "Field-Programmable Custom Computing Machines",
    "Field Programmable Logic and Applications",
    "IEEE Transactions on Computer-Aided Design",
    "ACM Transactions on Design Automation of Electronic Systems",
    "ACM Transactions on Reconfigurable Technology and Systems",
    "ACM SIGMOD",
    "Scientific Computing",
]
terms = [
    "power distribution network geometry construction spatial join sparse matrix assembly",
    "routing resource congestion cost conflict scheduling GPU FPGA",
    "timing window crosstalk aggressor waveform noise delay acceleration",
]


def discover(job):
    venue, term = job
    try:
        hits = cross(
            {
                "query.bibliographic": term,
                "query.container-title": venue,
                "rows": 5,
                "filter": "until-pub-date:2026-12-02",
            }
        )
    except Exception as e:
        return dict(venue=venue, term=term, error=str(e))
    return dict(
        venue=venue,
        term=term,
        hits=[
            dict(
                title=x.get("title"),
                doi=x.get("DOI"),
                venue=x.get("container-title"),
                date=x.get("published", {}).get("date-parts"),
            )
            for x in hits
        ],
    )


with cf.ThreadPoolExecutor(6) as pool:
    rows = list(pool.map(discover, [(v, t) for v in venues for t in terms]))
(here / "venue-search.json").write_text(json.dumps(rows, indent=2) + "\n")
