"""Generate the rig-iq rev 0.7 main board layout without pcbnew.

    python3 kicad/tools/pcb07_gen.py [--no-route]

Reads rev07_design.py, the exported netlist and the KiCad footprint libraries; writes the .kicad_pcb, project net
classes, design rules, previews, BOM and CPL. Zones are written unfilled: KiCad must fill them and run the real DRC
(kicad/tools/pcb07_kicad.sh). Its own checks (pcb07 DRC-lite) cover clearance, connectivity and courtyards only.
Once the board is edited by hand in KiCad, stop using this script: it overwrites the board.
"""
import hashlib
import json
import math
import sys
import time
from array import array

import pcb07_layout as L
import pcb07_model as M
import pcb07_route as R

HV = {'ANT_HF', 'RADIO_HF', 'ANT_HF_J', 'LINK_HF'}
VU = {'ANT_VU', 'RADIO_VU', 'RADIO_VU_J', 'TAP_VU', 'FWD_VU'}
VU_THRU = {'ANT_VU', 'RADIO_VU', 'RADIO_VU_J', 'COUPON'}       # 1.05 mm to any ground copper on L1
RF = HV | VU | set(L.FENCED) | {'ISO50_1', 'ISO50_4', 'HP_C', 'HP_D', 'LP_A', 'LP_B', 'FM_N', 'BYP_LINE',
                                'LNA_CHOKE'}
KEEPSET = RF | {'FWD_HF'}                                       # nets whose L3 / L4 shadow is closed
PLANE = {'GND', '3V3D'}
POWER = {'+5V', '3V3A', 'VBUS', 'VBUS_F', '+5V_SW', '+5V_RF', '+5V_L', 'LNA_VCC', 'RLY_COIL', '3V3D', 'LNA_BIAS',
         'VDDA'}
EDGE = 0.3
MAX_PASS = 80               # negotiation passes of the router ...
MAX_ROUTE_S = 600         # all rounds together
MAX_ROUNDS = 8
STALE_ROUNDS = 4            # stop after this many rounds without improvement
HIST_DECAY = 0.6            # congestion history carried into the next round
STALL_STEPS = 20            # repair stops after this many steps without fewer open nets
MAX_REPAIR_S = 240          # ... or after this long


def extra_keep(w, y=0.0):
    """the wide HF through line (referenced to L3) keeps foreign copper 2 h away, the wide VU segments 1 h (round 4:
    the MCU corner has no room for 2 h), the 0.34 mm lines 3 h"""
    if w < 1.0:
        return 0.0
    return (L.VU_KEEP if y > 50 else L.HF_KEEP) - L.RF_KEEP


def clearance_nets(a, b):
    if a in HV or b in HV:
        return 1.0
    if (a in VU_THRU and b == 'GND') or (b in VU_THRU and a == 'GND'):
        return 1.06
    if (a in VU_THRU and b not in ('TAP_VU', 'FWD_VU')) or (b in VU_THRU and a not in ('TAP_VU', 'FWD_VU')):
        return 0.4
    if a in RF or b in RF:
        return 0.2
    return 0.15


class Board:
    W, H = L.W, L.H

    def __init__(self):
        self.pins, self.sym = M.read_netlist()
        self.parts = M.parts()
        self.comps = {}
        self.tracks, self.vias, self.holes = [], [], []
        self.index = M.Index()
        self.full = {}
        for name in self.pins.values():
            s = M.short(name)
            if self.full.setdefault(s, name) != name:
                raise SystemExit(f'ambiguous short net name {s}')
        self.log = []
        self.keepouts = []
        self.rf_lines = []                  # (p0, p1, width, layer) of the RF copper, filled by hand_route
        self.fields = M.read_fields()

    # -------------------------------------------------------------- items
    def net_of(self, ref, num):
        name = self.pins.get((ref, str(num)))
        return M.short(name) if name else ''

    def items(self):
        return self.index.items

    def add_comp(self, comp):
        self.comps[comp.ref] = comp
        self.keepouts += [[comp.at(*p) for p in poly] for poly in comp.fp.keepouts]
        for p in comp.fp.pads:
            if p.type == 'np_thru_hole':
                self.holes.append((comp.at(p.x, p.y), max(p.w, p.h) / 2))
                continue
            if not p.copper:
                continue
            net = self.net_of(comp.ref, p.num) or f'~{comp.ref}.{p.num}'
            self.index.add(M.Item(comp.pad_shape(p), p.layers, net, 'pad', comp.ref, p.num))

    def add_track(self, net, layer, width, p0, p1):
        self.tracks.append((net, layer, width, p0, p1))
        self.index.add(M.Item(([p0, p1], width / 2), [layer], net, 'track'))

    def add_via(self, net, x, y):
        self.vias.append((net, x, y))
        r = 0.225 if (x, y) in L.SMALL_VIAS else R.VIA_D / 2
        self.index.add(M.Item(([(x, y)], r), M.ALL, net, 'via'))

    def free(self, shape, layers, net, extra=0.0, smd_gap=None, ignore=()):
        """True if copper of `net` can be added there"""
        x0, y0, x1, y1 = M.bbox(shape)
        if x0 < EDGE or y0 < EDGE or x1 > self.W - EDGE or y1 > self.H - EDGE:
            return False
        for it in self.index.near(M.bbox(shape, 1.2 + extra)):
            if not (it.layers & layers):
                continue
            if smd_gap is not None and it.kind == 'pad' and len(it.layers) == 1:
                if M.shape_dist(shape, it.shape) < smd_gap:
                    return False
            if it.net == net or it.owner in ignore:
                continue
            need = clearance_nets(net, it.net)
            if it.net in RF or net in RF:
                need = max(need, extra)
            if M.shape_dist(shape, it.shape) < need - 1e-6:
                return False
        for (hx, hy), r in self.holes:
            if M.shape_dist(shape, ([(hx, hy)], r)) < 0.25:
                return False
        if M.F in layers and any(M.shape_dist(shape, (k, 0.0)) < 0.05 for k in self.keepouts):
            return False
        return True

    def launch_boxes(self):
        out = []
        for ref in L.LAUNCHES:
            c = self.comps[ref]
            pad = next(it for it in self.items() if it.owner == ref and it.num == '1')
            x0, y0, x1, y1 = M.bbox(pad.shape, L.LAUNCH_KEEP)
            out.append((max(x0, 0.0), y0, min(x1, self.W), y1))
        return out

    def rf_pads(self):
        return [it for it in self.items() if it.kind == 'pad' and it.net in KEEPSET and it.owner != 'TL401']

    def near_rf(self, x, y, margin):
        return any(M.seg_pt(x, y, *p0, *p1) < w / 2 + margin + extra_keep(w, p0[1]) for p0, p1, w, _ in self.rf_lines)

    def via_free(self, net, x, y, extra=0.0, smd_gap=0.08):
        # a foreign via cuts a hole into L2: none within 3 h of RF copper
        if net != 'GND' and self.near_rf(x, y, L.RF_KEEP + R.VIA_D / 2):
            return False
        if net != 'GND' and net not in KEEPSET:
            r = R.VIA_D / 2
            if any(x0 - r < x < x1 + r and y0 - r < y < y1 + r for x0, y0, x1, y1 in self.launch_boxes()):
                return False
            for it in self.index.near((x - 1.5, y - 1.5, x + 1.5, y + 1.5)):
                if it.kind == 'pad' and it.net in KEEPSET and it.net != net and \
                        M.shape_dist(([(x, y)], r), it.shape) < L.RF_KEEP:
                    return False
        if any(math.hypot(x - vx, y - vy) < 0.65 for _, vx, vy in self.vias):
            return False
        for it in self.index.near((x - 1.5, y - 1.5, x + 1.5, y + 1.5)):
            if it.kind == 'pad' and len(it.layers) > 1 and M.shape_dist(([(x, y)], R.VIA_D / 2), it.shape) < 0.15:
                return False
        return self.free(([(x, y)], R.VIA_D / 2), M.ALL, net, extra=extra, smd_gap=smd_gap)


