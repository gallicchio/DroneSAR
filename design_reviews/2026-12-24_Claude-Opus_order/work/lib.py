import re,json,csv,math,os
B='./'      # the folder that holds project/ (the made copy) and work/: the reviewer's own path was here
P=B+'project/'
def sx(t):
    out=[];st=[out]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)',t):
        if m.group(2)=='(':
            n=[];st[-1].append(n);st.append(n)
        elif m.group(2)==')': st.pop()
        else: st[-1].append(m.group(1) if m.group(1) is not None else m.group(3))
    return out[0]
def g(n,k): return next((x for x in n if isinstance(x,list) and x and x[0]==k),None)
def ga(n,k): return [x for x in n if isinstance(x,list) and x and x[0]==k]
def rot(x,y,a):           # kicad: y down, positive angle = CCW on screen
    a=math.radians(a); return x*math.cos(a)+y*math.sin(a), -x*math.sin(a)+y*math.cos(a)
OX,OY=150,158             # aux origin -> gerber coords (x-150, 158-y)
def board():
    b=sx(open(P+'board/DroneSAR-C.kicad_pcb').read())
    fps={}
    for f in ga(b,'footprint'):
        at=[float(v) for v in g(f,'at')[1:]]; at+= [0]*(3-len(at))
        pr={x[1]:x[2] for x in ga(f,'property')}
        o=dict(name=f[1],side=g(f,'layer')[1],x=at[0]-OX,y=OY-at[1],rot=at[2],prop=pr,attr=(g(f,'attr') or [])[1:],raw=f,pads=[])
        for p in ga(f,'pad'):
            pa=[float(v) for v in g(p,'at')[1:]]; pa+=[0]*(3-len(pa))
            dx,dy=rot(pa[0],pa[1],at[2]); sz=[float(v) for v in g(p,'size')[1:]]
            dr=g(p,'drill')
            net=g(p,'net'); pf=g(p,'pinfunction')
            o['pads'].append(dict(n=p[1],type=p[2],shape=p[3],x=o['x']+dx,y=o['y']-dy,lx=pa[0],ly=pa[1],a=pa[2],w=sz[0],h=sz[1],
              layers=g(p,'layers')[1:],drill=dr[1:] if dr else None,net=net[-1] if net else '',pf=pf[1] if pf else '',raw=p))
        r=pr.get('Reference','?'); 
        if r in fps or r in('','?'): r=r+'#%d'%len(fps)
        fps[r]=o
    return b,fps
def jlc(code):
    d=json.load(open(P+'jlc/jlc_footprint_cache.json')) if not hasattr(jlc,'d') else jlc.d
    jlc.d=d
    if code not in d: return None
    s=next(r for r in d[code]['result'] if str(r['docType'])=='4')['svg']
    body=s[s.find('</style>'):]
    o=[float(v) for v in re.search(r'c_origin="([^"]+)"',body).group(1).split(',')]
    para=re.search(r'c_para="([^"]*)"',body).group(1)
    pads=[]
    for m in re.finditer(r'<g [^>]*c_partid="part_pad"[^>]*>',body):
        t=m.group(0); A=dict(re.findall(r'([\w-]+)="([^"]*)"',t))
        po=[float(v) for v in A['c_origin'].split(',')]
        pads.append(dict(n=A.get('number') or A.get('c_number') or '',x=(po[0]-o[0])*.254,y=-(po[1]-o[1])*.254,w=float(A.get('c_width',0))*.254,h=float(A.get('c_height',0))*.254,rot=A.get('c_rotation'),hole=A.get('c_hole'),A=A))
    return dict(para=para,pads=pads,body=body,o=o)
def cpl(f='jlcpcb_upload'):
    r={}
    for l in csv.DictReader(open(P+'order/DroneSAR-C_cpl_%s.csv'%f)):
        r[l['Designator']]=(float(l['Mid X'][:-2]),float(l['Mid Y'][:-2]),l['Layer'],float(l['Rotation']))
    return r
def bom(): return list(csv.DictReader(open(P+'order/DroneSAR-C_bom.csv')))
