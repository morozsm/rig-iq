"""Generate the rig-iq Lite / Lite-Wide daughterboard layout (pure Python, no pcbnew).

    python3 kicad/tools/pcblite_gen.py [--no-route]

Placement, hand routes (RF, LO, I/Q), ground fan-out, autorouting of the rest, shield fence, board file and rules.
Zones are written unfilled: KiCad fills them and runs the real DRC (pcblite_kicad.sh). Once the board is edited by
hand in KiCad, stop using this script: it overwrites the board.
"""
import json
import math
import re
import sys
import time

import pcblite_model as LM
import pcblite_layout as L
import pcblite_finish
import pcblite_trim
import pcb07_model as M
import pcb07_gen as GEN
import pcb07_route as R


def add_comp(self, comp):
    """as LM.Board.add_comp, but a footprint on the bottom also carries its far-side pads to the top (the copper
    square behind the AD7380 thermal vias)"""
    LM_ADD(self, comp)
    if comp.side == 'B':
        for p in comp.fp.pads:
            if p.type == 'smd' and p.copper and M.F not in p.layers:
                for it in self.index.items:
                    if it.owner == comp.ref and it.num == p.num and it.shape == comp.pad_shape(p):
                        it.layers = frozenset([M.F])


LM_ADD = LM.Board.add_comp
LM.Board.add_comp = add_comp


def box_of(comp, margin=0.0):
    return comp.crtyd(margin)


def blocks(comp, side):
    """does this footprint occupy `side`?"""
    return comp.side == side or any(p.type in ('thru_hole', 'np_thru_hole') for p in comp.fp.pads
                                    if comp.ref in ('J1',) or comp.ref.startswith('H'))


def thru_boxes(comp):
    """the other side of a part with thermal vias: only the via field is occupied"""
    out = []
    for p in comp.fp.pads:
        if p.type == 'thru_hole' and comp.ref != 'J1':
            out.append(M.bbox(comp.pad_shape(p), 0.2))
    return out


def place_fixed(b):
    for ref, spec in L.FIXED.items():
        x, y, a = spec[:3]
        b.add_comp(LM.make_comp(ref, b.parts[ref], x, y, a, spec[3] if len(spec) > 3 else 'F'))
    for ref, (x, y) in L.HOLES.items():
        c = M.Comp(ref, 'MountingHole:MountingHole_2.7mm_M2.5', 'M2.5', x, y, 0)
        b.add_comp(c)
        b.keepouts.append([(x + L.HOLE_KEEP * math.cos(k * math.pi / 8), y + L.HOLE_KEEP * math.sin(k * math.pi / 8))
                           for k in range(16)])
    for i, (x, y) in enumerate(L.FIDUCIALS, 1):
        c = M.Comp(f'FID{i}', 'Fiducial:Fiducial_1mm_Mask2mm', 'fiducial', x, y, 0)
        b.comps[c.ref] = c
        b.index.add(M.Item(c.pad_shape(c.fp.pads[0]), c.fp.pads[0].layers, f'~FID{i}', 'pad', c.ref, '1'))
        b.keepouts.append([(x - 1.0, y - 1.0), (x + 1.0, y - 1.0), (x + 1.0, y + 1.0), (x - 1.0, y + 1.0)])
    for i, (x, y) in enumerate(L.FIDUCIALS_B, len(L.FIDUCIALS) + 1):
        c = LM.BComp(f'FID{i}', 'Fiducial:Fiducial_1mm_Mask2mm', 'fiducial', x, y, 0)
        b.comps[c.ref] = c
        b.index.add(M.Item(c.pad_shape(c.fp.pads[0]), frozenset([M.B]), f'~FID{i}', 'pad', c.ref, '1'))
        b.keepouts.append([(x - 1.0, y - 1.0), (x + 1.0, y - 1.0), (x + 1.0, y + 1.0), (x - 1.0, y + 1.0)])


def all_routes(b):
    return L.routes(b.pos)


def points(b, pts, net):
    out = []
    for p in pts:
        if isinstance(p[0], str):
            ref, num = p
            if b.net_of(ref, num) != net:
                raise SystemExit(f'route {net}: pad {ref}.{num} is on {b.net_of(ref, num)}')
            out.append(b.pos(ref, num))
        else:
            out.append(p)
    return out


