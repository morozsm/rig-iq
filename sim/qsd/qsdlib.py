"""Shared code for the Tayloe/QSD breadboard study.

Two independent engines:
  * ngspice transient (netlist builder + lock-in demodulation)  -> "spice"
  * exact periodically-time-varying (LPTV) small-signal solver in numpy  -> "lptv"
    (ideal switches with Ron, exact matrix exponentials; used for sweeps and
    Monte Carlo, cross-checked against ngspice).
"""
import os, subprocess, tempfile, json
import numpy as np
from scipy.linalg import expm

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "_work")
os.makedirs(WORK, exist_ok=True)

# ------------------------------------------------------------------ helpers
def vp_from_dbm(p_dbm, r=50.0):
    """Peak open-circuit EMF of a source with series r giving available power p_dbm."""
    p = 1e-3 * 10 ** (p_dbm / 10)
    return np.sqrt(8 * r * p)

def dbm_from_vp(vp, r=50.0):
    return 10 * np.log10(vp ** 2 / (8 * r) / 1e-3)

def dbv(vrms):
    return 20 * np.log10(vrms)

def dbu(vrms):
    return 20 * np.log10(vrms / 0.7746)

# ------------------------------------------------------------------ op-amp macromodel
MCP6022_MACRO = """
* Behavioral macromodel of MCP6022 (Microchip SPICE model could not be downloaded).
* GBW 10 MHz, A0 100 dB, SR 7 V/us, rail-to-rail in/out (output within 25 mV of rails),
* Cin 6 pF per input.  Output current limit (~20 mA) NOT modelled (loads here are < 1 mA).
.subckt mcp6022 inp inn out vcc vss
.param gbw=10meg cp=10p a0=1e5 sr=7meg
.param gm={2*3.14159265*gbw*cp} imax={sr*cp} rp={a0/(2*3.14159265*gbw*cp)}
Cip inp 0 6p
Cin inn 0 6p
Bg 0 n1 I={imax*tanh(gm*(v(inp)-v(inn))/imax)}
R1 n1 0 {rp}
C1 n1 0 {cp}
* soft clamp of internal node (prevents wind-up)
Bcl n1 0 I={0.2*(max(v(n1)-v(vcc)-0.3,0)+min(v(n1)-v(vss)+0.3,0))}
Bo nb 0 V={min(max(v(n1),v(vss)+0.025),v(vcc)-0.025)}
Ro nb out 20
.ends
"""

