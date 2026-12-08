import sys
from native import P,run
dev=['ten','C880','alu4','C6288','apex4','cm138a']
held=['misex3','C1355']
if __name__=='__main__':
    names=held if sys.argv[1]=='held' else dev
    for seed in (1,7):
        for c in (names if seed==1 else names[::-1]):
            run('frac',c,seed)
    if sys.argv[1]=='dev':
        for seed in (1,7):run('simple','four',seed)
