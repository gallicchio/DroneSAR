#!/usr/bin/env python3
"""Ideal differential small-signal filter, using netlist component values."""
import math,cmath
R=47*2;L=2.2e-6*2;C=82e-12;Rf=2490;Cf=5.1e-12
f0=1/(2*math.pi*math.sqrt(L*C));q=math.sqrt(L/C)/R;ff=1/(2*math.pi*Rf*Cf)
print(f'Output LC: f0={f0/1e6:.4f} MHz Q={q:.4f}; FDA feedback pole={ff/1e6:.4f} MHz')
def H(f,head=False):
 s=2j*math.pi*f
 h=1/(L*C*s*s+R*C*s+1)/(1+s*Rf*Cf)
 if head:h/=1+s*(1/(2*math.pi*5.6e6))
 return 20*math.log10(abs(h))
for head in [False,True]:
 vals=[(f,H(f,head)) for f in [150e3+1e3*i for i in range(3451)]]
 print('head pole included',head,'band extrema dB',min(v for f,v in vals),max(v for f,v in vals),'gain range',max(v for f,v in vals)-min(v for f,v in vals))
 for f in [150e3,1e6,3.6e6,5.6e6,8e6,10e6,46e6,50e6]:print(f/1e6,H(f,head))
print('attenuation relative to 150kHz, with head pole, at 46MHz',H(46e6,True)-H(150e3,True))
