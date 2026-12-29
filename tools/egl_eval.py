"""Three-valued evaluation. Missing and null facts remain unknown."""

def truth(e,x):
    if isinstance(e,str):
        return x.get(e)
    op,children=next(iter(e.items()))
    a=[truth(v,x) for v in children]
    if op=='NOT':
        return None if a[0] is None else not a[0]
    decisive=op=='ANY'
    return decisive if decisive in a else None if None in a else not decisive

def active(r,x):
    guard=truth(r['when'],x)
    exc=truth(r['unless'],x) if r['unless'] else False
    if guard is False or exc is True:
        return False
    return None if guard is None or exc is None else True

def observations(m,x):
    out={}
    for r in m['rules']:
        if active(r,x):
            key='/'.join(r[k] for k in ('scope','actor','action','mode'))
            out.setdefault(key,[]).append(r['id'])
    return {k:sorted(v) for k,v in out.items()}
