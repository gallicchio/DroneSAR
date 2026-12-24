#!/usr/bin/env python3
"""Extract placed pads directly from the committed PCB using KiCad's pcbnew API."""
import json
import sys
import pcbnew


def main():
    board_path, out_path = sys.argv[1:3]
    board = pcbnew.LoadBoard(board_path)
    mm = pcbnew.ToMM
    footprints = []
    for fp in board.GetFootprints():
        item = {
            'ref': fp.GetReference(),
            'value': fp.GetValue(),
            'footprint': fp.GetFPIDAsString(),
            'layer': board.GetLayerName(fp.GetLayer()),
            'at_mm': [round(mm(fp.GetPosition().x) - 150.0, 4), round(mm(fp.GetPosition().y) - 100.0, 4)],
            'orientation_deg': fp.GetOrientationDegrees(),
            'pads': [],
        }
        for pad in fp.Pads():
            item['pads'].append({
                'number': pad.GetNumber(),
                'net': pad.GetNetname(),
                'at_mm': [round(mm(pad.GetPosition().x) - 150.0, 4), round(mm(pad.GetPosition().y) - 100.0, 4)],
                'size_mm': [round(mm(pad.GetSize().x), 4), round(mm(pad.GetSize().y), 4)],
                'drill_mm': round(mm(pad.GetDrillSize().x), 4),
                'layers': [board.GetLayerName(layer) for layer in pad.GetLayerSet().CuStack()],
                'attribute': pad.GetAttribute(),
                'shape': pad.GetShape(),
            })
        item['pads'].sort(key=lambda p: (int(p['number']) if p['number'].isdigit() else 10000, p['number']))
        footprints.append(item)
    footprints.sort(key=lambda f: f['ref'])
    with open(out_path, 'w') as f:
        json.dump(footprints, f, indent=2)
        f.write('\n')
    print(f'{len(footprints)} footprints, {sum(len(f["pads"]) for f in footprints)} pads')
    sys.stdout.flush()
    os._exit(0)


import os
main()
