#!/usr/bin/env python3
"""fork_fp.py REF...: print a footprint's attributes, position, value and pads from the .kicad_pcb (standard library)."""
import sys, re
sys.path.insert(0, 'work')
from nl import parse, find, first
txt = open('project/board/DroneSAR-C.kicad_pcb').read()
tree = parse(txt)
want = set(sys.argv[1:])
for fp in find(tree, 'footprint'):
    props = {}
    for p in find(fp, 'property'):
        if len(p) > 2 and isinstance(p[1], str) and isinstance(p[2], str):
            props[p[1]] = p[2]
    ref = props.get('Reference', '')
    if ref not in want:
        continue
    at = first(fp, 'at'); layer = first(fp, 'layer')
    attr = first(fp, 'attr')
    print(f"{ref}: lib={fp[1]} value={props.get('Value')} layer={layer[1]} at={at[1:]} attr={attr[1:] if attr else None} dnp_token={'dnp' in [x for x in fp if isinstance(x,str)]}")
    for k in ('LCSC',):
        if k in props: print(f"   {k}={props[k]}")
    for pad in find(fp, 'pad'):
        net = first(pad, 'net')
        pf = first(pad, 'pinfunction')
        print(f"   pad {pad[1]:>3} {pad[2]:<10} net={net[2] if net and len(net)>2 else (net[1] if net else '-'):<30} fn={pf[1] if pf else ''}")