# ------------------------------------------------------------------ placement
def place_fixed(b):
    for ref, (x, y, a) in L.FIXED.items():
        p = b.parts[ref]
        b.add_comp(M.Comp(ref, p.fp, p.value, x, y, a, p))
    for i, (x, y) in enumerate(L.MOUNT_M3, 1):
        c = M.Comp(f'H{i}', 'MountingHole:MountingHole_3.2mm_M3_Pad_Via', 'M3', x, y, 0)
        b.comps[c.ref] = c
        for p in c.fp.pads:
            if p.copper:
                b.index.add(M.Item(c.pad_shape(p), p.layers, 'GND', 'pad', c.ref, p.num))
    for i, (x, y) in enumerate(L.TOOLING, 1):
        b.add_comp(M.Comp(f'TH{i}', 'rig-iq:JLC_ToolingHole_1.152mm', 'tooling', x, y, 0))
    for i, (x, y) in enumerate(L.FIDUCIALS, 1):
        c = M.Comp(f'FID{i}', 'Fiducial:Fiducial_1mm_Mask2mm', 'fiducial', x, y, 0)
        b.comps[c.ref] = c
        b.index.add(M.Item(c.pad_shape(c.fp.pads[0]), c.fp.pads[0].layers, f'~FID{i}', 'pad', c.ref, '1'))
        b.keepouts.append([(x - 1.0, y - 1.0), (x + 1.0, y - 1.0), (x + 1.0, y + 1.0), (x - 1.0, y + 1.0)])


def route_corridors(b):
    out = []
    for net, layer, width, pts in L.routes():
        xy = [b.comps[p[0]].pos(p[1]) if isinstance(p[0], str) and p[0] in b.comps else p for p in pts]
        if any(isinstance(p[0], str) for p in xy):
            continue
        grow = 1.65 if net in VU_THRU else 1.2 if net in HV else 0.9 if net in L.FENCED else 0.35
        if net in VU_THRU and width >= 1.0:
            grow = 1.65 + 0.17 - width / 2       # the wide VU segments keep the old corridor (round 4): same placement
        if layer == 'F':
            out += [([a, c], width / 2 + grow) for a, c in zip(xy, xy[1:])]
    return out


def place_auto(b):
    corridors = route_corridors(b)
    corridors.append(([(L.CPL_X0 - 1, L.CPL_YM), (L.CPL_X1 + 1, L.CPL_YM)], 2.2))
    vias = [([(x, y)], 0.45) for _, x, y in L.SIGNAL_VIAS]
    boxes = [c.crtyd() for r, c in b.comps.items() if r != 'TL401']
    for anchor, refs in L.AUTO:
        for ref in refs:
            p = b.parts[ref]
            best = None
            first = None
            probe = M.Comp(ref, p.fp, p.value, 0, 0, 0, p)
            local = {a: M.Comp(ref, p.fp, p.value, 0, 0, a, p).crtyd(0.12) for a in (0, 90, 180, 270)}
            wanted = []
            for pad in probe.fp.pads:
                net = b.net_of(ref, pad.num)
                if net and net not in PLANE:
                    others = [it.shape[0][0] for it in b.items() if it.net == net and it.kind == 'pad']
                    if others:
                        wanted.append((pad, others))
            step = 0.25
            for ring in range(0, 100):
                if first is not None and ring > first + 5:
                    break
                for i in range(-ring, ring + 1):
                    for j in range(-ring, ring + 1):
                        if max(abs(i), abs(j)) != ring:
                            continue
                        x = round(round((anchor[0] + i * step) / 0.125) * 0.125, 3)
                        y = round(round((anchor[1] + j * step) / 0.125) * 0.125, 3)
                        for a, lb in local.items():
                            bb = (lb[0] + x, lb[1] + y, lb[2] + x, lb[3] + y)
                            if bb[0] < 0.5 or bb[1] < 0.5 or bb[2] > b.W - 0.5 or bb[3] > b.H - 0.5:
                                continue
                            if bb[3] > L.Y_VU - 1.0:        # nothing south of the VU strip: its nets cannot get there
                                continue
                            if any(M.overlap(bb, o) for o in boxes):
                                continue
                            rect = ([(bb[0], bb[1]), (bb[2], bb[1]), (bb[2], bb[3]), (bb[0], bb[3])], 0.0)
                            if any(M.shape_dist(rect, k) < 0 for k in corridors + vias):
                                continue
                            first = ring if first is None else first
                            cost = ring * step * 0.8
                            for pad, others in wanted:
                                dx, dy = M.rot(pad.x, pad.y, a)
                                cost += min(math.hypot(x + dx - ox, y + dy - oy) for ox, oy in others)
                            if best is None or cost < best[0]:
                                best = (cost, x, y, a)
            if best is None:
                raise SystemExit(f'no room for {ref} near {anchor}')
            comp = M.Comp(ref, p.fp, p.value, best[1], best[2], best[3], p)
            b.add_comp(comp)
            boxes.append(comp.crtyd())
    missing = set(b.parts) - set(b.comps)
    if missing:
        raise SystemExit(f'unplaced parts: {sorted(missing)}')


def hand_route(b):
    for net, layer, width, pts in L.routes():
        xy = []
        for p in pts:
            if isinstance(p[0], str):
                ref, num = p
                actual = b.net_of(ref, num)
                if actual != net:
                    raise SystemExit(f'route {net}: pad {ref}.{num} is on {actual}')
                xy.append(b.comps[ref].pos(num))
            else:
                xy.append(p)
        for a, c in zip(xy, xy[1:]):
            if math.dist(a, c) > 1e-4:
                b.add_track(net, M.F if layer == 'F' else M.B, width, a, c)
                if net in KEEPSET:
                    b.rf_lines.append((a, c, width, M.F if layer == 'F' else M.B))
    for y in (L.Y_VU, L.CPL_YT):
        b.rf_lines.append(((L.CPL_X0, y), (L.CPL_X1, y), 0.337, M.F))
    for net, x, y in L.SIGNAL_VIAS:
        b.add_via(net, x, y)


