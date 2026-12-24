#!/usr/bin/env python3
"""Check the boundary-spur phase sum under both possible ramp-edge conventions.
Independent standard-library arithmetic; does not import project code."""
import math

DEN = 2**24
INC = 889
TICKS = 50000
PER_TICK = 2
BACK = 3125
PERIOD = 110000


def ramp_sum(last):
    """Sum of ramp increments: last=1 means k=1..N; last=0 means k=0..N-1."""
    top = INC * TICKS
    up = PER_TICK * INC * TICKS * (TICKS + last) // 2
    down = BACK * top - (top // BACK) * BACK * (BACK + last) // 2
    return up + down


def turn(start, rs):
    return ((start * PERIOD + rs) % DEN) / DEN


def quiet(near, rs):
    modulus = 2**23
    gcd = math.gcd(PERIOD, modulus)
    if rs % gcd:
        return None
    step = modulus // gcd
    s0 = (-(rs // gcd) * pow(PERIOD // gcd, -1, step)) % step
    return s0 + step * round((near - s0) / step)


nominal = round(0.55 * DEN)
rs1, rs0 = ramp_sum(1), ramp_sum(0)
print(f'ramp sum k=1..N: {rs1}; k=0..N-1: {rs0}; difference {rs1-rs0}')
for name, rs in [('k=1..N', rs1), ('k=0..N-1', rs0)]:
    q = quiet(nominal, rs)
    other = 2**23 // math.gcd(PERIOD, 2**23)
    candidates = [] if q is None else sorted((q, q + other if q < nominal else q - other))
    print(name)
    print(f'  nominal start turn={turn(nominal, rs):.9f}')
    print(f'  quiet starts={candidates or "NONE at this exact trigger period"}')
    for st in candidates:
        mhz = (56 + st / DEN) * 100
        print(f'    {mhz:.4f} MHz -> turn={turn(st, rs):.9f}')
    for st in (9095939, 9620227):
        mhz = (56 + st / DEN) * 100
        value = turn(st, rs)
        print(f'    documented {mhz:.4f} MHz -> turn={value:.9f}, Doppler={value*455:.3f} Hz')
