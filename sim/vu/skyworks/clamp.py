"""Shunt antiparallel clamp pair across a 50-ohm line (RF3 clamp and fail-safe SDR-port clamp), ngspice.
Source: Thevenin EMF 2*Vt behind 50 ohm (Vt = sqrt(2*50*Pavs)); load 50 ohm.  Optional relay branch at the node."""
import numpy as np, re
from models import *

def net_clamp(chip, pkg, n=1, relay=None, extra=""):
    pk = dict(PKG[pkg]); s = [model_card(chip, "DCL")]
    for k in range(n):
        s += [f"Lca{k} n a{k} {pk['L']:.4g}", f"Dca{k} a{k} g DCL", f"Cca{k} a{k} g {pk['Cp']:.4g}",
              f"Lcb{k} n b{k} {pk['L']:.4g}", f"Dcb{k} g b{k} DCL", f"Ccb{k} g b{k} {pk['Cp']:.4g}"]
    s.append(f"Lg g 0 {LBOARD/ n:.4g}")
    if relay == "open":   s += ["Lrl n rr 5n", "Crl rr 0 0.4p"]               # NC contact open: 0.4 pF to ground through 5 nH
    if relay == "closed": s += ["Lrl n rr 5n", "Rrl rr 0 0.05"]               # NC contact closed: <=5 nH, 50 mohm
    return "\n".join(s) + "\n" + extra

def ac_net(chip, pkg, n=1, relay=None, nopair=False):
    body = "" if nopair else net_clamp(chip, pkg, n, relay)
    if nopair and relay: body = net_clamp(chip, pkg, 0, relay) if False else "\n".join(["Lrl n rr 5n", "Crl rr 0 0.4p"] if relay == "open" else [])
    return "\n".join(["* ac", body, "Vs src 0 DC 0 AC 1", "Rs src n 50", "Rl n 0 50",
                      ".control", "set noaskquit", "ac dec 200 1e6 1e9", "wrdata AC_OUT v(n)", "quit", ".endc", ".end"])

def small_signal(chip, pkg, n=1, relay=None, tag="ac", nopair=False):
    net = ac_net(chip, pkg, n, relay, nopair).replace("AC_OUT", f"{WORK}/{tag}.txt")
    run_ngspice(net, tag)
    a = np.loadtxt(f"{WORK}/{tag}.txt")
    f = a[:, 0]; v = a[:, 1] + 1j * a[:, 2]
    s21 = 2 * v                       # EMF 1 V, 50/50: v(n)=0.5 S21
    Zin = v * 50 / (1 - 0 * v)        # placeholder not used
    return f, s21

def input_clamp(chip, pkg, n, relay, stacked):
    body = net_clamp(chip, pkg, n, relay)
    if not stacked:
        return body
    if n != 1:
        raise ValueError("Stacked input study uses exactly one string per polarity")
    pk = PKG[pkg]
    return (body.replace("Lca0 n ", "Lca0 na ").replace("Lcb0 n ", "Lcb0 nb ")
            + f"Lsa n sa {pk['L']}\nDsa sa na DCL\nCsa sa na {pk['Cp']}\n"
            + f"Lsb n sb {pk['L']}\nDsb nb sb DCL\nCsb nb sb {pk['Cp']}\n")


def line(pad):
    if pad:
        # Lite J2 to D301. C301 approximated as a short into a matched load.
        return "Rs src j2 50\nR301 j2 0 150\nR302 j2 n 37.4\nR304 n 0 150"
    return "Rs src n 50"


