"""One PNG per copper layer of the Lite daughterboard (zone fills included) and an annotated floorplan.

    python3 kicad/tools/pcblite_layers.py      (after pcblite_kicad.sh has filled the zones)
"""
import gen_rev07_sch as G
import pcb07_check as C
import pcb07_model as M
import pcb07_render as P
import pcblite_layout as L
import pcblite_can as CAN
import pcblite_model as LM

C.PCB = LM.PRJ / f'{LM.NAME}.kicad_pcb'
NAMES = {M.F: ('layer1-top', 'L1  SIGNAL / RF'), M.I1: ('layer2-gnd', 'L2  GROUND'),
         M.I2: ('layer3', 'L3  GND / SIGNAL'), M.B: ('layer4-bottom', 'L4  SEEN FROM TOP')}
BLOCKS = [('IN PAD', 6.9, 6.6, 10.0, 22.4), ('LPF BANK  6 BRANCHES', 10.2, 1.9, 40.4, 23.1),
          ('QSD MIXER', 45.2, 1.9, 52.2, 23.1), ('LO: SI5351 / DIV 4 / SELECT', 12.0, 25.0, 46.4, 38.8),
          ('I   BASEBAND   Q', 46.8, 26.0, 58.8, 41.4), ('AK5552', 33.0, 39.4, 50.0, 54.2),
          ('5 V BOOST', 11.4, 43.0, 20.0, 54.2), ('LDO', 20.4, 45.0, 30.0, 54.2)]


def main():
    tree, pads, segs, vias, holes = C.load()
    fills = []
    for z in G.kids(tree, 'zone'):
        for fp in G.kids(z, 'filled_polygon'):
            pts = [(C.f(p[1]) - C.OX, C.f(p[2]) - C.OY) for p in G.kid(fp, 'pts')[1:]]
            fills.append((str(G.kid(fp, 'layer')[1]), pts))
    if not fills:
        raise SystemExit('zones are not filled: run pcblite_kicad.sh first')

    def draw(layer, title, scale=20):
        cv = P.Canvas(L.W + 2, L.H + 2, scale, origin=(-1, -1))
        color = P.LAYER_COLOR[layer]
        for lname, pts in fills:
            if lname == M.LAYER_NAME[layer]:
                cv.poly(pts, tuple(v * 2 // 5 for v in color))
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
            if r > 0.5:
                cv.capsule((x, y), (x, y), r, (0, 0, 0))
        cv.rect((0, 0, L.W, L.H), (230, 230, 120), 0.2)
        cv.text(title, L.W / 2, -0.4, 1.0, (255, 255, 160))
        return cv

    for layer, (name, title) in NAMES.items():
        draw(layer, title).save(LM.OUT / f'{name}.png')
    cv = draw(M.F, 'FLOORPLAN')
    for label, x0, y0, x1, y1 in BLOCKS:
        cv.rect((x0, y0, x1, y1), (255, 255, 255), 0.15)
        size = min(1.1, (x1 - x0) / (len(label) * 0.85))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        cv.poly([(cx - len(label) * 0.4 * size, cy - 0.8), (cx + len(label) * 0.4 * size, cy - 0.8),
                 (cx + len(label) * 0.4 * size, cy + 0.8), (cx - len(label) * 0.4 * size, cy + 0.8)], (0, 0, 0), 0.75)
        cv.text(label, cx, cy, size, (255, 255, 255))
    for w, h in (CAN.FRAME[:2], CAN.COVER[:2]):                 # shield frame and cover outlines
        cv.rect((CAN.CX - w / 2, CAN.CY - h / 2, CAN.CX + w / 2, CAN.CY + h / 2), (120, 255, 160), 0.12)
    cv.save(LM.OUT / 'floorplan.png')
    print('layer images written')


if __name__ == '__main__':
    main()
