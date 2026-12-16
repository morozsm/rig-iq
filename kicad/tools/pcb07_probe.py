"""Independent probe of the filled rev 0.7 board (reads the .kicad_pcb, not the generator's model of it).

Needs shapely: run with KiCad's Python, after pcb07_kicad.sh has filled the zones:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        kicad/tools/pcb07_probe.py

Writes kicad/rig-iq-rev07/output/probe.txt: planes under RF, crossings, vias near RF, pour clearance, stubs per
variant, USB lengths.
"""
import collections
import heapq
import math

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import gen_rev07_sch as G
import pcb07_check as C
import pcb07_gen as GEN
import pcb07_layout as L
import pcb07_model as M
import rev07_design as D

OUT = []


def say(*a):
    OUT.append(' '.join(str(x) for x in a))


def shape_geom(shape):
    pts, r = shape
    if len(pts) == 1:
        return Point(pts[0]).buffer(r)
    if len(pts) == 2:
        return LineString(pts).buffer(r) if r else LineString(pts)
    return Polygon(pts)


def main():
    tree, pads, segs, vias, holes = C.load()
    segs = [(s, l, M.short(n)) for s, l, n in segs]
    pads = [(s, l, M.short(n), ref, num) for s, l, n, ref, num in pads]
    vias = [(x, y, r, d, M.short(n)) for x, y, r, d, n in vias]
    fills = collections.defaultdict(list)
    for z in G.kids(tree, 'zone'):
        net = G.kid(z, 'net')
        for fp in G.kids(z, 'filled_polygon'):
            pts = [(C.f(p[1]) - C.OX, C.f(p[2]) - C.OY) for p in G.kid(fp, 'pts')[1:]]
            fills[(str(G.kid(fp, 'layer')[1]), M.short(str(net[1])))].append(Polygon(pts).buffer(0))
    fill = {k: unary_union(v) for k, v in fills.items()}

    rf = collections.defaultdict(list)                       # net -> [(layer, width, p0, p1)]
    for (pts, r), layer, net in segs:
        if net in GEN.KEEPSET:
            rf[net].append((layer, 2 * r, pts[0], pts[1]))
    for y, net in ((L.Y_VU, 'COUPLED_MAIN'), (L.CPL_YT, 'COUPLED_TAP')):
        rf[net].append((M.F, 0.337, (L.CPL_X0, y), (L.CPL_X1, y)))

    # ---- planes under RF
    say('PLANES UNDER RF  (strip = trace width + 0.3 mm each side)')
    say('  net            len mm  ref   ref missing mm2   L3 3V3D mm2  L3 void mm2   (L1 lines: ref L2)')
    cut = []
    for ref, nums, inner in L.CUTOUTS:
        for s, _, _, r, num in pads:
            if r == ref and num in nums:
                cut.append(box(*M.bbox(s)).buffer(0.02))
    cut = unary_union(cut)
    for net in sorted(rf):
        for layer, name, refl, wide in ((M.F, 'L2', 'In1.Cu', False), (M.F, 'L3', 'In2.Cu', True),
                                        (M.B, 'L3', 'In2.Cu', False)):
            part = [(w, a, b) for l, w, a, b in rf[net] if l == layer and (w >= 1.0) == wide]
            if not part:
                continue
            strip = unary_union([LineString([a, b]).buffer(w / 2 + 0.3) for w, a, b in part])
            strip = strip.intersection(box(0.3, 0.3, L.W - 0.3, L.H - 0.3))
            miss = strip.difference(fill[(refl, 'GND')]).difference(cut)
            v33 = strip.intersection(fill.get(('In2.Cu', '3V3D'), Polygon())).area
            l3 = strip.difference(fill[('In2.Cu', 'GND')]).difference(fill.get(('In2.Cu', '3V3D'), Polygon()))
            say('  %-14s %6.1f  %s  %8.3f          %6.3f       %6.3f%s' % (
                net, sum(math.dist(a, b) for _, a, b in part), name, miss.area, v33, l3.difference(cut).area,
                '   (wide line: L2 removed, reference L3; plated-hole antipads at T301 count as void)' if wide else ''))

    # ---- HF and VU corridors (review N2, round 4): L2 void, solid L3, nothing foreign on L3 / L4
    for cname, boxes, keep, sel in (
            ('HF', [L.HF_VOID], L.HF_KEEP, lambda a: a[1] < 50),
            ('VU', L.VU_VOIDS, L.VU_KEEP, lambda a: a[1] > 50)):
        cor = unary_union([box(*v) for v in boxes])
        l2g = fill[('In1.Cu', 'GND')].intersection(cor)
        say('\n%s CORRIDOR  (L2 void zones %s): L2 copper left inside: %.3f mm2 (pads of the through-hole parts and'
            ' the SMA ground rings count)' % (cname, ', '.join('x %.1f..%.1f y %.2f..%.2f' % (v[0], v[2], v[1], v[3])
                                                               for v in boxes), l2g.area))
        wide_lines = [(w, a, b) for net in rf for l, w, a, b in rf[net] if l == M.F and w >= 1.0 and sel(a)]
        core3 = unary_union([LineString([a, b]).buffer(w / 2 + keep - 0.02) for w, a, b in wide_lines])
        core4 = core3 if cname == 'HF' else unary_union(     # L4 sits behind the solid L3: VU keeps the 3 h rule there
            [LineString([a, b]).buffer(w / 2 + L.RF_KEEP - 0.02) for w, a, b in wide_lines])
        core = core3
        for lname, layer in (('L3', 'In2.Cu'), ('L4', 'B.Cu')):
            core = core3 if lname == 'L3' else core4
            foreign = [(other, hit) for (pts, r), l2, other in segs if M.LAYER_NAME[l2] == layer and other != 'GND'
                       for hit in [LineString(pts).buffer(r).intersection(core)] if not hit.is_empty]
            fv = [(net, x, y) for x, y, r, _, net in vias if net != 'GND' and Point(x, y).buffer(r).intersects(core)]
            say('  %s foreign tracks within %.2f mm of the wide %s line: %d (%s); signal vias (L3 and L4 rule): %d (%s)' % (
                lname, keep if lname == 'L3' else (keep if cname == 'HF' else L.RF_KEEP), cname, len(foreign), ', '.join(sorted({o for o, _ in foreign})) or '-', len(fv),
                ', '.join(sorted({n for n, _, _ in fv})) or '-'))
        core = core3
        v33c = fill.get(('In2.Cu', '3V3D'), Polygon()).intersection(core).area
        say('  L3 3V3D copper in the corridor: %.3f mm2' % v33c)
        gnd3 = core.difference(fill[('In2.Cu', 'GND')]).area
        say('  L3 not ground inside the corridor (pad antipads, plated holes): %.2f mm2 of %.1f mm2' % (gnd3, core.area))

    # ---- foreign copper in the RF shadow
    say('\nFOREIGN L3 / L4 TRACKS WITHIN %.2f mm OF RF COPPER (edge to edge, in plan)' % L.RF_KEEP)
    gates = unary_union([box(x0, y0, x1, y1) for _, x0, y0, x1, y1 in L.GATES])
    crossings = collections.defaultdict(set)
    bad = []
    for net, lines in rf.items():
        for layer, w, a, b in lines:
            def reach(lay):
                if w < 1.0:
                    return L.RF_KEEP
                return L.HF_KEEP if a[1] < 50 else (L.VU_KEEP if lay == M.I2 else L.RF_KEEP)
            shadows = {lay: LineString([a, b]).buffer(w / 2 + reach(lay) - 0.02) for lay in (M.I2, M.B)}
            for (pts, r), l2, other in segs:
                if l2 not in (M.I2, M.B) or other == net or other in GEN.KEEPSET:
                    continue
                if l2 == M.B and layer == M.B:
                    continue
                hit = LineString(pts).buffer(r).intersection(shadows[l2])
                if hit.is_empty:
                    continue
                gname = next((n for n, x0, y0, x1, y1 in L.GATES
                              if box(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3).contains(hit.centroid)), None)
                if l2 == M.B and gname and other in L.GATE_NETS:
                    crossings[(gname, net)].add(other)
                else:
                    bad.append('  %s on %s under %s at (%.1f, %.1f)' % (other, M.LAYER_NAME[l2], net,
                                                                      hit.centroid.x, hit.centroid.y))
    say('  outside the declared gates, or on L3: %d' % len(set(bad)))
    OUT.extend(sorted(set(bad))[:60])
    say('  declared L4 crossings (gate, RF line: nets):')
    for (gname, net), nets in sorted(crossings.items()):
        say('    %-20s %-10s %s' % (gname, net, ', '.join(sorted(nets))))
    allx = set().union(*crossings.values()) if crossings else set()
    say('  distinct nets crossing: %d; clock/data/I2C/USB/SWD/crystal among them: %s' % (
        len(allx), sorted(n for n in allx if n.startswith(('ADC_CLK', 'ADC_D', 'I2C', 'USB', 'SW', 'OSC', 'MCO'))
                          and n != 'SW_CTL') or 'none'))
    del gates

    # ---- vias near RF
    say('\nNON-GND VIAS WITHIN %.2f mm OF RF COPPER (via edge to trace edge)' % L.RF_KEEP)
    near = []
    for x, y, r, _, net in vias:
        if net == 'GND' or net in GEN.KEEPSET:
            continue
        for rn, lines in rf.items():
            d = min(M.seg_pt(x, y, *a, *b) - w / 2 - r - (((L.HF_KEEP if a[1] < 50 else L.VU_KEEP) - L.RF_KEEP) if w >= 1.0 else 0.0)
                    for _, w, a, b in lines)
            if d < L.RF_KEEP - 0.01:
                near.append('  %s via (%.2f, %.2f): %.2f mm from %s' % (net, x, y, d, rn))
    say('  count: %d' % len(near))
    OUT.extend(near[:30])

    # ---- L1 pour clearance
    say('\nL1 GROUND POUR, MINIMUM DISTANCE FROM THE TRACE EDGE (mm, excluding the SMA / selector pads)')
    pour = fill[('F.Cu', 'GND')]
    for net in sorted(rf):
        part = [(w, a, b) for l, w, a, b in rf[net] if l == M.F]
        if part:
            say('  %-14s %.3f' % (net, min(LineString([a, b]).distance(pour) - w / 2 for w, a, b in part)))
    for name, y, sign in (('coupler, outside the tap line', L.CPL_YT, -1), ('coupler, outside the main line', L.Y_VU, 1)):
        d = []
        for k in range(1, 40):
            x = L.CPL_X0 + (L.CPL_X1 - L.CPL_X0) * k / 40
            probe = LineString([(x, y + sign * 0.1685), (x, y + sign * 4)])
            hit = probe.intersection(pour)
            d.append(4 - 0.1685 if hit.is_empty else Point(x, y + sign * 0.1685).distance(hit))
        say('  %s: min %.3f' % (name, min(d)))

    pad_checks(segs, pads, vias, fill)
    stubs(segs, pads)
    usb(segs, pads)
    (M.PRJ / 'output' / 'probe.txt').write_text('\n'.join(OUT) + '\n')
    print('\n'.join(OUT))


