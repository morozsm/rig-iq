"""1a: CW transfer curve at 14 MHz, antiparallel diode pair at the SDR SMA (50 ohm source, 50 ohm load)."""
import numpy as np, math, json
from concurrent.futures import ProcessPoolExecutor
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

F = 14e6
MODELS = ["D1N5711", "D1N5711_C16", "D1N5711_LO", "D1N4148", "BAT85"]
LEVELS = list(np.arange(-40, 20.01, 2.5)) + [7.0, 10.0]
LEVELS = sorted(set(round(x, 2) for x in LEVELS))
NCYC_SETTLE, NCYC_MEAS, PPC = 30, 40, 200

def run(args):
    model, pdbm = args
    per = 1 / F; dt = per / PPC
    net = f"""* 1a transfer {model} {pdbm} dBm
.include @LIB@
{OPTS}
V1 src 0 sin(0 {dbm_to_emf_peak(pdbm)} {F})
Rs src a 50
Rl a 0 50
{lim_branches(model)}
.tran {dt} {(NCYC_SETTLE+NCYC_MEAS)*per} 0 {dt}
.control
set noaskquit
run
linearize
wrdata out.txt v(a) i(Vi1) i(Vi2) v(n2) v(n4)
.endc
.end
"""
    d, log = run_ngspice(net)
    t = d[:, 0]; va = d[:, 1]; i1 = d[:, 3]; i2 = d[:, 5]; vn2 = d[:, 7]; vn4 = d[:, 9]
    a, vv = fund(t, va, F, NCYC_MEAS)
    n = len(vv)
    ptot = np.mean(vv ** 2) / 50
    pd1 = np.mean(vn2[-n:] * i1[-n:]); pd2 = np.mean(vn4[-n:] * i2[-n:])
    ipk = max(np.max(np.abs(i1[-n:])), np.max(np.abs(i2[-n:])))
    irms = max(np.sqrt(np.mean(i1[-n:] ** 2)), np.sqrt(np.mean(i2[-n:] ** 2)))
    return dict(model=model, pin=pdbm, pout=float(p_dbm_from_peak(a)), pout_tot=float(10*np.log10(ptot*1000+1e-30)),
                vpk=float(np.max(np.abs(vv))), ipk=float(ipk), irms=float(irms),
                pd_mw=float(max(pd1, pd2) * 1e3), pd_total_mw=float((pd1 + pd2) * 1e3))

if __name__ == "__main__":
    jobs = [(m, p) for m in MODELS for p in LEVELS]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(run, jobs))
    json.dump(res, open("sim1a_results.json", "w"), indent=1)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
    summary = {}
    for m in MODELS:
        r = sorted([x for x in res if x["model"] == m], key=lambda x: x["pin"])
        pin = np.array([x["pin"] for x in r]); pout = np.array([x["pout"] for x in r])
        lo = pin <= -35
        il = float(np.mean(pin[lo] - pout[lo]))                 # small-signal insertion loss at 14 MHz
        comp = pin - pout - il
        # 1 dB compression: interpolate first crossing
        p1 = None
        for k in range(1, len(pin)):
            if comp[k] >= 1.0 > comp[k - 1]:
                p1 = float(np.interp(1.0, [comp[k - 1], comp[k]], [pin[k - 1], pin[k]])); break
        g = lambda p: next(x for x in r if abs(x["pin"] - p) < 1e-6)
        summary[m] = dict(il_14=il, p1db_in=p1, out7=g(7)["pout"], out10=g(10)["pout"], out20=g(20)["pout"],
                          ipk20=g(20)["ipk"], irms20=g(20)["irms"], pd20=g(20)["pd_mw"], pdtot20=g(20)["pd_total_mw"],
                          vpk20=g(20)["vpk"], out0=g(0)["pout"])
        ax[0].plot(pin, pout, "o-", ms=3, label=m)
        ax[1].plot(pin, pin - pout, "o-", ms=3, label=m)
    xs = np.array([-40, 20]); ax[0].plot(xs, xs, "k--", lw=0.8, label="linear")
    ax[0].axhline(3, color="r", ls=":", lw=0.8); ax[0].axhline(0, color="r", ls=":", lw=0.8)
    ax[0].set_xlabel("Available power from 50 ohm source (dBm)"); ax[0].set_ylabel("Power into 50 ohm SDR load, fundamental (dBm)")
    ax[0].set_title("14 MHz CW transfer, antiparallel pair at SMA"); ax[0].grid(alpha=.3); ax[0].legend(fontsize=8)
    ax[1].set_xlabel("Available power (dBm)"); ax[1].set_ylabel("Pin - Pout (dB)"); ax[1].set_ylim(-1, 25)
    ax[1].set_title("Compression"); ax[1].grid(alpha=.3); ax[1].axhline(1, color="k", lw=.6)
    plt.tight_layout(); plt.savefig("plot_1a_transfer.png", dpi=130)
    json.dump(summary, open("sim1a_summary.json", "w"), indent=1)
    for m, s in summary.items():
        print(m, {k: (round(v, 3) if v is not None else None) for k, v in s.items()})