def fence_segments():
    return list(zip(L.FENCE, L.FENCE[1:] + L.FENCE[:1]))


def place_auto(b):
    corridors, below = [], []
    for net, layer, width, pts in L.routes(lambda r, p: b.pos(r, p) if r in b.comps else (-9.0, -9.0)):
        if layer == 'I':
            continue
        if any(isinstance(p[0], str) and p[0] not in b.comps for p in pts):
            continue
        xy = points(b, pts, net)
        (corridors if layer == 'F' else below).extend(([a, c], width / 2 + 0.2) for a, c in zip(xy, xy[1:]) if math.dist(a, c) > 1e-4)
    fence = [([a, c], L.FENCE_W / 2 + 0.05) for a, c in fence_segments()]
    vias = [([(x, y)], 0.4) for _, x, y in L.SIGNAL_VIAS]
    vias += [([(x, b.pos(ref, pad)[1])], 0.4) for _, x, ref, pad in L.PAD_VIAS]
    vias += [([(x, y)], 1.0) for x, y in L.HOP_VIAS]
    boxes = {'F': [], 'B': []}
    for comp in b.comps.values():
        for side in 'FB':
            if blocks(comp, side):
                boxes[side].append(box_of(comp))
            else:
                boxes[side] += thru_boxes(comp)
    for x, y in L.HOLES.values():
        for side in 'FB':
            boxes[side].append((x - L.HOLE_KEEP, y - L.HOLE_KEEP, x + L.HOLE_KEEP, y + L.HOLE_KEEP))
    escape = {'F': [], 'B': []}
    for ref, grow in L.ESCAPE.items():
        c = b.comps[ref]
        x0, y0, x1, y1 = c.crtyd()
        for side in 'FB':                              # the escape vias go through the board
            escape[side].append((x0 - grow, y0 - grow, x1 + grow, y1 + grow))
    failed = []
    for anchor, refs, side in L.AUTO:
        for ref in refs:
            p = b.parts[ref]
            probe = LM.make_comp(ref, p, 0, 0, 0, side)
            local = {a: LM.make_comp(ref, p, 0, 0, a, side).crtyd(0.02) for a in (0, 90, 180, 270)}
            tight = ref in L.TIGHT
            wanted = []
            for pad in probe.fp.pads:
                net = b.net_of(ref, pad.num)
                if net and net != 'GND':
                    others = [it.shape[0][0] for it in b.items() if it.net == net and it.kind == 'pad']
                    if others:
                        wanted.append((pad, others))
            best, first, step = None, None, 0.25
            for ring in range(0, 80):
                if first is not None and ring > first + 6:
                    break
                for i in range(-ring, ring + 1):
                    for j in range(-ring, ring + 1):
                        if max(abs(i), abs(j)) != ring:
                            continue
                        x = round(anchor[0] + i * step, 3)
                        y = round(anchor[1] + j * step, 3)
                        for a, lb in local.items():
                            bb = (lb[0] + x, lb[1] + y, lb[2] + x, lb[3] + y)
                            if bb[0] < 0.35 or bb[1] < 0.35 or bb[2] > b.W - 0.35 or bb[3] > b.H - 0.35:
                                continue
                            if any(M.overlap(bb, o) for o in boxes[side]):
                                continue
                            if not tight:                    # leave routing channels between parts
                                gap = L.GAP_B if side == 'B' else L.GAP
                                wide = (bb[0] - gap, bb[1] - gap, bb[2] + gap, bb[3] + gap)
                                if any(M.overlap(wide, o) for o in boxes[side]):
                                    continue
                            if any(M.overlap(bb, o) for o in escape[side]):
                                continue
                            if side == 'F' and M.overlap(bb, L.NO_AUTO):
                                continue
                            rect = ([(bb[0] + 0.15, bb[1] + 0.15), (bb[2] - 0.15, bb[1] + 0.15),
                                     (bb[2] - 0.15, bb[3] - 0.15), (bb[0] + 0.15, bb[3] - 0.15)], 0.0)
                            if side == 'F' and any(M.shape_dist(rect, k) < 0 for k in corridors + fence):
                                continue
                            if any(M.shape_dist(rect, k) < 0 for k in vias + (below if side == 'B' else [])):
                                continue
                            first = ring if first is None else first
                            cost = ring * step * 0.8
                            comp = LM.make_comp(ref, p, x, y, a, side)
                            for pad, others in wanted:
                                px, py = comp.at(pad.x, pad.y)
                                cost += min(math.hypot(px - ox, py - oy) for ox, oy in others)
                            if best is None or cost < best[0]:
                                best = (cost, x, y, a)
            if best is None:
                failed.append(f'{ref} near {anchor} {side}')
                continue
            comp = LM.make_comp(ref, p, best[1], best[2], best[3], side)
            b.add_comp(comp)
            boxes[side].append(box_of(comp))
    missing = sorted(set(b.parts) - set(b.comps))
    if failed or missing:
        preview(b)
        raise SystemExit(f'no room: {failed}; unplaced: {missing}')