def pad_checks(segs, pads, vias, fill):
    """what the line-based checks above cannot see: the SMA launches and the other pads on RF nets"""
    say('\nSMA LAUNCHES  (centre pad + %.1f mm: foreign L3 / L4 copper, signal vias; L3 ground under the pad)'
        % L.LAUNCH_KEEP)
    for ref in L.LAUNCHES:
        pad = next(s for s, _, _, r, num in pads if r == ref and num == '1')
        zone = box(*M.bbox(pad)).buffer(L.LAUNCH_KEEP - 0.02, join_style=2)
        under = box(*M.bbox(pad)).intersection(box(0.5, 0.0, L.W - 0.5, L.H))
        tracks = sorted({'%s %s' % (n, M.LAYER_NAME[l]) for (p, r), l, n in segs
                         if l in (M.I2, M.B) and n != 'GND' and LineString(p).buffer(r).intersects(zone)})
        near = sorted({n for x, y, r, _, n in vias if n != 'GND' and n not in GEN.KEEPSET
                       and Point(x, y).buffer(r).intersects(zone)})
        gnd = under.intersection(fill[('In2.Cu', 'GND')]).area / under.area
        say('  %-6s tracks %-3d vias %-3d L3 ground %5.1f %%  %s' % (ref, len(tracks), len(near), 100 * gnd,
                                                                    ', '.join(tracks + near)))
    rfp = [(shape_geom(s), n, '%s.%s' % (r, num)) for s, _, n, r, num in pads if n in GEN.KEEPSET and r != 'TL401']
    close = set()
    for x, y, r, _, n in vias:
        if n == 'GND' or n in GEN.KEEPSET:
            continue
        for g, net, name in rfp:
            d = g.distance(Point(x, y)) - r
            if d < L.RF_KEEP - 0.01:
                close.add('  %s via (%.2f, %.2f): %.2f mm from %s (%s)' % (n, x, y, d, name, net))
    say('\nSIGNAL VIAS WITHIN %.2f mm OF AN RF PAD: %d' % (L.RF_KEEP, len(close)))
    OUT.extend(sorted(close))
    gates = [box(x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3) for _, x0, y0, x1, y1 in L.GATES]
    under = set()
    for (p, r), l, n in segs:
        if l not in (M.I2, M.B) or n == 'GND' or n in GEN.KEEPSET:
            continue
        line = LineString(p).buffer(r)
        for g, net, name in rfp:
            hit = line.intersection(g)
            if not hit.is_empty and not (l == M.B and n in L.GATE_NETS and any(k.contains(hit.centroid) for k in gates)):
                under.add('  %s on %s under %s (%s)' % (n, M.LAYER_NAME[l], name, net))
    say('\nFOREIGN L3 / L4 TRACKS DIRECTLY UNDER AN RF PAD, OUTSIDE THE GATES: %d' % len(under))
    OUT.extend(sorted(under))
    thru = {}
    for s, layers, n, ref, num in pads:
        if n not in GEN.KEEPSET or len(layers) < 2:
            continue                                  # through-hole pads are RF copper on every layer
        g = shape_geom(s)
        for (p, r), l, m in segs:
            if l in (M.I2, M.B) and m != 'GND' and m not in GEN.KEEPSET:
                d = LineString(p).buffer(r).distance(g)
                if d < L.RF_KEEP - 0.02:
                    key = (m, M.LAYER_NAME[l], '%s.%s' % (ref, num), n)
                    thru[key] = min(d, thru.get(key, 9.0))
    say('\nFOREIGN L3 / L4 TRACKS WITHIN %.2f mm OF A THROUGH-HOLE RF PAD: %d' % (L.RF_KEEP, len(thru)))
    OUT.extend('  %s on %s: %.2f mm from %s (%s)' % (m, l, d, pad, n) for (m, l, pad, n), d in sorted(thru.items()))


