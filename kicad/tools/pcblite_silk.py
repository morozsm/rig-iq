"""Silkscreen of the Lite daughterboard, both sides: test point labels, reference designators, pin-1 marks.

Same rules and geometry helpers as the main board (pcb07_tp.py, pcb07_refs.py): a text is off every pad, mask
opening, component body, other silk and RF line of its side, inside the board, and nearer to its own part than to
any other. Test points come first, then the parts that must be named, then R and C wherever there is clean room.
Text is never smaller than 0.8 mm, stroke 0.15 mm, 0 or 90 degrees. Nothing here moves copper.
"""
import math
import re
import types

import pcb07_model as M
import pcb07_refs as R7
import pcb07_tp as TP
import pcblite_layout as L
import pcblite_can as CAN

STROKE = R7.STROKE
R7.LEADER_REACH = 9.0          # farther than on the main board: the LPF bank and the bead row are dense
TP_TEXT = {  # net -> silk text of its test point
    '3V3D_L': '3V3D', 'GND': 'GND', 'AVDD_A': 'AVDD', 'VBIAS': 'VBIAS', 'VREF_Q': 'VREFQ', 'QSD_IN': 'QSD_IN',
    'P0': 'P0', 'P1': 'P1', 'P2': 'P2', 'P3': 'P3', 'LEG_P0': 'LP0', 'LEG_P1': 'LP1', 'LEG_P2': 'LP2',
    'LEG_P3': 'LP3', 'AIN1P': 'AIN1P', 'AIN1N': 'AIN1N', 'AIN2P': 'AIN2P', 'AIN2N': 'AIN2N',
    'AK_MCLK': 'MCLK', 'AK_BICK': 'BICK', 'AK_LRCK': 'LRCK', 'AK_SDTO': 'SDTO', 'OVF': 'OVF', 'AK_TESTO': 'TESTO',
    'W_AP': 'W_AP', 'W_AN': 'W_AN', 'W_BP': 'W_BP', 'W_BN': 'W_BN', 'LO4F_TP': 'LO4F', 'LO_S0': 'S0',
    'LO_S1': 'S1', 'Q1_TP': 'Q1', 'Q2_TP': 'Q2',
}
CLASSES = [  # name, reference pattern, required on silk
    ('ICs', r'U\d+', True), ('connectors', r'J\d+', True), ('crystals / oscillators', r'[YX]\d+', True),
    ('diodes', r'D\d+', True), ('LEDs', r'LED\d+', True), ('transistors', r'Q\d+', True),
    ('transformers', r'T\d+', True), ('inductors / ferrites', r'(L|FB)\d+', True),
    ('resistors', r'R\d+', False), ('capacitors', r'C\d+', False),
]
# board texts on the bottom silk: (text, x, y, size)
TEXTS_B = [('rig-iq Lite RX: fit J1 on this side', 30.0, 20.0, 1.0), ('J1 pin 1', 15.0, 22.5, 0.8),
           ('J2 = LITE_RF   draft E', 30.0, 16.0, 1.0)]
# labels whose free slot is narrower than the search grid: ref -> (x, y, size, angle). Checked like all others.
# These may cross a mask-covered RF track (there is no other room); pads, bodies, the frame land and other silk are
# kept clear of as for every label.
TP_FIXED = {'TP501': (50.85, 5.1, 0.8, 0), 'TP901': (27.9, 26.5, 0.8, 0)}
TP_SHORT = {'TP501': 'QSD'}                           # QSD_IN does not fit in any slot beside this pad
REF_FIXED = {'L411': (14.85, 17.7, 0.8, 90), 'L413': (14.85, 7.2, 0.8, 90), 'L421': (19.3, 19.083, 0.8, 90),
             'L423': (19.3, 5.867, 0.8, 90), 'L433': (38.7, 6.8, 0.8, 90)}
LOST = []             # test points without a label (must stay empty: the writer stops)
POLAR = re.compile(r'(U|D|J|X|Y)\d+|C(214|710)')


