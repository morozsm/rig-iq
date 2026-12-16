#!/usr/bin/env python3
"""Six-branch input LPF bank of the Lite daughterboard: values and rejection check.

7th-order Chebyshev 0.1 dB, 50 ohm, shunt C at both ends. Two dual 4:1 FET muxes
(U1, U1B) in parallel, so each filter end sees the on-mux (26 pF lumped, 6 ohm Ron)
plus the A port of the other, disabled mux (20.5 pF, DS Cio(OFF)).
Nodal ABCD analysis, standard library only.  Run: python3 sim/qsd/lpf_bank.py
"""
import math
import random

Z0 = 50.0
RON = 6.0
C_ON = 26e-12    # on-mux capacitance at the branch end (spec 4.3)
C_OFF = 20.5e-12  # A port of the disabled mux (SCDS039K)
G = [1.1812, 1.4228, 2.0967, 1.5734, 2.0967, 1.4228, 1.1812]
E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
       3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]

# name, f_c (Hz), pass band (Hz), inductor Q
BRANCHES = [
    ("LPF0 160 m", 2.3e6, (1.8e6, 2.0e6), 40),
    ("LPF1 80 m", 4.5e6, (3.5e6, 4.0e6), 40),
    ("LPF2 60-30 m", 10.7e6, (5.35e6, 10.15e6), 50),
    ("LPF4 20-15 m", 22.5e6, (14.0e6, 21.45e6), 60),
    ("LPF3 12-10 m", 32e6, (24.89e6, 29.7e6), 60),
    ("LPF6 6 m", 60e6, (50e6, 54e6), 60),
]


def e24(x):
    d = 10 ** math.floor(math.log10(x))
    return min((m * d * k for m in E24 for k in (1, 10)), key=lambda v: abs(math.log(v / x)))


def ideal(fc):
    w = 2 * math.pi * fc
    return [g / (w * Z0) if i % 2 == 0 else g * Z0 / w for i, g in enumerate(G)]


def fitted(fc):
    v = ideal(fc)
    for i in (0, 6):  # absorb the mux capacitance into the end capacitors
        v[i] = max(v[i] - C_ON - C_OFF, 1e-12)
    return [e24(x) for x in v]


# Branch values as built: (C1, L2, C3, L4, C5, L6, C7), trap C across L4.  Inductors are values JLC stocks as
# +-5 % wire-wound (docs/bom-resolve-2026-12.md); LPF2 has the trap (sim/lite/lpf2_trap.py).
OVERRIDE = {
    "LPF0 160 m": ([1.6e-9, 4.7e-6, 3.3e-9, 4.7e-6, 3.3e-9, 4.7e-6, 1.6e-9], 0.0),
    "LPF1 80 m": ([820e-12, 2.2e-6, 1.8e-9, 2.2e-6, 1.8e-9, 2.2e-6, 820e-12], 0.0),
    "LPF2 60-30 m": ([270e-12, 1.2e-6, 470e-12, 1.0e-6, 470e-12, 1.2e-6, 270e-12], 100e-12),
}
# the values before 2026-12-16 (5.1 / 2.4 / 1.1 uH had no JLC part); run with --before
BEFORE_OVERRIDE = {
    "LPF0 160 m": ([1.6e-9, 5.1e-6, 3e-9, 5.6e-6, 3e-9, 5.1e-6, 1.6e-9], 0.0),
    "LPF1 80 m": ([820e-12, 2.4e-6, 1.5e-9, 2.7e-6, 1.5e-9, 2.4e-6, 820e-12], 0.0),
    "LPF2 60-30 m": ([270e-12, 1.2e-6, 470e-12, 1.1e-6, 470e-12, 1.2e-6, 270e-12], 75e-12),
}


def gain_db(f, v, q, ct=0.0):
    """Insertion gain relative to a matched 50 ohm source/load pair."""
    return gain_rl(f, v, q, ct)[0]


def gain_rl(f, v, q, ct=0.0):
    """(insertion gain in dB relative to a matched 50 ohm pair, return loss in dB at the input)"""
    w = 2 * math.pi * f
    a, b, c, d = 1, 0, 0, 1

    def series(z):
        nonlocal a, b, c, d
        b, d = a * z + b, c * z + d

    def shunt(y):
        nonlocal a, b, c, d
        a, c = a + b * y, c + d * y

    shunt(1j * w * C_OFF)
    series(RON)
    shunt(1j * w * C_ON)
    for i, x in enumerate(v):
        if i % 2 == 0:
            shunt(1j * w * x)
        elif i == 3 and ct:
            series(1 / (1 / (1j * w * x + w * x / q) + 1j * w * ct))
        else:
            series(1j * w * x + w * x / q)
    shunt(1j * w * C_ON)
    series(RON)
    shunt(1j * w * C_OFF)
    s11 = (a + b / Z0 - c * Z0 - d) / (a + b / Z0 + c * Z0 + d)
    return 20 * math.log10(abs(2 / (a + b / Z0 + c * Z0 + d))), -20 * math.log10(max(abs(s11), 1e-9))


def grid(lo, hi, n=41):
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)]


def evaluate(v, band, q, ct=0.0):
    il = -min(gain_db(f, v, q, ct) for f in grid(*band))
    rej3 = -max(gain_db(3 * f, v, q, ct) for f in grid(*band))
    rl = min(gain_rl(f, v, q, ct)[1] for f in grid(*band))
    return il, rej3, rl


def fmt(x):
    for s, m in (("uH", 1e-6), ("nH", 1e-9), ("nF", 1e-9), ("pF", 1e-12)):
        if x >= m * 0.999 and (s.endswith("H") or s.endswith("F")):
            return f"{x / m:.3g} {s}"
    return f"{x:g}"


def main(before=False):
    random.seed(1)
    table = BEFORE_OVERRIDE if before else OVERRIDE
    print("values before 2026-12-16 (no JLC inductors)" if before else "values as built (JLC-stocked inductors)")
    for name, fc, band, q in BRANCHES:
        v, ct = table.get(name, OVERRIDE.get(name, (fitted(fc), 0.0)))
        il, rej, rl = evaluate(v, band, q, ct)
        mc_il, mc_rej, mc_rl = 0.0, 999.0, 999.0
        for _ in range(300):
            t = [x * (1 + random.uniform(-1, 1) * (0.02 if i % 2 == 0 else 0.05))
                 for i, x in enumerate(v)]
            a, b, c = evaluate(t, band, q, ct * (1 + random.uniform(-0.02, 0.02)))
            mc_il, mc_rej, mc_rl = max(mc_il, a), min(mc_rej, b), min(mc_rl, c)
        vals = []
        for i, x in enumerate(v):
            if i % 2 == 0:
                vals.append(f"{x * 1e12:.0f} pF" if x < 1e-9 else f"{x * 1e9:.3g} nF")
            else:
                vals.append(f"{x * 1e9:.0f} nH" if x < 1e-6 else f"{x * 1e6:.3g} uH")
        trap = f", trap {ct * 1e12:.0f} pF across L4" if ct else ""
        print(f"{name:14s} fc {fc / 1e6:5.1f} MHz  {', '.join(vals)}{trap}")
        print(f"{'':14s} IL max {il:.2f} dB, min rejection at 3f {rej:.1f} dB, min return loss {rl:.1f} dB; "
              f"MC worst IL {mc_il:.2f} dB, worst 3f {mc_rej:.1f} dB, worst RL {mc_rl:.1f} dB")


if __name__ == "__main__":
    import sys
    main("--before" in sys.argv)
