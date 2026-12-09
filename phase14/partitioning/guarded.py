"""One-signal guarded reachability through at most one unused LUT in a resident PB."""
from collections import defaultdict
def options(pb,w,visible):
    adj=defaultdict(list)
    for a,b,sw,guards,_ in pb['arcs']:adj[a].append((b,guards))
    source={path+':out[0]':n for n,(path,rot) in w['atoms'].items()}
    signals={**w['banks'],**source}
    def resolve(pin):
        if pin not in signals:
            pred=w['arcs'].get(pin)
            signals[pin]=resolve(pred[0]) if pred else None
        return signals[pin]
    for pin in w['arcs']:resolve(pin)
    answer={}
    for pin,net in source.items():
        # Any occupied pin keeps its original signal. Mode choices are consistent
        # within a path; a wire is the direct input-to-output LUT mode.
        q=[(pin,(),0)];seen=set(q);ends=set()
        for u,selected,wires in q:
            if u.startswith(':O['):
                if int(u[3:-1]) in visible:ends.add(u)
                continue
            for v,guards in adj[u]:
                if signals.get(v) not in (None,net):continue
                added=dict(selected);count=wires
                for path,mode in guards:
                    existing=w['modes'].get(path,added.get(path))
                    if existing is not None and existing!=mode:break
                    if existing is None:added[path]=mode
                else:
                    count+=int(any(mode=='wire' and u.startswith(path+':in[') and v.startswith(path+':out[') for path,mode in guards))
                    if count>1:continue
                    state=(v,tuple(sorted(added.items())),count)
                    if state not in seen:seen.add(state);q.append(state)
        answer[net]=sorted(ends)
    return answer
def unmatched(names,options):
    owners={}
    def assign(n,seen):
        for pin in options[n]:
            if pin in seen:continue
            seen.add(pin)
            if pin not in owners or assign(owners[pin],seen):
                owners[pin]=n;return True
        return False
    return len(names)-sum(assign(n,set()) for n in names)
