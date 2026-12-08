"""Read VPR XML independently, using the net at the output of each primitive."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
import re
import xml.etree.ElementTree as ET


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def pb_type(block):
    return block.get("instance").split("[")[0]


def port_bits(block, direction):
    for port in block.findall(f"{direction}/port"):
        for index, token in enumerate((port.text or "").split()):
            if token != "open":
                yield port.get("name"), index, token


def unique(items, what):
    items = list(items)
    require(len(items) == 1, f"{what}: expected one, got {len(items)}")
    return items[0]


@dataclass(frozen=True)
class Driver:
    cluster: str
    fle: int
    mode: str
    primitive: str
    path: str


@dataclass
class Pack:
    clusters: dict = field(default_factory=dict)
    owners: dict = field(default_factory=lambda: defaultdict(list))
    sources: dict = field(default_factory=lambda: defaultdict(list))
    sinks: dict = field(default_factory=lambda: defaultdict(list))
    outputs: dict = field(default_factory=lambda: defaultdict(list))
    feedback: set = field(default_factory=set)
    via_cluster_input: set = field(default_factory=set)
    sink_ports: dict = field(default_factory=lambda: defaultdict(list))


def parse_pack(raw):
    root = ET.fromstring(raw)
    pack = Pack()
    parent = {child: block for block in root.iter("block") for child in block.findall("block")}
    ref = re.compile(r"([\w-]+(?:\[\d+\])?)\.([\w-]+)(?:\[(\d+)\])?")

    @lru_cache(None)
    def resolve(block, direction, port, bit):
        words = unique((p for p in block.findall(f"{direction}/port") if p.get("name") == port),
                       f"{block.get('instance')}.{port}").text.split()
        require(bit < len(words) and words[bit] != "open", f"unconnected {port}[{bit}]")
        token = words[bit]
        if "->" not in token:
            return token, (parent.get(block) is root and direction != "outputs")
        match = ref.fullmatch(token.split("->")[0])
        require(match, f"unknown packed reference {token}")
        target, name, index = match.groups()
        scope = block if direction == "outputs" else parent[block]
        if target in (scope.get("instance"), pb_type(scope)):
            src = scope
            section = unique((d for d in ("inputs", "clocks") if any(
                p.get("name") == name for p in src.findall(f"{d}/port"))), f"parent port {token}")
        else:
            src = unique((ch for ch in scope.findall("block") if
                          target in (ch.get("instance"), pb_type(ch))), f"child {token}")
            section = "outputs"
        return resolve(src, section, name, int(index or 0))

    for cluster in root.findall("block"):
        cname = cluster.get("name")
        require(cname not in pack.clusters, f"duplicate cluster {cname}")
        ctype = pb_type(cluster)
        pack.clusters[cname] = ctype
        for direction in ("inputs", "clocks"):
            for port, _, token in port_bits(cluster, direction):
                require("->" not in token, f"unrecognized cluster input {token}")
                pack.sinks[token].append(cname)
                pack.sink_ports[token].append((cname, port))
        for port, bit, _ in port_bits(cluster, "outputs"):
            net, _ = resolve(cluster, "outputs", port, bit)
            pack.sources[net].append(cname)
            if ctype == "clb":
                require(port == "O" and 0 <= bit < 20, f"unexpected CLB output {port}[{bit}]")
                pack.outputs[net].append(bit)
        if ctype != "clb":
            continue
        for fle in cluster.findall("block"):
            if pb_type(fle) != "fle" or fle.get("name") == "open":
                continue
            index = int(re.fullmatch(r"fle\[(\d+)\]", fle.get("instance"))[1])
            require(0 <= index < 10, f"unexpected FLE {index}")
            for leaf in fle.iter("block"):
                if leaf.findall("block") or leaf.get("name") == "open":
                    continue
                path = []
                node = leaf
                while node is not cluster:
                    path.append(node.get("instance"))
                    node = parent[node]
                for _, _, token in port_bits(leaf, "outputs"):
                    if "->" in token:  # internal forwarding is not an atom driver
                        continue
                    pack.owners[token].append(Driver(cname, index, fle.get("mode"),
                                                     pb_type(leaf), "/".join(reversed(path))))
                for direction in ("inputs", "clocks"):
                    for port, bit, _ in port_bits(leaf, direction):
                        net, exterior = resolve(leaf, direction, port, bit)
                        consumers = pack.via_cluster_input if exterior else pack.feedback
                        consumers.add((cname, net))
    return pack


def placement(raw, pack):
    locations = {}
    for line in raw.decode().splitlines():
        data = line.split("#")[0].split()
        if not data or data[0] in ("Netlist_File:", "Array"):
            continue
        require(len(data) == 5, f"unknown placement record {line!r}")
        name, x, y, subtile, layer = data
        require(name not in locations, f"duplicate placement {name}")
        locations[name] = tuple(map(int, (x, y, layer, subtile)))
    require(set(locations) == set(pack.clusters), "placement and packed block sets differ")
    require(len(set(locations.values())) == len(locations), "multiple blocks in one placed slot")
    return locations


def endpoint_scope(src_layer, sink_layers):
    layers = set(sink_layers)
    require(layers, "net has no sink layer")
    if layers == {src_layer}:
        return "local_only"
    return "mixed" if src_layer in layers else "remote_only"


def primary(pack, loc):
    rows = {}
    nets = {}
    missing = []
    for name, ctype in pack.clusters.items():
        if ctype == "clb":
            rows[name] = dict(xyl=loc[name][:3], demands=[0] * 10, incomplete=False)
    external = set(pack.outputs) | (pack.owners.keys() & pack.sinks.keys())
    for net in sorted(external):
        pins = pack.outputs.get(net, [])
        sources = set(pack.sources[net])
        owners = pack.owners.get(net, [])
        if (not pins or len(owners) != 1 or len(sources) != 1 or owners[0].cluster not in sources
                or not pack.sinks.get(net)):
            missing.append(dict(net=net, sources=sorted(sources), owners=[vars(o) for o in owners],
                                sinks=len(pack.sinks.get(net, []))))
            for cluster in (sources | {o.cluster for o in owners}) & rows.keys():
                rows[cluster]["incomplete"] = True
            continue
        driver = owners[0]
        row = rows[driver.cluster]
        sink_names = pack.sinks[net]
        scope = endpoint_scope(row["xyl"][2], (loc[s][2] for s in sink_names))
        if scope != "local_only":
            row["demands"][driver.fle] += 1
        nets[net] = dict(driver=vars(driver), packed_pins=pins, scope=scope,
                         internal_use=(driver.cluster, net) in pack.feedback,
                         source_cluster_reentry=(driver.cluster, net) in pack.via_cluster_input,
                         sinks=sorted(sink_names), sink_xyl=[loc[s][:3] for s in sorted(sink_names)])
    qualified = []
    for name, row in sorted(rows.items()):
        counts = Counter(row["demands"])
        if counts.keys() - {0, 1, 2}:
            row["incomplete"] = True
            missing.append(dict(cluster=name, excess_group_size=row["demands"]))
        if row["incomplete"]:
            continue
        singles, duals = counts[1], counts[2]
        scalar = singles + 2 * duals <= 12
        row.update(singles=singles, duals=duals, scalar=scalar,
                   stock=duals <= 6 and singles + duals <= 6,
                   spread=duals <= 2 and singles + duals <= 10)
        qualified.append(row)
    scope_counts = Counter(n["scope"] for n in nets.values())
    return rows, nets, dict(
        clbs=len(rows), qualified_clbs=len(qualified),
        crossing_clbs=sum(any(row["demands"]) for row in qualified),
        single_demand_groups=sum(r["singles"] for r in qualified),
        dual_demand_groups=sum(r["duals"] for r in qualified),
        scalar_fail=sum(not r["scalar"] for r in qualified),
        stock_fail=sum(not r["stock"] for r in qualified),
        spread_fail=sum(not r["spread"] for r in qualified),
        stock_scalar_miss=sum(r["scalar"] and not r["stock"] for r in qualified),
        spread_scalar_miss=sum(r["scalar"] and not r["spread"] for r in qualified),
        external_clb_nets=len(external), owned=len(nets), unresolved=missing,
        internal_use_on_observed=sum(n["internal_use"] for n in nets.values()),
        source_cluster_reentry=sum(n["source_cluster_reentry"] for n in nets.values()),
        internal_only=sum(net not in pack.outputs and (o.cluster, net) in pack.feedback
                          for net, owners in pack.owners.items() for o in owners),
        **{scope:scope_counts[scope] for scope in ("local_only", "mixed", "remote_only")})
