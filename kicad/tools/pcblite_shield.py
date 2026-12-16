"""Draft D: route the RF section under the shield can and freeze the whole board's copper.

    python3 kicad/tools/pcblite_shield.py [--no-write]

Input: output/shield-base.json = draft C's copper (output/route-cache.json of commit d1ef36f). Of it, the copper of
the re-hand-routed nets and the old ground of the RF area are thrown away, what collides with the new placement is
dropped, and the finisher reconnects. The rest of the board keeps draft C's copper unless the finisher has to push
it aside. Output: output/route-cache.json, which pcblite_gen.py replays without any routing.

Like draft C's script this is the record of how the section was routed, not a build step.
"""
import json
import math
import sys

import pcblite_model as LM
import pcblite_layout as L
import pcblite_can as CAN
import pcblite_gen as GG
import pcblite_finish
import pcblite_trim
import pcb07_model as M
import pcb07_gen as GEN
import pcb07_route as R

TOP = 28.0              # ground copper above this line is made again
ROUNDS, ATTEMPTS = 25, 1
RESUME = '--resume' in sys.argv     # continue from the last result instead of draft C
# hand routed: draft C's copper of these is not taken
REHAND = L.RF_NETS | {'LO_S0', 'LO_S1', 'P0', 'P1', 'P2', 'P3', 'VREF_Q', '3V3_QSD', 'U2_UNUSED'}
# never ripped: LO, ADC inputs, Lite-Wide ADC input nodes
CRIT = L.RF_NETS | L.LO_NETS | {'P0', 'P1', 'P2', 'P3', 'AIN1P', 'AIN1N', 'AIN2P', 'AIN2N', 'LO_I1', 'LO_I2',
                                'SI_CLK1', 'SI_CLK2', 'SI_XA', 'SI_XB', 'NQ2', 'U2_UNUSED'}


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
        if kind == 'v' and it.net == net and it.kind == 'pad' and it.owner != 'SH1' and \
                M.shape_dist(shape, it.shape) < 0.05 and it.owner not in ('U5', 'U6'):
            return it
        if kind == 'v' and it.kind == 'via' and 0.001 < math.dist(data[:2], it.shape[0][0]) < 0.6:
            return it
    if kind == 'v' and any(M.shape_dist(shape, (q, 0.0)) < 0.05 for q in MASK):
        return 'mask'
    return None


MASK = CAN.quads(CAN.MASK_W)


def add(b, kind, net, data):
    if kind == 't':
        b.add_track(net, *data)
    else:
        x, y, size = data
        if size < 0.48:
            L.SMALL_VIAS.add((x, y))
        b.add_via(net, x, y)


def old_items():
    base = json.loads((LM.OUT / ('route-cache.json' if RESUME else 'shield-base.json')).read_text())
    small = {tuple(v) for v in base['small']}
    items = [('t', n, (l, w, tuple(p0), tuple(p1))) for n, l, w, p0, p1 in base['tracks']]
    items += [('v', n, (x, y, 0.45 if (x, y) in small else R.VIA_D)) for n, x, y in base['vias']]
    return items


def kept_ground(items):
    """draft C's ground copper: below TOP all of it; above only what serves bottom-side pads (the Lite-Wide parts)"""
    ground = [it for it in items if it[1] == 'GND']
    b_ends = [p for k, _, d in ground if k == 't' and d[0] == M.B for p in d[2:4]]
    out = []
    for kind, net, data in ground:
        pts = data[2:4] if kind == 't' else (data[:2],)
        if min(p[1] for p in pts) >= TOP:
            out.append((kind, net, data))
        elif kind == 't' and data[0] == M.B:
            out.append((kind, net, data))
        elif kind == 'v' and any(math.dist(data[:2], p) < 0.05 for p in b_ends):
            out.append((kind, net, data))
    return out


def grounded(b, it):
    return any(o.net == 'GND' and o.kind != 'pad' and o.layers & it.layers and
               M.shape_dist(o.shape, it.shape) <= 0 for o in b.index.near(M.bbox(it.shape, 0.1)))


