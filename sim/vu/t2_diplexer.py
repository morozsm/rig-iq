"""Task 2: HF/VU diplexer (LPF branch + HPF branch) with E-series values and realistic 0603 parasitics.
Nodal analysis (own MNA), S-parameters of the 3-port: P1=COM (to PE42540 RF3), P2=HF (TAP_HF), P3=VU (TAP_VU)."""
import numpy as np, json, itertools
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

Z0 = 50.0
E24 = np.array([1.0,1.1,1.2,1.3,1.5,1.6,1.8,2.0,2.2,2.4,2.7,3.0,3.3,3.6,3.9,4.3,4.7,5.1,5.6,6.2,6.8,7.5,8.2,9.1])
E12 = E24[::2]

def snap(x, series):
    dec = 10 ** np.floor(np.log10(x)); m = x / dec
    cand = np.concatenate([series, [10.0]]); i = np.argmin(abs(np.log(cand / m)))
    return cand[i] * dec

def neighbours(x, series, n=2):
    dec = 10 ** np.floor(np.log10(x)); ser = np.concatenate([series / 10, series, series * 10, [100.0]]) * dec * 1.0
    ser = np.sort(np.unique(np.round(np.concatenate([series * dec / 10 * 10 ** k for k in range(0, 1)] + [series * dec * 10, series * dec / 10]), 6)))
    i = np.argmin(abs(np.log(ser / x)))
    return ser[max(0, i - n): i + n + 1]

# ------------------------------------------------------------------ component models
class Parasitics:
    def __init__(self, esl=0.5e-9, c_q=500.0, l_q=50.0, l_cp=0.10e-12, l_qmax=None, c_via=0.0):
        self.esl, self.c_q, self.l_q, self.l_cp = esl, c_q, l_q, l_cp
        self.c_via = c_via

def y_cap(C, f, p):
    w = 2 * np.pi * f
    esr = 1 / (w * C * p.c_q)
    if p is None: return 1j * w * C
    return 1 / (esr + 1j * w * p.esl + 1 / (1j * w * C))

def y_ind(L, f, p):
    w = 2 * np.pi * f
    r = w * L / p.l_q
    return 1 / (r + 1j * w * L) + 1j * w * p.l_cp

IDEAL = None

def ideal_y_cap(C, f): return 1j * 2 * np.pi * f * C
def ideal_y_ind(L, f): return 1 / (1j * 2 * np.pi * f * L)

# ------------------------------------------------------------------ netlist
# nodes: 0 gnd, 1 COM, 2 HF, 3 VU, 4.. internal
def netlist(v):
    """v: dict of values. LPF: COM -L1- a -L3- b -L5- HF with C2 at a, C4 at b.  HPF: COM -C1- c -C3- d -C5- VU, L2 at c, L4 at d."""
    return [("L", "L1", 1, 4, v["L1"]), ("C", "C2", 4, 0, v["C2"]), ("L", "L3", 4, 5, v["L3"]),
            ("C", "C4", 5, 0, v["C4"]), ("L", "L5", 5, 2, v["L5"]),
            ("C", "C1", 1, 6, v["C1"]), ("L", "L2", 6, 0, v["L2"]), ("C", "C3", 6, 7, v["C3"]),
            ("L", "L4", 7, 0, v["L4"]), ("C", "C5", 7, 3, v["C5"])]

def s_params(v, f, par=None):
    nl = netlist(v); N = 8
    nf = len(f)
    Y = np.zeros((nf, N, N), complex)
    for typ, name, a, b, val in nl:
        if par is None:
            y = ideal_y_cap(val, f) if typ == "C" else ideal_y_ind(val, f)
        else:
            y = y_cap(val, f, par) if typ == "C" else y_ind(val, f, par)
        # shunt capacitors/inductors to ground get an extra via inductance? (included in esl for C)
        Y[:, a, a] += y; Y[:, b, b] += y; Y[:, a, b] -= y; Y[:, b, a] -= y
    ports = [1, 2, 3]; inner = [4, 5, 6, 7]
    Ypp = Y[:, 1:4, 1:4]; Ypi = Y[:, 1:4, 4:8]; Yip = Y[:, 4:8, 1:4]; Yii = Y[:, 4:8, 4:8]
    Yp = Ypp - Ypi @ np.linalg.solve(Yii, Yip)
    I = np.eye(3)[None]
    S = (I - Z0 * Yp) @ np.linalg.inv(I + Z0 * Yp)
    return S

