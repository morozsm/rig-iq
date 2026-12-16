"""rig-iq 3D-printable enclosure (base + lid) and a PCB fit-check mock.

All board geometry is read from the KiCad board file, so the enclosure follows
the PCB if parts move.  Enclosure frame: X = x_pcb - 140, Y = 128 - y_pcb
(KiCad y points down), Z up from the bottom face of the base.

Run:  python3 enclosure.py ../../kicad/rig-iq/rig-iq.kicad_pcb out/
"""
import math
import os
import sys

import cadquery as cq

import pcbparse

# ---------------------------------------------------------------- parameters
WALL = 2.2            # side wall thickness
FLOOR = 2.0           # base floor thickness
LID_T = 2.0           # lid top thickness
STANDOFF = 4.0        # board bottom above the floor (bottom-side THT pins, SMA flange)
PCB_T = 1.6
HEADROOM = 17.0       # board top to lid ceiling (standing FT50 toroid ~14-15 mm)
CORNER_R = 3.0        # outer vertical edge radius
GAP_Y = 0.5           # board edge to inner wall, front/back
FLANGE_T = 1.72       # SMA square flange thickness (sits against the inner wall)
GAP_X = 0.15          # flange to inner wall
LAP_H = 1.6           # base/lid half-lap height
LAP_IN = 1.0          # inner part of the wall that forms the lap
LAP_CLR = 0.15        # lap clearance
SEAM = 0.25           # gap between lid wall and base wall (board clamp defines Z)

# SMA (BWSMA-KE-P001): 1/4-36 thread, axis height not in the vendor sheet.
SMA_THREAD_D = 6.35
SMA_CLR = 0.4         # radial clearance
SMA_AXIS_DZ = (-0.8, 0.6)   # possible axis range relative to board top (mid-plane .. on-pad)
SMA_FLANGE = 6.5

# USB-C (HRO TYPE-C-31-M-12), receptacle face at the board edge
USB_AXIS_DZ = 1.6     # opening centre above board top
USB_HOLE = (9.6, 4.0, 1.6)        # through opening w, h, r (shell)
USB_POCKET = (12.8, 7.2, 2.6)     # outside pocket for the plug overmold
USB_WEB = 0.6                      # wall left at the pocket floor

# M3 fasteners: screw from the bottom through base standoff and PCB into a
# heat-set insert in the lid pillar.  One screw set clamps everything.
BOSS_D = 9.0          # base standoff (counterbore 6.2 leaves a 1.4 mm wall)
BOSS_FOOT_D = 13.0    # cone where the standoff meets the floor
BOSS_FOOT_H = 2.5
PILLAR_D = 8.0        # lid clamp pillar around the heat-set insert
SCREW_CLR_D = 3.4
CBORE_D = 6.2
CBORE_H = 3.2
INSERT_D = 4.0        # hole for M3 heat-set insert (OD ~4.6, L 5.7)
INSERT_DEPTH = 6.5

# LEDs: 1.75 mm clear filament pieces as light pipes, each in its own tube
# that runs from the lid top down to just above the LED.
PIPE_BORE = 1.9       # fit parameter for 1.75 filament (see rig-iq-pipe-coupon.stl)
PIPE_OD = 3.8         # tube outer diameter (0.95 mm wall); the two tubes merge (LEDs 2.6 mm apart)
PIPE_GAP = 0.6        # tube bottom above the LED top (no contact)
PIPE_RIB_DZ = 6.0     # ribs to the walls start this far above the board top
COUPON_BORES = (1.80, 1.85, 1.90, 1.95, 2.00)
# BOOT: guide tube for a pin / paper clip down to just above SW1
BOOT_BORE = 2.2
BOOT_TUBE_D = 5.0
BOOT_GAP = 1.0        # tube bottom above the switch top (PTS810 is 2.5 mm tall)
BOOT_FUNNEL = 3.6     # lead-in countersink diameter on the outer face
BOOT_FUNNEL_H = 0.7

EDGE_R = 2.0          # fillet on the lid top and base bottom perimeter
SEAM_CHAMFER = 0.5    # small chamfer on the outer seam edges
FOOT_D = 10.0
VENT_Y_MIN = -18.0     # top vents stop short of the LED labels
VENT_W = 1.6           # vent slot width
VENT_PITCH = 3.4       # slot pitch (web >= 1.8 mm so the bars actually print)
VENT_N = 3             # minimum number of top slots

# Support web: ribs under the PCB (base) and a stiffening lattice under the lid
WEB_PITCH = 13.0       # lattice pitch, ribs at +/-45 deg
WEB_T = 1.2            # rib thickness (3 perimeters)
LEDGE_W = 1.5          # ledge under the board edge (overlap with the board)
THT_KEEPOUT = 2.0      # clearance around bottom-side THT leads
LID_RIB_D = 3.0        # lid lattice depth below the ceiling
N_PINS = 4             # lid pins that hold the board down away from the screws
PIN_D = 3.5
PIN_GAP = 0.1          # pin tip above the board top
PIN_CLEAR = 2.2        # free radius on the board top around a pin
FOOT_DEPTH = 0.8
TEXT_DEPTH = 0.6
FONT = "DejaVu Sans"

