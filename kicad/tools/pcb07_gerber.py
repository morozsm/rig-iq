"""Read the exported Gerber / Excellon files back, render them to PNG and look for DFM trouble.

This is independent of the board file and of KiCad's DRC: it only sees what the fab sees. Run with KiCad's Python
(needs shapely), after fab_export.py rev07:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        kicad/tools/pcb07_gerber.py

Writes output/gerber-*.png and output/gerber-dfm.txt. It understands what KiCad 10 writes (C, R, O, RoundRect
and outline macros, regions, linear and circular interpolation), not the whole Gerber specification.
"""
import math
import re

from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import pcb07_model as M
import pcb07_render as P

GDIR = M.PRJ / 'fab' / 'gerbers'
OUT = M.PRJ / 'output'
OX, OY = 100.0, -100.0          # board-local x = gx - OX, y = -(gy) - 100 (Gerber y points up, absolute origin)


def macro_shape(body, params):
    """evaluate an aperture macro: primitives 1 (circle), 4 (outline), 20 (line), 21 (centre rectangle)"""
    def value(expr):
        e = re.sub(r'\$(\d+)', lambda m: '(%r)' % params[int(m.group(1)) - 1], expr)
        e = e.replace('x', '*').replace('X', '*')
        assert re.fullmatch(r'[0-9eE.+\-*/() ]+', e), e
        return float(eval(e, {'__builtins__': {}}))
    out = []
    for prim in body:
        if prim.startswith('0 ') or prim == '0':
            continue
        f = [value(v) for v in prim.split(',')]
        code = int(f[0])
        if code == 1:
            s, rot = Point(f[3], f[4]).buffer(f[2] / 2), f[5] if len(f) > 5 else 0
        elif code == 4:
            n = int(f[2])
            s, rot = Polygon([(f[3 + 2 * i], f[4 + 2 * i]) for i in range(n + 1)]).buffer(0), f[5 + 2 * n]
        elif code == 20:
            s, rot = LineString([(f[3], f[4]), (f[5], f[6])]).buffer(f[2] / 2, cap_style=2), f[7]
        elif code == 21:
            s, rot = box(f[4] - f[2] / 2, f[5] - f[3] / 2, f[4] + f[2] / 2, f[5] + f[3] / 2), f[6]
        else:
            raise SystemExit('unknown macro primitive %d' % code)
        out.append(rotate(s, rot, origin=(0, 0)) if rot else s)
    return unary_union(out)


def aperture(kind, params, macros):
    if kind == 'C':
        return Point(0, 0).buffer(params[0] / 2, 32)
    if kind == 'R':
        return box(-params[0] / 2, -params[1] / 2, params[0] / 2, params[1] / 2)
    if kind == 'O':
        w, h = params[0], params[1]
        d = abs(w - h) / 2
        ends = [(-d, 0), (d, 0)] if w > h else [(0, -d), (0, d)]
        return LineString(ends).buffer(min(w, h) / 2, 32)
    if kind == 'RoundRect':
        r = params[0]
        pts = [(params[1 + 2 * i], params[2 + 2 * i]) for i in range(4)]
        return Polygon(pts).buffer(r, 16)
    return macro_shape(macros[kind], params)


def parse(path):
    """-> merged geometry (mm, Gerber coordinates) of one Gerber layer, plus the flashes"""
    text = path.read_text()
    macros = {}
    for m in re.finditer(r'%AM([^*]+)\*(.*?)%', text, re.S):
        macros[m.group(1)] = [p.strip().replace('\n', '') for p in m.group(2).split('*') if p.strip()]
    text = re.sub(r'%AM.*?%', '', text, flags=re.S)
    apertures, flashes = {}, []
    dark, clear = [], []
    geom = None
    x = y = 0.0
    current, region, contour, mode, polarity = None, False, [], 1, 'D'
    scale = 1e-6

    def flush():
        nonlocal geom, dark, clear
        if dark:
            new = unary_union(dark)
            geom = new if geom is None else unary_union([geom, new])
        if clear and geom is not None:
            geom = geom.difference(unary_union(clear))
        dark, clear = [], []

    def put(s):
        (dark if polarity == 'D' else clear).append(s)

    for token in re.findall(r'%[^%]*%|[^*%\n]+\*', text):
        if token.startswith('%'):
            body = token.strip('%').rstrip('*')
            m = re.match(r'ADD(\d+)([A-Za-z_][\w.]*)(?:,(.*))?$', body)
            if m:
                params = [float(v) for v in m.group(3).split('X')] if m.group(3) else []
                apertures[int(m.group(1))] = aperture(m.group(2), params, macros)
            elif body.startswith('LP'):
                flush()
                polarity = body[2]
            continue
        t = token.rstrip('*').strip()
        if t.startswith('G04'):
            continue
        if t in ('G36', 'G37'):
            region = t == 'G36'
            if not region and len(contour) > 2:
                put(Polygon(contour).buffer(0))
            contour = []
            continue
        g = re.match(r'G0?([123])(?!\d)', t)
        if g:
            mode = int(g.group(1))
            t = t[g.end():]
        if re.fullmatch(r'(G54)?D\d+', t) and int(t.split('D')[1]) >= 10:
            current = int(t.split('D')[1])
            continue
        m = re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0?([123])', t)
        if not m:
            continue
        nx = int(m.group(1)) * scale if m.group(1) else x
        ny = int(m.group(2)) * scale if m.group(2) else y
        op = int(m.group(5))
        if op == 1:
            pts = [(x, y), (nx, ny)]
            if mode in (2, 3):
                cx = x + (int(m.group(3)) * scale if m.group(3) else 0)
                cy = y + (int(m.group(4)) * scale if m.group(4) else 0)
                r = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                if mode == 3 and a1 <= a0:
                    a1 += 2 * math.pi
                if mode == 2 and a1 >= a0:
                    a1 -= 2 * math.pi
                pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / 24), cy + r * math.sin(a0 + (a1 - a0) * i / 24))
                       for i in range(25)]
            if region:
                contour += pts if not contour else pts[1:]
            else:
                ap = apertures[current]
                w = ap.bounds[2] - ap.bounds[0]
                put(LineString(pts).buffer(max(w, 0.001) / 2, 8) if pts[0] != pts[-1] or len(pts) > 2
                    else translate(ap, nx, ny))
        elif op == 2:
            if region and len(contour) > 2:
                put(Polygon(contour).buffer(0))
            contour = [(nx, ny)] if region else []
        else:
            put(translate(apertures[current], nx, ny))
            flashes.append((nx, ny, apertures[current]))
        x, y = nx, ny
    flush()
    return geom if geom is not None else Polygon(), flashes


