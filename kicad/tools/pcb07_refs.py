"""Reference designators and extra pin-1 marks on the top silkscreen of the rev 0.7 main board.

Like pcb07_tp.py (whose test point labels it keeps and treats as obstacles) this module is not part of the route-cache
key. All parts are on the top side. A designator goes next to its part where it is off every pad, component body,
other silk and RF line, inside the board, and clearly nearer to its own part than to any other. Parts are served in
the order of CLASSES; R and C that have no such place stay off the silk (they are in the assembly drawing).

Vias are tented, so silk may cross them; the Gerber read-back (pcb07_gerber.py) checks silk against mask openings.
"""
import math
import re
import types

import pcb07_layout as L
import pcb07_model as M
import pcb07_tp as TP

STROKE = 0.15
GAP_PAD, GAP_SILK, GAP_RF, GAP_TEXT, GAP_EDGE, GAP_BODY = 0.15, 0.15, 0.15, 0.25, 0.3, 0.1
CLASSES = [  # name, reference pattern
    ('ICs', r'U\d+'), ('connectors', r'J\d+'), ('relays', r'K\d+'), ('transformers', r'T\d+'),
    ('crystals', r'[YX]\d+'), ('switches', r'SW\d+'), ('LEDs', r'D(201|202|702)'), ('fuses', r'F\d+'),
    ('inductors', r'(L|FB)\d+'), ('diodes', r'D\d+'), ('transistors', r'Q\d+'), ('solder jumpers', r'JP\d+'),
    ('resistors', r'R\d+'), ('capacitors', r'C\d+'),
]
PASSIVE = ('resistors', 'capacitors')
# label box to own part: tiers of (max distance, how much farther any other part must be)
TIERS = ((1.0, 0.25), (2.0, 0.2), (3.0, 0.2))
TIERS_PASSIVE = ((0.8, 0.2),)
LEADER_REACH = 6.0                                  # last resort for non-passives: farther label with a leader line
# advance widths of the KiCad stroke font, in text sizes (digits and anything not listed: 0.95)
ADVANCE = {'F': 0.86, 'J': 0.76, 'L': 0.81, 'T': 0.76, 'Y': 0.86, 'C': 1.0, 'D': 1.0, 'K': 1.0, 'R': 1.0,
           'B': 1.0, 'P': 1.0, 'Q': 1.05, 'U': 1.05}
DOT = 0.2                                           # radius of an added pin-1 dot
PIN1_DOTS = {'J101': 'A1'}                          # footprints whose library silk has no pin-1 mark


def klass(ref):
    return next((name for name, pat in CLASSES if re.fullmatch(pat, ref)), None)


def rect(x0, y0, x1, y1):
    return ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0)


def text_box(x, y, text, size, angle):
    """ink of a centred designator (TP.box is made for net names and is short for the digit 1)"""
    w = (sum(ADVANCE.get(c, 0.95) for c in text) - 0.15) * size + STROKE
    h = size + STROKE
    if angle:
        w, h = h, w
    return rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def silk_graphics(comp):
    """TP.silk_of without the reference / value texts that the board writer drops (EasyEDA footprint)"""
    tree = [c for c in comp.fp.tree if not (isinstance(c, list) and str(c[0]) == 'fp_text'
                                            and str(c[1]) in ('reference', 'value'))]
    return TP.silk_of(types.SimpleNamespace(fp=types.SimpleNamespace(tree=tree), at=comp.at, ref=comp.ref))