def same_side(side, x, y, px, py):
    """a top-side text stays on its part's side of the shield wall"""
    inside = lambda u, v: abs(u - CAN.CX) < CAN.HX and abs(v - CAN.CY) < CAN.HY
    return side != 'F' or inside(x, y) == inside(px, py)


def side_pads(comp, side):
    """pads of a footprint that open the mask on `side` ('F' / 'B')"""
    for p in comp.fp.pads:
        if p.type in ('thru_hole', 'np_thru_hole'):
            yield p
        else:
            layer = (M.F if side == 'F' else M.B) if comp.side == 'F' else (M.B if side == 'F' else M.F)
            if layer in p.layers:
                yield p


def obstacle_list(b, side, rf_lines=True):
    """[(shape, gap)] no silk text of this side may come closer to"""
    out = []
    for ref, comp in b.comps.items():
        out += [(comp.pad_shape(p), R7.GAP_PAD) for p in side_pads(comp, side)]
        if ref.startswith('FID'):
            if comp.side == side:
                out.append((([(comp.x, comp.y)], 1.0), 0.1))                    # mask opening
        elif re.fullmatch(r'H\d', ref):
            out.append((([(comp.x, comp.y)], L.HOLE_KEEP), 0.0))                # screw head / standoff
        elif comp.side == side:
            out += [(s, R7.GAP_SILK) for s in R7.silk_graphics(comp)]
            out += R7.solid(ref, comp)
    if side == 'F':                                  # the frame land and its wall: nothing is printed there
        out += [((q, 0.0), R7.GAP_PAD) for q in CAN.quads(CAN.LAND_W)]
    else:
        out += [(TP.box(x, y, text, size, 0), R7.GAP_TEXT) for text, x, y, size in TEXTS_B]
    layer = M.F if side == 'F' else M.B
    rf = [(p0, p1, w) for p0, p1, w, lay in b.rf_lines if lay == layer]
    rf += [(p0, p1, w) for net, lay, w, p0, p1 in b.tracks if lay == layer and net in L.RF_NETS]
    if rf_lines:
        out += [(([p0, p1], w / 2), R7.GAP_RF) for p0, p1, w in rf]
    return out


def pin1_marks(b):
    """polarised footprints whose library silk does not tell the two ends apart (none, or mirror-symmetric both
    ways): these get an extra dot beside pin 1"""
    lacking = []
    for ref, comp in sorted(b.comps.items()):
        if not POLAR.fullmatch(ref):
            continue
        probe = M.Comp(ref, comp.fpid, '', 0.0, 0.0, 0.0)
        pts = set()
        for shape in R7.silk_graphics(probe):
            pts |= {(round(x, 2), round(y, 2)) for x, y in shape[0]}
        if not pts or (pts == {(-x, y) for x, y in pts} and pts == {(x, -y) for x, y in pts}):
            lacking.append(ref)
    return lacking


def add_dot(b, ref, ob, side):
    comp = b.comps[ref]
    px, py = comp.pos('1')
    spots = sorted((math.hypot(i, j), round(px + i * 0.1, 3), round(py + j * 0.1, 3))
                   for i in range(-30, 31) for j in range(-30, 31))
    for _, x, y in spots:
        dot = ([(x, y)], R7.DOT)
        if R7.inside_board(b, M.bbox(dot)) and ob.free(dot):
            ob.add(dot, R7.GAP_SILK)
            return (ref, x, y, R7.DOT, side)
    raise SystemExit(f'no room for the pin-1 mark of {ref}')


