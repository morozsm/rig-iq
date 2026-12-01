"""Joint optimisation of gap / bridging C / length (coupling pinned to -30 dB @144)."""
import numpy as np, json
from t1_coupler import *
from t1_fixes import band
res = []
for s in (0.25, 0.30, 0.40, 0.50):
    md = modal_data(s)
    for cc in np.arange(0.0, 0.46, 0.025):
        try:
            L = solve_L(md, Cc=cc * 1e-12)
        except Exception:
            continue
        S = coupler(md, L, band, Cc=cc * 1e-12)
        d = db(S[:, 2]) - db(S[:, 3])
        S4 = coupler(md, L, np.array([450e6]), Cc=cc * 1e-12)
        res.append(dict(gap=s, Cc=float(cc), L_mm=L * 1e3, Dmin=float(d.min()), D144=float(d[0]), D450=float(d[-1]),
                        C450=float(db(S4[0, 2])), IL450=float(-db(S4[0, 1]))))
best = {}
for s in (0.25, 0.30, 0.40, 0.50):
    r = [x for x in res if x["gap"] == s]
    b = max(r, key=lambda x: x["Dmin"])
    # tolerance-aware: D at +-25% Cc (with L fixed)
    md = modal_data(s); L = b["L_mm"] / 1e3
    tol = min(((db(coupler(md, L, band, Cc=b["Cc"] * m * 1e-12)[:, 2]) - db(coupler(md, L, band, Cc=b["Cc"] * m * 1e-12)[:, 3])).min()) for m in (0.75, 1.25))
    b["D_tol25"] = float(tol)
    best[s] = b
    print(s, {k: round(v, 3) for k, v in b.items()})
    for x in r[::2]: print("    Cc=%.3f L=%.1f Dmin=%.1f D144=%.1f D450=%.1f C450=%.1f IL450=%.3f" % (x["Cc"], x["L_mm"], x["Dmin"], x["D144"], x["D450"], x["C450"], x["IL450"]))
json.dump(best, open("data/t1_joint.json", "w"), indent=1)
