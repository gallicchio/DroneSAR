#!/usr/bin/env python3
import json,re,sys
D=json.load(open('work/netlist.json'))
refs=sys.argv[1:] or list(D['components'])
for ref in refs:
 c=D['components'][ref]
 print(f"\n## {ref} {c['value']} {c['footprint']}")
 for p in c['pins']:
  print(f"{p['pin']:>4} {p['pinfunction'] or '-':18} {p['net']:42} {p['pintype']}")
