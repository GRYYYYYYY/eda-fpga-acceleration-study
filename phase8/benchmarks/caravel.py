"""Inspect independent routed tapeout DEFs and acquire the masters relevant to their supply nets."""

from pathlib import Path
import gzip, re, json
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

repo = "https://raw.githubusercontent.com/efabless/caravel/27cbe49c90ba5362ad52c9968dd98e035c30c74f/"
dest = Path("/tmp/p8-caravel")
dest.mkdir(exist_ok=True)


def get(name):
    p = dest / name
    p.parent.mkdir(exist_ok=True, parents=True)
    if not p.exists():
        p.write_bytes(urlopen(repo + name, timeout=90).read())
    return p


def candidate(name):
    p = get(name)
    s = (gzip.open(p, "rt") if name.endswith(".gz") else p.open()).read()
    section = s.split("\nCOMPONENTS ", 1)[1].split("END COMPONENTS", 1)[0]
    masters = sorted(set(re.findall(r"^\s*-\s+\S+\s+(\S+)", section, re.M)))
    special = (
        s.split("\nSPECIALNETS ", 1)[1].split("END SPECIALNETS", 1)[0]
        if "\nSPECIALNETS " in s
        else ""
    )
    print(
        name,
        "instances",
        section.split(";")[0],
        "masters",
        masters,
        "power nets",
        re.findall(r"^\s*-\s+(\S+)", special, re.M),
        flush=True,
    )
    return masters


if __name__ == "__main__":
    lists = list(map(candidate, ["def/caravel_core.def.gz", "def/caravel.def"]))
    for m in sorted(set(sum(lists, []))):
        if m.startswith("sky130_"):
            continue
        for name in [m, m + "-stub", m + "-openlane"]:
            try:
                get("lef/" + name + ".lef")
                break
            except OSError as e:
                print(name, str(e), flush=True)
    get("LICENSE")

    for m, url in {
        "RAM128": "efabless/caravel_mgmt_soc_litex/503eda0790085712ffef7f4ad8934c7daed3237f/lef/RAM128.lef",
        "sky130_ef_sc_hd__decap_12": "efabless/open_pdks/fa87f8f4bbcc7255b6f0c0fb506960f531ae2392/sky130/custom/sky130_fd_sc_hd/lef/sky130_ef_sc_hd__decap_12.lef",
    }.items():
        (dest / "lef" / f"{m}.lef").write_bytes(
            urlopen("https://raw.githubusercontent.com/" + url).read()
        )
