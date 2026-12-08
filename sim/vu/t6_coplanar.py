"""2-D quasi-TEM solver with a coplanar ground pour on L1, for the rev 0.7 layout (fix round 1).

Same finite-integration scheme as fdsolver.py, but numpy only (a block-tridiagonal direct solve instead of
scipy) and with ground copper beside the strips, which fdsolver.py cannot describe. Run with any Python that
has numpy:

    python3 sim/vu/t6_coplanar.py

Stack: JLC04161H-7628, h = 0.2104 mm, er 4.4, L1 copper 40.6 um (plated), mask er 3.8, 30.5 um on laminate,
15.2 um on copper (the values of fdsolver.py / REVIEW-em3d-vs-qs.md). The line above L2 only; L2 is solid.
"""
import numpy as np

np.seterr(all='ignore')                       # Apple Accelerate raises spurious FPU flags in matmul

C0 = 299792458.0
EPS0 = 8.8541878128e-12
H, ER, T = 0.2104, 4.4, 0.0406
MASK_ER, MASK_LAM, MASK_CU = 3.8, 0.0305, 0.0152


def axis(marks, fine, coarse_ratio, lo, hi):
    """nodes that include every mark; step `fine` near the marks, growing geometrically away from them"""
    marks = sorted(set(round(m, 5) for m in marks))
    x = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        n = max(1, int(np.ceil((b - a) / fine)))
        if b - a > 24 * fine:                      # long stretch: fine at both ends, graded in the middle
            left, step, right = [a], fine, [b]
            while left[-1] + step < right[-1] - step:
                left.append(left[-1] + step)
                right.append(right[-1] - step)
                step *= coarse_ratio
            seq = left + right[::-1]
        else:
            seq = list(np.linspace(a, b, n + 1))
        x += seq[1:]
    for sign, end in ((-1, lo), (1, hi)):
        step, v, ext = fine, x[0] if sign < 0 else x[-1], []
        while (end - v) * sign > 0:
            step *= coarse_ratio
            v += sign * step
            ext.append(v)
        x = ext[::-1] + x if sign < 0 else x + ext
    return np.array(x)


def solve(strips, volts, grounds, mask=True, fine=0.0085):
    """strips: [(x0, x1)] on L1; volts: one per strip; grounds: [(x0, x1)] L1 ground copper.
    Returns the field energy integral phi^T A phi (times eps0 = capacitance per metre for 1 V)."""
    xs_m = [v for s in strips + grounds for v in s if abs(v) < 6]
    lo = min(s[0] for s in strips) - 6.0
    hi = max(s[1] for s in strips) + 6.0
    xs = axis(xs_m, fine, 1.12, lo, hi)
    ys = axis([0.0, H, H + MASK_LAM, H + T, H + T + MASK_CU], fine, 1.14, 0.0, H + 5.0)
    ys = ys[ys >= -1e-9]
    nx, ny = len(xs), len(ys)
    dx, dy = np.diff(xs), np.diff(ys)
    xc, yc = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2
    X, Y = np.meshgrid(xc, yc, indexing='ij')
    eps = np.ones_like(X)
    eps[Y < H] = ER
    metal = [(a, b) for a, b in strips + grounds]
    if mask is True:
        eps[(Y > H) & (Y < H + MASK_LAM)] = MASK_ER
        for a, b in metal:
            eps[(X > a - MASK_CU) & (X < b + MASK_CU) & (Y > H) & (Y < H + T + MASK_CU)] = MASK_ER
    elif mask == 'air':
        eps[:] = 1.0
    fixed = np.zeros((nx, ny), bool)
    val = np.zeros((nx, ny))
    fixed[:, 0] = fixed[:, -1] = True
    fixed[0, :] = fixed[-1, :] = True
    jj = (ys >= H - 1e-6) & (ys <= H + T + 1e-6)
    for (a, b), v in list(zip(strips, volts)) + [(g, 0.0) for g in grounds]:
        ii = (xs >= a - 2e-5) & (xs <= b + 2e-5)           # axis() rounds its marks to 1e-5 mm
        sel = np.ix_(ii, jj)
        fixed[sel] = True
        val[sel] = v
    # conductances between neighbouring nodes
    lo_ = np.zeros((nx - 1, ny))
    lo_[:, 1:] += eps * dy[None, :]
    lo_[:, :-1] += eps * dy[None, :]
    gx = 0.5 * lo_ / dx[:, None]
    side = np.zeros((nx, ny - 1))
    side[1:, :] += eps * dx[:, None]
    side[:-1, :] += eps * dx[:, None]
    gy = 0.5 * side / dy[None, :]
    diag = np.zeros((nx, ny))
    diag[:-1, :] += gx
    diag[1:, :] += gx
    diag[:, :-1] += gy
    diag[:, 1:] += gy
    # block Thomas along x: A_i = tridiagonal block (size ny), coupling blocks are diagonal
    free = ~fixed
    Cinv, d = [], []
    for i in range(nx):
        A = np.diag(diag[i]) - np.diag(gy[i], 1) - np.diag(gy[i], -1)
        rhs = np.zeros(ny)
        f = free[i]
        # move fixed neighbours inside the column to the right-hand side
        rhs -= A[:, ~f] @ val[i, ~f]
        for k, g in ((i - 1, gx[i - 1] if i > 0 else None), (i + 1, gx[i] if i < nx - 1 else None)):
            if g is not None:
                rhs += np.where(free[k], 0.0, g * val[k])
        A[~f, :] = 0
        A[:, ~f] = 0
        A[~f, ~f] = 1.0
        rhs[~f] = val[i, ~f]
        if i > 0:
            B = -gx[i - 1] * free[i] * free[i - 1]
            A = A - B[:, None] * Cinv[-1] * B[None, :]
            rhs = rhs - B * d[-1]
        inv = np.linalg.inv(A)
        Cinv.append(inv)
        d.append(inv @ rhs)
    phi = np.zeros((nx, ny))
    phi[-1] = d[-1]
    for i in range(nx - 2, -1, -1):
        B = -gx[i] * free[i] * free[i + 1]
        phi[i] = d[i] - Cinv[i] @ (B * phi[i + 1])
    assert np.isfinite(phi).all()
    return float(np.sum(gx * (phi[1:] - phi[:-1]) ** 2) + np.sum(gy * (phi[:, 1:] - phi[:, :-1]) ** 2))


