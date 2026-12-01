"""Package append-only raw runs; record the checksum of every raw file and dependency."""
import hashlib,json,subprocess,sys
from pathlib import Path
phase=Path(__file__).resolve().parent.parent
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1<<20):h.update(b)
    return h.hexdigest()
def omit(p):
    # Downloadable distribution, generated patched upstream sources and build products.
    return ('magic-install01/pkg/' in p or p.endswith(('.deb','.so','.o','.a')) or '/rcbuild01/build/' in p)
def package(group,dest):
    dest.mkdir(exist_ok=True)
    index=dest/(group+'.jsonl');archive=dest/(group+'.tar.xz')
    paths=[];records=[]
    for p in sorted((phase/'runs'/group).rglob('*')):
        if not p.is_file() or p.is_symlink():continue
        rel=p.relative_to(phase).as_posix()
        included=not omit(rel)
        records.append(dict(path=rel,bytes=p.stat().st_size,sha256=digest(p),included=included))
        if included:paths.append(rel)
    with index.open('x') as f:
        for rec in records:print(json.dumps(rec,sort_keys=True),file=f)
    with archive.open('xb') as f:
        # Bounded compressed shards keep each artifact independently restorable.
        tar=subprocess.Popen(['tar','--no-recursion','--null','-T','-','-cf','-'],cwd=phase,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        xz=subprocess.Popen(['xz','-T2','-1','-c'],stdin=tar.stdout,stdout=f)
        tar.stdout.close();tar.stdin.write(b'\0'.join(x.encode() for x in paths)+b'\0');tar.stdin.close()
        if tar.wait() or xz.wait():raise RuntimeError(group)
    print(group,len(paths),archive.stat().st_size,flush=True)
if __name__=='__main__':
    import concurrent.futures
    dest=phase/'evidence'
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda g:package(g,dest),sys.argv[1:]))