def preview(b):
    import pcb07_render as P
    P.render(b, LM.OUT / 'preview-top.png', [M.F], scale=20)
    shown = {r: c for r, c in b.comps.items() if c.side == 'B'}
    cv = P.Canvas(b.W + 2, b.H + 2, 20, origin=(-1, -1))
    cv.rect((0, 0, b.W, b.H), (230, 230, 120), 0.2)
    for it in b.items():
        if M.B in it.layers:
            cv.shape(it.shape, (232, 190, 90) if it.kind == 'pad' else (70, 110, 220), 0.9)
    for r, c in shown.items():
        bb = c.crtyd()
        cv.rect(bb, (120, 120, 140), 0.05)
        cv.text(r, (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, 0.6, (255, 255, 255))
    cv.save(LM.OUT / 'preview-bottom.png')


def hand_route(b):
    layer_of = {'F': M.F, 'B': M.B, 'I': M.I2}
    for net, layer, width, pts in all_routes(b):
        xy = points(b, pts, net)
        for a, c in zip(xy, xy[1:]):
            if math.dist(a, c) > 1e-4:
                b.add_track(net, layer_of[layer], width, a, c)
                if net in L.KEEP_NETS:
                    b.rf_lines.append((a, c, width, layer_of[layer]))
    for net, x, y in L.SIGNAL_VIAS:
        b.add_via(net, x, y)
    for net, x, ref, pad in L.PAD_VIAS:
        b.add_via(net, x, b.pos(ref, pad)[1])


def hand_check(b):
    """clearance of the hand-routed copper before anything automatic is added"""
    bad = []
    items = b.items()
    for it in items:
        if it.kind == 'pad':
            continue
        for o in b.index.near(M.bbox(it.shape, 0.3)):
            if o is it or o.net == it.net or not (it.layers & o.layers):
                continue
            need = 0.2 if it.net in L.RF_NETS or o.net in L.RF_NETS else 0.127
            d = M.shape_dist(it.shape, o.shape)
            if d < need - 0.002:
                where = f'{o.owner}.{o.num}' if o.owner else f'{o.kind} {o.shape[0]}'
                bad.append(f'{d:.3f} {it.net} {it.kind} {it.shape[0]} <> {o.net} {where}')
    for it in items:
        if it.kind != 'pad':
            for (hx, hy), r in b.holes:
                if M.shape_dist(it.shape, ([(hx, hy)], L.HOLE_KEEP - 0.3)) < 0:
                    bad.append(f'{it.net} runs under a mounting screw at ({hx}, {hy})')
    return sorted(set(bad))


def hop_ground_vias(b):
    for x, y in L.HOP_VIAS:
        for d, a in ((d, a) for d in (0.8, 0.9, 1.0, 1.1, 1.3, 1.5) for a in range(0, 360, 10)):
            vx = round(x + d * math.cos(math.radians(a)), 3)
            vy = round(y + d * math.sin(math.radians(a)), 3)
            if b.via_free('GND', vx, vy):
                b.add_via('GND', vx, vy)
                break
        else:
            for it in b.index.near((x - 1.6, y - 1.6, x + 1.6, y + 1.6)):
                if it.net != 'GND':
                    print('   near', it.net, it.kind, it.owner, it.num, M.bbox(it.shape))
            preview(b)
            raise SystemExit(f'no room for a ground via beside ({x}, {y})')


def qfn_escape(b):
    """dog-bone vias outside the 0.5 mm pitch ADC packages for every routed signal pin: a straight stub out of the
    pad, then (if needed) a 45 degree jog to a free via position"""
    count, missed = 0, []
    for ref in ('U5', 'U6'):
        u = b.comps[ref]
        layer = M.B if u.side == 'B' else M.F
        for pad in sorted((p for p in u.fp.pads if p.type == 'smd'), key=lambda p: (int(p.num) % 2 if p.num else 0)):
            net = b.net_of(ref, pad.num) if pad.num else ''
            if not net or net == 'GND' or net.startswith(('unconnected', 'AIN')):
                continue
            if sum(1 for it in b.items() if it.net == net and it.kind == 'pad') < 2 or (ref, pad.num) in L.ESCAPE_SKIP:
                continue
            x, y = u.pos(pad.num)
            dx, dy = x - u.x, y - u.y
            out = (math.copysign(1, dx), 0.0) if abs(dx) > abs(dy) else (0.0, math.copysign(1, dy))
            across = (-out[1], out[0])
            first = (0.85, 1.45) if int(pad.num) % 2 else (1.45, 0.85)
            cands = [(d, 0.0) for d in first + (1.1, 1.6, 1.85, 2.1, 2.4)]
            cands += [(d, lat) for d in (1.2, 1.5, 1.8, 2.2, 2.6) for lat in (0.25, -0.25, 0.5, -0.5, 0.75, -0.75)]
            for d, lat in cands:
                end = (round(x + out[0] * d + across[0] * lat, 3), round(y + out[1] * d + across[1] * lat, 3))
                knee_d = d - abs(lat)
                knee = (round(x + out[0] * knee_d, 3), round(y + out[1] * knee_d, 3))
                path = [(round(x, 3), round(y, 3)), knee, end] if lat else [(round(x, 3), round(y, 3)), end]
                if any(math.hypot(end[0] - ox, end[1] - oy) < 0.55 for _, ox, oy in b.vias) or \
                        b.near_rf(end[0], end[1], L.RF_KEEP + 0.225):
                    continue
                if not b.free(([end], 0.225), M.ALL, net, smd_gap=0.1):
                    continue
                if not all(b.free(([p, q], 0.1), frozenset([layer]), net) for p, q in zip(path, path[1:])):
                    continue
                L.SMALL_VIAS.add(end)
                for p, q in zip(path, path[1:]):
                    b.add_track(net, layer, 0.2, p, q)
                b.add_via(net, *end)
                count += 1
                break
            else:
                missed.append(f'{ref}.{pad.num} {net}')
    print(f'ADC escape: {count} dog-bone vias, none for: {", ".join(missed)}')


def fanout(b):
    pads = [it for it in list(b.items()) if it.kind == 'pad' and it.net == 'GND' and len(it.layers) == 1]
    # exposed pads already carry thermal vias
    pads = [it for it in pads if not (it.owner == 'U5' and it.num == '49') and not (it.owner == 'U6' and it.num == '17')]
    # ground pins of the two ADCs go straight inward to the exposed pad
    for ref, ep in (('U5', '49'), ('U6', '17')):
        u = b.comps[ref]
        half = next(it for it in b.items() if it.owner == ref and it.num == ep and len(it.layers) == 1)
        x0, y0, x1, y1 = M.bbox(half.shape)
        for it in [i for i in pads if i.owner == ref]:
            c = u.pos(it.num)
            end = (round(min(max(c[0], x0 + 0.2), x1 - 0.2), 3), round(min(max(c[1], y0 + 0.2), y1 - 0.2), 3))
            if abs(c[0] - u.x) > abs(c[1] - u.y):
                end = (end[0], round(c[1], 3))
            else:
                end = (round(c[0], 3), end[1])
            layer = next(iter(it.layers))
            start = (round(c[0], 3), round(c[1], 3))
            if x0 < end[0] < x1 and y0 < end[1] < y1 and b.free(([start, end], 0.1), it.layers, 'GND'):
                b.add_track('GND', layer, 0.2, start, end)
                pads.remove(it)
    first = ('U2', 'U1', 'U15', 'U10', 'U8', 'U9', 'U12', 'U13', 'D301', 'J2')
    shunt = {r for r in b.parts if r.startswith('C4')}
    pads.sort(key=lambda it: (it.owner not in first, it.owner not in shunt, not it.owner.startswith('U')))
    left = []
    for it in pads:
        n, w = (1, 0.3)
        if it.owner in shunt or it.owner in ('J2', 'D301', 'R301', 'R304', 'L201', 'C207', 'C208', 'C209', 'C210',
                                             'C218'):
            n, w = 2, 0.4
        bb = M.bbox(it.shape)
        w = min(w, max(0.2, min(bb[2] - bb[0], bb[3] - bb[1])))
        if not GEN.plane_vias(b, it, n, w):
            left.append(it)
    return left


def fences(b):
    """via rows: both sides of the shield strip and along the RF lines"""
    for p0, p1 in fence_segments():
        d = math.dist(p0, p1)
        ux, uy = (p1[0] - p0[0]) / d, (p1[1] - p0[1]) / d
        for side in (1, -1):
            off = (L.FENCE_W / 2 + 0.4) * side
            GEN.via_row(b, 'GND', (p0[0] - uy * off, p0[1] + ux * off), (p1[0] - uy * off, p1[1] + ux * off), 2.0, 0.4)
    for net, layer, width, p0, p1 in list(b.tracks):
        if net not in L.RF_NETS or layer != M.F or math.dist(p0, p1) < 3.0:
            continue
        d = math.dist(p0, p1)
        ux, uy = (p1[0] - p0[0]) / d, (p1[1] - p0[1]) / d
        for side in (1, -1):
            off = (width / 2 + 0.4 + R.VIA_D / 2) * side
            GEN.via_row(b, 'GND', (p0[0] - uy * off, p0[1] + ux * off), (p1[0] - uy * off, p1[1] + ux * off), 2.2, 0.4)


def in_keep(shape, layers, net):
    """is this copper inside one of the keep-outs of the review fixes?"""
    if M.B in layers and M.shape_dist(shape, ([L.HOLES['H3']], L.H3_KEEP_B)) < 0:
        return True
    x0, y0, x1, y1 = L.ADC_IN_BOX
    box = ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0)
    if len(layers) == 1 and net in L.DIGITAL_NETS and (M.I2 in layers or M.B in layers):
        return M.shape_dist(shape, box) < 0
    return False


