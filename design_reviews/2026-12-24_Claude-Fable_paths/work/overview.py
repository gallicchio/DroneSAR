import sys
sys.path.insert(0, 'work')
from nl import Netlist
nl = Netlist('project/board/netlist.net')
import re
def key(r):
    m = re.match(r'([A-Za-z_]+)(\d+)', r)
    return (m.group(1), int(m.group(2))) if m else (r, 0)
print("=== non-passive parts (not R/C/L with 2 pins) ===")
for ref in sorted(nl.comps, key=key):
    c = nl.comps[ref]
    np = len(nl.pins.get(ref, {}))
    if re.match(r'^(R|C|L|FB)\d', ref) and np == 2: continue
    print(ref, '|', c['value'], '|', c['footprint'], '|', c['sheet'], '| pins', np, '|', {k:v for k,v in c['fields'].items() if k not in ('Footprint','Datasheet')}, c['props'])
print()
print("=== passive counts ===")
from collections import Counter
cnt = Counter()
for ref in nl.comps:
    np = len(nl.pins.get(ref, {}))
    if re.match(r'^(R|C|L|FB)\d', ref) and np == 2:
        cnt[re.match(r'[A-Z]+', ref).group(0)] += 1
print(cnt)
print("=== nets with many nodes ===")
for name, lst in sorted(nl.nets.items(), key=lambda kv: -len(kv[1]))[:20]:
    print(name, len(lst))
