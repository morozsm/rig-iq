"""Finisher for the nets the main router leaves open: queue-based rip-up and reroute.

The main router (pcb07_gen.autoroute) only keeps a change when it does not open more nets than before. This pass
starts from its result and lets one open net push others out of the way: route it across foreign router tracks at a
price, rip those up, queue them, and make the contested cells dearer each time. It stops by itself (no new best for
STALL steps, or MAX_STEPS), keeps the best state and returns the nets still open.
"""
import sys

import pcb07_gen as GEN
import pcb07_model as M
import pcb07_route as R
import pcblite_layout as L

STALL = 1500
MAX_STEPS = 6000
SPACE = 0.127           # JLC 4-layer minimum; the finisher may use it, the main router keeps 0.15
VIA, DRILL = 0.45, 0.2  # likewise the smaller via


def clearance(a, b):
    return 0.2 if a in L.RF_NETS or b in L.RF_NETS else SPACE


def grid_clearance(item, kind):
    if item.net in L.RF_NETS:
        return 0.45 if item.kind != 'pad' else 0.258
    return SPACE + 0.006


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
            deny_for[gate_net, False, width] = [None, below, deny3]
            quiet, closed3 = bytearray(below), bytearray(deny3)      # digital lines: neither L3 nor L4 in the box
            for c in R.cells_near(adc_box, width / 2 + 0.3, gr.nx, gr.ny):
                quiet[c] = closed3[c] = 1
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

    def deny_of(net, width):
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
        for _ in range(60):
            groups = [g for g in GEN.groups_of(b, net, base[net] + made) if any(i.kind == 'pad' for i in g)]
            if len(groups) < 2:
                done = True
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
                                deny=deny_of(net, width)) if src and tgt else None
                new = R.path_to_items(gr, path, width, net) if path else []
                if new:
                    break
            if not new:
                break
            made += new
        live[net] = (made, gr.stamp(made))
        return done

    def crossed(net, mine):
        """{other net: its items that violate clearance with `mine`}"""
        out = {}
        for other, (items, _) in live.items():
            if other == net:
                continue
            need = GEN.clearance_nets(net, other) - 1e-6
            hit = [o for o in items if any(
                a.layers & o.layers and M.overlap(M.bbox(a.shape, 0.2), M.bbox(o.shape)) and
                M.shape_dist(a.shape, o.shape) < need for a in mine)]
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
    best, best_state, since = len(queue), {n: v[0] for n, v in live.items()}, 0
    tries = {}
    for step in range(1, MAX_STEPS + 1):
        if not queue or since > STALL:
            break
        net = queue.pop(0)
        tries[net] = tries.get(net, 0) + 1
        since += 1
        if tries[net] % 7 == 0:
            rip(net)                    # start this net over now and then
        if not connect(net, None):
            # allowed to cross others at a price that rises with every attempt
            price = min(3.0 * 1.3 ** tries[net], 80.0)
            before = {id(o) for o in live[net][0]} if net in live else set()
            ok = connect(net, price)
            new = [o for o in live[net][0] if id(o) not in before]
            for v, hit in crossed(net, new).items():
                for a in hit:
                    for c in R.cells_near(a.shape, 0.15, gr.nx, gr.ny):
                        gr.hist[c] = min(gr.hist[c] + 0.25, 25.0)
                cut(v, hit)
                if v not in queue:
                    queue.append(v)             # at the back: at the front, two victims can starve all others
            if not ok:
                queue.append(net)
        if len(queue) < best:
            best, since = len(queue), 0
            best_state = {n: v[0] for n, v in live.items()}
        if step % 100 == 0:
            print(f'finisher step {step}: {len(queue)} queued, best {best}: {", ".join(queue)}', flush=True)
    if len(queue) > best:
        for n in list(live):
            rip(n)
        for n, items in best_state.items():
            live[n] = (items, gr.stamp(items))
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