def tp_labels(b, side, raw, ob, placed, extents):
    tps = {r: c for r, c in b.comps.items() if r.startswith('TP') and c.side == side and r not in TP_FIXED}
    out, leaders = [], []
    fixed = [(shape, gap, M.bbox(shape, gap)) for shape, gap in raw]
    fixed += [(shape, R7.GAP_TEXT, M.bbox(shape, R7.GAP_TEXT)) for shape in placed]
    room = {}
    for ref, comp in tps.items():
        text = TP_TEXT[b.net_of(ref, 1)]
        others = [(c.x, c.y) for r, c in tps.items() if r != ref]
        options = []
        for tier in TP.candidates(b, comp, text, fixed, others):
            options = [o for o in tier if same_side(side, o[1], o[2], comp.x, comp.y)
                       and TP.first_free([o], []) is not None]
            if options:
                break
        room[ref] = options
    order = sorted(tps, key=lambda r: (len(room[r]), r))
    best = None
    for _ in range(20):
        got, shapes, lost = {}, [], []
        for ref in order:
            pick = TP.first_free(room[ref], shapes)
            if pick:
                got[ref] = pick
                shapes.append(pick[4])
            else:
                lost.append(ref)
        if best is None or len(got) > len(best[0]):
            best = (got, shapes)
        if not lost:
            break
        order = lost + [r for r in order if r not in lost]
    got, shapes = best
    placed += shapes
    for ref, comp in sorted(tps.items()):
        text = TP_TEXT[b.net_of(ref, 1)]
        if ref in got:
            x, y, size, angle, _ = got[ref]
        else:                                   # no free place beside the pad: label farther off, with a leader
            ex = dict(extents)
            ex.pop(ref, None)
            ex[text + '\0'] = M.bbox(([(comp.x, comp.y)], 0.8))
            pick = leader_label(b, text, text + '\0', ob, ex, placed)
            if pick is None:
                LOST.append(f'{ref} ({text}) side {side}')
                continue
            _, x, y, size, angle, shape, leader = pick
            placed += [shape, (list(leader), STROKE / 2)]
            leaders.append((ref, leader, side))
        out.append((ref, text, x, y, size, angle, side))
    for _, text, x, y, size, angle, _ in out:
        ob.add(TP.box(x, y, text, size, angle), R7.GAP_TEXT)
    return out, leaders


def leader_label(b, text, key, ob, extents, placed):
    """R7.with_leader for a text that is not the key of its part"""
    ex = extents[key]
    others = [e for r, e in extents.items() if r != key]
    cx, cy = (ex[0] + ex[2]) / 2, (ex[1] + ex[3]) / 2
    spots = []
    for size in (1.0, 0.8):
        for angle in (0, 90):
            for i in range(-40, 41):
                for j in range(-40, 41):
                    x, y = round(cx + i * 0.25, 3), round(cy + j * 0.25, 3)
                    shape = TP.box(x, y, text, size, angle)
                    own = R7.box_gap(M.bbox(shape), ex)
                    if 0.3 <= own <= R7.LEADER_REACH:
                        spots.append((round(own + (size < 1.0) * 0.5 + (angle != 0) * 0.2, 4), x, y, size, angle,
                                      shape))
    spots.sort(key=lambda c: c[:5])
    tried = 0
    for cost, x, y, size, angle, shape in spots:
        if not R7.inside_board(b, M.bbox(shape)) or not ob.free(shape) or not R7.apart(shape, placed):
            continue
        tried += 1
        if tried > 600:
            break
        got = R7.leader_to(shape, ex, ob, others)
        if got and R7.apart(([got[1], got[2]], STROKE / 2), placed):
            return cost, x, y, size, angle, shape, (got[1], got[2])
    return None


def klass(ref):
    return next((name for name, pat, _ in CLASSES if re.fullmatch(pat, ref)), None)


