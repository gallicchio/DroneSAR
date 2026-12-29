# From the bench to the first image

The two bring-up pages end with boards that work in 50 ohm loads. This page goes on from there: six outings, each of which can fail in one new way only, and the commands from the memory card to a picture on a map.
**Nothing here has been done.** Every command has run on simulated recordings; the numbers are computed.

## Before anything leaves an antenna

- **The licence question is settled first**: section 9 of [PLAN.md](../PLAN.md), with its two questions for ARRL ([REGULATORY.md](reference/REGULATORY.md)). The first two outings below transmit nothing and need not wait for it.
- **The call sign goes out by itself**, in Morse, before the first sweep and after the last: `fly.py` asks for it (`--call`) and refuses an antenna without it. 47 CFR 97.119 wants it at the end and every ten minutes, so it also refuses more than
  nine minutes in one recording. The call sign is typed, never stored here.
- **Both bring-ups are finished**, with the covers on and the absorber under two of them ([step 8](BRINGUP.md)), and the head's own settings for 100 and 250 mW are in its memory: `python3 -m dronesar_rec.headboard ADDRESS` says them.
- **The Raspberry Pi's own Wi-Fi is off** while the radar listens: it sends in the same band, a hand's breadth away.

## The six outings

| | what is new | what it answers | go on when |
|---|---|---|---|
| 1. On the ground, **listening** | the antennas, the site | Who else is in the band? | the report names nobody you cannot live with |
| 2. In the air, **listening** | the aircraft: its vibration, its motors, its telemetry | Does the aircraft blind the radar, or shake the path away? Are pulses, fixes and motion records all there? | `fly check` says "all that a picture needs is there" |
| 3. On a cart, **100 mW** | transmitting | A focused image with no wind and no landing | the reflectors are points, where they were put |
| 4. In the air, 100 mW, **one pass at 300 m**, H | everything at once | The first image from the air | the same |
| 5. The same, H and V in turn | the second antenna | Four pictures, HH, VV, HV, VH | the reflectors show in HH and VV and hardly in HV |
| 6. 250 mW, or 1 km | reach | The [eight cases](../processing/results/cases.md), measured | |

Why this order: outing 2 finds what only the aircraft can spoil, at no risk to the licence; outing 3 finds what only the radar can spoil, with the aircraft safe on the table. If both came first together in outing 4, a black picture would say nothing about why.

**What to bring**: a second ZED-F9P as base station, on a tripod, recording raw data from ten minutes before to ten after, a few hundred metres away at most; **three corner reflectors of 30 cm**, not in one line, their places measured with the
rover; a notebook for where the nose pointed, in degrees. A bare field with one barn is a better first scene than a town: over grass alone autofocus has nothing to hold on to, and reflectors give it that.

**How to fly it**: sideways, the nose toward the scene ([MECHANICS.md](MECHANICS.md)), 110 m up, 5 m/s, 100 m long for a piece of ground 60 m wide at 300 m. **Twenty seconds of straight flight before the pass and twenty after it**: the filter that
makes the path learns the motion sensor's offsets there. Hover for ten seconds at each end.

## On the aircraft

    cd firmware
    sudo rfkill block wlan; nohup python3 -m dronesar_rec.fly ADDRESS /data/f1.rec --seconds 540 > /data/f1.log; sudo rfkill unblock wlan                             outings 1 and 2: into the dummy load
    ... fly ADDRESS /data/f4.rec --seconds 540 --into H --mw 100 --call YOURS ...                                                                                              outing 4: over the air

The Raspberry Pi is told this over its Wi-Fi, which then goes off and comes back when the recording has ended (start the whole line in `tmux`, or it dies with the connection). The recording runs from the ground to the ground, 26 MB a second: nine
minutes are 14 GB. The log says every ten seconds how many sweeps went out and how warm the head is; **at 85 C beside the amplifier the sweeps stop** and the rest of the recording goes on.

If the program stops, the amplifier stays off after 2.3 s without its sign of life, whatever the reason. The call sign at the end is then not sent: say it by voice, or key it again from the bench.

## In the field, before anybody packs up

    python3 processing/quicklook.py /data/f4.rec                                         is the ground in it? Four lines and f4.rec.png, in seconds to a minute

