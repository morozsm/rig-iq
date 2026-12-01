"""Task 1b: coupled-line coupler S-parameters (even/odd-mode theory with FD-solver modal data),
fixes (capacitive compensation, wiggly lines, stripline) and power handling."""
import numpy as np, json
from scipy.optimize import brentq
from fdsolver import *
from t1_sweep import H, ER, T, MASK
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

Z0 = 50.0
TAND = 0.0168          # JLC 7628 Df @1 GHz (jitx materials table)
ROUGH = 2.0            # um rms, assumed (std ED copper, treated side towards prepreg)
sweep = json.load(open("data/t1_sweep.json"))
G = np.array([r["gap"] for r in sweep["rows"]])
interp = lambda key, s: float(np.interp(s, G, [r[key] for r in sweep["rows"]]))


def modal_data(s, w=None, geom="ms"):
    """Ze,Zo,ee_e,ee_o + attenuation constants vs f (functions) from the FD solver at gap s."""
    if geom == "ms":
        w = interp("w", s) if w is None else w
        m = ms_modes(w, s, H, ER, T, mask=MASK)
        md = ms_modes(w, s, H, ER, T, mask=MASK, delta=D)
        # smooth (interpolated) Z/eps from sweep fits, loss ratios from direct solve
        Ze, Zo = interp("Ze", s), interp("Zo", s)
        ee_e, ee_o = interp("ee_e", s), interp("ee_o", s)
        out = dict(w=w, Ze=Ze, Zo=Zo, ee_e=ee_e, ee_o=ee_o, geom=geom,
                   dZa_e=md["even"][2] - m["even"][2], dZa_o=md["odd"][2] - m["odd"][2],
                   Z0e_dir=m["even"][0], Z0o_dir=m["odd"][0])
        out["sc"] = (Ze / m["even"][0], Zo / m["odd"][0])
        return out
    raise ValueError


def prop(md, f, rough=ROUGH, tand=TAND):
    """complex gamma and Z for modes e/o at frequency array f"""
    res = {}
    for k, (Zm, ee, dZ, er_eff_air) in dict(
            e=(md["Ze"], md["ee_e"], md["dZa_e"], None), o=(md["Zo"], md["ee_o"], md["dZa_o"], None)).items():
        # Z_air = Zm*sqrt(ee)
        Za = Zm * np.sqrt(ee)
        ac = np.array([alpha_c(ff, Zm, Za, Za + dZ, D, rough_rms_um=rough) for ff in f])
        lam0 = C0 / f
        ad = (np.pi / lam0) * (ER / np.sqrt(ee)) * ((ee - 1) / (ER - 1)) * tand
        beta = 2 * np.pi * f * np.sqrt(ee) / C0
        res[k] = (Zm, ac + ad + 1j * beta, ac, ad)
    return res


def abcd_line(Zm, gl):
    return np.array([[np.cosh(gl), Zm * np.sinh(gl)], [np.sinh(gl) / Zm, np.cosh(gl)]])


def abcd_to_s(M, z0=Z0):
    A, B, C, Dd = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    den = A + B / z0 + C * z0 + Dd
    return (A + B / z0 - C * z0 - Dd) / den, 2 / den   # S11 (=S22 for symmetric), S21


def coupler(md, L, f, Cc=0.0, rho=0.0, rough=ROUGH, tand=TAND, extra_loss=0.0):
    """4-port from even/odd modes.  L [m].  Cc: bridging capacitor between lines at each end [F]
    (acts as 2*Cc shunt in the odd mode).  rho: relative extra odd-mode path length (wiggly line)."""
    p = prop(md, f, rough, tand)
    S = np.zeros((len(f), 4), complex)   # columns: S11,S21,S31,S41 (port1 driven; 3 coupled(same end), 4 isolated)
    for n, ff in enumerate(f):
        Me = abcd_line(p["e"][0], p["e"][1][n] * L)
        Mo = abcd_line(p["o"][0], p["o"][1][n] * L * (1 + rho))
        if Cc:
            Y = 1j * 2 * np.pi * ff * 2 * Cc
            sh = np.array([[1, 0], [Y, 1]])
            Mo = sh @ Mo @ sh
        s11e, s21e = abcd_to_s(Me); s11o, s21o = abcd_to_s(Mo)
        S[n] = [(s11e + s11o) / 2, (s21e + s21o) / 2, (s11e - s11o) / 2, (s21e - s21o) / 2]
    return S


db = lambda x: 20 * np.log10(np.abs(x) + 1e-12)


def solve_L(md, target_db=-30.0, f0=144e6, **kw):
    fn = lambda L: db(coupler(md, L, np.array([f0]), **kw)[0, 2]) - target_db
    return brentq(fn, 0.005, 0.2)


if __name__ == "__main__":
    f = np.geomspace(20e6, 1000e6, 400)
    fb = np.array([144e6, 148e6, 420e6, 430e6, 450e6])
    designs = {}
    print("gap   w     L(-30dB@144)  C450  IL450  RL_min(144-450)  D144  D450  (plain microstrip)")
    for s in (0.20, 0.25, 0.30, 0.35, 0.40):
        md = modal_data(s)
        L = solve_L(md)
        Sb = coupler(md, L, fb)
        Sa = coupler(md, L, np.linspace(100e6, 460e6, 80))
        rl = -db(Sa[:, 0]).max()
        designs[s] = dict(md=md, L=L)
        print(f"{s:4.2f} {md['w']:.3f} {L*1e3:7.1f} mm   {db(Sb[4,2]):6.1f} {db(Sb[4,1]):6.3f}   {rl:6.1f}    "
              f"{db(Sb[0,2])-db(Sb[0,3]):5.1f} {db(Sb[4,2])-db(Sb[4,3]):5.1f}")
    json.dump({str(k): dict(L=v["L"], **{kk: vv for kk, vv in v["md"].items() if not isinstance(vv, tuple)})
               for k, v in designs.items()}, open("data/t1_designs.json", "w"), indent=1)
