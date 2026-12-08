"""Tier 1 matching oracle. Invoke with the pinned VTR architecture and output CSV."""
import argparse
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path


def pin_indices(token, port):
    match = re.fullmatch(re.escape(port) + r"\[(\d+)(?::(\d+))?\]", token)
    if not match:
        raise ValueError(f"unexpected pin reference {token}")
    a, b = int(match[1]), int(match[2] or match[1])
    return set(range(min(a, b), max(a, b) + 1))


def read_architecture(path):
    lock = Path(__file__).resolve().parents[1] / "input_lock.json"
    releases = json.loads(lock.read_text())["inputs"]["development"]
    expected, = [digest for name, digest in releases.items() if name.endswith(".xml")]
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("unexpected architecture revision")
    xml = ET.parse(path)
    tile = xml.find(".//tile[@name='clb']/sub_tile")
    assert tile.find("output[@name='O']").attrib == {
        "name": "O", "num_pins": "20", "equivalent": "instance"
    }
    groups = {}
    for direct in xml.findall(".//pb_type[@name='clb']/interconnect/direct"):
        ref = re.fullmatch(r"fle\[(\d+):(\d+)\]\.out_routing", direct.get("input"))
        if ref:
            assert ref[1] == ref[2]
            groups[int(ref[1])] = pin_indices(direct.get("output"), "clb.O")
    assert sorted(groups) == list(range(10))
    assert all(pair == {2*i, 2*i+1} for i, pair in groups.items())
    remote_by_side = {}
    for loc in tile.findall("pinlocations/loc[@layer_offset='1']"):
        pins = set()
        for token in loc.text.split():
            pins.update(pin_indices(token, "clb.O"))
        remote_by_side[loc.get("side")] = pins
    assert {side: len(pins) for side, pins in remote_by_side.items()} == {"right": 6, "bottom": 6}
    # First FLE on each physical side has two accessible lanes in the spread mask.
    # Its four neighbors have one lane each. Hold side and total pin counts fixed.
    spread = {0, 1, 2, 4, 6, 8, 10, 11, 12, 14, 16, 18}
    stock = set.union(*remote_by_side.values())
    return [[len(groups[i] & pins) for i in range(10)] for pins in (stock, spread)]


def feasible(demand, supply):
    owners = {}
    def augment(group, visited):
        for slot, capacity in enumerate(supply):
            if slot in visited or capacity < demand[group]:
                continue
            visited.add(slot)
            if slot not in owners or augment(owners[slot], visited):
                owners[slot] = group
                return True
        return False
    return all(augment(group, set()) for group in range(len(demand)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("architecture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    stock, spread = read_architecture(args.architecture)
    print("Stock access capacities", stock, "spread", spread)
    with args.output.open("x") as out:
        table = csv.writer(out)
        table.writerow(["single", "dual", "demand", "scalar", "stock", "spread"])
        for single in range(11):
            for dual in range(11 - single):
                groups = [1]*single + [2]*dual
                scalar = sum(groups) <= sum(stock)
                answers = []
                for supply in (stock, spread):
                    result = feasible(groups, supply)
                    assert result == feasible(groups[::-1], supply[3:] + supply[:3])
                    # Split every group's demand into fungible single pins.
                    assert feasible([1]*sum(groups), [1]*sum(supply)) == scalar
                    answers.append(result)
                table.writerow([single, dual, sum(groups), int(scalar), *map(int, answers)])


if __name__ == "__main__":
    main()
