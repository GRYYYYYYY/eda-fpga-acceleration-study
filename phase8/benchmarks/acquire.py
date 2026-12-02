"""Acquire pinned published macro coordinates; selection is independent of IR runtime."""
from pathlib import Path
from urllib.request import urlopen
import hashlib,json,os
root=Path(os.environ.get('P8_INPUT','/tmp/p8-input'));root.mkdir(parents=True,exist_ok=True)
rev='20eddb6b35232e86e6008b9deec8da77633a2f07'
paths={'ariane':'Flows/NanGate45/ariane133/def/ariane133_fp_placed_macros.def','nvdla':'Flows/ASAP7/nvdla/def/NV_NVDLA_partition_c_fp_placed_macros.def','group':'Flows/NanGate45/mempool_group/def/mempool_group_fp_placed_macros.def'}
records={}
for name,path in paths.items():
 url=f'https://raw.githubusercontent.com/TILOS-AI-Institute/MacroPlacement/{rev}/{path}'
 p=root/(name+'.def')
 if not p.exists():p.write_bytes(urlopen(url).read())
 records[name]=dict(url=url,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
Path(__file__).with_name('upstream.json').write_text(json.dumps(records,indent=2)+'\n')