def save_base(b, ground):
    """freeze the routing just made: the next run starts from it and has nothing left to reconnect"""
    tracks = [t for t in b.tracks if t[0] != 'GND'] + ground[0]
    vias = [v for v in b.vias if v[0] != 'GND'] + ground[1]
    small = sorted((x, y) for _, x, y in vias if (x, y) in L.SMALL_VIAS)
    (LM.OUT / 'route-cache.json').write_text(json.dumps(
        {'fresh': True, 'tracks': tracks, 'vias': vias, 'small': small}, separators=(',', ':')))


def base_route(b):
    """The frozen routing (output/route-cache.json), minus every item that collides with a pad, hand route, fan-out
    via or keep-out, and, for a base from before the review fixes, minus the nets in L.REROUTE. The finisher
    reconnects what is missing. -> the base's own ground copper, to be frozen again"""
    old = json.loads((LM.OUT / 'route-cache.json').read_text())
    L.SMALL_VIAS.update(tuple(v) for v in old.get('small', []))
    present = {('t', n, (l, w, p0, p1)) for n, l, w, p0, p1 in b.tracks} | {('v', n, (x, y)) for n, x, y in b.vias}
    ground = ([], [])                                    # the ground copper actually taken
    items = [('t', net, (layer, width, tuple(p0), tuple(p1))) for net, layer, width, p0, p1 in old['tracks']]
    items += [('v', net, (x, y)) for net, x, y in old['vias']]
    items.sort(key=lambda it: it[1] == 'GND')           # signals first: old ground stubs give way, not they
    taken = dropped = 0
    for kind, net, data in items:
        if net in L.REROUTE and not old.get('fresh'):    # a base made for the present placement is kept whole
            continue
        if (kind, net, data) in present:
            continue
        if kind == 't':
            layer, width, p0, p1 = data
            shape, layers = ([p0, p1], width / 2), frozenset([layer])
        else:
            shape, layers = ([data], 0.225 if data in L.SMALL_VIAS else R.VIA_D / 2), M.ALL
        # a frozen result of an earlier run passed all checks: only a real clearance violation drops an item of it
        strict = not old.get('fresh')
        bad = in_keep(shape, layers, net)
        for it in b.index.near(M.bbox(shape, 0.5)):
            if bad or not (it.layers & layers):
                continue
            d = M.shape_dist(shape, it.shape)
            if it.net != net:
                bad = d < pcblite_finish.clearance(net, it.net) - 0.002
            elif strict and kind == 'v' and it.kind == 'pad':
                bad = d < 0.05                      # no via in or against a pad
            elif strict and kind == 'v' and it.kind == 'via':
                bad = 0.001 < math.dist(data, it.shape[0][0]) < 0.55
        if strict:
            bad = bad or any(M.shape_dist(shape, ([h], r)) < 0.25 for h, r in b.holes)
            if kind == 'v' or M.F in layers:
                bad = bad or any(M.shape_dist(shape, (k, 0.0)) < 0.05 for k in b.keepouts)
            if M.B in layers and kind == 't':
                bad = bad or any(M.shape_dist(shape, ([p], 1.1)) < 0 for p in L.FIDUCIALS_B)
        if bad:
            dropped += 1
            continue
        taken += 1
        if net == 'GND':
            ground[0 if kind == 't' else 1].append((net, *data))
        if kind == 't':
            b.add_track(net, layer, width, p0, p1)
        else:
            b.add_via(net, *data)
    print(f'base route: {taken} items taken, {dropped} dropped as colliding')
    return ground


