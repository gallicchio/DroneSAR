#!/usr/bin/env python3
import json,math,collections,re
B=json.load(open('work/board.json'))
S=B['segments']; V=B['vias']
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def length(s):return dist(s['start'],s['end'])
def stats(nets):
 out=[]
 for n in nets:
  ss=[s for s in S if s['net']==n]; vs=[v for v in V if v['net']==n]
  layers=collections.defaultdict(float)
  for s in ss:layers[s['layer']]+=length(s)
  gnd=[]
  for v in vs:
   near=min([dist(v['at'],g['at']) for g in V if g['net']=='GND'] or [999])
   gnd.append((v['at'],near))
  out.append((n,sum(map(length,ss)),dict(layers),min([s['width'] for s in ss] or [0]),len(vs),max([x[1] for x in gnd] or [0]),gnd))
 return out
names=['CLKP','CLKN','CKA_P','CKA_N','CKA_PC','CKA_NC','CKB_P','CKB_N','CKB_PC','CKB_NC','CLK50P','CLK50N']
names += [f'ADA_D{i}' for i in range(14)]+['ADA_OR','ADA_DCO']+[f'ADB_D{i}' for i in range(14)]+['ADB_OR','ADB_DCO']
names += [f'U21_D{i}' for i in range(14)]+['U21_OR','U21_DCO']+[f'U22_D{i}' for i in range(14)]+['U22_OR','U22_DCO']
names += [f'{p}_{x}' for p in ['ETH','PHY'] for x in ['TXC','TXCTL','RXC','RXCTL']+[f'TXD{i}' for i in range(4)]+[f'RXD{i}' for i in range(4)]]
names += [f'MDI{i}{q}' for i in range(4) for q in 'PN']+['USB_JP','USB_JM','USB_DP','USB_DM']
for ch in ['I1','Q1','I2','Q2']:
 names += [ch+x for x in ['P','N','_XP','_XN','_OP','_ON','_RP','_RN','_AP','_AN']]
seen=set()
with open('work/signal_stats.txt','w') as f:
 f.write('net | copper mm | layer:mm | min width | vias | worst signal-via-to-GND-via mm\n')
 for n,l,ll,w,nv,g,gnds in stats(names):
  if n in seen:continue
  seen.add(n);f.write(f"{n} | {l:.3f} | {','.join(f'{k}:{v:.3f}' for k,v in ll.items())} | {w:.3f} | {nv} | {g:.3f} | {gnds}\n")
# Pair mismatch using complete groups around series parts
pairs=[('CLK', ['CLKP'],['CLKN']),('CKA',['CKA_P','CKA_PC'],['CKA_N','CKA_NC']),('CKB',['CKB_P','CKB_PC'],['CKB_N','CKB_NC']),('CLK50',['CLK50P'],['CLK50N'])]
pairs += [(f'MDI{i}',[f'MDI{i}P'],[f'MDI{i}N']) for i in range(4)]
pairs += [('USB',['USB_JP','USB_DP'],['USB_JM','USB_DM'])]
for ch in ['I1','Q1','I2','Q2']:
 pairs += [(ch+' input',[ch+'P'],[ch+'N']),(ch+' output',[ch+x for x in ['_OP','_RP','_AP']],[ch+x for x in ['_ON','_RN','_AN']])]
with open('work/pair_mismatch.txt','w') as f:
 for name,pp,nn in pairs:
  lp=sum(x[1] for x in stats(pp));ln=sum(x[1] for x in stats(nn));f.write(f'{name}: P={lp:.3f} N={ln:.3f} mismatch={lp-ln:+.3f} mm\n')
