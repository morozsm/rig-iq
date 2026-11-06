"""1c: two-tone IM3 at 14.00/14.01 MHz for the antiparallel pair at the SDR SMA.
Two independent methods:
  (ngspice) full transient with Cj and 1 nH leads, tight tolerances, coherent FFT;
  (analytic) memoryless model e = 2v + 50*i_pair(v) solved in float64 (no numerical floor),
             used to cross-check ngspice and to extend below the ngspice noise floor.
"""
import numpy as np, math, json
from concurrent.futures import ProcessPoolExecutor
from scipy.special import lambertw
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

F1, F2 = 14.00e6, 14.01e6
FS = 700e6; TSET = 10e-6; TWIN = 200e-6      # window = 2 beat periods: fully coherent
N = int(round(TWIN * FS)); K0 = int(round(TSET * FS))
PARAMS = {  # IS, N, RS (models.lib values)
    "D1N5711": (3e-8, 1.08, 30.0), "D1N4148": (2.52e-9, 1.752, 0.568), "BAT85": (2.076e-7, 1.023, 2.326),
    "D1N5711_LO": (2.2e-9, 1.08, 30.0)}
VT = 0.025852  # kT/q at 27 C (ngspice TNOM)

def spectrum(v):
    F = np.fft.rfft(v) / N * 2
    fr = np.fft.rfftfreq(N, 1 / FS)
    amp = lambda f: abs(F[int(round(f / (FS / N)))])
    return amp(F1), amp(F2), amp(2 * F1 - F2), amp(2 * F2 - F1)

def lvls(a):
    return 10 * np.log10(np.maximum(a, 1e-300) ** 2 / 2 / 50 * 1000)

def ng_run(args):
    model, ptot = args
    ptone = ptot - 3.0103
    e = dbm_to_emf_peak(ptone)
    dt = 1 / FS
    net = f"""* 1c two-tone {model} {ptot}
.include @LIB@
{OPTS}
V1 s1 0 sin(0 {e} {F1})
V2 src s1 sin(0 {e} {F2})
Rs src a 50
Rl a 0 50
{lim_branches(model) if model != 'NONE' else ''}
.tran {dt} {TSET + TWIN} 0 {dt}
.control
set noaskquit
run
linearize
wrdata out.txt v(a)
.endc
.end
"""
    d, log = run_ngspice(net)
    v = d[K0:K0 + N, 1]
    a1, a2, i1, i2 = spectrum(v)
    return dict(model=model, ptot=ptot, tone=float(lvls(0.5 * (a1 + a2))), im3=float(lvls(max(i1, i2))))

def analytic(model, ptot):
    Is, n, Rs = PARAMS[model]
    ptone = ptot - 3.0103
    e0 = dbm_to_emf_peak(ptone)
    t = np.arange(N) / FS
    e = e0 * (np.sin(2 * np.pi * F1 * t) + np.sin(2 * np.pi * F2 * t))
    nv = n * VT
    def idiode(v):  # diode with series Rs, solved with Lambert W (v may be negative)
        x = (Is * Rs / nv) * np.exp(np.clip((v + Is * Rs) / nv, -700, 700))
        return nv / Rs * np.real(lambertw(x)) - Is
    def ipair(v): return idiode(v) - idiode(-v)
    v = e / 2
    for _ in range(60):   # Newton on f(v) = 2v + 50*ipair(v) - e
        h = 1e-7
        f = 2 * v + 50 * ipair(v) - e
        df = 2 + 50 * (ipair(v + h) - ipair(v - h)) / (2 * h)
        v = v - f / df
    a1, a2, i1, i2 = spectrum(v)
    return float(lvls(0.5 * (a1 + a2))), float(lvls(max(i1, i2)))

if __name__ == "__main__":
    LV_NG = [-40, -30, -20, -10]
    MODELS = ["D1N5711", "D1N4148", "BAT85"]
    jobs = [(m, p) for m in MODELS for p in LV_NG] + [("NONE", -10), ("NONE", -40)]
    with ProcessPoolExecutor() as ex:
        ng = list(ex.map(ng_run, jobs))
    out = {"ngspice": ng, "analytic": {}}
    LV_AN = list(range(-70, 0, 5))
    for m in MODELS + ["D1N5711_LO"]:
        out["analytic"][m] = [dict(ptot=p, **dict(zip(("tone", "im3"), analytic(m, p)))) for p in LV_AN]
    json.dump(out, open("sim1c_results.json", "w"), indent=1)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
    print("--- ngspice (transient, Cj+1 nH) ---")
    for m in MODELS + ["NONE"]:
        r = [x for x in ng if x["model"] == m]
        for x in r:
            dbc = x["im3"] - x["tone"]
            oip3 = x["tone"] - dbc / 2
            print(f"{m:8s} total {x['ptot']:+4d} dBm: tone_out {x['tone']:7.2f} dBm  IM3 {dbc:8.1f} dBc  OIP3 {oip3:7.1f} dBm")
    print("--- analytic memoryless ---")
    for m in MODELS + ["D1N5711_LO"]:
        for x in out["analytic"][m]:
            dbc = x["im3"] - x["tone"]
            print(f"{m:10s} total {x['ptot']:+4d} dBm: IM3 {dbc:8.1f} dBc  OIP3 {x['tone'] - dbc/2:7.1f} dBm")
    col = dict(D1N5711="C0", D1N4148="C1", BAT85="C2", D1N5711_LO="C3")
    for m in MODELS + ["D1N5711_LO"]:
        a = out["analytic"][m]
        ax[0].plot([x["ptot"] for x in a], [x["im3"] - x["tone"] for x in a], "-", color=col[m], label=f"{m} (analytic)")
        ax[1].plot([x["tone"] for x in a], [x["im3"] for x in a], "-", color=col[m], label=f"{m} (analytic)")
        r = [x for x in ng if x["model"] == m]
        ax[0].plot([x["ptot"] for x in r], [x["im3"] - x["tone"] for x in r], "o", color=col[m], mfc="none", ms=7, label=f"{m} (ngspice)")
        ax[1].plot([x["tone"] for x in r], [x["im3"] for x in r], "o", color=col[m], mfc="none", ms=7)
    ax[0].axvspan(-70, -40, color="g", alpha=.08); ax[0].text(-69, -30, "realistic\nRX levels", fontsize=8)
    ax[0].set_xlabel("Total two-tone power at SDR port (dBm)"); ax[0].set_ylabel("IM3 relative to one tone (dBc)")
    ax[0].set_title("IM3 vs level, 14.00/14.01 MHz"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=7, loc="lower right")
    ax[1].set_xlabel("Output power per tone (dBm)"); ax[1].set_ylabel("IM3 product power (dBm)"); ax[1].grid(alpha=.3)
    ax[1].set_title("Two-tone intercept plot (3:1 slope)")
    plt.tight_layout(); plt.savefig("plot_1c_im3.png", dpi=130)
