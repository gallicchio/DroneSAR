from kp import *
import re
c,n,p=netlist()
def key(r): m=re.match(r'([A-Z]+)(\d+)',r); return (m.group(1),int(m.group(2))) if m else (r,0)
def pk(q): m=re.match(r'([A-Z]*)(\d*)',q); return (m.group(1),int(m.group(2) or 0))
for r in sorted(c,key=key):
    pp=sorted([(q,p[(r,q)]) for (rr,q) in p if rr==r],key=lambda t:pk(t[0]))
    if len(pp)>2 and r!='U10':
        print('##',r,c[r]['value'],c[r]['fp'].split(':')[-1],c[r]['fields'].get('LCSC',''),c[r]['fields'].get('MPN',''))
        print('  '+'; '.join(f'{q}/{x[1]}={x[0]}' for q,x in pp))
