#!/usr/bin/env python3
rt,rb=301e3,36.5e3
for vin in [10.5,11.1,12.0,26.0]:print(f'U1 EN at VBAT={vin:.3f} V: divider-only {vin*rb/(rt+rb):.4f} V; with typical 1.2uA source {vin*rb/(rt+rb)+1.2e-6*(rt*rb/(rt+rb)):.4f} V')
for ven in [1.1,1.2,1.3]:print(f'U1 ideal start for EN={ven:.2f}: {ven*(rt+rb)/rb:.4f} V')
for vref in [.792,.8,.808]:print(f'V6 for Vref={vref}: {vref*(66.5e3+10e3)/10e3:.4f} V')
for vref in [.792,.8,.808]:print(f'3V3 for Vref={vref}: {vref*(14.7e3+4.7e3)/4.7e3:.4f} V; 1V1={vref*(1.78e3+4.7e3)/4.7e3:.4f} V')
print('VOCM',1.8*1000/(680+1000))
print('U7 OVLO if 1.2V',1.2*(45.3e3+10e3)/10e3)
print('VIN_P-to-U8 common-mode resistor errors are negligible: both 10 ohm in series with INA inputs')
for name,vin,vout,l,f,c in [('U1 max',26,6.12,10e-6,500e3,88e-6),('U1 12V',12,6.12,10e-6,500e3,88e-6),('U2',6.12,3.302,4.7e-6,1e6,66e-6),('U3',6.12,1.103,2.2e-6,1e6,66e-6)]:
 d=vout/vin;di=(vin-vout)*d/(l*f);dv=di/(8*f*c)
 print(f'{name}: duty={d:.3f}, inductor ripple={di:.3f} Apk-pk, ideal ceramic ripple={dv*1e3:.3f} mVpk-pk (ESR and DC-bias capacitance loss excluded)')
print('U4 worst ADC LDO power', (3.3351-1.8)*2*85.5e-3, 'W; JEDEC SOT23 temperature rise', (3.3351-1.8)*2*85.5e-3*187.1, 'C')
for i in [.005,.010]: print(f'VBAT_H at battery 10.5 V and {i*1e3:.0f} mA through R706: {10.5-i*100:.2f} V')
print('R706 short power at 26 V',26**2/100,'W')
