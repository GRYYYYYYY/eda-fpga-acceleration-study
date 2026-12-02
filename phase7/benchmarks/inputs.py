"""Stage immutable run inputs with portable names and a checksum inventory."""

import os, csv, hashlib
from pathlib import Path

root = Path(os.environ.get("P7_RUN", "/tmp/p7-runs")) / "inputs"
inputs = {}


def add(tag, base, names):
    for n in names:
        p = Path(base) / n
        if not p.is_file():
            raise FileNotFoundError(p)
        inputs[tag + "/" + n] = p


src = Path(os.environ["OR_SRC"])
fs = Path(os.environ["ORFS"])
vtr = Path(os.environ["VTR"])
add(
    "openroad",
    src,
    [
        "LICENSE",
        "src/psm/test/Nangate45/Nangate45.lef",
        "src/psm/test/Nangate45/Nangate45_typ.lib",
        "src/pdn/test/Nangate45/Nangate45.lef",
        "src/pdn/test/nangate_gcd/floorplan.def",
    ]
    + [f"src/psm/test/Nangate45_data/{n}.{e}" for n in ["gcd", "aes"] for e in ["def", "sdc"]]
    + [f"src/psm/test/Vsrc_{n}_vdd.loc" for n in ["gcd", "aes"]],
)
add(
    "openroad",
    src,
    [
        "src/psm/test/" + n
        for n in [
            "asap7/asap7_tech_1x_201209.lef",
            "asap7/asap7sc7p5t_28_R_1x_220121a.lef",
            "asap7/setRC.tcl",
            "asap7_data/fakeram7_256x32.lef",
            "asap7_data/riscv.def",
            "asap7_data/aes_place.def",
            "asap7_data/aes_place.sdc",
            "asap7_data/asap7.lib",
        ]
    ],
)
add(
    "opensta",
    src / "src/sta",
    ["LICENSE"]
    + [
        "examples/" + n
        for n in ["gcd_sky130hd.spef", "sky130hd_tt.lib.gz", "gcd_sky130hd.sdc", "gcd_sky130hd.v"]
    ]
    + ["test/ihp-sg13g2/designs/i2c." + e for e in ["spef", "sdc", "v"]]
    + ["test/ihp-sg13g2/sg13g2_stdcell_typ_" + v + "V_25C.lib" for v in ["1p20", "1p50"]],
)
add(
    "orfs",
    fs,
    [
        "LICENSE_BUILD_RUN_SCRIPTS",
        "flow/platforms/sky130hs/lib/sky130_fd_sc_hs__tt_025C_1v80.lib",
        "flow/platforms/ihp-sg13g2/lib/sg13g2_stdcell_typ_1p20V_25C.lib",
        "flow/platforms/ihp-sg13g2/lib/sg13g2_io_typ_1p2V_3p3V_25C.lib",
    ],
)
add("layouts", os.environ["LAYOUTS"], [f"sky130hs/{n}/routed.odb" for n in ["aes", "ibex"]])
add(
    "vtr",
    vtr,
    [
        "LICENSE.md",
        "vtr_flow/arch/timing/k6_N10_40nm.xml",
        "vtr_flow/benchmarks/blif/alu4.blif",
        "vtr_flow/benchmarks/blif/diffeq.blif",
    ],
)
pdk = Path(os.environ.get("P7_PDK", "/tmp/p7-pdk"))
inv = Path(os.environ.get("P7_INV", "/tmp/p7-device/inv.spice"))
add(
    "pdk",
    pdk,
    [
        str(p.relative_to(pdk))
        for d in ["nfet_01v8", "pfet_01v8_hvt"]
        for p in sorted((pdk / "cells" / d).glob("*"))
        if p.is_file() and ("__tt." in p.name or "__mismatch." in p.name)
    ],
)
inputs["sky130hd/inv.spice"] = inv
import subprocess

licensefile = root / "pdk/LICENSE"
licensefile.parent.mkdir(parents=True, exist_ok=True)
licensefile.write_bytes(subprocess.check_output(["git", "-C", pdk, "show", "HEAD:LICENSE"]))
inputs["pdk/LICENSE"] = licensefile
with Path(__file__).with_name("inputs.tsv").open("w") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["relative_path", "bytes", "sha256"])
    for key, p in sorted(inputs.items()):
        dest = root / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            dest.symlink_to(p.resolve())
        w.writerow([key, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()])
