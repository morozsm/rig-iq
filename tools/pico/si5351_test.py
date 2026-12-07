# si5351_test.py - MicroPython (Raspberry Pi Pico) bench script for rig-iq Lite.
#
# Purpose:
#   1. Check whether a Si5351A (or MS5351M) still gives a clean output at
#      216 MHz = 4 x 54 MHz, needed for the 4f LO + divide-by-4 quadrature
#      scheme on 6 m. Datasheet limit is 200 MHz.
#   2. Generate the direct quadrature pair (CLK0 = 0 deg, CLK1 = 90 deg) used
#      on 6 m if 216 MHz does not work.
#
# Wiring (Pico <-> Si5351 breakout, e.g. Adafruit 2045 with a 25 MHz crystal):
#   3V3 (pin 36) -> VIN,  GND -> GND,  GP4 (pin 6) -> SDA,  GP5 (pin 7) -> SCL
#
# Use from the REPL (Thonny or mpremote):
#   >>> import si5351_test as s
#   >>> s.out(216e6)            # CLK0 at 216 MHz (divide-by-4 output mode above 150 MHz)
#   >>> s.sweep(150e6, 260e6, 10e6, 5)   # step every 5 s, watch an SDR (RSPdx)
#   >>> s.quad(50.1e6)          # CLK0 / CLK1 quadrature pair (4.72 ... ~112 MHz)
#   >>> s.off()
#
# What to look for on the RSPdx: a single clean carrier at the set frequency,
# no jumps, no wide noise skirts, no spurs closer than ~100 kHz, and the
# carrier stays when you touch the board or warm the chip with a finger.
# Note the highest frequency that is still clean.

from machine import Pin, I2C
import time

ADDR = 0x60
XTAL = 25_000_000          # breakout crystal; change to 27_000_000 if yours has 27 MHz
VCO_MIN, VCO_MAX = 600_000_000, 900_000_000

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)


def w(reg, val):
    i2c.writeto_mem(ADDR, reg, bytes([val & 0xFF]))


def wn(reg, vals):
    i2c.writeto_mem(ADDR, reg, bytes(v & 0xFF for v in vals))


def _params(a, b, c):
    """Si5351 AN619 P1/P2/P3 for a divider a + b/c."""
    f = (128 * b) // c
    p1 = 128 * a + f - 512
    p2 = 128 * b - c * f
    return p1, p2, c


def _regs(p1, p2, p3, extra=0):
    """8 parameter registers; extra goes into bits 7:2 of the third byte."""
    return [
        (p3 >> 8) & 0xFF, p3 & 0xFF,
        extra | ((p1 >> 16) & 0x03), (p1 >> 8) & 0xFF, p1 & 0xFF,
        ((p3 >> 12) & 0xF0) | ((p2 >> 16) & 0x0F), (p2 >> 8) & 0xFF, p2 & 0xFF,
    ]


def _set_plla(vco):
    """PLLA = XTAL * (a + b/c); c = 1 000 000 gives ~1 Hz resolution."""
    a = vco // XTAL
    rem = vco - a * XTAL
    c = 1_000_000
    b = (rem * c) // XTAL
    wn(26, _regs(*_params(a, b, c)))
    return XTAL * (a + b / c)


def init():
    w(3, 0xFF)                 # all outputs off
    for r in range(16, 24):
        w(r, 0x80)             # power down all CLK drivers
    w(183, 0xD2)               # crystal load 10 pF (Adafruit breakout)


def off():
    w(3, 0xFF)
    for r in range(16, 24):
        w(r, 0x80)


def out(freq):
    """Single output on CLK0. Above 150 MHz uses the divide-by-4 mode (AN619)."""
    freq = int(freq)
    init()
    if freq > 150_000_000:
        vco = 4 * freq
        if vco > VCO_MAX:
            print("note: VCO %.1f MHz is above the 900 MHz spec - overclock test" % (vco / 1e6))
        real = _set_plla(vco)
        # MS0: P1 = P2 = 0, P3 = 1, MS0_DIVBY4 = 11 (reg 44 bits 3:2)
        wn(42, _regs(0, 0, 1, extra=0x0C))
        w(16, 0x4F)            # CLK0: MS_INT, PLLA, MultiSynth source, 8 mA
        fout = real / 4
    else:
        div = 0
        for d in range(4, 2049, 2):            # even integer divider
            if VCO_MIN <= d * freq <= VCO_MAX:
                div = d
                break
        if not div:
            print("frequency out of range for this simple routine")
            return
        real = _set_plla(div * freq)
        wn(42, _regs(*_params(div, 0, 1)))
        w(16, 0x4F)
        fout = real / div
    w(177, 0x20)               # reset PLLA
    w(3, 0xFE)                 # enable CLK0 only
    print("CLK0 = %.6f MHz" % (fout / 1e6))


def quad(freq):
    """CLK0 = 0 deg, CLK1 = 90 deg from the same PLLA (phase-offset method).
    Needs an even integer divider <= 126, so freq >= ~4.76 MHz."""
    freq = int(freq)
    init()
    div = 0
    for d in range(126, 3, -2):                # largest even divider that fits the VCO
        if VCO_MIN <= d * freq <= VCO_MAX:
            div = d
            break
    if not div:
        print("no even divider <= 126 fits the VCO range at this frequency")
        return
    real = _set_plla(div * freq)
    regs = _regs(*_params(div, 0, 1))
    wn(42, regs)               # MS0
    wn(50, regs)               # MS1
    w(16, 0x4F)                # CLK0 integer, PLLA, 8 mA
    w(17, 0x4F)                # CLK1 integer, PLLA, 8 mA
    w(165, 0)                  # CLK0 phase offset
    w(166, div)                # CLK1 phase offset = divider -> 90 deg
    w(177, 0x20)               # PLLA reset (needed for the phase offset to apply)
    w(3, 0xFC)                 # enable CLK0 and CLK1
    print("CLK0/CLK1 = %.6f MHz, divider %d, VCO %.1f MHz, CLK1 lags 90 deg"
          % (real / div / 1e6, div, real / 1e6))


def sweep(start, stop, step, dwell=5):
    """Step CLK0 from start to stop; dwell seconds per step."""
    f = int(start)
    while f <= int(stop):
        out(f)
        time.sleep(dwell)
        f += int(step)
    print("sweep done; output left at the last frequency (call off())")


try:
    i2c.readfrom(ADDR, 1)
    print("Si5351 found at 0x60. Try: out(216e6), sweep(150e6, 260e6, 10e6), quad(50.1e6)")
except OSError:
    print("Si5351 not found at 0x60 - check wiring (GP4 SDA, GP5 SCL, 3V3, GND)")