def fab_box(comp):
    """board bbox of the F.Fab outline (the component body), else the courtyard"""
    pts = []
    for node in comp.fp.tree[1:]:
        if not isinstance(node, list) or str(node[0]) not in ('fp_line', 'fp_rect', 'fp_arc', 'fp_circle', 'fp_poly'):
            continue
        layer = M.G.kid(node, 'layer')
        if not layer or str(layer[1]).strip('"') != 'F.Fab':
            continue

        def pt(p):
            return float(str(p[1])), float(str(p[2]))

        if str(node[0]) == 'fp_circle':
            (cx, cy), e = pt(M.G.kid(node, 'center')), pt(M.G.kid(node, 'end'))
            r = math.dist((cx, cy), e)
            pts += [(cx - r, cy - r), (cx + r, cy + r), (cx - r, cy + r), (cx + r, cy - r)]
        elif str(node[0]) == 'fp_poly':
            pts += [pt(p) for p in M.G.kid(node, 'pts')[1:]]
        else:
            found = [pt(M.G.kid(node, k)) for k in ('start', 'mid', 'end') if M.G.kid(node, k)]
            if str(node[0]) == 'fp_rect':
                (ax, ay), (bx, by) = found
                found += [(ax, by), (bx, ay)]
            pts += found
    if not pts:
        return comp.crtyd()
    return M.bbox(([comp.at(*p) for p in pts], 0.0))


def solid(ref, comp):
    """what no text may cover for this footprint: [(shape, gap)]"""
    if ref.startswith('TP') or ref.startswith('TL'):
        return []                                           # pad and ring only / the coupled lines (RF lines)
    if re.fullmatch(r'(H|FID|TH)\d+', ref):                 # screw head, standoff, fiducial opening: round
        x0, y0, x1, y1 = comp.crtyd()
        return [(([(comp.x, comp.y)], (x1 - x0) / 2), 0.0)]
    if ref.startswith('T'):                                 # standing toroid: winding fills the courtyard
        return [(rect(*comp.crtyd()), 0.0)]
    return [(rect(*fab_box(comp)), GAP_BODY)]


def extent(ref, comp):
    """bbox of body and pads: the thing a label has to be next to"""
    boxes = [M.bbox(comp.pad_shape(p)) for p in comp.fp.pads]
    boxes.append(comp.crtyd() if ref.startswith('T') else fab_box(comp))
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def box_gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0))


class Obstacles:
    def __init__(self):
        self.index = M.Index(3.0)

    def add(self, shape, gap):
        self.index.add(types.SimpleNamespace(shape=(shape[0], shape[1] + gap)))     # polygons keep radius 0 + gap

    def free(self, shape):
        bb = M.bbox(shape)
        for it in self.index.near((bb[0] - 0.5, bb[1] - 0.5, bb[2] + 0.5, bb[3] + 0.5)):
            pts, r = it.shape
            if M.overlap(bb, M.bbox(it.shape)) and M.shape_dist(shape, (pts, 0.0)) < r:
                return False
        return True


def base_obstacles(b):
    ob = Obstacles()
    for ref, comp in b.comps.items():
        for p in comp.fp.pads:
            ob.add(comp.pad_shape(p), GAP_PAD)
        for s in silk_graphics(comp):
            ob.add(s, GAP_SILK)
        for s, gap in solid(ref, comp):
            ob.add(s, gap)
    for p0, p1, w, layer in b.rf_lines:
        if layer == M.F:
            ob.add(([p0, p1], w / 2), GAP_RF)
    ob.add(rect(*L.CPL_POUR_KEEPOUT), 0.0)
    for text, x, y in L.TEXTS:
        ob.add(TP.box(x, y, text, 1.0, 0), GAP_TEXT)
    return ob


def inside_board(b, bb):
    return bb[0] >= GAP_EDGE and bb[1] >= GAP_EDGE and bb[2] <= b.W - GAP_EDGE and bb[3] <= b.H - GAP_EDGE


def pin1_marks(b, ob):
    """[(ref, x, y, radius)]: a dot beside pin 1 of the footprints in PIN1_DOTS; added to the obstacles"""
    out = []
    for ref, num in PIN1_DOTS.items():
        comp = b.comps[ref]
        px, py = comp.pos(num)
        spots = sorted((math.hypot(i, j), round(px + i * 0.1, 3), round(py + j * 0.1, 3))
                       for i in range(-30, 31) for j in range(-30, 31))
        for _, x, y in spots:
            dot = ([(x, y)], DOT)
            if inside_board(b, M.bbox(dot)) and ob.free(dot):
                ob.add(dot, GAP_SILK)
                out.append((ref, x, y, DOT))
                break
        else:
            raise SystemExit(f'no room for the pin-1 mark of {ref}')
    return out


