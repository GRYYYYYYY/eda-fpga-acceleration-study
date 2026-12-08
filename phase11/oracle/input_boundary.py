"""Bind witness inputs to the receiving pin identities in the native full-access run."""
from collections import defaultdict
from functools import lru_cache
import re

from domain import read_trees
from native import read

@lru_cache(maxsize=4)
def terminals(folder, circuit):
    raw = read(folder / (circuit + '.route.gz'))
    ideal = {n.decode() for n in re.findall(rb'^Net \d+ \((.+?)\): global net connecting:', raw, re.M)}
    ordinary = re.sub(rb'^Net \d+ \([^\n]+\): global net connecting:\n(?:\n|Block [^\n]+\n)*',
                      b'', raw, flags=re.M)
    arrivals = {}
    for signal, trace in read_trees(ordinary).items():
        for node, _, _ in trace:
            if node.kind == 'IPIN' and node.label and node.label.startswith('clb.'):
                key = (node.xyz, ':' + node.label[4:])
                assert arrivals.setdefault(key, (signal, node.rr)) == (signal, node.rr)
    return arrivals, ideal

def bind(fabric, instance, witness, final, arrivals, ideal):
    """Only change predecessors on complete crossbar inputs. Preserve all output paths."""
    by_signal = defaultdict(list)
    for pin, signal in final['banks'].items():
        by_signal[signal].append(pin)
    local = set(instance['atoms']) | set(instance['ff'])
    leave = {signal: pin for pin, signal in witness['opins'].items()}
    pins = {}
    sources = {}
    terminals_used = {}
    for pin, signal in witness['banks'].items():
        if signal in local:
            sources[pin] = witness['arcs'][leave[signal]][0]
            continue
        allowed = [q for q in by_signal[signal] if fabric.g['pins'][q]['direction'] == fabric.g['pins'][pin]['direction']]
        assert allowed, (instance['name'], pin, signal)
        physical = pin if pin in allowed else sorted(allowed)[0]
        sources[pin] = physical
        pins[physical] = signal
        if signal in ideal:
            terminals_used[physical] = 'ideal'
        else:
            net, rr = arrivals[tuple(instance['xyz']), physical]
            assert net == signal
            terminals_used[physical] = rr
    arcs = {}
    for dest, (src, switch) in witness['arcs'].items():
        replacement = sources.get(src, src)
        if replacement != src:
            assert any(b == dest and sw == switch for b, sw, _ in fabric.adj[replacement])
        arcs[dest] = [replacement, switch]
    return dict(witness, banks=pins, arcs=arcs), terminals_used
