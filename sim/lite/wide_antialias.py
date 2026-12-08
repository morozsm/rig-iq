#!/usr/bin/env python3
"""Lite-Wide anti-alias filter for fs = 1.92 MS/s (AD7380): values and checks.

One leg (four identical legs on the board):

  QSD (228 ohm, 560 pF) - Cc - stage 1: MFB, G = -R3/R1, Q = 0.518  (U3/U4)
                             - stage 2: Sallen-Key G = 1, Q = 0.707  (U17/U19)
                             - stage 3: Sallen-Key G = 1, Q = 1.932  (U18/U20)
                             - 33 ohm, 68 pF + 330 pF differential - AD7380

Stages 1-3 together are a 6th-order Butterworth, fc = 600 kHz.  The op amp is
OPA2365: GBW 50 MHz, open-loop output 30 ohm, A0 120 dB (datasheet typ.);
input capacitance 2 pF common mode + 6 pF differential.

Standard library only (own complex nodal solver).  `ngspice` is used as a
cross-check if it is on the PATH.

    python3 sim/lite/wide_antialias.py            # report with the chosen values
    python3 sim/lite/wide_antialias.py --search   # redo the E24 / E96 search
"""
import cmath
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FS = 1.92e6
FC = 600e3
SPAN = 500e3
GBW, A0, RO = 50e6, 1e6, 30.0
CIN_CM, CIN_D = 2e-12, 6e-12
RS_QSD, C_S, CC = 228.0, 560e-12, 2.2e-6
R_ADC, C_ADC, C_ADC_D = 33.0, 68e-12, 330e-12
Q = (0.5176, 0.7071, 1.9319)  # 6th-order Butterworth, low Q first

# values fitted on the board (result of --search)
CHOSEN = {
    "s1": dict(R1=2200.0, R2=1000.0, R3=8870.0, C1=200e-12, C2=36e-12),
    "s2": dict(R=1050.0, C1=360e-12, C2=180e-12),
    "s3": dict(R=909.0, C1=1100e-12, C2=75e-12),
}


# ------------------------------------------------------------- nodal solver
def solve(a, b):
    n = len(b)
    m = [row + [v] for row, v in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            if f:
                for c in range(i, n + 1):
                    m[r][c] -= f * m[i][c]
    x = [0j] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][c] * x[c] for c in range(i + 1, n))) / m[i][i]
    return x


def circuit(f, elements, opamps, sources, test=None):
    """elements: (kind, n1, n2, value); opamps: (plus, minus, out); node '0' = ground.

    sources: {node: voltage} ideal sources.  test: index of the op amp whose
    controlled source is replaced by 1 V (loop gain measurement).
    """
    w = 2 * math.pi * f
    aol = A0 / (1 + 1j * f / (GBW / A0))
    names = []
    for _, n1, n2, _ in elements:
        names += [n1, n2]
    for p, m, o in opamps:
        names += [p, m, o]
    nodes = [n for n in dict.fromkeys(names) if n != "0" and n not in sources]
    idx = {n: i for i, n in enumerate(nodes)}
    a = [[0j] * len(nodes) for _ in nodes]
    b = [0j] * len(nodes)

    def add(row, node, y):
        if node in idx:
            a[idx[row]][idx[node]] += y
        elif node != "0":
            b[idx[row]] -= y * sources[node]

    def admittance(n1, n2, y):
        for p, q in ((n1, n2), (n2, n1)):
            if p in idx:
                add(p, p, y)
                add(p, q, -y)

    for kind, n1, n2, v in elements:
        admittance(n1, n2, 1 / v if kind == "R" else 1j * w * v)
    for k, (p, m, o) in enumerate(opamps):
        admittance(p, "0", 1j * w * CIN_CM)
        admittance(m, "0", 1j * w * CIN_CM)
        admittance(p, m, 1j * w * CIN_D)
        # output: Thevenin source A(v+ - v-) behind RO
        add(o, o, 1 / RO)
        if test is None:
            add(o, p, -aol / RO)
            add(o, m, aol / RO)
        elif k == test:
            b[idx[o]] += 1 / RO
        else:
            add(o, p, -aol / RO)
            add(o, m, aol / RO)
    v = dict(zip(nodes, solve(a, b)))
    v.update(sources)
    v["0"] = 0j
    return v, aol


def mfb(v, i, o):
    x, n = o + "x", o + "n"
    return ([("R", i, x, v["R1"]), ("C", x, "0", v["C1"]), ("R", x, o, v["R3"]),
             ("R", x, n, v["R2"]), ("C", n, o, v["C2"])], ("0", n, o))