def local(geom):
    """Gerber coordinates -> board-local (origin top-left, y down)"""
    from shapely.affinity import affine_transform
    return affine_transform(geom, [1, 0, 0, -1, -100.0, -100.0])


def polys(geom):
    return [g for g in getattr(geom, 'geoms', [geom]) if g.geom_type == 'Polygon' and not g.is_empty]


def draw(layers, path, region=(-1, -1, 101, 101), scale=14, title=''):
    x0, y0, x1, y1 = region
    bg = (18, 22, 20)
    cv = P.Canvas(x1 - x0, y1 - y0, scale, bg=bg, origin=(x0, y0))
    view = box(*region)
    for geom, color, alpha in layers:
        items = polys(geom.intersection(view))
        if alpha >= 1:
            for g in sorted(items, key=lambda g: -Polygon(g.exterior).area):
                cv.poly(list(g.exterior.coords), color)
                for hole in g.interiors:
                    cv.poly(list(hole.coords), bg)
        else:
            for g in items:
                cv.poly(list(g.exterior.coords), color, alpha)
    if title:
        cv.text(title, (x0 + x1) / 2, y0 + 0.8, min(1.4, (x1 - x0) / 40), (255, 255, 160))
    cv.save(path)


def thin(geom, width):
    """parts of geom narrower than `width` (morphological opening)"""
    r = width / 2 - 0.001
    rest = geom.difference(geom.buffer(-r, 4).buffer(r * 1.05, 4))
    return [g for g in polys(rest) if g.area > width * width * 0.6]


def narrow_gaps(geom, width):
    """places where two copper (or mask-opening) edges are closer than `width` (morphological closing)"""
    r = width / 2 - 0.001
    rest = geom.buffer(r, 4).buffer(-r, 4).difference(geom.buffer(0.001))
    return [g for g in polys(rest) if g.area > width * width * 0.6]


def where(gs, n=6):
    return ', '.join('(%.1f, %.1f)' % (g.centroid.x, g.centroid.y) for g in sorted(gs, key=lambda g: -g.area)[:n])


