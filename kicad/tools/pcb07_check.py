"""Extra checks of the generated rev 0.7 board (read back from the .kicad_pcb file itself, so that the writer is
covered too): drill spacing, copper to edge / NPTH, plane continuity, net parity with the netlist.

    python3 kicad/tools/pcb07_check.py

These are not KiCad's DRC. Zone fill is approximated on a 0.1 mm raster with 0.25 mm anti-pads.
"""
import math

import gen_rev07_sch as G
import pcb07_layout as L
import pcb07_model as M

PCB = M.PRJ / 'rig-iq-rev07.kicad_pcb'
OX = OY = 100.0
RES = 0.1


def f(v):
    return float(str(v))


def load():
    tree = G.parse(PCB.read_text())
    pads, segs, vias, holes = [], [], [], []
    for fp in G.kids(tree, 'footprint'):
        ref = next(str(p[2]) for p in G.kids(fp, 'property') if str(p[1]) == 'Reference')
        at = G.kid(fp, 'at')
        x0, y0 = f(at[1]) - OX, f(at[2]) - OY
        a = f(at[3]) if len(at) > 3 else 0.0                 # KiCad omits a zero angle when it saves
        for node in G.kids(fp, 'pad'):
            p = M.Pad(node)
            local = (p.angle - a) % 360
            dx, dy = M.rot(p.x, p.y, a)
            pts, r = p.local_shape()
            shape = []
            for px, py in pts:
                qx, qy = M.rot(px, py, local)
                rx, ry = M.rot(p.x + qx, p.y + qy, a)
                shape.append((x0 + rx, y0 + ry))
            net = G.kid(node, 'net')
            net = str(net[1]) if net else ''
            if p.drill:
                holes.append((x0 + dx, y0 + dy, max(p.drill) / 2, net, f'{ref}.{p.num}', p.type))
            if p.type != 'np_thru_hole' and p.copper:
                pads.append(((shape, r), p.layers, net, ref, p.num))
    layer_id = {v: k for k, v in M.LAYER_NAME.items()}
    for s in G.kids(tree, 'segment'):
        a, b = G.kid(s, 'start'), G.kid(s, 'end')
        segs.append((([(f(a[1]) - OX, f(a[2]) - OY), (f(b[1]) - OX, f(b[2]) - OY)], f(G.kid(s, 'width')[1]) / 2),
                     layer_id[str(G.kid(s, 'layer')[1])], str(G.kid(s, 'net')[1])))
    for v in G.kids(tree, 'via'):
        a = G.kid(v, 'at')
        vias.append((f(a[1]) - OX, f(a[2]) - OY, f(G.kid(v, 'size')[1]) / 2, f(G.kid(v, 'drill')[1]) / 2,
                     str(G.kid(v, 'net')[1])))
    return tree, pads, segs, vias, holes


def drills(vias, holes):
    out = []
    drill = [(x, y, d, f'via ({x:.2f},{y:.2f})') for x, y, _, d, _ in vias]
    drill += [(x, y, r, name) for x, y, r, _, name, _ in holes]
    drill.sort()
    for i, (x, y, r, name) in enumerate(drill):
        for x2, y2, r2, name2 in drill[i + 1:]:
            if x2 - x > 4:
                break
            if name.split('.')[0] == name2.split('.')[0] and not name.startswith('via'):
                continue
            gap = math.hypot(x2 - x, y2 - y) - r - r2
            if gap < 0.25 - 1e-3:
                out.append(f'{gap:.3f} {name} / {name2}')
    return out


def edges(pads, segs, vias, holes):
    out = []
    W, H = L.W, L.H
    items = [(s, f'track {n} {s[0][0]}') for s, _, n in segs]
    items += [(([(x, y)], r), f'via ({x:.2f},{y:.2f})') for x, y, r, _, _ in vias]
    items += [(s, f'pad {ref}.{num}') for s, _, _, ref, num in pads if not ref.startswith('J')]
    for shape, name in items:
        x0, y0, x1, y1 = M.bbox(shape)
        d = min(x0, y0, W - x1, H - y1)
        if d < 0.3 - 1e-3:
            out.append(f'edge {d:.3f} {name}')
    for x, y, r, _, hname, kind in holes:
        if kind != 'np_thru_hole':
            continue
        for shape, name in items:
            d = M.shape_dist(shape, ([(x, y)], r))
            if d < 0.2 and name != f'pad {hname}':
                out.append(f'NPTH {hname} {d:.3f} {name}')
    return out


def raster(shape, grow, mask, nx, ny, value):
    x0, y0, x1, y1 = M.bbox(shape, grow)
    for j in range(max(0, int(y0 / RES)), min(ny, int(y1 / RES) + 2)):
        for i in range(max(0, int(x0 / RES)), min(nx, int(x1 / RES) + 2)):
            if M.shape_dist(([(i * RES, j * RES)], 0), shape) < grow:
                mask[j * nx + i] = value


