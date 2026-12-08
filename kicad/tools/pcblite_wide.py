"""Draft C: route the re-placed Lite-Wide section (M3) and freeze the whole board's copper.

    python3 kicad/tools/pcblite_wide.py [--resume] [--no-write]

Input: output/wide-base.json = draft B's copper without what only served the parts that moved. Everything critical
(RF, LO, QSD nodes, VREF_Q, 3V3_QSD, op-amp legs, ground) is taken as it stands and never ripped; other draft B
copper may be pushed aside by the finisher. Only ground vias below y = 23.9 mm are added: the top of the board
(RF, filter bank, mixer) keeps exactly draft B's copper. Output: output/route-cache.json, which pcblite_gen.py
replays without any routing.

This is the record of how the section was routed, not a build step. The frozen copper in route-cache.json was
touched up afterwards (draft B copper restored on protected nets, a few links by hand; LAYOUT-REPORT section 15),
so running it again does not reproduce the committed board exactly and overwrites it.
"""
import json
import math
import sys

import pcblite_model as LM
import pcblite_layout as L
import pcblite_gen as GG
import pcblite_finish
import pcblite_trim
import pcb07_model as M
import pcb07_gen as GEN
import pcb07_route as R

TOP = 23.9
MARGIN = 5.0
CRIT = L.RF_NETS | L.LO_NETS | {'P0', 'P1', 'P2', 'P3', 'VREF_Q', '3V3_QSD', 'LEG_P0', 'LEG_P1', 'LEG_P2', 'LEG_P3',
                                'AIN1P', 'AIN1N', 'AIN2P', 'AIN2N'}
# the other clock lines of the LO (Si5351 outputs and crystal, direct-mode mux inputs): Lite copper, as it was
CRIT |= {'LO_I1', 'LO_I2', 'SI_CLK1', 'SI_CLK2', 'SI_XA', 'SI_XB', 'NQ2'}


def shape_of(kind, data):
    if kind == 't':
        layer, width, p0, p1 = data
        return ([p0, p1], width / 2), frozenset([layer])
    x, y, size = data
    return ([(x, y)], size / 2), M.ALL


def collides(b, kind, net, data):
    shape, layers = shape_of(kind, data)
    for it in b.index.near(M.bbox(shape, 0.5)):
        if it.net != net and it.layers & layers and \
                M.shape_dist(shape, it.shape) < pcblite_finish.clearance(net, it.net) - 0.002:
            return it
        if kind == 'v' and it.net == net and it.kind == 'pad' and it.owner in L.WIDE_PLACED and \
                M.shape_dist(shape, it.shape) < 0.05:
            return it
    return None


def in_m3_keep(b, kind, net, data):
    """L3 under the AD7380 inputs carries ground only; digital lines stay 0.5 mm off the filter nodes on L3 / L4"""
    shape, layers = shape_of(kind, data)
    if GG.in_keep(shape, layers, net):
        return True
    x0, y0, x1, y1 = L.ADC_IN_BOX
    if net != 'GND' and layers == frozenset([M.I2]) and \
            M.shape_dist(shape, ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0)) < 0:
        return True
    if net in L.DIGITAL_NETS and (layers & {M.B, M.I2}):
        for it in b.index.near(M.bbox(shape, 1.0)):
            if it.net in L.W_NODES and it.layers & {M.B, M.I2} and M.shape_dist(shape, it.shape) < 0.5:
                return True
    return False


def add(b, kind, net, data):
    if kind == 't':
        b.add_track(net, *data)
    else:
        x, y, size = data
        if size < 0.48:
            L.SMALL_VIAS.add((x, y))
        b.add_via(net, x, y)


