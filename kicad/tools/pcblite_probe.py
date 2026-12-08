"""Independent probe of the filled Lite daughterboard: reads the .kicad_pcb, not the generator's model.

Needs shapely, so run with KiCad's Python after pcblite_kicad.sh has filled the zones:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        kicad/tools/pcblite_probe.py

Writes kicad/rig-iq-lite/output/probe.txt.
"""
import collections
import heapq
import math

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import gen_rev07_sch as G
import pcb07_model as M
import pcblite_layout as L
import pcblite_model as LM
import pcb07_check as C

C.PCB = LM.PRJ / f'{LM.NAME}.kicad_pcb'
OUT = []


def say(*a):
    OUT.append(' '.join(str(x) for x in a))


def geom(shape):
    pts, r = shape
    if len(pts) == 1:
        return Point(pts[0]).buffer(r)
    if len(pts) == 2:
        return LineString(pts).buffer(r) if r else LineString(pts)
    return Polygon(pts)


def short(n):
    return M.short(n)


def load():
    tree, pads, segs, vias, holes = C.load()
    # footprints on the bottom side are stored mirrored, which pcb07_check.load() handles as it stands
    segs = [(s, l, short(n)) for s, l, n in segs]
    pads = [(s, l, short(n), ref, num) for s, l, n, ref, num in pads]
    vias = [(x, y, r, d, short(n)) for x, y, r, d, n in vias]
    fills = collections.defaultdict(list)
    for z in G.kids(tree, 'zone'):
        net = G.kid(z, 'net')
        for fp in G.kids(z, 'filled_polygon'):
            pts = [(C.f(p[1]) - C.OX, C.f(p[2]) - C.OY) for p in G.kid(fp, 'pts')[1:]]
            fills[(str(G.kid(fp, 'layer')[1]), short(str(net[1])))].append(Polygon(pts).buffer(0))
    return tree, pads, segs, vias, holes, {k: unary_union(v) for k, v in fills.items()}


def path_length(pads, segs, vias, net, a, b):
    """shortest copper path between two pads of `net` -> (mm, vias used); a / b = (ref, pad)"""
    nodes = collections.defaultdict(list)

    def key(p, layer):
        return (round(p[0], 3), round(p[1], 3), layer)

    def link(u, v, d, via=0):
        nodes[u].append((v, d, via))
        nodes[v].append((u, d, via))

    mine = [(s, l) for s, l, n in segs if n == net]
    ends = [(p, l) for s, l in mine for p in s[0]]
    for (pts, r), layer in mine:
        p, q = pts
        # split at every other end that touches the middle of this segment (T junctions)
        cuts = [(0.0, p), (math.dist(p, q), q)]
        for e, l in ends:
            if l == layer and M.seg_pt(*e, *p, *q) < 0.005:
                cuts.append((math.dist(p, e), e))
        cuts.sort()
        for (d0, u), (d1, v) in zip(cuts, cuts[1:]):
            link(key(u, layer), key(v, layer), d1 - d0)
    for x, y, r, _, n in vias:
        if n == net:
            for l in (M.F, M.I2, M.B):
                for l2 in (M.F, M.I2, M.B):
                    if l < l2:
                        link(key((x, y), l), key((x, y), l2), 0.0, 1)
    for shape, layers, n, ref, num in pads:
        if n != net:
            continue
        inside = [key(e, l) for e, l in ends if l in layers and M.shape_dist(([e], 0), shape) <= 0.01]
        cx = sum(p[0] for p in shape[0]) / len(shape[0])
        cy = sum(p[1] for p in shape[0]) / len(shape[0])
        for k in inside:
            link((ref, num), k, math.dist(k[:2], (cx, cy)))
    start, goal = (a[0], a[1]), (b[0], b[1])
    best = {start: 0.0}
    queue = [(0.0, 0, 0, start)]
    count = 0
    while queue:
        d, nvia, _, u = heapq.heappop(queue)
        if u == goal:
            return d, nvia
        for v, w, via in nodes.get(u, ()):
            nd = d + w
            if nd < best.get(v, 1e9):
                best[v] = nd
                count += 1
                heapq.heappush(queue, (nd, nvia + via, count, v))
    return None, None


