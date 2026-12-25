import math
def rip(V,Vin,L,f,C,esr): 
    dI=V*(1-V/Vin)/(L*f); return dI, dI/(8*f*C), dI*esr
for nm,V,Vin,L,f,C,e in (('V6 (22 V in)',6.12,22,10e-6,500e3,60e-6,2e-3),('V6 (12 V in)',6.12,12,10e-6,500e3,60e-6,2e-3),('3V3',3.3,6.12,4.7e-6,1e6,50e-6,2e-3),('1V1',1.1,6.12,2.2e-6,1e6,60e-6,2e-3)):
    a,b,c=rip(V,Vin,L,f,C,e); r=math.hypot(b,c); print('%-14s ripple current %.2f A pp, voltage %.2f mV pp, first harmonic about %.0f uV rms'%(nm,a,r*1e3,r/2/1.414*.85*1e6))
# floor in a 1 ms sweep, referred to the head's pair
for nm,n in (('head 495 nV/rtHz',495e-9),('converter 26.6 nV /0.2275',26.6e-9/.2275),('driver 11.7 nV/.2275',11.7e-9/.2275)): print(nm,'-> in 1 kHz %.1f uV rms at the pair'%(n*math.sqrt(1000)*1e6))
# loop of U1
gm,gp=350e-6,17; R=22.1e3
for C in (50e-6,80e-6): print('U1 crossover kHz with C=%.0f uF: %.0f'%(C*1e6,gm*R*gp*.8/6.12/(2*math.pi*C)/1e3))
print('zero kHz %.2f pole kHz %.0f'%(1/(2*math.pi*R*4.7e-9)/1e3,1/(2*math.pi*R*22e-12)/1e3))
print('OVLO: pin at 6.12 V %.3f; trip %.2f V; reconnect typ %.2f, min %.2f, max %.2f'%(6.12*10/55.3,1.2*5.53,1.09*5.53,1.076*5.53,1.116*5.53))
for R2 in (46.4,47.5,48.7,49.9):
    k=(R2+10)/10; print('R702 %.1fk: pin %.3f V at 6.12, %.3f at 6.25; trip %.2f; reconnect min..max %.2f..%.2f'%(R2,6.12/k,6.25/k,1.2*k,1.076*k,1.116*k))
