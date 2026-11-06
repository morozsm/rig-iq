"""1d: abrupt-start 14 MHz burst (+10 dBm available) into the antiparallel pair; overshoot vs steady clamp."""
import numpy as np, json
from concurrent.futures import ProcessPoolExecutor
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

F = 14e6; T0 = 20e-9

def run(args):
    model, lead, tr, phase, cl, pdbm = args
    e = dbm_to_emf_peak(pdbm)
    fn = "cos" if phase == "cos" else "sin"
    net = f"""* 1d edge {model} L={lead}n tr={tr}n {phase}
.include @LIB@
{OPTS}
B1 src 0 V = {e}*{fn}(2*3.14159265358979*{F}*(time-{T0}))*(time<{T0} ? 0 : (time<{T0+tr*1e-9} ? (time-{T0})/{tr*1e-9} : 1))
Rs src a 50
Rl a 0 50
Cl a 0 {cl}p
{lim_branches(model, lead)}
.tran 10p {T0 + 20/F} 0 10p
.control
set noaskquit
run
linearize
wrdata out.txt v(a)
.endc
.end
"""
    d, log = run_ngspice(net)
    t = d[:, 0]; v = d[:, 1]
    ss = np.max(np.abs(v[t > T0 + 12 / F]))
    first = np.abs(v[(t > T0 - 1e-12) & (t < T0 + 1 / F)])
    # time spent above 1.05x the steady clamp
    over = np.abs(v[t > T0]) > 1.05 * ss
    dur = float(np.sum(over) * 10e-12 * 1e9)
    return dict(model=model, lead=lead, tr=tr, phase=phase, cl=cl, ss=float(ss), first_cycle_pk=float(first.max()),
                over_pct=float(100 * (first.max() / ss - 1)), ns_above_1p05=dur), (t, v)

if __name__ == "__main__":
    cases = []
    for m in ("D1N5711", "BAT85", "D1N4148"):
        for lead in (1.0, 3.0):
            for tr in (0.1, 5.0):
                cases.append((m, lead, tr, "cos", 0, 10.0))
    cases += [("D1N5711", 1.0, 0.1, "sin", 0, 10.0), ("D1N5711", 1.0, 0.1, "cos", 5, 10.0), ("BAT85", 1.0, 0.1, "cos", 5, 10.0)]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(run, cases))
    json.dump([r[0] for r in res], open("sim1d_results.json", "w"), indent=1)
    for r, _ in res:
        print(f"{r['model']:8s} L={r['lead']:.0f}nH tr={r['tr']:.1f}ns {r['phase']} Cl={r['cl']}p: steady pk {r['ss']:.3f} V, first-cycle pk {r['first_cycle_pk']:.3f} V (+{r['over_pct']:.0f} %), >1.05x steady for {r['ns_above_1p05']:.2f} ns")
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for (r, (t, v)) in res:
        if r["model"] == "D1N5711" and r["lead"] == 1.0 and r["phase"] == "cos" and r["cl"] == 0:
            ax[0].plot((t - T0) * 1e9, v, label=f"{r['model']} tr={r['tr']} ns")
            ax[1].plot((t - T0) * 1e9, v, label=f"{r['model']} tr={r['tr']} ns")
        if r["model"] == "BAT85" and r["lead"] == 1.0 and r["phase"] == "cos" and r["cl"] == 0 and r["tr"] == 0.1:
            ax[0].plot((t - T0) * 1e9, v, label=f"{r['model']} tr={r['tr']} ns")
            ax[1].plot((t - T0) * 1e9, v, label=f"{r['model']} tr={r['tr']} ns")
    ax[0].set_xlim(-5, 150); ax[1].set_xlim(-0.5, 4)
    for a in ax: a.set_xlabel("ns after burst start"); a.set_ylabel("V at SDR SMA (V)"); a.grid(alpha=.3); a.legend(fontsize=8)
    ax[0].set_title("+10 dBm 14 MHz burst, cosine start (worst case)"); ax[1].set_title("first 4 ns")
    plt.tight_layout(); plt.savefig("plot_1d_edge.png", dpi=130)
