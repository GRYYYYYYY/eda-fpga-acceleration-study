"""Offline replay. Only the nine frozen development case names are opened."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zlib

from packed_endpoints import parse_pack, placement, primary, require
from route_trees import SCOPES, binding, validate_routes


HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE.parent / "input_lock.json").read_text())["inputs"]["development"]
CASES = [f"{c}-{p}-s{s}" for c in ("C880","alu4") for p in ("dense","light") for s in (1,7)]
CASES += ["C880-dense-s1-repeat"]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(data):
    return (json.dumps(data, sort_keys=True, separators=(",",":")) + "\n").encode()


def read_json_gz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def compare_primary(report, rows, nets, trees):
    """Compare only after independent measurement, including the original incomplete export."""
    differences = []
    omitted = []
    theirs = report["clbs"]
    if rows.keys() != theirs.keys():
        differences.append(["cluster set", sorted(set(rows) ^ set(theirs))])
    checked = 0
    for c in sorted(rows.keys() & theirs.keys()):
        row, other = rows[c], theirs[c]
        if list(row["xyl"]) != other["placement"]["xyz"]:
            differences.append([c, "placement"])
        if "demand_vector" not in other:
            omitted.append(c)
        elif row["demands"] != other["demand_vector"]:
            differences.append([c, "demand_vector"])
        if "masks" in other and not row["incomplete"]:
            for ours,key in [("stock","stock"),("spread","spread_counterfactual")]:
                if (row[ours],row["scalar"]) != (other["masks"][key]["grouped"],other["masks"][key]["scalar"]):
                    differences.append([c,key])
        expected = {n for n,r in nets.items() if r["driver"]["cluster"] == c}
        if expected != other["nets"].keys():
            differences.append([c,"net set",sorted(expected ^ other["nets"].keys())])
        for n in sorted(expected & other["nets"].keys()):
            a, b = nets[n], other["nets"][n]
            checks = dict(fle=a["driver"]["fle"] == b["slot"],
                          mode=a["driver"]["mode"] == other["fles"][b["slot"]]["mode"],
                          pins=sorted(a["packed_pins"]) == sorted(b["packed_opins"]),
                          scope=a["scope"] == b["kind"],
                          sinks=a["sinks"] == sorted(s["cluster"] for s in b["sinks"]),
                          internal_feedback=a["internal_use"] == b["internal_feedback"])
            if trees is not None:
                checks["routed_opins"] = set(trees[n]["pins"]) == {p["port_index"] for p in b["route"]["opins"]}
            if not all(checks.values()):
                differences.append([c,n,[k for k,v in checks.items() if not v]])
            checked += 1
    sm = report["summary"]
    return dict(nets_compared=checked, vectors_compared=len(rows.keys() & theirs.keys())-len(omitted),
                omitted_vectors=omitted, differences=differences, valid=sm["valid_clbs"],
                crossing=sm["crossing_clbs"], stock_misses=sm["masks"]["stock"]["scalar_misses"],
                spread_misses=sm["masks"]["spread_counterfactual"]["scalar_misses"])


def checked_raw(directory, name, hashes):
    raw = gzip.decompress((directory/(name + ".gz")).read_bytes())
    require(digest(raw) == hashes[name]["sha256"], f"archived SHA256 mismatch for {name}")
    return raw


def linked(raw, field, parent_digest):
    match = re.search(rb"\b"+field+rb": SHA256:([0-9a-f]{64})\b", raw.splitlines()[0])
    require(match and match[1].decode() == parent_digest, f"{field.decode()} digest mismatch")


def route_status(result, log):
    if result["returncode"] != 0 or "VPR succeeded" not in log:
        if re.search(r"unroutable|failed to route|routing failed|routing was unsuccessful", log, re.I):
            return "unroutable"
        return "execution_failure"
    for marker in ("Completed clustering consistency check successfully.",
                   "Completed placement consistency check successfully.",
                   "Completed routing consistency check successfully.",
                   "Circuit successfully routed with a channel width factor of 300."):
        if marker not in log:
            return "incomplete_route"
    return "native_success"


def evaluate(case, base, out):
    folder = base/"evidence"/case
    circuit = case.split("-")[0]
    result = json.loads((folder/"result.json").read_text())
    require(result["case"] == case, "case identity mismatch")
    hashes = result["artifact_hashes"]
    def raw(ext):
        return checked_raw(folder, circuit + "." + ext, hashes)

    log = checked_raw(folder, "console.log", hashes).decode()
    status = route_status(result, log)
    report = dict(case=case, native_status=status, exit_code=result["returncode"],
                  hashes={n:h["sha256"] for n,h in hashes.items() if n in
                          (circuit+".net",circuit+".place",circuit+".route","console.log")},
                  primary=None, route=None, binding=None, comparisons={})
    details = {}
    try:
        net_raw, place_raw = raw("net"), raw("place")
        root = ET.fromstring(net_raw)
        for name,path in [("atom_netlist_id", next(k for k in LOCK if k.endswith("/"+circuit+".blif"))),
                          ("architecture_id", next(k for k in LOCK if k.endswith(".xml")))]:
            require(root.get(name) == "SHA256:"+LOCK[path], f"{name} disagrees with input lock")
        linked(place_raw, b"Netlist_ID", digest(net_raw))
        pack = parse_pack(net_raw)
        loc = placement(place_raw, pack)
        rows, nets, stats = primary(pack, loc)
        report["primary"] = stats
        details.update(clbs=rows, nets=nets)
    except (OSError, EOFError, zlib.error, ValueError, KeyError, ET.ParseError, IndexError) as exc:
        report["endpoint_error"] = str(exc)
        return report
    trees = None
    if status == "native_success":
        try:
            route_raw = raw("route")
            linked(route_raw, b"Placement_ID", digest(place_raw))
            trees = validate_routes(route_raw, pack, loc)
            counts, pins = binding(rows, nets, trees)
            from_routes = {c:[0]*10 for c in rows}
            first_edges = {"direct_only":0, "later_only":0, "both":0,"local_with_crossing":0}
            for n, record in nets.items():
                tree = trees[n]
                if tree["scope"] != "local_only":
                    driver = record["driver"]
                    from_routes[driver["cluster"]][driver["fle"]] += 1
                    remote = [s for s in tree["sinks"].values() if s["node"][2][2] != tree["source"][2][2]]
                    require(all(s["first_crossing"] for s in remote), f"missing crossing edge for {n}")
                    origins = {s["first_crossing"][0][1] == "OPIN" for s in remote}
                    first_edges[{frozenset({True}):"direct_only",frozenset({False}):"later_only",
                                 frozenset({True,False}):"both"}[frozenset(origins)]] += 1
                else:
                    first_edges["local_with_crossing"] += any(s["first_crossing"] for s in tree["sinks"].values())
            require(all(from_routes[c] == r["demands"] for c,r in rows.items()),
                    "routed-endpoint and packed-demand vectors differ")
            report["route"] = dict(status="accepted", all_nets=len(trees),
                                   all_sink_pins=sum(len(t["sinks"]) for t in trees.values()),
                                   clb_output_sink_pins=sum(len(trees[n]["sinks"]) for n in nets),
                                   clb_nets=len(nets), changed_opin=sum(set(trees[n]["pins"]) !=
                                   set(nets[n]["packed_pins"]) for n in nets), **pins, **first_edges)
            report["binding"] = {scope:data["counts"] for scope,data in counts.items()}
            details["witnesses"] = {scope:data["witnesses"] for scope,data in counts.items()}
            details["routes"] = {n:trees[n] for n in nets}
        except (OSError, EOFError, zlib.error, ValueError, KeyError, IndexError) as exc:
            report["route"] = dict(status="rejected", reason=str(exc))
            trees = None
    else:
        report["route"] = dict(status=status, reason="No completed native route qualified",
                               log_tail=log.splitlines()[-12:])
    for tag,path in [("original", folder/"exposure.json.gz"), ("audit", base/"audit"/(case+".json.gz"))]:
        if path.exists():
            try:
                comp = compare_primary(read_json_gz(path), rows, nets, trees)
            except (OSError, EOFError, zlib.error, ValueError, KeyError, IndexError) as exc:
                comp = dict(error=str(exc))
            report["comparisons"][tag] = dict(gzip_sha256=digest(path.read_bytes()), **comp)
    data = json_bytes(details)
    (out/"details"/(case+".json.gz")).write_bytes(gzip.compress(data, mtime=0))
    report["detail_sha256"] = digest(data)
    return report


def write_csv(path, data):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, lineterminator="\n", fieldnames=list(dict.fromkeys(k for row in data for k in row)))
        writer.writeheader()
        writer.writerows(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("egress", type=Path, help="CAD experiments/egress directory")
    parser.add_argument("--out", type=Path, default=HERE/"evidence")
    args = parser.parse_args()
    out = args.out
    (out/"details").mkdir(parents=True, exist_ok=True)
    results = []
    for case in CASES:
        results.append(evaluate(case, args.egress, out))
    (out/"results.json").write_text(json.dumps(results, indent=2, sort_keys=True)+"\n")
    cases, scopes = [], []
    for r in results:
        p, route = r["primary"] or {}, r["route"] or {}
        a = r["comparisons"].get("audit", {})
        cases.append(dict(case=r["case"], route_status=route.get("status","no_pack_place"),
                          **{k:v for k,v in p.items() if k != "unresolved"},
                          unresolved=len(p["unresolved"]) if p else None,
                          **{k:v for k,v in route.items() if k not in ("status","log_tail","reason")},
                          audit_nets=a.get("nets_compared"), audit_vectors=a.get("vectors_compared"),
                          audit_differences=len(a["differences"]) if "differences" in a else None))
        for scope in SCOPES:
            scopes.append(dict(case=r["case"],scope=scope, **(r["binding"] or {}).get(scope,{})))
    write_csv(out/"cases.csv", cases)
    write_csv(out/"scopes.csv", scopes)
    print(f"{len(results)} cases; {sum(r['route'] and r['route']['status']=='accepted' or 0 for r in results)} accepted routes")


if __name__ == "__main__":
    main()
