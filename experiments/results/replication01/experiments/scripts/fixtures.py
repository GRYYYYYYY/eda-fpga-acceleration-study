"""Capture a dense tile, several partial blocks, and actual OpenRCX words for csim/cosim."""
import collections,pathlib,struct,sys
root=pathlib.Path(__file__).resolve().parents[2]; out=pathlib.Path(sys.argv[1])
with open(next((root/'profiling/raw_results/rc-replay01').glob('aes-trace-*/words.bin')),'rb') as f:
    (out/'words.txt').write_text(''.join(f'{w} {s}\n' for w,s in struct.iter_unpack('<QQ',f.read(256*16))))
bins=collections.defaultdict(list);gap=500;step=8000
for i,line in enumerate((root/'profiling/raw_results/native02/rcx-aes-export-0/boxes.tsv').open()):
    net,l,x,y,u,v=map(int,line.split())
    for a in range(x//step,(u+gap)//step+1):
        for b in range(y//step,(v+gap)//step+1):bins[l,a,b].append((x,y,u,v,net,i))
with (out/'tiles.txt').open('w') as f:
    for (_,a,b),items in sorted(bins.items(),key=lambda it:-len(it[1]))[:3]:
        for i in range(0,len(items),32):
            for j in range(i,len(items),32):
                left,right=items[i:i+32],items[j:j+32]
                print(len(left),len(right),a*step,b*step,step,gap,file=f)
                for rec in left+right: print(*rec,file=f)