def sk(v, i, o):
    x, p = o + "x", o + "p"
    return ([("R", i, x, v.get("Ra", v.get("R"))), ("R", x, p, v.get("Rb", v.get("R"))),
             ("C", x, o, v["C1"]), ("C", p, "0", v["C2"])], (p, o, o))


def leg(vals):
    el = [("R", "src", "p", RS_QSD), ("C", "p", "0", C_S), ("C", "p", "in", CC)]
    ops = []
    for fn, v, i, o in ((mfb, vals["s1"], "in", "o1"), (sk, vals["s2"], "o1", "o2"),
                        (sk, vals["s3"], "o2", "o3")):
        e, op = fn(v, i, o)
        el += e
        ops.append(op)
    el += [("R", "o3", "adc", R_ADC), ("C", "adc", "0", C_ADC), ("C", "adc", "0", 2 * C_ADC_D)]
    return el, ops


def response(f, vals):
    """(total from the QSD source EMF, active part node p -> o3)."""
    el, ops = leg(vals)
    v, _ = circuit(f, el, ops, {"src": 1})
    return v["adc"], v["o3"] / v["p"]


def db(x):
    return 20 * math.log10(abs(x))


def butter(f, order=6):
    return -10 * math.log10(1 + (f / FC) ** (2 * order))


# ------------------------------------------------------------- search
E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
       3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]


def e24_range(lo, hi):
    return [m * d for d in (1e-12, 1e-11, 1e-10, 1e-9) for m in E24 if lo <= m * d <= hi * 1.001]


def biquad_db(f, q):
    s = 1j * f / FC
    return -db(1 + s / q + s * s)


FIT_F = [50e3 * k for k in range(1, 21)]  # 50 kHz .. 1 MHz


def stage_error(fn, v, q, load):
    e, op = fn(v, "src", "o")
    ref = db(circuit(1e3, e + load, [op], {"src": 1})[0]["o"])
    err = 0.0
    for f in FIT_F:
        g = db(circuit(f, e + load, [op], {"src": 1})[0]["o"]) - ref
        weight = 1.0 if f <= FC * 1.01 else 0.3
        err = max(err, weight * abs(g - biquad_db(f, q)))
    return err


def search():
    base = CHOSEN["s1"]
    best = min((dict(base, C1=c1, C2=c2) for c1 in e24_range(100e-12, 360e-12)
                for c2 in e24_range(15e-12, 75e-12)),
               key=lambda v: stage_error(mfb, v, Q[0], [("R", "o", "0", 1000.0)]))
    print("stage 1:", best, f"err {stage_error(mfb, best, Q[0], [('R', 'o', '0', 1000.0)]):.3f} dB")
    for name, q, load, lo1, hi1, lo2, hi2 in (
            ("s2", Q[1], [("R", "o", "0", 2000.0)], 270e-12, 560e-12, 130e-12, 270e-12),
            ("s3", Q[2], [("R", "o", "m", R_ADC), ("C", "m", "0", C_ADC + 2 * C_ADC_D)],
             750e-12, 1500e-12, 47e-12, 91e-12)):
        cands = [dict(R=r, C1=c1, C2=c2) for r in (909.0, 953.0, 1000.0, 1050.0, 1100.0)
                 for c1 in e24_range(lo1, hi1) for c2 in e24_range(lo2, hi2)]
        best = min(cands, key=lambda v: stage_error(sk, v, q, load))
        print(name, best, f"err {stage_error(sk, best, q, load):.3f} dB")


# ------------------------------------------------------------- report
def loop_margin(k, vals):
    """Phase margin of op amp k in the full leg (loop gain from its own source)."""
    el, ops = leg(vals)
    prev = None
    f = 1e5
    while f < 5e8:
        v, aol = circuit(f, el, ops, {"src": 0}, test=k)
        p, m, _ = ops[k]
        t = -aol * (v[p] - v[m])
        if prev and prev[1] >= 1 > abs(t):
            return f, 180 + math.degrees(cmath.phase(t))
        prev = (f, abs(t))
        f *= 1.02
    return None, None


