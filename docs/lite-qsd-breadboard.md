# rig-iq Lite: Tayloe QSD breadboard (prototype 1)

Goal: prove the Lite receive chain (Tayloe detector, Si5351 LO, op-amps,
96–192 kHz audio ADC) before any PCB. The ADC is a Focusrite Scarlett 2i2;
software is SDR++ (or HDSDR) with the 2i2 as the I/Q source.

Input: the rev 0.6 SDR port (powered board only, same rule as for the RSPdx).

Revision 2 (2026-11-19): values updated from the ngspice study in `sim/qsd/`:
6 dB pad and a 5-pole LPF at the input, 2.2k/22k amp resistors, 1% sampling
caps, larger Vref cap, I/Q swap confirmed.

## Block diagram

```
 SDR SMA ─ 6 dB pad ─ LPF ─C1 0.1µ─┬── 1A (U1 pin 7)        U1 = SN74CBT3253D (half 1), 5 V
                    │                         1B1 (6) ──C4──┐
         Vref ─R3 10k┘                        1B2 (5) ──C5──┤ 4 × 15 nF to GND
                                              1B3 (4) ──C6──┤ (10–22 nF OK, film/C0G)
 Si5351 CLK0 (0°)  ── S0 (U1 pin 14)          1B4 (3) ──C7──┘
 Si5351 CLK1 (90°) ── S1 (U1 pin 2)

 I = 1B2 − 1B3  ──► U2A difference amp ×10 ──C10 10µ──► jack TIP  (I)
 Q = 1B4 − 1B1  ──► U2B difference amp ×10 ──C11 10µ──► jack RING (Q)
                                                       jack SLEEVE = GND
 Jack (Adafruit 1699) → Hosa CMP-153 → 2i2 input 1 (I) / input 2 (Q)
```

## Why these pins

S0 is driven at 0°, S1 at 90° (both at the receive frequency F). Over one
period (S1,S0) steps 01 → 11 → 10 → 00, which selects 1B2 → 1B4 → 1B3 → 1B1:
a Gray sequence, one switch at a time. Phases: 1B2 = 0°, 1B4 = 90°,
1B3 = 180°, 1B1 = 270°. Simulation: Q leads I for F+Δ, so the upper sideband
lands at negative baseband: enable I/Q swap in SDR++ (or swap the 2i2 inputs).

Simulated −3 dB bandwidth: 49 kHz with 15 nF (fits the 2i2 at 96 kHz),
74 kHz with 10 nF (use for 192 kHz). The simple 1/(π·4·50·C) estimate is
optimistic because the amp inputs and the source share the caps.

## U1 SN74CBT3253D (SOIC-16 on the PA0006 adapter)

Adapter note (2026-11-19): PA0006 is the 300 mil (wide) SOIC-16 adapter; the
SN74CBT3253D is 150 mil (narrow). The leads only reach the inner pad ends.
It was soldered anyway, all 16 pins checked for continuity.
Lesson for every BOM: check the package variant and body width (TI suffix
D = SOIC narrow 150 mil, DW = SOIC wide 300 mil, PW = TSSOP) against the
adapter or footprint before ordering.

| Pin | Name | Connect to |
|---|---|---|
| 1 | 1OE̅ | GND (half 1 enabled) |
| 2 | S1 | Si5351 CLK1 (90°) |
| 3 | 1B4 | C7 → GND |
| 4 | 1B3 | C6 → GND |
| 5 | 1B2 | C5 → GND |
| 6 | 1B1 | C4 → GND |
| 7 | 1A | C1 from the pad + LPF; R3 10k to Vref |
| 8 | GND | GND |
| 9–13 | 2A, 2B1–2B4 | not connected |
| 14 | S0 | Si5351 CLK0 (0°) |
| 15 | 2OE̅ | +5 V (half 2 disabled) |
| 16 | VCC | +5 V, 0.1 µF to GND at the pin |

The CBT inputs are TTL-level (VIH 2.0 V), so the 3.3 V Si5351 outputs drive
them directly at 5 V supply.

## U2 MCP6022-I/P (DIP-8), single 5 V supply

Each half is a difference amplifier, gain Rf/Rin = 22k/2.2k = 10 (20 dB).
2.2k/22k instead of 10k/100k lowers the amp noise by ≈4 dB (estimate) for
0.6 dB less gain.

