#!/usr/bin/env python3
"""Parse supplied KiCad S-expressions without modifying the review copy."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
P = ROOT / 'project'

def parse(path):
    text = Path(path).read_text()
    toks = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+', text)
    def one(i=0):
        assert toks[i] == '('
        out=[]; i+=1
        while toks[i] != ')':
            if toks[i]=='(':
                x,i=one(i); out.append(x)
            else:
                t=toks[i]
                if t.startswith('"'):
                    t=bytes(t[1:-1], 'utf8').decode('unicode_escape')
                out.append(t); i+=1
        return out,i+1
    return one()[0]

def kids(x, name): return [v for v in x[1:] if isinstance(v,list) and v and v[0]==name]
def kid(x,name):
    a=kids(x,name); return a[0] if a else None
def val(x,name,default=''):
    a=kid(x,name); return a[1] if a and len(a)>1 else default

def netlist():
    root=parse(P/'board/netlist.net')
    comps={}
    for c in kids(kid(root,'components'),'comp'):
        ref=val(c,'ref')
        comps[ref]={'ref':ref,'value':val(c,'value'),'footprint':val(c,'footprint'),'datasheet':val(c,'datasheet'),'pins':[]}
    netparts=kid(root,'nets')
    nets={}
    for n in kids(netparts,'net'):
        name=val(n,'name'); code=val(n,'code'); nodes=[]
        for nd in kids(n,'node'):
            ref=val(nd,'ref'); pin=val(nd,'pin'); rec={'ref':ref,'pin':pin,'pinfunction':val(nd,'pinfunction'),'pintype':val(nd,'pintype')}
            nodes.append(rec); comps[ref]['pins'].append(dict(rec,net=name,netcode=code))
        nets[name]={'code':code,'nodes':nodes}
    for c in comps.values(): c['pins'].sort(key=lambda p:(not p['pin'].isdigit(),int(p['pin']) if p['pin'].isdigit() else p['pin']))
    return {'components':comps,'nets':nets}

if __name__=='__main__':
    d=netlist(); (ROOT/'work/netlist.json').write_text(json.dumps(d,indent=2))
    with (ROOT/'work/inventory.md').open('w') as f:
        f.write('| Ref | Value | Footprint | Pins |\n|---|---|---|---:|\n')
        for ref in sorted(d['components'],key=lambda x:(re.sub(r'\d+','',x),int(re.search(r'\d+',x).group()))):
            c=d['components'][ref]; f.write(f"| {ref} | {c['value']} | {c['footprint']} | {len(c['pins'])} |\n")
    print(len(d['components']),'components',len(d['nets']),'nets',sum(len(c['pins']) for c in d['components'].values()),'connected pins')
