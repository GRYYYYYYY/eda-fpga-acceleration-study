import tempfile
import unittest
from pathlib import Path

import xml.etree.ElementTree as ET

from packed import Cluster
from exposure import analyze, masks
from runner import measure

ARCH = dict(pairs={i:[2*i, 2*i+1] for i in range(10)},
            pins={i:dict(side="right" if i < 10 else "bottom", offset=int(i < 6 or 10 <= i < 16))
                  for i in range(20)})
PACK = """<block name="top">
<block name="a" instance="clb[0]">
<outputs><port name="O">fle[0].out_routing[0]-&gt;clbouts1 open</port></outputs>
<block name="f" instance="fle[0]" mode="n2_lut5">
<outputs><port name="out_routing">lut[0].out[0]-&gt;direct open</port></outputs>
<block name="a" instance="lut[0]"><outputs><port name="out">a</port></outputs></block>
<block name="b" instance="lut[1]"><inputs><port name="in">lut[0].out[0]-&gt;mux</port></inputs>
<outputs><port name="out">b</port></outputs></block></block>
{empty}</block>
<block name="l" instance="io[0]"><inputs><port name="outpad">a</port></inputs></block>
<block name="r" instance="io[1]"><inputs><port name="outpad">a</port></inputs></block>
<block name="zero" instance="clb[1]">{all_empty}</block></block>"""
PLACE = """#block x y subtile layer index
a 1 2 0 1 #0
l 3 4 0 1 #1
r 5 6 0 0 #2
zero 3 2 0 1 #3
"""
ROUTE = """Net 4 (a)
Node: 1 SOURCE (1,2,1) Class: 0 Switch: 1
Node: 2 OPIN (1,2,1) Pin: 42 clb.O[2] Switch: 4
Node: 3 CHANY (1,2,0) to (1,6,0) Track: 1 Switch: 5
Node: 4 IPIN (5,6,0) Pad: 1 Switch: 1
Node: 5 SINK (5,6,0) Pad: 0 Switch: -1 Net_pin_index: 2
Node: 2 OPIN (1,2,1) Pin: 42 clb.O[2] Switch: 4
Node: 6 CHANY (1,2,1) to (1,4,1) Track: 2 Switch: 1
Node: 7 IPIN (3,4,1) Pad: 1 Switch: 1
Node: 8 SINK (3,4,1) Pad: 0 Switch: -1 Net_pin_index: 1
"""


class ProbeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        self.net, self.place, self.route = (self.out / f"A.{ext}" for ext in ("net", "place", "route"))
        def empty(start):
            return "".join(f'<block name="open" instance="fle[{i}]"/>' for i in range(start,10))
        self.net.write_text(PACK.format(empty=empty(1), all_empty=empty(0)))
        self.place.write_text(PLACE)
        self.route.write_text(ROUTE)

    def analyze(self):
        return analyze(self.net, self.place, self.route, ARCH)

    def test_mixed_and_rebound(self):
        data = self.analyze()
        s = data["summary"]
        self.assertTrue(s["route_crosscheck_complete"])
        self.assertEqual((s["valid_clbs"], s["crossing_clbs"], s["rebind_nets"]), (2,1,1))
        self.assertEqual(s["internal_feedback_nets"], 1)
        self.assertEqual(s["remote_demand_per_slot"], {0:19, 1:1})
        self.assertEqual(s["by_output_kind"], {"mixed":1})
        record = data["clbs"]["a"]["nets"]["a"]
        self.assertEqual(record["route"]["sinks"][0]["first_crossing"][0]["kind"], "OPIN")
        self.assertIsNone(record["route"]["sinks"][1]["first_crossing"])

    def test_disagreement_and_incomplete_route(self):
        self.route.write_text(ROUTE.replace("(5,6,0)", "(5,6,1)"))
        obs = self.analyze()
        self.assertFalse(obs["summary"]["route_crosscheck_complete"])
        self.assertEqual(obs["independent_route_check"]["packed_only"], ["a"])
        self.route.unlink()
        self.assertEqual(self.analyze()["summary"]["crossing_clbs"], 1)
        self.assertFalse(self.analyze()["summary"]["route_crosscheck_complete"])

    def test_bad_owner_and_missing_placement(self):
        self.net.write_text(self.net.read_text().replace("fle[0].out_routing[0]", "fle[0].out_routing[1]"))
        self.assertFalse(self.analyze()["summary"]["endpoint_coverage_complete"])
        self.place.unlink()
        self.assertEqual(self.analyze()["summary"]["valid_clbs"], 0)

    def test_wire_mode_self_reference(self):
        block = ET.fromstring("""<block instance="fle[0]">
          <inputs><port name="in_A">primary</port></inputs>
          <outputs><port name="out_local">lut5[0].out[0]-&gt;direct</port></outputs>
          <block name="open" instance="lut5[0]" mode="wire">
           <inputs><port name="in">open fle.in_A[0]-&gt;direct</port></inputs>
           <outputs><port name="out">lut5[0].in[1]-&gt;complete:lut5</port></outputs>
          </block></block>""")
        net, terminal, chain = Cluster(block).trace((), "out_local", 0)
        self.assertEqual((net, terminal), ("primary", ((), "in_A", 0)))
        self.assertEqual(len(chain), 4)

    def test_masks(self):
        for s,d,winner in [(6,1,"spread_counterfactual"), (2,3,"stock")]:
            fits = masks([1]*s + [2]*d + [0]*(10-s-d), ARCH)
            self.assertEqual([k for k,v in fits.items() if not v["scalar_miss"]], [winner])

    def test_no_stage_inference_from_file(self):
        obs = measure("Circuit is unroutable with a channel width factor of 300.", self.out, "A", 1)
        self.assertTrue(obs["route_file"])
        self.assertFalse(obs["full_flow_success"])
        self.assertFalse(obs["route_consistency_pass"])
        self.assertIsNone(obs["cpd_ns"])

