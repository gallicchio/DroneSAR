from shp import *
from collections import defaultdict
In2=[(z['net'],Polygon(P).buffer(0)) for z in ZON for l,P in z['fill'] if l=='In2.Cu']
def info(n):
    by=defaultdict(float); cross=[]
    for s in SEG:
        if s['net']==n:
            by[s['layer']]+=math.hypot(s['x1']-s['x2'],s['y1']-s['y2'])
    v=[a for a in VIA if a['net']==n]
    # In3 : which In2 regions lie under
    reg=set()
    for s in SEG:
        if s['net']==n and s['layer']=='In3.Cu':
            L=LineString([(s['x1'],s['y1']),(s['x2'],s['y2'])])
            for m,p in In2:
                if L.intersects(p): reg.add(m)
    # nearest GND via to each via
    g=[round(min(math.hypot(a['x']-b['x'],a['y']-b['y']) for b in VIA if b['net']=='GND'),2) for a in v]
    return by,len(v),g,reg
def show(names):
    for n in names:
        by,nv,g,reg=info(n); print('  %-10s total %.1f'%(n,sum(by.values())),{k:round(x,1) for k,x in by.items()},'vias',nv,'gnd via at',g,'In2 under In3:',sorted(reg) if reg else '')
if __name__=='__main__':
    print('analog');show([a+b for a in('I1','Q1','I2','Q2') for b in 'PN'])
    print('filter');show([a+b for a in('I1','Q1','I2','Q2') for b in ('_AP','_AN','_OP','_ON','_XP','_XN','_RP','_RN')])
    print('clocks');show(['CLKP','CLKN','CKA_P','CKA_N','CKA_PC','CKA_NC','CKB_P','CKB_N','CKB_PC','CKB_NC','CLK50P','CLK50N'])
    for u,t in (('U21','ADA'),('U22','ADB')):
        for k in [f'D{i}' for i in range(14)]+['OR','DCO']:
            a=info(f'{u}_{k}');b=info(f'{t}_{k}'); print('  %s_%s %.1f + %.1f = %.1f'%(t,k,sum(a[0].values()),sum(b[0].values()),sum(a[0].values())+sum(b[0].values())),{q:round(x,1) for q,x in b[0].items()},'vias',b[1],b[2],sorted(b[3]))
    print('rgmii')
    for k in ['TXD0','TXD1','TXD2','TXD3','TXCTL','TXC','RXD0','RXD1','RXD2','RXD3','RXCTL','RXC']:
        a=info('PHY_'+k);b=info('ETH_'+k); print('  %s %.1f + %.1f = %.1f'%(k,sum(a[0].values()),sum(b[0].values()),sum(a[0].values())+sum(b[0].values())),{q:round(x,1) for q,x in a[0].items()},{q:round(x,1) for q,x in b[0].items()},'vias',a[1]+b[1],a[2]+b[2],sorted(a[3]|b[3]))
    print('mdi/usb');show([f'MDI{i}{q}' for i in range(4) for q in 'PN']+['USB_JP','USB_JM','USB_DP','USB_DM'])
    print('others on In3 >20 mm')
    ns={s['net'] for s in SEG if s['layer']=='In3.Cu'}
    for n in sorted(ns):
        b=info(n)
        if b[0]['In3.Cu']>15: show([n])
