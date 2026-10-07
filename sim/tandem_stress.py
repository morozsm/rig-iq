"""Coupler port stress at 100 W for arbitrary load and PA source impedance.

The radio is modelled as a Thevenin source (Voc, Rs) scaled so it delivers
exactly 100 W into a matched 50 ohm load. Rs = 50 ohm is the textbook PA;
Rs = 5..250 ohm brackets real solid-state PAs without SWR fold-back.
Loads: matched, open, short and SWR 3 / SWR 10 circles (8 phases each).
Reports power in the FWD-port termination (R1..R4) and in the TAP port
(the SDR path, 50 ohm) at 14 MHz.

Run: python3 sim/tandem_stress.py   (needs ngspice)
"""
import cmath
import math
import subprocess
import tempfile

N, AL, F = 10, 420e-9, 14e6
P_RATED = 100.0


def run(rs, zl):
    voc = math.sqrt(2 * P_RATED * 50) * (rs + 50) / 50      # peak, 100 W into 50R
    w = 2 * math.pi * F
    if zl is None:
        load = "Rl j2 0 1e9"
    else:
        r, x = max(zl.real, 1e-3), zl.imag
        load = f"Rl j2 jx {r}\n"
        load += (f"Ll jx 0 {x / w}" if x > 0 else f"Cl jx 0 {-1 / (w * x)}") if abs(x) > 1e-6 \
            else "Vx jx 0 0"
    net = f"""* stress
Vs src 0 AC {voc}
Rs src j1 {rs}
L1p j1 j2 {AL}
L1s 0 a {AL * N * N}
K1 L1p L1s 0.995
L2p j1 0 {AL * N * N}
L2s a b {AL}
K2 L2p L2s 0.995
Ra a 0 50
Rb b 0 50
{load}
.control
ac lin 1 {F} {F}
print vm(a)
print vm(b)
print vm(j1)
.endc
.end
"""
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(net)
    out = subprocess.run(["ngspice", "-b", f.name], capture_output=True, text=True).stdout
    vals = {}
    for line in out.splitlines():
        p = line.split()
        if len(p) == 3 and p[0].startswith("vm(") and p[1] == "=":
            vals[p[0][3:-1]] = float(p[2])
    pa = vals["a"] ** 2 / 100
    pb = vals["b"] ** 2 / 100
    return pb, pa, vals["j1"]


def circle(swr):
    g = (swr - 1) / (swr + 1)
    return [50 * (1 + g * cmath.exp(1j * k * math.pi / 4)) / (1 - g * cmath.exp(1j * k * math.pi / 4))
            for k in range(8)]


cases = [("matched", [50 + 0j]), ("open", [None]), ("short", [1e-3 + 0j]),
         ("SWR 3", circle(3)), ("SWR 10", circle(10))]
print(f"{'Rs':>5} {'load':>8} {'FWD term W (max)':>17} {'TAP W (max)':>12} {'V RADIO pk (max)':>17}")
for rs in (50, 5, 15, 150, 250):
    for name, loads in cases:
        res = [run(rs, z) for z in loads]
        print(f"{rs:5} {name:>8} {max(r[0] for r in res):17.2f} {max(r[1] for r in res):12.2f} "
              f"{max(r[2] for r in res):17.0f}")
