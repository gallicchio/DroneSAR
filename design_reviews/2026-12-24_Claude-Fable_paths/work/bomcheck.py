import sys, csv, re
sys.path.insert(0, 'work')
from nl import Netlist
nl = Netlist('project/board/netlist.net')
bom = {}
for row in csv.DictReader(open('project/order/DroneSAR-C_bom.csv')):
    for d in row['Designator'].split(','):
        bom[d.strip()] = (row['Comment'], row['Footprint'], row['LCSC Part #'])
hand = {r['Designator'] for r in csv.DictReader(open('project/order/hand_solder.csv'))}
print("in netlist, not in BOM:", sorted(set(nl.comps) - set(bom), key=lambda r: (re.sub(r'\d','',r), int(re.sub(r'\D','',r)))))
print("hand solder:", hand)
print("in BOM, not in netlist:", sorted(set(bom) - set(nl.comps)))
bad = [(r, nl.comps[r]['value'], bom[r][0]) for r in bom if r in nl.comps and nl.comps[r]['value'] != bom[r][0]]
print("value differs between netlist and BOM:", bad)
badl = [(r, nl.comps[r]['fields'].get('LCSC'), bom[r][2]) for r in bom if r in nl.comps and nl.comps[r]['fields'].get('LCSC') not in (None, bom[r][2])]
print("LCSC code differs between netlist and BOM:", badl)
cpl = {row['Designator'] for row in csv.DictReader(open('project/order/DroneSAR-C_cpl_jlcpcb_upload.csv'))}
print("in BOM, not in placement file:", sorted(set(bom) - cpl))
print("in placement file, not in BOM:", sorted(cpl - set(bom)))
