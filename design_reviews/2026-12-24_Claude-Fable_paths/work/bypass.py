#!/usr/bin/env python3
"""For each supply pin of the RF and baseband chips: the nearest capacitors on the same net, with distance (mm, pad centre to pad centre)."""
import sys, math
sys.path.insert(0, './work')
from nl import Netlist
import pcb
nl = Netlist('./project/board/netlist.net')
pads, fps = pcb.load()
RAILS = ('5V_RX','5V_PA','5V_CP','3V3_PLL','3V3_D','3V0_VCO','9V0','PA_V1')
want = ['U1','U2','U3','U4','U21','U31','U11','U12','U13','U22','U32','U23','U24','U33','U34']
for ref in want:
    for pin,(net,pf,pt) in sorted(nl.pins[ref].items(), key=lambda kv: int(kv[0])):
        if net not in RAILS: continue
        x,y,_,_ = pads[(ref,pin)][0]
        near = []
        for (r,p),lst in pads.items():
            if not r.startswith('C'): continue
            for cx,cy,cn,_ in lst:
                if cn == net:
                    near.append((math.hypot(cx-x,cy-y), r, nl.comps[r]['value']))
        near.sort()
        print(f"{ref}.{pin:<3}{pf:<6}{net:<8} " + "  ".join(f"{r} {v} {d:.1f}" for d,r,v in near[:3]))