def z_from(strips, volts, grounds, lines, mask=True, fine=0.0085):
    cd = solve(strips, volts, grounds, mask, fine) * EPS0 / lines
    ca = solve(strips, volts, grounds, 'air', fine) * EPS0 / lines
    return 1.0 / (C0 * np.sqrt(cd * ca)), cd / ca


def pour(x0, x1, gap):
    return [] if gap is None else [(-20.0, x0 - gap), (x1 + gap, 20.0)]


def single(w, gap=None, mask=True, **kw):
    s = (-w / 2, w / 2)
    return z_from([s], [1.0], pour(*s, gap), 1, mask, **kw)


def coupled(w, s, gap=None, mask=True, **kw):
    """-> (Z even, Z odd, eps even, eps odd); gap: coplanar ground outside the pair"""
    strips = [(-s / 2 - w, -s / 2), (s / 2, s / 2 + w)]
    g = pour(strips[0][0], strips[1][1], gap)
    ze, ee = z_from(strips, [1.0, 1.0], g, 2, mask, **kw)
    zo, eo = z_from(strips, [1.0, -1.0], g, 2, mask, **kw)
    return ze, zo, ee, eo


ETCH = 0.7 * 0.0254          # JLC calculator guide: trace top = base width - 0.7 mil


def etched():
    """the same lines with JLC's trapezoid, taken as a rectangle of the mean width (gap grows by as much)"""
    d = ETCH / 2
    print('\nwith the JLC etch profile (mean width = drawn - %.4f mm)' % d)
    print('  single 0.34, no pour      Z0 %.2f' % single(0.34 - d)[0])
    print('  single 0.34, pour 0.4     Z0 %.2f' % single(0.34 - d, 0.4 + d / 2)[0])
    print('  single 0.34, pour 1.0     Z0 %.2f' % single(0.34 - d, 1.0 + d / 2)[0])
    ze, zo, _, _ = coupled(0.337 - d, 0.35 + d, 1.05 + d / 2)
    print('  coupler 0.337 / 0.35      Ze %.2f  Zo %.2f  sqrt(ZeZo) %.2f' % (ze, zo, np.sqrt(ze * zo)))
    print('  USB 0.21 / 0.15           Zdiff %.1f' % (2 * coupled(0.21 - d, 0.15 + d, 0.25)[1]))


def main():
    print('validation (REVIEW-em3d-vs-qs.md: single 0.34 = 50.24 with mask, 52.13 without; pair 55.21 / 45.26)')
    print('  single w 0.34, mask     %.2f ohm' % single(0.34)[0])
    print('  single w 0.34, no mask  %.2f ohm' % single(0.34, mask=False)[0])
    print('  pair w 0.3375 s 0.35    Ze %.2f  Zo %.2f' % coupled(0.3375, 0.35)[:2])
    print('\nsingle line w 0.34 against the coplanar clearance (L1 pour on both sides)')
    for gap in (None, 1.05, 1.0, 0.4, 0.3):
        z, e = single(0.34, gap)
        print('  clearance %-5s Z0 %.2f ohm, eps_eff %.3f' % (gap or 'inf', z, e))
    print('\nVU coupled section w 0.337, gap 0.35, against the pour clearance')
    for gap in (None, 1.05, 0.306):
        ze, zo, _, _ = coupled(0.337, 0.35, gap)
        print('  clearance %-5s Ze %.2f  Zo %.2f  sqrt(ZeZo) %.2f  k %.4f' % (
            gap or 'inf', ze, zo, np.sqrt(ze * zo), (ze - zo) / (ze + zo)))
    print('\nHF line width (pour 1.0 mm)')
    for w in (0.34, 0.40, 0.50):
        print('  w %.2f  Z0 %.2f ohm' % (w, single(w, 1.0)[0]))
    print('\nUSB pair, differential impedance = 2 x Z odd, pour 0.25 mm outside the pair')
    for w, s in ((0.22, 0.15), (0.26, 0.15), (0.28, 0.15), (0.30, 0.15), (0.32, 0.15), (0.30, 0.20), (0.20, 0.15), (0.21, 0.15)):
        zo = coupled(w, s, 0.25)[1]
        print('  w %.2f gap %.2f  Zdiff %.1f ohm' % (w, s, 2 * zo))
    etched()


if __name__ == '__main__':
    main()
