#!/usr/bin/env python3
import json
import os
import sys
import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
vias = []
for track in board.GetTracks():
    if track.GetClass() == 'PCB_VIA':
        vias.append({'at_mm': [round(pcbnew.ToMM(track.GetPosition().x)-150.0, 4),
                              round(pcbnew.ToMM(track.GetPosition().y)-100.0, 4)],
                     'drill_mm': round(pcbnew.ToMM(track.GetDrill()), 4),
                     'net': track.GetNetname()})
with open(sys.argv[2], 'w') as f:
    json.dump(vias, f, indent=2)
    f.write('\n')
print(len(vias))
sys.stdout.flush()
os._exit(0)
