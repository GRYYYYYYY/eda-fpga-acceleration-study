from panel import *
if __name__=='__main__':
    import panel
    panel.METHODS=['ml-tc','ml-combined'];path=OUT/'experiments/ml-selected.json'
    if sys.argv[1]=='tune':
        batch([(c,s,'frac-sparse',m,b) for s in (1,7) for c in DEV for m in (panel.METHODS if s==1 else panel.METHODS[::-1]) for b in ((12,24) if s==1 else (24,12))])
        # Independent selection within the same two-schedule development grid.
        old=panel.dump
        def write(_,values):old(path,values)
        panel.dump=write;panel.choose()
    else:
        settings=json.loads(path.read_text())
        batch([(c,s,'frac-sparse',m,settings[m]) for s in (1,7) for c in HIST+HOLD for m in (panel.METHODS if s==1 else panel.METHODS[::-1])])
