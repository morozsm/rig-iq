"""Detector large-signal solver on ngspice: forced-hold-node method.
For a given hold-node voltage vo the mean D1 current I1(vo) is measured in transient steady state;
equilibrium is I1(vo) = vo/RL  (same condition as t3_detector.vout_dc).  Package L/Cp are included."""
import numpy as np, re
from models import *

def tap_vpk(P, Cdb): return np.sqrt(2 * 50 * P * 10 ** (Cdb / 10))

def det_net(f, vt, rser, d1, clamp, r2=None, vos=(0.0,), pk=True, lpk=None, cpad=0.0, tag="d", temp=27.0, ncyc=30, nskip=12, npts=40, stacked=False):
    c1, cc = CHIP[d1[0]], CHIP[clamp[0]] if clamp else None
    p1 = dict(PKG[d1[1]]); T = 1.0 / f
    if not pk: p1['Cp'] = 0.0
    L1 = (p1["L"] if lpk is None else lpk) if pk else 1e-15
    s = [f".title det {tag}", model_card(d1[0], "DD1")]
    if clamp: s.append(model_card(clamp[0], "DCL"))
    s += [f".temp {temp}", ".options reltol=1e-4 abstol=1e-13 vntol=1e-9 gmin=1e-14 itl4=100",
          f"Vs src 0 SIN(0 {vt:.6g} {f:.6g})", f"R1 src n {rser:.6g}"]
    if r2: s.append(f"R2 n 0 {r2:.6g}")
    if cpad: s.append(f"Cpad n 0 {cpad:.4g}")
    if clamp:
        pc = dict(PKG[clamp[1]]); Lc = (pc["L"] if lpk is None else lpk) if pk else 1e-15
        if not pk: pc['Cp'] = 0.0
        if stacked:
            s += [f"Lca2 n a2 {Lc:.4g}", "Dca2 a2 na DCL", f"Cca2 a2 na {pc['Cp']:.4g}",
                  f"Lcb2 n b2 {Lc:.4g}", "Dcb2 nb b2 DCL", f"Ccb2 nb b2 {pc['Cp']:.4g}"]
        src_a, src_b = ("na", "nb") if stacked else ("n", "n")
        s += [f"Lca {src_a} a1 {Lc:.4g}", "Dca a1 g DCL", f"Cca a1 g {pc['Cp']:.4g}",
              f"Lcb {src_b} b1 {Lc:.4g}", "Dcb g b1 DCL", f"Ccb g b1 {pc['Cp']:.4g}", f"Lg g 0 {(LBOARD if pk else 1e-15):.4g}"]
    s += [f"Ld n d1 {L1:.4g}", "D1 d1 out DD1", f"Cd d1 out {p1['Cp']:.4g}", "Vo out 0 DC 0"]
    s += [".control", "set noaskquit", "foreach v " + " ".join(f"{v:.9g}" for v in vos), "  alter Vo dc = $v",
          f"  tran {T/npts:.5g} {ncyc*T:.5g} 0 {T/npts:.5g}",
          f"  meas tran iavg avg i(Vo) from={nskip*T:.5g} to={ncyc*T:.5g}",
          "  echo RES $&iavg", "end", "quit", ".endc", ".end"]
    return "\n".join(s)

def mean_i(f, vt, rser, d1, clamp, vos, r2=None, tag="d", **kw):
    log = run_ngspice(det_net(f, vt, rser, d1, clamp, r2, vos, tag=tag, **kw), tag)
    vals = [float(x) for x in re.findall(r"^RES\s+([-+0-9.eE]+)", log, re.M)]
    if len(vals) != len(vos):
        raise RuntimeError(f"{tag}: got {len(vals)} of {len(vos)} meas\n" + log[-1500:])
    return np.array(vals)

def vout_dc(f, vt, rser, d1, clamp, r2=None, RL=100e3, tag="d", **kw):
    """d1=(chip,pkg) clamp=(chip,pkg) or None.  returns Vout [V]"""
    g1 = np.linspace(0.0, 0.45, 10)
    i = mean_i(f, vt, rser, d1, clamp, g1, r2, tag + "a", **kw) - g1 / RL
    k = np.where(i < 0)[0]
    if len(k) == 0: return g1[-1]
    k = k[0]
    if k == 0: return 0.0
    g2 = np.linspace(g1[k - 1], g1[k], 7)
    i2 = mean_i(f, vt, rser, d1, clamp, g2, r2, tag + "b", **kw) - g2 / RL
    j = np.where(i2 < 0)[0][0]
    return float(g2[j - 1] + (g2[j] - g2[j - 1]) * i2[j - 1] / (i2[j - 1] - i2[j]))
