"""Reserve TT02 and TT03 in this order, using their original routed wrapper and exact macro masters."""

from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import os, re, time

revs = {
    "tt02": "90098b825ac7e1bf1a97555da7a55bf656491ef3",
    "tt03": "b2fae94bfc1c06b789efb840b2af60144351be3b",
}


def acquire(name):
    root = Path(os.getenv("P8_SHUTTLE", "/tmp/p8-shuttle")) / name
    base = f"https://raw.githubusercontent.com/TinyTapeout/tinytapeout-{name[-2:]}/{revs[name]}/"

    def fetch(path):
        p = root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            return p
        for i in range(3):
            try:
                p.write_bytes(urlopen(base + path, timeout=60).read())
                return p
            except OSError:
                if i == 2:
                    raise
                time.sleep(1)

    s = fetch("def/user_project_wrapper.def").read_text()
    cs = s.split("\nCOMPONENTS ", 1)[1].split("END COMPONENTS", 1)[0]
    masters = sorted(set(re.findall(r"^\s*-\s+\S+\s+(\S+)", cs, re.M)))
    print(name, cs.split(";")[0], len(masters), flush=True)
    with ThreadPoolExecutor(10) as pool:
        list(
            pool.map(
                fetch,
                ["LICENSE"]
                + ["lef/" + m + ".lef" for m in masters if not m.startswith("sky130_")],
            )
        )


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(acquire, revs))
