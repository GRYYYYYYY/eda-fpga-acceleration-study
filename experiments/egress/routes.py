"""Decode VPR v9 traceback branches without consulting the packed netlist."""
import re

HEADER = re.compile(r"Net (\d+) \((.*)\)(: global net connecting:)?$")
NODE = re.compile(r"Node:\s+(\d+)\s+(\w+) \((\d+),(\d+),(\d+)\)\s+"
                  r"(?:to \(\d+,\d+,\d+\)\s+)?(?:Pin|Pad|Track|Class):\s+(\d+)\s+"
                  r"(?:(\S+)\s+)?Switch:\s+(-?\d+)(?: Net_pin_index: (\d+))?$")


def decode(path):
    nets = {}
    net = None
    for line in path.read_text().splitlines():
        if line.startswith("Net "):
            match = HEADER.fullmatch(line)
            if not match or match[2] in nets:
                raise ValueError(f"invalid route net {line}")
            net = dict(number=int(match[1]), global_net=bool(match[3]), source=None,
                       opins={}, sinks=[], errors=[])
            nets[match[2]] = net
            seen = {}
            prev = None
        elif line.startswith("Node:"):
            m = NODE.fullmatch(line.rstrip())
            if not m or net is None:
                raise ValueError(f"unrecognized route node {line}")
            rr, kind, x, y, z, ptc, label, sw, net_pin = m.groups()
            node = dict(rr=int(rr), kind=kind, xyz=list(map(int, (x,y,z))), ptc=int(ptc),
                        label=label, switch=int(sw))
            if prev is None:
                if not seen and kind == "SOURCE":
                    net["source"] = node
                    opin, edge = None, None
                elif rr in seen:
                    opin, edge = seen[rr]
                else:
                    net["errors"].append(f"unrecognized branch restart {rr}")
                    opin, edge = None, None
            elif edge is None and prev["xyz"][2] != node["xyz"][2]:
                edge = [prev, node]
            if kind == "OPIN":
                opin = node["rr"]
                net["opins"][opin] = node
            if kind == "SINK":
                net["sinks"].append(dict(node=node, net_pin=int(net_pin), opin_rr=opin, first_crossing=edge))
            seen[rr] = (opin, edge)
            prev = None if int(sw) == -1 else node
    return nets


def opin_index(node):
    m = re.fullmatch(r"clb\.O\[(\d+)\]", node["label"] or "")
    return int(m[1]) if m else None


def route_remote(nets):
    return sorted(name for name, route in nets.items()
                  if any(opin_index(pin) is not None for pin in route["opins"].values())
                  and route["source"] and any(s["node"]["xyz"][2] != route["source"]["xyz"][2]
                                               for s in route["sinks"]))

