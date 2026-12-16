"""Heating of the VU through path (and of any 0.34 mm / 2.0 mm line of the board) at power, round 4. numpy only.

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 sim/vu/t9_vu_heat.py

Model = the improved model of docs/reviews/2026-12-16-hf-line-review.md (N2), re-implemented here:

* 2-D conduction across the board (x across the line, the board edges at their REAL distance: the VU line is
  6 mm from the south edge, 94 mm from the north edge), the real layer stack (mask / air in the 1.0 mm clearance,
  L1 strip and pour, prepreg, L2 (or the resin of the L2 void), core, L3, prepreg, L4 pour), convection + radiation
  to both faces. Pours are given a fill factor (L1 0.7 beside the line, L3 0.9, L4 0.7), not 100 %.
* Two heat sources, solved separately (linear): conductor loss in the strip (A: strip resistance only; B: the whole
  conductor loss of strip + pour + planes counted in the strip, as t7 / t8, conservative) and dielectric loss
  (tan d 0.02, laminate between the strip and its reference, within one reference height of the strip edge).
* Standing wave: P_c(x) = P_c,match (1 + G^2 + 2G cos), P_d(x) = P_d,match (1 + G^2 - 2G cos). The line is short
  against lambda, so the worst of the two ends (all conductor maximum / all dielectric maximum) is reported.
* Enclosure: "open" is h = 10 W/m2K on both faces, "closed" is 6 (top) / 4 (bottom), the reviewer's closed box
  (about x 1.3 on the rise).
* Not included: the ambient rise inside the enclosure, local hot spots (launch pads, 3-D end effects, which help),
  the T302 tap and the coupler tap line (they are sinks), the thermal vias of the fence (they only help).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t8_hf_wide as t8

np.seterr(all='ignore')
C0 = 299792458.0
K_CU, K_FR4X, K_FR4Y, K_MASK = 390.0, 0.8, 0.35, 0.25
Z = [0, 0.035, 0.2454, 0.2606, 1.3256, 1.3408, 1.5512, 1.5862]      # L4, pp, L3, core, L2, pp, L1 (mm)
FILL = dict(L1=0.7, L2=1.0, L3=0.9, L4=0.7)
EDGE_FAR, EDGE_NEAR = 94.0, 6.0          # mm, VU line at y 94 of a 100 mm board
HF_EDGE_NEAR = 10.0                      # HF line at y 10 (north), the same 94 / 90 split does not matter
GAP = 1.05                               # L1 pour to strip edge (DRU rule of the VU through line)


def edges(marks, fine, ratio=1.15):
    out = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        left, right, step = [a], [b], fine
        while left[-1] + step < right[-1] - step:
            left.append(left[-1] + step)
            right.append(right[-1] - step)
            step *= ratio
        out += (left + right[::-1])[1:]
    return np.array(out)


def conduction(w, void, h_top, h_bot, near=EDGE_NEAR, far=EDGE_FAR, gap=GAP):
    """-> (theta_c, theta_d): peak strip temperature rise in K per W/m of strip heat / of dielectric heat."""
    marks = [-far, -w / 2 - gap, -w / 2, w / 2, w / 2 + gap, near]
    xs = edges(marks, 0.03) * 1e-3
    ys = edges(Z, 0.008) * 1e-3
    dx, dy = np.diff(xs), np.diff(ys)
    xc, yc = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2
    X, Y = np.meshgrid(xc * 1e3, yc * 1e3, indexing='ij')
    kx, ky = np.full(X.shape, K_FR4X), np.full(X.shape, K_FR4Y)
    for (lo, hi, k, name) in ((Z[0], Z[1], K_CU, 'L4'), (Z[2], Z[3], K_CU, 'L3'), (Z[4], Z[5], K_CU, 'L2')):
        sel = (Y > lo) & (Y < hi)
        f = FILL[name]
        if void is not None and name == 'L2':
            sel &= np.abs(X) >= void
        kx[sel] = ky[sel] = k * f
    strip = (Y > Z[6]) & (np.abs(X) < w / 2)
    pour = (Y > Z[6]) & (np.abs(X) > w / 2 + gap)
    kx[pour] = ky[pour] = K_CU * FILL['L1']
    kx[strip] = ky[strip] = K_CU
    clear = (Y > Z[6]) & ~strip & ~pour
    kx[clear] = ky[clear] = K_MASK
    # dielectric heat: the laminate between the strip and its reference, within one reference height of the strip edge
    if void is None:
        diel = (Y > Z[5]) & (Y < Z[6])
        h_ref = Z[6] - Z[5]
    else:
        diel = (Y > Z[3]) & (Y < Z[6])
        h_ref = Z[6] - Z[3]
    diel &= np.abs(X) < w / 2 + h_ref
    area = dx[:, None] * dy[None, :]
    nx, ny = len(xs), len(ys)
    gx = np.zeros((nx - 1, ny))
    gx[:, 1:] += kx * dy[None, :] / 2
    gx[:, :-1] += kx * dy[None, :] / 2
    gx /= dx[:, None]
    gy = np.zeros((nx, ny - 1))
    gy[1:, :] += ky * dx[:, None] / 2
    gy[:-1, :] += ky * dx[:, None] / 2
    gy /= dy[None, :]
    diag = np.zeros((nx, ny))
    diag[:-1, :] += gx
    diag[1:, :] += gx
    diag[:, :-1] += gy
    diag[:, 1:] += gy
    face = np.zeros(nx)
    face[:-1] += dx / 2
    face[1:] += dx / 2
    diag[:, 0] += h_bot * face
    diag[:, -1] += h_top * face
    # block-tridiagonal solve along x, for two right-hand sides
    out = []
    for mask in (strip, diel):
        q = np.where(mask, 1.0 / np.sum(area[mask]), 0.0) * area          # 1 W/m in total
        src = np.zeros((nx, ny))
        for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
            src[a:nx - 1 + a, b:ny - 1 + b] += q / 4
        inv, d = [], []
        for i in range(nx):
            A = np.diag(diag[i]) - np.diag(gy[i], 1) - np.diag(gy[i], -1)
            rhs = src[i].copy()
            if i:
                B = -gx[i - 1]
                A -= B[:, None] * inv[-1] * B[None, :]
                rhs -= B * d[-1]
            inv.append(np.linalg.inv(A))
            d.append(inv[-1] @ rhs)
        tt = d[-1]
        peak = tt.max()
        for i in range(nx - 2, -1, -1):
            tt = d[i] - inv[i] @ (-gx[i] * tt)
            peak = max(peak, tt.max())
        out.append(float(peak))
    return tuple(out)


_cache = {}


def section(kind):
    """line parameters of a section: 'wide' (2.0 mm over the L2 void, L3 reference) or 'narrow' (0.337 mm over L2)"""
    if kind in _cache:
        return _cache[kind]
    if kind == 'wide':
        r = t8.line(2.0, GAP, 2.3, 0.008)           # VU: L2 void half width w / 2 + 1.3 mm
        w, void = 2.0, 2.3
    elif kind == 'wide_hf':
        r = t8.line(2.0, 1.0, 3.6, 0.008)
        w, void = 2.0, 3.6
    else:
        r = t8.line(0.337, GAP, None, 0.006)
        w, void = 0.337, None
    _cache[kind] = (r, w, void)
    return _cache[kind]


def heat(kind, f, power, swr, h_top, h_bot, tand=0.02, rough=1.1, near=EDGE_NEAR):
    """-> dict of peak rises (K) for the conductor-heat-in-strip-only (A) and all-conductor-in-strip (B) models."""
    r, w, void = section(kind)
    ac, ad, r_strip, r_all = t8.losses(r, f, rough=rough, rho=t8.RHO_HOT, tand=tand)
    # conductor loss per metre, matched: P (1 - exp(-2 alpha)) / L -> 2 alpha P
    pc_all, pd = 2 * ac * power, 2 * ad * power
    share = r_strip / r_all
    pc_strip = pc_all * share
    g = (swr - 1) / (swr + 1)
    tc, td = conduction(w, void, h_top, h_bot, near=near, gap=1.0 if kind == 'wide_hf' else GAP)
    out = {}
    for lab, pc in (('A', pc_strip), ('B', pc_all)):
        worst = 0.0
        for cos in (1.0, -1.0):
            fc, fd = 1 + g * g + 2 * g * cos, 1 + g * g - 2 * g * cos
            worst = max(worst, tc * pc * fc + td * pd * fd)
        out[lab] = worst
    out.update(pc=pc_all, pc_strip=pc_strip, pd=pd, tc=tc, td=td)
    return out


def main():
    lines = []

    def say(s=''):
        print(s)
        lines.append(s)

    for kind in ('wide', 'narrow'):
        r, w, void = section(kind)
        say('section %-6s w %.3f  Z0 %.2f ohm  eeff %.3f' % (kind, w, r['z0'], r['eeff']))
        for f in (54e6, 144e6, 430e6):
            ac, ad, rs_, ra = t8.losses(r, f, rough=1.1, rho=t8.RHO_HOT)
            say('   %6.1f MHz  conductor %.3f dB/m (strip share %.0f %%, copper 70 C, rough x1.1)  dielectric %.3f dB/m (tan d 0.02)' % (
                f / 1e6, ac * 8.686, 100 * rs_ / ra, ad * 8.686))
    say()
    say('thermal resistance to the strip peak [K per W/m], VU line (6 mm from the south edge):')
    for kind in ('wide', 'narrow'):
        r, w, void = section(kind)
        for lab, ht, hb in (('symmetric 100 mm, h 10/10', 10, 10), ('real edge, h 10/10 (open)', 10, 10),
                            ('real edge, h 6/4 (closed)', 6, 4)):
            if lab.startswith('symmetric'):
                tc, td = conduction(w, void, ht, hb, near=50.0, far=50.0)
            else:
                tc, td = conduction(w, void, ht, hb)
            say('   %-6s %-28s strip heat %.2f   dielectric heat %.2f' % (kind, lab, tc, td))
    say()
    say('rise of the strip peak, K (A = strip resistance only, B = all conductor loss in the strip), closed box h 6/4')
    say('%-34s %9s %9s | %9s %9s | %9s %9s' % ('case', 'wide A', 'wide B', 'coupl A', 'coupl B', 'wide open B', 'coupl open B'))
    cases = [(144e6, 50), (144e6, 75), (430e6, 50), (430e6, 75)]
    res = {}
    for f, p in cases:
        for swr in (1.0, 3.0):
            wc = heat('wide', f, p, swr, 6, 4)
            nc = heat('narrow', f, p, swr, 6, 4)
            wo = heat('wide', f, p, swr, 10, 10)
            no = heat('narrow', f, p, swr, 10, 10)
            res[f, p, swr] = (wc, nc, wo, no)
            say('%-34s %9.1f %9.1f | %9.1f %9.1f | %9.1f %9.1f' % (
                '%3d MHz %3d W SWR %.0f' % (f / 1e6, p, swr), wc['A'], wc['B'], nc['A'], nc['B'], wo['B'], no['B']))
    say()
    say('old 0.34 mm line for comparison (same model), closed box, B:')
    for f, p in cases:
        for swr in (1.0, 3.0):
            n = res[f, p, swr][1]
            say('   %3d MHz %3d W SWR %.0f   %.1f K' % (f / 1e6, p, swr, n['B']))
    say()
    say('D1: 54 MHz, 100 W through the 0.337 coupled section and the 0.34 mm link (closed box, B / A):')
    for swr in (1.0, 1.5, 2.0, 3.0):
        n = heat('narrow', 54e6, 100, swr, 6, 4)
        wd = heat('wide', 54e6, 100, swr, 6, 4)
        say('   SWR %.1f   0.34 mm line %.1f / %.1f K   wide line %.1f / %.1f K' % (swr, n['B'], n['A'], wd['B'], wd['A']))
    say()
    say('D1 derating: power that keeps the 0.337 mm coupled section at 20 K (A) .. (B), 54 MHz, closed box:')
    for swr in (1.0, 1.5, 2.0, 3.0):
        n = heat('narrow', 54e6, 100, swr, 6, 4)
        say('   SWR %.1f   %.0f W (A)  ..  %.0f W (B)   [40 K bench limit: %.0f .. %.0f W]' % (
            swr, 100 * 20 / n['A'], 100 * 20 / n['B'], 100 * 40 / n['A'], 100 * 40 / n['B']))
    say()
    say('what a thermal path would give (bottom face on a metal enclosure through a gap pad, h_bottom in W/m2K), 430 MHz, 50 W,')
    say('SWR 3, B model, top face 6:  (the 2-D model: no extra spreading in the enclosure)')
    for hb in (4, 20, 50, 100):
        wd = heat('wide', 430e6, 50, 3.0, 6, hb)
        nr = heat('narrow', 430e6, 50, 3.0, 6, hb)
        w1 = heat('wide', 430e6, 50, 1.0, 6, hb)
        n1 = heat('narrow', 430e6, 50, 1.0, 6, hb)
        say('   h_bottom %3d   wide %.1f K / coupled %.1f K at SWR 3;  matched: wide %.1f K / coupled %.1f K' % (
            hb, wd['B'], nr['B'], w1['B'], n1['B']))
    say()
    say('tan d 0.016 / 0.018 / 0.020 (430 MHz, 50 W, SWR 3, closed, B): wide / coupled')
    for td in (0.016, 0.018, 0.020):
        wd = heat('wide', 430e6, 50, 3.0, 6, 4, tand=td)
        nr = heat('narrow', 430e6, 50, 3.0, 6, 4, tand=td)
        say('   tan d %.3f   %.1f K / %.1f K' % (td, wd['B'], nr['B']))
    say()
    say('HF line check (2.0 mm over the void, 10 mm from the north edge, pour gap 1.0): the reviewer got 12 K nominal (8 to 18 K)')
    for f, p, swr in ((54e6, 100, 3.0), (54e6, 100, 1.0), (28e6, 100, 3.0)):
        a = heat('wide_hf', f, p, swr, 6, 4, near=HF_EDGE_NEAR)
        b = heat('wide_hf', f, p, swr, 10, 8, near=HF_EDGE_NEAR)
        say('   %2d MHz %d W SWR %.0f  closed (6/4) A %.1f B %.1f K | nominal h 10/8  A %.1f B %.1f K' % (
            f / 1e6, p, swr, a['A'], a['B'], b['A'], b['B']))
    return lines


if __name__ == '__main__':
    out = main()
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 't9_vu_heat.txt'), 'w') as fh:
        fh.write('\n'.join(out) + '\n')
