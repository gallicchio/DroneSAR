from geo import *
import sys
for r in sys.argv[1:]:
    f=FP[r]; print(r,f['name'],f['x'],f['y'],'rot',f['r'],f['layer'])
    for p in kids(f['raw'],'pad'):
        a=kid(p,'at'); s=kid(p,'size'); n=kid(p,'net')
        print('  ',p[1],p[2],p[3],a[1:],s[1:],n[-1] if n else '',(kid(p,'zone_connect') or [0,''])[1], kid(p,'layers')[1:], 'prims' if kid(p,'primitives') else '')
