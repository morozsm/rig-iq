"""3-D FDTD (openEMS) model of the rig-iq rev 0.7 VHF/UHF microstrip directional coupler.

Geometry (mm, z up, ground plane L2 at z = 0):
  prepreg h = 0.2104 (eps_r 4.4, tan_d 0.0168 via kappa matched at kappa_f), copper t = 0.0406 modelled as a PEC
  box (one z-cell), soldermask eps_r 3.8 over everything, top surface 25.4 um above the copper (approximation of
  JLC 0.6 mil over copper; it is also this thick between the traces).
  main line   : y = 0, x from XMIN (-4.5) to XMAX (L+4.5), width w
  coupled sec.: x in [0, L], secondary centre y = -(w+gap)
  secondary   : 3 mm straight lead (x = -3 / L+3), 90-degree bend (unmitred) away to -y, ending at y = -8
  ports       : P1 main-left (excited), P2 main-right, P3 secondary-left (coupled port, next to P1),
                P4 secondary-right (isolated port).  Ideal lumped 50 ohm ports ('lumped', default) or MSL ports.
  bridge C    : lumped C across the gap, 0.5 mm wide (one 0402 pad width), at x in [0,.5] and [L-.5,L]
  SMA approx. : shunt C (line -> ground) at the connector reference planes of P1/P2 (x = XMIN+... see code)
Only port 1 is excited: S11, S21 (through), S31 (coupling), S41 (isolation).
"""
import os, sys, argparse, time
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS

C0 = 299792458.0
EPS0 = 8.8541878128e-12
H = 0.2104
ER = float(os.environ.get('ER_OVERRIDE', 4.4))
TAND = 0.0168
T_CU = 0.0406
MASK_OVER = 0.0152
MASK_ER = 3.8
PORT_DX = float(os.environ.get('PORT_DX', 0.5))
HERE = os.path.dirname(os.path.abspath(__file__))
FREQS = np.arange(50e6, 600.01e6, 1e6)


def axis_lines(keys, fine, lo, hi, hmax, grow=0.3):
    """Mesh lines on [lo, hi]. All `keys` are kept exactly. `fine` = [(a, b, h)]: keys inside [a,b] get target cell size h,
    other keys hmax. Between two consecutive keys the cell size follows min(hmax, h_a+grow*d_a, h_b+grow*d_b)
    (geometric grading, ratio ~ 1+grow), rescaled so the segment ends exactly on the next key."""
    keys = np.unique(np.round(np.array([k for k in keys if lo - 1e-9 <= k <= hi + 1e-9] + [lo, hi]), 7))
    def kh(k):
        hs = [h for a, b, h in fine if a - 1e-7 <= k <= b + 1e-7]
        return min(hs) if hs else hmax
    out = [keys[0]]
    for a, b in zip(keys[:-1], keys[1:]):
        D = b - a; ha, hb = kh(a), kh(b)
        x = 0.0; xs = [0.0]
        while x < D - 1e-12:
            sz = min(hmax, ha + grow * x, hb + grow * (D - x))
            x += max(sz, 1e-6); xs.append(x)
        xs = np.array(xs)
        if len(xs) > 2 and D - xs[-2] < 0.5 * min(ha, hb, hmax):   # last cell too small: drop the penultimate point
            xs = np.delete(xs, -2)
        xs = xs * (D / xs[-1])
        out += list(a + xs[1:])
    return np.array(out)