def ground_via_near(b, x, y, dmin, dmax):
    for k in range(int((dmax - dmin) / 0.1) + 1):
        d = dmin + 0.1 * k
        for a in range(0, 360, 10):
            vx = round(x + d * math.cos(math.radians(a)), 3)
            vy = round(y + d * math.sin(math.radians(a)), 3)
            if b.via_free('GND', vx, vy, smd_gap=0.1) and not any(M.inside(vx, vy, k_) for k_ in b.keepouts) \
                    and not in_keep(([(vx, vy)], R.VIA_D / 2), M.ALL, 'GND'):
                b.add_via('GND', vx, vy)
                return True
    return False


def return_vias(b, reach=1.5):
    """N3: a ground via beside every via of a digital line, and N4: beside every filter inductor"""
    ground = lambda x, y, r: any(n == 'GND' and math.hypot(x - vx, y - vy) < r for n, vx, vy in b.vias)
    added, bare = 0, []
    for net, x, y in list(b.vias):
        if net in L.DIGITAL_NETS and not ground(x, y, reach):
            if ground_via_near(b, x, y, 0.65, reach):
                added += 1
            else:
                bare.append(f'{net} ({x}, {y})')
    print(f'return vias at digital vias: {added} added, no room at: {", ".join(bare) or "none"}')
    added, bare = 0, []
    for ref in sorted(r for r in b.comps if re.fullmatch(r'L4\d\d', r)):
        c = b.comps[ref]
        if not ground(c.x, c.y, 2.0):
            if ground_via_near(b, c.x, c.y, 1.0, 2.2):
                added += 1
            else:
                bare.append(ref)
    print(f'ground vias at LPF inductors: {added} added, none within reach of: {", ".join(bare) or "none"}')


