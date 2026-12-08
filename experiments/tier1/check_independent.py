#!/usr/bin/env python3
"""Reproduce P9-EGRESS Tier 1 using the locked XML and Python's standard library."""

import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import platform
import re
import shlex
import sys
import xml.etree.ElementTree as ET


EXPERIMENTS = Path(__file__).resolve().parents[1]
OUTPUT_PORT = re.compile(r"clb\.O\[(\d+):(\d+)\]")
FLE_PORT = re.compile(r"fle\[(\d+):(\d+)\]\.out_routing")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def output_range(token):
    match = OUTPUT_PORT.fullmatch(token)
    check(match, f"Unexpected output port {token}")
    high, low = map(int, match.groups())
    check(high >= low, f"Reversed range {token}")
    return tuple(range(low, high + 1))


def parse_architecture(xml):
    root = ET.fromstring(xml)
    tile = root.find("./tiles/tile[@name='clb']/sub_tile[@name='clb']")
    clb = root.find("./complexblocklist/pb_type[@name='clb']")
    check(tile is not None and clb is not None, "Missing physical or logical CLB")
    site = tile.find("./equivalent_sites/site[@pb_type='clb']")
    check(site is not None and site.get("pin_mapping") == "direct", "Unexpected site mapping")
    for element in (tile, clb):
        output = element.find("./output[@name='O']")
        check(output is not None and output.get("num_pins") == "20"
              and output.get("equivalent") == "instance", "Unexpected CLB output port")
    fle = clb.find("./pb_type[@name='fle'][@num_pb='10']")
    check(fle is not None and fle.find("./output[@name='out_routing'][@num_pins='2']")
          is not None, "Expected ten FLEs with two routing outputs each")

    locations = {}
    for loc in tile.findall("./pinlocations[@pattern='custom']/loc"):
        for token in (loc.text or "").split():
            if token.startswith("clb.O"):
                for pin in output_range(token):
                    check(pin not in locations, f"Repeated physical location of O[{pin}]")
                    locations[pin] = (loc.attrib["side"], int(loc.get("layer_offset", "0")))
    check(set(locations) == set(range(20)), "Incomplete CLB O location map")
    for pin, (side, offset) in locations.items():
        check(side == ("right" if pin < 10 else "bottom"), f"Unexpected side of O[{pin}]")
        check(offset == int(pin % 10 < 6), f"Unexpected offset of O[{pin}]")

    owners = {}
    for edge in clb.findall("./interconnect/*"):
        target = edge.attrib["output"]
        if "clb.O" in target:
            source = FLE_PORT.fullmatch(edge.attrib["input"])
            check(edge.tag == "direct" and source and source[1] == source[2],
                  f"Expected direct from one FLE to {target}")
            slot = int(source[1])
            pair = output_range(target)
            check(slot not in owners and pair == (2 * slot, 2 * slot + 1),
                  f"Unexpected ownership at FLE {slot}: {target}")
            owners[slot] = pair
    check(set(owners) == set(range(10)), "Incomplete FLE direct map")
    pairs = [owners[slot] for slot in range(10)]
    return pairs, locations


def capacities(pairs, remote):
    return tuple(sum(pin in remote for pin in pair) for pair in pairs)


def slot_search(caps):
    """Enumerate assignments one physical slot at a time, merging equal prefix counts."""
    reachable = {(0, 0)}
    for capacity in caps:
        extended = set()
        for singles, duals in reachable:
            for demand in range(capacity + 1):
                extended.add((singles + (demand == 1), duals + (demand == 2)))
        reachable = extended
    return reachable


def matches(demands, caps):
    """Assign each FLE (including zero-demand FLEs) by an augmenting path."""
    occupant = [None] * len(caps)

    def place(fle, visited):
        for slot, capacity in enumerate(caps):
            if slot in visited or demands[fle] > capacity:
                continue
            visited.add(slot)
            if occupant[slot] is None or place(occupant[slot], visited):
                occupant[slot] = fle
                return True
        return False

    return all(place(fle, set()) for fle in range(len(demands)))


def free_pins_fit(demands, remote):
    """Allocate distinct physical pins from a single pool, ignoring slot ownership."""
    available = iter(sorted(remote))
    return all(next(available, None) is not None for demand in demands for _ in range(demand))