def hop_ground_vias(b):
    """one ground via beside each layer change of the LNA bypass hop"""
    for net, x, y in L.SIGNAL_VIAS:
        if net != 'BYP_LINE':
            continue
        for d, a in ((d, a) for d in (0.85, 0.9, 1.0, 1.1, 1.2) for a in range(0, 360, 10)):
            vx = round(x + d * math.cos(math.radians(a)), 3)
            vy = round(y + d * math.sin(math.radians(a)), 3)
            if b.via_free('GND', vx, vy):
                b.add_via('GND', vx, vy)
                print(f'hop ground via {d} mm from ({x}, {y})')
                break
        else:
            raise SystemExit(f'no room for a ground via beside the hop via at ({x}, {y})')


# ------------------------------------------------------------------ plane fan-out
def in_v33(x, y, margin=0.4):
    return any(M.inside(x, y, p) and min(M.seg_pt(x, y, *p[k - 1], *p[k]) for k in range(len(p))) >= margin
               for p in L.V33_POLYS)


def plane_vias(b, it, count, width, max_r=2.5):
    """add up to `count` vias with straight stubs from a SMD pad; returns number added"""
    pts = it.shape[0]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    bb = M.bbox(it.shape)
    got = []
    layer = next(iter(it.layers))
    comp = b.comps[it.owner]
    away = math.atan2(cy - comp.y, cx - comp.x)
    cands = []
    for k in range(0, int(max_r / 0.1)):
        for a in range(0, 360, 15):
            ang = away + math.radians(a)
            half = abs(math.cos(ang)) * (bb[2] - bb[0]) / 2 + abs(math.sin(ang)) * (bb[3] - bb[1]) / 2
            d = half + R.VIA_D / 2 + 0.1 + k * 0.1
            x = round(cx + d * math.cos(ang), 3)
            y = round(cy + d * math.sin(ang), 3)
            cands.append((d + 0.25 * min(a, 360 - a) / 180, x, y))
    cands.sort()
    for _, x, y in cands:
        if len(got) >= count:
            break
        if it.net == '3V3D' and not in_v33(x, y):
            continue
        if not b.via_free(it.net, x, y):
            continue
        for w in (width, 0.25, 0.2):
            if w <= width and b.free(([(cx, cy), (x, y)], w / 2), it.layers, it.net, ignore=(it.owner,) if
                                     it.owner == 'U801' and w <= 0.2 else ()):
                b.add_track(it.net, layer, w, (round(cx, 4), round(cy, 4)), (x, y))
                b.add_via(it.net, x, y)
                got.append((x, y))
                break
    return len(got)


def fanout(b):
    # 5 vias in the PE42540 exposed pad, in the gaps of the windowpane paste (as rev 0.6)
    u = b.comps['U801']
    for dx, dy in ((0, 0), (-0.9, 0), (0.9, 0), (0, -0.9), (0, 0.9)):
        b.add_via('GND', u.x + dx, u.y + dy)
    pads = [it for it in list(b.items()) if it.kind == 'pad' and it.net in PLANE and len(it.layers) == 1
            and not (it.owner == 'U801' and it.num == '33') and M.F in it.layers]
    # critical returns first: fail-safe relay (<= 5 nH), clamps, LNA, switch
    special = {'K1001': (3, 0.8), 'D1001': (3, 0.5), 'D1003': (3, 0.5), 'D1004': (3, 0.5), 'D1005': (3, 0.5),
               'D801': (2, 0.5), 'D803': (2, 0.5), 'D804': (2, 0.5), 'D805': (2, 0.5), 'D802': (2, 0.5),
               'D806': (2, 0.5), 'D807': (2, 0.5), 'D808': (2, 0.5), 'U903': (3, 0.5), 'R401': (6, 0.8),
               'R301': (4, 0.8), 'R302': (4, 0.8), 'R303': (4, 0.8), 'R304': (4, 0.8), 'J1002': (2, 0.5),
               'C501': (2, 0.4), 'C502': (2, 0.4), 'L504': (2, 0.4), 'L505': (2, 0.4), 'R801': (2, 0.4),
               'R802': (2, 0.4)}
    pads.sort(key=lambda it: (it.owner not in special, it.owner != 'U801'))
    left = []
    for it in pads:
        n, w = special.get(it.owner, (1, 0.3))
        if it.owner in ('J301', 'J302', 'J401', 'J402', 'J403', 'J404', 'J801', 'J1001'):
            n, w = 4, 0.6
        if it.owner == 'U201':
            w = 0.25
        if it.owner == 'U801' and it.net == 'GND':
            # GND pads of the LGA connect straight inward to the exposed pad
            pad = u.pad(it.num)
            c = u.pos(it.num)
            dx, dy = c[0] - u.x, c[1] - u.y
            if abs(dx) > abs(dy):
                mid = (u.x + math.copysign(1.55, dx), c[1])
            else:
                mid = (c[0], u.y + math.copysign(1.55, dy))
            end = (u.x + max(-1.4, min(1.4, mid[0] - u.x)), u.y + max(-1.4, min(1.4, mid[1] - u.y)))
            start = (round(c[0], 3), round(c[1], 3))
            mid = (round(mid[0], 3), round(mid[1], 3))
            wg = 0.3 if min(pad.w, pad.h) >= 0.2 else 0.2          # corner dummy pads stay narrow
            b.add_track('GND', M.F, wg, start, mid)
            b.add_track('GND', M.F, wg, mid,(round(end[0], 3), round(end[1], 3)))
            continue
        w = min(w, max(0.2, min(M.bbox(it.shape)[2] - M.bbox(it.shape)[0],
                                M.bbox(it.shape)[3] - M.bbox(it.shape)[1])))
        if not plane_vias(b, it, n, w):
            left.append(it)
    return left


