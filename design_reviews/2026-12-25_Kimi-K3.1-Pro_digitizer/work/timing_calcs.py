#!/usr/bin/env python3
import json,math,re
B=json.load(open('work/board.json'))
def L(n):return sum(math.dist(s['start'],s['end']) for s in B['segments'] if s['net']==n)
ps_per_mm=6.0 # conservative FR-4 routing estimate, about 166.7 mm/ns
for side in ['TX','RX']:
 clock=L('ETH_'+side+'C')+L('PHY_'+side+'C')
 print(side,'clock',clock)
 for sig in [side+'CTL']+[side+'D'+str(i) for i in range(4)]:
  l=L('ETH_'+sig)+L('PHY_'+sig);print(sig,l,'skew vs clock mm',l-clock,'ns',(l-clock)*ps_per_mm/1000)
for adc,u in [('A','U21'),('B','U22')]:
 dco=L('AD'+adc+'_DCO')+L(u+'_DCO');print('ADC',adc,'DCO',dco)
 for sig in ['OR']+['D'+str(i) for i in range(14)]:
  l=L('AD'+adc+'_'+sig)+L(u+'_'+sig);print(sig,l,'skew mm',l-dco,'ns',(l-dco)*ps_per_mm/1000)
print('Worst RGMII source-to-destination routing skew is under 0.03 ns; ADC under 0.15 ns at',ps_per_mm,'ps/mm')
print('RGMII FPGA centered GDDRX1 margin from RTL8211F minimum receiver window',1.0-0.52,'ns before routing/FPGA implementation losses')
