#!/usr/bin/env python3
"""Pad positions from the placed board (standard library). pads[(ref,pin)] = (x, y, net, layer)"""
import sys, math, re, pickle, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nl import parse, find, first
PCB = os.path.dirname(os.path.abspath(__file__)) + '/../project/board/DroneSAR-C.kicad_pcb'
def load():
    cache = os.path.dirname(os.path.abspath(__file__)) + '/pcb_pads.pickle'
    if os.path.exists(cache):
        return pickle.load(open(cache, 'rb'))
    tree = parse(open(PCB).read())
    pads = {}; fps = {}
    for fp in find(tree, 'footprint'):
        at = first(fp, 'at'); x0, y0 = float(at[1]), float(at[2]); rot = float(at[3]) if len(at) > 3 else 0.0
        layer = first(fp, 'layer')[1]
        ref = None
        for p in find(fp, 'property'):
            if p[1] == 'Reference': ref = p[2]
        fps[ref] = (x0, y0, rot, layer)
        for pad in find(fp, 'pad'):
            pat = first(pad, 'at'); px, py = float(pat[1]), float(pat[2])
            a = math.radians(rot)
            # KiCad: footprint rotation is counter-clockwise on screen with y down
            gx = x0 + px * math.cos(a) + py * math.sin(a)
            gy = y0 - px * math.sin(a) + py * math.cos(a)
            net = first(pad, 'net')
            netname = net[2] if net and len(net) > 2 else (net[1] if net else '')
            pads.setdefault((ref, pad[1]), []).append((gx, gy, netname, layer))
    pickle.dump((pads, fps), open(cache, 'wb'))
    return pads, fps
if __name__ == '__main__':
    pads, fps = load()
    def d(a, b):
        return min(math.hypot(p[0]-q[0], p[1]-q[1]) for p in pads[a] for q in pads[b])
    for args in sys.argv[1:]:
        a, b = args.split(':')
        ra, pa = a.split('.'); rb, pb = b.split('.')
        print(f"{a} ({pads[(ra,pa)][0][2]}) to {b} ({pads[(rb,pb)][0][2]}): {d((ra,pa),(rb,pb)):.2f} mm")
