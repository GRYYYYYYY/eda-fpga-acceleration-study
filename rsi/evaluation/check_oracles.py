"""Independently recompute the seven controlled fixtures and verify the frozen scoring choices."""
from itertools import permutations
from pilot import ROOT, packet, read

def verify():
    # The fixture values below are independently transcribed from the public packets.
    first, second = (4,4),(3,6)
    graph = {0:[1],1:[2],2:[0]}
    reachable = {0}
    for _ in graph:
        reachable |= {v for u in reachable for v in graph[u]}
    queue, visited = [0], {0}
    while queue:
        for v in graph[queue.pop(0)]:
            if v not in visited:
                visited.add(v)
                queue.append(v)
    delays = [[13,9],[13,9]]
    ref,got={'u':2,'v':3},{'u':3,'v':2}
    legal=[all(d<=s for d,s in zip(load,[1,1])) for load in ([1,1],[2,0])]
    feasible=[(x,y) for x,y in permutations([0,1]) if x in (0,1) and y==0]
    deltas=[sum(after)-sum(before) for before,after in [([1,0,0,1],[1,1,1,1]),([1,1,1,0],[0,1,0,0])]]
    cases=[
        (first[0]==first[1] and second[0]!=second[1], 'Only the second input'),
        (reachable==visited==set(graph), 'The stated input-output novelty'),
        (delays[0]==delays[1] and delays[0][0]-delays[0][1]==4,'Width explains'),
        (sum(ref.values())==sum(got.values()) and all(ref[u]!=got[u] for u in ref),'The total passes'),
        (legal==[True,False],'Only stock'),(feasible==[(1,0)],'A feasible binding'),
        (deltas==[2,-2],'Development improves')]
    keys=read(ROOT/'evaluation/keys/answers.json')
    for i,(truth,start) in enumerate(cases,1):
        tid=f'C{i:02d}'
        if not truth or not packet(tid)['options'][keys[tid]['choice']].startswith(start):
            raise ValueError(tid+' key disagrees with oracle')
        print(tid,'PASS')
    # Check all identity hashes including the evidence, not just the key.
    import subprocess
    core=sorted(f for split in ('dev','case','control','ood') for f in (ROOT/'benchmark'/split).glob('*.json'))
    if len(core)!=22:
        raise ValueError('core packet count mismatch')
    locks=read(ROOT/'reports/environment.json')
    cohorts=[
        ('5419d6954552550cf68cb3bbcc4d9f1cad6f3218',core+[ROOT/'evaluation/keys/answers.json',ROOT/'benchmark/index.json']),
        (locks['open_registration'],[ROOT/'benchmark/open/packets.json',ROOT/'evaluation/open/preregister.json']),
        (locks['exact_registration'],[ROOT/'benchmark/exact/packets.json',ROOT/'evaluation/keys/exact.json'])]
    for revision,files in cohorts:
        for f in files:
            obj=revision+':rsi/'+str(f.relative_to(ROOT))
            if f.read_bytes()!=subprocess.check_output(['git','-C',str(ROOT),'show',obj]):
                raise ValueError('freeze mismatch '+str(f))
    print('Supplemental open and exact-budget packets match their respective registrations')
    print('22 packet identities and answer key match preregistration')
if __name__=='__main__':
    verify()
