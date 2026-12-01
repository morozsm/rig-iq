"""Task 1d: freeze the recommended coupler (gap 0.35, 0.2 pF bridging C) and export numbers for tasks 3-5; final plots."""
import numpy as np, json
from scipy.optimize import minimize_scalar
from t1_coupler import *
from t1_fixes import band, fgrid
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

s = 0.35; Cc = 0.20e-12
md = modal_data(s)
L = solve_L(md, Cc=Cc)
Lplain = solve_L(md)
# wiggly: choose rho for max min-D with L re-pinned
def wig_obj(rho):
    Lw = solve_L(md, rho=rho)
    S = coupler(md, Lw, band, rho=rho); return -(db(S[:, 2]) - db(S[:, 3])).min()
rw = minimize_scalar(wig_obj, bounds=(0.0, 0.15), method="bounded").x
Lw = solve_L(md, rho=rw)

f = np.geomspace(30e6, 700e6, 300)
S = coupler(md, L, f, Cc=Cc)
out = dict(gap_mm=s, w_mm=md["w"], L_mm=L * 1e3, Cc_pF=Cc * 1e12, Ze=md["Ze"], Zo=md["Zo"], k=(md["Ze"] - md["Zo"]) / (md["Ze"] + md["Zo"]),
           ee_e=md["ee_e"], ee_o=md["ee_o"], L_plain_mm=Lplain * 1e3, rho_wiggly=rw, L_wiggly_mm=Lw * 1e3)
for k, fv in {144: 144e6, 148: 148e6, 430: 430e6, 450: 450e6}.items():
    Sx = coupler(md, L, np.array([fv]), Cc=Cc)[0]
    out[f"C{k}_dB"] = float(db(Sx[2])); out[f"IL{k}_dB"] = float(-db(Sx[1])); out[f"RL{k}_dB"] = float(-db(Sx[0]))
    out[f"D{k}_dB"] = float(db(Sx[2]) - db(Sx[3]))
fbd = np.linspace(100e6, 460e6, 100)
out["RL_min_100_460"] = float(-db(coupler(md, L, fbd, Cc=Cc)[:, 0]).max())
bb = np.concatenate([np.linspace(144e6, 148e6, 20), np.linspace(420e6, 450e6, 30)])
Sw = coupler(md, L, bb, Cc=Cc)
out["C_band_dB"] = dict(b2m=[float(db(Sw[:20, 2]).min()), float(db(Sw[:20, 2]).max())], b70=[float(db(Sw[20:, 2]).min()), float(db(Sw[20:, 2]).max())])
out["D_band_min"] = float((db(Sw[:, 2]) - db(Sw[:, 3])).min()); out["IL_band_max"] = float((-db(Sw[:, 1])).max())
for tag, c in (("Cc-25%", 0.75 * Cc), ("Cc+25%", 1.25 * Cc), ("Cc-50%", 0.5 * Cc), ("Cc+50%", 1.5 * Cc), ("noCc_sameL", 0.0)):
    Sx = coupler(md, L, bb, Cc=c); out["D_min_" + tag] = float((db(Sx[:, 2]) - db(Sx[:, 3])).min()); out["C144_" + tag] = float(db(Sx[0, 2]))
for tag, kw in (("rough0", dict(rough=0.0)), ("rough4um", dict(rough=4.0)), ("tand0.025", dict(tand=0.025))):
    out["IL450_" + tag] = float(-db(coupler(md, L, np.array([450e6]), Cc=Cc, **kw)[0, 1]))
Sp = coupler(md, Lplain, band); out["plain"] = dict(L_mm=Lplain * 1e3, D_min=float((db(Sp[:, 2]) - db(Sp[:, 3])).min()),
          IL450=float(-db(coupler(md, Lplain, np.array([450e6]))[0, 1])), C450=float(db(coupler(md, Lplain, np.array([450e6]))[0, 2])))
Sg = coupler(md, Lw, band, rho=rw); out["wiggly"] = dict(D_min=float((db(Sg[:, 2]) - db(Sg[:, 3])).min()),
          D_min_pm20=float(min((db(coupler(md, Lw, band, rho=rw * m)[:, 2]) - db(coupler(md, Lw, band, rho=rw * m)[:, 3])).min() for m in (0.8, 1.2))))
