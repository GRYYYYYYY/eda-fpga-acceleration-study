"""P9 observations. The unit of exposure is one distinct FLE-driven net."""
from collections import Counter
import json

from packed import packed, placement
from routes import decode, route_remote, opin_index


def masks(vector, arch):
    s, d = vector.count(1), vector.count(2)
    limits = [sum(arch["pins"][p]["offset"] > 0 for p in pair)
              for pair in arch["pairs"].values()]
    result = {}
    for name, caps in [("stock", limits), ("spread_counterfactual", [2]*2 + [1]*8)]:
        scalar = sum(vector) <= sum(caps)
        grouped = d <= caps.count(2) and s+d <= sum(c > 0 for c in caps)
        result[name] = dict(scalar=scalar, grouped=grouped, scalar_miss=scalar and not grouped)
    return result


def classify(src, coordinates):
    if not coordinates:
        return "no_external_sink"
    sides = {dst[2] != src[2] for dst in coordinates}
    return "mixed" if len(sides) == 2 else ("remote_only" if True in sides else "local_only")


def audit_net(route, source, destinations, pins, arch):
    if not route:
        return dict(endpoints_agree=False, errors=["missing route"], rebind=None)
    errors = list(route["errors"])
    route_src = route["source"]
    route_dsts = [s["node"]["xyz"] for s in route["sinks"]]
    endpoints_agree = bool(route_src and source == route_src["xyz"]
                           and sorted(destinations) == sorted(route_dsts))
    if not endpoints_agree:
        errors.append("source or sink coordinate multiset differs")
    selected = []
    for node in route["opins"].values():
        i = opin_index(node)
        info = arch["pins"].get(i, {})
        selected.append(dict(**node, port_index=i, xml_side=info.get("side"),
                             xml_offset=info.get("offset")))
        if i is None or node["xyz"] != source or node["ptc"] != 40 + i:
            errors.append("unresolved CLB OPIN identity")
    if not selected and destinations:
        errors.append("missing OPIN")
    rebind = (set(pins) != {p["port_index"] for p in selected}) if selected else None
    if any(s["opin_rr"] is None for s in route["sinks"]):
        errors.append("branch has no source OPIN")
    return dict(endpoints_agree=endpoints_agree, errors=errors, rebind=rebind, source=route_src,
                opins=selected, sinks=route["sinks"],
                routed_kind=classify(route_src["xyz"], route_dsts) if route_src else None)


def analyze(net_file, place_file, route_file, arch):
    clbs, sinks, clusters = packed(net_file, arch)
    pos = placement(place_file) if place_file.exists() else {}
    route_error = None
    try:
        routes = decode(route_file) if route_file.exists() else {}
    except (ValueError, KeyError, TypeError) as exc:
        routes, route_error = {}, str(exc)
    summary = dict(clbs=len(clbs), valid_clbs=0, crossing_clbs=0, packed_outputs=0,
                   bound_outputs=0, checked_route_nets=0, rebind_nets=0, route_check_errors=0,
                   occupied_fles=0, fle_modes=Counter(), occupied_fles_per_clb=Counter(),
                   bound_opins_per_slot=Counter(), remote_demand_per_slot=Counter(),
                   by_output_kind=Counter(), demand_states=Counter(), internal_feedback_nets=0,
                   masks={m:Counter(scalar_misses=0, grouped_failures=0, scalar_failures=0)
                          for m in ("stock","spread_counterfactual")})
    missing = sorted(clusters-pos.keys())
    remote_names = set()
    for name, clb in clbs.items():
        clb["placement"] = pos.get(name)
        occupied = sum(f["packed_name"] != "open" or bool(f["mode"]) for f in clb["fles"])
        summary["occupied_fles"] += occupied
        summary["occupied_fles_per_clb"][occupied] += 1
        vector = []
        clb["nets"] = {}
        for fle in clb["fles"]:
            summary["fle_modes"][fle["mode"] or "open"] += 1
            summary["bound_opins_per_slot"][len(fle["lanes"])] += 1
            summary["internal_feedback_nets"] += len(fle["feedback"])
            summary["bound_outputs"] += len(fle["lanes"])
            bindings = {}
            for item in fle["lanes"]:
                bindings.setdefault(item["net"], []).append(item["opin"])
            demands = 0
            for net, pins in bindings.items():
                endpoints = [dict(**s, placement=pos.get(s["cluster"])) for s in sinks[net]]
                summary["packed_outputs"] += 1
                record = dict(packed_opins=pins, slot=fle["slot"], sinks=endpoints,
                              internal_feedback=net in fle["feedback"], kind=None)
                clb["nets"][net] = record
                if name not in pos or any(s["placement"] is None for s in endpoints):
                    clb["errors"].append(f"missing placement for {net}")
                    continue
                src = pos[name]["xyz"]
                destinations = [s["placement"]["xyz"] for s in endpoints]
                kind = classify(src, destinations)
                record["kind"] = kind
                summary["by_output_kind"][kind] += 1
                if kind in ("mixed", "remote_only"):
                    demands += 1
                    remote_names.add(net)
                if destinations and route_file.exists():
                    check = audit_net(routes.get(net), src, destinations, pins, arch)
                    record["route"] = check
                    summary["checked_route_nets"] += 1
                    summary["route_check_errors"] += bool(check["errors"])
                    summary["rebind_nets"] += bool(check["rebind"])
            vector.append(demands)
        if name in pos and not clb["errors"]:
            summary["valid_clbs"] += 1
            summary["crossing_clbs"] += any(vector)
            summary["remote_demand_per_slot"].update(vector)
            summary["demand_states"][f"{vector.count(1)},{vector.count(2)}"] += 1
            clb["demand_vector"] = vector
            clb["masks"] = masks(vector, arch)
            for mask, fit in clb["masks"].items():
                counts = summary["masks"][mask]
                counts["scalar_misses"] += fit["scalar_miss"]
                counts["scalar_failures"] += not fit["scalar"]
                counts["grouped_failures"] += not fit["grouped"]
    routed = set(route_remote(routes))
    route_check = dict(packed_remote=sorted(remote_names), route_remote=sorted(routed),
                       packed_only=sorted(remote_names-routed), route_only=sorted(routed-remote_names),
                       route_present=route_file.exists(), route_parse_error=route_error)
    summary["packed_remote_nets"] = len(remote_names)
    summary["routed_remote_nets"] = len(routed) if routes else None
    summary["endpoint_coverage_complete"] = bool(clbs and not missing and summary["valid_clbs"] == len(clbs))
    summary["route_crosscheck_complete"] = bool(routes and summary["endpoint_coverage_complete"]
                                                and not summary["route_check_errors"] and remote_names == routed)
    summary["physical_binding"] = "unproved"
    return dict(summary=summary, clbs=clbs, missing_placements=missing, independent_route_check=route_check)

