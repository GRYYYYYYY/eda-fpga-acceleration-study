"""Fetch the macro authors' technology, LEF and Liberty used with the published DEFs."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import os

root = Path(os.environ.get("P8_INPUT", "/tmp/p8-input"))
rev = "20eddb6b35232e86e6008b9deec8da77633a2f07"
names = [
    "LICENSE",
    "Enablements/ASAP7/lef/asap7_tech_1x_201209.lef",
    "Enablements/ASAP7/lef/asap7sc7p5t_27_R_1x_201211.lef",
    "Enablements/NanGate45/lef/NangateOpenCellLibrary.tech.lef",
    "Enablements/NanGate45/lef/NangateOpenCellLibrary.macro.mod.lef",
]
for tech, masters in [
    (
        "NanGate45",
        ["fakeram45_" + x for x in ["256x16", "256x32", "64x64", "128x32", "128x256"]],
    ),
    ("ASAP7", ["sram_asap7_64x256_1rw"]),
]:
    for m in masters:
        for ext in ["lef", "lib"]:
            names.append(f"Enablements/{tech}/{ext}/{m}.{ext}")


def fetch(n):
    dest = root / n
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        dest.write_bytes(
            urlopen(
                f"https://raw.githubusercontent.com/TILOS-AI-Institute/MacroPlacement/{rev}/{n}"
            ).read()
        )


with ThreadPoolExecutor(6) as pool:
    list(pool.map(fetch, names))
