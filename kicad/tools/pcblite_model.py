"""Board model of the Lite daughterboard on top of the rev 0.7 generator modules (imported, never modified).

pcb07_gen / pcb07_model / pcb07_route are re-pointed at this project: layout module, netlist, net sets, output
directory. Adds what the main board did not need: parts on the bottom side.
"""
import csv
import ctypes
import pathlib
import subprocess

import gen_rev07_sch as G
import pcb07_model as M
import pcb07_route as R
import pcb07_gen as GEN
import pcblite_layout as L

TOOLS = pathlib.Path(__file__).resolve().parent
PRJ = TOOLS.parent / 'rig-iq-lite'
OUT = PRJ / 'output'
NAME = 'rig-iq-lite'
VARIANTS = ('Lite', 'Lite-Wide')
ALIAS = {'3V3D': '3V3D_L'}        # pcb07_gen treats a net called 3V3D as the main board's L3 plane


class Part:
    def __init__(self, ref, fp, value, fields, props):
        self.ref, self.fp, self.value, self.fields = ref, fp, value, fields
        self.bom = 'exclude_from_bom' not in props
        self.dnp = 'dnp' in props
        self.variant = fields.get('Variant', '')
        self.lcsc = fields.get('LCSC', '')
        self.mpn = fields.get('MPN', '')
        self.tier = ''


def fitted(part, variant):
    return part.variant in ('Lite + Lite-Wide', f'{variant} only')


def read_netlist():
    tree = G.parse((OUT / f'{NAME}.net').read_text())
    parts, sym = {}, {}
    for c in G.kids(G.kid(tree, 'components'), 'comp'):
        ref = str(G.kid(c, 'ref')[1])
        fl = G.kid(c, 'fields')
        fields = {str(G.kid(f, 'name')[1]): next((str(v).replace('\\"', '"') for v in f[1:]
                                                  if not isinstance(v, list)), '')
                  for f in G.kids(fl, 'field')} if fl else {}
        props = {str(G.kid(p, 'name')[1]) for p in G.kids(c, 'property')}
        parts[ref] = Part(ref, str(G.kid(c, 'footprint')[1]), str(G.kid(c, 'value')[1]), fields, props)
        sp = G.kid(c, 'sheetpath')
        sym[ref] = (str(G.kid(sp, 'tstamps')[1]) + str(G.kid(c, 'tstamps')[1]), str(G.kid(sp, 'names')[1]))
    pins = {}
    for n in G.kids(G.kid(tree, 'nets'), 'net'):
        name = str(G.kid(n, 'name')[1])
        for node in G.kids(n, 'node'):
            pins[(str(G.kid(node, 'ref')[1]), str(G.kid(node, 'pin')[1]))] = name
    return parts, pins, sym


def variant_values(variant):
    """ref -> (value, LCSC, MPN) of the KiCad design variant, from the schematic BOM exports"""
    out = {}
    with open(OUT / f'bom-{variant.lower()}.csv') as f:
        for row in csv.DictReader(f):
            for item in row['Refs'].split(','):
                if '-' in item:
                    a, b = item.split('-')
                    head = a.rstrip('0123456789')
                    for n in range(int(a[len(head):]), int(b[len(head):]) + 1):
                        out[f'{head}{n}'] = (row['Value'], row['LCSC'], row['MPN'])
                else:
                    out[item] = (row['Value'], row['LCSC'], row['MPN'])
    return out


class BComp(M.Comp):
    """footprint on the bottom side, in KiCad's own convention: local y mirrored, then rotated"""
    side = 'B'

    def at(self, lx, ly):
        dx, dy = M.rot(lx, -ly, self.angle)
        return (self.x + dx, self.y + dy)


M.Comp.side = 'F'


def make_comp(ref, part, x, y, angle, side='F'):
    cls = BComp if side == 'B' else M.Comp
    return cls(ref, part.fp, part.value, x, y, angle, part)


# ------------------------------------------------------------------ re-point the imported modules
def _kernel():
    src = TOOLS / 'pcb07_astar.c'
    out = OUT / 'pcb07_astar.so'
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(['cc', '-O3', '-shared', '-fPIC', '-o', str(out), str(src), '-lm'], check=True)
    f = ctypes.CDLL(str(out)).astar
    f.restype = ctypes.c_int
    pp = ctypes.POINTER(ctypes.c_void_p)
    f.argtypes = [ctypes.c_int, ctypes.c_int, pp, pp, pp, pp, ctypes.c_void_p, pp, ctypes.c_int,
                  ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                  ctypes.c_double, ctypes.c_void_p, ctypes.c_double, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    return f


R._ASTAR = _kernel()
R.PITCH = 0.1                       # finer than the main board: 0.5 mm pitch ADCs, parts on both sides
R.VIA_D, R.VIA_DRILL = 0.5, 0.25    # JLC 4-layer; annular ring 0.125 mm
M.PRJ = PRJ
GEN.L = L
GEN.HV, GEN.VU, GEN.VU_THRU = set(), set(), set()
GEN.RF = L.RF_NETS
GEN.KEEPSET = L.KEEP_NETS
GEN.PLANE = {'GND'}
GEN.POWER = L.POWER_NETS
GEN.MAX_ROUTE_S = 840
GEN.MAX_ROUNDS = 16
GEN.STALE_ROUNDS = 7
GEN.MAX_PASS = 60
GEN.MAX_REPAIR_S = 240


class Board(GEN.Board):
    W, H = L.W, L.H

    def __init__(self):
        self.parts, pins, self.sym = read_netlist()
        self.full_pins = pins
        self.pins = pins
        self.comps = {}
        self.tracks, self.vias, self.holes = [], [], []
        self.index = M.Index()
        self.full = {}
        for name in pins.values():
            s = self.short(name)
            if self.full.setdefault(s, name) != name:
                raise SystemExit(f'ambiguous short net name {s}')
        self.keepouts, self.rf_lines = [], []
        self.fields = {r: p.fields for r, p in self.parts.items()}

    @staticmethod
    def short(name):
        s = M.short(name)
        return ALIAS.get(s, s)

    def net_of(self, ref, num):
        name = self.pins.get((ref, str(num)))
        return self.short(name) if name else ''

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
            layers = p.layers
            if comp.side == 'B' and p.type == 'smd':
                layers = frozenset([M.B])
            self.index.add(M.Item(comp.pad_shape(p), layers, net, 'pad', comp.ref, p.num))

    def launch_boxes(self):
        """boxes closed on L3 / L4 for every net: under the U.FL launch and under the mixer"""
        pad = next(it for it in self.items() if it.owner == 'J2' and it.num == '1')
        x0, y0, x1, y1 = M.bbox(pad.shape, L.LAUNCH_KEEP)
        return [(max(x0, 0.0), y0, x1, y1), L.MIXER_BOX]

    def pos(self, ref, pad):
        return self.comps[ref].pos(pad)