# Component envelopes (height above board top) for clearance checks.
HEIGHTS = {
    'C_0603': 0.9, 'R_0603': 0.6, 'R_2512': 0.7, 'LED_0603': 0.7,
    'SOT-23': 1.3, 'SOT-353': 1.1, 'D_SOD-123': 1.35, 'D_SMF': 1.1,
    'TSSOP': 1.2, 'LGA-32': 0.9, 'SW_SPST_PTS810': 2.5,
    'USB_C': 3.3, 'PinHeader': 11.0, 'Toroid': 16.0, 'SMA': 3.25 + 0.6,
}


def height_for(lib):
    for key, h in HEIGHTS.items():
        if key in lib:
            return h
    return 0.0


# ------------------------------------------------------------------- geometry
class Layout:
    def __init__(self, pcb_path):
        self.board = pcbparse.load(pcb_path)
        x0, y0, x1, y1 = self.board['outline']
        self.cx, self.cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.bw, self.bh = x1 - x0, y1 - y0
        self.fp = {f['ref']: f for f in self.board['footprints']}
        self.z_bot = FLOOR + STANDOFF
        self.z_top = self.z_bot + PCB_T
        self.z_ceil = self.z_top + HEADROOM
        self.height = self.z_ceil + LID_T
        self.in_x = self.bw / 2 + FLANGE_T + GAP_X
        self.in_y = self.bh / 2 + GAP_Y
        self.out_x = self.in_x + WALL
        self.out_y = self.in_y + WALL
        self.z_split = self.z_top  # outer seam

    def xy(self, x, y):
        return (x - self.cx, self.cy - y)

    def ref_xy(self, ref):
        f = self.fp[ref]
        return self.xy(f['x'], f['y'])

    def mounting(self):
        return [self.ref_xy(r) for r in sorted(self.fp) if r.startswith('H')]

    def smas(self):
        """(label, side, Y) for every edge SMA; side = +1 right wall, -1 left wall."""
        out = []
        for ref, f in self.fp.items():
            if 'SMA' not in f['lib']:
                continue
            X, Y = self.xy(f['x'], f['y'])
            out.append((f['value'], 1 if X > 0 else -1, Y))
        return sorted(out)


def rounded_box(w, d, h, r):
    return cq.Workplane('XY').rect(w, d).extrude(h).edges('|Z').fillet(r)


def sma_cutter(L, side, Y):
    """Obround through-cut in the X wall covering the possible axis range."""
    r = SMA_THREAD_D / 2 + SMA_CLR
    z0 = L.z_top + SMA_AXIS_DZ[0]
    z1 = L.z_top + SMA_AXIS_DZ[1]
    x_in = side * (L.in_x - 0.5)
    length = WALL + 2.0
    wp = cq.Workplane('YZ', origin=(x_in if side > 0 else x_in - length, 0, 0))
    slot = (wp.center(Y, (z0 + z1) / 2)
            .slot2D(z1 - z0 + 2 * r, 2 * r, angle=90).extrude(length))
    return slot


def usb_cutters(L):
    X, _ = L.ref_xy('J6')
    zc = L.z_top + USB_AXIS_DZ
    y_out = -L.out_y
    w, h, r = USB_HOLE
    hole = (cq.Workplane('XZ', origin=(0, y_out + 3.0, 0))
            .center(X, zc).rect(w, h).extrude(WALL + 4.0)
            .edges('|Y').fillet(r))
    pw, ph, pr = USB_POCKET
    depth = WALL - USB_WEB
    pocket = (cq.Workplane('XZ', origin=(0, y_out + depth, 0))
              .center(X, zc).rect(pw, ph).extrude(depth + 1.0)
              .edges('|Y').fillet(pr))
    return hole.union(pocket)


def wall_cutters(L):
    cut = usb_cutters(L)
    for _, side, Y in L.smas():
        cut = cut.union(sma_cutter(L, side, Y))
    return cut


