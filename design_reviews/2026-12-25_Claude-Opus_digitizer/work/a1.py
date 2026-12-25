from geo import *
print(x[0], [ (k[0]) for k in x if isinstance(k,list)][:12])
from collections import Counter
print(Counter(k[0] for k in x if isinstance(k,list)))
print('general',kid(x,'general')); print(kid(x,'setup'))
print(len(FP),len(SEG),len(ARC),len(VIA),len(ZON))
print(Counter(f['layer'] for f in FP.values()))
print([r for r,f in FP.items() if f['layer']=='B.Cu'])
# netlist vs pcb
c,n,p=netlist()
bad=0
seen=set()
for r,f in FP.items():
    for q in f['pads']:
        k=(r,q['num'])
        if k in p:
            seen.add(k)
            if p[k][0]!=q['net']: bad+=1; print('DIFF',k,p[k],q['net'])
        elif q['net']: print('extra',k,q['net'])
print('bad',bad,'missing',set(p)-seen, set(c)-set(FP), set(FP)-set(c))
for z in ZON:
    from math import fabs
    def area(P): return abs(sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P))))/2
    print(z['net'],z['layers'],z['name'],z['prio'],'keep' if z['keep'] else '',[ (l,round(area(P),1)) for l,P in z['fill']][:6])
for g in kids(x,'gr_line')+kids(x,'gr_arc')+kids(x,'gr_rect'):
    if kid(g,'layer')[1]=='Edge.Cuts': print(g[0],kid(g,'start')[1:],kid(g,'end')[1:])