def mcu_escape(b):
    """staggered dog-bone vias inside the LQFP body for every routed MCU signal, so the router starts from a via
    instead of fighting for the space outside the pin rows"""
    u = b.comps['U201']
    count = 0
    for num in range(1, 65):
        net = b.net_of('U201', num)
        if not net or net in PLANE or net in ('VDDA',) or net.startswith(('USB', 'OSC', 'unconnected')):
            continue
        if sum(1 for it in b.items() if it.net == net and it.kind == 'pad') < 2:
            continue
        x, y = u.pos(num)
        dx, dy = x - u.x, y - u.y
        depths = (4.4, 3.65, 2.9, 2.15) if num % 2 else (3.65, 4.4, 2.15, 2.9)
        for d in depths:
            vx, vy = (u.x + math.copysign(d, dx), y) if abs(dx) > abs(dy) else (x, u.y + math.copysign(d, dy))
            vx, vy = round(vx, 3), round(vy, 3)
            if any(math.hypot(vx - ox, vy - oy) < 0.62 for _, ox, oy in b.vias) or \
                    b.near_rf(vx, vy, L.RF_KEEP + 0.225):
                continue
            if b.free(([(vx, vy)], 0.225), M.ALL, net, smd_gap=0.1) and \
                    b.free(([(x, y), (vx, vy)], 0.1), frozenset([M.F]), net, ignore=('U201',)):
                L.SMALL_VIAS.add((vx, vy))
                b.add_track(net, M.F, 0.2, (round(x, 3), round(y, 3)), (vx, vy))
                b.add_via(net, vx, vy)
                count += 1
                break
    print(f'MCU escape: {count} dog-bone vias')


def in_gate(x, y):
    return any(x0 - 0.3 < x < x1 + 0.3 and y0 - 0.3 < y < y1 + 0.3 for _, x0, y0, x1, y1 in L.GATES)


def in_wide_corridor(y):
    return abs(y - L.Y_HF) < 3.7 or abs(y - L.Y_VU) < 3.7


def via_row(b, net, p0, p1, pitch, extra):
    d = math.dist(p0, p1)
    n = int(d / pitch)
    for k in range(n + 1):
        t = (k * pitch + (d - n * pitch) / 2) / d if d else 0
        x = round(p0[0] + (p1[0] - p0[0]) * t, 3)
        y = round(p0[1] + (p1[1] - p0[1]) * t, 3)
        if in_wide_corridor(y) and any(v[0] == net and math.hypot(v[1] - x, v[2] - y) < 0.95 for v in b.vias):
            continue          # fence rows of two neighbouring track widths meet at a step: one via of a close pair (DFM, O5)
        if not in_gate(x, y) and b.via_free(net, x, y, extra=extra, smd_gap=0.2):
            b.add_via(net, x, y)


def fences(b):
    # coupler: both sides, >= 3 gaps away from the lines
    for y in (L.Y_VU + 1.56, L.CPL_YT - 1.56):
        via_row(b, 'GND', (L.CPL_X0, y), (L.CPL_X1, y), 1.5, 0.6)
    for net, layer, width, p0, p1 in list(b.tracks):
        if net not in L.FENCED or math.dist(p0, p1) < 1.0:
            continue
        off = width / 2 + (1.09 if net in VU_THRU else 1.1 if net in HV else 0.55) + R.VIA_D / 2
        dx, dy = (p1[0] - p0[0]) / math.dist(p0, p1), (p1[1] - p0[1]) / math.dist(p0, p1)
        for side in (1, -1):
            ox, oy = -dy * off * side, dx * off * side
            via_row(b, 'GND', (p0[0] + ox, p0[1] + oy), (p1[0] + ox, p1[1] + oy), 1.8, 0.5)
    for x0, y, x1 in L.STRIP_FENCES:
        via_row(b, 'GND', (x0, y), (x1, y), 1.5, 0.6)
    hf_fence_gaps(b)


def hf_fence_gaps(b, max_gap=3.0):
    """ground via fence of the wide HF line: pitch at most `max_gap` wherever a via can stand (review N2). Where a
    branch leaves the line (T302 tap, R306 / R307) the 1.0 mm clearance leaves wider gaps; those are reported.
    The same for the wide VU segments (round 4): left of the coupler (x 5 to VU_XL) and right of it (VU_XR to 95)."""
    for name, y0, x0, x1, skip in (('HF', L.Y_HF, 5.0, L.W - 5.0, (42.0, 62.0)),
                                   ('VU left', L.Y_VU, 5.0, L.VU_XL[0], None),
                                   ('VU right', L.Y_VU, L.VU_XR[1], L.W - 5.0, None)):
        for side in (-1, 1):
            stuck = set()
            for _ in range(60):
                band = sorted(x for _, x, y in b.vias if abs(abs(y - y0) - 2.3) < 0.5 and (y - y0) * side > 0
                              and x0 < x < x1)
                gaps = [(a, c) for a, c in zip(band, band[1:])
                        if c - a > max_gap and not (skip and skip[0] < a and c < skip[1]) and (a, c) not in stuck]
                if not gaps:
                    break
                a, c = gaps[0]
                for dx in (max_gap - 0.05 - 0.1 * k for k in range(24)):
                    spot = next(((round(a + dx, 3), round(y0 + side * off, 3)) for off in (2.325, 2.4, 2.5, 2.2)
                                 if b.via_free('GND', round(a + dx, 3), round(y0 + side * off, 3), extra=0.5, smd_gap=0.2)),
                                None)
                    if spot:
                        b.add_via('GND', *spot)
                        break
                else:
                    stuck.add((a, c))
            for a, c in sorted(stuck):
                print(f'{name} fence: gap of {c - a:.2f} mm from x {a:.2f} to {c:.2f} (side {side:+d}) left open')


def stitching(b, pitch=2.5):
    boxes = [c.crtyd() for r, c in b.comps.items() if r.startswith(('J', 'H', 'T', 'K', 'SW', 'Y'))]
    y = 1.2
    while y < b.H - 1:
        x = 1.2
        while x < b.W - 1:
            if not any(bx[0] < x < bx[2] and bx[1] < y < bx[3] for bx in boxes) and \
                    not (L.CPL_X0 - 1 < x < L.CPL_X1 + 1 and abs(y - L.CPL_YM) < 2.2) and \
                    not in_gate(x, y) and b.via_free('GND', round(x, 3), round(y, 3), extra=0.7, smd_gap=0.35):
                if b.free(([(x, y)], R.VIA_D / 2 + 0.2), M.ALL, 'GND'):
                    b.add_via('GND', round(x, 3), round(y, 3))
            x += pitch
        y += pitch


# ------------------------------------------------------------------ connectivity
def groups_of(b, net, items=None):
    """connected groups of copper items of one net (planes join their vias)"""
    items = items if items is not None else [it for it in b.items() if it.net == net]
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    boxes = [M.bbox(it.shape, 0.001) for it in items]
    order = sorted(range(len(items)), key=lambda i: boxes[i][0])
    for a, i in enumerate(order):
        for j in order[a + 1:]:
            if boxes[j][0] > boxes[i][2]:
                break
            if boxes[j][1] > boxes[i][3] or boxes[i][1] > boxes[j][3]:
                continue
            if items[i].layers & items[j].layers and find(i) != find(j) and \
                    M.shape_dist(items[i].shape, items[j].shape) <= 0.001:
                parent[find(i)] = find(j)
    if net in PLANE:
        plane = []
        for i, it in enumerate(items):
            if len(it.layers) > 1:
                x, y = it.shape[0][0]
                if net == 'GND' or in_v33(x, y, 0.0):
                    plane.append(i)
        for i in plane[1:]:
            parent[find(i)] = find(plane[0])
    out = {}
    for i, it in enumerate(items):
        out.setdefault(find(i), []).append(it)
    # multiple pads with one number inside one footprint are the same terminal (USB shield, SMA ground legs)
    return list(out.values())