db = lambda x: 20 * np.log10(np.abs(x) + 1e-15)

# ------------------------------------------------------------------ prototype
def design(fc_lp, fc_hp, g=(1.1468, 1.3712, 1.9750, 1.3712, 1.1468)):
    w1 = 2 * np.pi * fc_lp; w2 = 2 * np.pi * fc_hp
    v = dict(L1=g[0] * Z0 / w1, C2=g[1] / (Z0 * w1), L3=g[2] * Z0 / w1, C4=g[3] / (Z0 * w1), L5=g[4] * Z0 / w1,
             C1=1 / (w2 * Z0 * g[0]), L2=Z0 / (w2 * g[1]), C3=1 / (w2 * Z0 * g[2]), L4=Z0 / (w2 * g[3]), C5=1 / (w2 * Z0 * g[4]))
    return v

def snap_all(v):
    out = {}
    for k, x in v.items():
        if k.startswith("L"):
            out[k] = snap(x * 1e9, E12) * 1e-9
        else:
            out[k] = snap(x * 1e12, E24) * 1e-12
    return out

F_LP = np.geomspace(1.8e6, 54e6, 60)
F_VU = np.concatenate([np.linspace(144e6, 148e6, 8), np.linspace(420e6, 450e6, 12), np.linspace(144e6, 450e6, 40)])
F_ISO_HF = np.geomspace(144e6, 450e6, 40)   # HF port rejection in VU band
F_ISO_VU = np.geomspace(1.8e6, 54e6, 40)

def figure_of_merit(v, par):
    S1 = s_params(v, F_LP, par); S2 = s_params(v, F_VU, par)
    il_hf = -db(S1[:, 0, 1]).min() if False else -db(S1[:, 0, 1])
    rl_hf = -db(S1[:, 0, 0]); il_vu = -db(S2[:, 0, 2]); rl_vu = -db(S2[:, 0, 0])
    S3 = s_params(v, F_ISO_HF, par); S4 = s_params(v, F_ISO_VU, par)
    rej_hf_at_vu = -db(S3[:, 0, 1]); rej_vu_at_hf = -db(S4[:, 0, 2])
    return dict(il_hf_max=il_hf.max(), rl_hf_min=rl_hf.min(), il_vu_max=il_vu.max(), rl_vu_min=rl_vu.min(),
                rej_hf_port_in_VU_min=rej_hf_at_vu.min(), rej_vu_port_in_HF_min=rej_vu_at_hf.min())

def cost(m):
    c = m["il_hf_max"] + m["il_vu_max"]
    c += 0.5 * max(0, 20 - m["rl_hf_min"]) + 0.5 * max(0, 20 - m["rl_vu_min"])
    c += 0.05 * max(0, 40 - m["rej_hf_port_in_VU_min"]) + 0.05 * max(0, 40 - m["rej_vu_port_in_HF_min"])
    return c

