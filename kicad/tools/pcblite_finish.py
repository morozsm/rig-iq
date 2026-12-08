"""Finisher for the nets the main router leaves open: negotiated congestion.

Open nets may cross routed ones at a price; whatever overlaps is routed again, at a rising price and history cost,
until nothing does (negotiate). Draft C replaced the earlier one-victim rip-up queue, which did not converge on the
dense Lite-Wide section. Returns the nets still open.
"""
import math
import sys
import time

import pcb07_gen as GEN
import pcb07_model as M
import pcb07_route as R
import pcblite_layout as L

MAX_ROUNDS = 80
MAX_TIME = 3000          # s
HIST = 0.8
SPACE = 0.127           # JLC 4-layer minimum; the finisher may use it, the main router keeps 0.15
VIA, DRILL = 0.45, 0.2  # likewise the smaller via


_slow_cells = R.cells_near


def cells_near(shape, grow, nx, ny):
    """as R.cells_near; tracks and vias row by row instead of point by point (a capsule is convex)"""
    pts, r = shape
    if len(pts) > 2:
        return _slow_cells(shape, grow, nx, ny)
    (ax, ay), (bx, by) = pts[0], pts[-1]
    lim = grow + r - 1e-6
    if lim <= 0:
        return []
    pitch = R.PITCH
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    ux, uy = (dx / length, dy / length) if length else (1.0, 0.0)
    out = []
    for j in range(max(0, int(math.ceil((min(ay, by) - lim) / pitch))),
                   min(ny - 1, int((max(ay, by) + lim) / pitch)) + 1):
        y = j * pitch
        lo, hi = 1e9, -1e9
        for px, py in ((ax, ay), (bx, by)):
            h = lim * lim - (y - py) * (y - py)
            if h > 0:
                h = math.sqrt(h)
                lo, hi = min(lo, px - h), max(hi, px + h)
        if length:
            s0, s1 = -1e9, 1e9
            # |across| < lim and 0 <= along <= length, both linear in x (measured from ax)
            for k, c, a, b in ((uy, -(y - ay) * ux, -lim, lim), (ux, (y - ay) * uy, 0.0, length)):
                if abs(k) < 1e-12:
                    if not a <= c <= b:
                        s0, s1 = 1.0, 0.0
                else:
                    e, f = sorted(((a - c) / k, (b - c) / k))
                    s0, s1 = max(s0, e), min(s1, f)
            if s0 <= s1:
                lo, hi = min(lo, ax + s0), max(hi, ax + s1)
        if lo <= hi:
            i0, i1 = max(0, int(math.ceil(lo / pitch))), min(nx - 1, int(math.floor(hi / pitch)))
            if i0 <= i1:
                out.extend(range(j * nx + i0, j * nx + i1 + 1))
    return out


R.cells_near = cells_near


def clearance(a, b):
    return 0.2 if a in L.RF_NETS or b in L.RF_NETS else SPACE


def grid_clearance(item, kind):
    if item.net in L.RF_NETS:
        return 0.45 if item.kind != 'pad' else 0.258
    return SPACE + 0.006