def stitching(b, pitch=2.2):
    y = 1.0
    while y < b.H - 0.8:
        x = 1.0
        while x < b.W - 0.8:
            if b.via_free('GND', round(x, 3), round(y, 3), extra=0.7, smd_gap=0.3) and \
                    b.free(([(x, y)], R.VIA_D / 2 + 0.2), M.ALL, 'GND') and \
                    not any(M.inside(x, y, k) for k in b.keepouts):
                b.add_via('GND', round(x, 3), round(y, 3))
            x += pitch
        y += pitch


def shield(b):
    """solder pads of the shield can: the fence centre line cut wherever other copper is closer than 0.4 mm.
    -> list of (x, y, length, horizontal), fraction of the perimeter covered"""
    pads, total, covered = [], 0.0, 0.0
    step = 0.1
    others = [it for it in b.items() if it.net != 'GND' and M.F in it.layers]
    parts = [it for it in b.items() if it.kind == 'pad' and M.F in it.layers]
    for p0, p1 in fence_segments():
        d = math.dist(p0, p1)
        total += d
        horizontal = abs(p1[1] - p0[1]) < 1e-6
        ux, uy = (p1[0] - p0[0]) / d, (p1[1] - p0[1]) / d
        run = None
        n = int(d / step)
        for k in range(n + 2):
            t = min(k * step, d)
            x, y = p0[0] + ux * t, p0[1] + uy * t
            spot = ([(x, y)], L.FENCE_W / 2)
            ok = k <= n and not any(M.shape_dist(spot, it.shape) < 0.4 for it in others) \
                and not any(math.hypot(x - hx, y - hy) < 2.6 + L.FENCE_W / 2 for hx, hy in L.HOLES.values()) \
                and not any(M.shape_dist(spot, it.shape) < 0.25 for it in parts) \
                and L.FENCE_W / 2 + 0.05 < x < b.W - L.FENCE_W / 2 - 0.05 \
                and L.FENCE_W / 2 + 0.05 < y < b.H - L.FENCE_W / 2 - 0.05
            if ok:
                run = [t, t] if run is None else [run[0], t]
            elif run is not None:
                length = run[1] - run[0]
                if length >= 1.0:
                    mid = (run[0] + run[1]) / 2
                    pads.append((round(p0[0] + ux * mid, 3), round(p0[1] + uy * mid, 3), round(length, 3),
                                 horizontal))
                    covered += length
                run = None
    for x, y, length, horizontal in pads:
        w, h = (length, L.FENCE_W) if horizontal else (L.FENCE_W, length)
        b.index.add(M.Item(([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2),
                             (x - w / 2, y + h / 2)], 0.0), [M.F], 'GND', 'pad', 'SH1', '1'))
    return pads, covered / total