def vent_slots_top(L):
    """Slots in the lid above the 1 W termination resistors R1..R4."""
    xs = [f for r, f in L.fp.items() if r in ('R1', 'R2', 'R3', 'R4')]
    x0 = min(f['courtyard'][0] for f in xs)
    x1 = max(f['courtyard'][2] for f in xs)
    y0 = min(f['courtyard'][1] for f in xs)
    y1 = max(f['courtyard'][3] for f in xs)
    X0, Y1 = L.xy(x0, y0)
    X1, Y0 = L.xy(x1, y1)
    Y0 = max(Y0, VENT_Y_MIN)
    n = max(VENT_N, int((X1 - X0 - VENT_W) // VENT_PITCH) + 1)
    xc = (X0 + X1) / 2
    cut = None
    for i in range(n):
        X = xc + (i - (n - 1) / 2) * VENT_PITCH
        s = (cq.Workplane('XY', origin=(0, 0, L.z_ceil - 1))
             .center(X, (Y0 + Y1) / 2).slot2D(Y1 - Y0 - 1.0, VENT_W, angle=90)
             .extrude(LID_T + 2))
        cut = s if cut is None else cut.union(s)
    return cut


def vent_slots_side(L):
    """Horizontal slots in the left wall next to R1..R4 (air in low, out the top)."""
    _, Ya = L.xy(0, L.fp['R1']['courtyard'][1])
    _, Yb = L.xy(0, L.fp['R3']['courtyard'][3])
    cut = None
    for k in range(4):
        z = L.z_top + 3.0 + k * 3.2
        s = (cq.Workplane('YZ', origin=(-L.out_x - 1, 0, 0))
             .center((Ya + Yb) / 2, z).slot2D(abs(Ya - Yb) - 2, 1.6).extrude(WALL + 2))
        cut = s if cut is None else cut.union(s)
    return cut


def text_solid(L, txt, X, Y, size, halign='center', z_face=None, depth=TEXT_DEPTH):
    z_face = L.height if z_face is None else z_face
    return (cq.Workplane('XY', origin=(X, Y, z_face - depth))
            .text(txt, size, depth, font=FONT, halign=halign, valign='center',
                  kind='bold'))


LABEL_BIG = 4.5        # connector labels
LABEL_SMALL = 3.5      # TX / PWR / BOOT
LABEL_LOGO = 10.0


def label_specs(L):
    """(text, X, Y, size, halign) for every lid label."""
    specs = []
    edge = L.out_x - EDGE_R - 2.0
    for label, side, Y in L.smas():
        name = {'RXANT': 'RX ANT'}.get(label, label)
        specs.append((name, side * edge, Y, LABEL_BIG, 'right' if side > 0 else 'left'))
    (Xt, Yt), (Xp, Yp) = L.ref_xy('LED1'), L.ref_xy('LED2')
    # LEDs are only 2.6 mm apart: spread the labels up/down, TX above, PWR below
    specs.append(('TX', Xt + 2.4, Yt + 2.0, LABEL_SMALL, 'left'))
    specs.append(('PWR', Xp + 2.4, Yp - 1.0, LABEL_SMALL, 'left'))
    Xb, Yb = L.ref_xy('SW1')
    specs.append(('BOOT', Xb, Yb + 5.0, LABEL_SMALL, 'center'))
    specs.append(('RigIQ', 2.0, 6.0, LABEL_LOGO, 'center'))
    return specs


def front_labels(L):
    """Labels on the front wall of the lid (USB sits there, the top corner is taken by TX/PWR)."""
    Xu, _ = L.ref_xy('J6')
    z = (L.z_top + USB_AXIS_DZ + USB_POCKET[1] / 2 + L.height - EDGE_R) / 2
    return (cq.Workplane('XZ', origin=(0, -L.out_y + TEXT_DEPTH, 0))
            .center(Xu, z)
            .text('USB', LABEL_BIG, TEXT_DEPTH, font=FONT, halign='center',
                  valign='center', kind='bold'))


def lid_labels(L):
    out = front_labels(L)
    for txt, X, Y, size, halign in label_specs(L):
        out = out.union(text_solid(L, txt, X, Y, size, halign=halign))
    return out


def label_report(L):
    """Bounding boxes of labels: pairwise gaps and distance to the flat top edge."""
    boxes = []
    for txt, X, Y, size, halign in label_specs(L):
        bb = text_solid(L, txt, X, Y, size, halign=halign).val().BoundingBox()
        boxes.append((txt, bb.xmin, bb.ymin, bb.xmax, bb.ymax))
    lim_x, lim_y = L.out_x - EDGE_R, L.out_y - EDGE_R
    lines = []
    for txt, x0, y0, x1, y1 in boxes:
        m = min(lim_x - x1, x0 + lim_x, lim_y - y1, y0 + lim_y)
        lines.append(f"{txt:7s} x {x0:6.1f}..{x1:6.1f} y {y0:6.1f}..{y1:6.1f} edge margin {m:4.1f}")
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            gx = max(b[1] - a[3], a[1] - b[3])
            gy = max(b[2] - a[4], a[2] - b[4])
            gap = max(gx, gy)
            if gap < 1.0:
                lines.append(f"  close: {a[0]} / {b[0]} gap {gap:.2f}")
    return lines


# ------------------------------------------------------------------ web / pins
def lattice(L, z0, h, bound):
    """+/-45 deg ribs clipped to bound = (X0, Y0, X1, Y1)."""
    X0, Y0, X1, Y1 = bound
    span = math.hypot(X1 - X0, Y1 - Y0)
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    ribs = None
    n = int(span / WEB_PITCH) + 1
    for ang in (45, -45):
        for k in range(-n, n + 1):
            off = k * WEB_PITCH
            ox = cx - off * math.sin(math.radians(ang))
            oy = cy + off * math.cos(math.radians(ang))
            r = (cq.Workplane('XY', origin=(0, 0, z0))
                 .center(ox, oy).transformed(rotate=(0, 0, ang))
                 .rect(2 * span, WEB_T).extrude(h))
            ribs = r if ribs is None else ribs.union(r)
    clip = (cq.Workplane('XY', origin=(0, 0, z0 - 1))
            .center(cx, cy).rect(X1 - X0, Y1 - Y0).extrude(h + 2))
    return ribs.intersect(clip)


def bottom_keepouts(L, z0, h):
    """Volumes the base web must avoid: THT leads and SMA ground legs under the board."""
    cut = None
    for f in L.board['footprints']:
        if f['ref'].startswith(('H', 'TH')):
            continue
        for hx, hy, d in f['holes']:
            X, Y = L.xy(hx, hy)
            c = (cq.Workplane('XY', origin=(X, Y, z0 - 1))
                 .circle(d / 2 + THT_KEEPOUT).extrude(h + 2))
            cut = c if cut is None else cut.union(c)
    for _, side, Y in L.smas():
        x_edge = side * L.bw / 2
        x_in = x_edge - side * 6.0          # bottom legs run ~5 mm under the board
        x_out = side * (L.in_x + 1.0)
        c = (cq.Workplane('XY', origin=(0, 0, z0 - 1))
             .center((x_in + x_out) / 2, Y)
             .rect(abs(x_out - x_in), SMA_FLANGE + 1.5).extrude(h + 2))
        cut = c if cut is None else cut.union(c)
    return cut


def base_web(L):
    """Ribs from the floor to the board bottom: lattice + ledge along the walls."""
    z0, h = FLOOR - 0.01, L.z_bot - FLOOR + 0.01
    web = lattice(L, z0, h, (-L.bw / 2 + 1.0, -L.bh / 2 + 1.0,
                             L.bw / 2 - 1.0, L.bh / 2 - 1.0))
    ring_o = (cq.Workplane('XY', origin=(0, 0, z0))
              .rect(2 * L.in_x + 0.2, 2 * L.in_y + 0.2).extrude(h))
    ring_i = (cq.Workplane('XY', origin=(0, 0, z0 - 1))
              .rect(L.bw - 2 * LEDGE_W, L.bh - 2 * LEDGE_W).extrude(h + 2))
    web = web.union(ring_o.cut(ring_i))
    return web.cut(bottom_keepouts(L, z0, h))


def pin_spots(L):
    """Free spots on the board top, chosen far from the screws and from each other."""
    obst = []
    for f in L.board['footprints']:
        if f['courtyard'] is None or f['ref'].startswith(('H', 'TH', 'LOGO')):
            continue
        obst.append(f['courtyard'])
    holes = [(f['x'], f['y']) for f in L.board['footprints'] if f['ref'].startswith('H')]
    x0, y0, x1, y1 = L.board['outline']
    feats = [L.ref_xy('SW1'), L.ref_xy('LED1'), L.ref_xy('LED2')]
    free = []
    for xi in range(int((x0 + 4) * 2), int((x1 - 4) * 2) + 1):
        for yi in range(int((y0 + 4) * 2), int((y1 - 3) * 2) + 1):
            x, y = xi / 2, yi / 2
            if any(math.hypot(max(a - x, 0, x - c), max(b - y, 0, y - d)) < PIN_CLEAR
                   for a, b, c, d in obst):
                continue
            X, Y = L.xy(x, y)
            if any(math.hypot(X - fx, Y - fy) < 6.0 for fx, fy in feats):
                continue
            free.append((x, y))
    sup, picks = list(holes), []
    for _ in range(N_PINS):
        best = max(free, key=lambda p: min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in sup))
        picks.append(best)
        sup.append(best)
    return [L.xy(x, y) for x, y in picks]


def lid_web(L):
    """Stiffening lattice under the lid top, clear of tall parts and the vents."""
    z0 = L.z_ceil - LID_RIB_D
    web = lattice(L, z0, LID_RIB_D + 0.01,
                  (-L.in_x, -L.in_y, L.in_x, L.in_y))
    for f in L.board['footprints']:
        cy = f['courtyard']
        if cy is None or L.z_top + height_for(f['lib']) + 1.0 < z0:
            continue
        X0, Y1 = L.xy(cy[0] - 1, cy[1] - 1)
        X1, Y0 = L.xy(cy[2] + 1, cy[3] + 1)
        web = web.cut(cq.Workplane('XY', origin=(0, 0, z0 - 1))
                      .center((X0 + X1) / 2, (Y0 + Y1) / 2)
                      .rect(X1 - X0, Y1 - Y0).extrude(LID_RIB_D + 2))
    vb = vent_slots_top(L).val().BoundingBox()
    web = web.cut(cq.Workplane('XY', origin=(0, 0, z0 - 1))
                  .center((vb.xmin + vb.xmax) / 2, (vb.ymin + vb.ymax) / 2)
                  .rect(vb.xlen + 2.4, vb.ylen + 2.4).extrude(LID_RIB_D + 2))
    return web


# ----------------------------------------------------------------------- base
def make_base(L):
    lap_top = L.z_split + LAP_H
    outer = (rounded_box(2 * L.out_x, 2 * L.out_y, L.z_split, CORNER_R)
             .faces('<Z').edges().fillet(EDGE_R)
             .faces('>Z').edges().chamfer(SEAM_CHAMFER))
    inner = (cq.Workplane('XY', origin=(0, 0, FLOOR))
             .rect(2 * L.in_x, 2 * L.in_y).extrude(L.z_split)
             .edges('|Z').fillet(1.0))
    base = outer.cut(inner)
    # inner lap ring rising above the seam
    lap_outer = (cq.Workplane('XY', origin=(0, 0, L.z_split - 0.01))
                 .rect(2 * (L.in_x + LAP_IN), 2 * (L.in_y + LAP_IN))
                 .extrude(LAP_H + 0.01).edges('|Z').fillet(1.0 + LAP_IN))
    lap_inner = (cq.Workplane('XY', origin=(0, 0, L.z_split - 1))
                 .rect(2 * L.in_x, 2 * L.in_y).extrude(LAP_H + 2)
                 .edges('|Z').fillet(1.0))
    base = base.union(lap_outer.cut(lap_inner))

    # standoffs with ribs to the nearest wall
    for X, Y in L.mounting():
        boss = (cq.Workplane('XY', origin=(X, Y, FLOOR - 0.01))
                .circle(BOSS_D / 2).extrude(STANDOFF + 0.01))
        foot = cq.Workplane('XY').add(cq.Solid.makeCone(
            BOSS_FOOT_D / 2, BOSS_D / 2, BOSS_FOOT_H,
            pnt=cq.Vector(X, Y, FLOOR - 0.01)))
        base = base.union(boss).union(foot)
        dx = L.in_x - abs(X)
        dy = L.in_y - abs(Y)
        if dx < dy:
            sx = math.copysign(1, X)
            rib = (cq.Workplane('XY', origin=(0, 0, FLOOR - 0.01))
                   .center(X + sx * dx / 2, Y).rect(dx + 0.5, 1.6)
                   .extrude(STANDOFF - 1.0))
        else:
            sy = math.copysign(1, Y)
            rib = (cq.Workplane('XY', origin=(0, 0, FLOOR - 0.01))
                   .center(X, Y + sy * dy / 2).rect(1.6, dy + 0.5)
                   .extrude(STANDOFF - 1.0))
        base = base.union(rib)
        hole = (cq.Workplane('XY', origin=(X, Y, -1))
                .circle(SCREW_CLR_D / 2).extrude(L.z_bot + 2))
        cbore = (cq.Workplane('XY', origin=(X, Y, -1))
                 .circle(CBORE_D / 2).extrude(CBORE_H + 1))
        base = base.cut(hole).cut(cbore)

    web = base_web(L)
    for X, Y in L.mounting():
        web = web.cut(cq.Workplane('XY', origin=(X, Y, -1))
                      .circle(SCREW_CLR_D / 2).extrude(L.z_bot + 2))
    base = base.union(web)
    base = base.cut(wall_cutters(L))
    # rubber feet recesses
    for sx in (-1, 1):
        for sy in (-1, 1):
            X = sx * (L.out_x - FOOT_D / 2 - EDGE_R - 1.5)
            Y = sy * (L.out_y - FOOT_D / 2 - EDGE_R - 1.5)
            base = base.cut(cq.Workplane('XY', origin=(X, Y, -1))
                            .circle(FOOT_D / 2).extrude(FOOT_DEPTH + 1))
    return base


# ------------------------------------------------------------------------ lid
def make_lid(L):
    z0 = L.z_split + SEAM
    outer = (cq.Workplane('XY', origin=(0, 0, z0))
             .rect(2 * L.out_x, 2 * L.out_y).extrude(L.height - z0)
             .edges('|Z').fillet(CORNER_R)
             .faces('>Z').edges().fillet(EDGE_R)
             .faces('<Z').edges().chamfer(SEAM_CHAMFER))
    inner = (cq.Workplane('XY', origin=(0, 0, z0 - 1))
             .rect(2 * L.in_x, 2 * L.in_y).extrude(L.z_ceil - z0 + 1)
             .edges('|Z').fillet(1.0))
    lid = outer.cut(inner)
    # remove the inner part of the wall where the base lap enters
    lap = (cq.Workplane('XY', origin=(0, 0, z0 - 1))
           .rect(2 * (L.in_x + LAP_IN + LAP_CLR), 2 * (L.in_y + LAP_IN + LAP_CLR))
           .extrude(1 + (L.z_split + LAP_H + LAP_CLR) - z0)
           .edges('|Z').fillet(1.0 + LAP_IN + LAP_CLR))
    lid = lid.cut(lap)

    # pillars clamp the board at the mounting holes, M3 heat-set inserts
    for X, Y in L.mounting():
        p = (cq.Workplane('XY', origin=(X, Y, L.z_top))
             .circle(PILLAR_D / 2).extrude(L.z_ceil - L.z_top + 0.01))
        lid = lid.union(p)
        dx = L.in_x - abs(X)
        dy = L.in_y - abs(Y)
        rib_z0 = L.z_top + 6.0
        if dx < dy:
            rib = (cq.Workplane('XY', origin=(0, 0, rib_z0))
                   .center(X + math.copysign(dx / 2, X), Y).rect(dx + 0.5, 1.6)
                   .extrude(L.z_ceil - rib_z0 + 0.01))
        else:
            rib = (cq.Workplane('XY', origin=(0, 0, rib_z0))
                   .center(X, Y + math.copysign(dy / 2, Y)).rect(1.6, dy + 0.5)
                   .extrude(L.z_ceil - rib_z0 + 0.01))
        lid = lid.union(rib)
        lid = lid.cut(cq.Workplane('XY', origin=(X, Y, L.z_top - 0.1))
                      .circle(INSERT_D / 2).extrude(INSERT_DEPTH + 0.1))

    # stiffening lattice under the top and hold-down pins away from the screws
    lid = lid.union(lid_web(L))
    for X, Y in pin_spots(L):
        lid = lid.union(cq.Workplane('XY', origin=(X, Y, L.z_top + PIN_GAP))
                        .circle(PIN_D / 2).extrude(L.z_ceil - L.z_top - PIN_GAP + 0.01))
    for X, Y in L.mounting():
        lid = lid.cut(cq.Workplane('XY', origin=(X, Y, L.z_top - 0.1))
                      .circle(INSERT_D / 2).extrude(INSERT_DEPTH + 0.1))

    # light-pipe tubes for LED1/LED2: one tube per LED, ending PIPE_GAP above
    # the LED top; ribs tie the tubes to the nearby walls above the parts
    leds = [L.ref_xy('LED1'), L.ref_xy('LED2')]
    led_top = L.z_top + height_for(L.fp['LED1']['lib'])
    zc0 = led_top + PIPE_GAP
    tubes = None
    for X, Y in leds:
        t = (cq.Workplane('XY', origin=(X, Y, zc0))
             .circle(PIPE_OD / 2).extrude(L.z_ceil - zc0 + 0.01))
        tubes = t if tubes is None else tubes.union(t)
    (X1, Y1), (X2, Y2) = leds
    tubes = tubes.union(cq.Workplane('XY', origin=(0, 0, zc0))
                        .center((X1 + X2) / 2, (Y1 + Y2) / 2)
                        .rect(PIPE_OD, abs(Y1 - Y2)).extrude(L.z_ceil - zc0 + 0.01))
    rz0 = L.z_top + PIPE_RIB_DZ
    Xm, Ym = (X1 + X2) / 2, min(Y1, Y2)
    tubes = tubes.union(cq.Workplane('XY', origin=(0, 0, rz0))
                        .center((Xm - L.in_x) / 2, (Y1 + Y2) / 2)
                        .rect(Xm + L.in_x + 0.5, 1.6).extrude(L.z_ceil - rz0 + 0.01))
    tubes = tubes.union(cq.Workplane('XY', origin=(0, 0, rz0))
                        .center(Xm, (Ym - L.in_y) / 2)
                        .rect(1.6, Ym + L.in_y + 0.5).extrude(L.z_ceil - rz0 + 0.01))
    lid = lid.union(tubes)
    for X, Y in leds:
        lid = lid.cut(cq.Workplane('XY', origin=(X, Y, zc0 - 1))
                      .circle(PIPE_BORE / 2).extrude(L.height - zc0 + 2))

    # BOOT guide tube for a pin, with a lead-in funnel on the outer face
    Xb, Yb = L.ref_xy('SW1')
    zt0 = L.z_top + height_for(L.fp['SW1']['lib']) + BOOT_GAP
    lid = lid.union(cq.Workplane('XY', origin=(Xb, Yb, zt0))
                    .circle(BOOT_TUBE_D / 2).extrude(L.z_ceil - zt0 + 0.01))
    lid = lid.cut(cq.Workplane('XY', origin=(Xb, Yb, zt0 - 1))
                  .circle(BOOT_BORE / 2).extrude(L.height - zt0 + 2))
    lid = lid.cut(cq.Workplane('XY').add(cq.Solid.makeCone(
        BOOT_BORE / 2, BOOT_FUNNEL / 2 + 0.01, BOOT_FUNNEL_H + 0.01,
        pnt=cq.Vector(Xb, Yb, L.height - BOOT_FUNNEL_H), dir=cq.Vector(0, 0, 1))))

    # keep everything clear of the base lap ring (light-pipe column, ribs)
    ring_o = (cq.Workplane('XY', origin=(0, 0, z0 - 1))
              .rect(2 * (L.in_x + LAP_IN + LAP_CLR), 2 * (L.in_y + LAP_IN + LAP_CLR))
              .extrude(1 + (L.z_split + LAP_H + LAP_CLR) - z0))
    ring_i = (cq.Workplane('XY', origin=(0, 0, z0 - 2))
              .rect(2 * (L.in_x - LAP_CLR), 2 * (L.in_y - LAP_CLR))
              .extrude(LAP_H + 4).edges('|Z').fillet(1.0 - LAP_CLR))
    lid = lid.cut(ring_o.cut(ring_i))

    lid = lid.cut(wall_cutters(L))
    lid = lid.cut(vent_slots_top(L)).cut(vent_slots_side(L))
    labels = lid_labels(L)
    lid = lid.cut(labels)
    return lid, labels


def make_pipe_coupon():
    """Fit coupon for the light-pipe bore: one 3.8 mm tube per COUPON_BORES value."""
    n = len(COUPON_BORES)
    pitch = PIPE_OD + 2.0
    cpn = (cq.Workplane('XY').center((n - 1) * pitch / 2, 0)
           .rect(n * pitch + 2, 10).extrude(1.2))
    for i, d in enumerate(COUPON_BORES):
        X = i * pitch
        cpn = cpn.union(cq.Workplane('XY', origin=(X, 0, 0)).circle(PIPE_OD / 2).extrude(8.0))
        cpn = cpn.cut(cq.Workplane('XY', origin=(X, 0, -1)).circle(d / 2).extrude(10))
        cpn = cpn.cut(cq.Workplane('XY', origin=(X, -3.4, 0.6))
                      .text(f'{d:.2f}'[2:], 2.2, 1.0, font=FONT, kind='bold'))
    return cpn


# ------------------------------------------------------------------ PCB mock
def make_board_mock(L):
    """Printable stand-in for the assembled PCB: outline, holes, tall parts."""
    z = L.z_bot
    pcb = (cq.Workplane('XY', origin=(0, 0, z))
           .rect(L.bw, L.bh).extrude(PCB_T))
    for X, Y in L.mounting():
        pcb = pcb.cut(cq.Workplane('XY', origin=(X, Y, z - 1))
                      .circle(1.6).extrude(PCB_T + 2))
    # bottom-side protrusions: THT lead stubs and SMA ground legs
    for f in L.board['footprints']:
        if f['ref'].startswith(('H', 'TH')):
            continue
        for hx, hy, d in f['holes']:
            X, Y = L.xy(hx, hy)
            pcb = pcb.union(cq.Workplane('XY', origin=(X, Y, z - 1.8))
                            .circle(d / 2).extrude(1.81))
    for _, side, Y in L.smas():
        cxl = side * (L.bw / 2 - 2.7)
        for dy in (-2.55, 2.55):
            pcb = pcb.union(cq.Workplane('XY', origin=(0, 0, z - 0.8))
                            .center(cxl, Y + dy).rect(4.8, 1.2).extrude(0.81))
    zt = L.z_top
    axis = zt + sum(SMA_AXIS_DZ) / 2
    for _, side, Y in L.smas():
        edge = side * L.bw / 2
        fl = (cq.Workplane('YZ', origin=(edge if side > 0 else edge - FLANGE_T, 0, 0))
              .center(Y, axis).rect(SMA_FLANGE, SMA_FLANGE).extrude(FLANGE_T))
        th_len = 7.7
        th = (cq.Workplane('YZ', origin=(edge + FLANGE_T if side > 0
                                         else edge - FLANGE_T - th_len, 0, 0))
              .center(Y, axis).circle(SMA_THREAD_D / 2).extrude(th_len))
        pcb = pcb.union(fl).union(th)
    for f in L.board['footprints']:
        ref = f['ref']
        cy = f['courtyard']
        if cy is None or ref.startswith(('H', 'TH', 'J1', 'J2', 'J3', 'J4', 'LOGO', 'JP', 'J7')):
            continue
        h = height_for(f['lib'])
        if h <= 0:
            continue
        X0, Y1 = L.xy(cy[0], cy[1])
        X1, Y0 = L.xy(cy[2], cy[3])
        if 'Toroid' in f['lib']:
            Xc, Yc = L.ref_xy(ref)
            core = (cq.Workplane('YZ', origin=(Xc - 2.6, 0, 0))
                    .center(Yc, zt + 0.6 + 6.35).circle(6.35 + 0.5)
                    .circle(3.6 - 0.5).extrude(5.2))
            coax = (cq.Workplane('YZ', origin=(Xc - 9.5, 0, 0))
                    .center(Yc, zt + 0.6 + 6.35).circle(1.25).extrude(19.0))
            pcb = pcb.union(core).union(coax)
            continue
        if 'USB_C' in f['lib']:
            Xc, _ = L.ref_xy(ref)
            body = (cq.Workplane('XY', origin=(Xc, (Y0 + Y1) / 2 - 0.35, zt))
                    .rect(8.94, 7.3).extrude(3.26))
            pcb = pcb.union(body)
            continue
        inset = 0.4
        if X1 - X0 > 2 * inset + 0.2 and Y1 - Y0 > 2 * inset + 0.2:
            blk = (cq.Workplane('XY', origin=(0, 0, zt))
                   .center((X0 + X1) / 2, (Y0 + Y1) / 2)
                   .rect(X1 - X0 - 2 * inset, Y1 - Y0 - 2 * inset).extrude(h))
            pcb = pcb.union(blk)
    return pcb


# ------------------------------------------------------------------- checks
def clearance_report(L, lid, base):
    """Intersect every component envelope with the printed parts."""
    issues = []
    lid_s, base_s = lid.val(), base.val()
    for f in L.board['footprints']:
        cy = f['courtyard']
        h = height_for(f['lib'])
        if cy is None or h <= 0 or f['lib'].startswith('MountingHole'):
            continue
        X0, Y1 = L.xy(cy[0], cy[1])
        X1, Y0 = L.xy(cy[2], cy[3])
        if 'SMA' in f['lib']:
            continue  # flange/thread are meant to touch the wall
        env = cq.Workplane('XY', origin=(0, 0, L.z_top)).center(
            (X0 + X1) / 2, (Y0 + Y1) / 2).rect(X1 - X0, Y1 - Y0).extrude(h).val()
        for name, solid in (('lid', lid_s), ('base', base_s)):
            vol = env.intersect(solid).Volume()
            if vol > 1e-3:
                issues.append(f"{f['ref']} ({f['lib'].split(':')[-1]}, h={h}) "
                              f"overlaps {name}: {vol:.2f} mm3")
    return issues


def main():
    pcb_path = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'out'
    os.makedirs(out, exist_ok=True)
    L = Layout(pcb_path)
    base = make_base(L)
    lid, labels = make_lid(L)
    mock = make_board_mock(L)
    coupon = make_pipe_coupon()
    cq.exporters.export(coupon, os.path.join(out, 'rig-iq-pipe-coupon.stl'),
                        tolerance=0.02, angularTolerance=0.15)

    for name, obj in (('rig-iq-base', base), ('rig-iq-lid', lid),
                      ('rig-iq-lid-labels', labels), ('rig-iq-pcb-mock', mock)):
        cq.exporters.export(obj, os.path.join(out, name + '.step'))
        cq.exporters.export(obj, os.path.join(out, name + '.stl'),
                            tolerance=0.02, angularTolerance=0.15)
    # print orientation: lid top face on the bed, labels moved with it
    flip = lambda o: o.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, L.height))
    for name, obj in (('rig-iq-lid-print', lid), ('rig-iq-lid-labels-print', labels)):
        cq.exporters.export(flip(obj), os.path.join(out, name + '.stl'),
                            tolerance=0.02, angularTolerance=0.15)
    asm = (cq.Assembly()
           .add(base, name='base', color=cq.Color(0.20, 0.22, 0.25))
           .add(mock, name='pcb', color=cq.Color(0.10, 0.45, 0.20))
           .add(lid, name='lid', color=cq.Color(0.28, 0.30, 0.34))
           .add(labels, name='labels', color=cq.Color(0.95, 0.95, 0.95)))
    asm.save(os.path.join(out, 'rig-iq-assembly.step'))

    print(f"outer: {2 * L.out_x:.1f} x {2 * L.out_y:.1f} x {L.height:.1f} mm")
    print(f"inner: {2 * L.in_x:.2f} x {2 * L.in_y:.2f}, board top z={L.z_top:.2f}, "
          f"ceiling z={L.z_ceil:.2f}")
    for name, obj in (('base', base), ('lid', lid)):
        bb = obj.val().BoundingBox()
        print(f"{name}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}, "
              f"vol {obj.val().Volume() / 1000:.1f} cm3")
    for line in label_report(L):
        print('label', line)
    issues = clearance_report(L, lid, base)
    print('clearance:', 'OK' if not issues else '')
    for i in issues:
        print('  ', i)
    print(f"lid vs base: {lid.val().intersect(base.val()).Volume():.2f} mm3")
    mock_vs = [(n, mock.val().intersect(o.val()).Volume())
               for n, o in (('base', base), ('lid', lid))]
    for n, v in mock_vs:
        print(f"mock vs {n}: {v:.2f} mm3")


if __name__ == '__main__':
    main()