def graph_of(net, segs, pads, step=0.05):
    """copper graph of one net: points along the L1/L4 tracks and pad centres; pads join the points inside them"""
    nodes, adj = [], collections.defaultdict(dict)

    def add(p, layer):
        nodes.append((p, layer))
        return len(nodes) - 1

    def link(a, b):
        d = math.dist(nodes[a][0], nodes[b][0])
        if b not in adj[a] or d < adj[a][b]:
            adj[a][b] = adj[b][a] = d
    for (pts, r), layer, n in segs:
        if n != net:
            continue
        a, b = pts
        k = max(1, int(math.dist(a, b) / step))
        prev = None
        for i in range(k + 1):
            cur = add((a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k), layer)
            if prev is not None:
                link(prev, cur)
            prev = cur
    grid = collections.defaultdict(list)
    for i, (p, layer) in enumerate(nodes):
        grid[(round(p[0] * 10), round(p[1] * 10))].append(i)
    for i, (p, layer) in enumerate(nodes):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in grid.get((round(p[0] * 10) + dx, round(p[1] * 10) + dy), ()):
                    if j > i and math.dist(p, nodes[j][0]) <= 0.08:
                        link(i, j)
    padnodes = {}
    for s, layers, n, ref, num in pads:
        if n != net:
            continue
        g = shape_geom(s)
        c = g.centroid
        me = add((c.x, c.y), M.F)
        padnodes.setdefault((ref, num), []).append((me, g))
        for i, (p, layer) in enumerate(nodes[:-1]):
            if g.buffer(0.01).contains(Point(p)):
                link(me, i)
    items = [x for v in padnodes.values() for x in v]
    for i, (a, ga) in enumerate(items):
        for b, gb in items[i + 1:]:
            if ga.intersects(gb):
                link(a, b)
    return nodes, adj, padnodes


