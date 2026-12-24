import sys, re
sys.path.insert(0, 'work')
from nl import Netlist
from walk import pinname, is_twopin, RAILS
nl = Netlist('project/board/netlist.net')
def key(r):
    m = re.match(r'([A-Za-z_]+)(\d+)', r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)
for ref in sorted(nl.comps, key=key):
    if is_twopin(nl, ref) and not ref.startswith('D'): continue
    if ref.startswith(('TP','SH')): continue
    c = nl.comps[ref]
    print(f"== {ref} {c['value']} ({c['footprint']}) sheet {c['sheet']}")
    for pin in sorted(nl.pins[ref], key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x)):
        net, pf, pt = nl.pins[ref][pin]
        others = [f"{r}.{p}({nl.comps[r]['value']})" for r,p,_,_ in nl.nets[net] if r != ref] if net not in RAILS else []
        o = ' '.join(others) if len(others) <= 8 else f"{len(others)} others"
        print(f"   {pin:>3} {pinname(pf,pin):<10} {pt:<12} {net:<28} {o}")