def fan(b):
    pads = [it for it in list(b.items()) if it.kind == 'pad' and it.net == 'GND' and len(it.layers) == 1
            and it.owner != 'SH1' and not it.owner.startswith('FID') and it.owner not in ('U5', 'U6')]
    first = ('U2', 'U1', 'U15', 'D301', 'J2', 'C218', 'C501')
    shunt = {r for r in b.parts if r.startswith('C4')}
    pads.sort(key=lambda it: (it.owner not in first, it.owner not in shunt, not it.owner.startswith('U')))
    left, done = [], 0
    for it in pads:
        if grounded(b, it):
            continue
        n, w = (2, 0.4) if it.owner in shunt or it.owner in ('J2', 'D301', 'R301', 'R304', 'C218') else (1, 0.3)
        bb = M.bbox(it.shape)
        w = min(w, max(0.2, min(bb[2] - bb[0], bb[3] - bb[1])))
        if GEN.plane_vias(b, it, n, w, max_r=3.5):
            done += 1
        else:
            left.append(f'{it.owner}.{it.num}')
    print(f'ground fan-out: {done} pads, none for: {", ".join(left) or "none"}')


def build():
    b = LM.Board()
    GG.place_fixed(b)
    GG.place_auto(b)
    GG.hand_route(b)
    bad = GG.hand_check(b)
    for line in bad:
        print('  hand route:', line)
    print(f'hand routes: {len(bad)} problems')
    GG.preview(b)
    items = old_items()
    have = {(n, l, p0, p1) for n, l, w, p0, p1 in b.tracks} | {(n, x, y) for n, x, y in b.vias}
    present = lambda k, n, d: ((n, d[0], d[2], d[3]) if k == 't' else (n, d[0], d[1])) in have
    items = [it for it in items if not present(*it)]
    GG.hop_ground_vias(b)
    count, worst, long = CAN.stitch(b)
    print(f'frame land: {count} ground vias, largest pitch {worst:.2f} mm; over {CAN.PITCH} mm at '
          + (', '.join(f'{CAN.point_at((a + c) / 2)} {c - a:.1f}' for a, c in long) or 'nowhere'))
    # the router puts no via of its own into the mask opening of the frame
    b.keepouts += MASK
    # 1. draft C ground that stays
    for kind, net, data in ([i for i in items if i[1] == 'GND'] if RESUME else kept_ground(items)):
        if not collides(b, kind, net, data):
            add(b, kind, net, data)
    # 2. ground of the pads that have none: with draft C's signals in the way first, so that few of them are cut
    saved = (list(b.tracks), list(b.vias), b.index)
    index = M.Index()
    for it in b.items():
        index.add(it)
    b.index = index
    rest = [it for it in items if it[1] != 'GND' and (RESUME or it[1] not in REHAND)]
    for kind, net, data in rest:
        if not collides(b, kind, net, data):
            add(b, kind, net, data)
    mark = len(b.tracks), len(b.vias)
    fan(b)
    new_t, new_v = b.tracks[mark[0]:], b.vias[mark[1]:]
    b.tracks, b.vias, b.index = saved
    for t in new_t:
        b.add_track(*t)
    for v in new_v:
        b.add_via(*v)
    fan(b)
    GG.fences(b)
    n_tracks, n_vias = len(b.tracks), len(b.vias)
    # 3. draft C's other copper: may be ripped up
    taken, dropped = 0, {}
    for kind, net, data in rest:
        if collides(b, kind, net, data) or GG.in_keep(*shape_of(kind, data), net):
            dropped[net] = dropped.get(net, 0) + 1
            continue
        add(b, kind, net, data)
        taken += 1
    print(f'base: {taken} rippable items taken; dropped: {dropped}', flush=True)
    for net in L.W_NODES:                     # each filter node stays in its own neighbourhood
        pts = [M.bbox(it.shape) for it in b.items() if it.kind == 'pad' and it.net == net]
        L.CONFINE[net] = (min(p[0] for p in pts) - 5.0, min(p[1] for p in pts) - 5.0,
                          max(p[2] for p in pts) + 5.0, max(p[3] for p in pts) + 5.0)
    pcblite_finish.MAX_ROUNDS = ROUNDS
    power = L.POWER_NETS
    if RESUME:                              # one gap near (39, 32.5) does not take AVDD_A at the PWR width
        L.POWER_NETS = power - {'AVDD_A'}
    for attempt in range(ATTEMPTS):
        pcblite_finish.HIST = 0.8 + 0.4 * attempt
        b.failures = pcblite_finish.finish(b, n_tracks, n_vias)
        if not b.failures:
            break
    L.POWER_NETS = power
    pcblite_trim.trim(b, n_tracks, n_vias, keep=CRIT)
    # 4. ground vias again, in the RF area
    free = b.via_free
    b.via_free = lambda net, x, y, *a, **k: y < TOP and free(net, x, y, *a, **k)
    GG.return_vias(b)
    GG.stitching(b)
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