def paths(adj, source):
    dist, prev, heap = {source: 0.0}, {}, [(0.0, source)]
    while heap:
        d, i = heapq.heappop(heap)
        if d > dist[i]:
            continue
        for j, w in adj[i].items():
            if d + w < dist.get(j, 1e9):
                dist[j], prev[j] = d + w, i
                heapq.heappush(heap, (d + w, j))
    return dist, prev


def stubs(segs, pads):
    say('\nSTUBS ON RF NETS: copper length from the live path to the farthest dead pad centre, mm')
    say('  (live path = shortest copper between the FITTED terminals; fitted shunt parts count as terminals;')
    say('   a net with fewer than two fitted terminals is disconnected and listed as isolated)')
    parts = M.parts()
    nets = sorted({n for _, _, n in segs if n in GEN.RF} - {'COUPON'})
    graphs = {n: graph_of(n, segs, pads) for n in nets}
    worst = collections.defaultdict(float)
    rows = {}
    for variant in D.VARIANTS:
        for net, (nodes, adj, padnodes) in graphs.items():
            def fitted(ref):
                p = parts.get(ref)
                return p is not None and (ref == 'TL401' or ref.startswith('TP') or D.fitted(p, variant))
            live = [v[0][0] for (ref, num), v in padnodes.items() if fitted(ref)]
            if len(live) < 2:
                continue
            tree = {live[0]}
            dist, prev = paths(adj, live[0])
            for t in live[1:]:
                i = t
                while i in prev and i not in tree:
                    tree.add(i)
                    i = prev[i]
                tree.add(t)
            far, who = 0.0, ''
            for (ref, num), v in padnodes.items():
                if fitted(ref):
                    continue
                px, py = nodes[v[0][0]][0]
                if L.CPL_X0 - 0.1 <= px <= L.CPL_X1 + 0.1 and min(abs(py - L.Y_VU), abs(py - L.CPL_YT)) < 0.1:
                    continue          # bridge-cap pad lying on a coupled line (TL401 copper): not a branch
                best = 1e9
                dd, _ = paths(adj, v[0][0])
                best = min((dd.get(i, 1e9) for i in tree), default=1e9)
                if best < 1e8 and best > far:
                    far, who = best, '%s.%s' % (ref, num)
            if far > worst[net]:
                worst[net] = far
                rows[net] = (variant, who)
    for net in nets:
        variant, who = rows.get(net, ('-', '-'))
        say('  %-12s %5.2f  %s %s' % (net, worst[net], who, '(' + variant + ')' if who != '-' else ''))


