#!/usr/bin/env python3
import re, csv, json, math, os
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
ROOT='project'
OUT='work'

# Small, general S-expression reader for the supplied KiCad text files.
def sexpr(text):
    toks=re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+',text)
    def rec(i):
        assert toks[i]=='('; i+=1; a=[]
        while toks[i]!=')':
            if toks[i]=='(':
                v,i=rec(i); a.append(v)
            else:
                t=toks[i]; i+=1
                if t.startswith('"'):
                    t=bytes(t[1:-1],'utf8').decode('unicode_escape')
                a.append(t)
        return a,i+1
    return rec(0)[0]
def kids(n,name): return [x for x in n[1:] if isinstance(x,list) and x and x[0]==name]
def kid(n,name):
    a=kids(n,name); return a[0] if a else None
def val(n,name,default=None):
    a=kid(n,name); return a[1] if a and len(a)>1 else default
def prop(n,name):
    for a in kids(n,'property'):
        if len(a)>2 and a[1]==name:return a[2]
def num(x):
    try:return float(x)
    except:return 0.0

def rot(x,y,a):
    c=math.cos(math.radians(a));s=math.sin(math.radians(a))
    return x*c-y*s,x*s+y*c

def krot(x,y,a):
    # KiCad board coordinates have Y down; its positive angle maps this way.
    c=math.cos(math.radians(a));s=math.sin(math.radians(a))
    return x*c+y*s,-x*s+y*c

def load_board():
    b=sexpr(open(ROOT+'/board/DroneSAR-C.kicad_pcb').read())
    fps={}
    for f in kids(b,'footprint'):
        ref=prop(f,'Reference'); at=kid(f,'at'); x,y=map(num,at[1:3]); a=num(at[3]) if len(at)>3 else 0
        layer=val(f,'layer'); pads=[]
        for p in kids(f,'pad'):
            pat=kid(p,'at'); px,py=map(num,pat[1:3]); pa=num(pat[3]) if len(pat)>3 else 0
            dx,dy=krot(px,py,a)
            size=kid(p,'size'); drill=kid(p,'drill')
            pads.append(dict(number=p[1],type=p[2],shape=p[3],lx=px,ly=py,x=x+dx,y=y+dy,
                             angle=pa,size=list(map(num,size[1:3])) if size else [],
                             drill=list(map(num,[v for v in drill[1:] if re.match(r'^[\d.]+$',v)])) if drill else [],
                             net=val(p,'net',''),layers=[z for z in p if isinstance(z,list) and z[0]=='layers'],raw=p))
        fps[ref]=dict(ref=ref,name=f[1].split(':')[-1],full_name=f[1],value=prop(f,'Value'),x=x,y=y,angle=a,layer=layer,
                      side='Top' if layer=='F.Cu' else 'Bottom',pads=pads,attrs=kid(f,'attr'),raw=f)
    nets={int(n[1]):n[2] for n in kids(b,'net')}
    vias=[]
    for v in kids(b,'via'):
        at=kid(v,'at');vias.append(dict(x=num(at[1]),y=num(at[2]),size=num(val(v,'size')),drill=num(val(v,'drill')),
                                       layers=kid(v,'layers')[1:],net=val(v,'net','')))
    holes=[]
    for ref,f in fps.items():
        for p in f['pads']:
            if p['drill']:holes.append(dict(ref=ref,pad=p['number'],x=p['x'],y=p['y'],drill=p['drill'],type=p['type']))
    zones=[]
    for z in kids(b,'zone'):
        polys=[]
        for fp in kids(z,'filled_polygon'):
            pts=kid(fp,'pts');polys.append([(num(xy[1]),num(xy[2])) for xy in kids(pts,'xy')])
        zones.append(dict(net=val(z,'net_name'),layer=val(z,'layer'),layers=kid(z,'layers'),polygons=polys))
    graphics=[]
    for typ in ['gr_line','gr_arc','gr_rect','gr_circle','gr_text']:
        for g in kids(b,typ):graphics.append((typ,g))
    return dict(root=b,fps=fps,nets=nets,vias=vias,holes=holes,zones=zones,graphics=graphics)

def cpl(path):
    with open(path,newline='') as f:
        return {r['Designator']:dict(ref=r['Designator'],x=float(r['Mid X'][:-2]),y=float(r['Mid Y'][:-2]),side=r['Layer'],angle=float(r['Rotation'])) for r in csv.DictReader(f)}
def bom():
    rows=[]
    with open(ROOT+'/order/DroneSAR-C_bom.csv',newline='') as f:
        for r in csv.DictReader(f):
            for ref in r['Designator'].split(','):rows.append(dict(ref=ref,comment=r['Comment'],footprint=r['Footprint'],code=r['LCSC Part #']))
    return rows

