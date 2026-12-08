"""Independent probe of the filled Lite daughterboard: reads the .kicad_pcb, not the generator's model.

Needs shapely, so run with KiCad's Python after pcblite_kicad.sh has filled the zones:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        kicad/tools/pcblite_probe.py

Writes kicad/rig-iq-lite/output/probe.txt.
"""
import collections
import heapq
import math

import shapely.ops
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
    cuts = [[(0.0, s[0][0]), (math.dist(*s[0]), s[0][1])] for s, _ in mine]
    ends = [(p, l, s[1]) for s, l in mine for p in s[0]]

    def tap(i, point, reach):
        """node on segment i next to `point`, if within `reach` -> (position, gap)"""
        p, q = mine[i][0][0]
        length = math.dist(p, q)
        t = 0.0 if not length else max(0.0, min(1.0, ((point[0] - p[0]) * (q[0] - p[0]) +
                                                      (point[1] - p[1]) * (q[1] - p[1])) / length ** 2))
        at = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        gap = math.dist(at, point)
        if gap > reach:
            return None
        cuts[i].append((t * length, at))
        return at, gap

    for i, ((pts, r), layer) in enumerate(mine):              # joints: an end inside another segment's copper
        for e, l, re in ends:
            if l == layer:
                hit = tap(i, e, r + re - 0.01)
                if hit:
                    link(key(e, layer), key(hit[0], layer), hit[1])
    for i, ((a0, a1), _) in enumerate(s for s, _ in mine):    # two segments that cross or overlap in the middle
        for j in range(i + 1, len(mine)):
            if mine[i][1] == mine[j][1] and M.shape_dist(mine[i][0], mine[j][0]) <= 0:
                (b0, b1) = mine[j][0][0]
                p, q = shapely.ops.nearest_points(LineString([a0, a1]), LineString([b0, b1]))
                hit_i, hit_j = tap(i, (p.x, p.y), 0.01), tap(j, (q.x, q.y), 0.01)
                if hit_i and hit_j:
                    link(key(hit_i[0], mine[i][1]), key(hit_j[0], mine[j][1]), p.distance(q))
    for x, y, r, _, n in vias:
        if n != net:
            continue
        for l in (M.F, M.I2, M.B):
            link((x, y, 'via'), key((x, y), l), 0.0, 0)
        for i, (_, layer) in enumerate(mine):
            hit = tap(i, (x, y), r + mine[i][0][1] - 0.02)     # touching copper joins
            if hit:
                link(key(hit[0], layer), key((x, y), layer), hit[1])
    for shape, layers, n, ref, num in pads:
        if n != net:
            continue
        cx = sum(p[0] for p in shape[0]) / len(shape[0])
        cy = sum(p[1] for p in shape[0]) / len(shape[0])
        for i, (_, layer) in enumerate(mine):
            if layer in layers and M.shape_dist(mine[i][0], shape) <= 0:
                p, q = mine[i][0][0]
                hit = tap(i, (cx, cy), 99)
                for at in (hit[0], p, q):
                    if M.shape_dist(([at], mine[i][0][1]), shape) <= 0:
                        cuts[i].append((math.dist(p, at), at))
                        link((ref, num), key(at, layer), math.dist(at, (cx, cy)))
        for x, y, r, _, vn in vias:
            if vn == net and M.shape_dist(([(x, y)], r), shape) <= 0:
                for l in layers:
                    link((ref, num), key((x, y), l), math.dist((x, y), (cx, cy)))
    for i, ((pts, r), layer) in enumerate(mine):
        cuts[i].sort()
        for (d0, u), (d1, v) in zip(cuts[i], cuts[i][1:]):
            link(key(u, layer), key(v, layer), d1 - d0)
    start, goal = (a[0], a[1]), (b[0], b[1])
    best = {start: 0.0}
    queue = [(0.0, 0, 0, start)]
    count = 0
    while queue:
        d, nvia, _, u = heapq.heappop(queue)
        if u == goal:
            return d, nvia
        for v, w, via in nodes.get(u, ()):
            if len(u) == 3 and u[2] == 'via':
                via = 1
            nd = d + w
            if nd < best.get(v, 1e9):
                best[v] = nd
                count += 1
                heapq.heappush(queue, (nd, nvia + via, count, v))
    return None, None


