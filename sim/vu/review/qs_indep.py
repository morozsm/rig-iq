"""Independent quasi-static re-derivation (reviewer's code, nothing imported from the studies under review).

 1. Hammerstad-Jensen / Kirschning-Jansen closed-form coupled microstrip (static even/odd Z0, eps_eff)
 2. Own 2-D finite-volume (cell-centred) electrostatic solver, different discretisation than fdsolver.py
 3. Coupler S-parameters (a) analytic even/odd ABCD, (b) brute-force circuit: coupled-LC ladder + explicit
    bridging capacitor, solved by nodal analysis (checks the '2*Cc in odd mode' claim and the S-matrix algebra)
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

C0 = 299792458.0
EPS0 = 8.8541878128e-12
MU0 = 4e-7 * np.pi


# ---------------------------------------------------------------- 1. closed form (zero thickness, no mask)
def hj_single(u, er):
    """Hammerstad-Jensen static Z0 and eps_eff (t = 0)"""
    a = 1 + np.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49 + np.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * np.pi - 6) * np.exp(-((30.666 / u) ** 0.7528))
    z01 = 60 * np.log(f / u + np.sqrt(1 + (2 / u) ** 2))
    return z01 / np.sqrt(ee), ee, z01


def kj_coupled(w, s, h, er):
    """Kirschning-Jansen (1984) static even/odd Z0 and eps_eff for coupled microstrip, t=0, open top."""
    u, g = w / h, s / h
    Z1, ee1, z01 = hj_single(u, er)
    # even-mode eps_eff
    v = u * (20 + g**2) / (10 + g**2) + g * np.exp(-g)
    a = 1 + np.log((v**4 + (v / 52) ** 2) / (v**4 + 0.432)) / 49 + np.log(1 + (v / 18.7) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    ee_e = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / v) ** (-a * b)
    # odd mode
    a0 = 0.7287 * (ee1 - (er + 1) / 2) * (1 - np.exp(-0.179 * u))
    b0 = 0.747 * er / (0.15 + er)
    c0 = b0 - (b0 - 0.207) * np.exp(-0.414 * u)
    d0 = 0.593 + 0.694 * np.exp(-0.562 * u)
    ee_o = ((er + 1) / 2 + a0 - ee1) * np.exp(-c0 * g**d0) + ee1
    # impedances
    Q1 = 0.8695 * u**0.194
    Q2 = 1 + 0.7519 * g + 0.189 * g**2.31
    Q3 = 0.1975 + (16.6 + (8.4 / g) ** 6) ** (-0.387) + np.log(g**10 / (1 + (g / 3.4) ** 10)) / 241
    Q4 = 2 * Q1 / Q2 / (np.exp(-g) * u**Q3 + (2 - np.exp(-g)) * u ** (-Q3))
    Q5 = 1.794 + 1.14 * np.log(1 + 0.638 / (g + 0.517 * g**2.43))
    Q6 = 0.2305 + np.log(g**10 / (1 + (g / 5.8) ** 10)) / 281.3 + np.log(1 + 0.598 * g**1.154) / 5.1
    Q7 = (10 + 190 * g**2) / (1 + 82.3 * g**3)
    Q8 = np.exp(-6.5 - 0.95 * np.log(g) - (g / 0.15) ** 5)
    Q9 = np.log(Q7) * (Q8 + 1 / 16.5)
    Q10 = (Q2 * Q4 - Q5 * np.exp(np.log(u) * Q6 * u ** (-Q9))) / Q2
    Ze = Z1 * np.sqrt(ee1 / ee_e) / (1 - Z1 / 377 * np.sqrt(ee1) * Q4)
    Zo = Z1 * np.sqrt(ee1 / ee_o) / (1 - Z1 / 377 * np.sqrt(ee1) * Q10)
    return dict(Ze=Ze, Zo=Zo, ee_e=ee_e, ee_o=ee_o, Z1=Z1, ee1=ee1)


# ---------------------------------------------------------------- 2. own 2-D solver
def _grid(edges_fine, lo, hi, dmin, growth=1.12):
    """nonuniform 1-D grid: uniform dmin inside [edges_fine], geometric growth outside, node lines list"""
    a, b = edges_fine
    xs = list(np.arange(a, b + 1e-12, dmin))
    if abs(xs[-1] - b) > 1e-9:
        xs.append(b)
    d = dmin
    while xs[-1] < hi:
        d *= growth
        xs.append(xs[-1] + d)
    d = dmin
    while xs[0] > lo:
        d *= growth
        xs.insert(0, xs[0] - d)
    return np.array(xs)


def solve_cap(eps_fun, cond_fun, xnodes, ynodes, neumann_left):
    """cell-centred finite-volume electrostatics, strip(s)=cond id 1 at 1 V, box walls grounded
    (left wall Neumann if neumann_left).  Returns W/eps0 (= 0.5*phi'A phi) per metre."""
    xc = 0.5 * (xnodes[1:] + xnodes[:-1]); yc = 0.5 * (ynodes[1:] + ynodes[:-1])
    dx = np.diff(xnodes); dy = np.diff(ynodes)
    nx, ny = len(xc), len(yc)
    X, Y = np.meshgrid(xc, yc, indexing="ij")
    eps = eps_fun(X, Y)
    cid = cond_fun(X, Y)
    hx = 0.5 * (dx[:-1] + dx[1:])      # centre-centre distances
    hy = 0.5 * (dy[:-1] + dy[1:])
    gx = (2 * eps[:-1, :] * eps[1:, :] / (eps[:-1, :] + eps[1:, :])) * dy[None, :] / hx[:, None]
    gy = (2 * eps[:, :-1] * eps[:, 1:] / (eps[:, :-1] + eps[:, 1:])) * dx[:, None] / hy[None, :]
    idx = np.arange(nx * ny).reshape(nx, ny)
    rows, cols, vals = [], [], []
    for (a, b, g) in ((idx[:-1, :].ravel(), idx[1:, :].ravel(), gx.ravel()), (idx[:, :-1].ravel(), idx[:, 1:].ravel(), gy.ravel())):
        rows += [a, b, a, b]; cols += [b, a, a, b]; vals += [-g, -g, g, g]
    walls = [(idx[-1, :], eps[-1, :] * dy / (0.5 * dx[-1])), (idx[:, 0], eps[:, 0] * dx / (0.5 * dy[0])),
             (idx[:, -1], eps[:, -1] * dx / (0.5 * dy[-1]))]
    if not neumann_left:
        walls.append((idx[0, :], eps[0, :] * dy / (0.5 * dx[0])))
    for sl, geo in walls:
        rows.append(sl); cols.append(sl); vals.append(geo)
    A = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nx * ny, nx * ny)).tocsr()
    fixed = (cid.ravel() > 0)
    v = np.zeros(nx * ny); v[fixed] = 1.0
    free = np.where(~fixed)[0]; fx = np.where(fixed)[0]
    rhs = -A[free][:, fx] @ v[fx]
    sol = spl.spsolve(A[free][:, free].tocsc(), rhs)
    ph = v.copy(); ph[free] = sol
    return 0.5 * ph @ (A @ ph)


