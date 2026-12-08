"""Grid maze router (A*, L1 / L4 / L3, negotiated congestion) for the non-RF nets of the rev 0.7 board."""
import ctypes
import math
import pathlib
import subprocess
from array import array

import pcb07_model as M

PITCH = 0.125
VIA_D, VIA_DRILL = 0.6, 0.3
LAYERS = (M.F, M.B, M.I2)
LAYER_COST = (1.0, 1.03, 1.12)
HEURISTIC_WEIGHT = 1.45     # weighted A*: fewer cells visited, paths at most a little longer
SEARCH_LIMIT = 6000000       # cells expanded; more than the grid holds, so effectively exhaustive


def cells_near(shape, grow, nx, ny):
    """grid indices whose point lies closer than `grow` to the shape (or inside it)"""
    pts, r = shape
    x0, y0, x1, y1 = M.bbox(shape, grow)
    i0, i1 = max(0, int(math.ceil(x0 / PITCH))), min(nx - 1, int(x1 / PITCH))
    j0, j1 = max(0, int(math.ceil(y0 / PITCH))), min(ny - 1, int(y1 / PITCH))
    lim = grow + r
    out = []
    rect = (len(pts) == 4 and all(abs(pts[k][0] - pts[k - 1][0]) < 1e-6 or abs(pts[k][1] - pts[k - 1][1]) < 1e-6
                                  for k in range(4)))
    if rect:
        ax, ay, bx, by = M.bbox((pts, 0))
    for j in range(j0, j1 + 1):
        y = j * PITCH
        for i in range(i0, i1 + 1):
            x = i * PITCH
            if rect:
                d = math.hypot(max(ax - x, 0, x - bx), max(ay - y, 0, y - by))
                hit = d < lim - 1e-6
            elif len(pts) > 2:
                hit = M.inside(x, y, pts) or any(
                    M.seg_pt(x, y, *pts[k - 1], *pts[k]) < lim - 1e-6 for k in range(len(pts)))
            else:
                hit = M.seg_pt(x, y, *pts[0], *pts[-1]) < lim - 1e-6
            if hit:
                out.append(j * nx + i)
    return out


class Grids:
    """fixed obstacles: owner grid per (kind, layer): 0 free, n = only net n, -1 blocked for all"""

    def __init__(self, W, H, widths, clearance):
        self.nx, self.ny = int(W / PITCH) + 1, int(H / PITCH) + 1
        self.n = self.nx * self.ny
        self.widths, self.clearance = widths, clearance
        self.kinds = [('t', w) for w in widths] + [('v', VIA_D)]
        self.fixed = {(k, l): array('i', [0]) * self.n for k in self.kinds for l in LAYERS}
        self.dyn = {(k, l): array('h', [0]) * self.n for k in self.kinds for l in LAYERS}
        self.hist = array('f', [0.0]) * self.n

    def inflate(self, kind, item):
        size = kind[1]
        return self.clearance(item, kind[0]) + size / 2

    def add_fixed(self, item, nid):
        for kind in self.kinds:
            cells = None
            for l in LAYERS:
                if l not in item.layers:
                    continue
                if cells is None:
                    cells = cells_near(item.shape, self.inflate(kind, item), self.nx, self.ny)
                g = self.fixed[(kind, l)]
                for c in cells:
                    if g[c] == 0:
                        g[c] = nid
                    elif g[c] != nid:
                        g[c] = -1

    def block(self, shape, grow, kinds, layers=LAYERS):
        cells = cells_near(shape, grow, self.nx, self.ny)
        for kind in self.kinds:
            if kind[0] in kinds:
                for l in layers:
                    for c in cells:
                        self.fixed[(kind, l)][c] = -1

    def stamp(self, items):
        """dynamic (rip-able) occupancy of one routed net; returns an undo list"""
        undo = []
        for item in items:
            for kind in self.kinds:
                cells = None
                for l in LAYERS:
                    if l not in item.layers:
                        continue
                    if cells is None:
                        cells = cells_near(item.shape, self.inflate(kind, item), self.nx, self.ny)
                    g = self.dyn[(kind, l)]
                    for c in cells:
                        g[c] += 1
                    undo.append(((kind, l), cells))
        return undo

    def unstamp(self, undo):
        for key, cells in undo:
            g = self.dyn[key]
            for c in cells:
                g[c] -= 1


