# SPICE simulations (ngspice)

Run: `ngspice -b <file>.cir` or `python3 <file>.py` from this directory.
Tested with ngspice 42 (Linux) and 47 (macOS). Diode models in
`models.lib` are **approximate** (1N4148-class for BAS16, generic BAT54,
HP 5082-2800-class for 1N5711) — replace with vendor SPICE models before
the schematic freeze.

## 1. Mode B tap — resistive vs transformer (`tap_b.cir`, `tap_xfmr.cir`)

Antenna (50 Ω) → line node → radio (50 Ω); tap through the closed reed
(0.1 Ω + 5 nH) to the SDR chain (50 Ω).

Resistive tap (`tap_b.cir`), frequency-independent:

| R tap | Radio loss | SDR loss |
|---|---|---|
| 47 Ω | 2.0 dB | 7.8 dB |
| 100 Ω | 1.3 dB | 10.9 dB |
| 150 Ω | 1.0 dB | 13.1 dB |
| 220 Ω | 0.8 dB | 15.4 dB |
| 470 Ω | 0.4 dB | 20.8 dB |

**A resistor wastes half the tapped power** — the earlier "−1 / −7 dB at
150 Ω" estimate was the lossless bound, not a resistor.

Transformer tap (`tap_xfmr.cir`), turns ratio n (Z at line ≈ n²·50 Ω),
secondary 10 µH, coupling k = 0.997 (bifilar / transmission-line winding):

| n (impedance ratio) | Radio loss 1.8 / 54 MHz | SDR loss 1.8 / 7 / 54 MHz |
|---|---|---|
| 2 (4:1, 200:50 Ω) | 1.03 / 0.88 dB | 7.1 / 7.1 / 7.6 dB |
| 2.5 (6.25:1) | 0.67 / 0.57 dB | 8.7 / 8.7 / 9.2 dB |
| 3 (9:1) | 0.47 / 0.40 dB | 10.0 / 10.0 / 10.6 dB |

With loose coupling (k = 0.99) the SDR loss rises to 11 dB at 54 MHz →
the winding must be a transmission-line (Guanella/Ruthroff-style) 4:1.
**Decision input: Mode B = reed + 4:1 transmission-line transformer.**

## 2. Limiter (`lim.py`, `imd.py`)

Stage 1 = 2× antiparallel BAS16 pairs; 10 Ω; stage 2 = BAT54S; 50 Ω load.

| Available power at limiter input | Out (1.8 MHz) | Out (54 MHz) | Per stage-1 diode |
|---|---|---|---|
| −20 dBm | −20.8 dBm | −21.1 dBm | — |
| 0 dBm | −1.7 dBm | −1.9 dBm | — |
| +20 dBm | +4.4 dBm | +3.6 dBm | 9 mW |
| +33 dBm (200 W, antenna open, mode A) | +5.6 dBm | +4.5 dBm | 77 mW |
| +43 dBm (mode B, 100 W before reed opens) | — | — | ≈ 0.37 W, 0.88 A pk |

Stage 1 alone clamps at +12.6 dBm (+33 dBm in) — below the F2912
terminated-port limit (+24 dBm).

Two-tone IM3 (7.0 / 7.1 MHz, each tone at limiter input):

| Tone level | BAS16 + BAT54 | BAS16 only |
|---|---|---|
| −20 dBm | −82 dBc | < −90 dBc |
| −10 dBm | **−48 dBc** | < −90 dBc |
| 0 dBm | −18 dBc | −34 dBc |

→ The Schottky stage must **not** sit in the RX signal path ahead of the
switch. Move it to the SDR/LNA side, after the BCB high-pass.

## 3. TX detector (`det.cir`)

FWD port (V_line/N, N = 10) → 50 Ω termination → 1N5711 → 1 nF ∥
(100 k + 22 k divider) → comparator.

| Line power | Divider output (1.8 / 7 / 28 / 50 MHz) |
|---|---|
| 0.25 W | 34 / 34 / 35 / 35 mV |
| 0.5 W | 70 / 69 / 70 / 69 mV |
| 1 W | 120 / 120 / 121 / 117 mV |
| 2 W | 193 / 192 / 193 / 189 mV |
| 100 W | 1.71 / 1.71 / 1.71 / 1.33 V |

Threshold is flat across bands (±0.3 dB at 0.5 W); V_th ≈ 70 mV for 0.5 W.
200 W stays below 3.3 V (≈ 2.4 V, extrapolated; add a clamp to the rail).

Detection time (V_th = 70 mV, 100 W, 7 MHz):

| TX envelope rise | ISO asserted at | Line power at that moment |
|---|---|---|
| 1 µs (instant) | 0.18 µs | — (attack-limited) |
| 0.5 ms | 36 µs | 0.53 W |
| 2 ms | 138 µs | 0.48 W |

## 4. Consequences

- **Mode A** (F2912, t_off 0.5 µs): isolated at ≈ 0.5 W for any ramp.
- **Mode B** (reed, release ≈ 0.1 ms): line power when the reed opens —
  0.5 ms ramp: ≈ 7 W (SDR side ≈ +32 dBm, fine); 2 ms ramp: ≈ 1.4 W
  (+24 dBm, fine); instant full power: ≈ 100 W (+43 dBm for ~0.1 ms) —
  stage-1 diodes beyond their repetitive peak rating. **Mode B therefore
  requires either a keying ramp ≥ 0.5 ms or the PTT/SEND input.**
- Hang timer: 74LVC1G123, t ≈ R·C: C = 1 µF, R = 30 kΩ → 30 ms,
  200 kΩ → 200 ms. Detector decay (1 nF × 122 kΩ ≈ 0.12 ms) is negligible.

## 5. SDR-path filters (`filters.cir`, ideal L/C)

HPF 5th-order Butterworth fc 1.5 MHz + LPF 7th-order Chebyshev 0.1 dB
fc 60 MHz (values in `docs/schematic-plan.md`):

| f | 0.5 MHz | 1.0 MHz | 1.8 MHz | 14 MHz | 54 MHz | 88 MHz | 100 MHz |
|---|---|---|---|---|---|---|---|
| Loss | 48.8 dB | 18.6 dB | 0.75 dB | 0.10 dB | 0.0 dB | 33.2 dB | 43.5 dB |

Upper broadcast band (1.6–1.7 MHz) is only weakly attenuated (≈ 2 dB at
1.6 MHz) — inherent with 160 m so close; revisit with an elliptic HPF
if BCB overload shows up on the prototype.

## Coupler port stress (`tandem_stress.py`)

100 W radio as a Thevenin source (Rs = 50 Ω textbook, 5–250 Ω for PAs
without fold-back), loads matched / open / short / SWR 3 / SWR 10 circles.
With Rs = 50 Ω the FWD termination sees ≈ 1 W for every load and the TAP
port up to ≈ 1 W (open/short). Extreme Rs values give much higher numbers
only because the ideal source has no current or voltage limit.
