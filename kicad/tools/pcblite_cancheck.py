"""Checks of the shield rules on the finished board file -> output/can-check.txt.

    python3 kicad/tools/pcblite_cancheck.py
"""
import math

import pcb07_check as C
import pcb07_model as M
import pcblite_can as CAN
import pcblite_model as LM

C.PCB = LM.PRJ / f'{LM.NAME}.kicad_pcb'
OUT = []


def say(line):
    print(line)
    OUT.append(line)


def main():
    _, pads, segs, vias, _ = C.load()
    land, mask = CAN.quads(CAN.LAND_W), CAN.quads(CAN.MASK_W)
    near = lambda shape, quads: min(M.shape_dist(shape, (q, 0.0)) for q in quads)
    bad = sorted({M.short(n) for s, layer, n in segs if layer == M.F and M.short(n) != 'GND' and near(s, land) < 0.127})
    say(f'signal tracks on L1 closer than 0.127 mm to the frame land: {", ".join(bad) or "none"}')
    foreign = [f'{r}.{num}' for s, layers, n, r, num in pads
               if M.F in layers and r != 'SH1' and M.short(n) != 'GND' and near(s, land) < 0.127]
    say(f'signal pads on L1 closer than 0.127 mm to the frame land: {", ".join(foreign) or "none"}')
    depth = [-near(([(x, y)], r), mask) for x, y, r, _, _ in vias]
    holes = sum(1 for x, y, r, drill, _ in vias if near(([(x, y)], drill), mask) < 0)
    say(f'vias whose pad reaches into the mask opening: {sum(1 for v in depth if v > 0.001)} '
        f'(deepest {max(0.0, max(depth)):.3f} mm); drill holes inside the opening: {holes}')
    gnd = [(x, y) for x, y, _, _, n in vias if M.short(n) == 'GND']
    line, total = CAN.centre_line()
    taps = []
    for x, y in gnd:
        s, d = min(((p[0], math.hypot(p[1] - x, p[2] - y)) for p in line), key=lambda t: t[1])
        if d <= 1.4:
            taps.append(s)
    taps.sort()
    gaps = [(b - a, a) for a, b in zip(taps, taps[1:] + [taps[0] + total])]
    long = [f'{g:.1f} mm at (%.1f, %.1f)' % CAN.point_at(a + g / 2) for g, a in gaps if g > 2.05]
    say(f'frame land: perimeter {total:.0f} mm, {len(taps)} ground vias within 1.4 mm of its centre line, '
        f'largest pitch {max(g for g, _ in gaps):.2f} mm, over 2.0 mm: {", ".join(long) or "none"}')

    inside = lambda x, y: abs(x - CAN.CX) < CAN.HX and abs(y - CAN.CY) < CAN.HY
    must = ['J2', 'D301', 'R301', 'R302', 'R304', 'C301', 'U1', 'U15', 'U2', 'C502', 'C503', 'C504', 'C505', 'C218']
    must += [r for r in sorted({p[3] for p in pads}) if r.startswith(('L4', 'C4'))]
    where = {}
    for s, _, _, r, num in pads:
        pts = s[0]
        where.setdefault(r, []).append(inside(sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)))
    out = [r for r in must if r != 'J2' and not all(where.get(r, [False]))]
    say(f'{len(must) - 1} RF parts that must be under the can: outside it: {", ".join(out) or "none"}; '
        f'J2 under it: {"yes" if any(where["J2"]) else "no"}')

    for net in ('LITE_RF', 'LO_S0', 'LO_S1', 'P0', 'P1', 'P2', 'P3', 'LPF_IN'):
        crossing = sorted({M.LAYER_NAME[layer] for s, layer, n in segs
                           if M.short(n) == net and near(s, land) < 0 and layer != M.F})
        say(f'{net:8s} passes the wall on: {", ".join(crossing) or "-"}')
    for y_side, name in ((-1, 'above'), (1, 'below')):
        along = sorted(x for x, y in gnd if 4.0 <= x <= 8.0 and 0 < (y - 9.5) * y_side <= 1.3)
        say(f'stripline LITE_RF x 4.7 to 7.3: ground vias {name} it at x = {", ".join(f"{x:.1f}" for x in along)}')

    # option: a second small can (16.5 x 16.5 mm, 1.5 mm land) over the LO
    sig_t = [(s, M.short(n)) for s, layer, n in segs if layer == M.F and M.short(n) != 'GND']
    sig_p = [(s, f'{r}.{num}') for s, layers, n, r, num in pads if M.F in layers]
    best = None
    for cx in [x / 2 for x in range(36, 90)]:
        for cy in [y / 2 for y in range(66, 80)]:
            h = 16.5 / 2 - 0.15
            corners = [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
            ring = [([a, b], 0.75) for a, b in zip(corners, corners[1:] + corners[:1])]
            boxes = [M.bbox(r) for r in ring]
            hit = lambda s: any(M.overlap(M.bbox(s), bb) and M.shape_dist(s, r) < 0 for r, bb in zip(ring, boxes))
            nets = {n for s, n in sig_t if hit(s)}
            parts = {n.split('.')[0] for s, n in sig_p if hit(s)}
            chips = [r for r in ('Y1', 'U7', 'U8', 'U9', 'U10') if where.get(r) and all(
                abs(sum(p[0] for p in s[0]) / len(s[0]) - cx) < h and abs(sum(p[1] for p in s[0]) / len(s[0]) - cy) < h
                for s, _, _, ref, _ in pads if ref == r)]
            if 'U7' in chips:
                score = (-len(chips), len(nets) + len(parts))
                if best is None or score < best[0]:
                    best = (score, cx, cy, chips, sorted(nets), sorted(parts))
    if best:
        _, cx, cy, chips, nets, parts = best
        say(f'optional LO can 16.5 x 16.5 centred ({cx}, {cy}) would cover {", ".join(chips)}; in the way of its land: '
            f'{len(nets)} L1 nets and {len(parts)} parts ({", ".join(parts)})')
    (LM.OUT / 'can-check.txt').write_text('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
