from geo import *
from shapely.geometry import Polygon,Point
# vias of a net inside its F.Cu pours (source side) and near given parts
for n in ('VBAT','V6','3V3','1V1','1V0','GND'):
    for z in ZON:
        if z['net']==n and 'F.Cu' in z['layers'] and n!='GND':
            for l,P in z['fill']:
                k=[v for v in VIA if v['net']==n and Polygon(P).buffer(.1).contains(Point(v['x'],v['y']))]
                b=Polygon(P).bounds
                print(n,z['prio'],[round(a,1) for a in b],'vias',[(round(v['x'],2),round(v['y'],2),v['h']) for v in k])
