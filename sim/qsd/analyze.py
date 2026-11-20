"""Stage 2: LPTV sweeps, Monte Carlo, plots, key_numbers.json.  Needs _work/spice.json."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal
from qsdlib import *

F = 7.1e6
SP = json.load(open(os.path.join(WORK, "spice.json")))
K = {}          # key numbers -> key_numbers.json
DPI = 100
plt.rcParams.update({"font.size": 8, "axes.grid": True, "grid.alpha": 0.3})

def c(z):
    return complex(z[0], z[1])

# ---------------------------------------------------------------- Q1 DC
dc = SP["dc"]
K["q1_dc"] = {k: dict(mean_V=v[0], ripple_pp_V=v[1]) for k, v in dc.items() if k != "secs"}
K["q1_dc"]["headroom"] = dict(
    out_to_vcc_V=5 - dc["outi"][0], out_to_gnd_V=dc["outi"][0],
    max_symmetric_swing_pk_V=2.5 - 0.025)

# ---------------------------------------------------------------- Q2 baseband response
DELTAS = [1e3, 2e3, 3e3, 5e3, 7e3, 10e3, 15e3, 20e3, 30e3, 50e3, 70e3, 100e3, 150e3, 200e3, 300e3]
fine = np.logspace(2, np.log10(600e3), 60)
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
K["q2"] = {}
for cn, col in ((10, "C0"), (15, "C1"), (22, "C2")):
    S = lptv_setup(C=cn * 1e-9)
    gu = np.array([abs(lptv_tone(S, F + d)["out_i"]) for d in fine])
    gl = np.array([abs(lptv_tone(S, F - d)["out_i"]) for d in fine])
    g0 = gu[0]
    below = np.where(gu < g0 / np.sqrt(2))[0]
    # interpolate -3 dB point (upper sideband, relative to 100 Hz value)
    i = below[0]
    fm3 = np.exp(np.interp(np.log(g0 / np.sqrt(2)), np.log(gu[i - 1:i + 1][::-1]), np.log(fine[i - 1:i + 1][::-1])))
    sp = SP[f"sweep_C{cn}"]["tones"]
    sd = np.array([t["fbb"] for t in sp]); sg = np.array([abs(c(t["i"])) / t["amp"] for t in sp])
    sq = np.array([abs(c(t["q"])) / t["amp"] for t in sp])
    ax[0].semilogx(fine / 1e3, 20 * np.log10(gu / g0), col, label=f"C={cn} nF  LPTV")
    ax[0].semilogx(fine / 1e3, 20 * np.log10(gl / g0), col + "--", lw=0.7)
    ax[0].semilogx(sd / 1e3, 20 * np.log10(sg / g0), col + "o", ms=3)
    ax[1].semilogx(fine / 1e3, 20 * np.log10(gu), col, label=f"C={cn} nF")
    K["q2"][f"C{cn}nF"] = dict(
        gain_lowfreq_VperV_emf=float(g0), gain_lowfreq_dB=float(20 * np.log10(g0)),
        f3dB_upper_kHz=float(fm3 / 1e3),
        f3dB_lower_kHz=float(np.exp(np.interp(np.log(gl[0] / np.sqrt(2)), np.log(gl[::-1]), np.log(fine[::-1]))) / 1e3),
        spice_pts=[dict(delta_kHz=float(d / 1e3), gain_VperV=float(g), gain_rel_dB=float(20 * np.log10(g / g0)),
                        q_over_i=float(q / gi)) for d, g, q, gi in zip(sd, sg, sq, sg)],
        lptv_pts=[dict(delta_kHz=float(d / 1e3), gain_rel_dB=float(20 * np.log10(abs(lptv_tone(S, F + d)["out_i"]) / g0)))
                  for d in DELTAS])
    # spice vs lptv max difference
    dl = [20 * np.log10(abs(lptv_tone(S, F + d)["out_i"]) / g0) for d in DELTAS]
    ds = 20 * np.log10(sg / g0)
    K["q2"][f"C{cn}nF"]["max_spice_minus_lptv_dB"] = float(np.max(np.abs(np.array(dl) - ds)))
ax[0].axhline(-3, color="k", lw=0.5)
ax[0].set_ylim(-12, 2); ax[0].set_xlabel("offset from LO, kHz"); ax[0].set_ylabel("rel. gain, dB")
ax[0].set_title("Baseband response (solid F+d, dashed F-d, dots ngspice)")
ax[0].legend(fontsize=6)
ax[1].set_xlabel("offset from LO, kHz"); ax[1].set_ylabel("V out / V EMF, dB"); ax[1].set_title("Absolute gain per channel (x10 amp)")
ax[1].legend(fontsize=6)
plt.tight_layout(); plt.savefig("q2_baseband.png", dpi=DPI); plt.close()

# ---------------------------------------------------------------- Q3 phase and sign
S15 = lptv_setup()
sb = SP["sideband"]["tones"]
K["q3"] = dict(spice=[], lptv=[])
for t in sb:
    zi, zq = c(t["i"]), c(t["q"])
    K["q3"]["spice"].append(dict(f_MHz=t["f"] / 1e6, fbb_kHz=t["fbb"] / 1e3,
                                 phase_Q_minus_I_deg=float(np.degrees(np.angle(zq / zi))),
                                 amp_ratio_Q_over_I=float(abs(zq / zi))))
    b = baseband_components(S15, t["f"])
    sg_ = np.sign(t["fbb"])   # phasor at negative baseband freq -> physical (cos) phase is conjugated
    K["q3"]["lptv"].append(dict(f_MHz=t["f"] / 1e6, phase_Q_minus_I_deg=float(sg_ * np.degrees(np.angle(b["xq"] / b["xi"]))),
                                amp_ratio_Q_over_I=float(abs(b["xq"] / b["xi"])),
                                z_pos_freq_gain=float(abs(b["plus"])), z_neg_freq_gain=float(abs(b["minus"]))))
K["q3"]["conclusion"] = ("Q leads I by +90 deg for F+d (USB): z=I+jQ=exp(-j w t) -> USB lands at NEGATIVE baseband "
                         "frequency, i.e. spectrum mirrored when I is wired to L and Q to R; swap I/Q (or invert spectrum) in SDR.")
dd = np.logspace(3, np.log10(300e3), 30)
fig, ax = plt.subplots(1, 2, figsize=(8, 3))
ph_u = [np.degrees(np.angle(baseband_components(S15, F + d)["xq"] / baseband_components(S15, F + d)["xi"])) for d in dd]
ph_l = [-np.degrees(np.angle(baseband_components(S15, F - d)["xq"] / baseband_components(S15, F - d)["xi"])) for d in dd]
ax[0].semilogx(dd / 1e3, ph_u, label="F+d  (LPTV)"); ax[0].semilogx(dd / 1e3, ph_l, label="F-d  (LPTV)")
for t in K["q3"]["spice"]:
    ax[0].plot(abs(t["fbb_kHz"]), t["phase_Q_minus_I_deg"], "ko", ms=4)
ax[0].set_xlabel("|offset|, kHz"); ax[0].set_ylabel("arg(Q/I), deg"); ax[0].set_title("Q phase relative to I (dots: ngspice)"); ax[0].legend(fontsize=6)
sd_ = np.linspace(-150, 150, 601)
ax[1].axvline(0, color="k", lw=0.5)
ax[1].plot([-50], [1], "r^", label="F+50k tone appears at -50 kHz in I+jQ")
ax[1].plot([70], [1], "b^", label="F-70k tone appears at +70 kHz in I+jQ")
ax[1].set_xlim(-150, 150); ax[1].set_ylim(0, 1.5); ax[1].set_xlabel("baseband freq of I+jQ, kHz"); ax[1].set_yticks([])
ax[1].set_title("Which sideband appears where (as wired)"); ax[1].legend(fontsize=6, loc="upper center")
plt.tight_layout(); plt.savefig("q3_iq_phase.png", dpi=DPI); plt.close()

# ---------------------------------------------------------------- Q4 Monte Carlo
rng = np.random.default_rng(1234)

def irr_pair(S, d):
    b1 = baseband_components(S, F + d); b2 = baseband_components(S, F - d)
    return b1, b2

def irr_db(b1, b2, corr=None):
    xi1, xq1, xi2, xq2 = b1["xi"], b1["xq"], b2["xi"], b2["xq"]
    if corr:
        a, bb = corr
        xq1 = a * xq1 + bb * xi1; xq2 = a * xq2 + bb * xi2
    wanted = abs(0.5 * np.conj(xi1 - 1j * xq1))      # F+d at -d in I+jQ
    image = abs(0.5 * (xi2 + 1j * xq2))              # F-d leaking to the same -d bin
    return 20 * np.log10(wanted / image)

def trial(captol, rtol, eps, ron_tol=0.0, dref=50e3, dcheck=(10e3, 50e3, 100e3)):
    caps = 15e-9 * (1 + rng.uniform(-captol, captol, 4))
    names = ["r2", "rg1", "r3", "rf1", "r4", "rg2", "r1", "rf2"]
    nom = dict(r2=10e3, rg1=100e3, r3=10e3, rf1=100e3, r4=10e3, rg2=100e3, r1=10e3, rf2=100e3)
    res = {k: nom[k] * (1 + rng.uniform(-rtol, rtol)) for k in names}
    ron = 5.0 * (1 + rng.uniform(-ron_tol, ron_tol, 4)) if ron_tol else 5.0
    S = lptv_setup(caps=caps, res=res, lo_err_deg=eps, ron=ron)
    out = {}
    b1, b2 = irr_pair(S, dref)
    rho = 0.5 * (b1["xq"] / b1["xi"] + b2["xq"] / b2["xi"])   # blind balancing sees the sideband-average (static) part
    a = 1 / rho.imag; bb = -rho.real / rho.imag      # static real 2x2 fix, fitted at dref
    for d in dcheck:
        x1, x2 = irr_pair(S, d)
        out[f"raw_{int(d/1e3)}k"] = irr_db(x1, x2)
        out[f"corr_{int(d/1e3)}k"] = irr_db(x1, x2, (a, bb))
    return out

NT = 300
scen = []
for captol in (0.01, 0.05):
    for eps in ("0-3 uniform", 0.0, 1.0, 2.0, 3.0):
        scen.append((captol, eps, 0.0))
scen.append((0.01, "0-3 uniform", 0.10))   # + Ron +-10 % across the four switch paths
mc = {}
for captol, eps, rt in scen:
    key = f"cap{int(captol*100)}%_eps{eps}" + ("_ron10%" if rt else "")
    rows = []
    for _ in range(NT):
        e = rng.uniform(0, 3) if isinstance(eps, str) else eps
        rows.append(trial(captol, 0.01, e, ron_tol=rt))
    stat = {}
    for k in rows[0]:
        v = np.array([r[k] for r in rows])
        stat[k] = dict(median=float(np.median(v)), p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)),
                       min=float(v.min()), max=float(v.max()))
    mc[key] = dict(stat=stat, raw50=[r["raw_50k"] for r in rows], corr50=[r["corr_50k"] for r in rows])
K["q4"] = {k: v["stat"] for k, v in mc.items()}
K["q4_note"] = f"N={NT} trials per row; uniform tolerances (+-bound); resistors +-1% (8 amp resistors); LPTV exact solver; IRR measured at |offset|=10/50/100 kHz; corr_* = after static real 2x2 I/Q correction fitted at 50 kHz"
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
for key, col in (("cap1%_eps0-3 uniform", "C0"), ("cap5%_eps0-3 uniform", "C3")):
    v = np.sort(mc[key]["raw50"]); vc = np.sort(mc[key]["corr50"])
    ax[0].plot(v, np.linspace(0, 1, len(v)), col, label=key.replace("_", " ") + " raw")
    ax[0].plot(vc, np.linspace(0, 1, len(vc)), col + "--", label="after static (blind) IQ fix")
ax[0].set_xlabel("image rejection @50 kHz, dB"); ax[0].set_ylabel("CDF"); ax[0].legend(fontsize=6); ax[0].set_title("Monte Carlo IRR (N=%d)" % NT)
labels = ["0", "1", "2", "3"]
for captol, col in ((0.01, "C0"), (0.05, "C3")):
    med = [mc[f"cap{int(captol*100)}%_eps{float(e)}"]["stat"]["raw_50k"]["median"] for e in labels]
    p10 = [mc[f"cap{int(captol*100)}%_eps{float(e)}"]["stat"]["raw_50k"]["p10"] for e in labels]
    ax[1].plot([float(x) for x in labels], med, col + "o-", label=f"cap +-{int(captol*100)}% median")
    ax[1].plot([float(x) for x in labels], p10, col + "s--", label=f"cap +-{int(captol*100)}% 10th pct")
ax[1].set_xlabel("LO phase error, deg"); ax[1].set_ylabel("IRR @50 kHz, dB"); ax[1].legend(fontsize=6); ax[1].set_title("IRR vs LO phase error (no SW correction)")
plt.tight_layout(); plt.savefig("q4_irr_mc.png", dpi=DPI); plt.close()

# ---------------------------------------------------------------- Q5 levels / gain
S = lptv_setup()
g_mid = abs(lptv_tone(S, F + 10e3)["out_i"])
K["q5"] = dict(gain_VperV_emf_pk_per_channel_at_10k=float(g_mid))
rows = []
for p in (-94, -73, -54, -33):
    vp = float(vp_from_dbm(p)); vo_pk = g_mid * vp; vrms = vo_pk / np.sqrt(2)
    rows.append(dict(p_detector_dbm=p, emf_pk_uV=vp * 1e6, out_pk_mV=vo_pk * 1e3, out_rms_mV=vrms * 1e3,
                     out_dBV=float(dbv(vrms)), out_dBu=float(dbu(vrms))))
K["q5"]["table"] = rows
# "S9 = -73 dBm at antenna, after -21 dB coupler" -> -94 dBm at detector
K["q5"]["interpretation"] = "S9 at antenna -73 dBm -> -94 dBm at detector input (after 21 dB coupler); S9+40 -> -54 dBm. Table also lists -73/-33 dBm at the detector in case the levels were meant AFTER the coupler."
lv = sorted([v for k, v in SP.items() if k.startswith("level_")], key=lambda x: x["pdbm"])
P = np.array([v["pdbm"] for v in lv]); vp = np.array([v["vp"] for v in lv])
o1 = np.array([abs(c(v["harm"]["1"]["i"])) for v in lv])
gain = o1 / vp
o2 = np.array([abs(c(v["harm"]["2"]["i"])) for v in lv]); o3 = np.array([abs(c(v["harm"]["3"]["i"])) for v in lv])
g_small = gain[0]
comp = 20 * np.log10(gain / g_small)
K["q5"]["sweep"] = [dict(pdbm=float(p), out_pk_fund_V=float(o), gain_dB_rel_small=float(cc),
                         pk_swing_I_V=float(v["pk_i"]), a_node_pp_V=float(v["a_pp"]),
                         hd2_dBc=float(20 * np.log10(max(a2, 1e-12) / o)), hd3_dBc=float(20 * np.log10(max(a3, 1e-12) / o)))
                    for p, o, cc, v, a2, a3 in zip(P, o1, comp, lv, o2, o3)]
# 1 dB compression (interpolate)
idx = np.where(comp < -1)[0]
if len(idx):
    i = idx[0]; p1 = np.interp(-1, [comp[i], comp[i - 1]], [P[i], P[i - 1]])
    K["q5"]["p1dB_input_dBm_at_detector"] = float(p1)
    K["q5"]["p1dB_input_dBm_at_antenna_with_21dB_coupler"] = float(p1 + 21)
    K["q5"]["p1dB_out_pk_V"] = float(np.interp(p1, P, o1))
K["q5"]["rail_limit_pk_V"] = 2.475
K["q5"]["p_for_rail_linear_dBm_detector"] = float(dbm_from_vp(2.475 / g_small))
# line input
K["q5"]["max_out_rms_V"] = 2.475 / np.sqrt(2); K["q5"]["max_out_dBu"] = float(dbu(2.475 / np.sqrt(2)))
K["q5"]["scarlett_clip_pk_V_at_+10dBu"] = float(0.7746 * 10 ** (10 / 20) * np.sqrt(2))
K["q5"]["scarlett_clip_pk_V_at_+22dBu"] = float(0.7746 * 10 ** (22 / 20) * np.sqrt(2))
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
ax[0].plot(P, 20 * np.log10(o1 / np.sqrt(2)), "o-", label="ngspice fundamental, I (dBV rms)")
ax[0].plot(P, 20 * np.log10(vp * g_small / np.sqrt(2)), "k--", lw=0.7, label="linear")
ax[0].axhline(20 * np.log10(2.475 / np.sqrt(2)), color="r", lw=0.7, label="op-amp rail limit")
for p in (-94, -54): ax[0].axvline(p, color="g", lw=0.6, ls=":")
ax[0].set_xlabel("available power at detector input, dBm"); ax[0].set_ylabel("dBV rms / channel"); ax[0].legend(fontsize=6); ax[0].set_title("Output level vs input")
ax[1].plot(P, comp, "o-", label="gain change, dB")
ax[1].plot(P, [r["hd3_dBc"] for r in K["q5"]["sweep"]], "s-", label="HD3 of baseband tone, dBc")
ax[1].plot(P, [r["hd2_dBc"] for r in K["q5"]["sweep"]], "^-", label="HD2, dBc")
ax[1].set_ylim(-120, 5); ax[1].set_xlabel("available power at detector input, dBm"); ax[1].legend(fontsize=6); ax[1].set_title("Compression / distortion")
plt.tight_layout(); plt.savefig("q5_levels.png", dpi=DPI); plt.close()

# ---------------------------------------------------------------- Q5b noise (analytic estimate)
kT = 1.380649e-23 * 290
def amp_noise(rn=10e3, rf=100e3, rg=100e3, en=8.7e-9):
    k4 = lambda r: np.sqrt(4 * kT * r)
    gn = 1 + rf / rn
    vp = k4(rn * rg / (rn + rg)) * gn           # +IN divider resistors (source impedance rn||rg)
    vn = k4(rn) * rf / rn                       # input resistor to cap
    vf = k4(rf)
    ve = en * gn
    return float(np.sqrt(vp ** 2 + vn ** 2 + vf ** 2 + ve ** 2))
Rs = 50.0; Gc = g_mid
src_density = Gc * np.sqrt(4 * kT * Rs)     # per channel V/rtHz from source thermal noise (one side)
K["q5b_noise"] = {}
for rn, rf, rg in ((10e3, 100e3, 100e3), (4.7e3, 47e3, 47e3), (2.2e3, 22e3, 22e3), (1e3, 10e3, 10e3)):
    eo = amp_noise(rn, rf, rg)
    h = np.pi ** 2 / 8        # odd-harmonic folding of source noise: 1 + 1/9 + 1/25 ...
    nf = h + (eo / src_density) ** 2
    K["q5b_noise"][f"R={rn/1e3:g}k/Rf={rf/1e3:g}k"] = dict(out_noise_nV_rtHz=eo * 1e9, NF_dB=float(10 * np.log10(nf)),
                                                        NF_at_antenna_dB_with_21dB_coupler=float(10 * np.log10(nf) + 21))
K["q5b_noise_note"] = ("ANALYTIC estimate only (not from ngspice): op-amp en 8.7 nV/rtHz + resistor thermal noise, source noise folded from odd LO harmonics "
                       "(pi^2/8), Ron/kTC noise ignored; real value is probably 1-3 dB worse.")
n_rs = 10 ** (K["q5b_noise"]["R=10k/Rf=100k"]["NF_dB"] / 10)
K["q5b_noise"]["sensitivity_2k4Hz_dBm_at_antenna_NF_total"] = float(-174 + 10 * np.log10(2400) + K["q5b_noise"]["R=10k/Rf=100k"]["NF_at_antenna_dB_with_21dB_coupler"])
K["q5b_noise"]["out_noise_rms_in_96kHz_uV"] = float(amp_noise() * np.sqrt(96e3) * 1e6)

# ---------------------------------------------------------------- Q6 Zin / S11
zin_pts = {}
for tag, f in (("lo", F - 50e3), ("mid", F), ("hi", F + 50e3)):
    zs = c(SP[f"zin_{tag}"]["z"]); zl = lptv_zin(S, f)
    zin_pts[tag] = dict(f_MHz=f / 1e6, spice=[zs.real, zs.imag], lptv=[zl.real, zl.imag],
                        s11_dB_spice=float(20 * np.log10(abs((zs - 50) / (zs + 50)))),
                        s11_dB_lptv=float(20 * np.log10(abs((zl - 50) / (zl + 50)))),
                        vswr_lptv=float((1 + abs((zl - 50) / (zl + 50))) / (1 - abs((zl - 50) / (zl + 50)))))
K["q6"] = zin_pts
dz = np.concatenate([-np.logspace(5.7, 2, 40), np.logspace(2, 5.7, 40)])
zz = np.array([lptv_zin(S, F + d) for d in dz])
s11 = (zz - 50) / (zz + 50)
K["q6"]["note"] = "Zin is looked into the node between the 50-ohm source resistor and C1 (0.1 uF, 0.2 ohm at 7 MHz); includes the 10k bias to Vref."
K["q6"]["worst_s11_dB_within_100kHz"] = float(max(20 * np.log10(abs(s11[np.abs(dz) <= 100e3]))))
K["q6"]["best_s11_dB_within_100kHz"] = float(min(20 * np.log10(abs(s11[np.abs(dz) <= 100e3]))))
wrl = -K["q6"]["worst_s11_dB_within_100kHz"]
K["q6"]["pad_options"] = {f"{A} dB pad": dict(worst_return_loss_dB=float(wrl + 2 * A), extra_NF_dB=A) for A in (3, 6, 10)}
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
ax[0].plot(dz / 1e3, zz.real, label="R"); ax[0].plot(dz / 1e3, zz.imag, label="X"); ax[0].set_ylim(-150, 250)
ax[0].set_xlabel("RF offset from LO, kHz"); ax[0].set_ylabel("ohm"); ax[0].legend(fontsize=6); ax[0].set_title("Detector Zin (LPTV); dots: ngspice")
for tag, d in (("lo", -50), ("mid", 0), ("hi", 50)):
    ax[0].plot(d, zin_pts[tag]["spice"][0], "C0o", ms=3); ax[0].plot(d, zin_pts[tag]["spice"][1], "C1o", ms=3)
ax[1].plot(dz / 1e3, 20 * np.log10(abs(s11))); ax[1].set_xlabel("RF offset from LO, kHz"); ax[1].set_ylabel("|S11|, dB (50 ohm)")
ax[1].set_title("Return loss of the detector port")
plt.tight_layout(); plt.savefig("q6_zin.png", dpi=DPI); plt.close()

# ---------------------------------------------------------------- Q7 harmonics
K["q7"] = {}
odd = [1, 3, 5, 7, 9, 11, 13, 15]
ref = abs(lptv_tone(S, F + 50e3)["out_i"])
K["q7"]["lptv_unfiltered_dB_rel_F+50k"] = {f"{n}F+50k": float(20 * np.log10(abs(lptv_tone(S, n * F + 50e3)["out_i"]) / ref)) for n in odd}
K["q7"]["ideal_1_over_n_dB"] = {f"{n}F": float(-20 * np.log10(n)) for n in odd}
K["q7"]["lptv_even_nominal_dB"] = {f"{n}F+50k": float(20 * np.log10(max(abs(lptv_tone(S, n * F + 50e3)["out_i"]), 1e-12) / ref)) for n in (2, 4, 6)}

def tones_of(tag):
    return {round(t["f"]): abs(c(t["i"])) / t["amp"] for t in SP[f"harm2_{tag}"]["tones"]}
K["q7"]["spice"] = {}
for n, d in ((3, 25e3), (5, 35e3), (7, 45e3)):
    a = {}
    for tag in ("nofilt", "lpf9"):
        g = tones_of(tag)
        inb_f = sorted(f for f in g if abs(f - F) < 400e3)
        ref_same = np.exp(np.interp(d, [f - F for f in inb_f], np.log([g[f] for f in inb_f])))   # F+d gain, log-interp in d
        a[tag + "_dB_rel_F+d_same_offset"] = float(20 * np.log10(g[round(n * F + d)] / ref_same))
    a["filter_improvement_dB"] = a["nofilt_dB_rel_F+d_same_offset"] - a["lpf9_dB_rel_F+d_same_offset"]
    a["lptv_unfiltered_dB_rel_F+d"] = float(20 * np.log10(abs(lptv_tone(S, n * F + d)["out_i"]) / abs(lptv_tone(S, F + d)["out_i"])))
    K["q7"]["spice"][f"{n}F+{int(d/1e3)}k"] = a
# in-band effect of the filter (loaded by the detector)
inb = {}
for t0 in SP["harm2_nofilt"]["tones"]:
    if abs(t0["f"] - F) < 400e3:
        t1 = [t for t in SP["harm2_lpf9"]["tones"] if t["f"] == t0["f"]][0]
        inb[f"{(t0['f']-F)/1e3:.0f}k"] = float(20 * np.log10(abs(c(t1["i"])) / abs(c(t0["i"]))))
K["q7"]["filter_inband_gain_change_dB_spice"] = inb
# ideal LC theory: attenuation of 5th-order Butterworth, 50/50
def bw_att_db(f, fc, n=5): return 10 * np.log10(1 + (f / fc) ** (2 * n))
K["q7"]["lpf9_ideal_attenuation_dB"] = {f"{n}F": float(bw_att_db(n * F, 9e6)) for n in (1, 3, 5, 7)}
# band plan
bands = [("40 m", 7.0, 7.3), ("30/20 m", 10.1, 14.35), ("17/15 m", 18.068, 21.45), ("12/10 m", 24.89, 29.7), ("6 m", 50.0, 54.0)]
g5 = [0.618, 1.618, 2.0, 1.618, 0.618]
plan = []
for name, lo, hi in bands:
    fc = 1.25 * hi
    wc = 2 * np.pi * fc * 1e6
    Cs = [g5[0] / (wc * 50), g5[2] / (wc * 50), g5[4] / (wc * 50)]
    Ls = [g5[1] * 50 / wc, g5[3] * 50 / wc]
    plan.append(dict(band=name, lo_MHz=[lo, hi], fc_MHz=round(fc, 2),
                     C1_C5_pF=round(Cs[0] * 1e12, 1), C3_pF=round(Cs[1] * 1e12, 1), L2_L4_uH=round(Ls[0] * 1e6, 3),
                     loss_at_band_top_dB=float(bw_att_db(hi + 0.1, fc)), att_3F_at_band_bottom_dB=float(bw_att_db(3 * lo, fc)),
                     att_5F_at_band_bottom_dB=float(bw_att_db(5 * lo, fc))))
K["q7"]["band_plan_butterworth5_fc_1p25x_top"] = plan
fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
ns = [1, 3, 5, 7]
w = 0.35
r0 = [0] + [K["q7"]["spice"][f"{n}F+{d}k"]["nofilt_dB_rel_F+d_same_offset"] for n, d in ((3, 25), (5, 35), (7, 45))]
r1 = [0] + [K["q7"]["spice"][f"{n}F+{d}k"]["lpf9_dB_rel_F+d_same_offset"] for n, d in ((3, 25), (5, 35), (7, 45))]
x = np.arange(4)
ax[0].bar(x - w / 2, r0, w, label="no filter"); ax[0].bar(x + w / 2, r1, w, label="5-pole LPF 9 MHz")
ax[0].plot(x, [-20 * np.log10(n) for n in ns], "k_", ms=14, label="ideal 1/n")
ax[0].set_xticks(x); ax[0].set_xticklabels(["F+d", "3F+25k", "5F+35k", "7F+45k"]); ax[0].set_ylabel("dB rel. F+d (same offset d)"); ax[0].legend(fontsize=6)
ax[0].set_title("ngspice, LO=7.1 MHz")
ff = np.logspace(6.3, 8.2, 300)
for fc, col in ((9, "C0"), (17.5, "C1"), (26, "C2"), (36, "C3"), (67.5, "C4")):
    b, a = signal.butter(5, 2 * np.pi * fc * 1e6, analog=True)
    ww, hh = signal.freqs(b, a, 2 * np.pi * ff)
    ax[1].semilogx(ff / 1e6, 20 * np.log10(abs(hh)), col, label=f"fc={fc} MHz")
ax[1].set_ylim(-80, 3); ax[1].set_xlabel("MHz"); ax[1].set_ylabel("dB"); ax[1].legend(fontsize=6); ax[1].set_title("Band-switched 5-pole Butterworth (ideal 50 ohm)")
plt.tight_layout(); plt.savefig("q7_harmonics.png", dpi=DPI); plt.close()

json.dump(K, open("key_numbers.json", "w"), indent=1)
print("done")
