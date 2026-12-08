"""Which nets' copper differs between two Lite board files? Segment by segment and via by via.

    <KiCad python> kicad/tools/pcblite_cudiff.py BEFORE.kicad_pcb AFTER.kicad_pcb
"""
import collections
import math
import sys

import pcblite_layout as L
import pcblite_wtable as W

PROTECTED = L.RF_NETS | L.LO_NETS | {'P0', 'P1', 'P2', 'P3', 'VREF_Q', '3V3_QSD', 'LO_I1', 'LO_I2', 'SI_CLK1',
                                     'SI_CLK2', 'SI_XA', 'SI_XB', 'NQ2', 'AIN1P', 'AIN1N', 'AIN2P', 'AIN2N'}


def copper(path):
    _, segs, vias, _ = W.read(path)
    out = collections.defaultdict(collections.Counter)
    for (pts, r), layer, net in segs:
        a, b = sorted((tuple(round(c, 2) for c in p) for p in pts))
        out[net]['t', layer, round(2 * r, 3), a, b] += 1
    for x, y, r, _, net in vias:
        out[net]['v', round(x, 2), round(y, 2), round(r, 3)] += 1
    return out


def length(items):
    return sum(math.dist(k[3], k[4]) * n for k, n in items.items() if k[0] == 't')


def nvias(items):
    return sum(n for k, n in items.items() if k[0] == 'v')


def main():
    before, after = copper(sys.argv[1]), copper(sys.argv[2])
    nets = sorted((set(before) | set(after)) - {'GND'} - L.W_NODES)
    changed = [n for n in nets if before[n] != after[n]]
    print(f'protected nets (RF, LO, QSD, VREF_Q, 3V3_QSD, AK inputs): {len(PROTECTED & set(nets))} with copper, '
          f'changed: {", ".join(sorted(PROTECTED & set(changed))) or "none"}')
    print(f'other nets: {len(nets) - len(PROTECTED & set(nets))}, changed: {len([n for n in changed if n not in PROTECTED])}')
    print('| net | mm / vias before | after |')
    print('|---|---|---|')
    for n in changed:
        print(f'| `{n}` | {length(before[n]):.1f} / {nvias(before[n])} | {length(after[n]):.1f} / {nvias(after[n])} |')


if __name__ == '__main__':
    main()
