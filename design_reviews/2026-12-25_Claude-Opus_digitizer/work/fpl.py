from geo import *
from collections import defaultdict
d=defaultdict(list)
for r,f in FP.items(): d[f['name']].append(r)
for n in sorted(d): print(n,len(d[n]),d[n][:8])
