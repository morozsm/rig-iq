"""2-D electrostatic (quasi-TEM) solver for single / coupled microstrip and stripline
cross-sections. Finite-integration (FIT) scheme on a graded tensor grid, sparse direct solve.

Returns per-mode capacitance, Z0, effective permittivity and (Wheeler incremental-inductance)
conductor attenuation. Validated against Hammerstad-Jensen in selftest() (run: python fdsolver.py).
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

C0 = 299792458.0
EPS0 = 8.8541878128e-12
MU0 = 4e-7 * np.pi

D = 0.0066  # fine grid step, mm


def _axis(n_fine, grow, total, d=D, ratio=1.06):
    """uniform fine nodes 0..n_fine*d then geometric growth to >= total (mm)"""
    x = list(np.arange(0, n_fine + 1) * d)
    step = d
    while x[-1] < total:
        step *= ratio
        x.append(x[-1] + step)
    return np.array(x)


def solve_modes(layers, strip_w, gap, t, y_cond, mode, eps_override=None, mask=None,
                x_box=8.0, y_box=None, single=False, shrink=0.0):
    """layers: list of (y0,y1,eps) in mm from y=0 (ground).  Conductor strip(s) occupy
    y in [y_cond, y_cond+t].  Strip A spans x in [gap/2, gap/2+w] (symmetry plane at x=0).
    mode: 'even' (Neumann at x=0) or 'odd' (Dirichlet at x=0).  single=True: strip straddles
    x=0 with Neumann (full width 2*strip_w... here strip_w is HALF width).
    shrink: Wheeler incremental recession (mm) applied to every conductor wall (strip walls +
    ground plane(s)).  y_box: top wall (mm); if None uses y_cond+t+8 (open-ish box)
    Returns capacitance per mode per line [F/m] for given eps map and for air."""
    res = {}
    top = max(l[1] for l in layers)
    if y_box is None:
        y_box = top + 8.0
    for medium in ("diel", "air"):
        # ---- grid
        xa0 = 0.0 if single else gap / 2.0
        xa1 = xa0 + strip_w
        nxf = int(round((xa1 + 0.6 + shrink * 0) / D))
        xs = _axis(nxf, None, x_box)
        # snap strip edges to nodes
        i0 = int(round(xa0 / D)); i1 = int(round(xa1 / D))
        ytop_c = y_cond + t
        nyf = int(round((ytop_c + 0.35) / D))
        ys = _axis(nyf, None, y_box)
        # for stripline put the top plane exactly: truncate/shift
        ys = ys[ys <= y_box - 1e-9]
        ys = np.append(ys, y_box)
        nx, ny = len(xs), len(ys)
        dx = np.diff(xs); dy = np.diff(ys)
        xc = 0.5 * (xs[1:] + xs[:-1]); yc = 0.5 * (ys[1:] + ys[:-1])
        eps = np.ones((nx - 1, ny - 1))
        if medium == "diel":
            for (y0, y1, e) in layers:
                eps[:, (yc > y0) & (yc < y1)] = e
            if mask is not None:
                tm1, tm2, em = mask  # thickness on laminate, on copper, eps
                yl = layers[-1][1] if y_cond > 0.5 * top and False else y_cond  # laminate surface = conductor bottom
                Xc, Yc = np.meshgrid(xc, yc, indexing="ij")
                inA = (Xc > xs[i0] - tm2) & (Xc < xs[i1] + tm2)
                if not single:
                    pass
                cond = (Xc > xs[i0]) & (Xc < xs[i1]) & (Yc > yl) & (Yc < yl + t)
                m1 = (Yc > yl) & (Yc < yl + tm1) & ~cond
                m2 = inA & (Yc > yl + t) & (Yc < yl + t + tm2) & ~cond
                m3 = inA & (Yc > yl) & (Yc < yl + t) & ~cond
                eps[(m1 | m2 | m3)] = em
        # ---- conductor nodes
        j0 = int(np.argmin(abs(ys - y_cond))); j1 = int(np.argmin(abs(ys - (y_cond + t))))
        # incremental recession by 'shrink' in nodes (only used for Wheeler derivative)
        sn = int(round(shrink / D))
        phi = np.full((nx, ny), np.nan)
        fixed = np.zeros((nx, ny), bool)
        val = np.zeros((nx, ny))
        # walls
        fixed[:, 0] = True            # ground (shrink handled by shifting dielectric below: simply move strip up)
        fixed[:, -1] = True
        fixed[-1, :] = True
        if mode == "odd" and not single:
            fixed[0, :] = True
        a0, a1 = i0 + sn, i1 - sn
        b0, b1 = j0 + sn, j1 - sn
        if a1 < a0: a1 = a0
        if b1 < b0: b1 = b0
        fixed[a0:a1 + 1, b0:b1 + 1] = True
        val[a0:a1 + 1, b0:b1 + 1] = 1.0
        # recession of ground plane(s): extend dielectric by sn cells -> emulate by ground
        # node moving: we shift the bottom Dirichlet row up->down not possible; instead we
        # add sn*D to every dielectric thickness by treating ground at row 0 and inserting
        # the extra distance as dielectric of the first layer (done via 'layers' by caller).
        # ---- conductances
        ep = np.zeros((nx + 1, ny + 1)); ep[1:-1, 1:-1] = eps
        dxp = np.concatenate([[0], dx, [0]]); dyp = np.concatenate([[0], dy, [0]])
        # gx[i,j]: (i,j)-(i+1,j)
        gx = (ep[1:-1, :-1][:, :] * 0)  # placeholder
        e_lo = np.zeros((nx - 1, ny)); e_hi = np.zeros((nx - 1, ny))
        e_lo[:, 1:] = eps * dy[None, :]       # cell (i,j-1) -> node j  (uses dy[j-1])
        e_hi[:, :-1] = eps * dy[None, :]      # cell (i,j)   -> node j
        gx = 0.5 * (e_lo + e_hi) / dx[:, None]
        e_l = np.zeros((nx, ny - 1)); e_r = np.zeros((nx, ny - 1))
        e_l[1:, :] = eps * dx[:, None]
        e_r[:-1, :] = eps * dx[:, None]
        gy = 0.5 * (e_l + e_r) / dy[None, :]
        idx = np.arange(nx * ny).reshape(nx, ny)
        rows = []; cols = []; data = []
        a = idx[:-1, :].ravel(); b = idx[1:, :].ravel(); g = gx.ravel()
        rows += [a, b]; cols += [b, a]; data += [-g, -g]
        a2 = idx[:, :-1].ravel(); b2 = idx[:, 1:].ravel(); g2 = gy.ravel()
        rows += [a2, b2]; cols += [b2, a2]; data += [-g2, -g2]
        A = sp.coo_matrix((np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))),
                          shape=(nx * ny, nx * ny)).tocsr()
        diag = -np.asarray(A.sum(axis=1)).ravel()
        A = A + sp.diags(diag)
        fx = fixed.ravel(); v = val.ravel()
        free = np.where(~fx)[0]; fix = np.where(fx)[0]
        rhs = -A[free][:, fix] @ v[fix]
        sol = spl.spsolve(A[free][:, free].tocsc(), rhs)
        ph = v.copy(); ph[free] = sol
        W = 0.5 * ph @ (A @ ph)   # energy per unit eps0 (dimensionless, per metre of mm-units cancel)
        # Capacitance of the half structure: C_half = 2W/V^2 *eps0 ; per-line capacitance:
        #   single strip mirrored: C = 2*C_half ; coupled mode: C_line = C_half
        Chalf = 2 * W * EPS0
        res[medium] = Chalf * (2.0 if single else 1.0)
    return res["diel"], res["air"]


def zeff(cd, ca):
    return 1.0 / (C0 * np.sqrt(cd * ca)), cd / ca, 1.0 / (C0 * ca)   # Z0, eps_eff, Z_air


def ms_modes(w, s, h, er, t, mask=None, delta=0.0):
    """even/odd (Z0, eps_eff, Zair) for coupled microstrip.  delta>0: Wheeler recession of all
    metal walls by delta [mm] (ground plane, strip bottom/top/sides)."""
    L = [(0.0, h + 2 * delta, er)]
    out = {}
    for m in ("even", "odd"):
        cd, ca = solve_modes(L, w - 2 * delta, s + 2 * delta, t - 2 * delta, h + 2 * delta, m, mask=mask)
        out[m] = zeff(cd, ca)
    return out


def ms_single(w, h, er, t, mask=None, delta=0.0):
    L = [(0.0, h + 2 * delta, er)]
    cd, ca = solve_modes(L, (w - 2 * delta) / 2, 0.0, t - 2 * delta, h + 2 * delta, "even", mask=mask, single=True)
    return zeff(cd, ca)


def alpha_c(f, Z0, Za, Za_d, delta, sigma=5.8e7, rough_rms_um=0.0):
    """Wheeler incremental-inductance conductor attenuation [Np/m]; Za_d = Z_air with recession."""
    ds = 1.0 / np.sqrt(np.pi * f * MU0 * sigma)
    a = (2 * np.pi * f / (2 * C0 * Z0)) * (ds / 2 / (delta * 1e-3)) * (Za_d - Za)
    if rough_rms_um > 0:
        a = a * (1 + (2 / np.pi) * np.arctan(1.4 * (rough_rms_um * 1e-6 / ds) ** 2))
    return a


# ---- closed-form reference: Hammerstad-Jensen (zero thickness) -----------------------------
def hammerstad(w, h, er):
    u = w / h
    a = 1 + np.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49 + np.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * np.pi - 6) * np.exp(-((30.666 / u) ** 0.7528))
    z01 = 60 * np.log(f / u + np.sqrt(1 + (2 / u) ** 2))
    return z01 / np.sqrt(ee), ee


def selftest():
    h, er = 0.2104, 4.4
    print("w[mm]  Z0_fd(t=0)  Z0_fd(t=40um)  Z0_HJ(t=0)   eeff_fd  eeff_HJ")
    for w in (0.25, 0.35, 0.40, 0.5, 0.8):
        z0, e0, _ = ms_single(w, h, er, 0.0066)  # ~zero-thickness (1 cell)
        z1, e1, za1 = ms_single(w, h, er, 0.0396)
        zh, eh = hammerstad(w, h, er)
        print(f"{w:5.2f}  {z0:8.2f}  {z1:10.2f}  {zh:10.2f}   {e0:6.3f}  {eh:6.3f}")
    # conductor loss check at 450 MHz vs Hammerstad-Jensen closed form (smooth copper)
    w=0.37; z, e, za = ms_single(w, 0.2112, 4.4, 0.0396)
    zd, ed, zad = ms_single(w, 0.2112, 4.4, 0.0396, delta=D)
    a = alpha_c(450e6, z, za, zad, D) * 8.686
    rs = np.sqrt(np.pi*450e6*MU0/5.8e7)
    print(f"alpha_c(450MHz, w=0.37, smooth Cu) = {a:.2f} dB/m ;  crude Rs/(Z0 w) = {rs/(z*w*1e-3)*8.686:.2f} dB/m")


if __name__ == "__main__":
    selftest()