def candidates(b, ref, comp, ob, extents, sizes, tiers):
    """free places for the designator: [(cost, x, y, size, angle, shape)], from the tightest tier that has any"""
    ex = extents[ref]
    long_x = ex[2] - ex[0] >= ex[3] - ex[1]
    others = [e for r, e in extents.items() if r != ref
              and box_gap(e, (ex[0] - 8, ex[1] - 8, ex[2] + 8, ex[3] + 8)) == 0]
    cx, cy = (ex[0] + ex[2]) / 2, (ex[1] + ex[3]) / 2
    done = set()
    lo = 0.0
    for reach, margin in tiers:
        found = []
        for size in sizes:
            for angle in (0, 90):
                w, h = (2 * v for v in M.bbox(text_box(0, 0, ref, size, angle))[2:])
                for side in range(4):                       # above, below, left, right
                    along = (ex[2] - ex[0] + w) / 2 if side < 2 else (ex[3] - ex[1] + h) / 2
                    step = 0.15
                    for k in range(int(reach / 0.1) + 1):
                        gap = 0.05 + 0.1 * k
                        for s in range(-int(along / step), int(along / step) + 1):
                            if side < 2:
                                x, y = cx + s * step, (ex[1] - gap - h / 2) if side == 0 else (ex[3] + gap + h / 2)
                            else:
                                x, y = (ex[0] - gap - w / 2) if side == 2 else (ex[2] + gap + w / 2), cy + s * step
                            x, y = round(x, 3), round(y, 3)
                            key = (x, y, size, angle)
                            if key in done:
                                continue
                            shape = text_box(x, y, ref, size, angle)
                            bb = M.bbox(shape)
                            own = box_gap(bb, ex)
                            if own > reach or not inside_board(b, bb):
                                continue
                            if any(box_gap(bb, o) < own + margin for o in others):
                                continue
                            done.add(key)
                            if not ob.free(shape):
                                continue
                            cost = (own + 0.25 * abs(s * step) + (max(sizes) - size) * 3 +
                                    (0.25 if (angle == 0) != long_x else 0) + (0.15 if angle else 0) + lo)
                            found.append((round(cost, 4), x, y, size, angle, shape, None))
        if found:
            found.sort(key=lambda c: c[:5])
            return found
        lo += 1.0
    return []


def leader_to(shape, ex, ob, others):
    """a free straight silk line from the label towards its part, ending next to it, or None"""
    bb = M.bbox(shape)
    mx, my = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    starts = ((mx, bb[1] - 0.15), (mx, bb[3] + 0.15), (bb[0] - 0.15, my), (bb[2] + 0.15, my))
    ends = [(min(max(x, ex[0]), ex[2]), min(max(y, ex[1]), ex[3])) for x, y in starts]
    ends += [(ex[0] + (ex[2] - ex[0]) * i / 4, ex[1] + (ex[3] - ex[1]) * j / 4) for i in range(5) for j in range(5)
             if i in (0, 4) or j in (0, 4)]
    best = None
    for s in starts:
        for e in ends:
            full = math.dist(s, e)
            if full < 0.3 or (best and full - 0.6 >= best[0]):
                continue
            last = None
            for k in range(1, int(full / 0.05) + 1):             # walk until something is in the way
                p = (s[0] + (e[0] - s[0]) * k * 0.05 / full, s[1] + (e[1] - s[1]) * k * 0.05 / full)
                if not ob.free(([s, p], STROKE / 2)):
                    break
                last = p
            if last is None or math.dist(s, last) < 0.3:
                continue
            tip = (last[0], last[1], last[0], last[1])
            own = box_gap(tip, ex)
            if own > 0.6 or any(box_gap(tip, o) < own + 0.2 for o in others):
                continue
            length = math.dist(s, last)
            if M.shape_dist(([s, last], 0.0), shape) < 0.1:
                continue
            if best is None or length < best[0]:
                best = (length, (round(s[0], 3), round(s[1], 3)), (round(last[0], 3), round(last[1], 3)))
    return best


