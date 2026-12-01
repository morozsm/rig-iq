"""Task 1c: directivity fixes (bridging-C compensation, wiggly-line, stripline) + power handling + plots."""
import numpy as np, json
from scipy.optimize import minimize_scalar
from t1_coupler import *

fgrid = np.geomspace(50e6, 700e6, 300)
band = np.concatenate([np.linspace(144e6, 148e6, 5), np.linspace(420e6, 450e6, 9)])


def metrics(md, L, **kw):
    S = coupler(md, L, band, **kw)
    d = db(S[:, 2]) - db(S[:, 3])
    return d.min(), d


def stripline_modal(ha=32 * D, hb=161 * D, ea=4.4, eb=4.5, t=3 * D):
    """asymmetric stripline on L2: L1 plane ha above, L3 plane hb below."""
    def run(w, s, delta=0.0):
        yc = hb + 2 * delta; tt = t - 2 * delta; top = yc + tt + ha + 2 * delta
        L = [(0, yc, eb), (yc, top, ea)]
        out = {}
        for m in ("even", "odd"):
            cd, ca = solve_modes(L, w - 2 * delta, s + 2 * delta, tt, yc, m, y_box=top)
            out[m] = zeff(cd, ca)
        return out
    return run


if __name__ == "__main__":
    res = {}
    # ------------------------------------------------------------------ plain vs fixes
    for s in (0.25, 0.30):
        md = modal_data(s); L = solve_L(md)
        d0, _ = metrics(md, L)
        r = minimize_scalar(lambda c: -metrics(md, L, Cc=c * 1e-12)[0], bounds=(0.0, 0.6), method="bounded")
        cc = r.x
        dC, _ = metrics(md, L, Cc=cc * 1e-12)
        dCm, _ = metrics(md, L, Cc=cc * 0.75e-12); dCp, _ = metrics(md, L, Cc=cc * 1.25e-12)
        # wiggly: odd path longer by rho
        r2 = minimize_scalar(lambda x: -metrics(md, L, rho=x)[0], bounds=(0.0, 0.15), method="bounded")
        rho = r2.x
        dW, _ = metrics(md, L, rho=rho)
        dW2, _ = metrics(md, L, rho=rho * 0.8); dW3, _ = metrics(md, L, rho=rho * 1.2)
        res[s] = dict(L_mm=L * 1e3, D_plain_min=d0, Cc_pF=cc, D_Cc_min=dC, D_Cc_pm25=min(dCm, dCp),
                      rho=rho, D_wig_min=dW, D_wig_pm20=min(dW2, dW3), w=md["w"])
        print(s, {k: round(float(v), 3) for k, v in res[s].items()})

    # ------------------------------------------------------------------ stripline option
    run = stripline_modal()
    print("stripline (L2, 0.5oz) w50 search")
    out_s = []
    for s in (0.15, 0.20, 0.25):
        ws = np.arange(0.20, 0.42, 2 * D)
        rows = []
        for w in ws:
            m = run(w, s)
            rows.append([w, m["even"][0], m["odd"][0], m["even"][1], m["odd"][1]])
        rows = np.array(rows)
        Z0m = np.sqrt(rows[:, 1] * rows[:, 2])
        w50 = np.interp(50, Z0m[::-1], rows[::-1, 0])
        Ze = np.interp(w50, rows[:, 0], rows[:, 1]); Zo = np.interp(w50, rows[:, 0], rows[:, 2])
        ee = np.interp(w50, rows[:, 0], rows[:, 3]); eo = np.interp(w50, rows[:, 0], rows[:, 4])
        k = (Ze - Zo) / (Ze + Zo)
        md_s = dict(w=w50, Ze=Ze, Zo=Zo, ee_e=ee, ee_o=eo)
        # crude loss: Wheeler from direct deltas
        m0 = run(w50, s); md_ = run(w50, s, delta=D)
        md_s["dZa_e"] = md_["even"][2] - m0["even"][2]; md_s["dZa_o"] = md_["odd"][2] - m0["odd"][2]
        # stripline dielectric loss: alpha_d = pi*sqrt(eeff)*tand/lambda0  -> emulate via ER trick
        import t1_coupler as tc
        # find L for -30 dB
        def prop_sl(md, f, rough=ROUGH, tand=TAND):
            out = {}
            for kk, (Zm, e, dZ) in dict(e=(md["Ze"], md["ee_e"], md["dZa_e"]), o=(md["Zo"], md["ee_o"], md["dZa_o"])).items():
                Za = Zm * np.sqrt(e)
                ac = np.array([alpha_c(ff, Zm, Za, Za + dZ, D, rough_rms_um=0.0) for ff in f])
                ad = np.pi * np.sqrt(e) * tand * f / C0
                out[kk] = (Zm, ac + ad + 1j * 2 * np.pi * f * np.sqrt(e) / C0, ac, ad)
            return out
        tc_prop = tc.prop; tc.prop = prop_sl
        try:
            Ls = solve_L(md_s)
            S = coupler(md_s, Ls, band)
            Dm = (db(S[:, 2]) - db(S[:, 3])).min()
            S450 = coupler(md_s, Ls, np.array([450e6]))
            il = -db(S450[0, 1])
            Sf = coupler(md_s, Ls, fgrid)
        finally:
            tc.prop = tc_prop
        row = dict(gap=s, w=float(w50), Ze=Ze, Zo=Zo, k=k, ee_e=ee, ee_o=eo, L_mm=Ls * 1e3, D_min=float(Dm), IL450=float(il))
        out_s.append(row); print({a: round(float(b), 3) for a, b in row.items()})
    res["stripline"] = out_s

    # ------------------------------------------------------------------ chosen design + plots
    s = 0.25
    md = modal_data(s); L = solve_L(md)
    cc = res[s]["Cc_pF"] * 1e-12
    cases = {"plain microstrip": {}, "bridging C (%.2f pF x2)" % (cc * 1e12): dict(Cc=cc),
             "wiggly (odd path +%.1f%%)" % (res[s]["rho"] * 100): dict(rho=res[s]["rho"])}
    fig, ax = plt.subplots(2, 2, figsize=(11, 7.5), dpi=100)
    for name, kw in cases.items():
        S = coupler(md, L, fgrid, **kw)
        ax[0, 0].semilogx(fgrid / 1e6, db(S[:, 2]), label=name)
        ax[0, 1].semilogx(fgrid / 1e6, db(S[:, 2]) - db(S[:, 3]), label=name)
        ax[1, 0].semilogx(fgrid / 1e6, -db(S[:, 1]), label=name)
        ax[1, 1].semilogx(fgrid / 1e6, -db(S[:, 0]), label=name)
    ax[0, 0].set_title("Coupling S31 [dB] (gap %.2f, w %.3f, L %.1f mm)" % (s, md["w"], L * 1e3))
    ax[0, 1].set_title("Directivity S31/S41 [dB]"); ax[1, 0].set_title("Through-line insertion loss [dB]  (ideal 50 ohm ports)")
    ax[1, 1].set_title("Return loss [dB]")
    ax[0, 0].axhline(-30, color="k", ls=":"); ax[0, 0].axhline(-18, color="r", ls=":")
    ax[0, 1].axhline(20, color="g", ls=":")
    ax[1, 0].axhline(0.2, color="r", ls=":")
    ax[1, 1].set_ylim(0, 70)
    for a in ax.flat:
        a.grid(True, which="both", alpha=0.3); a.set_xlabel("MHz"); a.axvspan(144, 148, color="y", alpha=.2); a.axvspan(420, 450, color="y", alpha=.2)
    ax[0, 0].legend(fontsize=8)
    plt.tight_layout(); plt.savefig("plots/t1_coupler.png"); plt.close()

    # k and directivity vs gap
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8), dpi=100)
    ax[0].plot([r["gap"] for r in sweep["rows"]], [r["k"] for r in sweep["rows"]], "o-")
    ax[0].set_xlabel("gap [mm]"); ax[0].set_ylabel("k = (Ze-Zo)/(Ze+Zo)"); ax[0].grid(True); ax[0].set_title("Coupling coefficient vs gap (w tuned for 50 ohm)")
    ax[1].plot([r["gap"] for r in sweep["rows"]], [r["ee_e"] for r in sweep["rows"]], "o-", label="eps_eff even")
    ax[1].plot([r["gap"] for r in sweep["rows"]], [r["ee_o"] for r in sweep["rows"]], "s-", label="eps_eff odd")
    ax[1].legend(); ax[1].grid(True); ax[1].set_xlabel("gap [mm]"); ax[1].set_title("Mode velocity mismatch (microstrip)")
    plt.tight_layout(); plt.savefig("plots/t1_k_vs_gap.png"); plt.close()

    # ------------------------------------------------------------------ power handling
    for ffreq, P in ((144e6, 100.0), (450e6, 75.0)):
        S = coupler(md, L, np.array([ffreq]))
        il = -db(S[0, 1]); frac = 1 - 10 ** (-il / 10)
        # split conductor/dielectric: from prop
        p = prop(md, np.array([ffreq]))
        ac = 0.5 * (p["e"][2][0] + p["o"][2][0]); ad = 0.5 * (p["e"][3][0] + p["o"][3][0])
        Pc = P * (1 - np.exp(-2 * ac * L))
        print(f"{ffreq/1e6:.0f} MHz P={P} W: IL={il:.3f} dB, total dissipated {P*frac:.2f} W, conductor {Pc:.2f} W")
        res[f"pwr_{int(ffreq/1e6)}"] = dict(IL_dB=float(il), P_diss_W=float(P * frac), P_cond_W=float(Pc))
    json.dump(res, open("data/t1_fixes.json", "w"), indent=1, default=float)