def main():
    files = {f.suffix.lower(): f for f in GDIR.iterdir()}
    names = {k: next(f for f in GDIR.iterdir() if f.name.endswith(v)) for k, v in (
        ('F.Cu', '-F_Cu.gtl'), ('In1', '-In1_Cu.g1'), ('In2', '-In2_Cu.g2'), ('B.Cu', '-B_Cu.gbl'),
        ('F.Mask', '-F_Mask.gts'), ('B.Mask', '-B_Mask.gbs'), ('F.Paste', '-F_Paste.gtp'),
        ('F.SilkS', '-F_Silkscreen.gto'), ('Edge', '-Edge_Cuts.gm1'))}
    del files
    g = {k: local(parse(f)[0]) for k, f in names.items()}
    holes = []
    for f in GDIR.glob('*.drl'):
        tools, cur = {}, None
        for line in f.read_text().splitlines():
            m = re.match(r'T(\d+)C([\d.]+)', line)
            if m:
                tools[m.group(1)] = float(m.group(2))
                continue
            m = re.match(r'T(\d+)$', line)
            if m:
                cur = m.group(1)
                continue
            m = re.match(r'X(-?[\d.]+)Y(-?[\d.]+)', line)
            if m and cur in tools:
                px, py = float(m.group(1)), float(m.group(2))
                holes.append((px - 100.0, -py - 100.0, tools[cur], 'NPTH' in f.name))
    drills = unary_union([Point(x, y).buffer(d / 2, 12) for x, y, d, _ in holes])

    rep = ['Gerber / drill files read back: %d' % len(list(GDIR.iterdir()))]
    for k, v in g.items():
        b = v.bounds if not v.is_empty else None
        rep.append('  %-8s %5d shapes  bounds %s' % (k, len(polys(v)), 'EMPTY' if b is None else
                                                    '%.1f %.1f %.1f %.1f' % b))
    outline = g['Edge'].bounds
    rep.append('  board outline %.2f x %.2f mm' % (outline[2] - outline[0], outline[3] - outline[1]))
    by = {}
    for x, y, d, npth in holes:
        by[(round(d, 3), npth)] = by.get((round(d, 3), npth), 0) + 1
    rep.append('  drills (mm: count): ' + ', '.join('%s%s: %d' % (d, ' NPTH' if n else '', c)
                                                   for (d, n), c in sorted(by.items())))
    pts = sorted(holes)
    close = []
    for i, (x, y, d, _) in enumerate(pts):
        for x2, y2, d2, _ in pts[i + 1:]:
            if x2 - x > 4:
                break
            gap = math.hypot(x2 - x, y2 - y) - (d + d2) / 2
            if 0 < gap < 0.25:
                close.append((gap, x, y))
    rep.append('  hole-to-hole under 0.25 mm: %d %s' % (len(close), ['%.3f at (%.1f, %.1f)' % c for c in close[:5]]))

    rep.append('\nDFM looks (JLC 4-layer: track / space 0.09 min, 0.127 comfortable; mask dam 0.1)')
    for k in ('F.Cu', 'In1', 'In2', 'B.Cu'):
        for w in (0.127,):
            a, b = thin(g[k], w), narrow_gaps(g[k], w)
            rep.append('  %-6s copper narrower than %.3f: %3d %s' % (k, w, len(a), where(a)))
            rep.append('  %-6s gaps narrower than %.3f:   %3d %s' % (k, w, len(b), where(b)))
    for k in ('F.Mask', 'B.Mask'):
        a = narrow_gaps(g[k], 0.10)
        rep.append('  %-6s solder dams narrower than 0.10 mm: %3d %s' % (k, len(a), where(a)))
    silk = g['F.SilkS'].intersection(g['F.Mask'])
    rep.append('  silkscreen over mask openings: %.4f mm2' % silk.area)
    paste_over = g['F.Paste'].difference(g['F.Mask'].buffer(0.02))
    rep.append('  paste outside mask openings: %.4f mm2' % paste_over.area)
    ep = box(44.4, 54.4, 47.6, 57.6)
    rep.append('  PE42540 exposed pad: copper %.2f, paste %.2f mm2 (windowpane), drills in it %d' % (
        g['F.Cu'].intersection(box(44.46, 54.46, 47.54, 57.54)).area, g['F.Paste'].intersection(ep).area,
        sum(1 for x, y, d, _ in holes if abs(x - 46) < 1.5 and abs(y - 56) < 1.5)))
    import pcb07_layout as L
    for ref in ('C401', 'C402', 'C403', 'C404', 'C405', 'C406'):
        x, y, _ = L.FIXED[ref]
        r = box(x - 0.2, y - 0.6, x + 0.2, y + 0.6)
        rep.append('  bridge site %s: paste %.3f mm2, mask opening %.3f mm2' % (
            ref, g['F.Paste'].intersection(r).area, g['F.Mask'].intersection(r).area))
    (OUT / 'gerber-dfm.txt').write_text('\n'.join(rep) + '\n')
    print('\n'.join(rep))

    mask_open = g['F.Mask']
    top = [(g['F.Cu'], (214, 90, 60), 1), (g['F.Cu'].intersection(mask_open), (232, 190, 90), 1),
           (drills, (0, 0, 0), 1), (g['F.SilkS'], (235, 235, 235), 1)]
    draw(top, OUT / 'gerber-top.png', title='GERBER  L1 COPPER, MASK OPENINGS, SILK, DRILLS')
    for k, name, color in (('In1', 'l2', (200, 170, 50)), ('In2', 'l3', (60, 170, 90)), ('B.Cu', 'l4', (70, 110, 220))):
        draw([(g[k], color, 1), (drills, (0, 0, 0), 1)], OUT / ('gerber-%s.png' % name), title='GERBER  ' + name)
    draw([(g['F.Paste'], (170, 170, 190), 1), (drills, (0, 0, 0), 1)], OUT / 'gerber-paste.png',
         title='GERBER  TOP PASTE')
    for name, region in (('coupler-ends', (36, 86, 64, 98)), ('link-vu', (76, 82, 100, 98)),
                         ('link-hf', (68, 4, 86, 20)), ('rf-core', (36, 38, 60, 78))):
        draw(top, OUT / ('gerber-%s.png' % name), region=region, scale=40, title=name)


if __name__ == '__main__':
    main()
