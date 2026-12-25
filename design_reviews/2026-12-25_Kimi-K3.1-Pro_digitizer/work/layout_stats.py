#!/usr/bin/env python3
import json,math,collections
B=json.load(open('work/board.json'));D=json.load(open('work/netlist.json'))
F=B['footprints'];V=B['vias'];S=B['segments']
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def nearest(pt,pts):return min([dist(pt,p) for p in pts] or [999])
gndvias=[v['at'] for v in V if v['net']=='GND']
def pad(ref,pin):return next(p for p in F[ref]['pads'] if p['pin']==pin)
def caps_on(net):
 out=[]
 for r,c in D['components'].items():
  if r.startswith('C') and any(p['net']==net for p in c['pins']):out.append(r)
 return out
with open('work/decoupling.txt','w') as f:
 f.write('device supply-pin net nearest-cap center-mm cap-GND-via-mm device-GND-via-mm rail-vias-within-2mm\n')
 for ref in ['U1','U2','U3','U5','U7','U10','U20','U21','U22','U40','U50','U60']:
  for p in D['components'][ref]['pins']:
   if p['pintype']!='power_in' or p['net']=='GND':continue
   pp=pad(ref,p['pin']); candidates=[]
   for cr in caps_on(p['net']):
    cp=next((x for x in F[cr]['pads'] if x['net']==p['net']),None)
    gp=next((x for x in F[cr]['pads'] if x['net']=='GND'),None)
    if cp:candidates.append((dist(pp['at'],cp['at']),cr,cp,gp))
   if not candidates:continue
   dd,cr,cp,gp=min(candidates)
   cg=nearest(gp['at'],gndvias) if gp else 999
   grounds=[pad(x['ref'],x['pin'])['at'] for x in D['components'][ref]['pins'] if x['net']=='GND' and any(y['pin']==x['pin'] for y in F[ref]['pads'])]
   dg=min([nearest(pp['at'],gndvias)]+[nearest(g,gndvias) for g in grounds])
   nv=len([v for v in V if v['net']==p['net'] and dist(v['at'],pp['at'])<2])
   f.write(f"{ref} {p['pin']} {p['net']} {cr} {dd:.3f} {cg:.3f} {dg:.3f} {nv}\n")
with open('work/ep_vias.txt','w') as f:
 for ref,ep in [('U1','9'),('U20','17'),('U21','65'),('U22','65'),('U40','41')]:
  p=pad(ref,ep); inside=[]
  for v in V:
   if v['net']=='GND' and abs(v['at'][0]-p['at'][0])<=p['size'][0]/2 and abs(v['at'][1]-p['at'][1])<=p['size'][1]/2:inside.append(v)
  f.write(f"{ref} EP{ep} at {p['at']} size {p['size']} GND vias {len(inside)}: {[v['at'] for v in inside]}\n")
def area(poly):return abs(sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))/2)
with open('work/switch_nodes.txt','w') as f:
 for n in ['U1_SW','U2_SW','U3_SW','U40_SW']:
  zs=[z for z in B['zones'] if z['net']==n]; ss=[s for s in S if s['net']==n]
  za=sum(area(poly) for z in zs for poly in z['polygons']);ta=sum(dist(s['start'],s['end'])*s['width'] for s in ss)
  f.write(f"{n}: zones={[(z['layers'],za) for z in zs]} track_area={ta:.3f} track_length={sum(dist(s['start'],s['end']) for s in ss):.3f} widths={sorted(set(s['width'] for s in ss))} vias={len([v for v in V if v['net']==n])}\n")
