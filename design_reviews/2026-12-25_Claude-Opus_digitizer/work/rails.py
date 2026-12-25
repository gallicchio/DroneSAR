from geo import *
from collections import defaultdict, Counter
rails=['VIN','VIN_F','VIN_P','VBAT','VBAT_H','V6','V6_S','V6H','3V3','1V1','1V8A','1V8A_A','1V8A_B','1V8D','2V5','2V5_CLK','3V3_DRV','3V3_ETH','1V0','3V3_USB','1V8_USB','VBUS','GNSS_VCC','U1_SW','U2_SW','U3_SW','U40_SW']
for n in rails:
    segs=[s for s in SEG if s['net']==n]; vs=[v for v in VIA if v['net']==n]; zs=[z for z in ZON if z['net']==n]
    c=Counter((s['layer'],s['w']) for s in segs)
    print('##',n,'vias',len(vs),dict(Counter((v['d'],v['h']) for v in vs)),'zones',[(z['layers'],z['prio']) for z in zs])
    print('   segs',dict(c))
