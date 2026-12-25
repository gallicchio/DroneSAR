from geo import *
f=FP['J1']['raw']
for g in f:
    if isinstance(g,list) and g[0] in('fp_line','fp_poly','fp_text','fp_circle','fp_arc','descr','property','model'): print(g)
for r in ('H1','H2','H3','H4'): print(r,FP[r]['x'],FP[r]['y'],FP[r]['layer'],[(p['w'],p['drill'],p['type']) for p in FP[r]['pads']])
