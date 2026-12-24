#!/usr/bin/env python3
"""Put PATHS.md together: the part written first, the second pass's tables (work/fork_power.md) under this report's
path numbers, Table 2, and the closing sections (work/parts/*.txt)."""
base = './'
fork = open(base + 'work/fork_power.md').read().split('\n')
def rng(a, b, start):                      # 1-indexed, inclusive
    assert fork[a-1].startswith(start), (a, fork[a-1][:60])
    return fork[a-1:b]
heads = {
 'A1': (29, 34,  '### A1.', '### P29a. Oscillator output to the LVDS driver\'s and the buffer\'s inputs (W 31, W 15)'),
 'A2': (36, 41,  '### A2.', '### P29b. LVDS driver to the header (W 31, W 15)'),
 'A3': (43, 48,  '### A3.', '### P30. Buffer to the clock jack (W 31, W 15)'),
 'A4': (50, 63,  '### A4.', '### P44, P45. SDA and SCL (W 32, W 19)'),
 'A5': (65, 77,  '### A5.', '### P46 to P49. The four inputs: detector, tuning voltage, V6, 9 V (W 33, W 20)'),
 'A6': (79, 89,  '### A6.', '### P50, P51. V6 to the two 5 V regulators and their rails (W 34, W 36, W 21)'),
 'A7': (91, 99,  '### A7.', '### P52. V12 to the 9 V regulator (W 34, W 36)'),
 'A8': (101, 120,'### A8.', '### P53 to P55. 5V_RX to the three small regulators (W 36)'),
 'A9': (122, 129,'### A9.', '### The inverter pair between CAL_CHOP and the switch (W 35, W 07)'),
}
t1 = open(base + 'work/parts/t1_extra.txt').read()
for k, (a, b, start, new) in heads.items():
    lines = rng(a, b, start)
    lines[0] = new
    t1 = t1.replace('@@' + k + '@@', '\n'.join(lines).rstrip())
assert '@@' not in t1
B = '\n'.join(rng(135, 284, '### U41 and U42')).rstrip()
main = open(base + 'PATHS.md').read()
mark = '<!-- FORK-TABLE1 -->'
if mark in main:
    head = main.split(mark)[0].rstrip() + '\n\n'
    open(base + 'work/parts/head.txt', 'w').write(head)          # keep the first part, so this can be run again
else:
    head = open(base + 'work/parts/head.txt').read()
t2 = open(base + 'work/parts/t2_mine.txt').read().rstrip()
fin = open(base + 'work/parts/fin.txt').read().rstrip()
out = head + t1.rstrip() + '\n\n---\n\n' + t2 + '\n\n' + B + '\n' + fin + '\n'
# the second pass wrote "the parent's" for this report's first pass; say so in the report's own words,
# and settle the three things it left to the first pass
REWORD = [
 ("C102 100n to U1.9 (the parent's branch)", "C102 100n to U1.9 (P28)"),
 ("Whatever U12's DET pin gives into 27k4 (the parent's part).", "What U12's DET pin gives into 27k4: 0.25 to about 1 V (qpa9501 p2, p5 plot; below)."),
 ("R1201 27R to PA_V1 (U12.20) is the parent's", "R1201 27R to PA_V1 (U12.20) is in P57"),
 ("C1207 220p + R1203 2R (the parent's)", "C1207 220p + R1203 2R (P57)"),
 ("the bias resistors and chokes of the three QPL9503 are the parent's", "the bias resistors and chokes of the three QPL9503 are in P2, P15, P17, P58"),
 ("**The parent's sum of the consumers' data sheets has to stay under 1.0 A.**", "**The sum of the consumers' data sheets has to stay under 1.0 A: it is 0.78 A typ, 0.93 A with every maximum at once (S: `work/sums.txt`).**"),
 ("[S calc]; U1 is the parent's |", "[S calc]; U1: 50 mA typ at a 100 MHz phase detector (lmx2491 p5) |"),
 ("Which throw of U14 \"VCTL1 high, VCTL2 low\" selects is the parent's question (SKY13351).", "By sky13351 p5 table 5 \"VCTL1 high, VCTL2 low\" is INPUT to OUTPUT2, the dump, with OUTPUT1 (the receivers) isolated: section 1.7."),
 ("cannot tell from this scope: the detector's largest output is the parent's. If it can pass 3.6 V nothing limits the current but the detector itself.", "agrees: the detector gives 0.25 to about 1 V (qpa9501 p2 and p5 plot; section 1.11). The second pass had left this row open"),
 ("27 mA typical (hmc431 p1, read by the parent)", "27 mA typical (hmc431 p1)"),
]
for a, b in REWORD:
    assert out.count(a) == 1, (a, out.count(a))
    out = out.replace(a, b)
assert 'parent' not in out
open(base + 'PATHS.md', 'w').write(out)
print(len(out), 'bytes;', out.count('\n'), 'lines;', sum(1 for l in out.split('\n') if l.startswith('|---')), 'tables')
