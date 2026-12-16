"""Cross-section of the widened HF through line (review N2): impedance, effective er, loss per metre. numpy only.

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 sim/vu/t8_hf_wide.py

Same finite-difference scheme as t6_coplanar.py, generalised to any set of rectangular conductors, so that the
line can be referenced to L3 with L2 removed under it:

    y = 0                 L3 (ground plane, bottom boundary)
    0 .. 1.065            core, er 4.6
    1.065 .. 1.0802       L2 copper 15.2 um (ground), or resin (er 4.4) inside the void
    1.0802 .. 1.2906      prepreg 7628, er 4.4
    1.2906 .. 1.3312      L1 copper 40.6 um (plated): the strip and the L1 ground pour beside it
    mask er 3.8, 30.5 um on laminate, 15.2 um on copper (same values as t6_coplanar.py)

Losses: the strip and every ground conductor carry the current of the air-filled problem, K/I = sigma_air / Q,
so R' = Rs * sum(flux^2 / edge length) / Q^2 (incremental-inductance rule without moving the walls). Dielectric
loss: filling factor q = (eps_eff - 1) / (er - 1) with er 4.5, tan d 0.02 (FR-4 at 100 MHz to 1 GHz, a generic value,
[EST]). Copper roughness x 1.1, as in t7_hf_line_heat.py.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

np.seterr(all='ignore')

C0, EPS0, MU0 = 299792458.0, 8.8541878128e-12, 4e-7 * np.pi
RHO = 1.72e-8                                  # copper at 20 C for the line impedance / loss at room temperature
RHO_HOT = 2.0e-8                               # about 70 C, as t7
H_PP, H_CORE, T_L2 = 0.2104, 1.065, 0.0152
T1 = 0.0406
ER_PP, ER_CORE, ER_MASK = 4.4, 4.6, 3.8
MASK_LAM, MASK_CU = 0.0305, 0.0152
Y_L2 = H_CORE
Y_L1 = H_CORE + T_L2 + H_PP                    # underside of L1
H_REF = Y_L1                                   # L1 to L3, with L2 removed: 1.2906 mm


def axis(marks, fine, ratio, lo, hi):
    marks = sorted(set(round(m, 5) for m in marks))
    x = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        n = max(1, int(np.ceil((b - a) / fine)))
        if b - a > 24 * fine:
            left, step, right = [a], fine, [b]
            while left[-1] + step < right[-1] - step:
                left.append(left[-1] + step)
                right.append(right[-1] - step)
                step *= ratio
            seq = left + right[::-1]
        else:
            seq = list(np.linspace(a, b, n + 1))
        x += seq[1:]
    for sign, end in ((-1, lo), (1, hi)):
        step, v, ext = fine, x[0] if sign < 0 else x[-1], []
        while (end - v) * sign > 0:
            step *= ratio
            v += sign * step
            ext.append(v)
        x = ext[::-1] + x if sign < 0 else x + ext
    return np.array(x)


def stack(w, gap, void, mask=True, pour=True, h_extra=None):
    """w: strip width; gap: L1 ground pour edge to strip edge (None = no pour); void: half width of the L2 removal
    (None = L2 solid, the old line). Returns (conductors, dielectric function parameters)."""
    return dict(w=w, gap=gap, void=void, mask=mask)


def solve(cfg, air=False, fine=0.009, want_loss=False, side=14.0, top=16.0):
    """Capacitance per metre for 1 V on the strip (units of eps0), optionally with the loss sums."""
    w, gap, void = cfg['w'], cfg['gap'], cfg['void']
    half = w / 2
    y_top = Y_L1 + T1
    conds = []                                           # (name, x0, x1, y0, y1, V)
    conds.append(('strip', -half, half, Y_L1, y_top, 1.0))
    if gap is not None:
        conds.append(('pour_l', -half - gap - side, -half - gap, Y_L1, y_top, 0.0))
        conds.append(('pour_r', half + gap, half + gap + side, Y_L1, y_top, 0.0))
    if void is None:
        conds.append(('l2', -side - 20, side + 20, Y_L2, Y_L2 + T_L2, 0.0))
    else:
        conds.append(('l2_l', -side - 20, -void, Y_L2, Y_L2 + T_L2, 0.0))
        conds.append(('l2_r', void, side + 20, Y_L2, Y_L2 + T_L2, 0.0))
    xm = [half, -half]
    if gap is not None:
        xm += [half + gap, -half - gap]
    if void is not None:
        xm += [void, -void]
    lo, hi = min(xm) - side, max(xm) + side
    xs = axis(xm, fine, 1.10, lo, hi)
    ym = [0.0, Y_L2, Y_L2 + T_L2, Y_L1, y_top, Y_L1 + MASK_LAM, y_top + MASK_CU]
    ys = axis(ym, fine, 1.12, 0.0, y_top + top)
    ys = ys[ys >= -1e-9]
    nx, ny = len(xs), len(ys)
    dx, dy = np.diff(xs), np.diff(ys)
    xc, yc = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2
    X, Y = np.meshgrid(xc, yc, indexing='ij')
    eps = np.ones_like(X)
    if not air:
        eps[Y < Y_L2] = ER_CORE
        eps[(Y >= Y_L2) & (Y < Y_L1)] = ER_PP
        if cfg['mask']:
            eps[(Y > Y_L1) & (Y < Y_L1 + MASK_LAM)] = ER_MASK
            for nm, a, b, y0, y1, v in conds:
                if nm.startswith(('strip', 'pour')):
                    eps[(X > a - MASK_CU) & (X < b + MASK_CU) & (Y > y1 - T1) & (Y < y1 + MASK_CU)] = ER_MASK
    fixed = np.zeros((nx, ny), bool)
    val = np.zeros((nx, ny))
    gid = np.full((nx, ny), -1)
    fixed[:, 0] = fixed[:, -1] = fixed[0, :] = fixed[-1, :] = True
    gid[:, 0] = 0                                        # group 0: L3 (bottom boundary)
    names = ['l3']
    for nm, a, b, y0, y1, v in conds:
        ii = (xs >= a - 2e-5) & (xs <= b + 2e-5)
        jj = (ys >= y0 - 2e-5) & (ys <= y1 + 2e-5)
        sel = np.ix_(ii, jj)
        fixed[sel] = True
        val[sel] = v
        names.append(nm)
        gid[sel] = len(names) - 1
    eps_x = np.zeros((nx - 1, ny))
    eps_x[:, 1:] += eps * dy[None, :]
    eps_x[:, :-1] += eps * dy[None, :]
    gx = 0.5 * eps_x / dx[:, None]
    eps_y = np.zeros((nx, ny - 1))
    eps_y[1:, :] += eps * dx[:, None]
    eps_y[:-1, :] += eps * dx[:, None]
    gy = 0.5 * eps_y / dy[None, :]
    diag = np.zeros((nx, ny))
    diag[:-1, :] += gx
    diag[1:, :] += gx
    diag[:, :-1] += gy
    diag[:, 1:] += gy
    free = ~fixed
    cinv, d = [], []
    for i in range(nx):
        A = np.diag(diag[i]) - np.diag(gy[i], 1) - np.diag(gy[i], -1)
        f = free[i]
        rhs = -A[:, ~f] @ val[i, ~f]
        for k, g in ((i - 1, gx[i - 1] if i > 0 else None), (i + 1, gx[i] if i < nx - 1 else None)):
            if g is not None:
                rhs += np.where(free[k], 0.0, g * val[k])
        A[~f, :] = 0
        A[:, ~f] = 0
        A[~f, ~f] = 1.0
        rhs[~f] = val[i, ~f]
        if i > 0:
            B = -gx[i - 1] * free[i] * free[i - 1]
            A = A - B[:, None] * cinv[-1] * B[None, :]
            rhs = rhs - B * d[-1]
        inv = np.linalg.inv(A)
        cinv.append(inv)
        d.append(inv @ rhs)
    phi = np.zeros((nx, ny))
    phi[-1] = d[-1]
    for i in range(nx - 2, -1, -1):
        B = -gx[i] * free[i] * free[i + 1]
        phi[i] = d[i] - cinv[i] @ (B * phi[i + 1])
    assert np.isfinite(phi).all()
    energy = float(np.sum(gx * (phi[1:] - phi[:-1]) ** 2) + np.sum(gy * (phi[:, 1:] - phi[:, :-1]) ** 2))
    if not want_loss:
        return energy
    # surface flux of every conductor group over the edges that touch a free node
    sums = np.zeros(len(names))
    q_strip = 0.0
    ln_x = np.zeros((nx - 1, ny))                        # horizontal edge (i,j)-(i+1,j): length of the cell face
    ln_x[:, 1:] += dy[None, :] / 2
    ln_x[:, :-1] += dy[None, :] / 2
    ln_y = np.zeros((nx, ny - 1))
    ln_y[1:, :] += dx[:, None] / 2
    ln_y[:-1, :] += dx[:, None] / 2
    for (g_arr, len_arr, a_sl, b_sl) in ((gx, ln_x, (slice(0, -1), slice(None)), (slice(1, None), slice(None))),
                                         (gy, ln_y, (slice(None), slice(0, -1)), (slice(None), slice(1, None)))):
        pa, pb = phi[a_sl], phi[b_sl]
        fa, fb = fixed[a_sl], fixed[b_sl]
        flux = g_arr * (pb - pa)
        ga, gb = gid[a_sl], gid[b_sl]
        m = fa & ~fb & (ga >= 0)                         # conductor at a, free at b
        np.add.at(sums, ga[m], (flux[m] ** 2 / len_arr[m]))
        if names[1] == 'strip':
            q_strip += float(-flux[m & (ga == 1)].sum())
        m = fb & ~fa & (gb >= 0)
        np.add.at(sums, gb[m], (flux[m] ** 2 / len_arr[m]))
        if names[1] == 'strip':
            q_strip += float(flux[m & (gb == 1)].sum())
    return energy, dict(zip(names, sums)), q_strip


def line(w, gap, void, fine=0.009, **kw):
    cfg = stack(w, gap, void)
    cd, sums, q = solve(cfg, False, fine, True, **kw)
    ca, sums_a, qa = solve(cfg, True, fine, True, **kw)
    cdd, caa = cd * EPS0, ca * EPS0
    z0 = 1.0 / (C0 * np.sqrt(cdd * caa))
    eeff = cdd / caa
    # conductor loss from the air problem (the currents are those of the air-filled line)
    out = dict(z0=z0, eeff=eeff, q=qa, sums=sums_a)
    return out


def rs(f, rho=RHO):
    return np.sqrt(np.pi * f * MU0 * rho)


def losses(res, f, rough=1.1, rho=RHO, tand=0.02, er=4.5):
    """-> (alpha_conductor total, alpha_dielectric, strip-only series resistance R'_strip in ohm/m), Np/m"""
    z0, eeff, qa, sums = res['z0'], res['eeff'], res['q'], res['sums']
    s_all = sum(sums.values())
    r_all = 1e3 * rs(f, rho) * rough * s_all / qa ** 2   # edge lengths are in mm
    r_strip = 1e3 * rs(f, rho) * rough * sums['strip'] / qa ** 2
    ac = r_all / (2 * z0)
    q = (eeff - 1) / (er - 1)
    ad = np.pi * f / C0 * np.sqrt(eeff) * (er / eeff) * q * tand * 1.0
    return ac, ad, r_strip, r_all


def find_width(gap, void, target=50.0, lo=0.5, hi=5.0, fine=0.012, **kw):
    for _ in range(14):
        mid = (lo + hi) / 2
        z = line(mid, gap, void, fine, **kw)['z0']
        if z > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


W_HF, GAP, VOID = 2.0, 1.0, 3.6                # chosen geometry: strip, L1 pour clearance, L2 void half width


def abcd_line(zc, eeff, alpha, length, f):
    g = alpha * length + 1j * 2 * np.pi * f * np.sqrt(eeff) * length / C0
    m = np.zeros((len(f), 2, 2), complex)
    m[:, 0, 0] = m[:, 1, 1] = np.cosh(g)
    m[:, 0, 1] = zc * np.sinh(g)
    m[:, 1, 0] = np.sinh(g) / zc
    return m


def abcd_series(z, f):
    m = np.zeros((len(f), 2, 2), complex)
    m[:, 0, 0] = m[:, 1, 1] = 1
    m[:, 0, 1] = z
    return m


def abcd_shunt(y, f):
    m = np.zeros((len(f), 2, 2), complex)
    m[:, 0, 0] = m[:, 1, 1] = 1
    m[:, 1, 0] = y
    return m


def s11(m):
    a, b, c, d = m[:, 0, 0], m[:, 0, 1], m[:, 1, 0], m[:, 1, 1]
    den = a + b / 50 + c * 50 + d
    return (a + b / 50 - c * 50 - d) / den, 2 / den


def cascade(ms):
    out = ms[0]
    for m in ms[1:]:
        out = out @ m
    return out


def through_path(new, f, toroid=True, tap=True, tap_load='open'):
    """J302 launch .. T301 .. T302 tap .. R306 / R307 junction .. R307 .. J301 launch, PCB part of the line.
    Positions along y = 10 (mm): launch pad 0.3-5.1, tap at 27.2, T301 pads 42.5 / 61.5, junction 75 (R307 pad 1),
    R307 pad 2 at 77.9, J301 pad 94.9-99.7. The toroid wire / coax between the T301 pads is the t5 estimate and is
    shared by old and new."""
    cache = {}

    def seg(w, gap, void, length_mm):
        k = (w, gap, void)
        if k not in cache:
            r = line(w, gap, void, fine=0.012)
            cache[k] = r
        r = cache[k]
        a = np.array([losses(r, x)[0] + losses(r, x)[1] for x in f])
        g = a * length_mm * 1e-3 + 1j * 2 * np.pi * f * np.sqrt(r['eeff']) * length_mm * 1e-3 / C0
        m = np.zeros((len(f), 2, 2), complex)
        m[:, 0, 0] = m[:, 1, 1] = np.cosh(g)
        m[:, 0, 1] = r['z0'] * np.sinh(g)
        m[:, 1, 0] = np.sinh(g) / r['z0']
        return m
    w = np.pi * 2 * f
    if new:
        launch = seg(1.2, 1.35, 5.0, 4.8)
        tp_l = [seg(1.5, 1.2, VOID, 1.0), seg(1.8, 1.0, VOID, 1.0)]
        core = lambda L: seg(W_HF, GAP, VOID, L)
        pad_c = 0.35e-12                        # 2.6 mm plated pad over the L3 antipad (about 3.4 mm hole), [EST]
        sel = abcd_series(1j * w * 0.9e-9, f) @ abcd_shunt(1j * w * 0.25e-12, f)   # 1206 0R: 3.2 mm body, [EST]
        # launch pad ends 5.1, taper 5.1-7.1, line to the tap at 27.2
        left = [launch] + tp_l + [core(27.2 - 7.1)]
        left_b = [core(42.5 - 27.2)]
        right = [core(75.0 - 61.5)]
        right_b = [core(94.9 - 2.0 - 77.9)] + [seg(1.8, 1.0, VOID, 1.0), seg(1.5, 1.2, VOID, 1.0)]
        tail = launch
        tap_len = 8.4
    else:
        launch = seg(1.2, 1.35, 5.0, 4.8)
        core = lambda L: seg(0.34, GAP, None, L)
        pad_c = 0.30e-12
        sel = abcd_series(1j * w * 0.9e-9, f) @ abcd_shunt(1j * w * 0.25e-12, f)
        left = [launch, core(27.2 - 5.1)]
        left_b = [core(42.5 - 27.2)]
        right = [core(75.0 - 61.5)]
        right_b = [core(94.9 - 77.9)]
        tail = launch
        tap_len = 8.4
    # toroid section: t5 nominal scenario (series L 3 nH + 1 ohm, coax 2 x 12.5 mm, transitions)
    def toroid_section():
        lc, rc, lt, ct = 3.0e-9, 1.0, 2.0e-9, 0.20e-12
        coax_m = abcd_line(50.0, 2.1, 1.0 / 8.686 * (f / 1e9) ** 0.5, 12.5e-3, f)
        trans = abcd_shunt(1j * w * ct / 2, f) @ abcd_series(1j * w * lt, f) @ abcd_shunt(1j * w * ct / 2, f)
        return cascade([coax_m, trans, abcd_series(rc + 1j * w * lc, f), trans, coax_m])
    parts = list(left)
    # tap stub at 27.2: 0.34 mm line over L2 (its first 3 mm are over the void), open or loaded
    if tap:
        r = line(0.34, GAP, None, fine=0.012)
        a = np.array([sum(losses(r, x)[:2]) for x in f])
        zt = r['z0']
        gl = a * tap_len * 1e-3 + 1j * w * np.sqrt(r['eeff']) * tap_len * 1e-3 / C0
        if tap_load == 'open':
            yin = np.tanh(gl) / zt
        else:                                   # T302 winding: 1:10 voltage sample, about 2 uH magnetising
            zl = 1j * w * 2e-6 + 2.0
            yin = 1 / (zt * (zl + zt * np.tanh(gl)) / (zt + zl * np.tanh(gl)))
        parts.append(abcd_shunt(yin, f))
    parts += left_b + [abcd_shunt(1j * w * pad_c, f)]
    if toroid:
        parts.append(toroid_section())
    parts += [abcd_shunt(1j * w * pad_c, f)] + right
    parts += [abcd_shunt(1j * w * 0.1e-12, f), sel] + right_b + [tail]
    return cascade(parts)


def thermal(res, old):
    import t7_hf_line_heat as h
    print('\ntemperature rise of the strip, 2-D conduction (t7 model; copper 70 C; total conductor loss attributed to the strip)')
    print('  case                           I rms   old 0.34 mm   new %.1f mm' % W_HF)
    cases = [(1.8e6, 100), (28e6, 100), (54e6, 100), (144e6, 50), (430e6, 50)]
    for f, pw in cases:
        for swr in (1.0, 3.0):
            gam = (swr - 1) / (swr + 1)
            i = (1 + gam) * np.sqrt(pw / 50)               # current maximum along the line
            row = []
            for r, w, g, v in ((old, 0.34, 1.0, None), (res, W_HF, GAP, VOID)):
                dc = RHO_HOT / (w * 1e-3 * h.T_CU) * 1.15
                ra = losses(r, f, rho=RHO_HOT)[3]
                p_ = i ** 2 * max(ra, dc)
                row.append(h.conduction(w, p_, gap=g, void=v))
            print('  %6.1f MHz %3d W SWR %.0f      %.2f A   %8.1f K   %8.1f K' % (f / 1e6, pw, swr, i, row[0], row[1]))


def main():
    print('validation: old line, L2 solid, no pour, w 0.34 (t6: 49.99 ohm with mask)')
    r = line(0.34, None, None, fine=0.0085, side=6.0, top=5.0)
    print('  Z0 %.2f  eeff %.3f' % (r['z0'], r['eeff']))
    ac, ad, rstr, rall = losses(r, 450e6)
    print('  450 MHz: conductor %.2f dB/m (REVIEW-em3d-vs-qs.md: 1.21), dielectric %.2f dB/m [EST]' % (ac * 8.686, ad * 8.686))

    print('\nZ0 against the strip width (L3 reference, L1 pour gap 1.0, L2 void half width = w/2 + margin)')
    for m in (1.3, 2.6, 4.0):
        print('  margin %.1f: ' % m + '  '.join('w %.2f -> %.1f' % (w, line(w, 1.0, w / 2 + m, 0.012)['z0'])
                                              for w in (1.6, 1.9, 2.0, 2.1, 2.4)))
    print('  no coplanar pour, margin 2.6: ' + '  '.join('w %.2f -> %.1f' % (w, line(w, None, w / 2 + 2.6, 0.012)['z0'])
                                                       for w in (2.0, 2.2, 2.4, 2.5)))
    print('\nJLC etch profile (trace top 0.7 mil narrower than the base: mean width = drawn - 0.0089 mm per side...)')
    d = 0.7 * 0.0254 / 2
    for w in (1.95, 2.0, 2.05):
        print('  drawn %.2f: solver %.2f ohm, with etch %.2f ohm' % (w, line(w, 1.0, VOID, 0.008)['z0'],
                                                                    line(w - d, 1.0 + d / 2, VOID, 0.008)['z0']))
    print('\nchosen: w %.2f, pour gap %.2f, L2 void half width %.2f' % (W_HF, GAP, VOID))
    res = line(W_HF, GAP, VOID, 0.006)
    old = line(0.34, None, None, 0.006)
    print('  new Z0 %.2f ohm, eeff %.3f   (old Z0 %.2f, eeff %.3f)' % (res['z0'], res['eeff'], old['z0'], old['eeff']))
    print('\n  loss per metre [dB/m]: conductor (strip + all returns, copper at 20 C, rough x1.1) + dielectric (tan d 0.02 [EST])')
    for f in (1.8e6, 54e6, 144e6, 450e6):
        n, o = losses(res, f), losses(old, f)
        print('  %6.1f MHz  new %.3f + %.3f = %.3f   old %.3f + %.3f = %.3f' % (
            f / 1e6, n[0] * 8.686, n[1] * 8.686, (n[0] + n[1]) * 8.686, o[0] * 8.686, o[1] * 8.686, (o[0] + o[1]) * 8.686))
    thermal(res, old)
    return res, old


def cascade_report():
    f = np.array([1.8e6, 28e6, 54e6, 100e6, 144e6, 300e6, 430e6, 450e6])
    print('\nreturn loss / insertion loss of the PCB part of the through path (J302 .. J301), cascaded model [EST parasitics]')
    print('  f MHz              ' + ''.join('%8.1f' % (x / 1e6) for x in f))
    for label, tap, tor in (('line only, no tap', False, False), ('+ T302 tap stub 8.4 mm (open: worst case)', True, False),
                            ('+ toroid section (t5 nominal estimate)', True, True)):
        for new in (False, True):
            m = through_path(new, f, toroid=tor, tap=tap, tap_load='open')
            s11_, s21_ = s11(m)
            print('  %-42s %s RL %s dB' % (label, 'new' if new else 'old', ''.join('%7.1f ' % v for v in -20 * np.log10(abs(s11_)))))
            print('  %-42s %s IL %s dB' % ('', 'new' if new else 'old', ''.join('%7.3f ' % v for v in -20 * np.log10(abs(s21_)))))


if __name__ == '__main__' and len(sys.argv) == 1:
    import io
    buf, old_out = io.StringIO(), sys.stdout

    class Tee:
        def write(self, x):
            old_out.write(x)
            buf.write(x)

        def flush(self):
            old_out.flush()
    sys.stdout = Tee()
    main()
    cascade_report()
    sys.stdout = old_out
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 't8_hf_wide.txt'), 'w') as fh:
        fh.write(buf.getvalue())
