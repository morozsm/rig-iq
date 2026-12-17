"""As-built detector and BAT15 sensitivity study. SI internally, MHz in tables."""
import json
import math
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from scipy.optimize import brentq

from models import CHIP, PKG, run_ngspice
from reference import reference
from det import det_net, tap_vpk
from s2_detector import CHF, FREQ
from s2e_vref import trip

# Infineon BAT15-03W v1.0 Table 3 at 25 C. Paired endpoints are
# illustrative, not a distribution or guaranteed correlated limits.
VF = {"lo": (.16, .25), "typ": (.25, .35), "hi": (.32, .41)}


def fit(v1, v10):
    k = 1.05 * 8.617333262e-5 * 298.15

    def error(log_is):
        isat = math.exp(log_is)
        rs = (v1 - k*math.log1p(.001/isat))/.001
        return k*math.log1p(.01/isat) + .01*rs - v10

    isat = math.exp(brentq(error, -30, -3))
    return dict(IS=isat, RS=(v1-k*math.log1p(.001/isat))/.001,
                CJO=.23e-12, TNOM=25)


for label, volts in VF.items():
    CHIP[label] = dict(CHIP["BAT15"], **fit(*volts))
    PKG[label] = PKG["BAT15"]

SMS = ("SMS7630", "SMS7630-079")
CL = ("SMS7621", "SMS7621")
CASES = {"stock": (SMS, CL), "hybrid": (SMS, ("typ", "typ")),
         **{key: ((key, key), (key, key)) for key in (*VF, "BAT15")},
         "hi_rect_lo_clamp": (("hi", "hi"), ("lo", "lo")),
         "lo_rect_hi_clamp": (("lo", "lo"), ("hi", "hi"))}
HF = (1.8, 14, 28, 54)


def point(args):
    model, f, r, r702, temp, offset, *options = args
    stacked, load = options or (False, 100000)
    pin = reference(r702)[1] + offset/1000
    rs, r2 = (r, None) if f in FREQ else (2200, r)
    watts = trip(*CASES[model], f, rs, r2, pin, temp, stacked=stacked, load=load)
    return dict(model=model, MHz=f, stacked=stacked, load=load, R602_or_R604=r, R702=r702, degC=temp,
                offset_mV=offset, trip_W=None if watts is None else round(watts, 5))


def grid():
    for model, f in product(("stock", "hybrid", "BAT15", "typ"), (*HF, *FREQ)):
        yield model, f, 2200 if f in FREQ else 510, 1000, 27, 0
    for model, r702 in product(("BAT15", "typ"), (866, 1000)):
        for r in (680, 820, 910, 1000, 1100, 1200, 1300, 1500, 1800):
            yield model, 14, r, r702, 27, 0
        for rs, f in product((680, 1000, 1200, 1500, 1800, 2000, 2200), FREQ):
            yield model, f, rs, r702, 27, 0


def run(points, filename):
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(point, points))
    with open("data/" + filename + ".json", "w") as out:
        out.write("[\n" + ",\n".join(json.dumps(row) for row in rows) + "\n]\n")


def corners():
    for f in (*HF, *FREQ):
        for model in CASES:
            r = 2200 if f in FREQ else 510
            if model != "stock":
                r = 1000 if f in FREQ else 1200
            yield model, f, r, 1000, 27, 0
            if f in (14, 144, 450) and model in ("stock", "typ", "hi", "lo"):
                for temp, offset in product((-20, 0, 27, 45, 60), (-10, 0, 10)):
                    if (temp, offset) != (27, 0):
                        yield model, f, r, 1000, temp, offset


def burst(args):
    """Replace ideal holding source by the actual RC, measure first crossing."""
    model, f, power, r, *options = args
    stacked, load = options or (False, 100000)
    rs, r2 = (r, None) if f in FREQ else (2200, r)
    net = det_net(f*1e6, tap_vpk(power, FREQ.get(f, CHF)), rs,
                  *CASES[model], r2=r2, stacked=stacked).split(".control")[0]
    net = net.replace("Vo out 0 DC 0", f"Chold out 0 100p\nRhold out 0 {load}")
    # Save only the hold node. Count a crossing separately from sustained TX.
    end = 30e-6 if f in HF else 5e-6
    step = 1/(f*1e6*64)
    import numpy as np
    from models import WORK
    net += f""".control
save v(out) v(n) v(src)
tran {step} {end} 0 {step}
wrdata {WORK}/burst.txt v(out) v(n) v(src)
quit
.endc
.end"""
    run_ngspice(net, "burst")
    a = np.loadtxt(f"{WORK}/burst.txt")
    t, v = a[:, 0], a[:, 1]
    assert t[-1] >= end*.9999
    crossing = np.flatnonzero(v >= reference()[1])
    last = t >= end - 2/(f*1e6)
    # Period mean on a uniform time grid, since ngspice steps are adaptive.
    tg = np.linspace(end - 2/(f*1e6), end, 1024, endpoint=False)
    delta = np.interp(tg, t, a[:, 5]-a[:, 3])
    return dict(model=model, MHz=f, stacked=stacked, load=load, W=power, R602_or_R604=r, end_us=round(end*1e6),
                first_us=round(t[crossing[0]]*1e6, 5) if crossing.size else None,
                final_min_mV=round(v[last].min()*1000, 3), final_max_mV=round(v[last].max()*1000, 3),
                Rseries_mW=round(np.mean(delta**2)*1000/rs, 3))


def bursts(stacked=False):
    jobs = [(model, f, power, r) for f in (1.8, 14, 54, 144, 450)
            for model, r in (("stock", 2200 if f in FREQ else 510),
                             ("typ", 1000 if f in FREQ else 1200))
            for power in (.5, 1, 5, 75 if f == 450 else 100)]
    if stacked:
        jobs = [(model, f, power, 1870 if f in FREQ else 887, True, 100000)
                for model, f, power, _ in jobs if model == "typ"]
        jobs.extend([("hi_rect_lo_clamp", 14, 100, r, *flag)
                     for r, flag in ((1200, ()), (887, (True, 100000)))])
        jobs.extend((m, f, power, 1780, True, 10000)
                    for m, f, power in product(("typ", "hi_rect_lo_clamp", "lo_rect_hi_clamp"),
                                               HF, (.5, 1, 5, 100)))
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(burst, jobs))
    with open("data/s8_stack_burst.json" if stacked else "data/s8_burst.json", "w") as out:
        out.write("[\n" + ",\n".join(json.dumps(row) for row in rows) + "\n]\n")


def stacks():
    for model, f, _, r702, temp, offset in corners():
        if model not in ("stock", "hybrid", "BAT15"):
            yield model, f, 1870 if f in FREQ else 887, r702, temp, offset, True, 100000
            if f in HF:
                yield model, f, 1780, r702, temp, offset, True, 10000


if __name__ == "__main__":
    run(grid(), "s8_grid")
    run(corners(), "s8_corners")
    bursts()
    run(stacks(), "s8_stack")
    bursts(True)