def check_relabelings(pairs, remote, baseline):
    """Move whole pin pairs to all distinguishable slot orders of each two-class mask."""
    caps = capacities(pairs, remote)
    check(len(set(caps)) == 2, "Expected two capacity classes per mask")
    high = max(caps)
    high_slots = [pair for pair, cap in zip(pairs, caps) if cap == high]
    low_slots = [pair for pair, cap in zip(pairs, caps) if cap != high]
    checked = set()
    for high_positions in combinations(range(len(caps)), len(high_slots)):
        highs, lows = iter(high_slots), iter(low_slots)
        renamed = set()
        for position, new_pair in enumerate(pairs):
            old_pair = next(highs) if position in high_positions else next(lows)
            for old_pin, new_pin in zip(old_pair, new_pair):
                if old_pin in remote:
                    renamed.add(new_pin)
        new_caps = capacities(pairs, renamed)
        check(new_caps not in checked and len(renamed) == len(remote), "Invalid relabeling")
        check(slot_search(new_caps) == baseline, f"Slot relabeling changed feasibility: {new_caps}")
        checked.add(new_caps)
    return len(checked)


def run(pairs, locations):
    stock = {pin for pin, (_, offset) in locations.items() if offset == 1}
    # One dual on each side. Give every other slot its lower-numbered pin.
    spread = {pair[0] for pair in pairs} | {pairs[0][1], pairs[5][1]}
    masks = {"stock": stock, "spread": spread}
    states = [(s, d) for s in range(11) for d in range(11 - s)]
    rows = {(s, d): dict(singles=s, duals=d, total=s + 2*d, scalar=int(s + 2*d <= 12))
            for s, d in states}
    check(len(rows) == 66, "Incomplete state enumeration")

    for name, remote in masks.items():
        caps = capacities(pairs, remote)
        expected = (6, 0, 4) if name == "stock" else (2, 8, 0)
        check(tuple(caps.count(n) for n in (2, 1, 0)) == expected and len(remote) == 12,
              f"Unexpected {name} supply")
        reachable = slot_search(caps)
        orders = check_relabelings(pairs, remote, reachable)
        misses = 0
        for (s, d), row in rows.items():
            demands = [0] * (len(pairs) - s - d) + [1] * s + [2] * d
            assignment = (s, d) in reachable
            matching = matches(demands, caps)
            thresholds = d <= caps.count(2) and s + d <= sum(c > 0 for c in caps)
            free = free_pins_fit(demands, remote)
            check(assignment == matching == thresholds, f"{name} disagreement at {(s, d)}")
            check(free == row["scalar"] and (not assignment or free),
                  f"{name} free-pin/scalar disagreement at {(s, d)}")
            miss = bool(row["scalar"]) and not assignment
            for method, value in (("slot", assignment), ("matching", matching),
                                  ("thresholds", thresholds), ("free_pins", free), ("miss", miss)):
                row[f"{name}_{method}"] = int(value)
            misses += miss
        print(f"{name}: pins={sorted(remote)}, slot capacities={caps}")
        print(f"{name}: {len(rows)} states, {len(reachable)} feasible, "
              f"{misses} scalar misses, {orders} distinct slot orders passed")

    for state, expected in [((6, 1), (0, 1)), ((2, 3), (1, 0))]:
        row = rows[state]
        results = (row["stock_slot"], row["spread_slot"])
        check(row["total"] == 8 and row["scalar"] and results == expected,
              f"Mixed equal-demand reversal failed at {state}")
        print(f"mixed (singles, duals)={state}, total=8, stock={results[0]}, spread={results[1]}")
    return list(rows.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path, help="upstream limited-OPIN architecture")
    parser.add_argument("--output", type=Path, required=True, help="write all states as CSV")
    args = parser.parse_args()
    print("start_utc", datetime.now(timezone.utc).isoformat())
    print("cwd", Path.cwd())
    print("command", shlex.join([sys.executable, *sys.argv]))
    print("python", platform.python_version())
    lock_path = EXPERIMENTS / "input_lock.json"
    for path in [Path(__file__), lock_path, EXPERIMENTS / "PREREGISTRATION.md",
                 EXPERIMENTS / "PROTOCOL_ADDENDUM.md"]:
        print("sha256", sha256(path.read_bytes()).hexdigest(), path.name)
    lock = json.loads(lock_path.read_bytes())
    print("upstream", lock["upstream"], lock["revision"])
    arch_key, = (key for key in lock["inputs"]["development"] if key.endswith(".xml"))
    xml = args.xml.read_bytes()
    digest = sha256(xml).hexdigest()
    print("arch_sha256", digest, args.xml.resolve())
    check(digest == lock["inputs"]["development"][arch_key], "Architecture hash mismatch")
    pairs, locations = parse_architecture(xml)
    for side, offset in sorted(set(locations.values())):
        pins = sorted(pin for pin, loc in locations.items() if loc == (side, offset))
        print(f"clb.O {side}, layer_offset={offset}: {pins}")
    print("ascending FLE index -> clb.O pin pairs:", pairs)
    rows = run(pairs, locations)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("csv_sha256", sha256(args.output.read_bytes()).hexdigest(), args.output)
    print("PASS", datetime.now(timezone.utc).isoformat())


if __name__ == "__main__":
    main()