def monte_carlo(vals, n=200):
    """I/Q mismatch between two legs: R 0.1 %, C 1 % (uniform).  Image rejection."""
    random.seed(1)

    def spread(v):
        out = {}
        for k, x in v.items():
            if k == "R":
                out["Ra"] = x * (1 + random.uniform(-0.001, 0.001))
                out["Rb"] = x * (1 + random.uniform(-0.001, 0.001))
            else:
                tol = 0.001 if k.startswith("R") else 0.01
                out[k] = x * (1 + random.uniform(-tol, tol))
        return out

    res = {f: [] for f in (100e3, 250e3, SPAN)}
    for _ in range(n):
        a = {k: spread(v) for k, v in vals.items()}
        b = {k: spread(v) for k, v in vals.items()}
        for f in res:
            r = response(f, a)[0] / response(f, b)[0]
            res[f].append(20 * math.log10(max(abs((1 - r) / (1 + r)), 1e-9)))
    return {f: (sorted(x)[len(x) // 2], max(x)) for f, x in res.items()}


def spice_check(vals):
    if not shutil.which("ngspice"):
        return None
    el, ops = leg(vals)
    lines = ["Lite-Wide anti-alias, one leg (generated by wide_antialias.py)", "Vs src 0 AC 1"]
    for i, (kind, n1, n2, v) in enumerate(el):
        lines.append(f"{kind}{i} {n1} {n2} {v:.6g}")
    for k, (p, m, o) in enumerate(ops):
        lines += [f"X{k} {p} {m} {o} opa"]
    pole = GBW / A0
    lines += [".subckt opa p m o", f"Ccp p 0 {CIN_CM}", f"Ccm m 0 {CIN_CM}", f"Cd p m {CIN_D}",
              f"Ga 0 x p m {A0 / 1e6:.6g}", "Rx x 0 1meg", f"Cx x 0 {1 / (2 * math.pi * pole * 1e6):.6g}",
              "Eo y 0 x 0 1", f"Ro y o {RO}", ".ends"]
    out = Path(__file__).with_name("wide_antialias.cir")
    freqs = (1e4, 500e3, 600e3, 1.42e6)
    lines += [".control"] + [f"ac lin 1 {f:g} {f:g}\nprint vdb(adc)" for f in freqs] + [".endc", ".end"]
    out.write_text("\n".join(lines) + "\n")
    with tempfile.TemporaryDirectory() as d:
        log = subprocess.run(["ngspice", "-b", str(out)], capture_output=True, text=True, cwd=d).stdout
    got = [float(x.split("=")[1]) for x in log.splitlines() if x.startswith("vdb(adc)")]
    if len(got) != len(freqs):
        return None
    return max(abs(g - db(response(f, vals)[0])) for f, g in zip(freqs, got))


def report(vals):
    for k, v in vals.items():
        print(k, {a: (f"{b * 1e12:g} pF" if a.startswith("C") else f"{b:g}") for a, b in v.items()})
    ref_t = db(response(1e3, vals)[0])
    ref_a = db(response(1e3, vals)[1])
    el, ops = leg(vals)
    print(f"gain at 1 kHz: QSD EMF -> ADC pin {ref_t:.2f} dB per leg, stages 1-3 {ref_a:.2f} dB")
    print("\n  f [kHz]   stages 1-3   Butterworth 6   total incl. QSD pole + ADC RC")
    for f in (50e3, 107e3, 192e3, 300e3, 400e3, 500e3, 600e3, 700e3, 960e3, 1.42e6, 1.73e6, 1.92e6, 3e6, 10e6):
        t, a = response(f, vals)
        print(f"  {f / 1e3:7.0f}   {db(a) - ref_a:9.2f}    {butter(f):9.2f}       {db(t) - ref_t:9.2f}")
    lo, hi = 100e3, 2e6
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if db(response(mid, vals)[1]) - ref_a > -3.01 else (lo, mid)
    print(f"\n-3 dB of stages 1-3: {lo / 1e3:.0f} kHz")
    peak = max(db(response(1e3 * k, vals)[1]) - ref_a for k in range(1, 1000, 5))
    print(f"peaking of stages 1-3: {peak:.2f} dB")
    print("\nalias rejection (input at fs - f relative to the signal at f):")
    for f in (0.0, 100e3, 250e3, 384e3, SPAN):
        a = db(response(max(f, 1e3), vals)[0]) - db(response(FS - f, vals)[0])
        print(f"  folds to {f / 1e3:3.0f} kHz: {a:5.1f} dB")
    print("\nloop (crossover, phase margin) per op amp:")
    for k, name in enumerate(("stage 1", "stage 2", "stage 3")):
        f, pm = loop_margin(k, vals)
        print(f"  {name}: {f / 1e6:5.1f} MHz, {pm:.0f} deg")
    print("\nuncorrected image rejection from filter mismatch (R 0.1 %, C 1 %, median / worst of 200):")
    for f, (med, worst) in monte_carlo(vals).items():
        print(f"  {f / 1e3:3.0f} kHz: {med:.0f} / {worst:.0f} dB")
    d = spice_check(vals)
    print("\nngspice cross-check:", "not run" if d is None else f"max difference {d:.3f} dB")


if __name__ == "__main__":
    if "--search" in sys.argv:
        search()
    else:
        report(CHOSEN)