if __name__ == "__main__":
    par_nom = Parasitics()
    par_bad = Parasitics(esl=1.0e-9, c_q=300, l_q=25, l_cp=0.15e-12)   # pad/via-heavy, multilayer-type coils
    ideal = design(62e6, 115e6)
    print("ideal:", {k: round(x * (1e9 if k[0] == "L" else 1e12), 2) for k, x in ideal.items()})
    best = None
    for fl, fh in itertools.product((58e6, 62e6, 66e6, 70e6), (105e6, 110e6, 115e6, 120e6)):
        v = snap_all(design(fl, fh)); m = figure_of_merit(v, par_nom); c = cost(m)
        if best is None or c < best[0]: best = (c, v, fl, fh, m)
    c, v, fl, fh, m = best
    print("start (E-snapped prototype) fc_lp=%g fc_hp=%g cost=%.2f" % (fl / 1e6, fh / 1e6, c))
    # coordinate descent over E-series neighbours
    improved = True
    while improved:
        improved = False
        for k in list(v):
            ser = E12 if k[0] == "L" else E24; scale = 1e-9 if k[0] == "L" else 1e-12
            for cand in neighbours(v[k] / scale, ser, 2):
                vv = dict(v); vv[k] = cand * scale
                mm = figure_of_merit(vv, par_nom); cc = cost(mm)
                if cc < c - 1e-6: c, v, m, improved = cc, vv, mm, True
    print("optimised E-values:", {k: round(x * (1e9 if k[0] == "L" else 1e12), 1) for k, x in v.items()})
    res = {"values_nH_pF": {k: round(x * (1e9 if k[0] == "L" else 1e12), 1) for k, x in v.items()},
           "nominal_parasitics": m, "heavy_parasitics": figure_of_merit(v, par_bad), "ideal_parts": figure_of_merit(v, None)}
    for k in ("nominal_parasitics", "heavy_parasitics", "ideal_parts"):
        print(k, {a: round(float(b), 2) for a, b in res[k].items()})
    # ESL sweep
    res["esl_sweep"] = {}
    for esl in (0.3e-9, 0.5e-9, 1.0e-9, 1.5e-9):
        mm = figure_of_merit(v, Parasitics(esl=esl)); res["esl_sweep"][f"{esl*1e9:.1f}nH"] = {a: round(float(b), 2) for a, b in mm.items()}
        print("ESL", esl * 1e9, {a: round(float(b), 2) for a, b in mm.items()})
    # inductor-Q sweep
    res["lq_sweep"] = {}
    for q in (15, 25, 50, 80):
        mm = figure_of_merit(v, Parasitics(l_q=q)); res["lq_sweep"][f"Q{q}"] = {a: round(float(b), 2) for a, b in mm.items()}
        print("coil Q", q, {a: round(float(b), 2) for a, b in mm.items()})
    # ---------------- plots
    f = np.geomspace(1e6, 1500e6, 800)
    fig, ax = plt.subplots(2, 2, figsize=(11, 7.5), dpi=100)
    for name, par, ls in (("ideal parts", None, "--"), ("0603 nominal (ESL 0.5 nH, coil Q50, Cp 0.10 pF)", par_nom, "-"),
                          ("heavy parasitics (ESL 1 nH, Q25, Cp 0.15 pF)", par_bad, ":")):
        S = s_params(v, f, par)
        ax[0, 0].semilogx(f / 1e6, db(S[:, 0, 1]), ls=ls, label=name)
        ax[0, 1].semilogx(f / 1e6, db(S[:, 0, 2]), ls=ls)
        ax[1, 0].semilogx(f / 1e6, db(S[:, 0, 0]), ls=ls)
        ax[1, 1].semilogx(f / 1e6, db(S[:, 1, 2]), ls=ls)
    ax[0, 0].set_title("COM -> HF port (S21, LPF branch) [dB]"); ax[0, 1].set_title("COM -> VU port (S31, HPF branch) [dB]")
    ax[1, 0].set_title("COM return loss S11 [dB] (HF and VU matched)"); ax[1, 1].set_title("HF <-> VU port isolation S23 [dB]")
    ax[0, 0].set_ylim(-80, 3); ax[0, 1].set_ylim(-80, 3); ax[1, 0].set_ylim(-40, 0); ax[1, 1].set_ylim(-100, 0)
    for a in ax.flat:
        a.grid(True, which="both", alpha=.3); a.set_xlabel("MHz")
        a.axvspan(1.8, 54, color="b", alpha=.07); a.axvspan(144, 450, color="r", alpha=.07)
    ax[0, 0].legend(fontsize=7, loc="lower left")
    plt.tight_layout(); plt.savefig("plots/t2_diplexer.png"); plt.close()
    # ---------------- netlist export
    with open("data/diplexer.cir", "w") as fh_:
        fh_.write("* rig-iq VU diplexer, nominal values (E12 coils, E24 C0G caps)\n* P1=COM(node1) P2=HF(node2) P3=VU(node3)\n")
        for typ, name, a, b, val in netlist(v):
            fh_.write(f"{name} {a} {b} {val*1e9:.1f}n\n" if typ == "L" else f"{name} {a} {b} {val*1e12:.1f}p\n")
        fh_.write(".end\n")
    json.dump(res, open("data/t2_diplexer.json", "w"), indent=1, default=float)