def build_and_run(name, L=41.0, gap=0.35, w=0.34, Cc_pF=0.0, sma_pF=0.0, through=False, mask=True, t_cu=T_CU,
                  kappa_f=300e6, threads=2, end_crit=1e-6, ntmax=900000, nz_sub=6, ny=6, run=True, keep=False,
                  lead=3.0, cap_dx=0.5, port='lumped', series_C_pF=0.0, xlead=4.5, yp=-8.0, hx=1.0, rport=50.0, mitre=0.0, wsec=None):
    unit = 1e-3
    sim_dir = os.path.join(HERE, 'work', name)
    CSX = ContinuousStructure()
    FDTD = openEMS(NrTS=ntmax, EndCriteria=end_crit)
    FDTD.SetGaussExcite(325e6, 275e6)
    FDTD.SetBoundaryCond(os.environ.get('BC', 'MUR,MUR,PEC,PEC,PEC,PEC').split(','))
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid(); mesh.SetDeltaUnit(unit)

    kappa = TAND * 2 * np.pi * kappa_f * EPS0 * ER
    sub = CSX.AddMaterial('sub', epsilon=ER, kappa=kappa)
    msk = CSX.AddMaterial('mask', epsilon=MASK_ER)
    pec = CSX.AddMetal('cu')
    XMIN, XMAX = -xlead, L + xlead
    xs3, xs4 = -lead, L + lead
    ycs = -(w + gap)
    YP = yp
    DX0, DX1 = XMIN - 12, XMAX + 12
    DY0, DY1 = (YP if not through else -3.0) - 12, 12
    tc = t_cu
    zc_top = H + tc
    z_mask = zc_top + MASK_OVER
    sub.AddBox([DX0, DY0, 0], [DX1, DY1, (H if not os.environ.get('FILL') else 100.0)], priority=1)
    if mask:   # mask flush with the copper top on bare laminate (also coats the side walls), MASK_OVER on top of the copper
        msk.AddBox([DX0, DY0, H], [DX1, DY1, zc_top], priority=1)

    def sheet(p0, p1):
        pec.AddBox([p0[0], p0[1], H], [p1[0], p1[1], zc_top], priority=10)
        if mask:
            msk.AddBox([p0[0], p0[1], zc_top], [p1[0], p1[1], z_mask], priority=1)

    if series_C_pF > 0:        # validation: series C in the main line, gap x in [0, cap_dx]
        sheet([XMIN, -w / 2], [0.0, w / 2]); sheet([cap_dx, -w / 2], [XMAX, w / 2])
        cs_ = CSX.AddLumpedElement('Cser', ny=0, caps=True, C=series_C_pF * 1e-12)
        cs_.AddBox([0.0, -w / 2, H], [cap_dx, w / 2, zc_top])
    else:
        sheet([XMIN, -w / 2], [XMAX, w / 2])
    if not through:
        if mitre > 0 and lead == 0:
            m = mitre
            yt = ycs + w / 2; yb = ycs - w / 2
            xl0, xl1, xr0, xr1 = xs3 - w / 2, xs3 + w / 2, xs4 - w / 2, xs4 + w / 2
            pts = [[xl0, YP], [xl0, yt - m], [xl0 + m, yt], [xr1 - m, yt], [xr1, yt - m], [xr1, YP], [xr0, YP], [xr0, yb], [xl1, yb], [xl1, YP]]
            arr = np.array(pts).T
            pec.AddLinPoly(arr, 'z', H, zc_top - H, priority=10)
            if mask:
                msk.AddLinPoly(arr, 'z', zc_top, z_mask - zc_top, priority=1)
        else:
            sheet([xs3 - w / 2, ycs - w / 2], [xs4 + w / 2, ycs + w / 2])
            sheet([xs3 - w / 2, YP], [xs3 + w / 2, ycs + w / 2])
            sheet([xs4 - w / 2, YP], [xs4 + w / 2, ycs + w / 2])
        if Cc_pF > 0:
            cb = CSX.AddLumpedElement('Cbridge', ny=1, caps=True, C=Cc_pF * 1e-12)
            for xa in (0.0, L - cap_dx):
                cb.AddBox([xa, ycs + w / 2, H], [xa + cap_dx, -w / 2, zc_top])
    if sma_pF > 0:
        cs = CSX.AddLumpedElement('Csma', ny=2, caps=True, C=sma_pF * 1e-12)
        for xa in (XMIN, XMAX - cap_dx):   # pad shunt C right at the connector reference planes (port ends)
            cs.AddBox([xa, -w / 2, 0], [xa + cap_dx, w / 2, H])

    # ------------------------------------------------------------ mesh
    # graded tensor mesh: key lines are kept exactly, in-between spacing grows geometrically (<= ~1.5) away
    # from the fine regions (strips, gap, dielectric stack)
    kx = [XMIN, XMAX, 0.0, L, cap_dx, L - cap_dx, DX0, DX1]
    kx += [XMIN + PORT_DX, XMAX - PORT_DX]
    if not through:
        for xf in (xs3, xs4):
            kx += [xf + d for d in (-w / 2, -w / 4, 0.0, w / 4, w / 2)]
    fx = [(0.0, cap_dx, cap_dx), (L - cap_dx, L, cap_dx), (XMIN, XMIN + PORT_DX, PORT_DX), (XMAX - PORT_DX, XMAX, PORT_DX)]
    if not through:
        fx += [(xs3 - w / 2, xs3 + w / 2, w / 4), (xs4 - w / 2, xs4 + w / 2, w / 4)]
    xs_ = axis_lines(kx, fx, DX0, DX1, hx)
    ky = [DY0, DY1] + list(np.linspace(-w / 2, w / 2, ny + 1))
    fy = [(-w / 2, w / 2, w / ny)]
    if not through:
        ky += list(np.linspace(ycs + w / 2, -w / 2, ny + 1)) + list(np.linspace(ycs - w / 2, ycs + w / 2, ny + 1)) + [YP, YP + PORT_DX]
        fy += [(ycs - w / 2, -w / 2, min(w, gap) / ny), (YP, YP + PORT_DX, PORT_DX)]
    ys_ = axis_lines(ky, fy, DY0, DY1, 1.0)
    kz = list(np.linspace(0, H, nz_sub + 1)) + [zc_top] + ([z_mask] if mask else [])
    kz += [z_mask + 4.5, z_mask + 4.5 + 8.0]
    fz = [(0, H, H / nz_sub), (H, z_mask, MASK_OVER)]
    zs_ = axis_lines(kz, fz, 0.0, z_mask + 12.5, 1.0)
    mesh.AddLine('x', xs_); mesh.AddLine('y', ys_); mesh.AddLine('z', zs_)
    for nme, ln in (('x', xs_), ('y', ys_), ('z', zs_)):
        d = np.diff(np.unique(np.round(ln, 6)))
        print(f'  mesh {nme}: {len(d)} cells, min {d.min():.4f} max {d.max():.3f}, worst neighbour ratio {max(np.max(d[1:] / d[:-1]), np.max(d[:-1] / d[1:])):.2f}')
    nxyz = [len(mesh.GetLines(i)) - 1 for i in range(3)]
    if os.environ.get('MESHDBG'):
        for i, nme in enumerate('xyz'):
            ln = np.array(mesh.GetLines(i)); print(nme, len(ln), np.round(ln[(ln > -1.2) & (ln < 1.2)] if nme != 'z' else ln[ln < 0.6], 4))

    # ------------------------------------------------------------ ports
    ports = []
    if port == 'lumped':
        dx = PORT_DX
        ports.append(FDTD.AddLumpedPort(1, rport, [XMIN, -w / 2, 0], [XMIN + dx, w / 2, H], 'z', excite=1, priority=11))
        ports.append(FDTD.AddLumpedPort(2, rport, [XMAX - dx, -w / 2, 0], [XMAX, w / 2, H], 'z', priority=11))
        if not through:
            ports.append(FDTD.AddLumpedPort(3, rport, [xs3 - w / 2, YP, 0], [xs3 + w / 2, YP + dx, H], 'z', priority=11))
            ports.append(FDTD.AddLumpedPort(4, rport, [xs4 - w / 2, YP, 0], [xs4 + w / 2, YP + dx, H], 'z', priority=11))
    else:
        ml = 2.0
        kw = dict(FeedShift=0.5, MeasPlaneShift=1.5, Feed_R=50, priority=10)
        ports.append(FDTD.AddMSLPort(1, pec, [XMIN, -w / 2, H], [XMIN + ml, w / 2, 0], 'x', 'z', excite=-1, **kw))
        ports.append(FDTD.AddMSLPort(2, pec, [XMAX, -w / 2, H], [XMAX - ml, w / 2, 0], 'x', 'z', **kw))
        if not through:
            ports.append(FDTD.AddMSLPort(3, pec, [xs3 - w / 2, YP, H], [xs3 + w / 2, YP + ml, 0], 'y', 'z', **kw))
            ports.append(FDTD.AddMSLPort(4, pec, [xs4 - w / 2, YP, H], [xs4 + w / 2, YP + ml, 0], 'y', 'z', **kw))
    nc = int(np.prod(nxyz))
    print(f'[{name}] cells = {nc}  (nx,ny,nz = {nxyz})', flush=True)
    if not run:
        return None
    os.makedirs(sim_dir, exist_ok=True)
    CSX.Write2XML(os.path.join(sim_dir, 'geom.xml'))
    t0 = time.time()
    FDTD.Run(sim_dir, cleanup=True, numThreads=threads)
    tsim = time.time() - t0
    for p in ports:
        p.CalcPort(sim_dir, FREQS, ref_impedance=50.0) if port != 'lumped' else p.CalcPort(sim_dir, FREQS)
    inc = ports[0].uf_inc
    S = np.array([p.uf_ref / inc for p in ports]).T
    res = dict(name=name, L=L, gap=gap, w=w, Cc_pF=Cc_pF, sma_pF=sma_pF, through=through, mask=mask, t_cu=t_cu, port=port,
               cells=nc, sim_seconds=tsim, kappa=kappa, f=FREQS, S=S)
    np.savez(os.path.join(HERE, 'data', name + '.npz'), **res)
    with open(os.path.join(HERE, 'data', name + '.csv'), 'w') as fh:
        cols = ['S11', 'S21', 'S31', 'S41'][:S.shape[1]]
        fh.write('f_MHz,' + ','.join(f'{c}_dB,{c}_deg' for c in cols) + '\n')
        for i, f in enumerate(FREQS):
            fh.write(f'{f / 1e6:.1f},' + ','.join(f'{20 * np.log10(abs(S[i, j]) + 1e-30):.3f},{np.degrees(np.angle(S[i, j])):.2f}'
                                                    for j in range(S.shape[1])) + '\n')
    if not keep:
        import shutil; shutil.rmtree(sim_dir, ignore_errors=True)
    print(f'[{name}] done in {tsim:.0f} s', flush=True)
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--name', required=True)
    ap.add_argument('--L', type=float, default=41.0)
    ap.add_argument('--gap', type=float, default=0.35)
    ap.add_argument('--w', type=float, default=0.34)
    ap.add_argument('--Cc', type=float, default=0.0)
    ap.add_argument('--sma', type=float, default=0.0)
    ap.add_argument('--through', action='store_true')
    ap.add_argument('--nomask', action='store_true')
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--endcrit', type=float, default=1e-6)
    ap.add_argument('--kappa_f', type=float, default=300e6)
    ap.add_argument('--keep', action='store_true')
    ap.add_argument('--nz', type=int, default=6)
    ap.add_argument('--ny', type=int, default=6)
    ap.add_argument('--tcu', type=float, default=T_CU)
    ap.add_argument('--port', default='lumped')
    ap.add_argument('--seriesC', type=float, default=0.0)
    ap.add_argument('--yp', type=float, default=-8.0)
    ap.add_argument('--hx', type=float, default=1.0)
    ap.add_argument('--lead', type=float, default=3.0)
    ap.add_argument('--rport', type=float, default=50.0)
    ap.add_argument('--mitre', type=float, default=0.0)
    a = ap.parse_args()
    build_and_run(a.name, L=a.L, gap=a.gap, w=a.w, Cc_pF=a.Cc, sma_pF=a.sma, through=a.through, mask=not a.nomask,
                  threads=a.threads, end_crit=a.endcrit, kappa_f=a.kappa_f, keep=a.keep, nz_sub=a.nz, ny=a.ny, t_cu=a.tcu,
                  port=a.port, series_C_pF=a.seriesC, yp=a.yp, hx=a.hx, lead=a.lead, rport=a.rport, mitre=a.mitre)
