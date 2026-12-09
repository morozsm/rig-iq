"""The board-level shield over the RF section: Wuerth WE-SHC two-piece seamless, frame 3670473 + cover 3671473
(47.3 x 23.3 x 5.3 mm; the same size as Masach MS473-10F / -10C).

Land pattern from the Wuerth datasheet of 3670473 (rev 002.000, 2025-05-12): outer 48.5 x 24.5 mm, width 1.5 mm,
outer corner radius 2.6 mm, "0,5 recommended tin paste mask layer" (read here as a 0.5 mm wide paste stripe).
Wall 0.3 mm, centred on the land. Two deviations from the datasheet land, both stated in LAYOUT-REPORT section 7:
 * the solder mask opening is 1.1 mm wide, not 1.5: the ground stitching vias sit tented under the mask;
 * the land is cut back where a screw head (H1, H2) or a J1 pad is in the way, and along the top board edge.
"""
import math

import pcb07_model as M

FRAME_MPN, COVER_MPN = '3670473', '3671473'
CX, CY = 29.5, 12.45                   # centre: midway between H1 and H2
FRAME = (47.3, 23.3, 5.3)              # outer length, width, height
COVER = (47.9, 23.9, 3.5)
WALL = 0.3
LAND_W, MASK_W, PASTE_W = 1.5, 1.1, 0.5
HX, HY = (FRAME[0] - WALL) / 2, (FRAME[1] - WALL) / 2       # land centre line
RADIUS = 2.6 - LAND_W / 2                                   # of the centre line
STEP = 0.1
SCREWS = ((3.5, 2.7), (55.5, 2.7))
SCREW_R = 2.40                         # land cut-back radius; the M2 head (DIN 84) is 1.9 mm in radius
J1_PADS = ((9.9, 25.7), (7.36, 25.7))
J1_HALF, J1_GAP = 0.85, 0.60          # review 2 N3: +5V_L pins beside the exposed land
EDGE_GAP = 0.35                        # review 2 N2: copper to the top board edge
VIA_OFF = (0.8, -0.8, 0.9, -0.9, 0.75, -0.75, 1.0, -1.0, 1.15, -1.15, 1.35, -1.35)   # via centre from the land centre line
PITCH = 2.0                            # wanted ground via pitch along the land
VIA_R = 0.225                          # 0.45 / 0.2 vias


def centre_line():
    """[(s, x, y, nx, ny)] around the land, clockwise from the top left, n = outward normal"""
    out, s = [], 0.0
    x0, y0, x1, y1 = CX - HX, CY - HY, CX + HX, CY + HY
    r = RADIUS
    parts = [('l', (x0 + r, y0), (x1 - r, y0), (0, -1)), ('a', (x1 - r, y0 + r), -90),
             ('l', (x1, y0 + r), (x1, y1 - r), (1, 0)), ('a', (x1 - r, y1 - r), 0),
             ('l', (x1 - r, y1), (x0 + r, y1), (0, 1)), ('a', (x0 + r, y1 - r), 90),
             ('l', (x0, y1 - r), (x0, y0 + r), (-1, 0)), ('a', (x0 + r, y0 + r), 180)]
    for p in parts:
        if p[0] == 'l':
            _, a, b, n = p
            length = math.dist(a, b)
            k = max(1, int(round(length / STEP)))
            for i in range(k):
                t = i / k
                out.append((s + t * length, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, *n))
        else:
            _, c, start = p
            length = r * math.pi / 2
            k = int(round(length / STEP))
            for i in range(k):
                a = math.radians(start + 90 * i / k)
                out.append((s + length * i / k, c[0] + r * math.cos(a), c[1] + r * math.sin(a), math.cos(a),
                            math.sin(a)))
        s += length
    return out, s


def allowed(x, y):
    if y < EDGE_GAP:
        return False
    if any(math.hypot(x - hx, y - hy) < SCREW_R for hx, hy in SCREWS):
        return False
    return not any(math.hypot(max(abs(x - px) - J1_HALF, 0), max(abs(y - py) - J1_HALF, 0)) < J1_GAP
                   for px, py in J1_PADS)


def span(sample, width):
    """(inner, outer) offsets of a stripe of `width` at this sample, cut back on the outside where needed"""
    _, x, y, nx, ny = sample
    lo, hi = -width / 2, width / 2
    while hi > lo and not allowed(x + nx * hi, y + ny * hi):
        hi -= 0.02
    return lo, hi


def at(sample, off):
    _, x, y, nx, ny = sample
    return (round(x + nx * off, 4), round(y + ny * off, 4))


