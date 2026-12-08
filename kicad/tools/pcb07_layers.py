"""One PNG per copper layer of the rev 0.7 board, with the zone fills KiCad wrote into the file.

    python3 kicad/tools/pcb07_layers.py      (after pcb07_kicad.sh has filled the zones)
"""
import gen_rev07_sch as G
import pcb07_check as C
import pcb07_layout as L
import pcb07_model as M
import pcb07_render as P

NAMES = {M.F: ('layer1-top', 'L1 F.CU  SIGNAL / RF'), M.I1: ('layer2-gnd', 'L2  GROUND'),
         M.I2: ('layer3-power', 'L3  GND / 3V3D / SIGNAL'), M.B: ('layer4-bottom', 'L4 B.CU  SEEN FROM TOP')}


def main():
    tree, pads, segs, vias, holes = C.load()
    fills = []
    for z in G.kids(tree, 'zone'):
        net = G.kid(z, 'net')
        for fp in G.kids(z, 'filled_polygon'):
            pts = [(C.f(p[1]) - C.OX, C.f(p[2]) - C.OY) for p in G.kid(fp, 'pts')[1:]]
            fills.append((str(G.kid(fp, 'layer')[1]), M.short(str(net[1])), pts))
    if not fills:
        raise SystemExit('zones are not filled: run pcb07_kicad.sh first')
    for layer, (name, title) in NAMES.items():
        cv = P.Canvas(L.W + 2, L.H + 2, 14, origin=(-1, -1))
        color = P.LAYER_COLOR[layer]
        for lname, net, pts in fills:
            if lname == M.LAYER_NAME[layer]:
                cv.poly(pts, (150, 90, 140) if net == '3V3D' else tuple(v * 2 // 5 for v in color))
        for shape, lay, net in segs:
            if lay == layer:
                cv.shape(shape, color if M.short(net) != 'GND' else tuple(v * 2 // 3 for v in color))
        for shape, layers, net, _, _ in pads:
            if layer in layers:
                cv.shape(shape, (232, 190, 90))
        for x, y, r, d, _ in vias:
            cv.capsule((x, y), (x, y), r, (200, 200, 200))
            cv.capsule((x, y), (x, y), d, (0, 0, 0))
        for x, y, r, *_ in holes:
            cv.capsule((x, y), (x, y), r, (0, 0, 0))
        cv.rect((0, 0, L.W, L.H), (230, 230, 120), 0.2)
        cv.text(title, L.W / 2, 1.2, 1.5, (255, 255, 160))
        cv.save(M.PRJ / 'output' / f'{name}.png')
        print(name)


if __name__ == '__main__':
    main()