def modes_2d(w, s, h, er, t=0.0, mask=None, dmin=0.008, X=10.0, Y=10.0, single=False):
    """Even/odd (Z0, eps_eff) for coupled microstrip, mm units.  mask = dict(er, t_lam, t_cu, side)
       t_lam: mask thickness on bare laminate; t_cu: on top of copper; side: sideways overhang of the top coat
       (mask also fills the copper side walls).  t=0 -> strip is one cell row (dmin) thick (approximation of zero thickness).
       single=True: single strip of width w (centred on x=0 by using the 'even' half-structure with s -> 0)."""
    tt = t if t > 0 else dmin
    res = {}
    modes = ("even",) if single else ("even", "odd")
    for mode in modes:
        C = {}
        for medium in ("diel", "air"):
            xa0 = 0.0 if single else s / 2
            xa1 = xa0 + (w / 2 if single else w)
            xn = _grid((0.0, xa1 + 0.15), 0.0, X, dmin)
            yn = _grid((0.0, h + tt + 0.1), 0.0, Y, dmin)
            def snap(arr, val):
                i = np.argmin(abs(arr - val)); arr[i] = val
            for val in (xa0, xa1):
                snap(xn, val)
            for val in (h, h + tt):
                snap(yn, val)
            if mask:
                snap(yn, h + mask["t_lam"]); snap(yn, h + tt + mask["t_cu"])
            def eps_fun(Xc, Yc, medium=medium, xa0=xa0, xa1=xa1):
                e = np.ones_like(Xc)
                if medium == "diel":
                    e[Yc < h] = er
                    if mask:
                        em = mask["er"]
                        e[(Yc >= h) & (Yc < h + mask["t_lam"])] = em
                        sd = mask["side"]
                        near = (Xc > xa0 - sd) & (Xc < xa1 + sd)
                        e[near & (Yc >= h) & (Yc < h + tt + mask["t_cu"])] = em
                return e
            def cond_fun(Xc, Yc, xa0=xa0, xa1=xa1):
                return ((Xc > xa0) & (Xc < xa1) & (Yc > h) & (Yc < h + tt)).astype(int)
            W = solve_cap(eps_fun, cond_fun, xn, yn, neumann_left=(mode == "even"))
            C[medium] = 2 * W * EPS0
        res[mode] = (1 / (C0 * np.sqrt(C["diel"] * C["air"])), C["diel"] / C["air"])
    return res


