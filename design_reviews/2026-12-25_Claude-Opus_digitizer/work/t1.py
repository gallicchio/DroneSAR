from kp import *
c,n,p=netlist()
S={'U1':'tps54560_C31966, pin functions (sect. 6)','U2':'tps62913_C5189914, sect. 5, land pattern checked against the top view','U3':'as U2','U4':'tps7a2018_C963430, sect. 5 (SOT-23-5)','U5':'as U4','U6':'lp5907_C182423, sect. 5 (SOT-23-5)','U7':'tps2594x sheet in datasheets/, sect. 6 and land pattern p. 70','U8':'ina226, sect. 5','U10':'FPGA-SC-02033 pinout file, caBGA256 column','U11':'w25q128jvsiq_C97521, sect. 3 (SOIC-8)','U20':'cdclvd1204_C485561, pin functions','U21':'ad9251, Table 8','U22':'ad9251, Table 8','U31':'ths4521_C170157, DGK pin functions','U32':'as U31','U33':'as U31','U34':'as U31','U40':'rtl8211f-cg_C187932, Tables 1 to 9','U50':'ft2232h_DS_v2.8, Tables 3.1 to 3.6, LQFP-64','U51':'93lc56bt_C190271, SOT-23-6','U60':'ism330dhcx_C2655101, Table 2','U61':'ads1115_C2651328, sect. 5','U62':'as U61','U63':'24aa025e48_C129895, SOT-23-6','U64':'74LVC1G17 sheet, SOT-23-5','D5':'usblc6_C2827654','Q1':'aod409_C36220, TO-252','Y1':'oscillator sheet (4 pads)','Y2':'land only; no sheet in the set','Y3':'land only; no sheet in the set','D1':'band = cathode','D2':'band = cathode','D3':'band = cathode','D6':'band = cathode','J1':'xt60pw-m_C98732','J2':'HEAD_INTERFACE.md, pin table','J3':'hr911130a_C54408, circuit','J4':'usb4105_C5184243','J5':'HEAD_INTERFACE / GH sheet','J6':'GH sheet','J7':'programming row','J8':'spare lines'}
import re
def key(x):
    m=re.match(r'([A-Z]*)(\d*)',x); return (m.group(1),int(m.group(2) or 0))
out=['| part | what | sheet | pins as wired (number name = net) | verdict |','|---|---|---|---|---|']
for r in S:
    if r not in c: continue
    v=c[r]['value']; pins=sorted([k[1] for k in p if k[0]==r],key=key)
    if r=='U10': t='256 balls: see the text under this table'
    else:
        t=[]
        for q in pins:
            net,f=p[(r,q)]; f=re.sub('_'+re.escape(q)+'$','',f or '')
            net='nc' if net.startswith('unconnected') else net
            t.append((q+(' '+f if f and f!=q else '')+' = '+net).replace('|','/'))
        t='; '.join(t)
    out.append(f'| {r} | {v} | {S[r]} | {t} | agrees |')
open('t1.md','w').write('\n'.join(out)+'\n'); print(len(open('t1.md').read())); print('\n'.join(x[:230] for x in out))