def build():
    b = LM.Board()
    GG.place_fixed(b)
    GG.place_auto(b)
    GG.hand_route(b)
    bad = GG.hand_check(b)
    for line in bad:
        print('  hand route:', line)
    GG.preview(b)
    for net in L.W_NODES:                     # each filter node stays in its own neighbourhood
        pts = [M.bbox(it.shape) for it in b.items() if it.kind == 'pad' and it.net == net]
        L.CONFINE[net] = (min(p[0] for p in pts) - MARGIN, min(p[1] for p in pts) - MARGIN,
                          max(p[2] for p in pts) + MARGIN, max(p[3] for p in pts) + MARGIN)
    base = json.loads((LM.OUT / 'wide-base.json').read_text())
    items = [('t', n, (l, w, tuple(p0), tuple(p1))) for n, l, w, p0, p1 in base['tracks']]
    items += [('v', n, (x, y, s)) for n, x, y, s in base['vias']]
    have = {(n, l, p0, p1) for n, l, w, p0, p1 in b.tracks} | {(n, x, y) for n, x, y in b.vias}
    present = lambda k, n, d: ((n, d[0], d[2], d[3]) if k == 't' else (n, d[0], d[1])) in have
    items = [it for it in items if not present(*it)]
    # 1. what may not move
    lost = {}
    for kind, net, data in items:
        if net not in CRIT and net != 'GND':
            continue
        hit = collides(b, kind, net, data)
        if hit:
            lost.setdefault((net, hit.owner or hit.net), []).append(data)
            continue
        add(b, kind, net, data)
    for (net, what), got in sorted(lost.items(), key=str):
        print(f'base: {len(got)} item(s) of {net} dropped against {what}: {got[0]}')
        if net != 'GND':
            raise SystemExit('a critical net would change')
    # 2. ground of the moved pads
    grounded = lambda it: any(o.net == 'GND' and o.kind != 'pad' and o.layers & it.layers and
                              M.shape_dist(o.shape, it.shape) <= 0 for o in b.index.near(M.bbox(it.shape, 0.1)))
    pads = [it for it in list(b.items()) if it.kind == 'pad' and it.net == 'GND' and len(it.layers) == 1
            and M.B in it.layers and it.owner in L.WIDE_PLACED]
    pads.sort(key=lambda it: it.owner not in ('C844', 'C845', 'C803', 'C813', 'C823', 'C833'))

    def fan(todo):
        left = []
        for it in todo:
            if not grounded(it):
                bb = M.bbox(it.shape)
                if not GEN.plane_vias(b, it, 1, min(0.3, max(0.2, min(bb[2] - bb[0], bb[3] - bb[1]))), max_r=3.5):
                    left.append(it)
        return left

    # first with the rest of draft B in the way (a via there would cut Lite copper), then without it for the rest
    saved = (list(b.tracks), list(b.vias), b.index)
    index = M.Index()
    for it in b.items():
        index.add(it)
    b.index = index
    for kind, net, data in items:
        if net not in CRIT and net != 'GND' and not collides(b, kind, net, data) and not in_m3_keep(b, kind, net, data):
            add(b, kind, net, data)
    mark = len(b.tracks), len(b.vias)
    left = fan(pads)
    new_t, new_v = b.tracks[mark[0]:], b.vias[mark[1]:]
    b.tracks, b.vias, b.index = saved
    for t in new_t:
        b.add_track(*t)
    for v in new_v:
        b.add_via(*v)
    if left:
        print('ground vias that need room made:', ', '.join(f'{i.owner}.{i.num}' for i in left))
    print('ground fan-out of the moved pads, none for:', ', '.join(f'{i.owner}.{i.num}' for i in fan(left)) or 'none')
    n_tracks, n_vias = len(b.tracks), len(b.vias)
    # 3. the rest of draft B: may be ripped up. --resume: of the last result instead, to continue from there
    if '--resume' in sys.argv:
        old = json.loads((LM.OUT / 'route-cache.json').read_text())
        L.SMALL_VIAS.update(tuple(v) for v in old['small'])
        fixed = {(n, l, tuple(p0), tuple(p1)) for n, l, w, p0, p1 in b.tracks} | {(n, x, y) for n, x, y in b.vias}
        items = [('t', n, (l, w, tuple(p0), tuple(p1))) for n, l, w, p0, p1 in old['tracks']
                 if (n, l, tuple(p0), tuple(p1)) not in fixed]
        items += [('v', n, (x, y, 0.45 if (x, y) in L.SMALL_VIAS else R.VIA_D)) for n, x, y in old['vias']
                  if (n, x, y) not in fixed]
    taken, dropped = 0, {}
    for kind, net, data in items:
        if net in CRIT or net == 'GND':
            continue
        hit = collides(b, kind, net, data)
        keep = in_m3_keep(b, kind, net, data)
        if hit or keep:
            dropped[net] = dropped.get(net, 0) + 1
            continue
        add(b, kind, net, data)
        taken += 1
    print(f'base: {taken} rippable items taken; dropped: {dropped}', flush=True)
    for attempt in range(4):
        pcblite_finish.HIST = 0.8 + 0.4 * attempt
        b.failures = pcblite_finish.finish(b, n_tracks, n_vias)
        if not b.failures:
            break
    pcblite_trim.trim(b, n_tracks, n_vias, keep=CRIT)
    # 4. ground vias again, below the RF area only
    free = b.via_free
    b.via_free = lambda net, x, y, *a, **k: y >= TOP and free(net, x, y, *a, **k)
    GG.return_vias(b)
    GG.stitching(b)
    b.shield_pads, b.shield_cover = GG.shield(b)
    GG.shield_vias(b, b.shield_pads)
    b.via_free = free
    return b


def freeze(b):
    small = sorted((x, y) for _, x, y in b.vias if (x, y) in L.SMALL_VIAS)
    (LM.OUT / 'route-cache.json').write_text(json.dumps(
        {'final': True, 'tracks': b.tracks, 'vias': b.vias, 'small': small}, separators=(',', ':')))


def main():
    b = build()
    clear, court, unconnected = GG.check(b)
    print(f'clearance: {len(clear)}  courtyard overlaps: {len(court)}  unconnected nets: {len(unconnected)}'
          f'  router failures: {len(b.failures)}')
    for line in court[:30] + clear[:30] + unconnected[:30]:
        print(' ', line)
    if '--no-write' not in sys.argv:
        freeze(b)
        GG.preview(b)


if __name__ == '__main__':
    main()
