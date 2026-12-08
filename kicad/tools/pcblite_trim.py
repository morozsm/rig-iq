"""Remove what the routers leave behind: branches, loops and vias that no pad needs, and loose track tails.

Each net is a graph of pads, tracks and vias joined where their copper overlaps (by at least SOLID where possible). A router item is
removed only if every pad stays joined as before. Hand routes, fan-out copper and GND are not touched."""
import math

import pcb07_model as M

SOLID = 0.07
VIA_R = 0.22


class Node:
    def __init__(self, kind, data, shape, layers, fixed):
        self.kind, self.data, self.shape, self.layers, self.fixed = kind, data, shape, layers, fixed
        self.near = set()


def depth(a, b):
    """how deep the copper of two items overlaps in mm; negative: they do not touch"""
    if not (a.layers & b.layers):
        return -1.0
    x, y = M.bbox(a.shape), M.bbox(b.shape)
    if x[0] > y[2] or y[0] > x[2] or x[1] > y[3] or y[1] > x[3]:
        return -1.0
    if a.kind == b.kind == 'pad':
        return 1.0 if M.shape_dist(a.shape, b.shape) <= 0 else -1.0
    d = M.shape_dist(a.shape, b.shape)
    if d > 0:
        return -1.0
    if M.shape_dist((a.shape[0], 0.0), (b.shape[0], 0.0)) <= 0:    # a centreline is inside the other copper
        return 1.0
    return -d


def joined(a, b):
    return depth(a, b) >= SOLID


def pieces(nodes, pads, skip=None):
    """number of groups the pads fall into"""
    seen, groups = set(), 0
    for start in pads:
        if start in seen:
            continue
        groups += 1
        stack = [start]
        seen.add(start)
        while stack:
            for j in nodes[stack.pop()].near:
                if j != skip and j not in seen:
                    seen.add(j)
                    stack.append(j)
    return groups


def project(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]
    l2 = dx * dx + dy * dy
    return 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))


def joint_range(node, other):
    """positions (0..1) along a track where `other` joins it"""
    p0, p1 = node.data[3], node.data[4]
    if other.kind == 'via':
        return [project(other.shape[0][0], p0, p1)]
    if other.kind == 'pad':
        pts = other.shape[0]
        centre = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        return [project(centre, p0, p1)]
    q0, q1 = other.data[3], other.data[4]
    found = []
    for s, end in ((0.0, p0), (1.0, p1)):
        if M.seg_pt(*end, *q0, *q1) <= other.data[2] / 2:
            found.append(s)
    for end in (q0, q1):
        s = project(end, p0, p1)
        at = (p0[0] + (p1[0] - p0[0]) * s, p0[1] + (p1[1] - p0[1]) * s)
        if math.dist(at, end) <= node.data[2] / 2:
            found.append(s)
    if not found:                                                    # a crossing in the middle of both
        ax, ay = p1[0] - p0[0], p1[1] - p0[1]
        bx, by = q1[0] - q0[0], q1[1] - q0[1]
        den = ax * by - ay * bx
        if abs(den) > 1e-9:
            found.append(max(0.0, min(1.0, ((q0[0] - p0[0]) * by - (q0[1] - p0[1]) * bx) / den)))
    return found


