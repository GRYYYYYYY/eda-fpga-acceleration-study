import os,time,pya
import ctypes
hook=ctypes.CDLL(os.environ['KHOOK']) if 'KHOOK' in os.environ else None
def stage(n,f):
    if hook: hook.profile_begin()
    t=time.perf_counter_ns()
    v=f()
    elapsed=(time.perf_counter_ns()-t)//1000
    if hook: hook.profile_end((n+'.pc').encode())
    print('STAGE',n,elapsed)
    return v
ly=pya.Layout()
if os.environ['ACTION']=='create':
    ly.dbu=1/int(os.environ['DBU'])
    c=ly.create_cell('ROUTES')
    def populate():
        layers={}
        with open(os.environ['BOXES']) as f:
            for line in f:
                _,l,x,y,u,v=map(int,line.split())
                if l not in layers: layers[l]=c.shapes(ly.layer(l,0))
                layers[l].insert(pya.Box(x,y,u,v))
    stage('parse_pack',populate)
    stage('write_gds',lambda:ly.write(os.environ['GDS']))
else:
    stage('read_gds',lambda:ly.read(os.environ['GDS']))
    regs=stage('index_input',lambda:[pya.Region(ly.top_cell().begin_shapes_rec(l)) for l in ly.layer_indexes()])
    print('OBJECTS',sum(r.size() for r in regs))
    regs=stage('merge',lambda:[r.merged() for r in regs])
    gap=int(os.environ['GAP'])
    width=stage('width',lambda:[r.width_check(gap) for r in regs])
    space=stage('space',lambda:[r.space_check(gap) for r in regs])
    def output():
        with open('violations.txt','w') as f:
            for k,group in enumerate([width,space]):
                for i,eps in enumerate(group):
                    for ep in eps.each(): print(k,i,ep,file=f)
    stage('output',output)
    print('PAIRS',sum(r.size() for r in width),sum(r.size() for r in space))
