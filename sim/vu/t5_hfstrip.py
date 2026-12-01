"""Task 5: ESTIMATE of the HF tandem-match through line at 1.8-900 MHz (series-connected variant).
Cascade: SMA launch - 5 mm microstrip - solder transition - RG-316 25 mm with ferrite section (lumped) - transition - microstrip - launch.
All element values are engineering estimates in 3 scenarios (+ a pessimistic 'lossy bead' bound) anchored on the
rev 0.6 HF measurement (IL 0.10-0.16 dB, 1.8-54 MHz).  NOT a field simulation."""
import numpy as np, json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

Z0 = 50.0
f = np.geomspace(1.8e6, 900e6, 600); w = 2 * np.pi * f
db = lambda x: 20 * np.log10(np.abs(x) + 1e-15)
C0 = 299792458.0

def tl(Zc, gl):  # ABCD arrays (nf,2,2)
    ch, sh = np.cosh(gl), np.sinh(gl)
    M = np.zeros((len(gl), 2, 2), complex); M[:, 0, 0] = ch; M[:, 0, 1] = Zc * sh; M[:, 1, 0] = sh / Zc; M[:, 1, 1] = ch
    return M
def ser(Z):
    M = np.zeros((len(f), 2, 2), complex); M[:, 0, 0] = 1; M[:, 1, 1] = 1; M[:, 0, 1] = Z; return M
def shu(Y):
    M = np.zeros((len(f), 2, 2), complex); M[:, 0, 0] = 1; M[:, 1, 1] = 1; M[:, 1, 0] = Y; return M
def casc(*Ms):
    out = Ms[0]
    for M in Ms[1:]: out = out @ M
    return out
def sp(M):
    A, B, C, D = M[:, 0, 0], M[:, 0, 1], M[:, 1, 0], M[:, 1, 1]
    den = A + B / Z0 + C * Z0 + D
    return (A + B / Z0 - C * Z0 - D) / den, 2 / den

def line(length, eeff, alpha_db_m_ref, fref=1e9, Zc=50.0, exponent=0.5):
    a = alpha_db_m_ref / 8.686 * (f / fref) ** exponent
    g = a * length + 1j * w * np.sqrt(eeff) * length / C0
    return tl(Zc, g)

SC = {
 "low parasitics":  dict(Ll=0.2e-9, Cl=0.10e-12, Lt=1.0e-9, Ct=0.10e-12, Lc=1.0e-9, Rc=0.5, bead=0.0, Cp=0.03e-12),
 "nominal":         dict(Ll=0.4e-9, Cl=0.20e-12, Lt=2.0e-9, Ct=0.20e-12, Lc=3.0e-9, Rc=1.0, bead=0.0, Cp=0.08e-12),
 "high parasitics": dict(Ll=0.8e-9, Cl=0.35e-12, Lt=4.0e-9, Ct=0.40e-12, Lc=8.0e-9, Rc=1.5, bead=0.0, Cp=0.20e-12),
 "bound: lossy sleeve 2x20 ohm >200 MHz": dict(Ll=0.4e-9, Cl=0.20e-12, Lt=2.0e-9, Ct=0.20e-12, Lc=3.0e-9, Rc=1.0, bead=40.0, Cp=0.08e-12),
}

def through(p):
    Zbead = p["bead"] * f**4 / (f**4 + (200e6) ** 4)   # bound only: resistive sleeve loss switching on above ~200 MHz (HF anchor unchanged)
    Zc = p["Rc"] + Zbead + 1j * w * p["Lc"]
    launch = casc(shu(1j * w * p["Cl"] / 2), ser(1j * w * p["Ll"]), shu(1j * w * p["Cl"] / 2))
    trans = casc(shu(1j * w * p["Ct"] / 2), ser(1j * w * p["Lt"]), shu(1j * w * p["Ct"] / 2))
    ms = line(5e-3, 3.4, 8.0, 1e9)                 # 5 mm microstrip, ~0.8 dB/10cm @1GHz (from t1 model scaling)
    coax = line(12.5e-3, 2.1, 1.0, 1e9)           # RG-316 ~1 dB/m @1 GHz (from memory, flagged); 12.5 mm each side of the core section
    # coax Zc=50, PTFE eps 2.1 -> eeff 2.1
    left = casc(launch, ms, trans, coax)
    right = casc(coax, trans, ms, launch)
    return casc(left, ser(Zc), right)

res = {}
fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), dpi=100)
for name, p in SC.items():
    M = through(p); S11, S21 = sp(M)
    ax[0].semilogx(f / 1e6, -db(S21), label=name); ax[1].semilogx(f / 1e6, -db(S11), label=name)
    pick = lambda fm: int(np.argmin(abs(f - fm * 1e6)))
    res[name] = {f"IL{fm}": float(-db(S21[pick(fm)])) for fm in (1.8, 14, 54, 144, 430, 450, 900)}
    res[name].update({f"RL{fm}": float(-db(S11[pick(fm)])) for fm in (54, 144, 430, 450, 900)})
    # parasitic coupling into TAP_HF: capacitive Cp from through line to the 50-ohm tap (other tap end terminated 50 ohm)
    Cp = p["Cp"]; s31 = 1j * w * Cp * Z0 / 2 / (1 + 1j * w * Cp * Z0 / 2)
    ax[2].semilogx(f / 1e6, db(s31), label=name)
    res[name].update({f"Spar{fm}": float(db(s31[pick(fm)])) for fm in (144, 430, 450)})
    print(name, {k: round(v, 2) for k, v in res[name].items()})
ax[0].set_title("Estimated through-line IL [dB]"); ax[1].set_title("Estimated return loss [dB]"); ax[2].set_title("Estimated parasitic coupling into TAP_HF (S31) [dB]\n(capacitive path only; magnetic coupling above SRF assumed negligible)")
ax[0].set_ylim(0, 6); ax[1].set_ylim(0, 45); ax[2].set_ylim(-80, -20)
for a in ax:
    a.grid(True, which="both", alpha=.3); a.set_xlabel("MHz"); a.axvspan(144, 148, color="y", alpha=.25); a.axvspan(420, 450, color="y", alpha=.25)
ax[0].legend(fontsize=7)
plt.tight_layout(); plt.savefig("plots/t5_hfstrip.png"); plt.close()
# what reaches the SDR via the parasitic path: P_tx + S31 - diplexer LPF rejection (~46 dB min at 144, more above)
d = json.load(open("data/t2_diplexer.json"))
res["leak_to_SDR_dBm"] = {}
for name in ("nominal", "high parasitics"):
    for fm, P in ((144, 100), (430, 75)):
        res["leak_to_SDR_dBm"][f"{name}@{fm}"] = float(10 * np.log10(P * 1e3) + res[name][f"Spar{fm}"] - 46.0)
print(res["leak_to_SDR_dBm"])
json.dump(res, open("data/t5_hfstrip.json", "w"), indent=1)
