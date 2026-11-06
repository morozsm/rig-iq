"""Extra: attenuator (pi pad) ahead of the antiparallel pair. Pad in series with the SDR line, limiter at the SMA side
(source 50 -> pad -> pair || 50 ohm load). Shows what clamp level a 3 / 6 dB pad buys, at the cost of RX loss."""
import numpy as np, json
from concurrent.futures import ProcessPoolExecutor
from common import *
F = 14e6
PADS = {0: None, 3: (292.4, 17.6), 6: (150.5, 37.4)}
def run(args):
    model, pad, pdbm = args
    per = 1 / F; dt = per / 200
    p = PADS[pad]
    padnet = "Rp0 src_ a 1e-6" if p is None else f"Rsh1 mid 0 {p[0]}\nRser0 src_ x 0.0001\n"
    if p is None:
        padnet = "Rz src_ a 1e-6"
    else:
        padnet = f"Rsh1 src_ 0 {p[0]}\nRse src_ a {p[1]}\nRsh2 a 0 {p[0]}"
    # pi pad: shunt - series - shunt ; second shunt sits at node a together with limiter and load (load node = a)
    net = f"""* pad study
.include @LIB@
{OPTS}
V1 src 0 sin(0 {dbm_to_emf_peak(pdbm)} {F})
Rs src src_ 50
{padnet}
Rl a 0 50
{lim_branches(model)}
.tran {dt} {70*per} 0 {dt}
.control
set noaskquit
run
linearize
wrdata out.txt v(a)
.endc
.end
"""
    d, _ = run_ngspice(net)
    a, _ = fund(d[:, 0], d[:, 1], F, 40)
    return model, pad, pdbm, float(p_dbm_from_peak(a))
if __name__ == "__main__":
    jobs = [(m, pad, p) for m in ("D1N5711", "BAT85") for pad in PADS for p in (-40, 7, 10, 20, 24)]
    with ProcessPoolExecutor() as ex: res = list(ex.map(run, jobs))
    json.dump(res, open("sim1e_results.json", "w"))
    for m in ("D1N5711", "BAT85"):
        for pad in PADS:
            r = {x[2]: x[3] for x in res if x[0] == m and x[1] == pad}
            print(f"{m:8s} pad {pad} dB: small-signal (-40 in) {r[-40]:.2f} dBm out; out @ +7 {r[7]:+.1f}, +10 {r[10]:+.1f}, +20 {r[20]:+.1f}, +24 {r[24]:+.1f} dBm")