def trim_net(net, pad_items, tracks, vias, hand_t, hand_v, keep):
    nodes = [Node('pad', None, p.shape, p.layers, True) for p in pad_items]
    nodes += [Node('track', t, ([t[3], t[4]], t[2] / 2), frozenset([t[1]]), t in hand_t) for t in tracks]
    nodes += [Node('via', v, ([(v[1], v[2])], VIA_R), frozenset(M.ALL), v in hand_v) for v in vias]
    pads = list(range(len(pad_items)))
    shallow = []
    root = list(range(len(nodes)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    def join(i, j):
        nodes[i].near.add(j)
        nodes[j].near.add(i)
        root[find(i)] = find(j)

    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            d = depth(nodes[i], nodes[j])
            if d >= SOLID:
                join(i, j)
            elif d >= 0:
                shallow.append((d, i, j))
    for d, i, j in sorted(shallow, reverse=True):                   # only where nothing better joins the two
        if find(i) != find(j):
            join(i, j)
    base = pieces(nodes, pads)
    alive = set(range(len(nodes)))

    def size(i):
        n = nodes[i]
        return math.dist(n.data[3], n.data[4]) if n.kind == 'track' else 0.5

    # router copper first; then hand and fan-out copper that nothing uses (unused ADC dog-bones), never on RF
    for hand_too in (False, True):
        if hand_too and net in keep:
            break
        changed = True
        while changed:
            changed = False
            for i in sorted((i for i in alive if nodes[i].kind != 'pad' and (hand_too or not nodes[i].fixed)),
                            key=size, reverse=True):
                if pieces(nodes, pads, skip=i) == base:
                    for j in nodes[i].near:
                        nodes[j].near.discard(i)
                    nodes[i].near = set()
                    alive.discard(i)
                    changed = True
    for i in sorted(alive):
        n = nodes[i]
        if n.kind != 'track' or n.fixed:
            continue
        marks = [s for j in n.near for s in joint_range(n, nodes[j])]
        if not marks:
            continue
        _, layer, width, p0, p1 = n.data
        length = math.dist(p0, p1)
        lo, hi = min(marks), max(marks)
        if (lo * length <= 0.01 and (1 - hi) * length <= 0.01) or (hi - lo) * length < 0.01:
            continue
        at = lambda s: (round(p0[0] + (p1[0] - p0[0]) * s, 4), round(p0[1] + (p1[1] - p0[1]) * s, 4))
        new = Node('track', (net, layer, width, at(lo), at(hi)), ([at(lo), at(hi)], width / 2), n.layers, False)
        if all(depth(new, nodes[j]) >= min(SOLID, depth(n, nodes[j])) for j in n.near):
            new.near = n.near
            nodes[i] = new
    # a via with copper on one layer only only joins two track ends: join them with track instead
    extra = []
    for i in sorted(alive):
        n = nodes[i]
        if n.kind != 'via':
            continue
        layers = set()
        for j in n.near:
            layers |= nodes[j].layers
        if len(layers) != 1 or any(nodes[j].kind != 'track' for j in n.near):
            continue
        centre = n.shape[0][0]
        for j in n.near:
            _, layer, width, p0, p1 = nodes[j].data
            s = project(centre, p0, p1)
            at = (round(p0[0] + (p1[0] - p0[0]) * s, 4), round(p0[1] + (p1[1] - p0[1]) * s, 4))
            if math.dist(at, centre) > 0.002:
                extra.append((net, layer, width, at, centre))
        alive.discard(i)
    return ([nodes[i].data for i in sorted(alive) if nodes[i].kind == 'track'] + extra,
            [nodes[i].data for i in sorted(alive) if nodes[i].kind == 'via'])


def trim(b, keep_tracks, keep_vias, keep=()):
    pads = {}
    for it in b.items():
        if it.kind == 'pad':
            pads.setdefault(it.net, []).append(it)
    hand_t, hand_v = set(b.tracks[:keep_tracks]), set(b.vias[:keep_vias])
    by_t, by_v = {}, {}
    for t in b.tracks:
        by_t.setdefault(t[0], []).append(t)
    for v in b.vias:
        by_v.setdefault(v[0], []).append(v)
    n_t, n_v = len(b.tracks), len(b.vias)
    tracks, vias = [], []
    for net in sorted(set(by_t) | set(by_v)):
        t, v = by_t.get(net, []), by_v.get(net, [])
        if net != 'GND':
            t, v = trim_net(net, pads.get(net, []), t, v, hand_t, hand_v, keep)
        tracks += t
        vias += v
    b.tracks[:], b.vias[:] = tracks, vias
    index = M.Index()
    left = {(v[0], v[1], v[2]) for v in vias}
    for it in b.items():
        if it.kind == 'pad' or (it.kind == 'via' and (it.net, *it.shape[0][0]) in left):
            index.add(it)
    for net, layer, width, p0, p1 in tracks:
        index.add(M.Item(([p0, p1], width / 2), [layer], net, 'track'))
    b.index = index
    print(f'trimmed: {n_t - len(tracks)} track segments and {n_v - len(vias)} vias that no pad needs')
