"""Silkscreen net-name labels for the test points of the rev 0.7 main board.

Kept apart from pcb07_gen.py / pcb07_layout.py on purpose: those are part of the route-cache key, and labels must not
cause a re-route. A label goes next to its pad where it is off every pad, courtyard, other silk and RF line, inside
the board, and clearly nearer to its own test point than to any other.
"""
import math

import pcb07_layout as L
import pcb07_model as M

LABEL = {  # net -> silk text
    '+5V': '+5V', '3V3D': '3V3D', '3V3A': '3V3A', 'GND': 'GND', 'OUT_HF': 'OUT_HF', 'OUT_VU': 'OUT_VU',
    'V_REF': 'VREF', 'CMP_N': 'CMP_N', 'HOLD_RC': 'HOLD_RC', 'TX_HOLD_N': 'TXHOLD', 'CTL1': 'CTL1', 'CTL2': 'CTL2',
    'RLY_G': 'RLY_G', 'RF3_IN': 'RF3_IN', 'RXOUT': 'RXOUT', 'NRST': 'NRST', 'BOOT0': 'BOOT0', 'BOOT1': 'BOOT1',
    'UART_TX': 'UTX', 'UART_RX': 'URX', 'MCO': 'MCO', 'PD2_SPARE': 'PD2', 'ADC_CLK': 'ADC_CLK',
}
STROKE = 0.15                   # JLC minimum
SIZES = (1.0, 0.8)
GAP_PAD, GAP_SILK, GAP_RF, GAP_LABEL, GAP_EDGE = 0.15, 0.15, 0.15, 0.25, 0.3
RING = 0.76                     # outer radius of the footprint's own silk circle
NEAR, FAR = 2.5, 4.0            # label box to pad centre: normal limit, last resort
MARGIN = 0.4                    # a label must be this much nearer to its own pad than to another test point


def box(x, y, text, size, angle):
    """outline of a centred KiCad stroke-font text, a little generous"""
    w = sum({'1': 0.75, 'I': 0.5, '+': 1.2, 'M': 1.15, 'W': 1.15}.get(c, 0.95) for c in text) * size + STROKE
    top, bottom = -(size + STROKE) / 2, (size + STROKE) / 2 + (0.25 * size if '_' in text else 0.0)
    pts = [M.rot(px, py, angle) for px, py in ((-w / 2, top), (w / 2, top), (w / 2, bottom), (-w / 2, bottom))]
    return ([(x + px, y + py) for px, py in pts], 0.0)


def silk_of(comp):
    """the F.SilkS graphics of a placed footprint as shapes"""
    out = []
    for node in comp.fp.tree[1:]:
        if not isinstance(node, list) or not str(node[0]).startswith(('fp_', 'module')):
            continue
        layer = M.G.kid(node, 'layer')
        if not layer or str(layer[1]).strip('"') != 'F.SilkS':
            continue
        kind = str(node[0])
        stroke = M.G.kid(node, 'stroke')
        width = M.G.kid(stroke, 'width') if stroke else M.G.kid(node, 'width')
        r = float(str(width[1])) / 2 if width else 0.06

        def pt(name):
            p = M.G.kid(node, name)
            return float(str(p[1])), float(str(p[2]))

        if kind == 'fp_line':
            lines = [(pt('start'), pt('end'))]
        elif kind == 'fp_arc':
            lines = [(pt('start'), pt('mid')), (pt('mid'), pt('end'))]
        elif kind == 'fp_rect':
            (x0, y0), (x1, y1) = pt('start'), pt('end')
            c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            lines = list(zip(c, c[1:] + c[:1]))
        elif kind == 'fp_circle':
            (cx, cy), e = pt('center'), pt('end')
            rad = math.dist((cx, cy), e)
            c = [(cx + rad * math.cos(k * math.pi / 12), cy + rad * math.sin(k * math.pi / 12)) for k in range(24)]
            lines = list(zip(c, c[1:] + c[:1]))
        elif kind == 'fp_poly':
            c = [(float(str(p[1])), float(str(p[2]))) for p in M.G.kid(node, 'pts')[1:]]
            out.append(([comp.at(*p) for p in c], 0.0))
            lines = list(zip(c, c[1:] + c[:1]))
        elif kind == 'fp_text':
            at = M.G.kid(node, 'at')
            font = M.G.kid(M.G.kid(node, 'effects'), 'font')
            text = str(node[2]).strip('"').replace('${REFERENCE}', comp.ref)
            x, y = comp.at(float(str(at[1])), float(str(at[2])))
            angle = float(str(at[3])) if len(at) > 3 else 0.0         # absolute, as written to the board
            out.append(box(x, y, text, float(str(M.G.kid(font, 'size')[1])), angle))
            continue
        else:
            continue
        out += [([comp.at(*a), comp.at(*b)], r) for a, b in lines]
    return out


