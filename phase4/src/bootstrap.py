"""Fetch exact binary, headers and binding generator into a fresh user-owned directory."""
import hashlib, io, json, sys, tarfile, urllib.request, zipfile
from pathlib import Path
if sys.version_info[:2]!=(3,10):raise SystemExit('Use CPython 3.10 on x86_64 Linux for this recorded wheel.')
root=Path(sys.argv[1]);root.mkdir()
artifacts=[
 ('klayout','0.30.5','klayout-0.30.5.tar.gz','579e4eecd763c3760e85ef0e2ac1dcc05878413e7649cacfe75eb8c0d3f8e207','src'),
 ('klayout','0.30.5','klayout-0.30.5-cp310-cp310-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl','b4acb73b1097b4c207ecd617370bb4adbb2d0e31cb446704e3af921f5051675c','wheel'),
 ('pybind11','2.13.6','pybind11-2.13.6-py3-none-any.whl','237c41e29157b962835d356b370ededd57594a26d5894a795960f0047cb5caf5','binding')]
for name,ver,file,sha,target in artifacts:
    meta=json.load(urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{ver}/json'))
    link=next(u['url'] for u in meta['urls'] if u['filename']==file)
    data=urllib.request.urlopen(link).read()
    if hashlib.sha256(data).hexdigest()!=sha:raise ValueError('download hash mismatch '+file)
    if file.endswith('gz'):
        with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as arc:
            for member in arc:
                path=Path(member.name)
                if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):raise ValueError(member.name)
                arc.extract(member,root/target)
    else:
        with zipfile.ZipFile(io.BytesIO(data)) as arc:arc.extractall(root/target)
    print(sha,file)
