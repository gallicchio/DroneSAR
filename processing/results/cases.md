# The farm through the modelled chain, eight ways

SIMULATED by `python3 processing/compare.py`. Nothing is measured.

## In short

| farm at | at the jack | between the panels | corner reflector against the ideal image | grass over the image's noise: HH, VV | noise figure with everything in: HH, VV | the leakage's share of the noise, VV | a converter over its range |
|---|---|---|---|---|---|---|---|
| 300 m | 100 mW | as computed: 75 dB (HH), 57 dB (VV) | -0.5 dB | 35.6, 36.1 dB | 3.4, 3.6 dB | 6 % | never |
| 300 m | 100 mW | 45 dB | -0.5 dB | 32.2, 33.0 dB | 6.8, 6.8 dB | 55 % | after every sweep, not within one |
| 300 m | 250 mW | as computed: 75 dB (HH), 57 dB (VV) | +3.5 dB | 39.6, 39.7 dB | 3.4, 4.1 dB | 16 % | never |
| 300 m | 250 mW | 45 dB | +3.5 dB | 33.7, 34.5 dB | 9.3, 9.3 dB | 75 % | after every sweep, not within one |
| 1000 m | 100 mW | as computed: 75 dB (HH), 57 dB (VV) | -0.5 dB | 19.3, 20.2 dB | 3.3, 3.6 dB | 6 % | never |
| 1000 m | 100 mW | 45 dB | -0.4 dB | 16.2, 17.3 dB | 6.6, 6.6 dB | 52 % | after every sweep, not within one |
| 1000 m | 250 mW | as computed: 75 dB (HH), 57 dB (VV) | +3.5 dB | 23.3, 23.7 dB | 3.4, 4.0 dB | 14 % | never |
| 1000 m | 250 mW | 45 dB | +3.5 dB | 17.8, 18.8 dB | 9.0, 9.0 dB | 73 % | after every sweep, not within one |

## What the image shows

Powers in dB over the grass of the ideal image at 300 m (HH, no noise), which is -164.4 dBm at the jack for a point that fills one cell. Ideal: the tutorial's own arithmetic on the same echoes, no noise. Twin: read back from the modelled circuit's recording. The noise is the image of the same radar with nothing in front of it.

