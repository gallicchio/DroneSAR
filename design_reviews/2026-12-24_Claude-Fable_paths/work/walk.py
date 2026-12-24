#!/usr/bin/env python3
"""Netlist walker (standard library only).

usage: walk.py REF.PIN [--through FL,T] [--depth N] [--rails a,b,c]

From a starting pin, print each node reached through series two-pin parts,
every shunt two-pin part on each node (to GND or to a rail), and stop at the
next pin of a part with more than two pins (an IC, a connector, a filter, a
balun).  With --through PREFIXES the walk passes through multi-pin passive
parts whose reference starts with one of the prefixes (filters, baluns): it
continues from every one of their pins that is not on GND.

Nothing is inferred from a net's name except which nets are rails; the rails
are listed below and each was checked in work/nets.txt to hold a regulator's
output or a supply pin of the header.
"""
import sys, re, argparse
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from nl import Netlist

NETLIST = __file__.rsplit('/', 2)[0] + '/project/board/netlist.net'
RAILS = ['GND', 'V6', 'V12F', '5V_PA', '5V_RX', '5V_CP', '3V3_PLL', '3V3_D',
         '3V0_VCO', '9V0']

def is_twopin(nl, ref):
    if not re.match(r'^(R|C|L|FB|D)\d', ref):
        return False
    return len(nl.pins.get(ref, {})) == 2

def other_pin(nl, ref, pin):
    for p in nl.pins[ref]:
        if p != pin:
            return p
    return None

def pinname(pf, pin):
    # KiCad writes "NAME_pin"; strip the "_pin" suffix
    if pf.endswith('_' + pin):
        pf = pf[:-len(pin) - 1]
    return pf

def desc(nl, ref, pin):
    net, pf, pt = nl.pins[ref][pin]
    pf = pinname(pf, pin)
    return f"{ref}.{pin}" + (f"[{pf}]" if pf and pf != pin else '') + f" {nl.comps[ref]['value']}"

def walk(nl, ref, pin, through=(), rails=RAILS, maxdepth=30, out=print):
    start_net = nl.pin_net[(ref, pin)]
    seen = set()
    def node(net, came_ref, depth, indent):
        if net in seen:
            out(f"{indent}NODE {net}  (already listed above)")
            return
        seen.add(net)
        out(f"{indent}NODE {net}")
        series = []; passthru = []
        members = sorted(nl.nets[net], key=lambda t: (re.sub(r'\d+', '', t[0]), int(re.sub(r'\D', '', t[0]) or 0), t[1]))
        for r, p, pf, pt in members:
            if r == came_ref:
                continue
            if is_twopin(nl, r):
                op = other_pin(nl, r, p)
                onet = nl.pin_net[(r, op)]
                if onet in rails:
                    out(f"{indent}  shunt   {r} {nl.comps[r]['value']}  (pin {p} here, pin {op} on {onet})")
                elif onet == net:
                    out(f"{indent}  shorted {r} {nl.comps[r]['value']} (both pins on this node)")
                else:
                    series.append((r, p, op, onet))
            else:
                tag = 'start  ' if (r == ref and p == pin and net == start_net) else 'pin    '
                out(f"{indent}  {tag} {desc(nl, r, p)}  ({pt})")
                if any(r.startswith(t) for t in through) and not (r == ref and net == start_net):
                    passthru.append((r, p))
        if depth >= maxdepth:
            out(f"{indent}  (depth limit)")
            return
        for r, p, op, onet in series:
            out(f"{indent}  series  {r} {nl.comps[r]['value']}  (pin {p} here, pin {op} on {onet})")
            node(onet, r, depth + 1, indent + '    ')
        for r, p in passthru:
            for p2 in sorted(nl.pins[r], key=lambda x: (len(x), x)):
                if p2 == p:
                    continue
                n2 = nl.pins[r][p2][0]
                if n2 in rails:
                    out(f"{indent}  through {r} {nl.comps[r]['value']}: pin {desc(nl, r, p2)} is on {n2}")
                    continue
                out(f"{indent}  through {r} {nl.comps[r]['value']}: from pin {p} to pin {desc(nl, r, p2)} on {n2}")
                node(n2, r, depth + 1, indent + '    ')
    out(f"WALK from {desc(nl, ref, pin)}")
    node(start_net, None, 0, '')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('pins', nargs='+')
    ap.add_argument('--through', default='')
    ap.add_argument('--depth', type=int, default=30)
    a = ap.parse_args()
    nl = Netlist(NETLIST)
    thr = tuple(x for x in a.through.split(',') if x)
    for s in a.pins:
        ref, pin = s.split('.')
        walk(nl, ref, pin, through=thr, maxdepth=a.depth)
        print()
