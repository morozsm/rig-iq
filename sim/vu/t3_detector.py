"""Task 3: VU TX detector.  Quasi-static (f << diode cut-off ~50 GHz) large-signal model of
tap -> R_ser -> [clamp pair] -> D1 -> hold node (C_h, R_L).  Diode: Is, n, Rs via Lambert-W."""
import numpy as np, json
from scipy.special import lambertw
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

VT = 0.025852

# name: Is, n, Rs, Cj0, abs-max reverse (datasheet / listing), source note
DIODES = {
    "SMS7630":  dict(Is=5e-6, n=1.05, Rs=20.0, Cj0=0.14e-12, Vr=1.0,  src="SPICE from memory; Vr(max)=1 V and 'obsolete' per DigiKey listing"),
    "HSMS-2850": dict(Is=3e-6, n=1.06, Rs=25.0, Cj0=0.18e-12, Vr=3.8,  src="from memory (Avago datasheet, not re-verified)"),
    "HSMS-2860": dict(Is=5e-8, n=1.08, Rs=6.0,  Cj0=0.18e-12, Vr=4.0,  src="Avago HSMS-286x datasheet (fetched): SPICE table, PIV abs max 4 V, Vf 250-350 mV @1 mA, CT 0.30 pF (SOT-23)"),
    "BAS70":    dict(Is=2e-8, n=1.1, Rs=15.0, Cj0=1.6e-12, Vr=70.0, src="from memory (Cd ~2 pF max); parameters approximate"),
    "BAT85":    dict(Is=1.0e-7, n=1.35, Rs=3.0, Cj0=12e-12, Vr=30.0, src="fitted to NXP BAT85 datasheet (fetched) max-Vf points: 0.24 V@0.1 mA, 0.32 V@1 mA, 0.40 V@10 mA; Cd<=10 pF @1 V (Cj0 assumed)"),
}


def idiode(v, d):
    """diode current with series resistance (exact, Lambert W). v array [V]"""
    n, Is, Rs = d["n"], d["Is"], d["Rs"]
    a = n * VT
    la = np.log(Is * Rs / a) + np.clip(v, -50, 50) / a
    big = la > 600
    w = np.empty_like(la)
    lb = np.minimum(la, 600)
    w[~big] = np.real(lambertw(np.exp(lb[~big])))
    w[big] = la[big] - np.log(la[big]) + np.log(la[big]) / la[big]
    return a / Rs * w - Is


def solve_node(vth, rser, clamp, d1, vout):
    """node voltage for each Thevenin sample: (vth-vn)/rser = I_clamp(vn) + I_d1(vn-vout)"""
    if rser == 0:
        return vth.copy()
    lo = np.full_like(vth, -abs(vth).max() - 1); hi = -lo
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        icl = 0.0 if clamp is None else idiode(mid, clamp) - idiode(-mid, clamp)
        g = (vth - mid) / rser - icl - idiode(mid - vout, d1)
        lo = np.where(g > 0, mid, lo); hi = np.where(g > 0, hi, mid)
    return 0.5 * (lo + hi)


def vout_dc(vpk, d1, rser=0.0, clamp=None, RL=100e3, N=96):
    th = (np.arange(N) + 0.5) / N * 2 * np.pi
    vth = vpk * np.sin(th)
    lo, hi = 0.0, max(vpk, 0.05)
    for _ in range(42):
        vo = 0.5 * (lo + hi)
        vn = solve_node(vth, rser, clamp, d1, vo)
        i1 = idiode(vn - vo, d1).mean()
        if i1 - vo / RL > 0: lo = vo
        else: hi = vo
    vo = 0.5 * (lo + hi)
    vn = solve_node(vth, rser, clamp, d1, vo)
    return vo, vn.max(), vn.min()


def tap_vpk(P_tx, C_db):
    return np.sqrt(2 * 50 * P_tx * 10 ** (C_db / 10))


