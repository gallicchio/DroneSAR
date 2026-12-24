#!/usr/bin/env python3
"""fork_dist.py: centre-to-centre distance (mm) between a part and its companion parts, from the .kicad_pcb."""
import sys, math
sys.path.insert(0, 'work')
from nl import parse, find, first
tree = parse(open('project/board/DroneSAR-C.kicad_pcb').read())
pos = {}
for fp in find(tree, 'footprint'):
    ref = None
    for p in find(fp, 'property'):
        if len(p) > 2 and p[1] == 'Reference': ref = p[2]
    at = first(fp, 'at')
    pos[ref] = (float(at[1]), float(at[2]), first(fp, 'layer')[1])
pairs = {
 'U41': ['C4101','C4102','C4103','C4104','R4101','R4102','C1204','C1206','D1','C4001','C4002'],
 'U42': ['C4201','C4202','C4203','C4204'],
 'U43': ['C4301','C4302','C4303','C4304','R4301','R4302','C4003','D2','R4003'],
 'U44': ['C4401','C4402','C116'],
 'U45': ['C4501','C4502','C202','C201'],
 'U46': ['C4601','C4602'],
 'U51': ['C5101'], 'U52': ['C5201'], 'U53': ['C5301','C5311','C5321','C5331','R5101','R5102'],
 'U6': ['C601'], 'U7': ['C701','R701','J6'], 'U15': ['C1501','C1404','C1405','U14'],
 'Y1': ['C101','R101','U6','U7','R102','U1'],
 'J20': ['D1','C4001','C4002','R4003','D2','U6','U52','U12'],
}
for u, lst in pairs.items():
    x, y, l = pos[u]
    print(f"{u} at ({x:.1f},{y:.1f}) {l}: " + ', '.join(f"{r} {math.hypot(pos[r][0]-x, pos[r][1]-y):.1f}{'(B)' if pos[r][2]!='F.Cu' else ''}" for r in lst if r in pos))