def review(pads, segs, vias, fill):
    """the numbers behind the findings of docs/reviews/2026-12-08-lite-layout-review.md"""
    def path(label, net, a, b):
        d, nv = path_length(pads, segs, vias, net, a, b)
        say('  %-34s %s' % (label, 'NOT FOUND' if d is None else '%5.1f mm, %d vias' % (d, nv)))

    def copper(net):
        mine = [(s, l) for s, l, n in segs if n == net]
        return (sum(math.dist(*s[0]) for s, _ in mine), sum(1 for v in vias if v[4] == net),
                min((2 * s[1] for s, _ in mine), default=0.0))

    say('\nREVIEW M1  mixer supply')
    for label, a, b in (('C501.1 -> U2.16', ('C501', '1'), ('U2', '16')), ('C501.1 -> U2.15', ('C501', '1'), ('U2', '15')),
                        ('C303.1 -> C501.1', ('C303', '1'), ('C501', '1'))):
        path(label, '3V3_QSD', a, b)
    say('  3V3_QSD: %.1f mm, %d vias, narrowest %.2f mm' % copper('3V3_QSD'))

    say('\nREVIEW M2  VREF_Q returns (sampling capacitor pad -> C218)')
    for cap in ('C502', 'C503', 'C504', 'C505'):
        path(f'{cap}.2 -> C218.1', 'VREF_Q', (cap, '2'), ('C218', '1'))

    say('\nREVIEW M3  Lite-Wide')
    path('W3_P2  U20.1 -> R823.1', 'W3_P2', ('U20', '1'), ('R823', '1'))
    path('W_BN   C833.1 -> TP804', 'W_BN', ('C833', '1'), ('TP804', '1'))
    path('Net-(C804-Pad1) R804.2 -> C804.1', 'Net-(C804-Pad1)', ('R804', '2'), ('C804', '1'))
    path('AD_REFIO  U6.11 -> C844', 'AD_REFIO', ('U6', '11'), ('C844', '1'))
    path('AD_REGCAP U6.3 -> C845', 'AD_REGCAP', ('U6', '3'), ('C845', '1'))
    wide = sorted({n for _, _, n in segs if n.startswith('W') or (n.startswith('Net-(C8'))})
    for net in wide:
        say('  %-18s copper %6.1f mm, %2d vias' % ((net,) + copper(net)[:2]))
    inputs = [(LineString(s[0]).buffer(s[1]), l, n) for s, l, n in segs if n in ('W_AP', 'W_AN', 'W_BP', 'W_BN')]
    under, beside = collections.defaultdict(float), collections.defaultdict(float)
    for s, layer, net in segs:
        if net not in L.DIGITAL_NETS:
            continue
        line = LineString(s[0])
        for g, lg, n in inputs:
            if lg == M.B and layer == M.I2:
                under[net, n] += line.intersection(g.buffer(s[1])).length
            elif lg == layer:
                beside[net, n] += line.intersection(g.buffer(s[1] + 1.0)).length
    say('  digital on L3 directly over an ADC input on L4: %s'
        % (', '.join(f'{a} / {b} {v:.1f} mm' for (a, b), v in sorted(under.items()) if v > 0.05) or 'none'))
    say('  digital on the same layer within 1 mm of an ADC input: %s'
        % (', '.join(f'{a} / {b} {v:.1f} mm' for (a, b), v in sorted(beside.items()) if v > 0.05) or 'none'))

    say('\nREVIEW N1  decoupling, pin -> capacitor')
    for net, pin, cap in (('3V3_LO', ('U10', '16'), 'C909'), ('VCC25', ('U9', '5'), 'C908'),
                          ('VREFH', ('U5', '3'), 'C709'), ('AK_VDD18', ('U5', '19'), 'C714'),
                          ('AK_VDD18', ('U5', '19'), 'C713'), ('3V3_LO', ('U7', '7'), 'C304'),
                          ('VOPA', ('U18', '8'), 'C853')):
        path('%s.%s -> %s' % (*pin, cap), net, pin, (cap, '1'))

    say('\nREVIEW N2  LO_S1 against sampling node P3 (same layer)')
    gaps, length = [], 0.0
    p3 = [(LineString(s[0]), s[1], l) for s, l, n in segs if n == 'P3']
    for s, layer, net in segs:
        if net != 'LO_S1':
            continue
        line = LineString(s[0])
        near = [g.buffer(1.0 + r + s[1]) for g, r, l in p3 if l == layer]
        gaps += [line.distance(g) - r - s[1] for g, r, l in p3 if l == layer]
        if near:
            length += line.intersection(unary_union(near)).length
    say('  smallest gap %.2f mm (at the neighbouring U2 pins), %.1f mm of LO_S1 within 1 mm' % (min(gaps), length))

    say('\nREVIEW N3  L2 voids around the AK5552 (merged antipads)')
    for label, area in (('below U5', box(35.5, 49.5, 44.5, 54.0)), ('left of U5', box(33.5, 43.0, 36.6, 50.0)),
                        ('under U6', box(27.0, 47.0, 33.5, 53.5))):
        holes = area.difference(fill[('In1.Cu', 'GND')])
        parts = sorted((g.area for g in getattr(holes, 'geoms', [holes])), reverse=True)
        big = max(getattr(holes, 'geoms', [holes]), key=lambda g: g.area)
        x0, y0, x1, y1 = big.bounds
        say('  %-11s %4.1f %% void, largest %.2f mm2 (%.1f x %.1f mm)'
            % (label, 100 * holes.area / area.area, parts[0], x1 - x0, y1 - y0))

    say('\nREVIEW N4  filter inductors without a ground via within 2 mm of the centre')
    centres = {}
    for s, _, _, ref, num in pads:
        if ref.startswith('L4'):
            centres.setdefault(ref, []).append((sum(p[0] for p in s[0]) / len(s[0]),
                                                sum(p[1] for p in s[0]) / len(s[0])))
    bare = []
    for ref, pts in sorted(centres.items()):
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        if not any(n == 'GND' and math.hypot(x - cx, y - cy) <= 2.0 for x, y, _, _, n in vias):
            bare.append(ref)
    say('  %d of %d: %s' % (len(bare), len(centres), ', '.join(bare) or 'none'))

    say('\nREVIEW N5  L4 copper other than ground within %.1f mm of the H3 centre' % L.H3_KEEP_B)
    at = Point(L.HOLES['H3'])
    found = [f'{n} track' for s, l, n in segs if l == M.B and n != 'GND' and geom(s).distance(at) < L.H3_KEEP_B]
    found += [f'{n} via' for x, y, r, _, n in vias if n != 'GND' and Point(x, y).distance(at) - r < L.H3_KEEP_B]
    found += [f'pad {r}.{num}' for s, layers, n, r, num in pads if M.B in layers and n != 'GND' and r != 'H3'
              and geom(s).distance(at) < L.H3_KEEP_B]
    say('  %s' % (', '.join(sorted(set(found))) or 'none'))


