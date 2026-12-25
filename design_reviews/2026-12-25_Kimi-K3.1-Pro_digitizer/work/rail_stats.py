#!/usr/bin/env python3
import json,collections,math
B=json.load(open('work/board.json'))
rails=['VIN','VIN_F','VIN_P','VBAT','VBAT_H','V6','V6_S','V6H','3V3','1V1','1V8A','1V8A_A','1V8A_B','1V8D','2V5','2V5_CLK','3V3_DRV','3V3_ETH','1V0','3V3_USB','1V8_USB','VBUS','GNSS_VCC','U1_SW','U2_SW','U3_SW','U40_SW']
for n in rails:
 ss=[s for s in B['segments'] if s['net']==n];vs=[v for v in B['vias'] if v['net']==n];zs=[z for z in B['zones'] if z['net']==n]
 print(n,'segments',len(ss),'minwidth',min([s['width'] for s in ss] or ['zone/direct']), 'layers',dict(collections.Counter(s['layer'] for s in ss)),'vias',len(vs),dict(collections.Counter(tuple(v['layers']) for v in vs)),'zones',[z['layers'] for z in zs])