def shield_vias(b, pads, pitch=1.4):
    """ground vias along both sides of every shield pad (the can's return, and no top-pour island without one)"""
    count, bare = 0, []
    off = L.FENCE_W / 2 + R.VIA_D / 2 + 0.1
    for x, y, length, horizontal in pads:
        here = 0
        for side in (off, -off):
            t, last = -length / 2 + 0.3, -9.0
            while t <= length / 2 - 0.3:
                vx, vy = (x + t, y + side) if horizontal else (x + side, y + t)
                vx, vy = round(vx, 3), round(vy, 3)
                if t - last >= pitch and b.via_free('GND', vx, vy, smd_gap=0.08) and \
                        b.free(([(vx, vy)], R.VIA_D / 2), M.ALL, 'GND') and \
                        not any(M.inside(vx, vy, k) for k in b.keepouts):
                    b.add_via('GND', vx, vy)
                    last = t
                    here += 1
                t += 0.1
        count += here
        if not here:
            bare.append((x, y))
    print(f'shield: {count} ground vias beside the pads, pads without one: {bare}')


def check(b):
    clear, court, unconnected = [], [], []
    seen = set()
    for it in b.items():
        for o in b.index.near(M.bbox(it.shape, 0.5)):
            if o is it or o.net == it.net or not (it.layers & o.layers) or (it.owner and it.owner == o.owner):
                continue
            k = (min(id(it), id(o)), max(id(it), id(o)))
            if k in seen:
                continue
            seen.add(k)
            need = GEN.clearance_nets(it.net, o.net)
            if it.kind == 'pad' and o.kind == 'pad':
                need = 0.127
            d = M.shape_dist(it.shape, o.shape)
            if d < need - 0.002:
                def name(x):
                    where = f'{x.owner}.{x.num}' if x.owner else '(%.2f,%.2f)' % x.shape[0][0]
                    return f'{x.kind} {x.net} {where}'
                clear.append(f'{d:.3f} < {need}: {name(it)} / {name(o)}')
    refs = [r for r in b.comps if not r.startswith('FID')]
    for i, a in enumerate(refs):
        for c in refs[i + 1:]:
            ca, cc = b.comps[a], b.comps[c]
            if any(blocks(ca, s) and blocks(cc, s) for s in 'FB') and M.overlap(box_of(ca), box_of(cc)):
                court.append(f'{a} / {c}')
    for net in sorted({it.net for it in b.items() if not it.net.startswith(('~', 'unconnected'))}):
        mine = [it for it in b.items() if it.net == net]
        named = [{(i.owner, i.num) for i in g if i.kind == 'pad'} for g in GEN.groups_of(b, net, mine)]
        merged = []
        for s in named:
            if not s:
                continue
            hit = [m for m in merged if m & s]
            for m in hit:
                s |= m
                merged.remove(m)
            merged.append(s)
        if len(merged) > 1:
            rest = sorted(merged, key=len)[:-1]
            unconnected.append(f'{net}: ' + '; '.join(','.join(f'{r}.{n}' for r, n in sorted(s)) for s in rest))
    return clear, court, unconnected


