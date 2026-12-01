"""Independent 2-D quasi-static FEM (scikit-fem, P1 triangles on a graded tensor mesh).  Reviewer's code.
Strip(s) over ground y=0, optional soldermask / finite copper thickness, even/odd modes by symmetry plane x=0.
Units mm.  Returns Z0 and eps_eff per mode from the dielectric and air capacitances."""
import numpy as np
from skfem import MeshTri, Basis, ElementTriP1, BilinearForm, asm
from skfem.helpers import dot, grad
import scipy.sparse.linalg as spl

C0 = 299792458.0

def graded(keys, dfine, r, dmax, lo, hi, span=2.0):
    pts = {round(k, 9) for k in keys} | {lo, hi}
    for k in keys:
        for sg in (+1, -1):
            d, pos = dfine, k
            while abs(pos - k) < span:
                pos += sg * d
                if lo < pos < hi:
                    pts.add(round(pos, 9))
                d = min(d * r, dmax)
    p = np.array(sorted(pts))
    # fill coarse gaps up to hi/lo
    out = [p[0]]
    for a in p[1:]:
        while a - out[-1] > dmax * 1.0001:
            out.append(out[-1] + dmax)
        out.append(a)
    out = np.array(out)
    keep = [out[0]]
    for a in out[1:]:
        if a - keep[-1] > dfine * 0.4 or abs(a - hi) < 1e-9:
            keep.append(a)
    keep = np.array(keep)
    # make sure all keys are present exactly
    for k in keys:
        if np.min(abs(keep - k)) > 1e-9:
            keep = np.sort(np.append(keep, k))
    return keep

def solve(w, s, h, er, t, mask, mode, medium, single=False, block=None, X=20.0, Y=20.0, dfine=0.006, dedge=0.0015, r=1.25, dmax=1.5):
    """one capacitance: returns C/eps0 of the line (F/m / eps0)"""
    xa0 = 0.0 if single else s / 2
    xa1 = xa0 + (w / 2 if single else w)
    tt = t
    xkeys = [xa0, xa1, 0.0]
    ykeys = [0.0, h, h + tt]
    if mask:
        ykeys += [h + mask['t_lam'], h + tt + mask['t_cu']]
    xg = graded(xkeys, dedge, r, dmax, 0.0, X)
    yg = graded(ykeys, dedge, r, dmax, 0.0, Y)
    # uniform floor: the gap/strip need >= dfine resolution (graded gives dedge near edges, growth ~r)
    mesh = MeshTri.init_tensor(xg, yg)
    basis = Basis(mesh, ElementTriP1())
    # permittivity per element centroid
    cen = mesh.p[:, mesh.t].mean(axis=1)
    cx, cy = cen
    eps = np.ones(mesh.t.shape[1])
    if medium == 'diel':
        eps[cy < h] = er
        if mask:
            em = mask['er']
            eps[(cy >= h) & (cy < h + mask['t_lam'])] = em
            sd = mask['side']
            near = (cx > xa0 - sd) & (cx < xa1 + sd)
            eps[near & (cy >= h) & (cy < h + tt + mask['t_cu'])] = em
    if block and medium=='diel':
        x0,x1,y0,y1,eb=block
        eps[(cx>=x0)&(cx<=x1)&(cy>=y0)&(cy<=y1)]=eb
    # conductor elements: nodes inside closed rectangle are fixed; elements inside the strip must carry no energy -> they are fully fixed
    p = mesh.p
    tol = 1e-7
    cond = (p[0] >= xa0 - tol) & (p[0] <= xa1 + tol) & (p[1] >= h - tol) & (p[1] <= h + tt + tol)
    # element-wise epsilon as DG0 via loop-free form
    from skfem import ElementTriP0
    b0 = Basis(mesh, ElementTriP0(), quadrature=basis.quadrature) if False else None
    @BilinearForm
    def lap(u, v, wk):
        return wk['eps'] * dot(grad(u), grad(v))
    epsq = np.repeat(eps[:, None], basis.X.shape[1] if hasattr(basis, 'X') else len(basis.W), axis=1)
    K = asm(lap, basis, eps=epsq)
    fixed = list(np.where(cond)[0])
    # walls: right, top, bottom grounded; left grounded for odd
    wall = (p[0] >= X - tol) | (p[1] >= Y - tol) | (p[1] <= tol)
    if mode == 'odd':
        wall |= (p[0] <= tol)
    # zero-potential nodes (walls) not conductor
    Dfix = np.where(cond | wall)[0]
    phi = np.zeros(p.shape[1]); phi[cond] = 1.0
    free = np.setdiff1d(np.arange(p.shape[1]), Dfix)
    rhs = -K[free][:, Dfix] @ phi[Dfix]
    phi[free] = spl.spsolve(K[free][:, free].tocsc(), rhs)
    W = 0.5 * phi @ (K @ phi)
    return 2 * W * (2.0 if single else 1.0), mesh.t.shape[1]

def modes(w, s, h, er, t=0.0, mask=None, single=False, block=None, **kw):
    res = {}
    for mode in (('even',) if single else ('even', 'odd')):
        Cd, n = solve(w, s, h, er, t, mask, mode, 'diel', single, block, **kw)
        Ca, _ = solve(w, s, h, er, t, mask, mode, 'air', single, None, **kw)
        eps0 = 8.8541878128e-12
        res[mode] = (1 / (C0 * eps0 * np.sqrt(Cd * Ca)), Cd / Ca, 1 / (C0 * eps0 * Ca))
    res['n'] = n
    return res
