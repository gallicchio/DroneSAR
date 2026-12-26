# The host's side of the head

`dronesar_head/lmx2491.py` turns a sweep's description into the synthesizer's registers and finds the start frequencies that keep
its boundary spurs still; `dronesar_head/ctrl.py` drives the controller in [`../gateware/`](../gateware/README.md) over a serial
port. Python's standard library and, for a real port, pyserial. The tests are in `test/`; `../gateware/run_tests.sh` runs them
with the gateware's own. Simulated, never yet run with a board.

# The recorder

`dronesar_rec/record.py` writes the digitizer's stream to a file: 25.7 MB/s for two receivers, 1.5 GB a minute, 15 GB for ten minutes of flight. It is meant for a Raspberry Pi 5 on the aircraft. Python's standard library only.

**One thread receives, a second one writes, and between them stands memory** (512 MB, 20 s of the stream). A disk pauses. The large computer that this was written on has a set of hard disks that stood still for up to 1.8 s in a 15 s
recording, and a memory card has pauses of its own. With one thread for both, a pause of 1.5 s lost 25,000 packets in the test; with two it loses none. The price is that a power cut takes what still waits in memory, besides the last 32 MB,
which are pushed out to the card once a second or so.

**The socket needs room as well.** Linux limits what a program may ask for (`net.core.rmem_max`), and the limit depends on the system: 4.2 MB was found on a Raspberry Pi 5 with kernel 6.18, many older systems have 0.2 MB, which is 9 ms of
the stream. On a large computer, in recordings of 15 s, 0.2 MB lost 57 and 97 packets while it was busy and none when it was quieter; 4.2 MB lost none in three. Where the limit is lower than 4 MB:

    sudo sysctl -w net.core.rmem_max=67108864

It holds until the next start; a line `net.core.rmem_max=67108864` in a file in `/etc/sysctl.d/` holds for good.

## Does a Raspberry Pi need a drive?

Perhaps not, and a pod without one is lighter and some 22 mm less high. What is known, none of it measured by us:

| | sequential writing |
|---|---|
| the stream | 25.7 MB/s; 45 for the X-band head |
| a card marked V30 or U3 | 30 at least, under the standard's own conditions |
| Raspberry Pi's own A2 cards in a Raspberry Pi 5, two of them | 40 and 73 ([CNX Software](https://www.cnx-software.com/2024/11/19/raspberry-pi-ssd-kit-and-class-a2-microsd-cards-review-with-raspberry-pi-5/), iozone, 100 MB) |
| a SanDisk Edge card, class A1, the same test | 20: too slow |
| Raspberry Pi's 256 GB drive, the same test | 391, and 740 with the faster bus setting |

So it is the card that decides, and 100 MB is too short a test: many cards are fast until a small quick part of them is full. The trial here writes 1.5 GB at the stream's pace and then 2.7 GB at the X-band's:

    python3 firmware/test/try_recorder.py FOLDER            FOLDER on the disk to be tried; 4 minutes; removes what it wrote
    python3 firmware/test/try_recorder.py FOLDER --seconds 600 --pace 1       as long as a flight: 15.4 GB

It needs no board and no network: `test/stand_in.py` plays the digitizer in the same computer. Every byte is read back and compared. To try the Ethernet as well, `stand_in.py` runs on a second computer at the other end of a cable
and `--from ADDRESS` names it. That tries the recorder and never the board.
