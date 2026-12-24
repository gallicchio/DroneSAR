#!/usr/bin/env python3
"""Extract components and pin-level connectivity directly from KiCad netlist.net.
Standard library only; does not import project code."""
import json
import re
import sys
from pathlib import Path


def parse_sexpr(text):
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack, root = [], []
    for token in tokens:
        if token == '(':
            node = []
            if stack:
                stack[-1].append(node)
            else:
                root.append(node)
            stack.append(node)
        elif token == ')':
            stack.pop()
        else:
            value = token
            if token.startswith('"'):
                value = json.loads(token)
            stack[-1].append(value)
    if stack or len(root) != 1:
        raise ValueError('unbalanced S-expression')
    return root[0]


def children(node, name):
    return [x for x in node[1:] if isinstance(x, list) and x and x[0] == name]


def child(node, name):
    found = children(node, name)
    return found[0] if found else None


def scalar(node, name, default=''):
    item = child(node, name)
    return item[1] if item and len(item) > 1 else default


def main():
    if len(sys.argv) != 3:
        raise SystemExit('usage: netlist_extract.py NETLIST OUTDIR')
    source, outdir = Path(sys.argv[1]), Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    root = parse_sexpr(source.read_text())
    comps_node = child(root, 'components')
    nets_node = child(root, 'nets')
    components = {}
    for comp in children(comps_node, 'comp'):
        ref = scalar(comp, 'ref')
        libsource = child(comp, 'libsource')
        components[ref] = {
            'ref': ref,
            'value': scalar(comp, 'value'),
            'footprint': scalar(comp, 'footprint'),
            'part': scalar(libsource, 'part') if libsource else '',
        }
    nets = []
    for net in children(nets_node, 'net'):
        entry = {'name': scalar(net, 'name'), 'nodes': []}
        for node in children(net, 'node'):
            entry['nodes'].append({
                'ref': scalar(node, 'ref'),
                'pin': scalar(node, 'pin'),
                'function': scalar(node, 'pinfunction'),
                'type': scalar(node, 'pintype'),
            })
        nets.append(entry)
    (outdir / 'components.json').write_text(json.dumps(components, indent=2, sort_keys=True) + '\n')
    (outdir / 'nets.json').write_text(json.dumps(nets, indent=2) + '\n')
    rows = []
    for net in nets:
        for node in net['nodes']:
            if node['ref'].startswith(('U', 'Y')):
                comp = components.get(node['ref'], {})
                rows.append((node['ref'], comp.get('value', ''), node['pin'], node['function'], node['type'], net['name']))
    def key(row):
        digits = re.search(r'\d+', row[0])
        pin = re.search(r'\d+', row[2])
        return (row[0][:digits.start()] if digits else row[0], int(digits.group()) if digits else 0,
                int(pin.group()) if pin else 0, row[5])
    with (outdir / 'ic_pins.tsv').open('w') as f:
        f.write('ref\tvalue\tpin\tfunction\ttype\tnet\n')
        for row in sorted(rows, key=key):
            f.write('\t'.join(row) + '\n')
    with (outdir / 'components.tsv').open('w') as f:
        f.write('ref\tvalue\tpart\tfootprint\n')
        for ref in sorted(components, key=lambda r: (re.sub(r'\d+', '', r), int(re.search(r'\d+', r).group()) if re.search(r'\d+', r) else 0)):
            c = components[ref]
            f.write('\t'.join((ref, c['value'], c['part'], c['footprint'])) + '\n')
    print(f'{len(components)} components, {len(nets)} nets, {len(rows)} IC/oscillator net nodes')
    print(outdir / 'ic_pins.tsv')


if __name__ == '__main__':
    main()
