# What people ask after the talk

Short answers for radio astronomers and quantum physicists, to go with [the slides](SLIDES.md). The numbers come from the design (`python3 tutorial/question_numbers.py` works them out and holds them against
this page). Nothing here is measured.

## About the method

**Does it work?** Nobody knows yet: no board has been built. The circuit, the copper, the antennas and the flight have been simulated, each on its own and then as one chain, and the picture comes out. The first
things that could prove it wrong are the loss from panel to panel, the antennas' frequency, and the drone's path ([what is still open](reviews/2026-12-29-assumptions.md#what-is-still-open-in-the-order-of-what-it-could-cost)).

**Why not simply send a pulse?** Because of its peak. One sweep carries 0.1 mJ. A pulse that tells distances apart as finely lasts 3.8 ns, and to carry as much it would need 26 kW. The sweep spreads the same energy
over a millisecond, at 100 mW. The price is that the transmitter is on while the receiver listens, and most of the circuit's care goes into that.

**Why mix with the sweep, and not record the whole band?** That would be 1.9 GB/s. Mixing with the sweep turns distance into pitch, only the pitches of the distances wanted are kept, and 26 MB/s are left, which a
Raspberry Pi can write.

**Could it be done passively, with the ground's own heat?** Not by flying one antenna past. In this band heat has a new phase after about 4 ns. Echoes can be added over eight seconds only
because each is compared with the very wave that was sent. A passive telescope has to compare two places at the same moment. That is why it has many dishes, and why one dish and patience do not make a VLA.

**How sharp could it be?** Along the track, sharpness comes from the angles from which a thing is seen, not from its distance. Fly the 190 m in which it stays in a panel's beam, 300 m away, and it is 43 mm. The tutorial's farm
stops at 40 m and 19 cm. In distance only the sweep's width counts: 0.57 m, because the band is that wide.

**Does Wi-Fi not drown it?** Wi-Fi shares the band, and no filter can help. But a Wi-Fi channel stands still in frequency while the sweep runs past it: one of 20 MHz is heard for a tenth of the sweep, as a short streak. The ground looks nearly the
same from one sweep to the next, a stranger does not, so the streak can be found, and what the ground would have said there is worked out from everything else that was measured. In the simulation a suburb's Wi-Fi adds 5.2 dB of noise to
the picture, and 0.2 are left after that (0.6 if its channels are 80 MHz wide, as many now are); a campus's adds 12.5, and 2.9 are left. How much there really is above a field nobody has measured: the first flight will only listen.

**Does its own computer not disturb it?** It may, and that is one of the first things to measure. A clock's harmonic is a steady tone, and fifteen of them, each a third of a picowatt (-95 dBm) at the antenna's plug, would add 4.7 dB of noise. They are found by the
one thing that they all do, running through the receiver's band at the sweep's own pace, and 0.4 dB are left.

**What does the air do?** To a radio astronomer, very little. It delays the wave by 10 cm of path in 300 m, which moves the whole picture a little. What would blur it is a change during the flight, and one degree
over the whole path is 0.4 mm in 300 m, or 1.3 mm in 1 km, where 3.2 mm may be.

**Is there closure phase?** No: that needs three antennas at one moment. What is left is self-calibration on the brightest things. It has the freedom it always has: a constant and a steady drift of the path cannot be seen,
and only move the picture.

## For radio astronomers

**Could this receiver see the Sun?** As a demonstration, yes. A panel would collect at least 1.2 K from the quiet Sun, and in one second the noise scatters by 0.2 K, if the receiver's gain holds still. It will not
hold still enough, so the panel has to be swung on and off the Sun. (Estimate: the Sun's flux is taken as the [64 solar flux units](https://sohoftp.nascom.nasa.gov/sdb/ydb/indices_flux_raw/docs/penticton.txt) of its quietest days at 10.7 cm; at 5 cm it is brighter.) The
high-pass filters do not mind: noise is at every pitch.

**And as two elements of an interferometer?** Both receivers share one oscillator and one sampling clock, so they are coherent, over 3 MHz. They are wired to the two polarizations of one panel. With the second one on a panel of
its own it would be a two-element interferometer for the Sun, and a good exercise. It has not been designed for that or tried.

**Why not cool it?** The ground is at 290 K and the receiver adds 280. Perfect cooling would win 2.9 dB. Sending 250 mW and not 100 wins 3.4.

## For quantum physicists

**Would squeezed light help?** No. Squeezing takes noise out of the vacuum's half photon. At 290 K and 5.8 GHz a mode holds about 1000 thermal photons, so the vacuum is not what one sees.

**Would quantum illumination?** Not here. In theory it wins up to 6 dB in the error exponent, for a source with far less than one photon in each mode, seen against many thermal ones
([Tan and others, 2008](https://arxiv.org/abs/0810.0534); how much of it survives in practice, and when, is [still argued about](https://arxiv.org/abs/2309.10071)). This radar sends 2.6 × 10¹⁹ photons in a sweep that has room for 265,000 modes, 10¹⁴ for
each. Where one can simply send more photons, that is what helps.

**Could this board read out a qubit?** In outline it is the warm end of such a chain: one oscillator for the tone and for the mixers, two quadratures, a known phase. Behind 40 dB of cold gain its own noise would count for
28 mK. But it is made to sweep, its filters take away everything within some 100 kHz of the oscillator, and it sends far too much. The habits carry over; the board does not.

**Is that homodyne or heterodyne?** The oscillator is at the signal's frequency, so a radio engineer says homodyne. Both quadratures are measured at once, so you would say double homodyne, and it costs what that always costs:
the noise of a second port. Here it comes in behind the first amplifier, where the echo is already a hundred times stronger, and hardly counts.

## Of everybody

**Is it safe?** At 250 mW a person in the middle of the beam meets the limit for the general public, 1 mW/cm² ([47 CFR 1.1310](https://www.law.cornell.edu/cfr/text/47/1.1310)), some 22 cm from the panel (by the formula for far away, which is rough so near). On the ground, 300 m away, 100 mW gives
2.2 µW on a square metre.

**Is it allowed?** By our reading, under an amateur licence in this band; one point is still to be confirmed, and until it is, nothing is sent: [the rules](reference/REGULATORY.md). An amateur station has to say who it is, so before the first sweep and after the last the radar stands still on one
frequency and sends its operator's call sign in Morse, six seconds each time.

**Who designed it?** Jason Gallicchio decides and goes through every step; the scripts, the checks and most of the words are by Claude, an AI model. Every prompt and answer is in [the log](../CLAUDE_CODE_CHAT.md). Other models
have reviewed it with nothing but the files, and found faults ([design_reviews/](../design_reviews/README.md)).