def main():
    tree, pads, segs, vias, holes, fill = load()
    inside_board = box(0.3, 0.3, L.W - 0.3, L.H - 0.3)

    say('PLANES UNDER RF AND LO  (strip = trace width + 0.3 mm each side; L1 lines over L2, L4 lines over L3)')
    say('  net                     L1 mm   L2 missing mm2   L4 mm   L3 missing mm2')
    by_net = collections.defaultdict(list)
    for (pts, r), layer, net in segs:
        if net in L.KEEP_NETS:
            by_net[net].append((layer, 2 * r, pts[0], pts[1]))
    gaps = []
    for net in sorted(by_net):
        row = []
        for layer, ref in ((M.F, 'In1.Cu'), (M.B, 'In2.Cu')):
            part = [(w, a, b) for l, w, a, b in by_net[net] if l == layer]
            if not part:
                row += [0.0, 0.0]
                continue
            strip = unary_union([LineString([a, b]).buffer(w / 2 + 0.3) for w, a, b in part]).intersection(
                inside_board)
            hole = strip.difference(fill[(ref, 'GND')])
            row += [sum(math.dist(a, b) for _, a, b in part), hole.area]
            for g in getattr(hole, 'geoms', [hole]):
                if g.area > 0.05:
                    c = g.centroid
                    near = [f'{n} via' for x, y, r, _, n in vias if math.hypot(x - c.x, y - c.y) < 1.0]
                    near += [f'{rf}.{num}' for s, layers, _, rf, num in pads if len(layers) > 1
                             and geom(s).distance(c) < 1.0]
                    gaps.append('    %s: %.2f mm2 in %s at (%.1f, %.1f) %s' % (net, g.area, ref, c.x, c.y,
                                                                         ', '.join(sorted(set(near)))))
        say('  %-22s %6.1f   %8.3f       %6.1f   %8.3f' % (net, *row))
    say('  gaps over 0.05 mm2:')
    OUT.extend(gaps)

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

    say('\nL3 / L4 COPPER INSIDE THE U.FL AND MIXER KEEP-OUT BOXES (tracks and bottom pads other than ground)')
    ufl = next(geom(s) for s, _, _, r, num in pads if r == 'J2' and num == '1').bounds
    k = L.LAUNCH_KEEP
    for label, area in (('U.FL', box(max(ufl[0] - k, 0), ufl[1] - k, ufl[2] + k, ufl[3] + k)),
                        ('mixer', box(*L.MIXER_BOX))):
        found = {f'{n} {M.LAYER_NAME[l]}' for s, l, n in segs
                 if l in (M.I2, M.B) and n != 'GND' and geom(s).intersects(area)}
        found |= {f'pad {r}.{num}' for s, layers, n, r, num in pads
                  if layers == frozenset([M.B]) and n != 'GND' and geom(s).intersects(area)}
        say('  %-6s %s' % (label, ', '.join(sorted(found)) or 'clear'))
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

    say('\nMOUNTING SCREWS (copper other than the ground pour within the screw-head radius 2.5 of the hole centre)')
    for ref, (hx, hy) in L.HOLES.items():
        at = Point(hx, hy)
        found = [(geom(s).distance(at), f'{n} track {l}') for s, l, n in segs]
        found += [(geom(s).distance(at), f'pad {r}.{num} {n}') for s, _, n, r, num in pads if r != ref]
        found += [(Point(x, y).distance(at) - r, f'{n} via') for x, y, r, _, n in vias]
        near = sorted((round(d, 2), w) for d, w in found if d < 2.5)
        say('  %s (%.1f, %.1f): %s' % (ref, hx, hy, ', '.join(f'{w} at {d}' for d, w in near[:8]) or 'clear'))

    def centre(k):
        pts = next(s[0] for s, _, _, r, num in pads if r == 'J1' and num == k)
        return '(%.2f, %.2f)' % (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

    say('\nJ1 pin 1 %s, pin 2 %s, pin 23 %s (expected (9.9, 25.7), (7.36, 25.7), (9.9, 53.64))' % tuple(
        centre(k) for k in ('1', '2', '23')))
    review(pads, segs, vias, fill)
    (LM.OUT / 'probe.txt').write_text('\n'.join(OUT) + '\n')
    print('\n'.join(OUT))


if __name__ == '__main__':
    main()
