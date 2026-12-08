"""(a) VU and HF detector with candidate parts (ngspice, forced-hold-node method, package parasitics)."""
import json, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import brentq
from det import *

C144, C430, C450, CHF = -30.0, -21.562, -21.281, -21.0     # coupling [dB] from data/t1_final.json (coupler) and rev 0.6 HF tap
FREQ = {144: C144, 430: C430, 450: C450}
RL = 100e3
# name: (D1 (chip,pkg), clamp (chip,pkg))
CFG = {
 "B0 HSMS-2850 + HSMS-2860 (baseline)": (("HSMS-2850", "HSMS-2850"), ("HSMS-2860", "HSMS-2860")),
 "S1 SMS7630-005LF + SMS7630-005LF clamp": (("SMS7630", "SMS7630"), ("SMS7630", "SMS7630")),
 "S1b SMS7630-061 (0201) + SMS7630-005LF clamp": (("SMS7630", "SMS7630-061"), ("SMS7630", "SMS7630")),
 "S2 SMS7621-005LF + SMS7621-005LF clamp": (("SMS7621", "SMS7621"), ("SMS7621", "SMS7621")),
 "S3 SMS7630-005LF + SMS7621-005LF clamp": (("SMS7630", "SMS7630"), ("SMS7621", "SMS7621")),
 "S4 SMS7630-005LF + BAT15-03W clamp": (("SMS7630", "SMS7630"), ("BAT15", "BAT15")),
 "I1 BAT15-03W + BAT15-03W clamp": (("BAT15", "BAT15"), ("BAT15", "BAT15")),
 "I2 BAT62 + BAT15-03W clamp": (("BAT62", "BAT62"), ("BAT15", "BAT15")),
 "X1 HSMS-2850 + SMS7621 clamp (mixed, ref only)": (("HSMS-2850", "HSMS-2850"), ("SMS7621", "SMS7621")),
}
def slug(n): return "".join(ch if ch.isalnum() else "_" for ch in n)[:24]

def vo_at(args):
    name, f, P, Cdb, rser, r2, temp, tagx = args
    d1, cl = CFG[name]
    return vout_dc(f * 1e6, tap_vpk(P, Cdb), rser, d1, cl, r2=r2, RL=RL, temp=temp, tag=f"{slug(name)}_{tagx}_{f}_{P}")

def trip_from_curve(Ps, Vs, thr):
    return float(np.exp(np.interp(np.log(thr), np.log(Vs), np.log(Ps))))

def curve(ex, name, f, Cdb, rser, r2=None, Ps=(0.1, 0.2, 0.3, 0.5, 0.75, 1, 2, 5, 25, 100), temp=27.0, tag="c"):
    v = list(ex.map(vo_at, [(name, f, P, Cdb, rser, r2, temp, tag) for P in Ps]))
    return np.array(Ps), np.array(v)

def stress(name, f, P, Cdb, rser, vout, r2=None):
    """peak reverse voltage across D1 and node swing at equilibrium"""
    d1, cl = CFG[name]; T = 1 / (f * 1e6)
    import models
    from det import det_net
    net = det_net(f * 1e6, tap_vpk(P, Cdb), rser, d1, cl, r2, (vout,), tag="st")
    net = net.replace(".control", ".control\nset wr_vecnames").replace("  echo RES $&iavg", f"  wrdata {WORK}/st_{slug(name)}_{f}_{P}.txt v(n)")
    run_ngspice(net, f"st_{slug(name)}_{f}_{P}")
    a = np.loadtxt(f"{WORK}/st_{slug(name)}_{f}_{P}.txt", skiprows=1)
    t, vn = a[:, 0], a[:, 1]; m = t > 12 * T
    return float(vout - vn[m].min()), float(vn[m].max()), float(vn[m].min())

if __name__ == "__main__":
    out = {"meta": dict(C144=C144, C430=C430, C450=C450, CHF=CHF, RL=RL, note="ngspice hold-node method; package L/Cp from models.PKG")}
    ex = ProcessPoolExecutor(2)
    # ---------- VU detector, R_ser = 2.2k as in rev07 spec
    base_thr_abs = None
    out["VU"] = {}
    for name in CFG:
        r = {}
        cur = {f: curve(ex, name, f, C, 2200.0, tag="vu") for f, C in FREQ.items()}
        r["P_grid"] = list(cur[144][0]); r["Vout_mV"] = {f: (cur[f][1] * 1e3).tolist() for f in cur}
        thr_own = float(np.interp(0.5, cur[144][0], cur[144][1]))
        r["thr_own_mV"] = thr_own * 1e3
        r["trip_own_W"] = {f: trip_from_curve(*cur[f], thr_own) for f in cur}
        if base_thr_abs is None: base_thr_abs = thr_own
        r["trip_vs_HSMS_thr_W"] = {f: trip_from_curve(*cur[f], base_thr_abs) for f in cur}
        # peak reverse on D1 at 100 W/144 and 75 W/450
        v100 = float(cur[144][1][-1]); v75 = vo_at((name, 450, 75, C450, 2200.0, None, 27.0, "v75"))
        r["Vout_100W_144_mV"] = v100 * 1e3; r["Vout_75W_450_mV"] = v75 * 1e3
        r["Vrev_D1_100W_144"], r["Vnode_max"], r["Vnode_min"] = stress(name, 144, 100, C144, 2200.0, v100)
        r["Vrev_D1_75W_450"], _, _ = stress(name, 450, 75, C450, 2200.0, v75)
        out["VU"][name] = r
        print(name, "thr_own=%.1f mV  trip_own 430/450 = %.3f/%.3f W | vs HSMS-ref thr %.1f mV: 144/430/450 = %.3f/%.3f/%.3f W | Vrev100=%.2f V"
              % (thr_own * 1e3, r["trip_own_W"][430], r["trip_own_W"][450], base_thr_abs * 1e3,
                 *[r["trip_vs_HSMS_thr_W"][f] for f in (144, 430, 450)], r["Vrev_D1_100W_144"]), flush=True)
    # ---------- R_ser retune so that Vout(0.5 W,144) = baseline's (same engine) -> drop-in V_REF
    out["retune_VU"] = {}
    for name in list(CFG)[1:]:
        f = lambda lr: vo_at((name, 144, 0.5, C144, 10 ** lr, None, 27.0, "rt")) - base_thr_abs
        try:
            lr = brentq(f, np.log10(300), np.log10(60000), xtol=0.01)
            rs = 10 ** lr
        except Exception as e:
            rs = None
        rec = {"Rser_ohm": rs}
        if rs:
            cur = {fq: curve(ex, name, fq, C, rs, tag="vr") for fq, C in FREQ.items()}
            rec["trip_W"] = {fq: trip_from_curve(*cur[fq], base_thr_abs) for fq in cur}
            rec["Vout_mV"] = {fq: [float(np.interp(P, cur[fq][0], cur[fq][1]) * 1e3) for P in (0.2, 0.5, 1, 5, 100)] for fq in cur}
            v100 = float(cur[144][1][-1]); rec["Vrev_D1_100W_144"] = stress(name, 144, 100, C144, rs, v100)[0]
            v75 = vo_at((name, 450, 75, C450, rs, None, 27.0, "v75r")); rec["Vrev_D1_75W_450"] = stress(name, 450, 75, C450, rs, v75)[0]
        out["retune_VU"][name] = rec
        print("retune", name, rec.get("Rser_ohm"), rec.get("trip_W"), flush=True)
    json.dump(out, open("data/s2_vu.json", "w"), indent=1, default=float)