def quads(width, every=5):
    """the stripe as convex quads (the geometry model and the silk checks use these)"""
    line, _ = centre_line()
    out = []
    for i in range(0, len(line), every):
        a, b = line[i], line[(i + every) % len(line)]
        la, ha = span(a, width)
        lb, hb = span(b, width)
        out.append([at(a, ha), at(b, hb), at(b, lb), at(a, la)])
    return out


def polygons(width, pieces, skip=()):
    """the stripe as `pieces` simple polygons that overlap by one step; `skip` = [(s0, s1)] arc length gaps"""
    line, total = centre_line()
    n = len(line)
    cuts = [round(k * n / pieces) for k in range(pieces + 1)]
    out = []
    for a, b in zip(cuts, cuts[1:]):
        run = []
        for i in range(a, b + 1):
            smp = line[i % n]
            if any(s0 <= smp[0] <= s1 for s0, s1 in skip):
                if len(run) > 2:
                    out.append(run)
                run = []
                continue
            run.append(smp)
        if len(run) > 2:
            out.append(run)
    polys = []
    for run in out:
        outer = [at(s, span(s, width)[1]) for s in run]
        inner = [at(s, span(s, width)[0]) for s in run]
        polys.append((run[len(run) // 2], thin(outer) + thin(inner[::-1])))
    return polys


def thin(pts):
    """drop points that lie on the line between their neighbours"""
    out = [pts[0]]
    for p, q in zip(pts[1:-1], pts[2:]):
        a = out[-1]
        cross = (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
        if abs(cross) > 0.002 * max(math.dist(a, q), 1e-9):
            out.append(p)
    out.append(pts[-1])
    return out


def paste_gaps(segment=7.0, gap=0.8):
    _, total = centre_line()
    k = int(total / segment)
    return [(i * total / k, i * total / k + gap) for i in range(k)]


def add_items(b):
    for q in quads(LAND_W):
        b.index.add(M.Item((q, 0.0), [M.F], 'GND', 'pad', 'SH1', '1'))


def via_ok(b, x, y, taken=()):
    """a ground via of the frame land: it may touch the land itself, nothing else"""
    shape = ([(x, y)], VIA_R)
    if x < 0.45 or y < 0.425 or x > b.W - 0.45 or y > b.H - 0.45:
        return False
    if any(math.hypot(x - hx, y - hy) < 2.5 for hx, hy in SCREWS):
        return False
    if any(math.hypot(x - vx, y - vy) < 0.65 for _, vx, vy in list(b.vias) + list(taken)):
        return False
    for it in b.index.near(M.bbox(shape, 0.6)):
        if it.owner == 'SH1':
            continue
        d = M.shape_dist(shape, it.shape)
        if it.net == 'GND':
            if it.kind == 'pad' and d < 0.1:
                return False
        elif d < (0.2 if it.net in b.rf_names else 0.13):
            return False
    return True


def stitch(b):
    """ground vias along the whole land -> (number, largest distance along the centre line between neighbours,
    [(s0, s1)] stretches longer than PITCH)"""
    line, total = centre_line()
    spots = []                                       # (s, x, y) every candidate
    for smp in line:
        for off in VIA_OFF:
            x, y = at(smp, off)
            x, y = round(x, 3), round(y, 3)
            if via_ok(b, x, y):
                spots.append((smp[0], x, y))
                break
    chosen, s = [], -PITCH / 2
    i = 0
    while i < len(spots):
        window = [p for p in spots[i:] if p[0] <= s + PITCH and via_ok(b, p[1], p[2], [('GND', x, y) for _, x, y in chosen])]
        if window:
            pick = window[-1]
        else:
            later = [p for p in spots[i:] if p[0] > s + PITCH and via_ok(b, p[1], p[2], [('GND', x, y) for _, x, y in chosen])]
            if not later:
                break
            pick = later[0]
        chosen.append(pick)
        s = pick[0]
        while i < len(spots) and spots[i][0] <= s:
            i += 1
    for _, x, y in chosen:
        if (x, y) not in b.small:
            b.small.add((x, y))
        b.add_via('GND', x, y)
    ss = [p[0] for p in chosen]
    gaps = [(a, c) for a, c in zip(ss, ss[1:] + [ss[0] + total])]
    long = [(round(a, 1), round(c, 1)) for a, c in gaps if c - a > PITCH + 0.05]
    return len(chosen), max(c - a for a, c in gaps), long


def point_at(s):
    line, total = centre_line()
    return min(line, key=lambda p: abs(p[0] - s % total))[1:3]