if __name__ == "__main__":
    coup = json.load(open("data/t1_final.json"))
    C144, C450 = coup["C144_dB"], coup["C450_dB"]
    C430 = coup["C430_dB"]
    Ptx = np.array([0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 2, 5, 10, 25, 50, 75, 100])
    configs = {
        "A: SMS7630 direct": dict(d1="SMS7630", rser=0.0, clamp=None),
        "B: HSMS-2850 direct": dict(d1="HSMS-2850", rser=0.0, clamp=None),
        "C: HSMS-2860 direct": dict(d1="HSMS-2860", rser=0.0, clamp=None),
        "D: BAS70 direct": dict(d1="BAS70", rser=0.0, clamp=None),
        "E: HSMS-2850 + 1k + HSMS-2860 clamp": dict(d1="HSMS-2850", rser=1000.0, clamp="HSMS-2860"),
    }
    out = {"Ptx": Ptx.tolist(), "configs": {}}
    # node capacitance for frequency roll-off of the R_ser path
    def node_c(cfg):
        c = 0.1e-12 + DIODES[cfg["d1"]]["Cj0"]
        if cfg["clamp"]: c += 2 * DIODES[cfg["clamp"]]["Cj0"]
        return c
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), dpi=100)
    rows = []
    for name, cfg in configs.items():
        d1 = DIODES[cfg["d1"]]; cl = DIODES[cfg["clamp"]] if cfg["clamp"] else None
        res = {}
        for fmhz, Cdb in ((144, C144), (430, C430), (450, C450)):
            vo = []; vrev = []
            for P in Ptx:
                Vt = tap_vpk(P, Cdb)
                vth = Vt
                if cfg["rser"]:
                    w = 2 * np.pi * fmhz * 1e6
                    vth = Vt / np.sqrt(1 + (w * cfg["rser"] * node_c(cfg)) ** 2)
                v, vmax, vmin = vout_dc(vth, d1, cfg["rser"], cl)
                vo.append(v); vrev.append(v - vmin)   # peak reverse voltage across D1 = Vout - Vnode_min
            res[fmhz] = dict(vout=np.array(vo), vrev=np.array(vrev))
        out["configs"][name] = {k: dict(vout=v["vout"].tolist(), vrev=v["vrev"].tolist()) for k, v in res.items()}
        for k, (a, ls) in enumerate(((ax[0], "-"),)):
            a.loglog(Ptx, res[144]["vout"], ls, label=name + " @144")
            a.loglog(Ptx, res[450]["vout"], "--", color=a.lines[-1].get_color())
        ax[1].loglog(Ptx, res[144]["vrev"], label=name)
        ax[1].loglog(Ptx, res[450]["vrev"], "--", color=ax[1].lines[-1].get_color())
        # trip analysis: threshold = Vout at 0.5 W, 144 MHz
        thr = np.interp(0.5, Ptx, res[144]["vout"])
        trip = {f: float(np.interp(thr, r["vout"], Ptx)) for f, r in res.items()}
        out["configs"][name]["thr_V"] = float(thr); out["configs"][name]["trip_W"] = trip
        out["configs"][name]["vrev_100W_144"] = float(res[144]["vrev"][-1]); out["configs"][name]["vrev_75W_450"] = float(res[450]["vrev"][-2])
        out["configs"][name]["abs_max_Vr"] = d1["Vr"]
        rows.append((name, thr, trip, res[144]["vrev"][-1], res[450]["vrev"][-2], d1["Vr"]))
        print(f"{name:42s} Vout(0.5W,144)={thr*1e3:7.1f} mV  trip@430={trip[430]:.3f} W trip@450={trip[450]:.3f} W "
              f"| Vrev(D1) 100W@144={res[144]['vrev'][-1]:.2f} V  75W@450={res[450]['vrev'][-2]:.2f} V  (abs max {d1['Vr']} V)")
    ax[0].set_title("Detector output vs TX power (solid 144, dashed 450 MHz)"); ax[0].set_xlabel("TX power [W]"); ax[0].set_ylabel("Vout [V], R_L=100k")
    ax[1].set_title("Peak reverse voltage on D1 [V]"); ax[1].set_xlabel("TX power [W]")
    for a in ax[:2]: a.grid(True, which="both", alpha=.3)
    ax[0].axvline(0.5, color="k", ls=":"); ax[0].legend(fontsize=6)
    # ---- config E: sensitivity across frequency at fixed threshold
    cfg = configs["E: HSMS-2850 + 1k + HSMS-2860 clamp"]; d1 = DIODES[cfg["d1"]]; cl = DIODES[cfg["clamp"]]
    fl = np.array([100, 144, 148, 220, 300, 420, 430, 440, 450]); thr = out["configs"]["E: HSMS-2850 + 1k + HSMS-2860 clamp"]["thr_V"]
    trips = []
    # coupling vs f from t1 final data
    cf = np.array(coup["f_MHz"]); cdb = np.array(coup["C_dB"])
    for fm in fl:
        Cdb = float(np.interp(fm, cf, cdb)); w = 2 * np.pi * fm * 1e6
        fa = lambda P: vout_dc(tap_vpk(P, Cdb) / np.sqrt(1 + (w * 1000 * node_c(cfg)) ** 2), d1, 1000.0, cl)[0] - thr
        lo, hi = 0.01, 20.0
        for _ in range(30):
            mid = np.sqrt(lo * hi)
            if fa(mid) > 0: hi = mid
            else: lo = mid
        trips.append(mid)
    out["E_trip_vs_f"] = dict(f=fl.tolist(), trip_W=[float(x) for x in trips])
    ax[2].semilogy(fl, trips, "o-"); ax[2].set_title("Config E: trip power vs frequency (threshold fixed @0.5 W/144)")
    ax[2].set_xlabel("MHz"); ax[2].grid(True, which="both", alpha=.3); ax[2].axhline(0.5, color="k", ls=":")
    plt.tight_layout(); plt.savefig("plots/t3_detector.png"); plt.close()
    print("trip vs f (E):", dict(zip(fl.tolist(), np.round(trips, 3))))
    json.dump(out, open("data/t3_detector.json", "w"), indent=1)