# power / heating
for ff, P, key in ((144e6, 100.0, "144"), (450e6, 75.0, "450")):
    Sx = coupler(md, L, np.array([ff]), Cc=Cc)[0]; il = -db(Sx[1]); p = prop(md, np.array([ff]))
    ac = 0.5 * (p["e"][2][0] + p["o"][2][0])
    Pc = P * (1 - np.exp(-2 * ac * L)); Pt = P * (1 - 10 ** (-il / 10))
    out["pwr" + key] = dict(P_in=P, IL=float(il), P_diss_total=float(Pt), P_cond=float(Pc), cond_W_per_m=float(Pc / L),
                            dT_K=float(Pc / L * 0.55), dT_K_VSWR3=float(Pc / L * 0.55 * 2.25))
out["f_MHz"] = (f / 1e6).tolist(); out["C_dB"] = db(S[:, 2]).tolist()
json.dump(out, open("data/t1_final.json", "w"), indent=1)
print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items() if k not in ("f_MHz", "C_dB")})

# ------------------------------------------------------------ plots
cases = [("plain microstrip (L=%.0f mm)" % (Lplain * 1e3), Lplain, {}),
         ("bridging C 0.2 pF x2 (L=%.0f mm)" % (L * 1e3), L, dict(Cc=Cc)),
         ("wiggly, odd path +%.1f%% (L=%.0f mm, ideal)" % (rw * 100, Lw * 1e3), Lw, dict(rho=rw))]
fig, ax = plt.subplots(2, 2, figsize=(11, 7.5), dpi=100)
for name, LL, kw in cases:
    Sx = coupler(md, LL, fgrid, **kw)
    ax[0, 0].semilogx(fgrid / 1e6, db(Sx[:, 2]), label=name)
    ax[0, 1].semilogx(fgrid / 1e6, db(Sx[:, 2]) - db(Sx[:, 3]), label=name)
    ax[1, 0].semilogx(fgrid / 1e6, -db(Sx[:, 1]))
    ax[1, 1].semilogx(fgrid / 1e6, -db(Sx[:, 0]))
ax[0, 0].set_title("Coupling S31 [dB]  gap %.2f  w %.3f mm" % (s, md["w"])); ax[0, 1].set_title("Directivity S31/S41 [dB]")
ax[1, 0].set_title("Through-line insertion loss [dB] (ideal ports)"); ax[1, 1].set_title("Return loss [dB]")
ax[0, 0].axhline(-30, color="k", ls=":"); ax[0, 0].axhline(-18, color="r", ls=":"); ax[0, 1].axhline(20, color="g", ls=":"); ax[1, 0].axhline(0.2, color="r", ls=":"); ax[1, 1].set_ylim(0, 70)
for a in ax.flat:
    a.grid(True, which="both", alpha=.3); a.set_xlabel("MHz"); a.axvspan(144, 148, color="y", alpha=.2); a.axvspan(420, 450, color="y", alpha=.2)
ax[0, 0].legend(fontsize=7)
plt.tight_layout(); plt.savefig("plots/t1_coupler.png"); plt.close()
# directivity vs Cc (tolerance picture)
ccs = np.linspace(0, 0.4, 81); dm = []
for c in ccs:
    Lc = solve_L(md, Cc=c * 1e-12); Sx = coupler(md, Lc, band, Cc=c * 1e-12); dm.append((db(Sx[:, 2]) - db(Sx[:, 3])).min())
fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.8), dpi=100)
ax[0].plot(ccs, dm); ax[0].axhline(20, color="g", ls=":"); ax[0].set_xlabel("bridging C per end [pF]"); ax[0].set_ylabel("min directivity 144-148 & 420-450 [dB]")
ax[0].set_title("Directivity vs compensation C (L re-pinned to -30 dB)"); ax[0].grid(True)
ax[1].plot([r["gap"] for r in sweep["rows"]], [r["k"] for r in sweep["rows"]], "o-"); ax[1].set_xlabel("gap [mm]"); ax[1].set_ylabel("k=(Ze-Zo)/(Ze+Zo)")
ax[1].set_title("k vs gap (w re-tuned to 50 ohm)"); ax[1].grid(True)
plt.tight_layout(); plt.savefig("plots/t1_comp_and_k.png"); plt.close()
out["dm_vs_cc"] = dict(cc=ccs.tolist(), d=[float(x) for x in dm])
json.dump(out, open("data/t1_final.json", "w"), indent=1)
