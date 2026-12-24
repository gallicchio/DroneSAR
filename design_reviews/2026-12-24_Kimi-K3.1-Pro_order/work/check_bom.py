#!/usr/bin/env python3
import sys,csv,json,re,collections
sys.path.insert(0,'work');import parse_review as p

def netlist():
    n=p.sexpr(open('project/board/netlist.net').read())
    comps={}
    cs=p.kid(n,'components')
    for c in p.kids(cs,'comp'):
        ref=p.val(c,'ref');comps[ref]=dict(value=p.val(c,'value'),footprint=p.val(c,'footprint'))
    nets={}
    ns=p.kid(n,'nets')
    for net in p.kids(ns,'net'):
        name=p.val(net,'name')
        for node in p.kids(net,'node'):
            nets.setdefault(p.val(node,'ref'),[]).append((p.val(node,'pin'),name))
    return comps,nets

if __name__=='__main__':
    b=p.load_board();comps,nets=netlist();br=p.bom();upload=p.cpl('project/order/DroneSAR-C_cpl_jlcpcb_upload.csv');native=p.cpl('project/order/DroneSAR-C_cpl_kicad_native.csv')
    hand={}
    with open('project/order/hand_solder.csv',newline='') as f:
        for r in csv.DictReader(f):hand[r['Designator']]=r
    cost={}
    with open('project/order/cost_estimate.csv',newline='') as f:
        for r in csv.DictReader(f):cost[r['LCSC']]=r
    rows=[]
    for r in br:
        ref=r['ref'];f=b['fps'][ref];nc=comps.get(ref,{});cr=cost.get(r['code'],{})
        row=dict(ref=ref,code=r['code'],bom_value=r['comment'],board_value=f['value'],netlist_value=nc.get('value'),bom_footprint=r['footprint'],board_footprint=f['name'],netlist_footprint=(nc.get('footprint') or '').split(':')[-1],manufacturer_part=cr.get('part','NO COST LINE'),library=cr.get('library',''),side=upload[ref]['side'],board_pads=len(f['pads']))
        row['status']='PASS' if row['bom_value']==row['board_value']==row['netlist_value'] and row['bom_footprint']==row['board_footprint']==row['netlist_footprint'] else 'FAIL'
        rows.append(row)
    fields=list(rows[0]);w=csv.DictWriter(open('work/t4_bom_all.csv','w',newline=''),fieldnames=fields);w.writeheader();w.writerows(rows)
    print('BOM rows',len(rows),'codes',len(set(r['code'] for r in rows)),'status',collections.Counter(r['status'] for r in rows))
    for r in rows:
        if r['status']!='PASS' or not r['manufacturer_part'] or r['manufacturer_part']=='NO COST LINE':print(r)
    print('BOM pad sum physical',sum(r['board_pads'] for r in rows),'numbered unique groups',sum(len(set(q['number'] for q in b['fps'][r['ref']]['pads'] if q['number'])) for r in rows))
    # JLC drawing pad count per placement, plus SMA's five lands and no-cache resistor's two.
    cache=json.load(open('project/jlc/jlc_footprint_cache.json'))
    jlc_total=0;missing=[]
    for r in rows:
        jp,pkg=p.jlc_pads(r['code'])
        if jp is None:
            jp={str(i+1):None for i in range(5 if r['ref'].startswith('J') else 2)};missing.append(r['ref'])
        jlc_total+=len(jp)
    print('JLC placement pad sum',jlc_total,'no cache',missing)
    omitted=[]
    for ref,nc in comps.items():
        if ref not in upload and ref not in hand:
            f=b['fps'][ref];attrs=' '.join(f['attrs'][1:]);reason=''
            if ref.startswith('SH'):reason='Hand solder according to FABRICATION_NOTES, BUT MISSING from hand_solder.csv'
            elif 'dnp' in attrs:reason='DNP'
            elif ref.startswith('TP'):reason='Test point, exclude_from_bom/pos'
            elif ref.startswith('H'):reason='Mounting hole, board_only'
            else:reason='UNEXPLAINED'
            omitted.append(dict(ref=ref,value=f['value'],side=f['side'],attrs=attrs,reason=reason))
    print('omitted from BOM/CPL/hand',len(omitted))
    for r in omitted:print(r)
    print('hand not board',set(hand)-set(b['fps']),'hand not netlist',set(hand)-set(comps),'back placements',[(r,f['x'],f['y']) for r,f in b['fps'].items() if f['side']=='Bottom'])
    print('list designators not board',set(upload)-set(b['fps']),set(hand)-set(b['fps']))
    # Capacitor net exposure. Rails are from the order notes and HEAD_INTERFACE; unbranded RF nets are low-voltage.
    rail_v={'V12':26.0,'V12F':26.0,'V6':6.5,'9V0':9.0,'FB_9V':9.0,'5V_PA':5.0,'5V_RX':5.0,'3V3_PLL':3.3,'3V3_VCO':3.3,'3V3_D':3.3,'3V3':3.3,'3V0_VCO':3.0,'5V0':5.0}
    rated={'22u 10V':10,'10u 16V':16,'22u 16V':16,'10u 25V':25,'4u7 50V':50,'2u2 50V':50}
    # Manufacturer codes establish the unspecified ceramic ratings: CL05B104KO5=50 V;
    # CL05A105KA5=25 V; CL05A475MP5=10 V; RF/C0G codes here are 50 V.
    def rating(v):
        if v in rated:return rated[v]
        if v=='4u7':return 10.0
        if v=='1u':return 25.0
        return 50.0
    caps=[]
    for r in rows:
        if not r['ref'].startswith('C'):continue
        f=b['fps'][r['ref']];ns=sorted(set(q['net'] for q in f['pads']));high=max([rail_v.get(n,3.3 if n not in ['GND'] else 0) for n in ns]+[0]);rat=rating(r['board_value'])
        caps.append(dict(ref=r['ref'],value=r['board_value'],code=r['code'],nets=','.join(ns),assumed_max=high,rated=rat,status='PASS' if rat>=high else 'FAIL'))
    w=csv.DictWriter(open('work/t4_capacitors.csv','w',newline=''),fieldnames=list(caps[0]));w.writeheader();w.writerows(caps)
    print('capacitor voltage status',collections.Counter(r['status'] for r in caps))
    for r in caps:
        if r['status']!='PASS' or r['assumed_max']>10:print(r)
    json.dump(dict(components=comps,nets=nets),open('work/netlist_extract.json','w'))