def plane(layer, net, polys, pads, segs, vias, terminals, any_plate=False):
    """flood fill of the zone on `layer`; returns (terminals not in the largest connected piece, pieces)"""
    nx, ny = int(L.W / RES) + 1, int(L.H / RES) + 1
    m = bytearray(nx * ny)
    for poly in polys:
        raster((poly, 0.0), 0.001, m, nx, ny, 1)
    for shape, layers, n, ref, _ in pads:
        if layer in layers and n != net:
            raster(shape, 0.25, m, nx, ny, 0)
    for shape, lay, n in segs:
        if lay == layer and n != net:
            raster(shape, 0.2, m, nx, ny, 0)
    for x, y, r, _, n in vias:
        if n != net:
            raster(([(x, y)], r), 0.2, m, nx, ny, 0)
    for shape, _, _, ref, num in pads:
        if any(ref == r and num in nums and M.LAYER_NAME[layer] in inner for r, nums, inner in L.CUTOUTS):
            raster(shape, 0.001, m, nx, ny, 0)
    comp = [0] * (nx * ny)
    sizes = [0]
    for start in range(nx * ny):
        if not m[start] or comp[start]:
            continue
        label = len(sizes)
        sizes.append(0)
        comp[start] = label
        stack = [start]
        while stack:
            c = stack.pop()
            sizes[label] += 1
            for d in (1, -1, nx, -nx):
                c2 = c + d
                if 0 <= c2 < nx * ny and m[c2] and not comp[c2]:
                    comp[c2] = label
                    stack.append(c2)
    main = max(range(len(sizes)), key=lambda k: sizes[k])
    lost = []
    for x, y, r, name in terminals:
        ring = [(x + (r + 0.05) * math.cos(a), y + (r + 0.05) * math.sin(a)) for a in
                (k * math.pi / 8 for k in range(16))] + [(x, y)]
        ok = {main} if not any_plate else {k for k in range(len(sizes)) if sizes[k] > 50}
        if not any(comp[int(round(py / RES)) * nx + int(round(px / RES))] in ok for px, py in ring):
            lost.append(f'{name} ({x:.2f},{y:.2f})')
    return lost, sum(1 for s in sizes if s > 50)


def main():
    tree, pads, segs, vias, holes = load()
    pins, _ = M.read_netlist()
    bad_nets = [f'{ref}.{num}: {net!r} != {pins.get((ref, num))!r}' for _, _, net, ref, num in pads
                if (ref, num) in pins and pins[(ref, num)] != net]
    missing = sorted({r for r, _ in pins} - {ref for _, _, _, ref, _ in pads})
    print(f'footprints {len(G.kids(tree, "footprint"))}, segments {len(segs)}, vias {len(vias)}')
    print(f'pad nets differing from the netlist: {len(bad_nets)}', bad_nets[:5])
    print(f'netlist parts without a footprint: {missing}')
    d = drills(vias, holes)
    print(f'drill-to-drill < 0.25 mm: {len(d)}', *d[:20], sep='\n  ')
    e = edges(pads, segs, vias, holes)
    print(f'copper too close to edge / NPTH: {len(e)}', *e[:20], sep='\n  ')
    whole = [(0.3, 0.3), (L.W - 0.3, 0.3), (L.W - 0.3, L.H - 0.3), (0.3, L.H - 0.3)]
    gnd = next(n for _, _, n, _, _ in pads if M.short(n) == 'GND')
    v33 = next(n for _, _, n, _, _ in pads if M.short(n) == '3V3D')
    vx0, vy0, vx1, vy1 = L.HF_VOID                 # L2 is removed under the HF through line: two plates
    in_void = lambda x, y: vy0 - 0.3 < y < vy1 + 0.3
    plates = [[(0.3, 0.3), (L.W - 0.3, 0.3), (L.W - 0.3, vy0), (0.3, vy0)],
              [(0.3, vy1), (L.W - 0.3, vy1), (L.W - 0.3, L.H - 0.3), (0.3, L.H - 0.3)]]
    term = [(x, y, r, 'GND via') for x, y, r, _, n in vias if n == gnd and not in_void(x, y)]
    lost, pieces = plane(M.I1, gnd, plates, pads, segs, vias, term, any_plate=True)   # the strip above the void is tied by its vias
    print(f'L2 ground (HF void y {vy0:.1f} to {vy1:.1f} left out; the VU voids are bays of the south edge, not islands): {pieces} piece(s) over 0.5 mm2, GND vias off the main piece: {len(lost)}', lost[:10])
    inpoly = [(x, y, r, 'via') for x, y, r, _, n in vias if n == v33 and
              any(M.inside(x, y, p) for p in L.V33_POLYS)]
    union = L.V33_POLYS
    lost, pieces = plane(M.I2, v33, union, pads, segs, vias, inpoly)
    print(f'L3 3V3D: {len(inpoly)} vias, {pieces} piece(s), vias off the main piece: {len(lost)}', lost[:20])


if __name__ == '__main__':
    main()