def obstacles(b):
    """[(shape, gap)] that no test point label may come closer to"""
    out = []
    for ref, comp in b.comps.items():
        out += [(comp.pad_shape(p), GAP_PAD) for p in comp.fp.pads]
        out += [(s, GAP_SILK) for s in silk_of(comp)]
        if ref.startswith('H') and ref[1:].isdigit() and len(ref) == 2:        # M3 holes: the courtyard is round
            x0, y0, x1, y1 = comp.crtyd()
            out.append((([(comp.x, comp.y)], (x1 - x0) / 2), 0.0))
        elif ref != 'TL401' and not ref.startswith('TP'):     # test pads have no body: their pad and ring count
            x0, y0, x1, y1 = comp.crtyd()
            out.append((([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), 0.0))
    out += [(([p0, p1], w / 2), GAP_RF) for p0, p1, w, layer in b.rf_lines if layer == M.F]
    x0, y0, x1, y1 = L.CPL_POUR_KEEPOUT
    out.append((([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), 0.0))
    out += [(box(x, y, text, 1.0, 0), GAP_LABEL) for text, x, y in L.TEXTS]
    return [(shape, gap, M.bbox(shape, gap)) for shape, gap in out]


def candidates(b, comp, text, fixed, others):
    px, py = comp.x, comp.y
    near = [o for o in fixed if M.overlap(o[2], (px - 10, py - 10, px + 10, py + 10))]
    for reach in (NEAR, FAR):
        found = []
        for size in SIZES:
            for angle in (0, 90):
                for i in range(-70, 71):
                    for j in range(-70, 71):
                        x, y = round(px + i * 0.1, 3), round(py + j * 0.1, 3)
                        if math.hypot(x - px, y - py) > reach + 4.0:
                            continue
                        shape = box(x, y, text, size, angle)
                        own = M.shape_dist(([(px, py)], 0.0), shape)
                        if own < RING + GAP_SILK or own > reach:
                            continue
                        if any(M.shape_dist(([o], 0.0), shape) < own + MARGIN for o in others):
                            continue
                        bb = M.bbox(shape)
                        if bb[0] < GAP_EDGE or bb[1] < GAP_EDGE or bb[2] > b.W - GAP_EDGE or bb[3] > b.H - GAP_EDGE:
                            continue
                        # preference: near, large, horizontal, centred on one axis of the pad
                        cost = own + (size < 1.0) * 0.8 + (angle != 0) * 0.3 + 0.2 * min(abs(x - px), abs(y - py))
                        found.append((round(cost, 4), x, y, size, angle, shape, near))
        found.sort(key=lambda c: c[:5])
        yield found


def first_free(options, placed):
    for cost, x, y, size, angle, shape, near in options:
        bb = M.bbox(shape)
        if any(M.overlap(bb, o[2]) and M.shape_dist(shape, o[0]) < o[1] for o in near):
            continue
        if any(M.shape_dist(shape, s) < GAP_LABEL for s in placed):
            continue
        return x, y, size, angle, shape
    return None


def labels(b):
    """[(ref, net, text, x, y, size, angle)] for every test point; stops if one does not fit"""
    tps = {r: c for r, c in b.comps.items() if r.startswith('TP')}
    fixed = obstacles(b)
    nets = {r: b.net_of(r, 1) for r in tps}
    room = {}
    for ref, comp in tps.items():
        others = [(c.x, c.y) for r, c in tps.items() if r != ref]
        gen = candidates(b, comp, LABEL[nets[ref]], fixed, others)
        options = next(gen)
        if first_free(options, []) is None:
            options = next(gen)
        free = [o for o in options if first_free([o], []) is not None]
        room[ref] = free
    out, placed = {}, []
    for ref in sorted(tps, key=lambda r: (len(room[r]), r)):       # the most crowded first
        got = first_free(room[ref], placed)
        if got is None:
            raise SystemExit(f'no room for the silk label of {ref} ({LABEL[nets[ref]]})')
        x, y, size, angle, shape = got
        placed.append(shape)
        out[ref] = (ref, nets[ref], LABEL[nets[ref]], x, y, size, angle)
    return [out[r] for r in sorted(out, key=lambda r: int(r[2:]))]