# ------------------------------------------------------------------ netlist builder
def build_netlist(tones, F=7.1e6, C=15e-9, tstop=300e-6, tmax=5e-9, ron=5.0, roff=1e8,
                  cpin=5e-12, ca=10e-12, lo_err_deg=0.0, rtol=1e-4,
                  filt=None, out_prefix="out", rs=50.0, c1=0.1e-6,
                  caps=None, res=None, ic=True, save=("outi", "outq")):
    """tones: list of (freq, vpeak_open_circuit, phase_rad).  Returns netlist text.
    caps: optional 4-list of sampling caps for [B1,B2,B3,B4].
    res: dict overriding resistor values: r2,rg1,r3,rf1,r4,rg2,r1,rf2 (ohm).
    filt: None or dict(kind='lpf5', L=[L2,L4], C=[C1,C3,C5]) inserted between Rs and C1.
    Outputs written (wrdata): v(outi) v(outq) v(a) v(m) i(Vc1sense)  -- see out file."""
    T = 1.0 / F
    e = lo_err_deg / 360.0 * T
    caps = caps or [C] * 4
    r = dict(r2=10e3, rg1=100e3, r3=10e3, rf1=100e3, r4=10e3, rg2=100e3, r1=10e3, rf2=100e3)
    if res: r.update(res)
    tone_expr = " + ".join(
        f"{a:.9g}*sin(2*pi*{f:.9g}*time+{ph:.9g})" for f, a, ph in tones) or "0"
    s = []
    s.append("* QSD breadboard (Tayloe detector) - generated")
    s.append(MCP6022_MACRO)
    s.append(".model swm sw(vt=1.98 vh=0.17 ron=%g roff=%g)" % (ron, roff))
    s.append("Vdd vcc 0 5")
    s.append("Rd1 vcc vref 10k\nRd2 vref 0 10k\nCd vref 0 10u")
    # source
    s.append(f"Bs vs 0 V={tone_expr}")
    s.append(f"Rs vs m0 {rs}")
    if filt:
        L2, L4 = filt["L"]; Cc1, Cc3, Cc5 = filt["C"]
        s.append(f"Cf1 m0 0 {Cc1}\nLf2 m0 m1 {L2}\nCf3 m1 0 {Cc3}\nLf4 m1 m2 {L4}\nCf5 m2 0 {Cc5}")
        s.append("Vsense m2 m 0")
    else:
        s.append("Vsense m0 m 0")
    s.append(f"C1 m a {c1}")
    s.append("Rb a vref 10k")
    s.append(f"Ca a 0 {ca}")
    # LO
    half = T / 2 - 2e-9
    s.append(f"Vs0 s0 0 PULSE(0 3.3 0 2n 2n {half:.6g} {T:.9g})")
    s.append(f"Vs1 s1 0 PULSE(0 3.3 {T/4+e:.9g} 2n 2n {half:.6g} {T:.9g})")
    # decode  (S1,S0): 01->1B2, 11->1B4, 10->1B3, 00->1B1
    s.append("Bc2 c2 0 V=3.3*(1-v(s1)/3.3)*(v(s0)/3.3)")
    s.append("Bc4 c4 0 V=3.3*(v(s1)/3.3)*(v(s0)/3.3)")
    s.append("Bc3 c3 0 V=3.3*(v(s1)/3.3)*(1-v(s0)/3.3)")
    s.append("Bc1 c1 0 V=3.3*(1-v(s1)/3.3)*(1-v(s0)/3.3)")
    for k in (1, 2, 3, 4):
        s.append(f"Sw{k} a b{k} c{k} 0 swm")
        s.append(f"Cb{k} b{k} 0 {caps[k-1]:.6g}")
        s.append(f"Cp{k} b{k} 0 {cpin}")
    # amps
    s.append(f"Rp1 b2 p1 {r['r2']}\nRg1 p1 vref {r['rg1']}\nRn1 b3 n1 {r['r3']}\nRf1 outi n1 {r['rf1']}")
    s.append("Xu1 p1 n1 outi vcc 0 mcp6022")
    s.append(f"Rp2 b4 p2 {r['r4']}\nRg2 p2 vref {r['rg2']}\nRn2 b1 n2 {r['r1']}\nRf2 outq n2 {r['rf2']}")
    s.append("Xu2 p2 n2 outq vcc 0 mcp6022")
    s.append("Coi outi li 10u\nRli li 0 60k\nCoq outq lq 10u\nRlq lq 0 60k")
    # initial conditions (start from quiescent DC)
    if ic:
        nodes = {"vcc": 5, "vref": 2.5, "a": 2.5, "b1": 2.5, "b2": 2.5, "b3": 2.5, "b4": 2.5,
                 "p1": 2.5, "n1": 2.5, "p2": 2.5, "n2": 2.5, "outi": 2.5, "outq": 2.5,
                 "li": 0, "lq": 0, "m": 0, "xu1.n1": 2.5, "xu1.nb": 2.5, "xu2.n1": 2.5, "xu2.nb": 2.5}
        s.append(".ic " + " ".join(f"v({k})={v}" for k, v in nodes.items()
                                   if "." not in k))
        s.append(".ic v(xu1.n1)=2.5 v(xu1.nb)=2.5 v(xu2.n1)=2.5 v(xu2.nb)=2.5")
    s.append(f".options reltol={rtol} abstol=1e-12 vntol=1e-9 method=trap")
    s.append(f".tran {tmax:.4g} {tstop:.9g} 0 {tmax:.4g} uic")
    s.append(".control")
    s.append("set filetype=ascii")
    s.append("run")
    expr = {"outi": "v(outi)", "outq": "v(outq)", "a": "v(a)", "m": "v(m)", "b1": "v(b1)",
            "b2": "v(b2)", "b3": "v(b3)", "b4": "v(b4)", "isense": "i(Vsense)", "vref": "v(vref)"}
    lst = " ".join(expr[k] for k in save)
    s.append(f"linearize {lst}")
    s.append(f"wrdata {out_prefix}.dat {lst}")
    s.append("quit")
    s.append(".endc")
    s.append(".end")
    return "\n".join(s)


