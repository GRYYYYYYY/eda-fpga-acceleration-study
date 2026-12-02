"""Additional author, journal and preprint retrieval after the first access pass."""

import hashlib, json, subprocess, concurrent.futures
from pathlib import Path
from urllib.request import Request, urlopen

items = {
    "fastgr": "https://www.cse.cuhk.edu.hk/~byu/papers/J86-TCAD2023-FastGR.pdf",
    "petsc": "https://arxiv.org/pdf/2406.08646",
    "xt": "https://research.nvidia.com/publication/2022-09_xt-praggma-crosstalk-pessimism-reduction-accessible-gpu-gate-level-simulations",
    "pdnsim": "https://openroad.readthedocs.io/en/latest/src/psm/README.html",
    "dgr": "https://wadmes.github.io/cv/raw/DAC24.pdf",
    "vgr": "https://www.cse.cuhk.edu.hk/~byu/papers/C191-ASPDAC2024-VGR.pdf",
    "dynamicgr": "https://www.sciencedirect.com/science/article/pii/S0167926025002731",
    "switch": "https://cecs.uci.edu/~papers/compendium94-03/papers/2000/iccad00/pdffiles/08a_1.pdf",
    "align": "https://cecs.uci.edu/~papers/compendium94-03/papers/1998/iccad98/pdffiles/05a_1.pdf",
    "prima": "https://ieeexplore.ieee.org/document/712097",
    "cugr": "https://www.cse.cuhk.edu.hk/~fyyoung/paper/DAC2020-CUGR.pdf",
}


def get(item):
    k, url = item
    row = dict(key=k, url=url)
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40) as f:
            data = f.read()
        pdf = data.startswith(b"%PDF")
        row.update(
            bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            format="pdf" if pdf else "html",
        )
        if pdf:
            p = Path("/tmp/p7-papers") / (k + ".pdf")
            p.write_bytes(data)
            subprocess.run(["pdftotext", "-layout", p, p.with_suffix(".txt")], check=True)
    except Exception as e:
        row["error"] = str(e)
    return row


with concurrent.futures.ThreadPoolExecutor(8) as pool:
    rows = list(pool.map(get, items.items()))
Path(__file__).with_name("supplement.json").write_text(json.dumps(rows, indent=2) + "\n")
