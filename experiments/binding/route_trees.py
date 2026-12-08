"""Check native trace connectivity, sink multiplicity and endpoints before using any O pin."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
import re

from packed_endpoints import endpoint_scope, require, unique


COORD = r"\((\d+),(\d+),(\d+)\)"
NODE = re.compile(r"Node:\s*(\d+)\s+(SOURCE|OPIN|CHANX|CHANY|IPIN|SINK) " + COORD
                  + r"(?: to " + COORD + r")?\s+(Pin|Pad|Track|Class): (\d+)"
                  + r"(?:\s+([\w.]+\[\d+\]))?\s+Switch: (-?\d+)"
                    r"(?: Net_pin_index: (\d+))?")
SCOPES = ("all", "remote", "local_only", "mixed", "remote_only", "zero_demand_no_cross")


@dataclass(frozen=True)
class Node:
    rr: int
    kind: str
    xyz: tuple
    end: tuple
    field: str
    ptc: int
    label: str

    def describe(self):
        return [self.rr, self.kind, self.xyz, self.field, self.ptc, self.label]


def read_trees(raw):
    text = raw.decode()
    header, sep, body = text.partition("\nRouting:\n")
    require(sep and re.fullmatch(r"Placement_File: \S+ Placement_ID: SHA256:[0-9a-f]{64}\n"
                                 r"Array size: \d+ x \d+ logic blocks\.\n", header),
            "missing or invalid native route header")
    nets = {}
    ids = set()
    entries = re.split(r"^Net (\d+) \(([^\n]+)\)\s*$", body, flags=re.M)
    require(not entries[0].strip() and len(entries) > 1, "malformed route preamble")
    for id_text, name, record in zip(entries[1::3], entries[2::3], entries[3::3]):
        require(int(id_text) not in ids and name not in nets, f"duplicate routed net {name}")
        ids.add(int(id_text))
        trace = []
        for line in filter(str.strip, record.splitlines()):
            m = NODE.fullmatch(line.strip())
            require(m, f"{name}: unexpected route line {line}")
            rr, kind = m.group(1, 2)
            xyz = tuple(map(int, m.group(3, 4, 5)))
            end = tuple(map(int, m.group(6, 7, 8))) if m[6] else xyz
            field, ptc, label, switch, index = m.group(9, 10, 11, 12, 13)
            trace.append((Node(int(rr), kind, xyz, end, field, int(ptc), label),
                          int(switch), int(index) if index else None))
        nets[name] = trace
    require(ids == set(range(len(ids))), "missing routed net indices")
    return nets


def expected_sink(pack, loc, name, port):
    x, y, layer, subtile = loc[name]
    if pack.clusters[name] == "io" and port == "outpad":
        return ((x,y,layer), "Pad", 3 * subtile)
    require(pack.clusters[name] == "clb" and port in ("I1", "I2", "I3", "I4"),
            f"unqualified sink type or port {name}.{port}")
    return ((x,y,layer), "Class", int(port[1]) - 1)


def check_tree(name, trace, pack, loc, occupied):
    """Re-enter an existing branch node after each SINK. Inherit its actual path."""
    cname = unique(pack.sources[name], f"external driver of {name}")
    xyz = loc[cname][:3]
    require(trace and trace[0][0].kind == "SOURCE" and trace[-1][0].kind == "SINK",
            f"{name}: incomplete tree")
    src = trace[0][0]
    io = pack.clusters[cname] == "io"
    require(src.xyz == xyz and (src.field, src.ptc) ==
            (("Pad", 3*loc[cname][3]+1) if io else ("Class", 4)), f"{name}: source mismatch")
    states = {}
    seen = {}
    sinks = {}
    pins = {}
    prev = None
    first_edge = None
    previous_switch = None
    chosen = None
    for node, switch, pin_index in trace:
        kind, rr = node.kind, node.rr
        require(node.xyz[2] == node.end[2], f"{name}: unsupported multi-layer RR span")
        terminal = kind == "SINK"
        require(terminal == (pin_index is not None) and terminal == (switch == -1),
                f"{name}: invalid endpoint marker")
        require(seen.setdefault(rr, node) == node, f"{name}: RR identity changed {rr}")
        if prev and prev.kind == "SINK":
            require(rr in states, f"{name}: disconnected branch begins at {rr}")
            chosen, first_edge = states[rr]
        else:
            if prev is None:
                require(kind == "SOURCE", f"{name}: bad root")
            else:
                require(kind in {"SOURCE": ("OPIN",), "OPIN": ("CHANX", "CHANY", "IPIN"),
                                 "CHANX": ("CHANX", "CHANY", "IPIN"),
                                 "CHANY": ("CHANX", "CHANY", "IPIN"),
                                 "IPIN": ("SINK",)}[prev.kind], f"{name}: invalid transition to {kind}")
                if prev.xyz[2] != node.xyz[2] and first_edge is None:
                    first_edge = [prev.describe(), node.describe(), previous_switch]
            if kind != "SINK":
                require(rr not in states, f"{name}: revisited RR {rr} inside a branch")
            if kind in ("OPIN","IPIN","CHANX","CHANY"):
                require(occupied.setdefault(rr, name) == name, f"{name}: shared unit-capacity RR {rr}")
            if kind == "OPIN":
                require(node.xyz == xyz, f"{name}: OPIN at wrong location")
                if not io:
                    label = re.fullmatch(r"clb\.O\[(\d+)\]", node.label or "")
                    require(label and node.field == "Pin" and int(label[1]) < 20
                            and node.ptc == 40 + int(label[1]), f"{name}: unsupported CLB OPIN")
                    pins[int(label[1])] = node.describe()
                else:
                    require(node.field == "Pad" and node.ptc == src.ptc, f"{name}: bad IO OPIN")
                chosen = rr
            if kind == "SINK":
                require(pin_index not in sinks and chosen is not None and prev.xyz == node.xyz,
                        f"{name}: bad SINK {pin_index}")
                sinks[pin_index] = (node, chosen, first_edge)
            else:
                states[rr] = (chosen, first_edge)
        prev = node
        previous_switch = switch

    expected = Counter(expected_sink(pack, loc, block, port) for block, port in pack.sink_ports[name])
    actual = Counter((sink.xyz, sink.field, sink.ptc) for sink, _, _ in sinks.values())
    require(set(sinks) == set(range(1, sum(expected.values())+1)) and expected == actual,
            f"{name}: incomplete or incorrect sinks, missing {expected-actual}, extra {actual-expected}")
    return dict(source=src.describe(), pins=pins,
                scope=endpoint_scope(src.xyz[2], (sink.xyz[2] for sink,_,_ in sinks.values())),
                sinks={i: dict(node=s.describe(), opin_rr=o, first_crossing=e)
                       for i,(s,o,e) in sorted(sinks.items())})


def validate_routes(raw, pack, loc):
    traces = read_trees(raw)
    require(traces.keys() == pack.sinks.keys() == pack.sources.keys(), "route/external net set differs")
    occupied = {}
    return {n:check_tree(n, trace, pack, loc, occupied) for n, trace in traces.items()}


def binding(rows, nets, trees):
    by_cluster = defaultdict(list)
    pin_counts = Counter()
    for net, packed in nets.items():
        tree = trees[net]
        pins = tree["pins"]
        require(tree["scope"] == packed["scope"], f"{net}: route scope disagrees with placement")
        pin_counts[len(pins)] += 1
        if len(pins) == 1:
            by_cluster[packed["driver"]["cluster"]].append(net)
    nonlocal_path = {nets[n]["driver"]["cluster"] for n in nets
                     if any(s["first_crossing"] for s in trees[n]["sinks"].values())}
    answers = {}
    for scope in SCOPES:
        counts = Counter()
        witnesses = {}
        for cname in sorted(rows):
            chosen = sorted(n for n in by_cluster[cname] if scope == "all" or
                            trees[n]["scope"] == scope or (scope == "remote" and trees[n]["scope"] != "local_only")
                            or (scope == "zero_demand_no_cross" and not rows[cname]["incomplete"]
                                and not any(rows[cname]["demands"]) and cname not in nonlocal_path))
            counts["nets"] += len(chosen)
            counts["clbs_observed"] += bool(chosen)
            counts["clbs_two_or_more"] += len(chosen) >= 2
            pairs = {}
            affected = set()
            for a,b in combinations(chosen,2):
                same_fle = nets[a]["driver"]["fle"] == nets[b]["driver"]["fle"]
                p, q = next(iter(trees[a]["pins"])), next(iter(trees[b]["pins"]))
                require(p != q, f"{a} and {b} use physical O[{p}] in {cname}")
                same_pair = p // 2 == q // 2
                if same_fle == same_pair:
                    continue
                kind = "split" if same_fle else "merge"
                counts[kind + "_pairs"] += 1
                pairs.setdefault(kind,[a,b])
                affected.update((a,b))
            counts["affected_nets"] += len(affected)
            counts["clbs_witness"] += bool(pairs)
            for kind in pairs:
                counts["clbs_" + kind] += 1
            if pairs:
                witnesses[cname] = pairs
        keys = ("nets","clbs_observed","clbs_two_or_more","clbs_witness","clbs_split","clbs_merge",
                "split_pairs","merge_pairs","affected_nets")
        answers[scope] = dict(counts={k:counts[k] for k in keys}, witnesses=witnesses)
    return answers, dict(zero=pin_counts[0], single=pin_counts[1],
                         multi=sum(n for n_pins,n in pin_counts.items() if n_pins > 1))
