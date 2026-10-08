"""Minimal KiCad .kicad_pcb reader: board outline, footprints, courtyards, holes.

Coordinates returned in KiCad board space (mm, y down).
"""
import math
import re

_TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def parse_sexp(text):
    stack = [[]]
    for tok in _TOKEN.findall(text):
        if tok == '(':
            stack.append([])
        elif tok == ')':
            node = stack.pop()
            stack[-1].append(node)
        else:
            if tok.startswith('"'):
                tok = tok[1:-1]
            stack[-1].append(tok)
    return stack[0][0]


def children(node, name):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == name]


def child(node, name):
    found = children(node, name)
    return found[0] if found else None


def _layer(node):
    lay = child(node, 'layer')
    return lay[1] if lay else None


def _xform(x0, y0, rot, lx, ly):
    t = math.radians(rot)
    return (x0 + lx * math.cos(t) + ly * math.sin(t),
            y0 - lx * math.sin(t) + ly * math.cos(t))


def _shape_points(node):
    kind = node[0]
    if kind in ('fp_line', 'fp_rect'):
        s = child(node, 'start')
        e = child(node, 'end')
        sx, sy, ex, ey = float(s[1]), float(s[2]), float(e[1]), float(e[2])
        if kind == 'fp_rect':
            return [(sx, sy), (ex, sy), (ex, ey), (sx, ey)]
        return [(sx, sy), (ex, ey)]
    if kind == 'fp_circle':
        c = child(node, 'center')
        e = child(node, 'end')
        cx, cy = float(c[1]), float(c[2])
        r = math.hypot(float(e[1]) - cx, float(e[2]) - cy)
        return [(cx - r, cy - r), (cx + r, cy + r), (cx - r, cy + r), (cx + r, cy - r)]
    if kind == 'fp_poly':
        pts = child(node, 'pts')
        return [(float(p[1]), float(p[2])) for p in children(pts, 'xy')]
    if kind == 'fp_arc':
        pts = [child(node, k) for k in ('start', 'mid', 'end')]
        return [(float(p[1]), float(p[2])) for p in pts]
    return []


def load(path):
    root = parse_sexp(open(path, encoding='utf-8').read())
    board = {'outline': None, 'footprints': []}
    for rect in children(root, 'gr_rect'):
        if _layer(rect) == 'Edge.Cuts':
            s, e = child(rect, 'start'), child(rect, 'end')
            board['outline'] = (float(s[1]), float(s[2]), float(e[1]), float(e[2]))
    for fp in children(root, 'footprint'):
        at = child(fp, 'at')
        x0, y0 = float(at[1]), float(at[2])
        rot = float(at[3]) if len(at) > 3 else 0.0
        props = {p[1]: p[2] for p in children(fp, 'property')}
        crt = []
        for kind in ('fp_line', 'fp_rect', 'fp_circle', 'fp_poly', 'fp_arc'):
            for shp in children(fp, kind):
                if _layer(shp) == 'F.CrtYd':
                    crt += [_xform(x0, y0, rot, px, py) for px, py in _shape_points(shp)]
        bbox = None
        if crt:
            xs, ys = zip(*crt)
            bbox = (min(xs), min(ys), max(xs), max(ys))
        holes = []
        for pad in children(fp, 'pad'):
            drill = child(pad, 'drill')
            if drill is None:
                continue
            pat = child(pad, 'at')
            hx, hy = _xform(x0, y0, rot, float(pat[1]), float(pat[2]))
            nums = [float(v) for v in drill[1:] if not isinstance(v, list) and v != 'oval']
            holes.append((hx, hy, max(nums) if nums else 0.0))
        board['footprints'].append({
            'ref': props.get('Reference', '?'),
            'value': props.get('Value', ''),
            'lib': fp[1],
            'x': x0, 'y': y0, 'rot': rot,
            'courtyard': bbox,
            'holes': holes,
        })
    return board


if __name__ == '__main__':
    import sys
    b = load(sys.argv[1])
    print('outline', b['outline'])
    for f in sorted(b['footprints'], key=lambda f: f['ref']):
        cy = f['courtyard']
        cys = 'None' if cy is None else '(%.2f %.2f %.2f %.2f)' % cy
        print(f"{f['ref']:6s} {f['lib'].split(':')[-1][:34]:34s} {f['x']:7.2f} {f['y']:7.2f} {f['rot']:5.0f} {cys}")
