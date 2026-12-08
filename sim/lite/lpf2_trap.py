#!/usr/bin/env python3
"""LPF2 (60-30 m): add a trap capacitor across the middle inductor L4.

The plain Chebyshev ladder gives 38 dB at 3 x 5.35 MHz.  A capacitor across L4
puts a transmission zero just above 16 MHz.  E24 search over C1=C7, L2=L6,
C3=C5, L4, Ct, using the model of sim/qsd/lpf_bank.py (same mux parasitics).

    python3 sim/lite/lpf2_trap.py
"""
import itertools
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qsd"))
import lpf_bank as B  # noqa: E402

BAND, Q = (5.35e6, 10.15e6), 50


def gain_db(f, v):
    c1, l2, c3, l4, ct = v
    w = 2 * math.pi * f
    m = [1, 0, 0, 1]

    def series(z):
        m[1], m[3] = m[0] * z + m[1], m[2] * z + m[3]

    def shunt(y):
        m[0], m[2] = m[0] + m[1] * y, m[2] + m[3] * y

    def ind(x):
        return 1j * w * x + w * x / Q

    shunt(1j * w * B.C_OFF)
    series(B.RON)
    shunt(1j * w * (B.C_ON + c1))
    series(ind(l2))
    shunt(1j * w * c3)
    series(1 / (1 / ind(l4) + 1j * w * ct) if ct else ind(l4))
    shunt(1j * w * c3)
    series(ind(l2))
    shunt(1j * w * (c1 + B.C_ON))
    series(B.RON)
    shunt(1j * w * B.C_OFF)
    a, b, c, d = m
    return 20 * math.log10(abs(2 / (a + b / B.Z0 + c * B.Z0 + d)))


def evaluate(v, n=13):
    il = -min(gain_db(f, v) for f in B.grid(*BAND, n))
    rej = -max(gain_db(3 * f, v) for f in B.grid(*BAND, n))
    return il, rej


def montecarlo(v, n=300):
    random.seed(1)
    il = 0.0
    rej = 999.0
    for _ in range(n):
        c1, l2, c3, l4, ct = v
        t = [c1 * (1 + random.uniform(-0.02, 0.02)), l2 * (1 + random.uniform(-0.05, 0.05)),
             c3 * (1 + random.uniform(-0.02, 0.02)), l4 * (1 + random.uniform(-0.05, 0.05)),
             ct * (1 + random.uniform(-0.02, 0.02))]
        a, b = evaluate(t, 25)
        il, rej = max(il, a), min(rej, b)
    return il, rej


def e24(lo, hi, unit):
    return [m * d * unit for d in (0.1, 1, 10, 100) for m in B.E24 if lo * 0.999 <= m * d <= hi * 1.001]


def main():
    plain = (300e-12, 1.1e-6, 620e-12, 1.2e-6, 0.0)
    print("plain ladder      IL %.2f dB, 3f %.1f dB" % evaluate(plain, 41))
    good = []
    for v in itertools.product(e24(240, 360, 1e-12), e24(0.91, 1.2, 1e-6), e24(470, 620, 1e-12),
                               e24(0.75, 1.2, 1e-6), e24(33, 75, 1e-12)):
        # cheap pre-filter on three frequencies, then the full grid
        if -gain_db(BAND[1], v) > 2.0 or -gain_db(3 * BAND[0], v) < 42:
            continue
        il, rej = evaluate(v)
        if il <= 2.0 and rej >= 42:
            good.append((min(rej, 48) - 8 * il, v))
    good.sort(reverse=True)
    best = max((v for _, v in good[:60]), key=lambda v: min(montecarlo(v, 100)[1], 46) - 8 * montecarlo(v, 100)[0])
    il, rej = evaluate(best, 41)
    mc_il, mc_rej = montecarlo(best)
    c1, l2, c3, l4, ct = best
    print(f"with trap         C1=C7 {c1 * 1e12:.0f} pF, L2=L6 {l2 * 1e6:.2f} uH, C3=C5 {c3 * 1e12:.0f} pF, "
          f"L4 {l4 * 1e6:.2f} uH || Ct {ct * 1e12:.0f} pF")
    print(f"                  IL {il:.2f} dB, 3f {rej:.1f} dB; Monte-Carlo worst IL {mc_il:.2f} dB, 3f {mc_rej:.1f} dB")
    print(f"                  trap at {1 / (2 * math.pi * math.sqrt(l4 * ct)) / 1e6:.1f} MHz; min rejection "
          f"30-300 MHz {-max(gain_db(f * 1e6, best) for f in range(30, 301)):.1f} dB")


if __name__ == "__main__":
    main()
