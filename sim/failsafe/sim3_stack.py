"""3: tandem-match coupler (tandem_match.cir topology), T2 on one vs two stacked FT50-43 cores.
Coupling to TAP (SDR sample, = reverse-direction port, A) and isolation in TX direction (B), directivity = A - B.
Case "ideal": lossless inductors, k = 0.995 (as in sim/tandem_match.cir).
Case "loss":  adds a frequency-dependent parallel loss resistor across the 10-turn winding of each transformer,
              Rp = w*L/tand with tand = f/35 MHz (ASSUMED, crude 43-material-like; mu' held constant)."""
import numpy as np, json
from concurrent.futures import ProcessPoolExecutor
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import *

N = 10; AL = 440e-9
FR = np.geomspace(1.8e6, 54e6, 25)

def netlist(f, drive, mult1, mult2, loss, k=0.995):
    L1 = AL * mult1; L2 = AL * mult2
    L1n = L1 * N * N; L2n = L2 * N * N
    w = 2 * np.pi * f
    tand = f / 35e6
    rp1 = f"Rp1 0 a {w * L1n / tand}" if loss else ""
    rp2 = f"Rp2 j1 0 {w * L2n / tand}" if loss else ""
    src = ("Rs src j1 50\nRl j2 0 50" if drive == "radio" else "Rs src j2 50\nRl j1 0 50")
    return f"""* tandem stack f={f}
{OPTS}
Vs src 0 dc 0 ac 1
{src}
L1p j1 j2 {L1}
L1s 0 a {L1n}
K1 L1p L1s 0 {k}
L2p j1 0 {L2n}
L2s a b {L2}
K2 L2p L2s {k}
{rp1}
{rp2}
Ra a 0 50
Rb b 0 50
.ac lin 1 {f} {f}
.control
set noaskquit
run
wrdata out.txt v(a) v(b) v(j1) v(j2)
.endc
.end
""".replace("K1 L1p L1s 0 ", "K1 L1p L1s ")

def one(args):
    f, drive, m1, m2, loss = args
    d, log = run_ngspice(netlist(f, drive, m1, m2, loss))
    d = d.reshape(1, -1) if d.ndim == 1 else d
    c = lambda i: d[0, i] + 1j * d[0, i + 1]
    a, b, j1, j2 = c(1), c(4), c(7), c(10)
    thru = j2 / j1 if drive == "radio" else j1 / j2
    return f, drive, m1, m2, loss, 20 * np.log10(abs(2 * a)), 20 * np.log10(abs(2 * b)), 20 * np.log10(abs(thru))

if __name__ == "__main__":
    configs = {"single (ref)": (1, 1), "T2 stacked x2": (1, 2), "T1+T2 stacked x2": (2, 2)}
    jobs = [(f, dr, m1, m2, loss) for loss in (False, True) for (m1, m2) in configs.values() for dr in ("ant", "radio") for f in FR]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(one, jobs))
    tab = {}
    for r in res:
        tab[(r[2], r[3], r[4], r[1], r[0])] = r[5:]
    out = {}
    fig, ax = plt.subplots(2, 2, figsize=(12, 8))
    for li, loss in enumerate((False, True)):
        for name, (m1, m2) in configs.items():
            cA = np.array([tab[(m1, m2, loss, "ant", f)][0] for f in FR]); cB = np.array([tab[(m1, m2, loss, "radio", f)][0] for f in FR])
            fA = np.array([tab[(m1, m2, loss, "ant", f)][1] for f in FR]); fB = np.array([tab[(m1, m2, loss, "radio", f)][1] for f in FR])
            thr = np.array([tab[(m1, m2, loss, "radio", f)][2] for f in FR])
            dirT = np.minimum(cA - cB, 100.0)   # >100 dB = numerical zero (perfect cancellation in the ideal model)
            out[f"{'loss' if loss else 'ideal'}|{name}"] = {f"{f/1e6:.2f}": dict(tap_rx=float(cA[i]), tap_tx=float(cB[i]), dir_tap=float(dirT[i]), fwd_tx=float(fB[i]), thru=float(thr[i])) for i, f in enumerate(FR)}
            ax[li, 0].semilogx(FR / 1e6, cA, label=name)
            ax[li, 1].semilogx(FR / 1e6, dirT, label=name)
        ax[li, 0].set_title(f"TAP coupling, ANT->TAP ({'with crude core loss' if loss else 'ideal lossless'})"); ax[li, 1].set_title("TAP directivity = coupling(RX dir) - coupling(TX dir)")
        ax[li, 0].set_ylabel("dB"); ax[li, 1].set_ylabel("dB")
        for a_ in ax[li]: a_.grid(alpha=.3, which="both"); a_.legend(fontsize=8); a_.set_xlabel("MHz")
    plt.tight_layout(); plt.savefig("plot_3_stack.png", dpi=130)
    json.dump(out, open("sim3_results.json", "w"), indent=1)
    for k, v in out.items():
        print(k)
        for fm in ("1.80", "3.60", "7.06", "14.12", "28.09", "54.00"):
            kk = min(v, key=lambda s: abs(float(s) - float(fm)))
            x = v[kk]
            print(f"   {kk:>6s} MHz: TAP rx {x['tap_rx']:7.2f}  TAP tx {x['tap_tx']:8.2f}  dir {x['dir_tap']:6.1f}  FWDtx {x['fwd_tx']:7.2f}  thru {x['thru']:.3f}")
