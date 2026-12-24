import sys, re
sys.path.insert(0, 'work')
from nl import Netlist
nl = Netlist('project/board/netlist.net')
for name in sorted(nl.nets):
    lst = nl.nets[name]
    if name == 'GND':
        continue
    s = ' '.join(f"{r}.{p}" + (f"[{pf}]" if pf else '') + f"({nl.comps[r]['value']})" for r,p,pf,pt in lst)
    print(f"{name}: {s}")
