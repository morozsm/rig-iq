"""Layout quality figures of the rev 0.7 board that DRC does not judge (used for LAYOUT-REPORT.md)."""
import math

import pcb07_check as C
import pcb07_gen as GEN
import pcb07_layout as L
import pcb07_model as M


def main():
    tree, pads, segs, vias, _ = C.load()
    pos = {}
    for (pts, _), _, net, ref, num in pads:
        pos.setdefault((ref, num), (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts),
                                    M.short(net)))
    print('supply pin -> nearest capacitor on the same net (centre to centre, mm)')
    supply = {'+5V', '3V3D', '3V3A', 'VDDA', 'LNA_VCC', '+5V_RF'}
    for (ref, num), (x, y, net) in sorted(pos.items()):
        if ref.startswith('U') and net in supply:
            d, cap = min((math.hypot(x - a, y - b), r) for (r, _), (a, b, n) in pos.items()
                         if r.startswith('C') and n == net)
            print(f'  {ref}.{num:<3} {net:<6} {cap:<5} {d:.1f}')
    for a, b in ((('Y201', '1'), ('U201', '5')), (('Y201', '3'), ('U201', '6')), (('C201', '1'), ('Y201', '1')),
                 (('C202', '1'), ('Y201', '3')), (('C801', '1'), ('U801', '27'))):
        print(f'  {a[0]}.{a[1]} -> {b[0]}.{b[1]}: {math.hypot(pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]):.1f}')
    length = {}
    for (pts, _), layer, net in segs:
        length[M.short(net)] = length.get(M.short(net), 0) + math.dist(*pts)
    print('USB track length incl. branches:', {n: round(length[n], 1) for n in sorted(length) if n.startswith('USB')})
    rf = [(s, M.short(n)) for s, layer, n in segs if layer == M.F and M.short(n) in L.FENCED]
    under = {}
    for shape, layer, net in segs:
        n = M.short(net)
        if layer == M.F or n in GEN.RF or n == 'GND':
            continue
        for other, rn in rf:
            if M.shape_dist(shape, other) < 0:
                under.setdefault(rn, set()).add(n)
    print('non-RF nets crossing under an RF line on L3/L4 (solid L2 in between):')
    for rn in sorted(under):
        print(f'  {rn}: {len(under[rn])} ({", ".join(sorted(under[rn]))})')
    vu = [(s, n) for s, layer, n in segs if M.short(n) in ('ANT_VU', 'RADIO_VU')]
    print('L3/L4 tracks under the coupler:', sum(
        1 for s, layer, n in segs if layer != M.F and
        M.shape_dist(s, ([(L.CPL_X0, L.CPL_YM), (L.CPL_X1, L.CPL_YM)], 1.0)) < 0))


if __name__ == '__main__':
    main()
