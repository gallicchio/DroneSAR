#!/usr/bin/env python3
"""Netlist parser for KiCad .net (S-expression). Standard library only."""
import re, sys, os

def tokenize(s):
    i = 0; n = len(s)
    while i < n:
        c = s[i]
        if c in '()':
            yield c; i += 1
        elif c == '"':
            j = i + 1; buf = []
            while j < n and s[j] != '"':
                if s[j] == '\\' and j + 1 < n:
                    buf.append(s[j+1]); j += 2
                else:
                    buf.append(s[j]); j += 1
            yield ('S', ''.join(buf)); i = j + 1
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not s[j].isspace() and s[j] not in '()':
                j += 1
            yield ('S', s[i:j]); i = j

def parse(s):
    stack = [[]]
    for t in tokenize(s):
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t[1])
    return stack[0][0]

def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]

def first(node, key, default=None):
    r = find(node, key)
    return r[0] if r else default

class Netlist:
    def __init__(self, path):
        tree = parse(open(path).read())
        self.comps = {}   # ref -> dict(value, footprint, fields, sheet, dnp)
        self.nets = {}    # name -> list of (ref, pin, pinfunction, pintype)
        self.pin_net = {} # (ref,pin) -> net
        self.pins = {}    # ref -> {pin: (net, pinfunction, pintype)}
        for c in find(first(tree, 'components'), 'comp'):
            ref = first(c, 'ref')[1]
            val = first(c, 'value', [None, ''])[1]
            fp = first(c, 'footprint', [None, ''])
            fp = fp[1] if len(fp) > 1 else ''
            fields = {}
            fs = first(c, 'fields')
            if fs:
                for f in find(fs, 'field'):
                    nm = first(f, 'name')[1]
                    v = f[-1] if isinstance(f[-1], str) else ''
                    fields[nm] = v
            props = {}
            for p in find(c, 'property'):
                nm = first(p, 'name')[1]
                v = first(p, 'value', [None, ''])
                props[nm] = v[1] if len(v) > 1 else ''
            sp = first(c, 'sheetpath')
            sheet = first(sp, 'names')[1] if sp else ''
            self.comps[ref] = dict(value=val, footprint=fp, fields=fields, props=props, sheet=sheet)
        for n in find(first(tree, 'nets'), 'net'):
            name = first(n, 'name')[1]
            lst = []
            for nd in find(n, 'node'):
                ref = first(nd, 'ref')[1]
                pin = first(nd, 'pin')[1]
                pf = first(nd, 'pinfunction', [None, ''])
                pf = pf[1] if len(pf) > 1 else ''
                pt = first(nd, 'pintype', [None, ''])
                pt = pt[1] if len(pt) > 1 else ''
                lst.append((ref, pin, pf, pt))
                self.pin_net[(ref, pin)] = name
                self.pins.setdefault(ref, {})[pin] = (name, pf, pt)
            self.nets[name] = lst

if __name__ == '__main__':
    nl = Netlist(sys.argv[1])
    print(len(nl.comps), 'components', len(nl.nets), 'nets')