def with_leader(b, ref, ob, extents, placed):
    """-> (cost, x, y, size, angle, shape, (p0, p1)) or None"""
    ex = extents[ref]
    others = [e for r, e in extents.items() if r != ref]
    cx, cy = (ex[0] + ex[2]) / 2, (ex[1] + ex[3]) / 2
    spots = []
    for size in (1.0, 0.8):
        for angle in (0, 90):
            for i in range(-40, 41):
                for j in range(-40, 41):
                    x, y = round(cx + i * 0.25, 3), round(cy + j * 0.25, 3)
                    shape = text_box(x, y, ref, size, angle)
                    own = box_gap(M.bbox(shape), ex)
                    if 0.3 <= own <= LEADER_REACH:
                        spots.append((round(own + (size < 1.0) * 0.5 + (angle != 0) * 0.2, 4), x, y, size, angle,
                                      shape))
    spots.sort(key=lambda c: c[:5])
    best, tried = None, 0
    for cost, x, y, size, angle, shape in spots:
        if best and cost >= best[0]:
            break
        if not inside_board(b, M.bbox(shape)) or not ob.free(shape) or not apart(shape, placed):
            continue
        tried += 1
        if tried > 400:
            break
        got = leader_to(shape, ex, ob, others)
        if got is None or not apart(([got[1], got[2]], STROKE / 2), placed):
            continue
        total = cost + got[0]
        if best is None or total < best[0]:
            best = (total, x, y, size, angle, shape, (got[1], got[2]))
    return best


def apart(shape, placed):
    bb = M.bbox(shape, GAP_TEXT)
    return all(not M.overlap(bb, M.bbox(s)) or M.shape_dist(shape, s) >= GAP_TEXT for s in placed)


def place(b):
    """-> ({ref: (x, y, size, angle, leader)}, test point labels, [pin-1 marks],
           [(class, placed, total, missing refs, refs with a leader)])"""
    ob = base_obstacles(b)
    tp = TP.labels(b)                                           # the test point labels stay where they are
    for _, _, text, x, y, size, angle in tp:
        ob.add(TP.box(x, y, text, size, angle), GAP_TEXT)
    marks = pin1_marks(b, ob)
    wanted = {r: c for r, c in b.comps.items() if klass(r)}
    extents = {r: extent(r, c) for r, c in b.comps.items() if not re.fullmatch(r'(H|FID|TH|TL|TP)\d+', r)}
    out, placed = {}, []
    for name, _ in CLASSES:
        refs = sorted((r for r in wanted if klass(r) == name), key=lambda r: int(re.sub(r'\D', '', r)))
        passive = name in PASSIVE
        sizes = (0.8,) if passive else (1.0, 0.8)
        room = {r: candidates(b, r, wanted[r], ob, extents, sizes, TIERS_PASSIVE if passive else TIERS) for r in refs}
        order = sorted(refs, key=lambda r: len(room[r]))            # the most crowded first
        best = None
        for _ in range(1 if passive else 12):                       # a part left without a place goes first
            got, shapes, lost = {}, list(placed), []
            for ref in order:
                pick = next((c for c in room[ref] if apart(c[5], shapes)), None)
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
        if not passive:
            for ref in order:
                if ref not in got:
                    pick = with_leader(b, ref, ob, extents, placed)
                    if pick:
                        got[ref] = pick
                        placed += [pick[5], (list(pick[6]), STROKE / 2)]
        out.update({r: (c[1], c[2], c[3], c[4], c[6]) for r, c in got.items()})
    summary = []
    for name, _ in CLASSES:
        refs = [r for r in wanted if klass(r) == name]
        missing = sorted((r for r in refs if r not in out), key=lambda r: int(re.sub(r'\D', '', r)))
        led = sorted(r for r in refs if r in out and out[r][4])
        summary.append((name, len(refs) - len(missing), len(refs), missing, led))
    return out, tp, marks, summary
