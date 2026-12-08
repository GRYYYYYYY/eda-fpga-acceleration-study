"""Corrupt independent physical assignments on the saturated control."""
import copy,sys
from native import P
sys.path.insert(0,str(P/'oracle'))
from domain import Fabric,cases
from checker import verify,refute
from solver import capacity
f=Fabric('frac');i,w,_=next(iter(cases('frac','ten',1).values()))
def reject(name,fn):
    try:fn()
    except (ValueError,KeyError,AssertionError,StopIteration):print(name,'rejected');return
    raise AssertionError('accepted mutation '+name)
for kind in ('INIT','pin rotation','open arc','atom lost','binding','site collision','mode'):
    v=copy.deepcopy(w);n=next(iter(v['atoms']));p=v['atoms'][n][0]
    if kind=='INIT':v['init'][n]=hex(int(v['init'][n],16)^1)
    if kind=='pin rotation':v['atoms'][n][1][0]=None
    if kind=='open arc':v['arcs'].pop(p+':in[0]')
    if kind=='atom lost':v['atoms'].pop(n)
    if kind=='binding':v['opins'][next(iter(v['opins']))]='bad'
    if kind=='site collision':v['atoms'][n][0]=list(v['atoms'].values())[1][0]
    if kind=='mode':v['modes'][p.rpartition('/')[0]]='wire'
    reject(kind,lambda:verify(f.g,i,v,f.mask['direct']))
reject('inaccessible OPIN',lambda:verify(f.g,i,w,f.mask['sparse']))
cert=capacity(f,i,f.mask['sparse'])
reject('false mode refutation under full access',lambda:refute(f,i,f.mask['direct'],cert))
