"""Resolve stock clustered-netlist XML interconnect arcs to primitive pins."""
import re
import xml.etree.ElementTree as ET
from collections import defaultdict


def slots_and_pins(arch):
    root = ET.parse(arch)
    tile = root.find(".//tile[@name='clb']/sub_tile")
    pins = {}
    for loc in tile.findall("pinlocations/loc"):
        for hi, lo in re.findall(r"clb\.O\[(\d+):(\d+)\]", loc.text):
            for i in range(int(lo), int(hi) + 1):
                if i in pins:
                    raise ValueError(f"repeated O[{i}] location")
                pins[i] = dict(side=loc.get("side"), offset=int(loc.get("layer_offset", 0)))
    pairs = {}
    for arc in root.findall(".//pb_type[@name='clb']/interconnect/direct"):
        src = re.fullmatch(r"fle\[(\d+):\1\]\.out_routing", arc.get("input"))
        if src:
            hi, lo = map(int, re.fullmatch(r"clb.O\[(\d+):(\d+)\]", arc.get("output")).groups())
            pairs[int(src[1])] = list(range(lo, hi + 1))
    if pairs != {i: [2*i, 2*i+1] for i in range(10)} or set(pins) != set(range(20)):
        raise ValueError("unexpected CLB pairs or pin locations")
    return dict(pins=pins, pairs=pairs, equivalence=tile.find("output[@name='O']").get("equivalent"),
                auto_layers=[int(l.get("die")) for l in root.findall(".//auto_layout/layer")])


def ports(block, directions):
    for direction in directions:
        for port in block.findall(f"{direction}/port"):
            for lane, token in enumerate((port.text or "").split()):
                yield port.get("name"), lane, token


class Cluster:
    def __init__(self, block):
        self.root = block
        self.blocks = {}
        self.pins = {}
        self._index(block, ())

    def _index(self, block, path):
        self.blocks[path] = block
        for section in ["inputs", "clocks", "outputs"]:
            for port, lane, token in ports(block, [section]):
                self.pins[path, port, lane] = (section, token)
        for child in block.findall("block"):
            self._index(child, path + (child.get("instance"),))

    def trace(self, path, port, lane):
        """Return literal net, terminal pin, and full binding path."""
        history = []
        key = path, port, lane
        while key not in history:
            history.append(key)
            path, port, lane = key
            direction, token = self.pins[key]
            if "->" not in token:
                if token == "open":
                    raise ValueError(f"trace reached open pin {key}")
                return token, key, history
            ref = token.split("->")[0]
            pb, port, n = re.fullmatch(r"([\w]+(?:\[\d+\])?)\.(\w+)\[(\d+)\]", ref).groups()
            # Child outputs originate inside this PB, input arcs in the parent.
            # A wire-mode PB can also feed its output directly from its own input.
            scope = path if direction == "outputs" else path[:-1]
            if (direction == "outputs" and self.blocks[path].get("mode") == "wire"
                    and pb == self.blocks[path].get("instance")):
                # The wire-mode complete arc can refer to this PB's indexed input.
                origin = path
            elif "[" in pb:
                origin = scope + (pb,)
            else:
                origin = scope
                if self.blocks[origin].get("instance").split("[")[0] != pb:
                    raise ValueError(f"bad parent {ref} at {key}")
            key = origin, port, int(n)
        raise ValueError(f"pin cycle at {key}")


def packed(path, arch):
    root = ET.parse(path).getroot()
    clusters = {}
    sinks = defaultdict(list)
    for block in root.findall("block"):
        name = block.get("name")
        if name in clusters:
            raise ValueError(f"duplicate cluster {name}")
        cluster = Cluster(block)
        clusters[name] = cluster
        for port, lane, token in ports(block, ["inputs", "clocks"]):
            if token != "open":
                sinks[token].append(dict(cluster=name, port=port, lane=lane))

    clbs = {}
    for name, cluster in clusters.items():
        if not cluster.root.get("instance").startswith("clb["):
            continue
        errors = []
        fles = []
        for i in range(10):
            block = cluster.blocks[(f"fle[{i}]",)]
            fles.append(dict(slot=i, packed_name=block.get("name"), mode=block.get("mode"),
                             atoms=[], lanes=[], feedback={}))
        # Index actual atom drivers and sinks (including internal-only outputs).
        drivers = {}
        atom_inputs = defaultdict(list)
        for path, block in cluster.blocks.items():
            if not path or block.findall("block") or block.get("name") == "open":
                continue
            slot = int(re.fullmatch(r"fle\[(\d+)\]", path[0])[1])
            atom = dict(name=block.get("name"), path=path, inputs={}, rotation={})
            fles[slot]["atoms"].append(atom)
            for rot in block.findall("inputs/port_rotation_map"):
                atom["rotation"][rot.get("name")] = rot.text.split()
            for port, lane, token in ports(block, ["outputs"]):
                if token != "open":
                    if token in drivers or "->" in token:
                        errors.append(f"ambiguous primitive driver {token}")
                    drivers[token] = (slot, path, port, lane)
            for port, lane, token in ports(block, ["inputs", "clocks"]):
                if token == "open":
                    continue
                try:
                    net, terminal, _ = cluster.trace(path, port, lane)
                    atom["inputs"][f"{port}[{lane}]"] = net
                    if terminal[0]:
                        atom_inputs[net].append(dict(atom=atom["name"], path=path, port=port, lane=lane))
                except (ValueError, KeyError, AttributeError) as exc:
                    errors.append(f"atom {path}.{port}[{lane}]: {exc}")

        for net, inputs in atom_inputs.items():
            if net not in drivers:
                errors.append(f"unknown feedback driver {net}")
            else:
                fles[drivers[net][0]]["feedback"][net] = inputs

        for port, opin, token in ports(cluster.root, ["outputs"]):
            if token == "open":
                continue
            try:
                net, terminal, chain = cluster.trace((), port, opin)
                slot, path, out_port, out_lane = drivers[net]
                if terminal != (path, out_port, out_lane):
                    raise ValueError("driver path disagrees with atom")
                pair = arch["pairs"][slot]
                lane = pair.index(opin)
                if chain[1] != ((f"fle[{slot}]",), "out_routing", lane):
                    raise ValueError("packed lane disagrees with architecture direct")
                fles[slot]["lanes"].append(dict(net=net, opin=opin, lane=lane,
                                                atom=cluster.blocks[path].get("name"), binding=chain))
            except (ValueError, KeyError, AttributeError) as exc:
                errors.append(f"{port}[{opin}] {token}: {exc}")
        # Every primitive driver with an external input pin must have an O binding.
        external = {net for net in drivers if net in sinks}
        bound = {l["net"] for f in fles for l in f["lanes"]}
        if external - bound:
            errors.append(f"unbound external drivers {sorted(external-bound)}")
        clbs[name] = dict(fles=fles, errors=errors, atom_driver_nets=sorted(drivers))
    return clbs, sinks, set(clusters)


def placement(path):
    rows = {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith(("#", "Netlist_File:", "Array size:")):
            continue
        name, x, y, sub, layer, index = line.split()
        if name in rows or not index.startswith("#"):
            raise ValueError(f"invalid placement {line}")
        rows[name] = dict(xyz=[int(x), int(y), int(layer)], subtile=int(sub), block=int(index[1:]))
    return rows