def run_spice(name, **kw):
    """Run netlist, return dict of numpy arrays (time + signals)."""
    out_prefix = os.path.join(WORK, name)
    kw["out_prefix"] = out_prefix
    txt = build_netlist(**kw)
    cir = out_prefix + ".cir"
    with open(cir, "w") as f:
        f.write(txt)
    r = subprocess.run(["ngspice", "-b", cir], capture_output=True, text=True, timeout=3000)
    dat = out_prefix + ".dat"
    if not os.path.exists(dat):
        raise RuntimeError("ngspice failed:\n" + r.stdout[-3000:] + r.stderr[-1000:])
    d = np.loadtxt(dat)
    names = list(kw.get("save", ("outi", "outq")))
    res = {"t": d[:, 0]}
    for k, n in enumerate(names):
        res[n] = d[:, 1 + 2 * k]
    return res


def lockin(t, x, f, t0, t1):
    """Complex amplitude (peak) of component at f over [t0,t1] (rectangular window)."""
    m = (t >= t0) & (t < t1)
    tt, xx = t[m], x[m]
    return 2 * np.mean(xx * np.exp(-2j * np.pi * f * tt))


# ------------------------------------------------------------------ LPTV exact solver
def lptv_setup(F=7.1e6, C=15e-9, ron=5.0, rs=50.0, c1=0.1e-6, ca=10e-12, rb=10e3,
               caps=None, res=None, lo_err_deg=0.0, rd=5e3):
    """Small-signal model.  States: [vc1, vA, v1, v2, v3, v4] (deviation from DC bias).
    Returns dict with per-phase (A,b), phase durations, order of caps."""
    caps = np.array(caps if caps is not None else [C] * 4, float)  # B1..B4
    ron_k = np.broadcast_to(np.asarray(ron, float), (4,))   # per-cap switch Ron (B1..B4)
    r = dict(r2=10e3, rg1=100e3, r3=10e3, rf1=100e3, r4=10e3, rg2=100e3, r1=10e3, rf2=100e3)
    if res: r.update(res)
    T = 1 / F
    e = lo_err_deg / 360 * T
    bounds = np.array([0, T / 4 + e, T / 2, 3 * T / 4 + e, T])
    order = [2, 4, 3, 1]          # slot -> cap number
    n = 6
    base = np.zeros((n, n))
    # coupling cap: C1 dvc1/dt = i ; i = (vs - vc1 - vA)/rs
    base[0, 0] = -1 / (rs * c1); base[0, 1] = -1 / (rs * c1)
    bvec = np.zeros(n); bvec[0] = 1 / (rs * c1)
    # node A:  Ca dvA/dt = i - vA/rb - (vA - vk)/ron
    base[1, 0] = -1 / (rs * ca); base[1, 1] = -1 / (rs * ca) - 1 / (rb * ca)
    bvec[1] = 1 / (rs * ca)
    # cap loads (op-amp virtual-short topology)
    kp1 = r["rg1"] / (r["r2"] + r["rg1"])        # vp1 = kp1*v2
    kp2 = r["rg2"] / (r["r4"] + r["rg2"])        # vp2 = kp2*v4
    L = np.zeros((4, 4))                          # i_load_k = sum L[k,j] v_j   (k,j index cap-1)
    L[1, 1] = 1 / (r["r2"] + r["rg1"])            # B2 -> 110k to gnd
    L[2, 2] = 1 / r["r3"]; L[2, 1] = -kp1 / r["r3"]   # B3 -> 10k to vp1
    L[3, 3] = 1 / (r["r4"] + r["rg2"])
    L[0, 0] = 1 / r["r1"]; L[0, 3] = -kp2 / r["r1"]
    phases = []
    for slot, k in enumerate(order):
        A = base.copy()
        A[1, 1] += -1 / (ron_k[k - 1] * ca)
        A[1, 2 + k - 1] += 1 / (ron_k[k - 1] * ca)
        for j in range(4):
            A[2 + j, 2 + j] += 0
            for jj in range(4):
                A[2 + j, 2 + jj] += -L[j, jj] / caps[j]
        A[2 + k - 1, 1] += 1 / (ron_k[k - 1] * caps[k - 1])
        A[2 + k - 1, 2 + k - 1] += -1 / (ron_k[k - 1] * caps[k - 1])
        phases.append((A, bvec.copy()))
    return dict(phases=phases, bounds=bounds, T=T, F=F, r=r, kp1=kp1, kp2=kp2,
                caps=caps, ron=ron, rs=rs, c1=c1, order=order)


