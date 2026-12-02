from pathlib import Path
import concurrent.futures, json, os, shlex, shutil, subprocess, sys
from make_patch import materialize

src = Path(os.environ["OR_SRC"])
build = src / "build-cpu-20260909"
out = Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True)
originals = materialize(src, out)
if os.environ.get("P7_SCOPES"):
    from scopes import instrument

    originals.extend(instrument(src, out))
commands = json.loads((build / "compile_commands.json").read_text())
inc = Path(__file__).resolve().parents[1] / "prototypes"


def compile_one(f):
    row = next(r for r in commands if r["file"] == str(f))
    args = shlex.split(row["command"])
    obj = out / (f.name + ".o")
    args[args.index("-o") + 1] = str(obj)
    args[args.index(str(f))] = str(out / f.name)
    subprocess.run(
        args
        + ["-fopenmp", "-I" + str(f.parent), "-I" + str(inc), "-I" + str(inc.parent / "profiling")],
        cwd=out,
        check=True,
    )
    return obj


with concurrent.futures.ThreadPoolExecutor(3) as pool:
    obj = list(pool.map(compile_one, originals))
archives = {}
parts = [("psm.a", obj[:2] + obj[3:4]), ("libFastRoute4.1.a", obj[2:3])]
if len(obj) > 3:
    parts.append(("pdn.a", obj[4:]))
for name, objects in parts:
    old = next(build.rglob(name)).resolve()
    new = out / name
    shutil.copyfile(old, new)
    subprocess.run(["gcc-ar", "r", new, *objects], cwd=out, check=True)
    archives[old] = new
root = build / "src"
link = shlex.split((root / "CMakeFiles/openroad.dir/link.txt").read_text())
for i, a in enumerate(link):
    if i == link.index("-o") + 1:
        link[i] = str(out / "openroad")
    elif a == "-flto=auto":
        link[i] = "-flto=12"
    elif a.endswith((".a", ".o")):
        path = (root / a).resolve()
        link[i] = str(archives.get(path, path))
assert all(str(new) in link for new in archives.values())
subprocess.run(link + ["-fopenmp"], cwd=out, check=True)