def main():
    tree, pads, segs, vias, holes, fill = load()
    inside_board = box(0.3, 0.3, L.W - 0.3, L.H - 0.3)

    say('PLANES UNDER RF AND LO  (strip = trace width + 0.3 mm each side; L1 lines over L2, L4 lines over L3)')
    say('  net                     L1 mm   L2 missing mm2   L4 mm   L3 missing mm2')
    by_net = collections.defaultdict(list)
    for (pts, r), layer, net in segs:
        if net in L.KEEP_NETS:
            by_net[net].append((layer, 2 * r, pts[0], pts[1]))
    for net in sorted(by_net):
        row = []
        for layer, ref in ((M.F, 'In1.Cu'), (M.B, 'In2.Cu')):
            part = [(w, a, b) for l, w, a, b in by_net[net] if l == layer]
            if not part:
                row += [0.0, 0.0]
                continue
            strip = unary_union([LineString([a, b]).buffer(w / 2 + 0.3) for w, a, b in part]).intersection(
                inside_board)
            row += [sum(math.dist(a, b) for _, a, b in part), strip.difference(fill[(ref, 'GND')]).area]
        say('  %-22s %6.1f   %8.3f       %6.1f   %8.3f' % (net, *row))

    say('\nFOREIGN L3 / L4 TRACKS UNDER RF AND LO COPPER (within %.2f mm edge to edge in plan)' % L.RF_KEEP)
    crossings = collections.defaultdict(set)
    bad = set()
    for net, lines in by_net.items():
        for layer, w, a, b in lines:
            if layer != M.F:
                continue
            shadow = LineString([a, b]).buffer(w / 2 + L.RF_KEEP - 0.02)
            for (pts, r), l2, other in segs:
                if l2 not in (M.I2, M.B) or other == net or other in L.KEEP_NETS:
                    continue
                if not LineString(pts).buffer(r).intersects(shadow):
                    continue
                if l2 == M.B and other in L.GATE_NETS:
                    crossings[other].add(net)
                else:
                    bad.add((other, M.LAYER_NAME[l2], net))
    say('  declared static DC crossings on L4 (net: number of RF / LO nets it passes under):')
    say('    ' + ', '.join(f'{k}: {len(v)}' for k, v in sorted(crossings.items())))
    say('  other (not declared): %d' % len(bad))
    OUT.extend(f'    {o} on {l} under {n}' for o, l, n in sorted(bad))

    say('\nFOREIGN PADS ON L4 UNDER RF COPPER (bottom-side parts)')
    under = set()
    for net, lines in by_net.items():
        if net not in L.RF_NETS:
            continue
        for layer, w, a, b in lines:
            shadow = LineString([a, b]).buffer(w / 2 + L.RF_KEEP)
            for s, layers, n, ref, num in pads:
                if layers == frozenset([M.B]) and geom(s).intersects(shadow):
                    under.add(f'{ref}.{num} under {net}')
    say('  %d %s' % (len(under), ', '.join(sorted(under)[:20])))

    say('\nSIGNAL VIAS NEAR RF TRACKS AND PADS (edge to edge < %.2f mm)' % L.RF_KEEP)
    rf_geom = [(geom(s), n) for s, l, n in segs if n in L.RF_NETS and l == M.F]
    rf_geom += [(geom(s), n) for s, layers, n, _, _ in pads if n in L.RF_NETS and M.F in layers]
    close = []
    for x, y, r, _, n in vias:
        if n == 'GND' or n in L.RF_NETS:
            continue
        disc = Point(x, y).buffer(r)
        near = [(disc.distance(g), m) for g, m in rf_geom if disc.distance(g) < L.RF_KEEP - 0.02]
        if near:
            d, m = min(near)
            close.append((d, n, m, x, y))
    say('  %d' % len(close))
    OUT.extend('    %.2f mm  %s via at (%.1f, %.1f) to %s' % (d, n, x, y, m) for d, n, m, x, y in sorted(close)[:25])

    say('\nRF TO L1 POUR (mm, minimum per net; rule 0.4)')
    pour = fill[('F.Cu', 'GND')]
    low = min((min(geom(s).distance(pour) for s, l, n in segs if n == net and l == M.F), net)
              for net in L.RF_NETS if any(n == net and l == M.F for _, l, n in segs))
    say('  smallest %.3f on %s' % low)

    say('\nLO AND QUADRATURE LENGTHS (shortest copper path, pad centre to pad centre)')
    for label, net, a, b in (('LO_S0  R909 -> U2.14', 'LO_S0', ('R909', '2'), ('U2', '14')),
                             ('LO_S1  R908 -> U2.2', 'LO_S1', ('R908', '2'), ('U2', '2')),
                             ('LO_Y2  U10.7 -> R909', 'LO_Y2', ('U10', '7'), ('R909', '1')),
                             ('LO_Y1  U10.4 -> R908', 'LO_Y1', ('U10', '4'), ('R908', '1')),
                             ('Q1     U8.7 -> U10.2', 'Q1', ('U8', '7'), ('U10', '2')),
                             ('Q2     U8.3 -> U10.5', 'Q2', ('U8', '3'), ('U10', '5')),
                             ('LO4F   R901 -> U8.1', 'LO4F', ('R901', '2'), ('U8', '1')),
                             ('LO4F   R901 -> U8.5', 'LO4F', ('R901', '2'), ('U8', '5'))):
        d, nv = path_length(pads, segs, vias, net, a, b)
        say('  %-24s %s' % (label, 'NOT FOUND' if d is None else '%.2f mm, %d vias' % (d, nv)))

    say('\nI / Q BASEBAND (per leg: mixer pin -> sampling cap -> coupling cap, then op-amp output -> ADC resistor)')
    total = {}
    for leg, mux, cap, cc, op, pin, rad in (('P0 (I+)', '6', 'C502', 'C601', 'U3', '1', 'R701'),
                                            ('P3 (I-)', '3', 'C505', 'C611', 'U3', '7', 'R702'),
                                            ('P2 (Q+)', '4', 'C504', 'C621', 'U4', '1', 'R703'),
                                            ('P1 (Q-)', '5', 'C503', 'C631', 'U4', '7', 'R704')):
        net = leg[:2]
        d0, _ = path_length(pads, segs, vias, net, ('U2', mux), (cap, '1'))
        d1, v1 = path_length(pads, segs, vias, net, (cap, '1'), (cc, '1'))
        d2, v2 = path_length(pads, segs, vias, f'LEG_{net}', (op, pin), (rad, '1'))
        total[leg] = (d0, d1, d2)
        say('  %-8s U2->Cs %5.1f   Cs->Cc %5.1f (%s vias)   op-amp->ADC R %s' % (
            leg, d0 or -1, d1 or -1, v1, 'n/a' if d2 is None else '%5.1f mm (%d vias)' % (d2, v2)))

    say('\nADC DIGITAL LINES (source resistor -> J1)')
    for net, a, b in (('ADC_CLK', ('R728', '2'), ('J1', '9')), ('ADC_D0', ('R729', '2'), ('J1', '11')),
                      ('ADC_D1', ('R730', '2'), ('J1', '13')), ('AK_BICK', ('U5', '25'), ('R728', '1')),
                      ('AK_SDTO', ('U5', '28'), ('R729', '1')), ('AK_LRCK', ('U5', '26'), ('R730', '1')),
                      ('AK_MCLK', ('R727', '2'), ('U5', '16')), ('ADC_CLK', ('R728', '2'), ('U6', '16'))):
        d, nv = path_length(pads, segs, vias, net, a, b)
        say('  %-8s %s.%s -> %s.%s: %s' % (net, *a, *b, 'n/a' if d is None else '%.1f mm, %d vias' % (d, nv)))

    say('\nMOUNTING SCREWS (nearest copper other than ground pour, from the hole centre; screw head radius 2.25)')
    for ref, (hx, hy) in L.HOLES.items():
        d = min(min(geom(s).distance(Point(hx, hy)) for s, _, _ in segs),
                min(geom(s).distance(Point(hx, hy)) for s, _, n, r, _ in pads if r != ref),
                min(Point(x, y).distance(Point(hx, hy)) - r for x, y, r, _, _ in vias))
        say('  %s (%.1f, %.1f): %.2f mm' % (ref, hx, hy, d))
    say('\nJ1 pin 1 %s, pin 2 %s, pin 23 %s (expected (9.9, 25.7), (7.36, 25.7), (9.9, 53.64))' % tuple(
        next('(%.2f, %.2f)' % tuple(s[0][0]) for s, _, _, r, num in pads if r == 'J1' and num == k)
        for k in ('1', '2', '23')))
    (LM.OUT / 'probe.txt').write_text('\n'.join(OUT) + '\n')
    print('\n'.join(OUT))


if __name__ == '__main__':
    main()
