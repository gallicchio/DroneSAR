# The host's side of the head

`dronesar_head/lmx2491.py` turns a sweep's description into the synthesizer's registers and finds the start frequencies that keep
its boundary spurs still; `dronesar_head/ctrl.py` drives the controller in [`../gateware/`](../gateware/README.md) over a serial
port. Python's standard library and, for a real port, pyserial. The tests are in `test/`; `../gateware/run_tests.sh` runs them
with the gateware's own. Simulated, never yet run with a board.

# The recorder

`dronesar_rec/record.py` writes the digitizer's stream to a file: 25.7 MB/s for two receivers, 1.5 GB a minute, 15 GB for ten minutes of flight. It is meant for a Raspberry Pi 5 on the aircraft. Python's standard library only.

**A flight begins with [`dronesar_rec/fly.py`](dronesar_rec/fly.py)**, which calls the recorder in the right place of an order that matters: rails looked at, the head's supply, converters and drivers, the synthesizer, the motion sensor
([`motion.py`](dronesar_rec/motion.py)), the GNSS receiver ([`gnss.py`](dronesar_rec/gnss.py)), the log, then the sweeps, into the dummy load unless told otherwise; twice a second a word that the host is still there; and at the end everything dark again. Then it reads its own file and says whether
all is in it that a picture needs. These three want numpy (`sudo apt install python3-numpy`). What becomes of the file: [`../processing/`](../processing/README.md#from-a-recordings-own-records). Simulated with the whole digitizer; no board has run it.

**One thread receives, a second one writes, and between them stands memory** (512 MB, 20 s of the stream). A disk pauses. The large computer that this was written on has a set of hard disks that stood still for up to 1.8 s in a 15 s
recording, and a memory card has pauses of its own. With one thread for both, a pause of 1.5 s lost 25,000 packets in the test; with two it loses none. The price is that a power cut takes what still waits in memory, besides the last 32 MB,
which are pushed out to the card once a second or so.

**The socket needs room as well.** Linux limits what a program may ask for (`net.core.rmem_max`), and the limit depends on the system: 4.2 MB was found on a Raspberry Pi 5 with kernel 6.18, many older systems have 0.2 MB, which is 9 ms of
the stream. On a large computer, in recordings of 15 s, 0.2 MB lost 57 and 97 packets while it was busy and none when it was quieter; 4.2 MB lost none in three. Where the limit is lower than 4 MB:

    sudo sysctl -w net.core.rmem_max=67108864

It holds until the next start; a line `net.core.rmem_max=67108864` in a file in `/etc/sysctl.d/` holds for good.

## A Raspberry Pi needs no drive

**Measured on 2026-12-25 on Jason's Raspberry Pi 5 (8 GB) with a 128 GB memory card in its own slot** ([what it printed](results/2026-12-25_raspberry-pi-5.txt)). Every byte was read back from the card and compared; none was wrong, and no packet
was lost in any of these:

| | packets | written | the card was busy | its longest pause | waited in memory, at most | one processor of four |
|---|---|---|---|---|---|---|
| 60 s at the board's pace, 25.7 MB/s | 1,145,540 | 1.5 GB | 33 % | 0.46 s | 12 MB | 14 % |
| 60 s at the X-band head's, 44.9 MB/s | 2,004,683 | 2.7 GB | 59 % | 0.46 s | 22 MB | 24 % |
| **ten minutes at the board's pace** | 11,455,183 | 15.4 GB | 34 % | 0.48 s | 12 MB | 14 % |
| 60 s at the board's pace over real Ethernet | 1,145,548 | 1.5 GB | 33 % | 0.46 s | 12 MB | 12 % |
| 60 s at the X-band head's over real Ethernet | 2,004,705 | 2.7 GB | 58 % | 0.46 s | 22 MB | 21 % |
| 60 s at the board's pace over real Ethernet, three processors kept busy by something else, the system's own socket limit of 4.2 MB | 1,145,548 | 1.5 GB | 33 % | 0.46 s | 12 MB | 10 % |

- **This card writes about 75 MB/s**, three times what one flight needs, and did not slow down in ten minutes. So the pod gets no drive: some 22 mm less height, one board less.
- **The longest wait, half a second, is our own doing**: the recorder pushes 32 MB out at a time, and at 75 MB/s that takes 0.43 s. No pause of the card's own stands out beside it, in ten minutes. What waits in memory meanwhile, 12 MB, is 2 % of
  the room there is.
- Over the cable the Raspberry Pi's network counters show 1,338,133, 2,340,957 and 1,336,894 packets, exactly as many as the other computer sent, and no damaged frame in the first two (not read in the third).

**It needs no fan either, for recording.** Runs of six minutes with the heat sink, of four and ten without, on an open board indoors, the room's temperature not measured; "full load" is the recorder, the stand-in and three programs that do nothing but keep a processor busy:

| | recording alone | at full load |
|---|---|---|
| bare | 57 C at the end of the ten minutes | **80 C after 2 minutes, 84 C after 4**, slowing itself down; ended by hand there |
| heat sink, fan still | 46 to 49 C (the fan was on automatic, and turned only at the last reading) | 74 C after 6 minutes, not slowed, but still rising by 2 to 3 C a minute: 80 C some 2 to 3 minutes later, if it goes on like that |
| heat sink and fan | not needed | 60 C, level from the third minute |

- No packet was lost in the runs with the heat sink, 6.9 million each. Whether the bare one lost any in its heat is not known: it was ended early, and the script told only at the end. It now tells as it goes.
- So: **the heat sink stays on, as margin for a hot day under the pod; the fan is only for making images in flight for more than some minutes.** From 80 C on a Raspberry Pi slows itself down
  ([its documentation](https://www.raspberrypi.com/documentation/hardware/raspberrypi/temperature/configuration.html)), which costs speed and not the board.

**What this does not say.** Another card may be slower: Raspberry Pi's own A2 cards wrote 40 and 73 MB/s in a Raspberry Pi 5 and a SanDisk Edge of class A1 only 20
([CNX Software](https://www.cnx-software.com/2024/11/19/raspberry-pi-ssd-kit-and-class-a2-microsd-cards-review-with-raspberry-pi-5/), iozone, 100 MB). So **try each card before it flies**:

    python3 firmware/test/try_recorder.py FOLDER            FOLDER on the card to be tried; 4 minutes; removes what it wrote
    python3 firmware/test/try_recorder.py FOLDER --seconds 600 --pace 1       as long as a flight: 15.4 GB

It needs no board and no network: `test/stand_in.py` plays the digitizer in the same computer. With `--from ADDRESS` it plays on a second computer at the other end of a cable. `test/try_heat.py` says how warm the computer gets,
bare and with a heat sink; `test/try_power_cut.py` what is left when somebody pulls the plug. Nor was it tried with the real FPGA board, under the pod where
the air is warmer, on the aircraft's vibration, or with the power cut in mid-recording.