def jlc_pads(code):
    cache=json.load(open(ROOT+'/jlc/jlc_footprint_cache.json'))
    if code not in cache:return None,None
    docs=[x for x in cache[code].get('result',[]) if x.get('docType')==4]
    if not docs:return None,None
    svg=docs[0]['svg'];root=ET.fromstring(svg)
    body=None
    for e in root.iter():
        if 'c_origin' in e.attrib and any('c_partid' in c.attrib and c.attrib['c_partid']=='part_pad' for c in e.iter()):body=e;break
    if body is None:return None,None
    ox,oy=map(float,body.attrib['c_origin'].split(','));pads={}
    for e in body.iter():
        if e.attrib.get('c_partid')=='part_pad' and 'number' in e.attrib:
            x,y=map(float,e.attrib['c_origin'].split(','))
            # EasyEDA SVG Y down -> usual JLCPCB Cartesian Y up; 0.254 mm/SVG unit.
            pads[e.attrib['number']]=((x-ox)*.254,-(y-oy)*.254)
    return pads,body.attrib.get('c_para','')

def t1(board,native,upload,bomrows):
    codes={r['ref']:r['code'] for r in bomrows};cache=json.load(open(ROOT+'/jlc/jlc_footprint_cache.json'))
    rows=[]
    for ref,n in native.items():
        f=board['fps'][ref];u=upload.get(ref);code=codes.get(ref,'')
        jp,pkg=jlc_pads(code)
        required=len(f['pads'])>2 or ref.startswith(('D','Y','J','FL','T')) or any(x in f['value'].upper() for x in ['SMAJ','ESD'])
        row=dict(ref=ref,value=f['value'],code=code,footprint=f['name'],pads=len(f['pads']),required=required,
                 board_pad1='',native_x=n['x'],native_y=n['y'],native_angle=n['angle'],side=n['side'],upload_angle=u['angle'] if u else None,
                 jlc_package=pkg or 'NO DRAWING',jlc_pad1='',fit_angle='',worst_mm='',origin_shift_mm='',status='',pad_errors='')
        if f['pads']:
            p1=next((p for p in f['pads'] if p['number']=='1'),f['pads'][0]);row['board_pad1']=f"{p1['x']:.4f},{p1['y']:.4f},{f['side']}"
        if not u:row['status']='NOT IN UPLOAD'
        elif not jp:row['status']='NO JLC DRAWING'
        else:
            if '1' in jp:row['jlc_pad1']=f'{jp["1"][0]:.4f},{jp["1"][1]:.4f}'
            # Compare upload library drawing directly with expected board pads in CPL coordinates.
            expected=defaultdict(list)
            for p in f['pads']:
                if p['number']: expected[p['number']].append((p['x']-150,158-p['y']))
            common=sorted(set(expected)&set(jp),key=lambda x:(len(x),x))
            transformed={k:(u['x']+rot(x,y,u['angle'])[0],u['y']+rot(x,y,u['angle'])[1]) for k,(x,y) in jp.items()}
            # Multiple same-number board pads are legal split thermal pads; use the closest one.
            errs={k:min(math.hypot(transformed[k][0]-q[0],transformed[k][1]-q[1]) for q in expected[k]) for k in common}
            row['worst_mm']=f'{max(errs.values()):.4f}' if errs else ''
            row['origin_shift_mm']=f'{math.hypot(u["x"]-n["x"],u["y"]-n["y"]):.4f}'
            bad={k:round(v,4) for k,v in errs.items() if v>.35}
            missing=sorted(set(expected)-set(jp));extra=sorted(set(jp)-set(expected))
            row['pad_errors']=json.dumps({'bad':bad,'missing':missing,'extra':extra})
            row['fit_angle']=f'{(u["angle"]-n["angle"])%360:g}'
            row['status']='PASS' if not bad and not missing else 'FAIL'
        rows.append(row)
    return rows

if __name__=='__main__':
    b=load_board();n=cpl(ROOT+'/order/DroneSAR-C_cpl_kicad_native.csv');u=cpl(ROOT+'/order/DroneSAR-C_cpl_jlcpcb_upload.csv');br=bom()
    print('footprints',len(b['fps']),'native',len(n),'upload',len(u),'BOM refs',len(br),'BOM codes',len(set(r['code'] for r in br)))
    print('sides board',Counter(f['side'] for f in b['fps'].values()),'native',Counter(r['side'] for r in n.values()),'upload',Counter(r['side'] for r in u.values()))
    print('vias',len(b['vias']),'footprint holes',len(b['holes']),'zones',len(b['zones']),'zone polys',sum(len(z['polygons']) for z in b['zones']))
    print('not native',sorted(set(b['fps'])-set(n)));print('not upload',sorted(set(n)-set(u)))
    print('bom not board',sorted(set(r['ref'] for r in br)-set(b['fps'])));print('board not bom',sorted(set(b['fps'])-set(r['ref'] for r in br)))
    rows=t1(b,n,u,br)
    fields=list(rows[0]);w=csv.DictWriter(open(OUT+'/t1_all.csv','w',newline=''),fieldnames=fields);w.writeheader();w.writerows(rows)
    print('T1 statuses',Counter(r['status'] for r in rows));print('T1 fails')
    for r in rows:
        if r['status'] not in ('PASS','NO JLC DRAWING'):print(r)
    json.dump(dict(vias=b['vias'],holes=b['holes'],nets=b['nets'],zones=b['zones']),open(OUT+'/board_geometry.json','w'))