# ------------------------------------------------------------------ autorouting
def heatmap(b, gr):
    """output/route-congestion.png: where nets fought over cells (router history cost)"""
    import pcb07_render as P
    cv = P.Canvas(b.W, b.H, 10)
    for j in range(gr.ny):
        for i in range(gr.nx):
            h = gr.hist[j * gr.nx + i]
            if h:
                x, y = i * R.PITCH, j * R.PITCH
                v = min(255, int(40 + h * 12))
                cv.poly([(x, y), (x + R.PITCH, y), (x + R.PITCH, y + R.PITCH), (x, y + R.PITCH)], (v, v // 3, 30))
    for it in b.items():
        if it.kind == 'pad':
            cv.shape(it.shape, (110, 110, 120), 0.6)
    for p0, p1, w, _ in b.rf_lines:
        cv.capsule(p0, p1, w / 2, (80, 200, 220))
    cv.save(M.PRJ / 'output' / 'route-congestion.png')


def net_clearance_for_grid(item, kind):
    net = item.net
    if net in HV:
        return 1.008
    if net in VU_THRU and item.kind == 'pad':
        return 0.408
    if net in RF:
        return 0.45 if item.kind != 'pad' else 0.258
    return 0.158          # 8 um margin: a diagonal step passes closer to a corner than its end points


def autoroute(b, failed_fanout):
    t0 = time.time()
    widths = (0.15, 0.2, 0.35)
    gr = R.Grids(b.W, b.H, widths, net_clearance_for_grid)
    ids = {}
    for it in b.items():
        ids.setdefault(it.net, len(ids) + 1)
    for it in b.items():
        gr.add_fixed(it, ids[it.net])
    for (hx, hy), r in b.holes:
        gr.block(([(hx, hy)], r), 0.55, ('t', 'v'))
    for edge in (((0, 0), (b.W, 0)), ((b.W, 0), (b.W, b.H)), ((b.W, b.H), (0, b.H)), ((0, b.H), (0, 0))):
        gr.block((list(edge), 0.0), 0.65, ('t', 'v'))
    for poly in b.keepouts:
        gr.block((poly, 0.0), 0.32, ('v',))
        gr.block((poly, 0.0), 0.2, ('t',), layers=(M.F,))
    # no router vias or tracks around the coupler, no router vias next to existing vias (drill spacing)
    gr.block(([(L.CPL_X0 - 0.5, L.CPL_YM), (L.CPL_X1 + 0.5, L.CPL_YM)], 0.0), 2.2, ('v',))
    for _, x, y in b.vias:
        gr.block(([(x, y)], 0.0), 0.66, ('v',))
    # no via on any SMD pad, own net included
    for it in b.items():
        if it.kind == 'pad':
            gr.block(it.shape, R.VIA_D / 2 + 0.08, ('v',))
    # tracks may use L3 only where it is ground fill, so that they cannot cut up the 3V3D plane
    deny = bytearray(gr.n)
    for poly in L.V33_POLYS:
        for c in R.cells_near((poly, 0.0), 0.3, gr.nx, gr.ny):
            deny[c] = 1
    # RF shadow: nothing on L3, nothing on L4 outside the gates, no via, within RF_KEEP of RF copper. The distance
    # is edge to edge, so the closed cells depend on the width of the track being routed.
    gate = bytearray(gr.n)
    for _, x0, y0, x1, y1 in L.GATES:
        for c in R.cells_near(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), 0.001, gr.nx, gr.ny):
            gate[c] = 1
    deny_for = {}
    for width in widths:
        deny3 = bytearray(deny)
        shadow_b = bytearray(gr.n)
        for p0, p1, w, layer in b.rf_lines:
            for c in R.cells_near(([p0, p1], 0.0), w / 2 + L.RF_KEEP + extra_keep(w, p0[1]) + width / 2 + 0.005, gr.nx, gr.ny):
                deny3[c] = 1
            if layer == M.F:
                # L4 sits behind the solid L3: the wide VU segments (1 h on L3) keep only the 3 h rule of the narrow lines there
                d4 = w / 2 + L.RF_KEEP + (extra_keep(w, p0[1]) if p0[1] < 50 else 0.0) + width / 2 + 0.005
                for c in R.cells_near(([p0, p1], 0.0), d4, gr.nx, gr.ny):
                    shadow_b[c] = 1
        shadow_gated = bytearray(0 if gate[c] else shadow_b[c] for c in range(gr.n))
        for x0, y0, x1, y1 in b.launch_boxes():
            for c in R.cells_near(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), width / 2 + 0.005, gr.nx, gr.ny):
                deny3[c] = shadow_b[c] = shadow_gated[c] = 1
        deny_for[True, width] = [None, shadow_gated, deny3]
        deny_for[False, width] = [None, shadow_b, deny3]
    for p0, p1, w, layer in b.rf_lines:
        gr.block(([p0, p1], 0.0), w / 2 + L.RF_KEEP + extra_keep(w, p0[1]) + R.VIA_D / 2, ('v',))
    for x0, y0, x1, y1 in b.launch_boxes():
        gr.block(([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.0), R.VIA_D / 2, ('v',))
    for it in b.rf_pads():
        gr.block(it.shape, L.RF_KEEP + R.VIA_D / 2, ('v',))
    print(f'  grids built in {time.time() - t0:.0f} s')

    def cells_of(items, width, nid):
        out = []
        for it in items:
            shape = it.shape
            inner = None
            if it.kind == 'pad' and len(shape[0]) == 4:
                x0, y0, x1, y1 = M.bbox(shape)
                d = min(0.075, 0.075 * min(x1 - x0, y1 - y0))
                inner = (x0 + d, y0 + d, x1 - d, y1 - d)
            for li, layer in enumerate(R.LAYERS):
                if layer not in it.layers:
                    continue
                g = gr.fixed[(('t', width), layer)]
                for c in R.cells_near(shape, 0.001, gr.nx, gr.ny):
                    if inner and not (inner[0] <= (c % gr.nx) * R.PITCH <= inner[2]
                                      and inner[1] <= (c // gr.nx) * R.PITCH <= inner[3]):
                        continue
                    if g[c] in (0, nid):
                        out.append(c + li * gr.n)
        return out

    jobs = []
    for it in failed_fanout:
        # some of these pads were already connected by a hand-routed escape
        if it.net == 'GND' and any(it in g and any(i.kind == 'via' for i in g) for g in
               groups_of(b, it.net, [i for i in b.items() if i.net == it.net and (i.kind != 'via' or
                         M.shape_dist(i.shape, it.shape) < 2.0)])):
            continue
        if it.net == '3V3D' and any(it in g and any(len(i.layers) > 1 and in_v33(*i.shape[0][0], 0.0) for i in g)
                                    for g in groups_of(b, it.net)):
            continue
        jobs.append((0.0, 'plane', it.net, it))
    nets = sorted({it.net for it in b.items() if not it.net.startswith('~') and it.net != 'GND'
                   and not it.net.startswith('unconnected')})
    for net in nets:
        if net == '3V3D':
            continue
        pads = [it.shape[0][0] for it in b.items() if it.net == net and it.kind == 'pad']
        if len(groups_of(b, net)) < 2:
            continue
        xs, ys = [p[0] for p in pads], [p[1] for p in pads]
        size = (max(xs) - min(xs)) + (max(ys) - min(ys))
        key = 1.0 + size
        if net.startswith('OSC'):
            key = 0.1
        jobs.append((key, 'net', net, None))
    # 3V3D pads outside the L3 area, or whose via failed, are routed to a plane via
    for group in groups_of(b, '3V3D'):
        if not any(len(i.layers) > 1 and in_v33(*i.shape[0][0], 0.0) for i in group):
            pad = next(i for i in group if i.kind == 'pad')
            if pad not in failed_fanout:
                jobs.append((500.0, 'plane', '3V3D', pad))
    jobs.sort(key=lambda j: j[0])

    routed = {}       # job key -> (items, undo)
    incomplete = set()
    fine = []                 # non-empty: 0.15 mm tracks may be used as the last resort

    goal_gnd = bytearray([1]) * gr.n
    goal_v33 = bytearray(in_v33((c % gr.nx) * R.PITCH, (c // gr.nx) * R.PITCH) for c in range(gr.n))

    def route_job(job, penalty):
        _, kind, net, pad = job
        nid = ids[net]
        want = 0.35 if net in POWER or net in RF else 0.2
        partial = None
        for width in ((want, 0.2) if want != 0.2 else (0.2,)) + ((0.15,) if fine else ()):
            made = []
            if kind == 'plane':
                goal = goal_gnd if net == 'GND' else goal_v33
                own = [it for it in b.items() if it.net == net and (it.kind != 'via' or net != 'GND')]
                group = next(g for g in groups_of(b, net, own) if pad in g) if net != 'GND' else [pad]
                src = cells_of(group, width, nid)
                path = R.search(gr, nid, width, src, set(), via_goal=goal, penalty=penalty,
                                deny=deny_for[net in L.GATE_NETS, width]) if src else None
                if path is None:
                    continue
                made = R.path_to_items(gr, path, width, net)
                c = path[-1] % gr.n
                p = (round((c % gr.nx) * R.PITCH, 4), round((c // gr.nx) * R.PITCH, 4))
                made.append(M.Item(([p], R.VIA_D / 2), M.ALL, net, 'via'))
                return made
            base = [it for it in b.items() if it.net == net]
            stuck = []                    # items of groups that could not be reached at this width
            for _ in range(80):
                groups = groups_of(b, net, base + made)
                open_groups = [g for g in groups if not any(i in stuck for i in g)]
                if len(groups) < 2 or not open_groups:
                    break
                src_group = min(open_groups, key=len)
                src = cells_of(src_group, width, nid)
                tgt = set()
                for g in groups:
                    if g is not src_group:
                        tgt.update(cells_of(g, width, nid))
                path = R.search(gr, nid, width, src, tgt, penalty=penalty,
                                deny=deny_for[net in L.GATE_NETS, width]) if src and tgt else None
                new = R.path_to_items(gr, path, width, net) if path else []
                if not new:
                    stuck += src_group
                    continue
                made += new
            if not stuck:
                return made
            partial = made if partial is None or len(made) > len(partial) else partial
        if penalty is not None and kind == 'net' and partial:
            incomplete.add((kind, net, id(pad)))
            return partial
        return None

    def overlaps():
        """{job key: set of job keys it violates clearance with}, plus the pairs of items that fight"""
        index = M.Index(2.0)
        owner = {}
        for key, (items, _) in routed.items():
            for it in items:
                owner[id(it)] = key
                index.add(it)
        out, fights = {}, []
        pos = {id(it): n for n, it in enumerate(index.items)}    # not id(): runs must be reproducible
        for a in index.items:
            for o in index.near(M.bbox(a.shape, 0.2)):
                if pos[id(o)] <= pos[id(a)] or o.net == a.net or not (a.layers & o.layers):
                    continue
                if M.shape_dist(a.shape, o.shape) < clearance_nets(a.net, o.net) - 1e-6:
                    out.setdefault(owner[id(a)], set()).add(owner[id(o)])
                    out.setdefault(owner[id(o)], set()).add(owner[id(a)])
                    fights.append((a, o))
        return out, fights

    keymap = {(j[1], j[2], id(j[3])): j for j in jobs}
    order = list(keymap)

    def is_open():
        return [k for k in order if k not in routed or k in incomplete]

    def take_out(key):
        if key in routed:
            gr.unstamp(routed.pop(key)[1])
        incomplete.discard(key)

    def put(key, price):
        take_out(key)
        made = route_job(keymap[key], price)
        if made is not None:
            routed[key] = (made, gr.stamp(made))
        return made is not None and key not in incomplete

    def crossed(key):
        mine = routed[key][0]
        out = set()
        for other, (items, _) in routed.items():
            if other != key and any(a.net != o.net and a.layers & o.layers and
                                    M.overlap(M.bbox(a.shape, 0.2), M.bbox(o.shape)) and
                                    M.shape_dist(a.shape, o.shape) < clearance_nets(a.net, o.net) - 1e-6
                                    for a in mine for o in items):
                out.add(other)
        return sorted(out, key=order.index)

    def snapshot():
        return {k: (v[0], k in incomplete) for k, v in routed.items()}

    def restore(snap):
        for k in list(routed):
            take_out(k)
        for k, (items, partial) in snap.items():
            routed[k] = (items, gr.stamp(items))
            if partial:
                incomplete.add(k)

    # rounds of negotiation + repair. A later round starts from the best solution so far and keeps the congestion
    # history, so the contested places stay expensive.
    champion, champion_open, stale, rnd = None, len(order) + 1, 0, 0
    while champion_open and rnd < MAX_ROUNDS and stale < STALE_ROUNDS and time.time() - t0 < MAX_ROUTE_S:
        rnd += 1
        todo = is_open()
        price = 3.0 if rnd == 1 else 6.0
        fine.clear()
        print(f'  round {rnd}: {len(todo)} jobs to route', flush=True)
        for npass in range(1, (MAX_PASS if rnd == 1 else MAX_PASS // 2) + 1):
            for key in todo:
                if key in routed:
                    gr.unstamp(routed.pop(key)[1])
                incomplete.discard(key)
                job = keymap[key]
                made = route_job(job, price)
                if made is not None:
                    routed[key] = (made, gr.stamp(made))
            clash, fights = overlaps()
            if npass % 10 == 0 or not clash:
                print(f'  pass {npass}: {len(clash)} jobs still overlap ({len(fights)} item pairs), '
                      f'{time.time() - t0:.0f} s', flush=True)
            if not clash or time.time() - t0 > MAX_ROUTE_S:
                break
            # the cells that were fought over cost more from now on
            marked = set()
            for x, y in fights:
                small = x if x.kind == 'via' else y
                marked.update(R.cells_near(small.shape, 0.2, gr.nx, gr.ny) if small.kind == 'via' else
                              [c for c in R.cells_near(small.shape, 0.2, gr.nx, gr.ny)
                               if M.shape_dist(([((c % gr.nx) * R.PITCH, (c // gr.nx) * R.PITCH)], 0),
                                               (x if small is y else y).shape) < 0.45])
            for c in marked:
                gr.hist[c] = min(gr.hist[c] + 1.0, 60.0)
            price = min(price * 1.6, 150.0)
            todo = [k for k in order if k in clash]
        # whatever still overlaps: take the worst offender out until clean, then try it once more without sharing
        dropped = []
        clash, _ = overlaps()
        while clash:
            worst = max(clash, key=lambda k: (len(clash[k]), k[1]))
            gr.unstamp(routed.pop(worst)[1])
            dropped.append(worst)
            clash, _ = overlaps()
        for key in dropped:
            incomplete.discard(key)
            made = route_job(keymap[key], None)
            if made is not None:
                routed[key] = (made, gr.stamp(made))
        steps, turn, stall = 0, 0, 0
        best, started = len(is_open()), time.time()
        print(f'  repair: {len(is_open())} nets open', flush=True)
        while is_open() and stall < STALL_STEPS and time.time() - started < MAX_REPAIR_S:
            steps += 1
            stall += 1
            if stall > 4 and not fine:
                fine.append(True)
            open_now = is_open()
            target = open_now[turn % len(open_now)]
            before = {k: (v[0], k in incomplete) for k, v in routed.items()}
            price = (4.0, 12.0, 30.0, 8.0, 60.0)[steps % 5]
            ok = True
            if not put(target, None):
                take_out(target)
                put(target, price)
            if target not in routed:
                ok = False
            else:
                victims = crossed(target)
                for v in victims:
                    take_out(v)
                for v in victims:
                    if not put(v, None):
                        take_out(v)
                        put(v, price)
                        if v in routed:
                            second = [w for w in crossed(v) if w != target]
                            for w in second:
                                take_out(w)
                            for w in second:
                                if not put(w, None):
                                    take_out(w)
                            if v in routed and target in crossed(v):
                                take_out(v)
            if not ok or len(is_open()) > len(open_now):
                for k in list(routed):
                    take_out(k)
                for k, (items, partial) in before.items():
                    routed[k] = (items, gr.stamp(items))
                    if partial:
                        incomplete.add(k)
                turn += 1
            if not ok or len(is_open()) >= len(open_now):
                turn += 1
                # the neighbourhood of the stuck net gets more expensive for everybody else
                for it in (routed[target][0] if target in routed else []):
                    for c in R.cells_near(it.shape, 0.4, gr.nx, gr.ny):
                        gr.hist[c] = min(gr.hist[c] + 0.4, 40.0)
            if len(is_open()) < best:
                best, stall = len(is_open()), 0
            if steps % 5 == 0 or len(is_open()) < len(open_now):
                print(f'  repair step {steps}: open: ' + ', '.join(
                    f'{keymap[k][2]}' + (f' {keymap[k][3].owner}.{keymap[k][3].num}' if keymap[k][3] else '')
                    for k in is_open()) + f', {time.time() - t0:.0f} s', flush=True)
        print(f'  repair: {len(is_open())} nets open after {steps} steps', flush=True)
        if len(is_open()) < champion_open:
            champion, champion_open, stale = snapshot(), len(is_open()), 0
        else:
            stale += 1
        gr.hist = array('f', [h * HIST_DECAY for h in gr.hist])
    restore(champion)
    print(f'  best of {rnd} rounds: {champion_open} nets open', flush=True)
    for k in is_open():
        net = keymap[k][2]
        ends = [f'{i.owner}.{i.num} ({i.shape[0][0][0]:.2f}, {i.shape[0][0][1]:.2f})'
                for i in b.items() if i.net == net and i.kind == 'pad']
        print(f'  OPEN {net}: {", ".join(ends)}', flush=True)
    failures =[keymap[k] for k in order if k not in routed or k in incomplete]
    heatmap(b, gr)
    for items, _ in routed.values():
        for it in items:
            if it.kind == 'via':
                b.add_via(it.net, *it.shape[0][0])
            else:
                b.add_track(it.net, next(iter(it.layers)), it.shape[1] * 2, it.shape[0][0], it.shape[0][1])
    print(f'  routed {len(routed)} jobs, {len(failures)} failures, {time.time() - t0:.0f} s')
    return [f'{j[1]} {j[2]}' + (f' {j[3].owner}.{j[3].num}' if j[3] else '') for j in failures]


def prune_unused(b):
    """remove signal vias that join nothing on a second layer (unused MCU escapes), and the stubs they leave"""
    def touching(item, others):
        return [o for o in others if o is not item and o.net == item.net and o.layers & item.layers
                and M.shape_dist(item.shape, o.shape) <= 0.001]

    gone = set()
    live = lambda it: [o for o in b.index.near(M.bbox(it.shape, 0.01)) if id(o) not in gone]
    removed = {'via': 0, 'track': 0}
    while True:
        batch = []
        for it in b.items():
            if id(it) in gone or it.net == 'GND' or it.net.startswith(('~', 'unconnected')):
                continue
            if it.net == '3V3D' and (it.kind != 'via' or in_v33(*it.shape[0][0], 0.0)):
                continue                                         # plane vias are connected through L3
            if it.kind == 'via':
                near = touching(it, live(it))
                if len({tuple(sorted(o.layers)) for o in near}) <= 1 and all(len(o.layers) == 1 for o in near):
                    batch.append(it)
            elif it.kind == 'track' and it.net not in RF:
                near = touching(it, live(it))
                for end in it.shape[0]:
                    tip = ([end], it.shape[1])
                    if any(M.shape_dist(tip, o.shape) <= 0.001 for o in near):
                        continue                                 # this end is connected
                    other = it.shape[0][1] if end == it.shape[0][0] else it.shape[0][0]
                    if all(M.shape_dist(([other], it.shape[1]), o.shape) <= 0.001 for o in near):
                        batch.append(it)
                    break
        if not batch:
            break
        # one at a time within a pass: two items may each look redundant because of the other
        it = batch[0]
        gone.add(id(it))
        removed[it.kind] += 1
        if it.kind == 'via':
            x, y = it.shape[0][0]
            b.vias.remove((it.net, x, y))
            joined = [o for o in touching(it, live(it)) if o.kind == 'track']
            if len(joined) > 1:             # the via was a junction on one layer: join the ends with copper
                for o in joined:
                    end = min(o.shape[0], key=lambda p: math.dist(p, (x, y)))
                    if 0.001 < math.dist(end, (x, y)) <= it.shape[1] + o.shape[1]:
                        b.add_track(o.net, next(iter(o.layers)), o.shape[1] * 2, end, (x, y))
        else:
            layer = next(iter(it.layers))
            p0, p1 = it.shape[0]
            b.tracks.remove(next(t for t in b.tracks if t[0] == it.net and t[1] == layer and t[3] == p0
                                 and t[4] == p1))
    kept = [it for it in b.items() if id(it) not in gone]
    b.index = M.Index()
    for it in kept:
        b.index.add(it)
    print(f"pruned: {removed['via']} unused vias, {removed['track']} stub segments")


def clear_lga(b, stroke=0.05, need=0.135):
    """The PE42540 pads are custom polygons drawn with a 0.1 mm stroke that the shape model leaves out: move any
    routed via that ends up inside the 0.127 mm rule, together with the track ends on it."""
    lga = [it for it in b.items() if it.owner == 'U801' and it.kind == 'pad']
    for n, (net, x, y) in enumerate(list(b.vias)):
        if net == 'GND':
            continue
        for pad in lga:
            if pad.net == net:
                continue
            short = need + stroke - M.shape_dist(([(x, y)], R.VIA_D / 2), pad.shape)
            if short <= 0:
                continue
            px, py = min(pad.shape[0], key=lambda p: math.dist(p, (x, y)))
            d = math.dist((px, py), (x, y))
            new = (round(x + (x - px) / d * (short + 0.005), 4), round(y + (y - py) / d * (short + 0.005), 4))
            b.vias[n] = (net, *new)
            for k, (tn, layer, width, p0, p1) in enumerate(b.tracks):
                if tn == net and (math.dist(p0, (x, y)) < 1e-3 or math.dist(p1, (x, y)) < 1e-3):
                    b.tracks[k] = (tn, layer, width, new if math.dist(p0, (x, y)) < 1e-3 else p0,
                                   new if math.dist(p1, (x, y)) < 1e-3 else p1)
            for it in b.items():
                if it.net == net and it.kind in ('via', 'track') and any(math.dist(p, (x, y)) < 1e-3
                                                                          for p in it.shape[0]):
                    it.shape = ([new if math.dist(p, (x, y)) < 1e-3 else p for p in it.shape[0]], it.shape[1])
            print(f'moved the {net} via off a PE42540 pad: ({x}, {y}) -> {new}')
            x, y = new


# ------------------------------------------------------------------ checks
def check(b):
    clear, court, unconnected = [], [], []
    items = b.items()
    seen = set()
    for it in items:
        for o in b.index.near(M.bbox(it.shape, 1.05)):
            if o is it or o.net == it.net or not (it.layers & o.layers):
                continue
            k = (min(id(it), id(o)), max(id(it), id(o)))
            if k in seen:
                continue
            seen.add(k)
            if it.owner and it.owner == o.owner:
                continue
            need = clearance_nets(it.net, o.net)
            if 'U801' in (it.owner, o.owner):
                need = min(need, 0.127)
            d = M.shape_dist(it.shape, o.shape)
            if d < need - 0.002:
                def name(x):
                    where = f'{x.owner}.{x.num}' if x.owner else '(%.2f,%.2f)' % x.shape[0][0]
                    return f'{x.kind} {x.net} {where}'
                clear.append(f'{d:.3f} < {need}: {name(it)} / {name(o)}')
    refs = [r for r in b.comps if r != 'TL401' and 'SharedPad' not in b.comps[r].fpid]
    for i, a in enumerate(refs):
        for c in refs[i + 1:]:
            if M.overlap(b.comps[a].crtyd(), b.comps[c].crtyd()):
                court.append(f'{a} / {c}')
    for net in sorted({it.net for it in items if not it.net.startswith(('~', 'unconnected'))}):
        mine = [it for it in items if it.net == net]
        groups = groups_of(b, net, mine)
        # pads of one footprint with the same number are one terminal inside the part
        named = [{(i.owner, i.num) for i in g if i.kind == 'pad'} for g in groups]
        merged = []
        for s in named:
            if not s:
                continue
            hit = [m for m in merged if m & s]
            for m in hit:
                s |= m
                merged.remove(m)
            merged.append(s)
        if len(merged) > 1:
            rest = sorted(merged, key=len)[:-1]
            unconnected.append(f'{net}: ' + '; '.join(','.join(f'{r}.{n}' for r, n in sorted(s)) for s in rest))
    return clear, court, unconnected


def build(route=True):
    b = Board()
    t = time.time()
    place_fixed(b)
    place_auto(b)
    print(f'placed {len(b.comps)} footprints in {time.time() - t:.0f} s')
    hand_route(b)
    hop_ground_vias(b)
    left = fanout(b)
    mcu_escape(b)
    print(f'fan-out: {len(b.vias)} vias, {len(left)} pads left for the router')
    fences(b)
    print(f'after fences: {len(b.vias)} vias')
    b.failures = []
    if route:
        # routing takes minutes: cache the result, keyed by everything that went into it
        n_tracks, n_vias = len(b.tracks), len(b.vias)
        key = hashlib.sha256(repr((b.tracks, b.vias, sorted((r, c.x, c.y, c.angle) for r, c in b.comps.items()),
                                   [(M.PRJ.parent / 'tools' / f).read_text()
                                    for f in ('pcb07_gen.py', 'pcb07_route.py', 'pcb07_layout.py', 'pcb07_astar.c')])
                    ).encode()).hexdigest()
        cache = M.PRJ / 'output' / 'route-cache.json'
        old = json.loads(cache.read_text()) if cache.exists() else {}
        if old.get('key') == key:
            for net, layer, width, p0, p1 in old['tracks']:
                b.add_track(net, layer, width, tuple(p0), tuple(p1))
            for net, x, y in old['vias']:
                b.add_via(net, x, y)
            b.failures = old['failures']
            print('routing taken from the cache')
        else:
            b.failures = autoroute(b, left)
            cache.write_text(json.dumps({'key': key, 'tracks': b.tracks[n_tracks:], 'vias': b.vias[n_vias:],
                                         'failures': b.failures}))
        prune_unused(b)
        clear_lga(b)
        stitching(b)
        print(f'after stitching: {len(b.vias)} vias, {len(b.tracks)} track segments')
    return b


def main():
    import pcb07_out as O
    b = build('--no-route' not in sys.argv)
    clear, court, unconnected = check(b)
    O.write_all(b, clear, court, unconnected)
    print(f'clearance: {len(clear)}  courtyard overlaps: {len(court)}  unconnected nets: {len(unconnected)}'
          f'  router failures: {len(b.failures)}')


if __name__ == '__main__':
    main()
