#!/usr/bin/env python3
import json,math,collections
B=json.load(open('work/board.json'));F=B['footprints'];V=B['vias']
print('Vias',collections.Counter((v['size'],v['drill'],(v['size']-v['drill'])/2) for v in V))
mins=[]
for r,f in F.items():
 for p in f['pads']:
  if p['drill'] and p['drill'][0]!='oval':
   d=float(p['drill'][0]);ring=(min(p['size'])-d)/2;mins.append((ring,r,p['pin'],p['size'],d,p['type']))
print('Minimum circular plated-pad rings',sorted(mins)[:15])
intersections=[]
for r,f in F.items():
 for p in f['pads']:
  if p['type']!='smd':continue
  for v in V:
   # conservative axis-aligned bounding box; enough to identify the fabrication requirement
   if abs(v['at'][0]-p['at'][0])<=p['size'][0]/2 and abs(v['at'][1]-p['at'][1])<=p['size'][1]/2:intersections.append((r,p['pin'],id(v)))
print('via/SMD-pad intersections',len(intersections),'unique pads',len(set((r,p) for r,p,i in intersections)))
print('unique vias by coordinates',len(set(tuple(next(v['at'] for v in V if id(v)==i)) for r,p,i in intersections)))
for r in ['J5','J6','J8','H1','H2','H3','H4','J3','J4']:
 f=F[r];print(r,'at',f['at'],'layer',f['layer'],'pads',len(f['pads']))
