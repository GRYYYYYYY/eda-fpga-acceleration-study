"""Parse the explicit distributed networks in the two SPEF fixtures."""

from collections import defaultdict
from pathlib import Path
import numpy as np


def parse(path):
    nets = {}
    owner = {}
    caps = defaultdict(lambda: defaultdict(float))
    unit = {}
    names = {}
    section = None
    for line in Path(path).read_text().splitlines():
        s = line.split()
        if not s:
            continue
        k = s[0]
        if k in ("*R_UNIT", "*C_UNIT"):
            unit[k] = s[1:]
        if k == "*NAME_MAP":
            section = "map"
            continue
        if k == "*D_NET":
            name = s[1]
            net = nets[name] = dict(driver=[], sink=[], r=[], g=[], nodes=set())
            section = None
            continue
        if k in ("*CONN", "*CAP", "*RES", "*END"):
            section = k
            continue
        if section == "map" and k[1:].isdigit():
            names[k] = s[1]
        elif section == "*CONN" and k in ("*I", "*P"):
            pin, io = s[1:3]
            if (k, io) in (("*I", "O"), ("*P", "I")):
                net["driver"].append(pin)
            elif (k, io) in (("*I", "I"), ("*P", "O")):
                net["sink"].append(pin)
            net["nodes"].add(pin)
        elif section == "*CAP" and k.isdigit():
            value = float(s[-1])
            if len(s) == 3:
                net["g"].append((s[1], value))
                net["nodes"].add(s[1])
            elif value > 0:
                caps[tuple(sorted(s[1:3]))][name] += value
        elif section == "*RES" and k.isdigit():
            i, j = s[1:3]
            net["r"].append((i, j, float(s[-1])))
            net["nodes"].update((i, j))
    if unit != {"*C_UNIT": ["1", "PF"], "*R_UNIT": ["1", "OHM"]}:
        raise ValueError(unit)
    for name, net in nets.items():
        for node in net["nodes"]:
            if owner.setdefault(node, name) != name:
                raise ValueError("ambiguous SPEF owner")
    neighbors = defaultdict(set)
    cc = []
    unowned = 0
    mirror = 0
    for (i, j), sides in caps.items():
        if i not in owner or j not in owner:
            unowned += 1
            continue
        v = list(sides.values())
        if not np.allclose(v, v[0], rtol=1e-8, atol=1e-14):
            raise ValueError((i, j, sides))
        mirror += len(v) > 1
        ni, nj = owner[i], owner[j]
        if ni != nj:
            neighbors[ni].add(nj)
            neighbors[nj].add(ni)
        cc.append((i, j, v[0]))

    def eligible(n):
        net = nets[n]
        return (
            len(net["driver"]) == 1
            and 2 <= len(net["nodes"]) <= 80
            and all(v > 0 for _, _, v in net["r"])
        )

    valid = sorted(
        (
            n
            for n in nets
            if eligible(n)
            and nets[n]["sink"]
            and 1 <= len(neighbors[n]) <= 5
            and all(eligible(a) for a in neighbors[n])
        ),
        key=lambda n: (-len(neighbors[n]), n),
    )
    selected = [
        valid[i] for i in np.unique(np.linspace(0, len(valid) - 1, min(8, len(valid)), dtype=int))
    ]
    models = []
    for n in selected:
        group = [n] + sorted(neighbors[n])
        pins = sorted(set.union(*(nets[v]["nodes"] for v in group)))
        idx = {p: k for k, p in enumerate(pins)}
        res = []
        cap = []
        drivers = []
        for a in group:
            drivers.append(idx[nets[a]["driver"][0]])
            res.extend((idx[i], idx[j], v) for i, j, v in nets[a]["r"] if i != j)
            cap.extend((idx[i], -1, v) for i, v in nets[a]["g"] if v > 0)
            cap.extend((idx[i], -1, 0.002) for i in nets[a]["sink"])
        for i, j, v in cc:
            if i in idx or j in idx:
                cap.append((idx.get(i, -1), idx.get(j, -1), v))
        models.append(
            dict(
                net=n,
                name=names.get(n, n),
                group=group,
                pins=pins,
                drivers=drivers,
                receive=idx[sorted(nets[n]["sink"])[0]],
                r=res,
                c=cap,
            )
        )
    return models, dict(
        nets=len(nets),
        nodes=len(owner),
        couplings=len(cc),
        mirror_pairs=mirror,
        unowned=unowned,
        eligible=len(valid),
    )