| Pin | Name | Connect to |
|---|---|---|
| 1 | OUTA | C10 10 µF (+ toward U2) → jack TIP; 22k Rf back to pin 2 |
| 2 | −INA | 2.2k from 1B3 (U1 pin 4); 100k from pin 1 |
| 3 | +INA | 2.2k from 1B2 (U1 pin 5); 22k to Vref |
| 4 | VSS | GND |
| 5 | +INB | 2.2k from 1B4 (U1 pin 3); 22k to Vref |
| 6 | −INB | 2.2k from 1B1 (U1 pin 6); 100k from pin 7 |
| 7 | OUTB | C11 10 µF (+ toward U2) → jack RING; 22k Rf back to pin 6 |
| 8 | VDD | +5 V, 0.1 µF to GND at the pin |

Optional: 47 pF across each 22k feedback resistor (≈150 kHz roll-off,
mild anti-alias). Optional: 100k from each jack side of C10/C11 to GND
(keeps the caps discharged when unplugged).

## Vref (2.5 V)

+5 V ─ 10k ─┬─ 10k ─ GND, 47–100 µF from the midpoint to GND. Feeds R3 and
the two 22k "+IN" resistors. Accuracy does not matter (2.3–2.7 V is fine);
noise does, because Vref reaches the outputs at unity gain.

## Si5351 (Adafruit 5640) and the controller

| Si5351 board | Pico (MicroPython) |
|---|---|
| VIN | 3V3 (pin 36) |
| GND | GND (pin 38) |
| SDA | GP4 (pin 6) |
| SCL | GP5 (pin 7) |
| CLK0 | U1 pin 14 (S0) |
| CLK1 | U1 pin 2 (S1) |

+5 V for U1 and U2 comes from Pico VBUS (pin 40). Keep CLK0/CLK1 wires
short and equal length: LO phase error dominates image rejection (35–48 dB
raw in simulation; ≈50 ps per cm of mismatch is ≈1° at 54 MHz).

Quadrature limit: the Si5351 makes a 90° offset only in integer mode with
an output divider ≤ 127, so F ≥ ≈ 4.8 MHz (VCO 600–900 MHz). Prototype 1
covers 40 m and up. 160/80 m need F × 4 from the Si5351 and a 74AC74
divide-by-4 (Johnson counter); add later.

## Input pad and low-pass filter

- 6 dB π pad: 150 Ω shunt – 39 Ω series – 150 Ω shunt. The detector input
  swings from 14 to 206 Ω; the pad keeps the coupler tap at ≥ 14 dB return loss.
- 5-pole LPF for 40 m (cutoff ≈ 9 MHz): 220 pF shunt – 1.5 µH – 680 pF shunt –
  1.5 µH – 220 pF shunt. Without it 3F/5F/7F are only −9.4/−14/−16.8 dB;
  with it 3F is −51 dB. Ready-made 1.5 µH chokes are fine (SRF ≫ 50 MHz,
  Q ≥ 30); mount the two coils at right angles. Other bands need their own
  filter (band plan in `sim/qsd/RESULTS.md`).
- Alternative with 1 µH axial chokes (no 1.5 µH at hand): 150 pF – 1 µH –
  470 pF – 1 µH – 150 pF. Same 50 Ω design scaled by 1.5: cutoff ≈ 13.5 MHz,
  3F rejection roughly 25–30 dB (estimate, not simulated). Prefer axial RF
  chokes or air coils over radial drum power inductors.

## Passives

| Ref | Value | Qty |
|---|---|---|
| Pad | 150 Ω, 39 Ω, 150 Ω | 3 |
| LPF | 220 pF, 680 pF, 220 pF; 1.5 µH × 2 | 3 + 2 |
| C1 | 0.1 µF ceramic | 1 |
| C4–C7 | 15 nF film or C0G, 1% (10 nF for 192 kHz) | 4 |
| Decoupling | 0.1 µF ceramic | 3 |
| C10, C11 | 10 µF | 2 |
| Vref cap | 47–100 µF | 1 |
| R3, Vref divider | 10k | 3 |
| Amp Rin | 2.2k, 1% | 4 |
| Amp Rf / +IN to Vref | 22k, 1% | 4 |
| Optional | 47 pF; 100k bleeders | 2; 2 |

Matching matters more than absolute values: use the same batch for the
four 15 nF caps and for each 10k/100k set; I/Q balance depends on it.

## Test order

1. Power only (no RF): U1 and U2 ≈ 5 V; Vref 2.5 V; amp outputs ≈ 2.5 V.
2. Si5351 on 7.1 MHz: scope CLK0/CLK1, 90° apart.
3. 2i2 at 192 kHz, gain knobs equal, SDR++ audio source. Feed a signal from
   the NanoVNA (CW at 7.15 MHz) into the SMA: one carrier at +50 kHz.
