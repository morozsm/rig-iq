"""M3 numbers of a Lite board file, and a before / after table of every Lite-Wide node.

    <KiCad python> kicad/tools/pcblite_wtable.py BEFORE.kicad_pcb AFTER.kicad_pcb     (needs shapely)

Per net: copper length, vias, longest routed pad-to-pad path (test points apart), longest stub to a test point,
length of digital copper on L3 / L4 within 0.5 mm (edge to edge, in plan) of the net's L3 / L4 copper and pads.
"""
import itertools
import math
import pathlib
import sys

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

import pcb07_check as C
import pcb07_model as M
import pcblite_layout as L
import pcblite_probe as P

LOW = (M.B, M.I2)


def read(path):
    C.PCB = pathlib.Path(path)
    _, pads, segs, vias, _, fill = P.load()
    return pads, segs, vias, fill


def tp_stub(pads, segs, vias, net, tp):
    """copper between the test point and the nearest capacitor of its node"""
    caps = [(r, n) for _, _, nn, r, n in pads if nn == net and r.startswith('C8')]
    got = [P.path_length(pads, segs, vias, net, (tp, '1'), c)[0] for c in caps]
    return min((g for g in got if g is not None), default=None)


def numbers(board):
    pads, segs, vias, _ = board
    out = {}
    for net in sorted(L.W_NODES):
        mine = [(s, l) for s, l, n in segs if n == net]
        ends = [(r, num) for _, _, n, r, num in pads if n == net and not r.startswith('TP')]
        paths = []
        for a, b in itertools.combinations(ends, 2):
            d, nv = P.path_length(pads, segs, vias, net, a, b)
            if d is None:
                raise SystemExit(f'{net}: no copper path {a} - {b}')
            paths.append((d, nv))
        near = [LineString(s[0]).buffer(s[1]) for s, l in mine if l in LOW]
        near += [Point(x, y).buffer(r) for x, y, r, _, n in vias if n == net]
        near += [P.geom(s) for s, layers, n, _, _ in pads if n == net and M.B in layers]
        zone = unary_union(near).buffer(0.499)
        digital = {}
        for s, l, n in segs:
            if n in L.DIGITAL_NETS and l in LOW:
                got = LineString(s[0]).intersection(zone.buffer(s[1])).length
                if got > 0.02:
                    digital[n] = digital.get(n, 0.0) + got
        for x, y, r, _, n in vias:
            if n in L.DIGITAL_NETS and Point(x, y).buffer(r).intersects(zone):
                digital[n] = digital.get(n, 0.0) + 2 * r
        tps = [r for _, _, n, r, _ in pads if n == net and r.startswith('TP')]
        out[net] = dict(copper=sum(math.dist(*s[0]) for s, _ in mine), vias=sum(1 for v in vias if v[4] == net),
                        path=max(d for d, _ in paths), pvias=max(v for _, v in paths),
                        stub=tp_stub(pads, segs, vias, net, tps[0]) if tps else None, digital=digital)
    return out


def single(board, net, a, b):
    pads, segs, vias, _ = board
    d, nv = P.path_length(pads, segs, vias, net, a, b)
    return 'NOT FOUND' if d is None else f'{d:.1f} mm / {nv} vias'


def main():
    boards = [read(p) for p in sys.argv[1:3]]
    got = [numbers(b) for b in boards]
    print('| net | copper mm / vias, before | after | longest pad-to-pad mm / vias, before | after | digital within '
          '0.5 mm on L3 / L4, before | after |')
    print('|---|---|---|---|---|---|---|')
    fmt_d = lambda d: ', '.join(f'{k} {v:.1f}' for k, v in sorted(d.items())) or 'none'
    for net in sorted(L.W_NODES, key=lambda n: (not n.startswith('W_'), n.startswith('Net'), n)):
        a, b = got[0][net], got[1][net]
        print(f'| `{net}` | {a["copper"]:.1f} / {a["vias"]} | {b["copper"]:.1f} / {b["vias"]} | '
              f'{a["path"]:.1f} / {a["pvias"]} | {b["path"]:.1f} / {b["pvias"]} | {fmt_d(a["digital"])} | '
              f'{fmt_d(b["digital"])} |')
    for k, name in enumerate(('before', 'after')):
        print(f'\n{name}: total {sum(v["copper"] for v in got[k].values()):.0f} mm, '
              f'{sum(v["vias"] for v in got[k].values())} vias')
        print('  TP stubs: ' + ', '.join(f'{n} {v["stub"]:.1f} mm' for n, v in got[k].items() if v["stub"] is not None))
        print('  W3_P2 U20.1 -> R823.1: ' + single(boards[k], 'W3_P2', ('U20', '1'), ('R823', '1')))
        for label, net, a, b in (('C844 REFIO  U6.11', 'AD_REFIO', ('U6', '11'), ('C844', '1')),
                                 ('C845 REGCAP U6.3 ', 'AD_REGCAP', ('U6', '3'), ('C845', '1'))):
            print(f'  {label}: {single(boards[k], net, a, b)}')
        # L3 under the input network
        pads, segs, vias, fill = boards[k]
        x0, y0, x1, y1 = L.ADC_IN_BOX
        box = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        l3 = sorted({n for s, l, n in segs if l == M.I2 and n != 'GND' and LineString(s[0]).buffer(s[1]).intersects(box)})
        print(f'  L3 box {L.ADC_IN_BOX}: signal tracks: {", ".join(l3) or "none"}; ground fill '
              f'{100 * box.intersection(fill[("In2.Cu", "GND")]).area / box.area:.0f} %')


if __name__ == '__main__':
    main()