# ---------------------------------------------------------------- 3. coupler S-parameters
def loss_prop(f, Z, ee, alpha_c_fun=None, tand=0.0168, er=4.4):
    """complex propagation const of a mode: dielectric loss per Wheeler/Schneider filling-factor expression"""
    lam0 = C0 / f
    q = (ee - 1) / (er - 1)
    ad = np.pi / lam0 * er / np.sqrt(ee) * q * tand
    ac = 0.0 if alpha_c_fun is None else alpha_c_fun(f)
    return ac + ad + 1j * 2 * np.pi * f * np.sqrt(ee) / C0


def _abcd(Z, gl):
    return np.array([[np.cosh(gl), Z * np.sinh(gl)], [np.sinh(gl) / Z, np.cosh(gl)]])


def _s_from_abcd(M, z0=50.0):
    A, B, C, D = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    den = A + B / z0 + C * z0 + D
    return (A + B / z0 - C * z0 - D) / den, 2 / den


def coupler_eo(Ze, Zo, ee_e, ee_o, L, f, Cc=0.0, z0=50.0, ac_e=0.0, ac_o=0.0, tand=0.0168, er=4.4, pad_len=0.0):
    """analytic 4-port columns (S11,S21,S31,S41) from even/odd ABCD.  Cc: bridge between lines at each end.
    bridging C shows up as 2*Cc shunt in the odd mode only."""
    out = np.zeros((len(f), 4), complex)
    for n, ff in enumerate(f):
        ge = loss_prop(ff, Ze, ee_e, (lambda _f, a=ac_e: a * np.sqrt(_f / 450e6)), tand, er) * L
        go = loss_prop(ff, Zo, ee_o, (lambda _f, a=ac_o: a * np.sqrt(_f / 450e6)), tand, er) * L
        Me = _abcd(Ze, ge); Mo = _abcd(Zo, go)
        if Cc > 0:
            sh = np.array([[1, 0], [1j * 2 * np.pi * ff * 2 * Cc, 1]])
            Mo = sh @ Mo @ sh
        s11e, s21e = _s_from_abcd(Me, z0); s11o, s21o = _s_from_abcd(Mo, z0)
        out[n] = [(s11e + s11o) / 2, (s21e + s21o) / 2, (s11e - s11o) / 2, (s21e - s21o) / 2]
    return out


