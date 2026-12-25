from kp import *
c,n,p=netlist()
print(len(c),len(n))
import re
def key(r): m=re.match(r'([A-Z]+)(\d+)',r); return (m.group(1),int(m.group(2))) if m else (r,0)
for r in sorted(c,key=key):
    pp=[(q,p[(r,q)]) for (rr,q) in p if rr==r]
    if len(pp)<=2: print(r,c[r]['value'],c[r]['fp'].split(':')[-1],' '.join(f'{q}={x[0]}' for q,x in pp), c[r]['fields'].get('LCSC',''))
