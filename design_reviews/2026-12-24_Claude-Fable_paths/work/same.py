#!/usr/bin/env python3
"""Are two walks the same circuit?  Prints each walk with references and net
names removed (values, pin names and structure kept) and compares."""
import sys, re, io
sys.path.insert(0, 'work')
from nl import Netlist
import walk as W
nl = Netlist(W.NETLIST)
def sig(start, through=()):
    buf = []
    ref, pin = start.split('.')
    W.walk(nl, ref, pin, through=through, out=buf.append)
    out = []
    for l in buf[1:]:
        l = re.sub(r'\b(?:[A-Z]+\d+)\.(\d+)', r'X.\1', l)          # REF.pin -> X.pin
        l = re.sub(r'^(\s*(?:shunt|series|through|shorted)\s+)[A-Z]+\d+ ', r'\1X ', l)
        l = re.sub(r'NODE \S+', 'NODE n', l)
        l = re.sub(r' on (?!GND|5V_RX|5V_PA|3V3_D|3V3_PLL|9V0|V6|V12F|5V_CP|3V0_VCO)\S+\)', ' on n)', l)
        l = re.sub(r' on (?!GND|5V_RX)\S+$', ' on n', l)
        out.append(l)
    return sorted(out)   # order within a node can differ with reference numbers
pairs = [('J3.1','J4.1',('FL',)), ('U21.7','U31.7',('T',)), ('U21.1','U31.1',()), ('U21.2','U31.2',()),
         ('U22.9','U32.9',()), ('U22.10','U32.10',()),
         ('U22.3','U32.3',()), ('U22.4','U32.4',()), ('U22.15','U32.15',()), ('U22.16','U32.16',()),
         ('U22.3','U22.16',()), ('U22.4','U22.15',()),
         ('U23.10','U33.10',()), ('U23.11','U33.11',()), ('U24.10','U34.10',()), ('U24.11','U34.11',()),
         ('U23.10','U24.10',()), ('U23.11','U24.11',()), ('U23.9','U24.9',()), ('U23.9','U33.9',()), ('U23.9','U34.9',()),
         ('U4.7','U21.7',()), ('U4.1','U21.1',()),
         ('J20.21','J20.22',()), ('J20.24','J20.25',()), ('J20.24','J20.26',()), ('J20.24','J20.29',()), ('J20.24','J20.30',()), ('J20.24','J20.31',()), ('J20.24','J20.32',()),
         ('U1.12','U1.17',()), ('U1.12','U1.21',())]
for a, b, thr in pairs:
    sa, sb = sig(a, thr), sig(b, thr)
    same = sa == sb
    print(f"{a:8} vs {b:8}: {'SAME' if same else 'DIFFERENT'}")
    if not same:
        import difflib
        for l in difflib.unified_diff(sa, sb, lineterm='', n=0):
            if not l.startswith(('---','+++','@@')): print('     ', l)
