"""Task 1a: coupled-microstrip cross-section sweep (even/odd modes) for the VU coupler."""
import numpy as np, json, time
from fdsolver import *

H = 32 * D          # 0.2112 mm (JLC 7628 prepreg 0.2104 mm snapped to grid)
ER = 4.4
T = 6 * D           # 0.0396 mm (JLC calc: 1 oz outer = 1.6 mil)
MASK = (5 * D, 2 * D, 3.8)   # mask on laminate 1.2 mil, on copper 0.6 mil, eps 3.8 (JLC calc values)

def single_sweep():
    ws = np.arange(0.30, 0.46, 2 * D)
    z = []
    for w in ws:
        zz, ee, za = ms_single(w, H, ER, T, mask=MASK)
        z.append((w, zz, ee))
    return np.array(z)

if __name__ == "__main__":
    t0 = time.time()
    sg = single_sweep()
    print("single line with soldermask:\n", np.round(sg, 3))
    w50 = np.interp(50.0, sg[::-1, 1], sg[::-1, 0])
    print("w for 50 ohm (mask): %.4f mm" % w50)
    gaps = [0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60, 0.80]
    out = {"w50_single": float(w50), "gaps": gaps, "rows": []}
    for s in gaps:
        s_q = round(s / (2 * D)) * 2 * D
        ws = w50 + np.arange(-3, 4) * 2 * D
        ws = np.round(ws / (2 * D)) * 2 * D
        data = []
        for w in ws:
            m = ms_modes(w, s_q, H, ER, T, mask=MASK)
            data.append([w, *m["even"], *m["odd"]])
        data = np.array(data)
        # columns: w, Ze, ee_e, Za_e, Zo, ee_o, Za_o
        fit = lambda col: np.polyfit(data[:, 0], data[:, col], 2)
        pe, po = fit(1), fit(4)
        wf = np.linspace(ws[0], ws[-1], 400)
        Ze = np.polyval(pe, wf); Zo = np.polyval(po, wf)
        Z0 = np.sqrt(Ze * Zo)
        w_match = float(np.interp(50.0, Z0[::-1], wf[::-1]))
        row = dict(gap=s_q, w=w_match,
                   Ze=float(np.polyval(pe, w_match)), Zo=float(np.polyval(po, w_match)),
                   ee_e=float(np.polyval(fit(2), w_match)), ee_o=float(np.polyval(fit(5), w_match)))
        row["k"] = (row["Ze"] - row["Zo"]) / (row["Ze"] + row["Zo"])
        out["rows"].append(row)
        print({k: round(v, 4) for k, v in row.items()}, "%.0fs" % (time.time() - t0))
    json.dump(out, open("data/t1_sweep.json", "w"), indent=1)