def replay(b, old):
    """draft C on: output/route-cache.json holds all copper of the board (pcblite_wide.py). Nothing is routed."""
    index = M.Index()
    for it in b.items():
        if it.kind == 'pad':
            index.add(it)
    b.index = index
    b.tracks, b.vias = [], []
    L.SMALL_VIAS.clear()
    L.SMALL_VIAS.update(tuple(v) for v in old['small'])
    for net, layer, width, p0, p1 in old['tracks']:
        b.add_track(net, layer, width, tuple(p0), tuple(p1))
    for net, x, y in old['vias']:
        b.add_via(net, x, y)
    b.failures = []
    GEN.clearance_nets = pcblite_finish.clearance              # the rules this copper was routed to
    b.shield_pads, b.shield_cover = shield(b)
    print(f'replayed {len(b.tracks)} track segments, {len(b.vias)} vias; shield strip {len(b.shield_pads)} pads, '
          f'{100 * b.shield_cover:.0f} % of the perimeter')
    return b


def build(route=True):
    b = LM.Board()
    t = time.time()
    place_fixed(b)
    place_auto(b)
    print(f'placed {len(b.comps)} footprints in {time.time() - t:.0f} s', flush=True)
    hand_route(b)
    bad = hand_check(b)
    for line in bad:
        print('  hand route:', line)
    preview(b)
    (LM.OUT / 'hand-check.txt').write_text('\n'.join(bad) + '\n')
    old = json.loads((LM.OUT / 'route-cache.json').read_text())
    if route and old.get('final'):
        return replay(b, old)
    hop_ground_vias(b)
    qfn_escape(b)
    left = fanout(b)
    print(f'fan-out: {len(b.vias)} vias, {len(left)} pads left: ' + ', '.join(f'{i.owner}.{i.num}' for i in left))
    fences(b)
    print(f'after fences: {len(b.vias)} vias', flush=True)
    b.failures = []
    if route:
        n_tracks, n_vias = len(b.tracks), len(b.vias)
        ground = base_route(b)
        b.failures = pcblite_finish.finish(b, n_tracks, n_vias)
        pcblite_trim.trim(b, n_tracks, n_vias, keep=L.RF_NETS | {'VREF_Q', '3V3_QSD'})
        save_base(b, ground)
        return_vias(b)
        stitching(b)
        print(f'after stitching: {len(b.vias)} vias, {len(b.tracks)} track segments')
    b.shield_pads, b.shield_cover = shield(b)
    shield_vias(b, b.shield_pads)
    print(f'shield strip: {len(b.shield_pads)} pads, {100 * b.shield_cover:.0f} % of the perimeter')
    return b


def main():
    import pcblite_out as O
    b = build('--no-route' not in sys.argv)
    clear, court, unconnected = check(b)
    O.write_all(b, clear, court, unconnected)
    print(f'clearance: {len(clear)}  courtyard overlaps: {len(court)}  unconnected nets: {len(unconnected)}'
          f'  router failures: {len(b.failures)}')
    for line in court[:60] + clear[:20] + unconnected[:20]:
        print(' ', line)


if __name__ == '__main__':
    main()