def negotiate(queue, live, gr, connect, crossed, rip, is_open):
    """Negotiated congestion: open nets may cross other routed nets at a price; every net that is crossed or crosses
    is routed again, the price and the history cost of contested cells rising, until nothing overlaps."""
    start = time.time()

    def conflicts():
        bad = {}
        for n in list(live):
            for other, hit in crossed(n, live[n][0]).items():
                bad.setdefault(other, []).extend(hit)
        return bad

    price, todo, best = 8.0, list(queue), None
    for round_ in range(1, MAX_ROUNDS + 1):
        for n in todo:
            rip(n)
            connect(n, price)
        bad = conflicts()
        opened = [n for n in sorted(set(queue) | set(live)) if is_open(n)]
        names = sorted(set(bad) | set(opened))
        score = (len(names), len(opened))
        print(f'negotiate round {round_}: {len(bad)} nets in conflict, {len(opened)} open, price {price:.1f}, '
              f'{time.time() - start:.0f} s: {", ".join(names[:24])}', flush=True)
        if best is None or score < best[0]:
            best = (score, {n: v[0] for n, v in live.items()})
        if not names:
            return
        if time.time() - start > MAX_TIME:
            break
        for hit in bad.values():
            for cell in {c for a in hit for c in R.cells_near(a.shape, 0.12, gr.nx, gr.ny)}:
                gr.hist[cell] = min(gr.hist[cell] + HIST, 40.0)
        todo = sorted(names, key=lambda n: (n not in L.W_NODES, (round_ * 7 + sum(map(ord, n))) % 11, n))
        price = min(price * 1.35, 60.0)
    # not clean: the best round, with the nets that overlap taken out and routed again without crossing
    for n in list(live):
        rip(n)
    for n, items in best[1].items():
        live[n] = (items, gr.stamp(items))
    while True:
        bad = conflicts()
        if not bad:
            break
        worst = max(bad, key=lambda n: (n not in L.W_NODES, len(bad[n])))
        rip(worst)
        connect(worst, None)


