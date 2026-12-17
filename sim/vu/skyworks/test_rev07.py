"""Regression tests for the two rev07 calculation errors. Requires ngspice."""
from pathlib import Path
import unittest

import numpy as np

from clamp import large
from models import WORK, run_ngspice
from reference import reference
from s8_rev07 import CASES, VF, burst, trip
from s9_banks import sharing


class Rev07(unittest.TestCase):
    def test_loaded_pin(self):
        for high, other in ((True, True), (False, True), (True, False), (False, False)):
            net = f"""* Independent schematic operating point
Vcc rail 0 3.3
Vhf h 0 {3.3*high}
Vvu u 0 {3.3*other}
R701 rail tp 49.9k
R702 tp 0 1k
C701 tp 0 100n
R703 tp hf 1k
R704 tp vu 1k
R705 h hf 1meg
R706 u vu 1meg
.control
op
wrdata {WORK}/pin.txt v(tp) v(hf)
quit
.endc
.end"""
            run_ngspice(net, "pin")
            tp, pin, _ = reference(high=high, other_high=other)
            np.testing.assert_allclose(np.loadtxt(Path(WORK)/"pin.txt")[[1, 3]], [tp, pin])
        self.assertAlmostEqual(reference()[1], 0.0743831, places=6)
        self.assertAlmostEqual(reference(high=False)[1], 0.0678640, places=6)

    def test_per_pair(self):
        # Independent current and power integration, including source KCL.
        expected = sharing("BAT15", "BAT15", 1.8)
        result = large("BAT15", "BAT15", 1.8e6, 29, n=2)
        for key, name in (("Ipk_diode", "Ipk_mA"), ("Iavg_diode", "Ipos_mA"),
                          ("Pdiss_pair_W", "pair_mW")):
            self.assertAlmostEqual(result[key]*1000, expected["pairs"][0][name], delta=.1)
        self.assertAlmostEqual(result["Pdiss_bank_W"]*1000, expected["bank_mW"], delta=.1)

    def test_trip_and_mismatch(self):
        self.assertAlmostEqual(trip(*CASES["stock"], 14, 2200, 510), .611, delta=.003)
        for model in VF:
            p = trip(*CASES[model], 14, 2200, 1200)
            self.assertTrue(.45 < p < 1.)
        weak = "hi_rect_lo_clamp"
        self.assertIsNone(trip(*CASES[weak], 14, 2200, 1200))
        self.assertLess(burst((weak, 14, 100, 1200))["final_max_mV"], 60)
        self.assertLess(burst((weak, 14, 100, 887, True, 100000))["first_us"], .1)


if __name__ == "__main__":
    unittest.main()
