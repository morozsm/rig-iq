"""ngspice cross-check of sim/qsd/lpf_bank.py for LPF0-LPF2, before and after the 2026-12-16 inductor change.

    python3 sim/lite/lpf_spice_check.py

One AC point per frequency (inductor series R = w L / Q at that frequency, as in the Python model).  Prints
the gain of both models at the band centre and at 3 x the band centre, and their difference.
"""
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "qsd"))
import lpf_bank as B  # noqa: E402

BANDS = {"LPF0 160 m": (1.9e6, 40), "LPF1 80 m": (3.75e6, 40), "LPF2 60-30 m": (7.7e6, 50)}


def spice_gain(v, q, ct, f):
    w = 2 * math.pi * f
    lines = ["* lpf check", "V1 in 0 AC 1", "RS in a 50",
             "Cof a 0 %g" % B.C_OFF, "Ron a b %g" % B.RON, "Con b 0 %g" % B.C_ON]
    node = "b"
    for i, x in enumerate(v):
        if i % 2 == 0:
            lines.append("C%d %s 0 %g" % (i, node, x))
        else:
            nxt = "n%d" % i
            r = w * x / q
            lines += ["L%d %s m%d %g" % (i, node, i, x), "R%d m%d %s %g" % (i, i, nxt, r)]
            if i == 3 and ct:
                lines.append("Ct %s %s %g" % (node, nxt, ct))
            node = nxt
    lines += ["Con2 %s 0 %g" % (node, B.C_ON), "Ron2 %s c %g" % (node, B.RON), "Cof2 c 0 %g" % B.C_OFF,
              "RL c 0 50", ".ac lin 1 %g %g" % (f, f), ".control", "run", "print vdb(c)", ".endc", ".end"]
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as t:
        t.write("\n".join(lines) + "\n")
    out = subprocess.run(["ngspice", "-b", t.name], capture_output=True, text=True).stdout
    os.unlink(t.name)
    for ln in out.splitlines():
        if ln.lower().startswith("vdb(c) ="):
            return float(ln.split("=")[1])
    raise RuntimeError(out[-400:])


for name, (fm, q) in BANDS.items():
    for tag, table in (("before", B.BEFORE_OVERRIDE), ("after", B.OVERRIDE)):
        v, ct = table[name]
        for f in (fm, 3 * fm):
            g_sp = spice_gain(v, q, ct, f) + 6.0206   # matched pair: -6.02 dB at zero loss
            g_py = B.gain_db(f, v, q, ct)
            print("%-13s %-6s f=%7.2f MHz  ngspice %7.2f dB  python %7.2f dB  diff %.3f" % (
                name, tag, f / 1e6, g_sp, g_py, g_sp - g_py))
