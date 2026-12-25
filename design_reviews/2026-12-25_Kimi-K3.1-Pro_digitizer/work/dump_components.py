#!/usr/bin/env python3
import json,re,sys
D=json.load(open('work/netlist.json'))
for ref in sys.argv[1:]:
 c=D['components'][ref]
 print(f"{ref:6} {c['value']:16} " + ' ; '.join(f"{p['pin']}={p['net']}" for p in c['pins']))