| farm at | at the jack | between the panels | channel | corner reflector: ideal, twin | grass: ideal, twin | barn's shadow: ideal, twin | image's noise: the tutorial's, the twin's (foretold from the chain's numbers) | grass over noise | noise figure, all in | what the noise is made of |
|---|---|---|---|---|---|---|---|---|---|---|
| 300 m | 100 mW | as computed, 75 dB | HH | 37.0, 36.5 | 0.0, -0.4 | -65.9, -35.9 | -34.9, -36.0 (-36.0) | 35.6 dB | 3.4 dB | the receiver's own noise 94 %; the converter 5 % |
| 300 m | 100 mW | as computed, 57 dB | VV | 37.1, 36.6 | 1.8, 1.4 | -65.5, -34.3 | -33.9, -34.7 (-34.7) | 36.1 dB | 3.6 dB | the receiver's own noise 88 %; the synthesizer's noise on the leakage 6 %; the converter 5 % |
| 300 m | 100 mW | 45 dB | HH | 37.0, 36.5 | 0.0, -0.4 | -65.9, -32.4 | -34.9, -32.5 (-32.6) | 32.2 dB | 6.8 dB | the synthesizer's noise on the leakage 47 %; the receiver's own noise 43 %; the demodulator beside the leakage 8 % |
| 300 m | 100 mW | 45 dB | VV | 37.1, 36.6 | 1.8, 1.4 | -65.5, -31.2 | -33.9, -31.5 (-31.6) | 33.0 dB | 6.8 dB | the synthesizer's noise on the leakage 47 %; the receiver's own noise 43 %; the demodulator beside the leakage 8 % |
| 300 m | 250 mW | as computed, 75 dB | HH | 37.0, 40.5 | 0.0, 3.6 | -65.9, -35.9 | -34.9, -35.9 (-36.0) | 39.6 dB | 3.4 dB | the receiver's own noise 94 %; the converter 5 % |
| 300 m | 250 mW | as computed, 57 dB | VV | 37.1, 40.6 | 1.8, 5.4 | -65.5, -33.8 | -33.9, -34.2 (-34.2) | 39.7 dB | 4.1 dB | the receiver's own noise 80 %; the synthesizer's noise on the leakage 14 %; the converter 4 % |
| 300 m | 250 mW | 45 dB | HH | 37.0, 40.5 | 0.0, 3.6 | -65.9, -29.9 | -34.9, -30.0 (-30.0) | 33.7 dB | 9.3 dB | the synthesizer's noise on the leakage 66 %; the receiver's own noise 24 %; the demodulator beside the leakage 9 % |
| 300 m | 250 mW | 45 dB | VV | 37.1, 40.6 | 1.8, 5.4 | -65.5, -28.7 | -33.9, -29.0 (-29.0) | 34.5 dB | 9.3 dB | the synthesizer's noise on the leakage 66 %; the receiver's own noise 24 %; the demodulator beside the leakage 9 % |
| 1000 m | 100 mW | as computed, 75 dB | HH | 16.3, 15.8 | -16.3, -16.6 | -78.2, -35.7 | -34.9, -36.0 (-36.0) | 19.3 dB | 3.3 dB | the receiver's own noise 94 %; the converter 5 % |
| 1000 m | 100 mW | as computed, 57 dB | VV | 16.3, 15.8 | -14.2, -14.5 | -76.4, -34.8 | -33.9, -34.8 (-34.7) | 20.2 dB | 3.6 dB | the receiver's own noise 89 %; the synthesizer's noise on the leakage 6 %; the converter 5 % |
| 1000 m | 100 mW | 45 dB | HH | 16.3, 15.9 | -16.3, -16.6 | -78.2, -32.3 | -34.9, -32.9 (-32.8) | 16.2 dB | 6.6 dB | the receiver's own noise 45 %; the synthesizer's noise on the leakage 44 %; the demodulator beside the leakage 8 % |
| 1000 m | 100 mW | 45 dB | VV | 16.3, 15.8 | -14.2, -14.5 | -76.4, -31.9 | -33.9, -31.8 (-31.8) | 17.3 dB | 6.6 dB | the receiver's own noise 45 %; the synthesizer's noise on the leakage 44 %; the demodulator beside the leakage 8 % |
| 1000 m | 250 mW | as computed, 75 dB | HH | 16.3, 19.8 | -16.3, -12.7 | -78.2, -35.8 | -34.9, -36.0 (-36.0) | 23.3 dB | 3.4 dB | the receiver's own noise 94 %; the converter 5 % |
| 1000 m | 250 mW | as computed, 57 dB | VV | 16.3, 19.8 | -14.2, -10.6 | -76.4, -34.5 | -33.9, -34.3 (-34.3) | 23.7 dB | 4.0 dB | the receiver's own noise 81 %; the synthesizer's noise on the leakage 13 %; the converter 4 % |
| 1000 m | 250 mW | 45 dB | HH | 16.3, 19.8 | -16.3, -12.7 | -78.2, -29.7 | -34.9, -30.4 (-30.3) | 17.8 dB | 9.0 dB | the synthesizer's noise on the leakage 63 %; the receiver's own noise 26 %; the demodulator beside the leakage 9 % |
| 1000 m | 250 mW | 45 dB | VV | 16.3, 19.8 | -14.2, -10.5 | -76.4, -29.5 | -33.9, -29.4 (-29.3) | 18.8 dB | 9.0 dB | the synthesizer's noise on the leakage 63 %; the receiver's own noise 26 %; the demodulator beside the leakage 9 % |

## What the converters saw

H receiver, V receiver. A converter's range is -8192 to 8191 steps. "During a sweep" is from 25 us after the trigger to 5 us before the sweep's end.

| farm at | at the jack | between the panels | leakage at the jack while V sends, dBm | the leakage during a sweep, steps | the largest number in a whole period, steps | samples over range in a sweep, and where | the echoes' peak during a sweep, steps (bits with the sign) | noise, steps rms |
|---|---|---|---|---|---|---|---|---|
| 300 m | 100 mW | as computed | -50.5, -37.4 | 0.2, 1.1 | 540, 2389 | none | 43.8 (6.5), 29.1 (5.9) | 3.5, 3.5 |
| 300 m | 100 mW | 45 dB | -25.5, -25.5 | 4.2, 4.2 | 9019, 8916 | **24, all in packet 20 of 0 to 20** (the attenuator shuts 1003 us after the trigger, the amplifier goes off at 1006); none between | 43.8 (6.5), 29.1 (5.9) | 3.8, 3.7 |
| 300 m | 250 mW | as computed | -46.5, -33.4 | 0.4, 1.7 | 859, 3881 | none | 69.4 (7.1), 46.1 (6.5) | 3.5, 3.5 |
| 300 m | 250 mW | 45 dB | -21.5, -21.5 | 6.6, 6.6 | 11817, 11059 | **64, all in packet 20 of 0 to 20** (the attenuator shuts 1003 us after the trigger, the amplifier goes off at 1006); none between | 69.4 (7.1), 46.1 (6.5) | 4.0, 4.0 |
| 1000 m | 100 mW | as computed | -50.5, -37.4 | 0.2, 1.1 | 538, 2372 | none | 3.4 (2.8), 3.1 (2.7) | 3.5, 3.5 |
| 1000 m | 100 mW | 45 dB | -25.5, -25.5 | 4.2, 4.2 | 9016, 8914 | **24, all in packet 20 of 0 to 20** (the attenuator shuts 1003 us after the trigger, the amplifier goes off at 1006); none between | 3.4 (2.8), 3.1 (2.7) | 3.8, 3.7 |
| 1000 m | 250 mW | as computed | -46.5, -33.4 | 0.4, 1.7 | 853, 3852 | none | 5.3 (3.4), 5.0 (3.3) | 3.5, 3.5 |
| 1000 m | 250 mW | 45 dB | -21.5, -21.5 | 6.6, 6.6 | 11816, 11033 | **64, all in packet 20 of 0 to 20** (the attenuator shuts 1003 us after the trigger, the amplifier goes off at 1006); none between | 5.3 (3.4), 5.0 (3.3) | 4.0, 4.0 |
