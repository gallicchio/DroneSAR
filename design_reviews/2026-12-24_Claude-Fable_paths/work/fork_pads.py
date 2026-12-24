#!/usr/bin/env python3
"""fork_pads.py REF...: pad positions (footprint-local), sizes and nets from the .kicad_pcb."""
import sys
sys.path.insert(0, 'work')
from nl import parse, find, first
tree = parse(open('project/board/DroneSAR-C.kicad_pcb').read())
want = set(sys.argv[1:])
for fp in find(tree, 'footprint'):
    ref = None
    for p in find(fp, 'property'):
        if len(p) > 2 and p[1] == 'Reference': ref = p[2]
    if ref not in want: continue
    at = first(fp, 'at')
    print(ref, fp[1], 'at', at[1:], 'layer', first(fp,'layer')[1])
    for pad in find(fp, 'pad'):
        pat = first(pad, 'at'); size = first(pad, 'size'); net = first(pad, 'net')
        print(f"   pad {pad[1]:>3} {pad[2]:<9} {pad[3]:<10} local at {pat[1:]} size {size[1:]} net {net[-1] if net else '-'}")
