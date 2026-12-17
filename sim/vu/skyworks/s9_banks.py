"""Loaded Lite input and current sharing under the RF3 stress stimulus."""
import json
import numpy as np
from clamp import large, im3, net_clamp
from models import WORK, model_card, run_ngspice
from s8_rev07 import HF, VF  # registers the datasheet fits


def sharing(m1, m2, mhz):
    # Separate voltage and current samples on each identical-layout branch.
    body = net_clamp(m1, m1, 2).replace("a1 g DCL", "a1 g SECOND").replace("g b1 DCL", "g b1 SECOND")
    f = mhz*1e6
    body += model_card(m2, "SECOND")
    net = f"""* Two independent pairs
{body}
Vs src 0 SIN(0 {2*np.sqrt(100*10**(-.1))} {f})
Rs src n 50
Rl n 0 50
.options reltol=1e-5 abstol=1e-12 vntol=1e-9
.control
tran {1/f/240} {40/f} 0 {1/f/240}
wrdata {WORK}/split.txt v(n) i(Lca0) i(Lcb0) i(Lca1) i(Lcb1) v(src)
quit
.endc
.end"""
    run_ngspice(net, "split")
    a = np.loadtxt(f"{WORK}/split.txt")
    assert a[-1, 0]*f > 39.999
    t = np.linspace(28/f, 40/f, 4800, endpoint=False)
    v, ia, ib, ic, id_, vs = [np.interp(t, a[:, 0], col) for col in a[:, 1::2].T]
    total = np.mean(v*(vs-2*v)/50)
    # Independent power check using KCL at n.
    assert abs(total - np.mean(v*(ia+ib+ic+id_))) < 1e-5
    return dict(models=[m1, m2], MHz=mhz, bank_mW=round(total*1e3, 3),
                pairs=[dict(Ipk_mA=round(np.max(abs(i))*1000, 3),
                            Ipos_mA=round(np.mean(np.maximum(i, 0))*1000, 3),
                            pair_mW=round(np.mean(v*(i+j))*1000, 3))
                       for i, j in ((ia, ib), (ic, id_))])


def lite(model, stacked=False):
    rows = {}
    for f in HF:
        rows[f] = {}
        for power in (-40, 0, 7, 14, 20):
            result = large(model, model, f*1e6, power, pad=True, stacked=stacked)
            rows[f][power] = {k: round(result[k], 5) for k in ("P_total_dBm", "Vpk", "IL_dB")}
    for f in (14, 54):
        for p in (-40, -20):
            result = im3(model, model, (f-.5)*1e6, p, pad=True, stacked=stacked, npts=128)
            rows[f][f"IM3_dBc_{p}"] = round(result["IM3_dBc"], 2)
    return rows


if __name__ == "__main__":
    result = dict(sharing=[sharing(m1, m2, f) for m1, m2 in
                           (("BAT15", "BAT15"), ("typ", "typ"), ("lo", "hi"), ("lo", "typ"))
                           for f in (1.8, 54, 144, 450)],
                  D301_stack={m: lite(m, True) for m in VF},
                  D301={m: lite(m) for m in ("SMS7621", *VF)})
    with open("data/s9_banks.json", "w") as out:
        json.dump(result, out, indent=1)
