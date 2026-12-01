import pathlib,random,sys
d=pathlib.Path(sys.argv[1]);d.mkdir()
for name,n,span in [('regular',8192,0),('sparse',8192,500000),('dense',8192,16000),('skew',32768,250000)]:
    rng=random.Random(811); f=(d/(name+'.tsv')).open('w')
    for i in range(n):
        if span:
            x,y=rng.randrange(span),rng.randrange(span)
        else: x,y=(i%128)*400,(i//128)*400
        width=40000 if name=='skew' and i%23==0 else 210
        print(i,i%3+1,x,y,x+width,y+100,file=f)
    f.close()
