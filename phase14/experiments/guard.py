from panel import *
if __name__=='__main__':
    batch([(c,s,g,'guard',24) for s in (1,7) for c in N8 for g in ('n8-sparse','n8-remote','n8-full')])