def large(chip, pkg, f, pdbm, n=1, relay=None, tag="lg", ncyc=40, nlast=12, npts=160, pad=False, stacked=False):
    Vt = np.sqrt(2 * 50 * 10 ** (pdbm / 10) * 1e-3); T = 1 / f
    net = "\n".join([f"* large {tag}", input_clamp(chip, pkg, n, relay, stacked),
                     f"Vs src 0 SIN(0 {2*Vt:.6g} {f:.6g})", line(pad), "Rl n 0 50",
                     ".options reltol=1e-4 abstol=1e-12 vntol=1e-9 gmin=1e-14 itl4=100",
                     f".tran {T/npts:.5g} {ncyc*T:.5g} 0 {T/npts:.5g}",
                     ".control", "set noaskquit", "run",
                     f"wrdata {WORK}/{tag}.txt v(n) i(Lca0) i(Lcb0)" + ("" if relay != "closed" else " i(Lrl)"), "quit", ".endc", ".end"])
    run_ngspice(net, tag)
    a = np.loadtxt(f"{WORK}/{tag}.txt")
    t = a[:, 0]; tg = np.linspace((ncyc - nlast) * T, ncyc * T, nlast * 200, endpoint=False)
    col = lambda c: np.interp(tg, t, a[:, c])
    v = col(1); ia = col(3); ib = col(5)
    th = 2 * np.pi * f * tg
    v1 = np.hypot(2 * np.mean(v * np.sin(th)), 2 * np.mean(v * np.cos(th)))
    v3 = np.hypot(2 * np.mean(v * np.sin(3 * th)), 2 * np.mean(v * np.cos(3 * th)))
    ptot = np.mean(v ** 2) / 50
    # Lca0/Lcb0 already measure just pair 0, including displacement current.
    pclamp_pair = float(np.mean(v * (ia + ib)))
    dbm = lambda p: 10 * np.log10(max(p, 1e-30) * 1e3)
    d = dict(P_in_dBm=pdbm, P_fund_dBm=dbm(v1 ** 2 / 100), P_total_dBm=dbm(ptot), Vpk=float(np.abs(v).max()),
             H3_dBc=float(20 * np.log10(max(v3, 1e-12) / v1)), Ipk_diode=float(max(np.abs(ia).max(), np.abs(ib).max())),
             Pdiss_pair_W=pclamp_pair, Pdiss_bank_W=n * pclamp_pair,
             Iavg_diode=float(np.mean(np.maximum(ia, 0))), Idc_check=float(np.mean(ia + ib)), IL_dB=float(pdbm - dbm(v1 ** 2 / 100)))
    return d

def im3(chip, pkg, f1, ptone_dbm, n=1, df=0.5e6, tag="im", relay=None, npts=64, pad=False, stacked=False):
    """two tones f1, f1+df (each ptone available); returns IM3 dBc (relative to the tone at the load)"""
    Vt = np.sqrt(2 * 50 * 10 ** (ptone_dbm / 10) * 1e-3); f2 = f1 + df; trec = 1 / df * 4 if False else 2.0 / (df / 0.5e6) * 1e-6
    T = 1 / f1; dt = T / npts
    nrec = int(round(trec / dt)); trec = nrec * dt                    # nominal record length
    # choose dt so that trec is exactly an integer number of both periods: pick trec = 2 us for df = 0.5 MHz (f1,f2 in 0.5 MHz grid)
    trec = 2e-6; tset = 8e-9 * 0 + 0.4e-6; dtq = trec / round(trec / dt)
    net = "\n".join([f"* im3 {tag}", input_clamp(chip, pkg, n, relay, stacked),
                     f"Vs1 s1 0 SIN(0 {2*Vt:.8g} {f1:.10g})", f"Vs2 src s1 SIN(0 {2*Vt:.8g} {f2:.10g})", line(pad), "Rl n 0 50",
                     ".options reltol=1e-6 abstol=1e-14 vntol=1e-10 method=gear maxord=2 gmin=1e-14 chgtol=1e-17 itl4=200 trtol=3",
                     f".tran {dtq:.8g} {tset+trec:.8g} 0 {dtq/2:.8g}", ".control", "set noaskquit", "run",
                     f"wrdata {WORK}/{tag}.txt v(n)", "quit", ".endc", ".end"])
    run_ngspice(net, tag)
    a = np.loadtxt(f"{WORK}/{tag}.txt"); t = a[:, 0]
    from scipy.interpolate import CubicSpline
    N = int(round(trec / dtq)); tg = tset + np.arange(N) * dtq
    tu, iu = np.unique(t, return_index=True); cs = CubicSpline(tu, a[iu, 1]); x = cs(tg)
    def amp(fr): return abs(2 * np.mean(x * np.exp(-2j * np.pi * fr * (tg - tset))))
    return dict(tone_dBm_load=float(10 * np.log10(amp(f1) ** 2 / 100 * 1e3)), IM3_dBc=float(20 * np.log10(max(amp(2 * f1 - f2), 1e-15) / amp(f1))),
                IM3b_dBc=float(20 * np.log10(max(amp(2 * f2 - f1), 1e-15) / amp(f2))), f=f1)