def _phase_maps(S, w):
    """For tone exp(j w t): per-phase exact propagation. Returns M (6x6), c (6,) with
    x(T) = M x(0) + c  (input phasor referenced to t=0)."""
    n = 6
    M = np.eye(n, dtype=complex); c = np.zeros(n, dtype=complex)
    I = np.eye(n)
    for slot, (A, b) in enumerate(S["phases"]):
        t0, t1 = S["bounds"][slot], S["bounds"][slot + 1]
        h = t1 - t0
        E = expm(A * h)
        P = np.linalg.solve(1j * w * I - A, b)        # xp(t)=P e^{jwt}
        xp0 = P * np.exp(1j * w * t0); xp1 = P * np.exp(1j * w * t1)
        # x1 = E x0 + (xp1 - E xp0)
        M = E @ M
        c = E @ c + (xp1 - E @ xp0)
    return M, c


def _integral(S, w, X, beta):
    """(1/T) * integral_0^T x(t) exp(-j beta t) dt for the steady-state first period
    (x(0)=X), closed form per phase."""
    n = 6; I = np.eye(n)
    x0 = X.astype(complex).copy()
    acc = np.zeros(n, dtype=complex)
    for slot, (A, b) in enumerate(S["phases"]):
        t0, t1 = S["bounds"][slot], S["bounds"][slot + 1]
        h = t1 - t0
        P = np.linalg.solve(1j * w * I - A, b)
        d = w - beta
        if abs(d) * h < 1e-9:
            ip = P * h
        else:
            ip = P * (np.exp(1j * d * t1) - np.exp(1j * d * t0)) / (1j * d)
        y = x0 - P * np.exp(1j * w * t0)
        E = expm(A * h)
        Ab = A - 1j * beta * I
        ih = np.exp(-1j * beta * t0) * np.linalg.solve(Ab, (E * np.exp(-1j * beta * h) - I) @ y)
        acc += ip + ih
        x0 = P * np.exp(1j * w * t1) + E @ y
    return acc / S["T"]


def lptv_tone(S, f):
    """Steady-state response to input exp(j 2 pi f t) (1 V open-circuit EMF phasor).
    Baseband (continuous-time, time-averaged hold waveform) complex gains at
    fbb = f - n*F (n = nearest harmonic).  out_i/out_q: amplifier AC outputs (V per V EMF)."""
    w = 2 * np.pi * f
    M, c = _phase_maps(S, w)
    z = np.exp(1j * w * S["T"])
    X = np.linalg.solve(z * np.eye(6) - M, c)
    n = round(f / S["F"])
    beta = w - n * 2 * np.pi * S["F"]
    B = _integral(S, w, X, beta)
    v = B[2:6]
    r = S["r"]
    out_i = S["kp1"] * v[1] * (1 + r["rf1"] / r["r3"]) - (r["rf1"] / r["r3"]) * v[2]
    out_q = S["kp2"] * v[3] * (1 + r["rf2"] / r["r1"]) - (r["rf2"] / r["r1"]) * v[0]
    return dict(X=X, B=B, out_i=out_i, out_q=out_q, fbb=beta / 2 / np.pi)


def lptv_zin(S, f):
    """Impedance looking into the port after the 50-ohm source resistor (at the node
    before C1), at the tone frequency itself (fundamental component of the current)."""
    w = 2 * np.pi * f
    M, c = _phase_maps(S, w)
    z = np.exp(1j * w * S["T"])
    X = np.linalg.solve(z * np.eye(6) - M, c)
    B = _integral(S, w, X, w)
    iw = (1 - B[0] - B[1]) / S["rs"]
    return (1 - S["rs"] * iw) / iw


def baseband_components(S, f):
    """Positive/negative-frequency complex amplitudes of z = I + jQ for a cos tone of
    1 V EMF: z has +fbb part 0.5(Xi + jXq) and -fbb part 0.5 conj(Xi - jXq)."""
    r = lptv_tone(S, f)
    xi, xq = r["out_i"], r["out_q"]
    return dict(xi=xi, xq=xq, plus=0.5 * (xi + 1j * xq),
                minus=0.5 * np.conj(xi - 1j * xq), fbb=r["fbb"])