def place_side(b, side):
    raw = obstacle_list(b, side)
    ob = R7.Obstacles()
    for shape, gap in raw:
        ob.add(shape, gap)
    mine = {r: c for r, c in b.comps.items() if c.side == side}
    extents = {r: R7.extent(r, c) for r, c in mine.items() if not re.fullmatch(r'(H|FID|TP)\d+', r)}
    for r, c in mine.items():                                  # test pads count as neighbours too
        if r.startswith('TP'):
            extents[r] = M.bbox(([(c.x, c.y)], 0.8))
    dots = []
    for ref in pin1_marks(b):
        if b.comps[ref].side == side:
            dot = add_dot(b, ref, ob, side)
            dots.append(dot)
            raw.append((([(dot[1], dot[2])], dot[3]), R7.GAP_SILK))
    placed = []
    # labels with a fixed position: checked without the RF-line rule, then everything else keeps clear of them
    relaxed = R7.Obstacles()
    for shape, gap in obstacle_list(b, side, rf_lines=False):
        relaxed.add(shape, gap)
    for _, x, y, r, _ in dots:
        relaxed.add(([(x, y)], r), R7.GAP_SILK)
    fixed_tp, refs_out = [], {}
    for ref, (x, y, size, angle) in {**TP_FIXED, **REF_FIXED}.items():
        if ref not in mine:
            continue
        text = TP_SHORT.get(ref) or (TP_TEXT[b.net_of(ref, 1)] if ref in TP_FIXED else ref)
        shape = TP.box(x, y, text, size, angle)
        if not (relaxed.free(shape) and R7.apart(shape, placed)):
            raise SystemExit(f'the fixed silk label of {ref} is no longer free')
        relaxed.add(shape, R7.GAP_TEXT)
        ob.add(shape, R7.GAP_TEXT)
        placed.append(shape)
        if ref in TP_FIXED:
            fixed_tp.append((ref, text, x, y, size, angle, side))
        else:
            refs_out[ref] = (x, y, size, angle, side)
    tp, leaders = tp_labels(b, side, raw, ob, placed, extents)
    tp = fixed_tp + tp
    wanted = {r: c for r, c in mine.items() if klass(r) and r not in REF_FIXED}
    for name, _, required in CLASSES:
        refs = sorted((r for r in wanted if klass(r) == name), key=lambda r: int(re.sub(r'\D', '', r)))
        sizes = (1.0, 0.8) if required else (0.8,)
        tiers = R7.TIERS if required else R7.TIERS_PASSIVE
        room = {r: [c for c in R7.candidates(b, r, wanted[r], ob, extents, sizes, tiers)
                    if same_side(side, c[1], c[2], wanted[r].x, wanted[r].y)] for r in refs}
        order = sorted(refs, key=lambda r: len(room[r]))
        best = None
        for _ in range(12 if required else 1):
            got, shapes, lost = {}, list(placed), []
            for ref in order:
                pick = next((c for c in room[ref] if R7.apart(c[5], shapes)), None)
                if pick:
                    got[ref] = pick
                    shapes.append(pick[5])
                else:
                    lost.append(ref)
            if best is None or len(got) > len(best[0]):
                best = (got, shapes)
            if not lost:
                break
            order = lost + [r for r in order if r not in lost]
        got, placed = best
        if required:
            for ref in order:
                if ref not in got:
                    pick = R7.with_leader(b, ref, ob, extents, placed)
                    if pick and same_side(side, pick[1], pick[2], wanted[ref].x, wanted[ref].y):
                        got[ref] = pick
                        placed += [pick[5], (list(pick[6]), STROKE / 2)]
                        leaders.append((ref, pick[6], side))
        refs_out.update({r: (c[1], c[2], c[3], c[4], side) for r, c in got.items()})
    return refs_out, tp, leaders, dots


def place(b):
    """-> ({ref: (x, y, size, angle, side)}, test point labels, leader lines, pin-1 dots, [(class, side, placed,
    total, missing refs)])"""
    refs, tp, leaders, dots = {}, [], [], []
    for side in 'FB':
        r, t, ld, d = place_side(b, side)
        if LOST:
            raise SystemExit('no room for the silk label of: ' + ', '.join(LOST))
        refs.update(r)
        tp += t
        leaders += ld
        dots += d
    summary = []
    for name, _, required in CLASSES:
        mine = [r for r in b.comps if klass(r) == name]
        if not mine:
            continue
        missing = sorted((r for r in mine if r not in refs), key=lambda r: int(re.sub(r'\D', '', r)))
        summary.append((name, len(mine) - len(missing), len(mine), missing))
    return refs, tp, leaders, dots, summary
