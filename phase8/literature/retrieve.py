"""Document access, exact retrieved bytes and manuscript length without redistributing third-party papers."""

from pathlib import Path
from urllib.request import Request, urlopen
from concurrent.futures import ThreadPoolExecutor
import csv, hashlib, subprocess, os

links = {
    "Spatial merge join": "https://pages.cs.wisc.edu/~dewitt/includes/paradise/spjoin.pdf",
    "R-trees": "https://www.cs.jhu.edu/~misha/ReadingSeminar/Papers/Guttman84.pdf",
    "Corner stitching": "https://www2.eecs.berkeley.edu/Pubs/TechRpts/1983/CSD-83-114.pdf",
    "MacroPlacement": "https://vlsicad.ucsd.edu/Publications/Conferences/412/c412.pdf",
    "SwiftSpatial": "https://arxiv.org/pdf/2309.16520",
    "PETSc DMPlex": "https://petsc.org/release/manual/dmplex/",
    "PETSc COO preallocation": "https://petsc.org/release/manualpages/Mat/MatSetPreallocationCOO/",
    "MFEM table": "https://mfem.org/code-overview/",
    "Magic resistance extraction": "https://opencircuitdesign.com/magic/howto.html",
    "KLayout physical netlist": "https://www.klayout.de/doc-qt5/code/class_LayoutToNetlist.html",
    "SQLite materialization": "https://www.sqlite.org/lang_with.html",
    "OpenROAD PSM": "https://openroad.readthedocs.io/en/latest/src/psm/README.html",
    "Vyges network builder": "https://raw.githubusercontent.com/vyges-tools/extract/487e8f01cc93de56ebef9e22311d9c917b95a305/src/tree.rs",
}


def get(item):
    title, url = item
    try:
        r = urlopen(
            Request(
                url, headers={"User-Agent": "EDA research bibliographic verification"}
            ),
            timeout=50,
        )
        content = r.read()
        code = r.status
        kind = r.headers.get_content_type()
        target = Path("/tmp/p8-literature") / title
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(content)
        pages = ""
        if content.startswith(b"%PDF"):
            text = subprocess.check_output(["pdfinfo", target], text=True)
            pages = next(
                t.split(":")[1].strip()
                for t in text.splitlines()
                if t.startswith("Pages:")
            )
            subprocess.run(
                ["pdftotext", "-layout", target, str(target) + ".txt"], check=True
            )
        return [
            title,
            url,
            code,
            kind,
            len(content),
            hashlib.sha256(content).hexdigest(),
            pages,
        ]
    except Exception as e:
        return [title, url, type(e).__name__ + " " + str(e), "", "", "", ""]


with open("phase8/literature/access.csv", "w") as f, ThreadPoolExecutor(6) as pool:
    w = csv.writer(f)
    w.writerow(["source", "url", "status", "type", "bytes", "sha256", "pages"])
    w.writerows(pool.map(get, links.items()))