def _kernel():
    """compile pcb07_astar.c next to the other outputs when it is missing or stale, and load it"""
    src = pathlib.Path(__file__).with_name('pcb07_astar.c')
    out = src.parent.parent / 'rig-iq-rev07' / 'output' / 'pcb07_astar.so'
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        out.parent.mkdir(exist_ok=True)
        subprocess.run(['cc', '-O3', '-shared', '-fPIC', '-o', str(out), str(src), '-lm'], check=True)
    f = ctypes.CDLL(str(out)).astar
    f.restype = ctypes.c_int
    pp = ctypes.POINTER(ctypes.c_void_p)
    f.argtypes = [ctypes.c_int, ctypes.c_int, pp, pp, pp, pp, ctypes.c_void_p, pp, ctypes.c_int,
                  ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                  ctypes.c_double, ctypes.c_void_p, ctypes.c_double, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    return f


_ASTAR = None


def _ptr(buf):
    """address of an array.array or bytearray (valid while the object is alive and not resized)"""
    if buf is None:
        return None
    return ctypes.addressof((ctypes.c_char * 1).from_buffer(buf))


def search(gr, nid, width, sources, targets, via_goal=None, penalty=None, limit=None, deny=None):
    """A* from source cells to target cells. A state is cell + layer_index * n. via_goal is a per-cell mask
    that makes any via-able marked cell a goal (plane fan-out). penalty None = never cross other routed nets."""
    global _ASTAR
    _ASTAR = _ASTAR or _kernel()
    nx, n = gr.nx, gr.n
    tk, vk = ('t', width), ('v', VIA_D)

    def table(items):
        return (ctypes.c_void_p * len(LAYERS))(*[_ptr(i) for i in items])

    tmask, box = None, None
    if targets:
        tmask = bytearray(n * len(LAYERS))
        for s in targets:
            tmask[s] = 1
        xs = [(s % n) % nx for s in targets]
        ys = [(s % n) // nx for s in targets]
        box = (ctypes.c_int * 4)(min(xs), max(xs), min(ys), max(ys))
    src = (ctypes.c_int * len(sources))(*sources)
    layer_cost = (ctypes.c_double * len(LAYERS))(*LAYER_COST)
    out = (ctypes.c_int * 20000)()
    k = _ASTAR(nx, n, table([gr.fixed[(tk, l)] for l in LAYERS]), table([gr.dyn[(tk, l)] for l in LAYERS]),
               table([gr.fixed[(vk, l)] for l in LAYERS]), table([gr.dyn[(vk, l)] for l in LAYERS]),
               _ptr(gr.hist), table(deny or [None] * len(LAYERS)), nid, src, len(sources), _ptr(tmask),
               _ptr(via_goal), box, HEURISTIC_WEIGHT, layer_cost, -1.0 if penalty is None else penalty,
               limit or SEARCH_LIMIT, out, len(out))
    if k < 0:
        raise RuntimeError('path longer than the output buffer')
    return list(out[:k]) if k else None


def path_to_items(gr, path, width, net):
    """merge collinear steps into segments, add vias at layer changes"""
    nx, n = gr.nx, gr.n

    def pt(s):
        c = s % n
        return (round((c % nx) * PITCH, 4), round((c // nx) * PITCH, 4))

    items = []
    i = 0
    while i < len(path) - 1:
        a, b = path[i], path[i + 1]
        if a // n != b // n:
            items.append(M.Item(([pt(a)], VIA_D / 2), M.ALL, net, 'via'))
            i += 1
            continue
        d = b - a
        j = i + 1
        while j + 1 < len(path) and path[j + 1] - path[j] == d:
            j += 1
        items.append(M.Item(([pt(a), pt(path[j])], width / 2), [LAYERS[a // n]], net, 'track'))
        i = j
    return items
