"""Route on the switch-box graph with a legal identical full-direct placement."""
from flow import P,CACHE,run,read,circuits
def execute(c,s):
    d=P/'results/flows'/f'{c}-{s}-fixed-direct-stock-128'
    pair={ext:read(d/(c+'.'+ext+'.gz')) for ext in ('net','place')}
    return run(c,s,'stock','sb',root=P/'results/alternative',reload=pair)
if __name__=='__main__':
    for s in (1,7):
        for c in (circuits if s==1 else circuits[::-1]):execute(c,s)
