"""Tiny PNG renderer (standard library only) for the rev 0.7 board model. Zones are NOT filled here."""
import math
import struct
import zlib

import pcb07_model as M

FONT = {  # 3x5 glyphs, rows top to bottom, 3 bits each
    'A': '25755', 'B': '65656', 'C': '34443', 'D': '65556', 'E': '74647', 'F': '74644', 'G': '34553', 'H': '55755',
    'I': '72227', 'J': '11152', 'K': '55655', 'L': '44447', 'M': '57755', 'N': '65555', 'O': '25552', 'P': '65644',
    'Q': '25573', 'R': '65655', 'S': '34216', 'T': '72222', 'U': '55557', 'V': '55552', 'W': '55775', 'X': '55255',
    'Y': '55222', 'Z': '71247', '0': '75557', '1': '26227', '2': '61247', '3': '61216', '4': '55711', '5': '74616',
    '6': '34757', '7': '71222', '8': '75757', '9': '75716', '_': '00007', '-': '00700', '.': '00002', ':': '02020',
    '+': '02720', ' ': '00000', '/': '11244'}


class Canvas:
    def __init__(self, w_mm, h_mm, scale, bg=(18, 22, 20), origin=(0.0, 0.0)):
        self.s, self.ox, self.oy = scale, origin[0], origin[1]
        self.w, self.h = int(w_mm * scale), int(h_mm * scale)
        self.px = bytearray(bytes(bg) * (self.w * self.h))

    def _span(self, y, x0, x1, c, a):
        if y < 0 or y >= self.h:
            return
        x0, x1 = max(0, x0), min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if a >= 1:
            self.px[i:i + n * 3] = bytes(c) * n
        else:
            for k in range(i, i + n * 3, 3):
                for j in range(3):
                    self.px[k + j] = int(self.px[k + j] * (1 - a) + c[j] * a)

    def poly(self, pts, c, a=1.0):
        p = [((x - self.ox) * self.s, (y - self.oy) * self.s) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            yc = y + 0.5
            xs = []
            for k in range(len(p)):
                (ax, ay), (bx, by) = p[k], p[(k + 1) % len(p)]
                if (ay > yc) != (by > yc):
                    xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[i] - 0.5)), int(math.floor(xs[i + 1] - 0.5)), c, a)

    def capsule(self, p0, p1, r, c, a=1.0):
        s = self.s
        ax, ay = (p0[0] - self.ox) * s, (p0[1] - self.oy) * s
        bx, by = (p1[0] - self.ox) * s, (p1[1] - self.oy) * s
        rr = max(r * s, 0.6)
        for y in range(int(min(ay, by) - rr), int(max(ay, by) + rr) + 1):
            run = None
            for x in range(int(min(ax, bx) - rr), int(max(ax, bx) + rr) + 2):
                hit = M.seg_pt(x + 0.5, y + 0.5, ax, ay, bx, by) <= rr
                if hit and run is None:
                    run = x
                elif not hit and run is not None:
                    self._span(y, run, x - 1, c, a)
                    run = None

    def shape(self, shape, c, a=1.0):
        pts, r = shape
        if len(pts) > 2:
            self.poly(pts, c, a)
        else:
            self.capsule(pts[0], pts[-1], r, c, a)

    def rect(self, bb, c, w=0.08, a=1.0):
        x0, y0, x1, y1 = bb
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            self.capsule(p, q, w / 2, c, a)

    def text(self, s, x, y, size, c):
        u = size / 5
        x -= len(s) * 4 * u / 2
        y -= size / 2
        for ch in s.upper():
            g = FONT.get(ch)
            if g:
                for row, bits in enumerate(g):
                    for col in range(3):
                        if int(bits) >> (2 - col) & 1:
                            qx, qy = x + col * u, y + row * u
                            self.poly([(qx, qy), (qx + u, qy), (qx + u, qy + u), (qx, qy + u)], c)
            x += 4 * u

    def save(self, path):
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * self.w * 3:(y + 1) * self.w * 3]

        def chunk(tag, data):
            return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
        with open(path, 'wb') as f:
            f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.w, self.h, 8, 2, 0, 0, 0)) +
                    chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


LAYER_COLOR = {M.F: (214, 70, 60), M.I1: (200, 170, 50), M.I2: (60, 170, 90), M.B: (70, 110, 220)}


def render(board, path, layers, scale=12, region=None, labels=True, courtyards=True, title=''):
    """layers: draw order of copper layers; region = (x0, y0, x1, y1) for a close-up."""
    x0, y0, x1, y1 = region or (-1, -1, board.W + 1, board.H + 1)
    cv = Canvas(x1 - x0, y1 - y0, scale, origin=(x0, y0))
    cv.rect((0, 0, board.W, board.H), (230, 230, 120), 0.2)
    for n, layer in enumerate(layers):
        for it in board.items():
            if layer not in it.layers:
                continue
            c = LAYER_COLOR[layer]
            if it.kind == 'pad':
                c = (232, 190, 90) if it.net != 'GND' else (150, 135, 90)
            elif it.kind == 'via':
                c = (170, 170, 170) if it.net == 'GND' else (240, 240, 240)
            elif it.net == 'GND':
                c = tuple(v // 2 for v in c)
            cv.shape(it.shape, c, 1.0 if n == len(layers) - 1 else 0.65)
    for h in board.holes:
        cv.capsule(h[0], h[0], h[1], (0, 0, 0))
    for comp in board.comps.values():
        bottom_view = M.F not in layers
        if courtyards and not bottom_view:
            cv.rect(comp.crtyd(), (120, 120, 140), 0.05, 0.7)
        if labels and not bottom_view:
            bb = comp.crtyd()
            size = min(0.75, max(0.4, min(bb[2] - bb[0], bb[3] - bb[1]) * 0.35))
            cv.text(comp.ref, (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2, size, (255, 255, 255))
    if title:
        cv.text(title, (x0 + x1) / 2, y0 + 1.0, 1.4, (240, 240, 120))
    cv.save(path)