It needs no base station, no RTKLIB and no track (but numpy, scipy, numba and matplotlib, and 0.6 GB of memory: tried on a large computer, not on a Raspberry Pi; a laptop that sees its disk over the cable will do), and looks at 300 moments of the recording instead of all of it. It says how many sweeps went out, how far the noise is from the computed one, from where to where there are echoes, and by their Doppler shift
**how many degrees ahead or behind of square the antennas look**: the nose's error, while it can still be flown again. Of a good pass over real ground it should show grey from somewhere beyond the height flown outwards; the simulated farm is only a strip, 266 to 338 m.

## At the desk

    cd firmware
    python3 -m dronesar_rec.fly check f4.rec                                             is all there?
    python3 -m dronesar_rec.gnss f4.rec rover.ubx                                        the receiver's raw data, for RTKLIB
    cd ..
    python3 processing/interference.py look f1.rec                                       outings 1 and 2: who was in the band, and what it would cost

    convbin -r ubx -v 3.04 -od -os rover.ubx; convbin -r ubx -v 3.04 -od -os base.ubx    RTKLIB: both receivers' raw data to RINEX (rover.obs, rover.nav, base.obs)
    rnx2rtkp -p 2 -c -o f4.pos rover.obs base.obs rover.nav                              kinematic, forward and backward together. -l LAT LON HEIGHT: the base's place, if it is known

    python3 processing/fixes.py f4.pos f4.rec look=350                                   the passes it finds, numbered. look: where the nose pointed
    python3 processing/fixes.py f4.pos f4.rec look=350 pass=1 f4.fixes                   one of them. It prints the next two lines with the right seconds in them
    python3 processing/track.py f4.rec f4.fixes f4.track
    python3 processing/focus.py f4.rec f4.track f4.npz channels=HH selfcal clean between=SEC,SEC png profiles=f4.prof.npz
    python3 processing/reflectors.py f4.prof.npz f4.fixes LAT,LON,HEIGHT ... mw=100      each reflector's inner corner as the rover measured it: are they points, in place, and as bright as they should be?
    python3 processing/fixes.py map f4.npz f4.fixes f4.kml                               the picture on the map, for Google Earth

`fixes.py` is where a mistake would be quiet: RTKLIB writes GPS time, the recording counts UTC, and the two are 18 s apart, 90 m at this speed. So it holds the solution against the positions that the receiver wrote into the recording itself, and stops if they
do not meet. The two RTKLIB lines follow its programs' own help and were **not run here**; it has to be a version that knows the ZED-F9P's raw messages (2.4.3 or one of its descendants, from memory). Without `-l` the base's place is the mean of its plain
fixes: every pass of the day then lies the same metre or two off, which spoils no picture and shifts it on the map.

**The reflectors are the measurement; the picture is the pleasure.** `reflectors.py` answers what the table above calls "points, where they were put": how far each lies from where the rover says it stands, how wide it is against the theory of this band and this
track, and how strong against the radar equation with the computed gains and losses. That last number tries every decibel of the design at once, from the amplifier to the arithmetic. On the simulated flight the three lie within 4 cm, 3 % and 0.2 dB. In a real one, by an
estimate, expect a few decibels, and learn from their pattern: all low by the same is power, gain or a loss that nobody counted; one low is a reflector that looks elsewhere; wide along the track is the path.

## If there is no picture

| what you see | look at | why |
|---|---|---|
| nothing but noise at every distance | `quicklook.py f4.rec`: did the sweeps go out? The attenuator? | the log of `fly`: the head too warm? No label, so that 14 dB held? |
| the noise is higher than on the bench | `interference.py look` on outing 2's recording | somebody else's transmitter, or the aircraft's own |
| sweeps went out and `quicklook.py` finds no echo | the antennas' leads and their aim; then I and Q (step 6 of the bring-up): exchanged, they put the ground where the filter takes it away | a lead is open, the antennas look at the sky, or the echoes stand below zero |
| ground, but smeared along the track | the same with and without `selfcal`; `base=no` in `track.py` | the path: a poor GNSS solution, an axis exchanged |
| everything doubled, or at the wrong side | the heading `look=`; the sign of I and Q (step 6 of the bring-up) | a mirrored axis |
| sharp, and beside its place on the map | `reflectors.py`: are all off by the same? | the ground's height: 1 m of height is about 0.4 m across at 300 m |