4. Rev 0.6 SDR port → SMA, 40 m band; compare with the RSPdx on the same port.

## Breadboard layout (830-point board)

Drawing: `docs/lite-qsd-breadboard.html` (schematic + breadboard, open in a
browser). Generator: `docs/tools/lite_qsd_breadboard_layout.py`.

- Top rails: red = +5 V (Pico VBUS), blue = GND. Bottom rails: red = Vref 2.5 V,
  blue = GND. Tie the two blue rails at both ends.
- U1 (PA0006) in columns 20–27, notch left: pin 1 at f20 … pin 8 at f27,
  pin 9 at e27 … pin 16 at e20. U2 in columns 12–15: pin 1 at f12 … pin 4 at
  f15, pin 5 at e15 … pin 8 at e12.
- Jack 1699 in columns 1–4 (top half): TIP → j7 (C10), RING → a7 (C11),
  SLEEVE → GND rail. SMA center → i44, shield → bottom GND rail.
- Si5351 and Pico on a second board: CLK0 → a22 (S0), CLK1 → i21 (S1), short
  equal wires. Pico VBUS → top red rail, GND → top blue rail.
- L1 lies flat along row f; stand L2 upright (coils at right angles).

| Group | Part | From | To |
|---|---|---|---|
| U1 power and control | wire | d20 | top +5V rail |
| U1 power and control | capacitor C 0.1µ | c20 | top GND rail |
| U1 power and control | wire | d21 | top +5V rail |
| U1 power and control | wire | g20 | bottom GND rail |
| U1 power and control | wire | j27 | bottom GND rail |
| Sampling caps C7 C6 C5 C4, 15 nF | capacitor | j22 | bottom GND rail |
| Sampling caps C7 C6 C5 C4, 15 nF | capacitor | j23 | bottom GND rail |
| Sampling caps C7 C6 C5 C4, 15 nF | capacitor | j24 | bottom GND rail |
| Sampling caps C7 C6 C5 C4, 15 nF | capacitor | j25 | bottom GND rail |
| I channel | resistor 2.2k | g24 | g14 |
| I channel | resistor 2.2k | h23 | h13 |
| I channel | resistor 22k | i14 | bottom Vref rail |
| I channel | resistor Rf 22k | j12 | j13 |
| I channel | capacitor C10 10µ | h12 | h7 |
| Q channel | wire | h22 | d18 |
| Q channel | wire | i25 | d17 |
| Q channel | resistor 2.2k | c18 | c15 |
| Q channel | resistor 2.2k | b17 | b14 |
| Q channel | resistor 22k | a15 | a16 |
| Q channel | wire | d16 | bottom Vref rail |
| Q channel | resistor Rf 22k | a13 | a14 |
| Q channel | capacitor C11 10µ | d13 | d7 |
| U2 power | wire | d12 | top +5V rail |
| U2 power | capacitor C 0.1µ | c12 | top GND rail |
| U2 power | wire | g15 | bottom GND rail |
| RF input: pad, LPF, C1, bias | resistor 150 | h44 | bottom GND rail |
| RF input: pad, LPF, C1, bias | resistor 39 | g44 | g41 |
| RF input: pad, LPF, C1, bias | resistor 150 | h41 | bottom GND rail |
| RF input: pad, LPF, C1, bias | capacitor 220p | i41 | bottom GND rail |
| RF input: pad, LPF, C1, bias | inductor L1 1.5µH | f41 | f37 |
| RF input: pad, LPF, C1, bias | capacitor 680p | h37 | bottom GND rail |
| RF input: pad, LPF, C1, bias | inductor L2 1.5µH | g37 | g34 |
| RF input: pad, LPF, C1, bias | capacitor 220p | h34 | bottom GND rail |
| RF input: pad, LPF, C1, bias | capacitor C1 0.1µ | i34 | i30 |
| RF input: pad, LPF, C1, bias | wire | j30 | j26 |
| RF input: pad, LPF, C1, bias | resistor R3 10k | h26 | bottom Vref rail |
| Vref divider | resistor 10k | a50 | top +5V rail |
| Vref divider | wire | e50 | f50 |
| Vref divider | resistor 10k | h50 | bottom GND rail |
| Vref divider | wire | j50 | bottom Vref rail |
| Vref divider | capacitor 100µ | bottom Vref rail | bottom GND rail |
| Ground rails | wire | top GND rail | bottom GND rail |
| Ground rails | wire | top GND rail | bottom GND rail |
