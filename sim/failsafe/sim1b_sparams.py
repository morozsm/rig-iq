"""1b: small-signal S21/S11 of the antiparallel pair at 0 V bias (50 ohm source and load), 1-60 MHz.
Also DC forward-voltage sanity check of each diode model."""
import numpy as np, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

MODELS = ["D1N5711", "D1N5711_C16", "D1N4148", "BAT85"]

def ac(model, lead=1.0, extra=""):
    net = f"""* 1b AC {model}
.include @LIB@
{OPTS}
Vs src 0 dc 0 ac 1
Rs src a 50
Rl a 0 50
{lim_branches(model, lead) if model else ''}
{extra}
.ac dec 60 1e6 60e6
.control
set noaskquit
run
wrdata out.txt v(a)
.endc
.end
"""
    d, log = run_ngspice(net)
    f = d[:, 0]; va = d[:, 1] + 1j * d[:, 2]
    return f, 2 * va, 2 * va - 1          # S21, S11  (vs EMF=1 V)

def dcvf(model):
    out = {}
    for i in (1e-3, 15e-3, 50e-3):
        net = f"""* dc
.include @LIB@
I1 0 a {i}
D1 a 0 {model}
.dc I1 {i} {i} 1
.control
set noaskquit
run
wrdata out.txt v(a)
.endc
.end
"""
        d, _ = run_ngspice(net); out[i] = float(d[1] if d.ndim == 1 else d[0, 1])
    return out

if __name__ == "__main__":
    res = {}
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
    for m in MODELS:
        f, s21, s11 = ac(m)
        il = -20 * np.log10(abs(s21)); rl = -20 * np.log10(abs(s11))
        k = lambda x: int(np.argmin(abs(f - x)))
        res[m] = {fm: dict(il=float(il[k(fm * 1e6)]), rl=float(rl[k(fm * 1e6)])) for fm in (1.8, 14, 28, 54, 60)}
        res[m]["vf_dc"] = dcvf(m)
        ax[0].semilogx(f / 1e6, il, label=m); ax[1].semilogx(f / 1e6, rl, label=m)
    f, s21, s11 = ac(None)
    ax[0].set_title("Insertion loss, diodes off (0 V)"); ax[1].set_title("Return loss at SDR SMA")
    for a_ in ax:
        a_.set_xlabel("MHz"); a_.grid(alpha=.3, which="both"); a_.axvline(54, color="k", lw=.6, ls=":"); a_.legend(fontsize=8)
    ax[0].set_ylabel("dB"); ax[1].set_ylabel("dB")
    plt.tight_layout(); plt.savefig("plot_1b_sparams.png", dpi=130)
    json.dump(res, open("sim1b_results.json", "w"), indent=1, default=str)
    for m in MODELS:
        print(m, {k: v for k, v in res[m].items()})
