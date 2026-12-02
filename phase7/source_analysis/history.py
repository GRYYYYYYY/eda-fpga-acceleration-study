"""Read the immutable parent tree and index every report and recorded experiment."""

from pathlib import Path
import csv, hashlib, subprocess

PARENT = "e7fb4b6d6b2cd8f0a994433b92971af348606589"
out = Path(__file__).parent
tree = subprocess.check_output(["git", "ls-tree", "-r", "-z", PARENT]).split(b"\0")
with (
    (out / "previous-tree.tsv").open("w") as f,
    (out / "report-index.tsv").open("w") as g,
):
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    w.writerow(["path", "git_blob"])
    refs = csv.writer(g, delimiter="\t", lineterminator="\n")
    refs.writerow(["report", "sha256", "first_paragraph"])
    for entry in tree:
        if not entry:
            continue
        hdr, raw = entry.split(b"\t", 1)
        path = raw.decode()
        blob = hdr.split()[2].decode()
        w.writerow([path, blob])
        if path.endswith(".md"):
            data = subprocess.check_output(["git", "cat-file", "blob", blob])
            paragraphs = data.decode().split("\n\n")
            refs.writerow(
                [
                    path,
                    hashlib.sha256(data).hexdigest(),
                    next(
                        (
                            p.replace("\n", " ")[:450].rstrip()
                            for p in paragraphs
                            if p and p[0] not in "#|"
                        ),
                        "(table or headings)",
                    ),
                ]
            )
