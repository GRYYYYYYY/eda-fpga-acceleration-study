"""Verify and inspect archived observations offline. Makes no native VPR calls."""
from collections import Counter, defaultdict
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

from exposure import analyze, classify
from packed import packed, slots_and_pins
from runner import CASES, HERE, ROOT, EVIDENCE, LOCK, save, sha, compress


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def blif_luts(path):
    lines = path.read_text().replace("\\\n", " ").splitlines()
    return {words[-1]:words[1:-1] for line in lines if (words := line.split()) and words[0] == ".names"}


def inspect_clb(row, luts, post):
    """Check all native LUT pin rotations and actual selected output pairs together."""
    physical_slots = defaultdict(set)
    source_slots = defaultdict(set)
    pin_drivers = defaultdict(set)
    errors = []
    post_pins = defaultdict(list)
    for f in post["fles"]:
        for lane in f["lanes"]:
            post_pins[lane["net"]].append(lane["opin"])
    atoms = 0
    for f in row["fles"]:
        for a in f["atoms"]:
            atoms += 1
            original = luts.get(a["name"])
            rotated = {}
            for pin, net in a["inputs"].items():
                lane = int(re.fullmatch(r"in\[(\d+)\]", pin)[1])
                rotated[int(a["rotation"]["in"][lane])] = net
            if original is None or dict(enumerate(original)) != rotated:
                errors.append(a["name"])
    routes = Counter()
    for n, net in row["nets"].items():
        check = net.get("route", {})
        opins = [o["port_index"] for o in check.get("opins", [])]
        net["post_routing_packed_opins"] = post_pins.get(n, [])
        net["post_routing_binding_agrees"] = bool(opins and sorted(opins) == sorted(post_pins.get(n, [])))
        routes["post_routing_mismatches"] += bool(opins and not net["post_routing_binding_agrees"])
        routes["multi_opin_nets"] += len(opins) > 1
        for opin in opins:
            if opin is not None:
                physical_slots[opin//2].add(net["slot"])
                source_slots[net["slot"]].add(opin//2)
                pin_drivers[opin].add(n)
        crossing = set()
        for s in check.get("sinks", []):
            edge = s["first_crossing"]
            if edge:
                crossing.add((edge[0]["kind"], edge[1]["kind"]))
        routes["nets_with_direct_opin_crossing"] += any(src == "OPIN" for src,_ in crossing)
        routes["nets_with_later_first_crossing"] += any(src != "OPIN" for src,_ in crossing)
    clashes = {i:sorted(v) for i,v in physical_slots.items() if len(v)>1}
    splits = {i:sorted(v) for i,v in source_slots.items() if len(v)>1}
    collisions = {i:sorted(v) for i,v in pin_drivers.items() if len(v)>1}
    detail = dict(atom_luts_checked=atoms, blif_input_or_rotation_mismatches=errors,
                  post_routing_parse_errors=post["errors"], routed_pair_takes_multiple_packed_fles=clashes,
                  packed_fle_uses_multiple_routed_pairs=splits, same_opin_multiple_nets=collisions,
                  intact_fle_permutation_fits_observed_opins=not (clashes or splits or collisions),
                  branch_counts=dict(routes), physical_binding="unproved")
    return detail


def inspect_case(case, audit, files, arch):
    c, policy, seed, repeat = case
    name = f"{c}-{policy}-s{seed}" + ("-repeat" if repeat else "")
    folder = EVIDENCE / name
    result_bytes = (folder / "result.json").read_bytes()
    result = json.loads(result_bytes)
    manifest_bytes = (folder / "manifest.json").read_bytes()
    require(sha(manifest_bytes) == result["manifest_sha256"], f"{name} manifest digest")
    outputs = result["artifact_hashes"]
    with tempfile.TemporaryDirectory(dir=audit) as tmp:
        tmp = Path(tmp)
        for file, ident in outputs.items():
            compressed = (folder / (file + ".gz")).read_bytes()
            require(sha(compressed) == ident["gzip_sha256"], f"{name}/{file}.gz")
            raw = gzip.decompress(compressed)
            require((sha(raw),len(raw)) == (ident["sha256"], ident["bytes"]), f"{name}/{file}")
            if file in {c+".net", c+".net.post_routing", c+".place", c+".route", "console.log"}:
                (tmp / file).write_bytes(raw)
        net, place, route, post_net = (tmp / (c+suffix) for suffix in (".net",".place",".route",".net.post_routing"))
        blif = next(p for p in files if p.name == c+".blif")
        xml = next(p for p in files if p.suffix == ".xml")
        attributes = ET.parse(net).getroot().attrib
        require(attributes["architecture_id"] == "SHA256:" + files[xml], f"{name} native XML ID")
        require(attributes["atom_netlist_id"] == "SHA256:" + files[blif], f"{name} native BLIF ID")
        for file, parent in [(place, net), (route, place)]:
            header = file.read_bytes().splitlines()[0].decode()
            require(header.endswith("SHA256:"+outputs[parent.name]["sha256"]), f"{name} native artifact chain")
        log = (tmp / "console.log").read_text()
        observed = analyze(net, place, route, arch)
        updated = observed["summary"]
        post, _, _ = packed(post_net, arch)
        luts = blif_luts(blif)
        # Derive the logical sink-cluster sets separately from the BLIF atoms.
        logical_sinks = defaultdict(set)
        for cluster, row in observed["clbs"].items():
            for f in row["fles"]:
                for atom in f["atoms"]:
                    for net_name in luts[atom["name"]]:
                        logical_sinks[net_name].add(cluster)
        for line in blif.read_text().replace("\\\n", " ").splitlines():
            words = line.split()
            if words and words[0] == ".outputs":
                for net_name in words[1:]:
                    logical_sinks[net_name].add("out:" + net_name)
        external_kinds = Counter()
        witnesses = {}
        totals = Counter()
        dual_atoms = Counter()
        for cluster, row in observed["clbs"].items():
            detail = inspect_clb(row, luts, post[cluster])
            row["binding_audit"] = detail
            internal_nets = {n for f in row["fles"] for n in f["feedback"]}
            row["logical_feedback_nets"] = sorted(n for n in row["atom_driver_nets"] if cluster in logical_sinks[n])
            for n, output_net in row["nets"].items():
                sinks = output_net["sinks"]
                other = [s for s in sinks if s["cluster"] != cluster]
                reentry = len(other) < len(sinks)
                output_net["routed_feedback_to_source_cluster"] = reentry
                if reentry:
                    internal_nets.add(n)
                output_net["other_cluster_kind"] = classify(row["placement"]["xyz"],
                                                             [s["placement"]["xyz"] for s in other])
                external_kinds[output_net["other_cluster_kind"]] += 1
                agrees = {s["cluster"] for s in other} == logical_sinks[n] - {cluster}
                output_net["blif_sink_clusters_agree"] = agrees
                totals["blif_sink_cluster_mismatches"] += not agrees
                totals["nets_with_routed_feedback"] += reentry
            totals["distinct_logical_feedback_nets"] += len(row["logical_feedback_nets"])
            totals["feedback_identity_disagreements"] += len(internal_nets ^ set(row["logical_feedback_nets"]))
            for f in row["fles"]:
                dual_atoms[f"{f['mode'] or 'open'}:{len(f['atoms'])}"] += 1
            totals.update(detail["branch_counts"])
            totals["atom_luts_checked"] += detail["atom_luts_checked"]
            totals["atom_mismatches"] += len(detail["blif_input_or_rotation_mismatches"])
            totals["post_pack_parse_errors"] += len(detail["post_routing_parse_errors"])
            if row.get("masks",{}).get("stock",{}).get("scalar_miss"):
                witnesses[cluster] = dict(vector=row["demand_vector"], placement=row["placement"], **detail)
        updated["by_other_cluster_kind"] = external_kinds
        updated["binding_audit_totals"] = totals
        updated["mode_actual_atom_count"] = dual_atoms
        updated["clustering_consistency_pass"] = "Completed clustering consistency check successfully." in log
        updated["native_digest_chain_verified"] = True

    output = audit / (name + ".json")
    save(output, observed)
    archive = compress(output)
    record = dict(id="p9-egress."+name, kind="stock_native_exposure", tier=2,
                  hypotheses=["A1","B1"], repeat=repeat, circuit=c, policy=policy, seed=seed,
                  case=name, native_result=str((folder/"result.json").relative_to(ROOT)),
                  native_result_sha256=sha(result_bytes), manifest_sha256=sha(manifest_bytes),
                  instrumentation_commit=json.loads(manifest_bytes)["qualification"]["instrumentation_commit"],
                  audited_evidence=str((HERE/"audit"/output.name).relative_to(ROOT))+".gz", audited_hashes=archive,
                  full_flow_success=result["full_flow_success"], unproved_physical_binding=True)
    flat = dict(case=name, clbs=updated["clbs"], valid=updated["valid_clbs"], crossing=updated["crossing_clbs"],
                packed_remote=updated["packed_remote_nets"], routed_remote=updated["routed_remote_nets"],
                stock_misses=updated["masks"]["stock"]["scalar_misses"],
                spread_misses=updated["masks"]["spread_counterfactual"]["scalar_misses"],
                bound_nets=updated["packed_outputs"], rebind=updated["rebind_nets"],
                cpd_ns=result["cpd_ns"], wirelength=result["wirelength"], wall_s=round(result["wall_s"],3),
                peak_rss_kib=result["peak_rss_kib"])
    return record, flat, witnesses, updated


def build(audit, vtr_source=None):
    q = json.loads((EVIDENCE/"qualification/provenance.json").read_text())
    files = {Path(p):d for p,d in q["input_sha256"].items()}
    for name, digest in q["qualification_sha256"].items():
        require(sha((EVIDENCE/"qualification"/name).read_bytes()) == digest, f"qualification/{name}")
    expected = json.loads(LOCK.read_text())["inputs"]["development"]
    require(len(files) == len(expected) and set(files.values()) == set(expected.values()), "development lock")
    if vtr_source is not None:
        files = {vtr_source / name: digest for name, digest in expected.items()}
    for path, digest in files.items():
        require(sha(path.read_bytes()) == digest, str(path))
    arch = slots_and_pins(next(p for p in files if p.suffix == ".xml"))
    all_rows, events, witnesses, summaries = [], [], {}, {}
    for case in CASES:
        event, row, hits, summary = inspect_case(case, audit, files, arch)
        all_rows.append(row)
        events.append(event)
        witnesses[row["case"]] = hits
        summaries[row["case"]] = summary
    with (audit/"cases.csv").open("w") as fd:
        writer = csv.DictWriter(fd, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    (audit/"history.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in events))
    save(audit/"witnesses.json", witnesses)
    save(audit/"summaries.json", summaries)
    a, b = events[0], events[-1]
    def identities(e):
        return json.loads((ROOT/e["native_result"]).read_text())["artifact_hashes"]
    hashes1, hashes2 = identities(a), identities(b)
    eq = {f: hashes1[f]["sha256"] == hashes2[f]["sha256"]
          for f in ("C880.net", "C880.place", "C880.route", "C880.net.post_routing", "exposure.json")}
    eq["corrected_observations"] = a["audited_hashes"]["sha256"] == b["audited_hashes"]["sha256"]
    save(audit/"repeat.json", eq)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="rebuild and compare every audit artifact")
    parser.add_argument("--vtr-source", type=Path, help="relocated upstream release tree; input hashes must match")
    args = parser.parse_args()
    target = HERE / "audit"
    if args.verify:
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            generated = Path(temp)
            build(generated, args.vtr_source)
            require({p.name for p in target.iterdir()} == {p.name for p in generated.iterdir()},
                    "audit file inventory")
            for file in generated.iterdir():
                require(file.read_bytes() == (target/file.name).read_bytes(), file.name)
        print("Verified all nine native evidence chains, endpoint audits and repeat comparisons.")
    else:
        target.mkdir()
        build(target, args.vtr_source)


if __name__ == "__main__":
    main()

