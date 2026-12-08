"""Exercise rejection paths without starting VPR or changing the archived data."""
from contextlib import redirect_stdout
import gzip
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from packed_endpoints import Invalid, parse_pack, placement
import replay
from route_trees import binding, validate_routes


class RejectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = EGRESS/"evidence"/"C880-dense-s1"
        def raw(suffix):
            return gzip.decompress((cls.folder/f"C880.{suffix}.gz").read_bytes())
        cls.pack = parse_pack(raw("net"))
        cls.loc = placement(raw("place"), cls.pack)
        cls.route = raw("route")

    def rejects(self, modified):
        with self.assertRaises(Invalid):
            validate_routes(modified, self.pack, self.loc)

    def test_last_net_missing(self):
        self.rejects(self.route.rsplit(b"\nNet ",1)[0])

    def test_last_sink_missing(self):
        self.rejects(self.route.rsplit(b"Node:",1)[0])

    def test_disconnected_branch(self):
        # Recurrence of OPIN 1027 after a leaf in Net 2 is a branch re-entry.
        self.rejects(self.route.replace(b"index: 3\nNode:\t1027", b"index: 3\nNode:\t991027", 1))

    def test_wrong_source_location(self):
        self.rejects(self.route.replace(b"SOURCE (1,1,0)",b"SOURCE (1,1,1)",1))

    def test_sink_class_or_subtile_mismatch(self):
        self.rejects(self.route.replace(b"SINK (1,2,0)  Class: 0", b"SINK (1,2,0)  Class: 1",1))
        self.rejects(self.route.replace(b"SINK (0,2,1)  Pad: 15", b"SINK (0,2,1)  Pad: 12",1))

    def test_unroutable_and_incomplete_cases_keep_primary(self):
        with TemporaryDirectory(dir=replay.HERE) as td:
            out = Path(td)
            (out/"details").mkdir()
            for log,code,expected in [(b"Circuit is unroutable",1,"unroutable"),
                                      (b"VPR succeeded",0,"incomplete_route")]:
                original = replay.checked_raw
                def raw(folder, name, hashes):
                    self.assertFalse(name.endswith(".route"))
                    return log if name == "console.log" else original(folder,name,hashes)
                # The case's original return code is zero. Check the nonzero form separately.
                self.assertEqual(replay.route_status({"returncode":code}, log.decode()),expected)
                with patch.object(replay,"checked_raw",raw):
                    r = replay.evaluate("C880-dense-s1", EGRESS, out)
                self.assertEqual(r["route"]["status"],expected)
                self.assertEqual(r["primary"]["owned"],73)
                self.assertIsNone(r["binding"])

    def test_multiple_opins_excluded_from_witnesses(self):
        rows = {"clb":dict(demands=[0]*10, incomplete=False)}
        ns = {n:dict(driver=dict(cluster="clb",fle=0)) for n in ("m","s")}
        for n in ns:
            ns[n]["scope"] = "local_only"
        ts = {n:dict(pins=dict.fromkeys(pins),scope="local_only",sinks={})
              for n,pins in [("m",(0,2)),("s",(3,))]}
        result, pins = binding(rows,ns,ts)
        self.assertEqual((pins["multi"], result["all"]["counts"]["nets"],
                          result["all"]["counts"]["clbs_witness"]), (1,1,0))

    def test_ff_output_uses_net_name(self):
        xml = b"""<block><block instance="clb[0]" name="cluster"><outputs>
        <port name="O">fle[0].out[0]-&gt;wire</port></outputs>
        <block instance="fle[0]" name="other" mode="registered">
        <outputs><port name="out">ff[0].Q[0]-&gt;mux</port></outputs>
        <block instance="ff[0]" name="reg_atom"><outputs><port name="Q">q_net</port>
        </outputs></block></block></block></block>"""
        pack = parse_pack(xml)
        self.assertEqual(pack.outputs["q_net"],[0])
        self.assertEqual(pack.owners["q_net"][0].primitive,"ff")
        self.assertEqual(pack.owners["q_net"][0].fle,0)


if __name__ == "__main__":
    EGRESS = Path(sys.argv.pop(1))
    unittest.main()
