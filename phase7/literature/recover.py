"""Sequential retry of venue queries with compact results and an independent index."""

import json, time, urllib.request as u, urllib.parse as q
from pathlib import Path

here = Path(__file__).parent
results = []
for old in json.loads((here / "venue-search.json").read_text()):
    if "hits" in old:
        continue
    rec = {"venue": old["venue"], "topic": old["term"]}
    params = {
        "query.bibliographic": old["term"],
        "query.container-title": old["venue"],
        "rows": 5,
        "select": "DOI,title,container-title,published",
        "filter": "until-pub-date:2026-12-02",
    }
    try:
        url = "https://api.crossref.org/works?" + q.urlencode(params)
        with u.urlopen(url, timeout=15) as f:
            rec["crossref"] = json.load(f)["message"]["items"]
    except Exception as e:
        rec["crossref_error"] = str(e)
    if "crossref" not in rec:
        try:
            params = {
                "search": old["term"],
                "filter": "to_publication_date:2026-12-02",
                "per_page": 5,
                "select": "display_name,doi,publication_year,primary_location",
            }
            url = "https://api.openalex.org/works?" + q.urlencode(params)
            with u.urlopen(url, timeout=15) as f:
                rec["openalex_topic_only"] = json.load(f)["results"]
        except Exception as e:
            rec["openalex_error"] = str(e)
    results.append(rec)
    (here / "venue-retry.json").write_text(json.dumps(results, indent=2) + "\n")
    time.sleep(0.4)
