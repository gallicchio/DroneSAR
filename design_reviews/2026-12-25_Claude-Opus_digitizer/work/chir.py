# chirality and pin-1 corner of every multi-pin part: signed area of pad centres in number order (screen coords, y down). For ICs on F.Cu numbered counterclockwise in top view -> with y down area sign negative
from geo import *
import re
for r,f in sorted(FP.items()):
    pp={}
    for q in f['pads']:
        if re.fullmatch(r'\d+',q['num']): pp.setdefault(int(q['num']),(q['x'],q['y']))
    if len(pp)<5: continue
    ks=sorted(pp)[: (len(pp)-1 if any(q['num']==str(max(pp)) and q['w']>1.5 for q in f['pads']) and r[0]=='U' else len(pp))]
    P=[pp[k] for k in ks]
    A=sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)))/2
    print(r,f['layer'],'CCW in top view' if A<0 else 'CW',round(A,1),'pin1 at',P[0],'centre',f['x'],f['y'],'rot',f['r'])
print()
for r in ('U1','U20','U21','U22','U40'):
    ps=[q for q in FP[r]['pads'] if any('Paste' in l for l in q['layers']) and not re.fullmatch(r'\d+',q['num'])]
    print(r,'paste apertures without number',len(ps),[ (q['w'],q['h']) for q in ps][:2], 'area',sum(q['w']*q['h'] for q in ps))
