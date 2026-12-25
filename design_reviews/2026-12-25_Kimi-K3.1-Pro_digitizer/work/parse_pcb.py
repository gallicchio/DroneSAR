#!/usr/bin/env python3
import json, math
from pathlib import Path
from parse_design import parse,kids,kid,val,P,ROOT

def xy(x): return [float(x[1]),float(x[2])]
def main():
 root=parse(P/'board/DroneSAR-D.kicad_pcb')
 nets={int(n[1]):n[2] for n in kids(root,'net') if len(n)>2 and n[1].isdigit()}
 netcodes={v:k for k,v in nets.items()}
 def netinfo(x):
  n=val(x,'net'); return (netcodes.get(n,0),n)
 fps={}; segments=[]; arcs=[]; vias=[]; zones=[]; edges=[]
 for fp in kids(root,'footprint'):
  ref=val(fp,'property') # not reliable: properties all named
  props={p[1]:p[2] for p in kids(fp,'property')}
  ref=props.get('Reference','?'); at=kid(fp,'at'); fx,fy=float(at[1]),float(at[2]); angle=float(at[3]) if len(at)>3 else 0
  a=math.radians(angle); ca,sa=math.cos(a),math.sin(a)
  pads=[]
  for p in kids(fp,'pad'):
   pos=kid(p,'at'); x,y=float(pos[1]),float(pos[2]); pa=float(pos[3]) if len(pos)>3 else 0
   size=kid(p,'size'); layers=kid(p,'layers'); net=kid(p,'net'); drill=kid(p,'drill')
   pads.append({'pin':p[1],'type':p[2],'shape':p[3],'at':[fx+x*ca+y*sa,fy-x*sa+y*ca], 'local':[x,y], 'angle':angle+pa,'size':[float(size[1]),float(size[2])], 'layers':layers[1:] if layers else [], 'netcode':int(net[1]) if net and net[1].isdigit() else 0,'net':(net[2] if len(net)>2 else net[1]) if net else '', 'drill':drill[1:] if drill else []})
  fps[ref]={'at':[fx,fy],'angle':angle,'layer':val(fp,'layer'),'value':props.get('Value',''),'footprint':fp[1], 'pads':pads,'raw':fp}
 for s in kids(root,'segment'):
  nc,nn=netinfo(s); segments.append({'start':xy(kid(s,'start')),'end':xy(kid(s,'end')),'width':float(val(s,'width')),'layer':val(s,'layer'),'netcode':nc,'net':nn})
 for s in kids(root,'arc'):
  nc,nn=netinfo(s); arcs.append({'start':xy(kid(s,'start')),'mid':xy(kid(s,'mid')),'end':xy(kid(s,'end')),'width':float(val(s,'width')),'layer':val(s,'layer'),'netcode':nc,'net':nn})
 for v in kids(root,'via'):
  nc,nn=netinfo(v); vias.append({'at':xy(kid(v,'at')),'size':float(val(v,'size')),'drill':float(val(v,'drill')),'layers':kid(v,'layers')[1:],'netcode':nc,'net':nn})
 for z in kids(root,'zone'):
  netcode=netcodes.get(val(z,'net'),0); polys=[]
  for poly in kids(z,'polygon'):
   pts=kid(poly,'pts'); polys.append([xy(q) for q in kids(pts,'xy')])
  zones.append({'netcode':netcode,'net':val(z,'net'),'layers':kid(z,'layers')[1:] if kid(z,'layers') else [val(z,'layer')], 'polygons':polys,'filled':kid(z,'filled_polygon') is not None})
 for kind in ['gr_line','gr_arc','gr_circle','gr_rect']:
  for g in kids(root,kind):
   if val(g,'layer')=='Edge.Cuts': edges.append({'kind':kind,'start':xy(kid(g,'start')) if kid(g,'start') else None,'end':xy(kid(g,'end')) if kid(g,'end') else None,'mid':xy(kid(g,'mid')) if kid(g,'mid') else None,'center':xy(kid(g,'center')) if kid(g,'center') else None})
 data={'nets':nets,'footprints':fps,'segments':segments,'arcs':arcs,'vias':vias,'zones':zones,'edges':edges}
 (ROOT/'work/board.json').write_text(json.dumps(data,separators=(',',':')))
 print(len(fps),'footprints',len(segments),'segments',len(arcs),'arcs',len(vias),'vias',len(zones),'zones')
 for ref in ['U1','U2','U3','U5','U7','U10','U20','U21','U22','U40','U50','U60']:
  f=fps[ref];print(ref,f['at'],f['angle'],f['layer'])
if __name__=='__main__': main()
