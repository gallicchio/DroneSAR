from geo import *
for r in ('J1','J3','J4','J5','J6','J2','J7','J8'):
    f=FP[r]; print(r,f['name'],f['x'],f['y'],f['r'],f['layer'])
    for q in f['pads']: print('   ',q['num'],q['type'][:4],round(q['x'],3),round(q['y'],3),q['w'],q['h'],q['drill'],q['net'],q['zc'])
    for g in kids(f['raw'],'fp_text'): print('  text',g[1:4],kid(g,'layer')[1])