def usb(segs, pads):
    say('\nUSB HS LENGTHS, connector pad to MCU pad centre (copper, via the ESD pads and the 0 ohm), mm')
    out = {}
    for sig, ref_r, pin_mcu, plugs in (('DP', 'R205', '59', ('A6', 'B6')), ('DM', 'R206', '58', ('A7', 'B7'))):
        nodes, adj, padnodes = graph_of('USB_' + sig, segs, pads)
        n2, a2, p2 = graph_of('USB_%s_MCU' % sig, segs, pads)
        second = paths(a2, p2[(ref_r, '2')][0][0])[0][p2[('U201', pin_mcu)][0][0]]
        r = math.dist(nodes[padnodes[(ref_r, '1')][0][0]][0], n2[p2[(ref_r, '2')][0][0]][0])
        for plug in plugs:
            first = paths(adj, padnodes[('J101', plug)][0][0])[0][padnodes[(ref_r, '1')][0][0]]
            out[(sig, plug)] = first + r + second
    for (sig, plug), v in sorted(out.items()):
        say('  %s from %s: %.2f' % (sig, plug, v))
    say('  mismatch plug side A (A6/A7): %.2f mm; side B (B6/B7): %.2f mm' % (
        abs(out[('DP', 'A6')] - out[('DM', 'A7')]), abs(out[('DP', 'B6')] - out[('DM', 'B7')])))


if __name__ == '__main__':
    main()
