"""Trip at the loaded comparator input using RF cycle-mean current balance."""
import json
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import brentq
from det import mean_i, tap_vpk
from reference import TRIP, reference
from s2_detector import CFG, FREQ, CHF, RL


def trip(d1, clamp, mhz, rs, shunt, pin=TRIP, temp=27., tag="trip", npts=80, stacked=False, load=RL):
    """Solve Irect(pin) = pin/load. Never clip to the power grid endpoints."""
    coupling = FREQ.get(mhz, CHF)

    def error(watts):
        current, = mean_i(mhz*1e6, tap_vpk(watts, coupling), rs, d1, clamp, [pin],
                          r2=shunt, tag=tag, temp=temp, npts=npts, stacked=stacked)
        return current - pin/load

    upper = 2.
    while error(upper) < 0:
        if upper >= 128:
            return None
        upper *= 2
    return brentq(error, 0.001, upper, xtol=0.00005)


def sweep(args):
    name, rs, r2 = args
    cfg = CFG[name]
    if r2:
        return "HF", f"{name}|R2={r2}", trip(*cfg, 14, rs, r2)
    return "VU", f"{name}|Rser={rs}", {f: trip(*cfg, f, rs, None) for f in FREQ}


if __name__ == "__main__":
    result = dict(VREF_mV=reference()[0]*1e3, trip_pin_mV=TRIP*1e3, VU={}, HF={})
    jobs = [(name, rs, r2) for name in CFG if name.split()[0] in ("B0", "S3", "S4", "S1", "S2", "I1")
            for rs, r2 in [(2200, None), (2400, None), (2700, None),
                           (2200, 510), (2200, 470), (2200, 430)]]
    with ProcessPoolExecutor(4) as pool:
        for band, label, result_w in pool.map(sweep, jobs):
            result[band][label] = result_w
    with open("data/s2e_vref.json", "w") as out:
        json.dump(result, out, indent=1)
