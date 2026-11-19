# rig-iq Lite: Tayloe QSD breadboard (prototype 1)

Goal: prove the Lite receive chain (Tayloe detector, Si5351 LO, op-amps,
96–192 kHz audio ADC) before any PCB. The ADC is a Focusrite Scarlett 2i2;
software is SDR++ (or HDSDR) with the 2i2 as the I/Q source.

Input: the rev 0.6 SDR port (powered board only, same rule as for the RSPdx).

## Block diagram

```
 SDR SMA ──C1 0.1µ──┬── 1A (U1 pin 7)        U1 = SN74CBT3253D (half 1), 5 V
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
1B3 = 180°, 1B1 = 270°. If the spectrum comes out mirrored, swap I/Q in
SDR++ (or swap the two 2i2 inputs).

Bandwidth of the detector ≈ 1 / (π · 4 · 50 Ω · C): 15 nF → ≈ ±100 kHz,
matched to the 2i2 at 192 kHz.

## U1 SN74CBT3253D (SOIC-16 on the PA0006 adapter)

| Pin | Name | Connect to |
|---|---|---|
| 1 | 1OE̅ | GND (half 1 enabled) |
| 2 | S1 | Si5351 CLK1 (90°) |
| 3 | 1B4 | C7 → GND |
| 4 | 1B3 | C6 → GND |
| 5 | 1B2 | C5 → GND |
| 6 | 1B1 | C4 → GND |
| 7 | 1A | C1 from SDR SMA; R3 10k to Vref |
| 8 | GND | GND |
| 9–13 | 2A, 2B1–2B4 | not connected |
| 14 | S0 | Si5351 CLK0 (0°) |
| 15 | 2OE̅ | +5 V (half 2 disabled) |
| 16 | VCC | +5 V, 0.1 µF to GND at the pin |

The CBT inputs are TTL-level (VIH 2.0 V), so the 3.3 V Si5351 outputs drive
them directly at 5 V supply.

## U2 MCP6022-I/P (DIP-8), single 5 V supply

Each half is a difference amplifier, gain Rf/Rin = 100k/10k = 10 (20 dB).

| Pin | Name | Connect to |
|---|---|---|
| 1 | OUTA | C10 10 µF (+ toward U2) → jack TIP; 100k Rf back to pin 2 |
| 2 | −INA | 10k from 1B3 (U1 pin 4); 100k from pin 1 |
| 3 | +INA | 10k from 1B2 (U1 pin 5); 100k to Vref |
| 4 | VSS | GND |
| 5 | +INB | 10k from 1B4 (U1 pin 3); 100k to Vref |
| 6 | −INB | 10k from 1B1 (U1 pin 6); 100k from pin 7 |
| 7 | OUTB | C11 10 µF (+ toward U2) → jack RING; 100k Rf back to pin 6 |
| 8 | VDD | +5 V, 0.1 µF to GND at the pin |

Optional: 10 pF across each 100k feedback resistor (≈160 kHz roll-off,
mild anti-alias). Optional: 100k from each jack side of C10/C11 to GND
(keeps the caps discharged when unplugged).

## Vref (2.5 V)

+5 V ─ 10k ─┬─ 10k ─ GND, 10 µF from the midpoint to GND. Feeds R3 and the
two 100k "+IN" resistors.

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
short and equal length.

Quadrature limit: the Si5351 makes a 90° offset only in integer mode with
an output divider ≤ 127, so F ≥ ≈ 4.8 MHz (VCO 600–900 MHz). Prototype 1
covers 40 m and up. 160/80 m need F × 4 from the Si5351 and a 74AC74
divide-by-4 (Johnson counter); add later.

## Passives

| Ref | Value | Qty |
|---|---|---|
| C1 | 0.1 µF ceramic | 1 |
| C4–C7 | 15 nF film or C0G (10–22 nF OK, all four equal) | 4 |
| Decoupling | 0.1 µF ceramic | 3 |
| C10, C11, Vref | 10 µF electrolytic or ceramic | 3 |
| R3, Vref divider | 10k | 3 |
| Amp Rin | 10k | 4 |
| Amp Rf / +IN to Vref | 100k | 4 |
| Optional | 10 pF; 100k bleeders | 2; 2 |

Matching matters more than absolute values: use the same batch for the
four 15 nF caps and for each 10k/100k set; I/Q balance depends on it.

## Test order

1. Power only (no RF): U1 and U2 ≈ 5 V; Vref 2.5 V; amp outputs ≈ 2.5 V.
2. Si5351 on 7.1 MHz: scope CLK0/CLK1, 90° apart.
3. 2i2 at 192 kHz, gain knobs equal, SDR++ audio source. Feed a signal from
   the NanoVNA (CW at 7.15 MHz) into the SMA: one carrier at +50 kHz.
4. Rev 0.6 SDR port → SMA, 40 m band; compare with the RSPdx on the same port.