def coupler_ladder(Ze, Zo, ee_e, ee_o, L, f, Cc=0.0, z0=50.0, N=400, tand=0.0, er=4.4, rs_coef=None):
    """Brute force: lossless coupled LC ladder (N sections) + explicit bridging capacitors between the two
    line end nodes, solved with nodal analysis; 50 ohm terminations at the four ends.  Independent of the
    even/odd S-matrix algebra.  Per-unit-length matrices from even/odd data:
      Le=Ze sqrt(ee)/c, Lo=Zo sqrt(eo)/c, Ce=sqrt(ee)/(c Ze), Co=sqrt(eo)/(c Zo)
      L11=(Le+Lo)/2, L12=(Le-Lo)/2 ; Cg=Ce (each line to ground), Cm=(Co-Ce)/2 (between lines).
    Dielectric loss included as a conductance G = w C tand_eff (scaled by filling): optional (tand).
    """
    Le, Lo = Ze * np.sqrt(ee_e) / C0, Zo * np.sqrt(ee_o) / C0
    Ce, Co = np.sqrt(ee_e) / (C0 * Ze), np.sqrt(ee_o) / (C0 * Zo)
    L11, L12 = (Le + Lo) / 2, (Le - Lo) / 2
    Cg, Cm = Ce, (Co - Ce) / 2
    dz = L / N
    Lm = np.array([[L11, L12], [L12, L11]]) * dz
    res = np.zeros((len(f), 4), complex)
    nn = N + 1                              # nodes per line
    for k, ff in enumerate(f):
        w = 2 * np.pi * ff
        # dielectric loss: fraction of C that is dielectric-filled ~ q=(ee-1)/(er-1); G=w*tand*C*q (per mode, approx)
        qe, qo = (ee_e - 1) / (er - 1), (ee_o - 1) / (er - 1)
        Gg = w * tand * Ce * qe; Gm = (w * tand * Co * qo - Gg) / 2
        Yser = np.linalg.inv(1j * w * Lm)                       # 2x2
        n_tot = 2 * nn
        Y = np.zeros((n_tot, n_tot), complex)
        a = np.arange(N); b = a + 1
        for i in range(2):
            for j in range(2):
                ia = a + i * nn; ib = b + i * nn; ja = a + j * nn; jb = b + j * nn
                y = Yser[i, j]
                np.add.at(Y, (ia, ja), y); np.add.at(Y, (ib, jb), y)
                np.add.at(Y, (ia, jb), -y); np.add.at(Y, (ib, ja), -y)
        # shunt caps (half at ends) - trapezoid
        wgt = np.full(nn, dz); wgt[0] = wgt[-1] = dz / 2
        for i in range(2):
            Y[np.arange(nn) + i * nn, np.arange(nn) + i * nn] += (1j * w * (Cg + Cm) + Gg + Gm) * wgt   # Cg+Cm to gnd
        # mutual cap between line nodes
        for kk in range(nn):
            ym = (1j * w * (-Cm) - Gm) * wgt[kk]       # off-diagonal between line1 node kk and line2 node kk (Maxwell form)
            Y[kk, kk + nn] += ym; Y[kk + nn, kk] += ym
        # NOTE Maxwell matrix: C_total_to_ground per line = Cg (even mode) -> diag Cg+Cm, off-diag -Cm  => self (Cg+Cm)? we used (Cg+Cm) diag
        if Cc:
            yc = 1j * w * Cc
            for (n1, n2) in ((0, nn), (N, N + nn)):
                Y[n1, n1] += yc; Y[n2, n2] += yc; Y[n1, n2] -= yc; Y[n2, n1] -= yc
        ports = [0, N, nn, nn + N]       # 1: main left, 2: main right, 3: sec left, 4: sec right
        for p in ports:
            Y[p, p] += 1 / z0
        # drive port 1 with 1 A Norton -> v ; S_i1 = 2 v_i/ (2 sqrt..)  with Thevenin 2V : v_i/ (1V) etc.
        I = np.zeros(n_tot, complex); I[0] = 2.0 / z0     # 2 V source behind 50 ohm
        v = np.linalg.solve(Y, I)
        res[k] = [v[0] - 1, v[N], v[nn], v[nn + N]]     # a1 = 1 -> S11 = v1 - 1 ; S21 = v2 ...
    return res
