"""Rev07 R701..R706 with both comparators fitted. Voltages in V, R in ohm."""


def reference(r702=1000., vdd=3.3, high=True, other_high=True):
    """Return settled TP701, local non-inverting input and TP701 time constant.

    Ideal rail outputs, no R718/R719 or input bias. The inactive channel
    remains high even on a single-band assembly (R607 or R608 fitted).
    """
    branch = 1000. + 1e6
    conductance = 1/49900. + 1/r702 + 2/branch
    tp = (vdd/49900. + (int(high) + int(other_high))*vdd/branch) / conductance
    pin = tp + (high*vdd - tp)*1000./branch
    return tp, pin, 100e-9/conductance


TRIP = reference()[1]