def finish(b, n_tracks, n_vias):
    """b.tracks[n_tracks:] / b.vias[n_vias:] are the router's work and may be ripped up"""
    old_via, old_pitch = R.VIA_D, R.PITCH
    R.PITCH = 0.05
    R.VIA_D = VIA
    GEN.clearance_nets = clearance
    routed_t, routed_v = b.tracks[n_tracks:], b.vias[n_vias:]
    del b.tracks[n_tracks:], b.vias[n_vias:]
    fixed_ids = {id(it) for it in b.items() if it.kind == 'pad'}
    count = {}
    for net, layer, width, p0, p1 in b.tracks:
        count[(net, p0, p1, layer)] = True
    hand_vias = {(net, x, y) for net, x, y in b.vias}
    keep = []
    for it in b.items():
        if id(it) in fixed_ids:
            keep.append(it)
        elif it.kind == 'track' and (it.net, it.shape[0][0], it.shape[0][1], next(iter(it.layers))) in count:
            keep.append(it)
        elif it.kind == 'via' and (it.net, *it.shape[0][0]) in hand_vias:
            keep.append(it)
    b.index = M.Index()
    for it in keep:
        b.index.add(it)
    # the router's ground fan-outs stay where they are
    for t in [t for t in routed_t if t[0] == 'GND']:
        b.add_track(*t)
    for v in [v for v in routed_v if v[0] == 'GND']:
        b.add_via(*v)
    routed_t = [t for t in routed_t if t[0] != 'GND']
    routed_v = [v for v in routed_v if v[0] != 'GND']

    widths = (0.15, 0.2, 0.35)
    gr = R.Grids(b.W, b.H, widths, grid_clearance)
    ids = {}
    for it in b.items():
        ids.setdefault(it.net, len(ids) + 1)
    for it in b.items():
        gr.add_fixed(it, ids[it.net])
    for (hx, hy), r in b.holes:
        gr.block(([(hx, hy)], r), 0.55, ('t', 'v'))
    for edge in (((0, 0), (b.W, 0)), ((b.W, 0), (b.W, b.H)), ((b.W, b.H), (0, b.H)), ((0, b.H), (0, 0))):
        gr.block((list(edge), 0.0), 0.65, ('t', 'v'))
    for poly in b.keepouts:
        gr.block((poly, 0.0), 0.32, ('v',))
        gr.block((poly, 0.0), 0.2, ('t',), layers=(M.F,))
    # review fixes: L4 under the H3 standoff (N5) and under the bottom fiducials, L3 under the AD7380 inputs (M3)
    h3 = L.HOLES['H3']
    gr.block(([h3], 0.0), L.H3_KEEP_B + 0.11, ('t',), layers=(M.B,))
    gr.block(([h3], 0.0), L.H3_KEEP_B + VIA / 2, ('v',))
    for p in L.FIDUCIALS_B:
        gr.block(([p], 0.0), 1.2, ('t',), layers=(M.B,))
    x0, y0, x1, y1 = L.ADC_IN_BOX
    adc_box = ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0)
    for _, x, y in b.vias:
        gr.block(([(x, y)], 0.0), 0.56, ('v',))
    for it in b.items():
        if it.kind == 'pad':
            gr.block(it.shape, R.VIA_D / 2 + 0.08, ('v',))
    gate = bytearray(gr.n)
    for _, x0, y0, x1, y1 in L.GATES:
        for c in R.cells_near(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), 0.001, gr.nx, gr.ny):
            gate[c] = 1
    deny_for = {}
    for width in widths:
        deny3, shadow = bytearray(gr.n), bytearray(gr.n)
        for p0, p1, w, layer in b.rf_lines:
            for c in R.cells_near(([p0, p1], 0.0), w / 2 + L.RF_KEEP + width / 2 + 0.005, gr.nx, gr.ny):
                deny3[c] = 1
                if layer == M.F:
                    shadow[c] = 1
        gated = bytearray(0 if gate[c] else shadow[c] for c in range(gr.n))
        for x0, y0, x1, y1 in b.launch_boxes():
            for c in R.cells_near(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), width / 2 + 0.005, gr.nx, gr.ny):
                deny3[c] = shadow[c] = gated[c] = 1
        for gate_net, below in ((True, gated), (False, shadow)):
            quiet, closed3 = bytearray(below), bytearray(deny3)      # M3: L3 under the AD7380 inputs stays solid
            for c in R.cells_near(adc_box, width / 2 + 0.2, gr.nx, gr.ny):   # ground; digital lines also stay off L4
                quiet[c] = closed3[c] = 1
            deny_for[gate_net, False, width] = [None, below, closed3]
            deny_for[gate_net, True, width] = [None, quiet, closed3]
    for p0, p1, w, layer in b.rf_lines:
        gr.block(([p0, p1], 0.0), w / 2 + L.RF_KEEP + R.VIA_D / 2, ('v',))
    for x0, y0, x1, y1 in b.launch_boxes():
        gr.block(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), R.VIA_D / 2, ('v',))
    for it in b.rf_pads():
        gr.block(it.shape, L.RF_KEEP + R.VIA_D / 2, ('v',))

    base = {}
    for it in b.items():
        base.setdefault(it.net, []).append(it)

    def items_of(tracks, vias):
        out = {}
        for net, layer, width, p0, p1 in tracks:
            out.setdefault(net, []).append(M.Item(([tuple(p0), tuple(p1)], width / 2), [layer], net, 'track'))
        for net, x, y in vias:
            r = VIA / 2 if (x, y) in L.SMALL_VIAS else old_via / 2
            out.setdefault(net, []).append(M.Item(([(x, y)], r), M.ALL, net, 'via'))
        return out

    # router copper that is too close to a pad is taken out here and reconnected below
    pads = M.Index()
    for it in b.items():
        if it.kind == 'pad':
            pads.add(it)

    def clean(it):
        return all(o.net == it.net or not (o.layers & it.layers) or
                   M.shape_dist(it.shape, o.shape) >= clearance(it.net, o.net) - 0.002       # as the model check
                   for o in pads.near(M.bbox(it.shape, 0.3)))

    live = {}                       # net -> (items, undo)
    keep_big = {}                   # vias of the main router keep their size
    for net, x, y in routed_v:
        keep_big.setdefault(net, set()).add((x, y))
    for net, items in items_of(routed_t, routed_v).items():
        ok = [it for it in items if clean(it)]
        if len(ok) < len(items):
            print(f'finisher: removed {len(items) - len(ok)} item(s) of {net} too close to a pad')
        live[net] = (ok, gr.stamp(ok))

    def cells_of(items, width, nid):
        out = []
        for it in items:
            inner = None
            if it.kind == 'pad' and len(it.shape[0]) == 4:
                x0, y0, x1, y1 = M.bbox(it.shape)
                d = min(0.075, 0.075 * min(x1 - x0, y1 - y0))
                inner = (x0 + d, y0 + d, x1 - d, y1 - d)
            for li, layer in enumerate(R.LAYERS):
                if layer not in it.layers:
                    continue
                g = gr.fixed[(('t', width), layer)]
                for c in R.cells_near(it.shape, 0.001, gr.nx, gr.ny):
                    if inner and not (inner[0] <= (c % gr.nx) * R.PITCH <= inner[2]
                                      and inner[1] <= (c // gr.nx) * R.PITCH <= inner[3]):
                        continue
                    if g[c] in (0, nid):
                        out.append(c + li * gr.n)
        return out

    def is_open(net):
        mine = base[net] + (live[net][0] if net in live else [])
        groups = GEN.groups_of(b, net, mine)
        return len([g for g in groups if any(i.kind == 'pad' for i in g)]) > 1 if net != 'GND' else False

    confined = {}
    halo = {}                      # (id(item), grow) -> cells: M3, digital lines and filter nodes stay apart on L3 / L4
    low = frozenset([M.B, M.I2])

    def foes(net, price=None):
        """what `net` has to stay away from. A filter node searching at a price may push routed digital lines aside"""
        if net in L.W_NODES:
            others = L.DIGITAL_NETS
        elif net in L.DIGITAL_NETS:
            others = L.W_NODES
        else:
            return []
        soft = price is not None and net in L.W_NODES
        return [it for o in others if o in base for it in base[o] + (live[o][0] if o in live and not soft else [])
                if it.layers & low]

    def halo_of(items, grow):
        out = set()
        for it in items:
            k = (it.shape[1], tuple(it.shape[0]), grow)
            if k not in halo:
                halo[k] = R.cells_near(it.shape, grow, gr.nx, gr.ny)
            out.update(halo[k])
        return out

    def deny_of(net, width, price=None):
        base_deny = window_of(net, width)
        other = foes(net, price)
        if not other:
            return base_deny
        cells = halo_of(other, 0.5 + width / 2 + 0.01)
        out = [base_deny[0]]
        for d in base_deny[1:]:
            d = bytearray(d)
            for c in cells:
                d[c] = 1
            out.append(d)
        return out

    def window_of(net, width):
        base_deny = deny_for[net in L.GATE_NETS, net in L.DIGITAL_NETS, width]
        if net not in L.CONFINE:
            return base_deny
        if (net, width) not in confined:
            x0, y0, x1, y1 = L.CONFINE[net]
            inside = bytearray(gr.n)
            for c in R.cells_near(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), 0.001, gr.nx, gr.ny):
                inside[c] = 1
            confined[net, width] = [bytearray(0 if inside[c] and not (d and d[c]) else 1 for c in range(gr.n))
                                    for d in base_deny]
        return confined[net, width]

    def connect(net, price):
        """add copper to the net's present routing until it is one piece -> complete?"""
        nid = ids[net]
        made = list(live[net][0]) if net in live else []
        if net in live:
            gr.unstamp(live.pop(net)[1])
        want = 0.35 if net in L.POWER_NETS else 0.2
        done = False
        order = (want, 0.2, 0.15) if want != 0.2 else (0.2, 0.15)
        if net in L.WIDE_ONLY_WIDTH:
            order = (want,)
        shut = []                                     # via cells closed for this net only
        for c in halo_of(foes(net, price), 0.5 + VIA / 2 + 0.01):
            for l in R.LAYERS:
                g = gr.fixed[(('v', VIA), l)]
                shut.append((g, c, g[c]))
                g[c] = -1
        fewest, stuck = 1 << 30, 0
        for _ in range(60):
            groups = [g for g in GEN.groups_of(b, net, base[net] + made) if any(i.kind == 'pad' for i in g)]
            if len(groups) < 2:
                done = True
                break
            stuck = stuck + 1 if len(groups) >= fewest else 0         # paths that join nothing: give up early
            fewest = min(fewest, len(groups))
            if stuck >= 3:
                break
            src_group = min(groups, key=len)
            new = []
            for width in order:
                src = cells_of(src_group, width, nid)
                tgt = set()
                for g in groups:
                    if g is not src_group:
                        tgt.update(cells_of(g, width, nid))
                path = R.search(gr, nid, width, src, tgt, penalty=price,
                                deny=deny_of(net, width, price)) if src and tgt else None
                new = R.path_to_items(gr, path, width, net) if path else []
                if new:
                    break
            if not new:
                break
            made += new
        for g, c, old in reversed(shut):
            g[c] = old
        live[net] = (made, gr.stamp(made))
        return done

    def crossed(net, mine):
        """{other net: its items that violate clearance with `mine`}"""
        out = {}
        for other, (items, _) in live.items():
            if other == net:
                continue
            need = GEN.clearance_nets(net, other) - 0.002             # as the model check
            apart = net in L.W_NODES and other in L.DIGITAL_NETS
            hit = [o for o in items if any(
                a.layers & o.layers and M.overlap(M.bbox(a.shape, 0.2), M.bbox(o.shape)) and
                M.shape_dist(a.shape, o.shape) < need for a in mine) or apart and o.layers & low and any(
                a.layers & low and M.overlap(M.bbox(a.shape, 0.55), M.bbox(o.shape)) and
                M.shape_dist(a.shape, o.shape) < 0.5 for a in mine)]
            if hit:
                out[other] = hit
        return out

    def cut(net, hit):
        """remove only these items of a net; what is left stays and is reconnected later"""
        items, undo = live.pop(net)
        gr.unstamp(undo)
        gone = {id(o) for o in hit}
        rest = [o for o in items if id(o) not in gone]
        live[net] = (rest, gr.stamp(rest))

    def rip(net):
        if net in live:
            gr.unstamp(live.pop(net)[1])

    queue = [n for n in sorted(base) if n != 'GND' and not n.startswith(('~', 'unconnected')) and is_open(n)]
    print(f'finisher: {len(queue)} open: {", ".join(queue)}', flush=True)
    # first every open net once without disturbing anything, the sensitive ones first (shortest paths for them).
    # Without this pass the rip-up loop below keeps working on its victims and never reaches the end of the queue.
    queue.sort(key=lambda n: (L.FIRST.index(n) if n in L.FIRST else len(L.FIRST), len(base[n]), n))
    queue = [n for n in queue if not connect(n, None)]
    print(f'finisher: {len(queue)} open after the direct pass: {", ".join(queue)}', flush=True)
    if '--diag' in sys.argv:             # which open nets are blocked by copper that cannot be ripped up?
        for n in queue:
            ok = connect(n, 1.0)
            groups = GEN.groups_of(b, n, base[n] + live[n][0])
            left = [[f'{i.owner}.{i.num}' for i in g if i.kind == 'pad'] for g in groups]
            print('diag', n, 'reachable' if ok else 'BLOCKED', '' if ok else sorted((g for g in left if g), key=len)[:-1],
                  flush=True)
        raise SystemExit('diagnostic run, nothing written')
    negotiate(queue, live, gr, connect, crossed, rip, is_open)
    left = [n for n in sorted(base) if n != 'GND' and not n.startswith(('~', 'unconnected')) and is_open(n)]
    R.VIA_D, R.PITCH = old_via, old_pitch
    for items, _ in live.values():
        for it in items:
            if it.kind == 'via':
                if it.net not in keep_big or it.shape[0][0] not in keep_big[it.net]:
                    L.SMALL_VIAS.add(it.shape[0][0])
                b.add_via(it.net, *it.shape[0][0])
            else:
                b.add_track(it.net, next(iter(it.layers)), it.shape[1] * 2, it.shape[0][0], it.shape[0][1])
    print(f'finisher: {len(left)} open after: {", ".join(left)}', flush=True)
    return left

