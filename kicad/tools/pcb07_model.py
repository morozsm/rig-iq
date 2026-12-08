"""Geometry and board model for the rev 0.7 layout generator. Pure Python: no pcbnew.

Coordinates are board-local mm, origin top-left, y down (KiCad). Rotation is KiCad's (degrees, CCW on screen).
"""
import math
import pathlib
import re

import gen_rev07_sch as G
import rev07_design as D

PRJ = G.PRJ
F, I1, I2, B = 0, 1, 2, 3
LAYER_NAME = {F: 'F.Cu', I1: 'In1.Cu', I2: 'In2.Cu', B: 'B.Cu'}
ALL = frozenset((F, I1, I2, B))


def rot(x, y, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (round(x * c + y * s, 6), round(-x * s + y * c, 6))


# ------------------------------------------------------------------ shapes
# a shape is (points, radius): 1 point = disc, 2 points = capsule, >2 = filled polygon (radius 0)
def seg_pt(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def inside(x, y, poly):
    c = False
    n = len(poly)
    for k in range(n):
        (ax, ay), (bx, by) = poly[k], poly[(k + 1) % n]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            c = not c
    return c


def _edges(pts):
    if len(pts) == 1:
        return [(pts[0], pts[0])]
    if len(pts) == 2:
        return [(pts[0], pts[1])]
    return [(pts[k], pts[(k + 1) % len(pts)]) for k in range(len(pts))]


def _cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def shape_dist(a, b):
    """edge-to-edge distance of two shapes; <= 0 means they touch or overlap"""
    pa, ra = a
    pb, rb = b
    if len(pb) > 2 and inside(pa[0][0], pa[0][1], pb):
        return -1.0
    if len(pa) > 2 and inside(pb[0][0], pb[0][1], pa):
        return -1.0
    best = 1e9
    for p, q in _edges(pa):
        for r, s in _edges(pb):
            if _cross(p, q, r, s):
                return -1.0
            d = min(seg_pt(*p, *r, *s), seg_pt(*q, *r, *s), seg_pt(*r, *p, *q), seg_pt(*s, *p, *q))
            best = min(best, d)
    return best - ra - rb


def bbox(shape, grow=0.0):
    pts, r = shape
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    g = r + grow
    return (min(xs) - g, min(ys) - g, max(xs) + g, max(ys) + g)


# ------------------------------------------------------------------ copper items
class Item:
    __slots__ = ('shape', 'layers', 'net', 'kind', 'owner', 'num', 'locked')

    def __init__(self, shape, layers, net, kind, owner='', num='', locked=False):
        self.shape, self.layers, self.net = shape, frozenset(layers), net
        self.kind, self.owner, self.num, self.locked = kind, owner, num, locked


class Index:
    def __init__(self, cell=3.0):
        self.cell, self.map, self.items = cell, {}, []

    def _keys(self, bb):
        c = self.cell
        for i in range(int(bb[0] // c), int(bb[2] // c) + 1):
            for j in range(int(bb[1] // c), int(bb[3] // c) + 1):
                yield i, j

    def add(self, it):
        self.items.append(it)
        for k in self._keys(bbox(it.shape)):
            self.map.setdefault(k, []).append(it)

    def near(self, bb):
        seen = set()
        for k in self._keys(bb):
            for it in self.map.get(k, ()):
                if id(it) not in seen:
                    seen.add(id(it))
                    yield it


# ------------------------------------------------------------------ footprints
def fp_path(fpid):
    lib, name = fpid.split(':')
    base = PRJ / 'footprints' if lib == 'rig-iq' else G.SHARE / 'footprints'
    return base / (lib + '.pretty') / (name + '.kicad_mod')


def _f(v):
    return float(str(v))


class Pad:
    def __init__(self, node):
        self.num, self.type, self.shape = str(node[1]), str(node[2]), str(node[3])
        at = G.kid(node, 'at')
        self.x, self.y = _f(at[1]), _f(at[2])
        self.angle = _f(at[3]) if len(at) > 3 else 0.0
        size = G.kid(node, 'size')
        self.w, self.h = _f(size[1]), _f(size[2])
        layers = ' '.join(str(x) for x in G.kid(node, 'layers')[1:])
        self.copper = 'Cu' in layers
        self.drill = None
        d = G.kid(node, 'drill')
        if d:
            vals = [x for x in d[1:] if not isinstance(x, list) and str(x) != 'oval']
            self.drill = (_f(vals[0]), _f(vals[1]) if len(vals) > 1 else _f(vals[0])) if vals else None
        if self.type in ('thru_hole', 'np_thru_hole'):
            self.layers = ALL
        else:
            self.layers = frozenset([F] if ('F.Cu' in layers or '*.Cu' in layers) else [B])
        self.poly = None
        prim = G.kid(node, 'primitives')
        if prim:
            # conservative: the outline polygon if it is the only primitive, else the bounding box of all of them
            polys, extra = [], []
            for g in prim[1:]:
                if str(g[0]) == 'gr_poly':
                    polys.append([(_f(p[1]), _f(p[2])) for p in G.kid(g, 'pts')[1:]])
                elif str(g[0]) == 'gr_circle':
                    c, e = G.kid(g, 'center'), G.kid(g, 'end')
                    r = math.hypot(_f(e[1]) - _f(c[1]), _f(e[2]) - _f(c[2]))
                    extra += [(_f(c[1]) - r, _f(c[2]) - r), (_f(c[1]) + r, _f(c[2]) + r)]
            if len(polys) == 1 and not extra:
                self.poly = polys[0]
            else:
                pts = [p for q in polys for p in q] + extra
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                self.poly = [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))]

    def local_shape(self):
        w, h = self.w, self.h
        if self.shape == 'custom' and self.poly:
            return [(x, y) for x, y in self.poly], 0.0
        if self.shape == 'circle':
            return [(0.0, 0.0)], w / 2
        if self.shape == 'oval':
            if w >= h:
                return [(-(w - h) / 2, 0.0), ((w - h) / 2, 0.0)], h / 2
            return [(0.0, -(h - w) / 2), (0.0, (h - w) / 2)], w / 2
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.0


class Footprint:
    cache = {}

    def __init__(self, fpid):
        if fpid not in Footprint.cache:
            Footprint.cache[fpid] = G.parse(fp_path(fpid).read_text())
        self.tree = Footprint.cache[fpid]
        self.pads = [Pad(n) for n in G.kids(self.tree, 'pad')]
        # rule areas inside a footprint (U.FL: no copper under the body)
        self.keepouts = [[(_f(p[1]), _f(p[2])) for p in G.kid(G.kid(z, 'polygon'), 'pts')[1:]]
                         for z in G.kids(self.tree, 'zone') if G.kid(z, 'keepout')]
        self.courtyard = self._courtyard()

    def _courtyard(self):
        pts = []
        for node in self.tree[1:]:
            if not isinstance(node, list) or not str(node[0]).startswith('fp_'):
                continue
            if 'F.CrtYd' not in str(G.kid(node, 'layer')):
                continue
            kind = str(node[0])
            if kind in ('fp_line', 'fp_rect', 'fp_arc'):
                for k in ('start', 'end', 'mid'):
                    p = G.kid(node, k)
                    if p:
                        pts.append((_f(p[1]), _f(p[2])))
            elif kind == 'fp_circle':
                c, e = G.kid(node, 'center'), G.kid(node, 'end')
                r = math.hypot(_f(e[1]) - _f(c[1]), _f(e[2]) - _f(c[2]))
                pts += [(_f(c[1]) - r, _f(c[2]) - r), (_f(c[1]) + r, _f(c[2]) + r)]
            elif kind == 'fp_poly':
                pts += [(_f(p[1]), _f(p[2])) for p in G.kid(node, 'pts')[1:]]
        if not pts:
            for p in self.pads:
                pts += [(p.x - max(p.w, p.h) / 2, p.y - max(p.w, p.h) / 2),
                        (p.x + max(p.w, p.h) / 2, p.y + max(p.w, p.h) / 2)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return (min(xs), min(ys), max(xs), max(ys))


class Comp:
    def __init__(self, ref, fpid, value, x, y, angle, part=None):
        self.ref, self.fpid, self.value, self.x, self.y, self.angle = ref, fpid, value, x, y, angle % 360
        self.part = part
        self.fp = Footprint(fpid)

    def at(self, lx, ly):
        dx, dy = rot(lx, ly, self.angle)
        return (self.x + dx, self.y + dy)

    def crtyd(self, margin=0.0):
        x0, y0, x1, y1 = self.fp.courtyard
        pts = [self.at(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)

    def pad(self, num, index=0):
        return [p for p in self.fp.pads if p.num == str(num)][index]

    def pos(self, num, index=0):
        p = self.pad(num, index)
        return self.at(p.x, p.y)

    def pad_shape(self, p):
        pts, r = p.local_shape()
        out = []
        for x, y in pts:
            ox, oy = rot(x, y, p.angle)
            out.append(self.at(p.x + ox, p.y + oy))
        return (out, r)


def overlap(a, b):
    return a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6


# ------------------------------------------------------------------ netlist
def read_fields():
    """ref -> {symbol field: value} (footprints must carry them for schematic parity)"""
    tree = G.parse((PRJ / 'output' / 'rig-iq-rev07.net').read_text())
    out = {}
    for c in G.kids(G.kid(tree, 'components'), 'comp'):
        fields = G.kid(c, 'fields')
        out[str(G.kid(c, 'ref')[1])] = {
            str(G.kid(f, 'name')[1]): next((str(v).replace('\\"', '"') for v in f[1:] if not isinstance(v, list)), '')
            for f in G.kids(fields, 'field')} if fields else {}
    return out


def read_netlist():
    """(ref, pin) -> full net name, ref -> (sheet path uuids, symbol uuid), from the exported KiCad netlist."""
    tree = G.parse((PRJ / 'output' / 'rig-iq-rev07.net').read_text())
    comps = {}
    for c in G.kids(G.kid(tree, 'components'), 'comp'):
        ref = str(G.kid(c, 'ref')[1])
        sp = G.kid(c, 'sheetpath')
        comps[ref] = (str(G.kid(sp, 'tstamps')[1]) + str(G.kid(c, 'tstamps')[1]),
                      str(G.kid(sp, 'names')[1]))
    pins = {}
    for n in G.kids(G.kid(tree, 'nets'), 'net'):
        name = str(G.kid(n, 'name')[1])
        for node in G.kids(n, 'node'):
            pins[(str(G.kid(node, 'ref')[1]), str(G.kid(node, 'pin')[1]))] = name
    return pins, comps


def parts():
    return {p.ref: p for s in D.SHEETS for _, ps in s.groups for p in ps if p.board}


def short(net):
    return net.rsplit('/', 1)[-1]
