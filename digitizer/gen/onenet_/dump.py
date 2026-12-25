# Run by KiCad's python: a built board's copper as json (board millimetres), for ../onenet.py. After ECP5-white-rabbit's tools/onenet/dump.py.
import pcbnew,json,sys
b=pcbnew.LoadBoard(sys.argv[1]); mm=lambda v:v/1e6
o={'tracks':[],'vias':[],'pads':[],'zones':[]}
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: o['vias'].append([t.GetNetname(),mm(t.GetX())-150,mm(t.GetY())-100,mm(t.GetWidth(pcbnew.F_Cu)),mm(t.GetDrill()),t.IsLocked()])
    else: o['tracks'].append([t.GetNetname(),t.GetLayerName(),mm(t.GetStart().x)-150,mm(t.GetStart().y)-100,mm(t.GetEnd().x)-150,mm(t.GetEnd().y)-100,mm(t.GetWidth()),t.IsLocked()])
for f in b.GetFootprints():
    for p in f.Pads():
        ls=[l for l in ('F.Cu','B.Cu') if p.IsOnLayer(b.GetLayerID(l))]
        if not ls: continue
        poly=p.GetEffectivePolygon(b.GetLayerID(ls[0]),pcbnew.ERROR_INSIDE)
        pts=[[mm(poly.COutline(0).CPoint(i).x)-150,mm(poly.COutline(0).CPoint(i).y)-100] for i in range(poly.COutline(0).PointCount())]
        o['pads'].append([p.GetNetname(),f.GetReference()+'.'+p.GetNumber(),ls,mm(p.GetPosition().x)-150,mm(p.GetPosition().y)-100,pts,mm(p.GetDrillSize().x)])
for z in list(b.Zones())+[z for f in b.GetFootprints() for z in f.Zones()]:
    if z.GetIsRuleArea():
        c=z.Outline().COutline(0); o.setdefault('areas',[]).append([z.GetDoNotAllowTracks(),z.GetDoNotAllowVias(),[b.GetLayerName(l) for l in z.GetLayerSet().Seq()],[[mm(c.CPoint(k).x)-150,mm(c.CPoint(k).y)-100] for k in range(c.PointCount())]]); continue
    c=z.Outline().COutline(0); O=[[mm(c.CPoint(k).x)-150,mm(c.CPoint(k).y)-100] for k in range(c.PointCount())]
    for l in z.GetLayerSet().Seq():
        n=b.GetLayerName(l); ps=z.GetFilledPolysList(l)
        if z.GetNetname()!='GND': o.setdefault('pours',[]).append([z.GetNetname(),n,O])
        for i in range(ps.OutlineCount()):
            c=ps.COutline(i); o['zones'].append([z.GetNetname(),n,[[mm(c.CPoint(k).x)-150,mm(c.CPoint(k).y)-100] for k in range(c.PointCount())],[[[mm(ps.CHole(i,h).CPoint(k).x)-150,mm(ps.CHole(i,h).CPoint(k).y)-100] for k in range(ps.CHole(i,h).PointCount())] for h in range(ps.HoleCount(i))]])
json.dump(o,open(sys.argv[2],'w'))
