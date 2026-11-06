# rig-iq fail-safe SDR port: ngspice results

ngspice-42, 50 ohm source (coupler + switch) -> protection at the SMA -> 50 ohm SDR load. All numbers below were run
here (scripts and JSON next to this file). "Pin" = power available from the 50 ohm source.

## Models and where the parameters come from

| Part | SPICE parameters | Source / confidence |
|---|---|---|
| 1N5711 | IS 30 nA, N 1.08, RS 30, CJ0 2.0 p (1.6 p variant), M 0.5, VJ 0.65, BV 75, EG 0.69 | Avago/HP HSMS-280x datasheet "Typical SPICE parameters" (1N5711 / 5082-2800 class). The web text was scrambled; values matched by order. Checked: Vf(1 mA) = 0.32 V (spec max 0.41), rd(5 mA) = RS + 5.6 = 36 ohm (spec typ 35). **Medium confidence.** |
| 1N4148 | IS 2.52 n, N 1.752, RS 0.568, CJ0 4 p, M 0.4, TT 20 n | Commonly published OnSemi/Philips-class set (from memory, not re-fetched). Medium-low confidence. |
| BAT85 | IS 207.6 n, N 1.023, RS 2.326, CJ0 12.1 p, VJ 0.132, M 0.29, BV 33 | Nexperia vendor model file `assets.nexperia.com/documents/spice-model/BAT85.txt` (fetched through a summarising tool; not byte-verified). Medium-high. |
| Leads | 1 nH in series with each diode | As specified (not a measurement) |

The suggested "IS 200 pA, N 2.1" is a silicon-diode guess, not a 1N5711 (a Schottky, N about 1.08). Not used.
The old `sim/models.lib` D1N5711 has IS = 2.2 nA (about 14x lower than the datasheet 30 nA); sensitivity run as `D1N5711_LO`.

## 1. Diode limiter (two antiparallel diodes, SDR line to GND at the SMA)

### 1a. 14 MHz CW transfer (`sim1a_transfer.py`, `plot_1a_transfer.png`)

| Pout (dBm), fundamental | Pin +7 | Pin +10 | Pin +20 | Pin 0 | P1dB (Pin) | Small-signal IL |
|---|---|---|---|---|---|---|
| 1N5711 | **+5.1** | **+7.4** | **+15.8** | -0.3 | **+3.5 dBm** | 0.002 dB |
| 1N5711, IS 2.2 nA | +5.6 | +7.8 | +16.0 | -0.05 | +5.5 | 0.001 dB |
| 1N4148 | +6.5 | +8.0 | +9.8 | 0.0 | +8.1 | 0.002 dB |
| BAT85 | **+1.6** | **+2.6** | **+6.4** | -1.3 | **-0.7 dBm** | 0.017 dB |

At Pin = +20 dBm (per diode; two diodes share the half-cycles):

| | Vpk at SMA | Ipk | I rms | Avg dissipation per diode |
|---|---|---|---|---|
| 1N5711 | 1.91 V | 50 mA | 24 mA | 24 mW |
| 1N4148 | 0.80 V | 102 mA | 50 mA | 13 mW |
| BAT85 | 0.59 V | 103 mA | 50 mA | 16 mW |

All are low-duty-cycle-safe for CW at 100 mW; check the datasheet current ratings before freezing the BOM.
The 1N5711 clamps weakly because of RS = 30 ohm: the voltage keeps rising (1.9 V peak at 50 mA).

### 1b. Small signal, diodes at 0 V, 1-60 MHz (`sim1b_sparams.py`, `plot_1b_sparams.png`)

| Pair | IL 14 MHz | IL 54 MHz | RL 14 MHz | RL 54 MHz |
|---|---|---|---|---|
| 1N5711 (2 pF) | 0.001 dB | 0.011 dB | 41 dB | 29.5 dB |
| 1N5711 (1.6 pF) | 0.001 | 0.007 | 43 | 31.4 |
| 1N4148 | 0.001 | 0.020 | 35 | 23.5 |
| BAT85 | 0.016 | 0.195 | 25.6 | 14.0 |

At 54 MHz nothing special happens (no resonance; the 1 nH leads are negligible). BAT85 is the only one that costs anything
(0.2 dB, RL 14 dB), because of 2 x 12 pF.

### 1c. Two-tone, 14.00 / 14.01 MHz (`sim1c_imd.py`, `plot_1c_im3.png`)

Two methods: full ngspice transient (Cj, TT, leads; coherent 200 us FFT, reltol 1e-6) and a memoryless float64 solution of
the same circuit. The ngspice numerical floor is about -150 dBm absolute IM3 power (a diode-less netlist reads -172 dBc), so
ngspice points whose IM3 product is below that (the -40 dBm rows and the -30 dBm rows of 1N5711 and 1N4148) are floor-limited
(they scatter and are not monotonic). The analytic curve has no floor but ignores Cj/TT (so it under-reads 1N4148 and BAT85,
where charge storage and the Cj(V) nonlinearity dominate at -10 dBm).

IM3 in dBc relative to one tone, total two-tone level at the SDR port:

| Total level | -40 dBm | -30 | -20 | -10 |
|---|---|---|---|---|
| 1N5711, ngspice | floor | floor | -108 | **-77** |
| 1N5711, analytic | -147 | -127 | -106 | -77 |
| 1N4148, ngspice | floor | floor | -110 | **-91** |
| 1N4148, analytic | -181 | -161 | -141 | -117 |
| BAT85, ngspice | floor | -101 | -81 | **-56** |
| BAT85, analytic | -129 | -109 | -88 | -58 |

Output-referred OIP3 (ngspice at -10 dBm, tone_out - IM3/2; insertion loss about 0 dB so IIP3 = OIP3):
**1N5711 about +25 dBm, 1N4148 about +32 dBm (ngspice) / +45 dBm (analytic), BAT85 about +15 dBm.**
Worst case (BAT85, ngspice at -10, 2 dB/dB slope) at -40 dBm total: about -116 dBc, i.e. IM3 about -160 dBm absolute.

**Realistic RX levels (<= -40 dBm at the SDR port; S9+40 is about -54 dBm there after the -21 dB tap):
the limiter is invisible.** IM3 is below -115 dBc even for BAT85 and below -145 dBc for 1N5711; IL is below 0.02 dB at 14 MHz.

### 1d. Abrupt +10 dBm 14 MHz burst (`sim1d_edge.py`, `plot_1d_edge.png`)

Cosine start (burst begins at carrier peak), 10 ps time step, steady-state clamp peak vs first-cycle peak:

| Diode, lead L | edge 0.1 ns | edge 5 ns |
|---|---|---|
| 1N5711, 1 nH | 0.709 -> 0.712 V (+0.4 %) | no overshoot |
| 1N5711, 3 nH | +5 % | none |
| 1N4148, 1 / 3 nH | none | none |
| BAT85, 1 nH | 0.369 -> 0.392 V (+6 %, 0.12 ns above +5 %) | none |
| BAT85, 3 nH | 0.504 V (+37 %, 0.7 ns) | none |

With the 1 nH specified there is no meaningful overshoot beyond the clamp (and the 0.1 ns edge is faster than any real TX
keying through the coupler). Overshoot is only visible for the low-Vf BAT85 with 3 nH, and lasts under 1 ns. Keep the diode leads
short (SMD) at the SMA.

### 1e. Extra: pi pad ahead of the pair (`sim1e_pad.py`, 14 MHz, Pout dBm)

| | RX loss | Pin +7 | +10 | +20 | +24 |
|---|---|---|---|---|---|
| 1N5711, no pad | 0 | +5.1 | +7.4 | +15.8 | +19.4 |
| 1N5711, 6 dB pad | 6 dB | +0.6 | +2.9 | +10.6 | +14.0 |
| BAT85, no pad | 0 | +1.6 | +2.6 | +6.4 | +8.4 |
| BAT85, 3 dB pad | 3 dB | +0.6 | +1.6 | +5.1 | +6.9 |
| BAT85, 6 dB pad | 6 dB | -0.7 | +0.6 | +4.0 | +5.5 |

## 2. NC relay shunt (`sim2_relay.py`, `plot_2_relay_closed.png`, `plot_2_relay_open_combo.png`)

### Closed: 50 mOhm + L to GND, attenuation of the SDR port (S21, 50 ohm source), dB

| L | 1.8 MHz | 14 | 28 | 54 | RL (54 MHz) |
|---|---|---|---|---|---|
| 5 nH | 50.5 | 34.9 | 29.0 | 23.5 | 0.0 dB |
| 10 nH | 46.2 | 29.0 | 23.0 | 17.5 | 0.1 |
| 20 nH | 40.8 | 23.0 | 17.0 | 11.7 | 0.3 |

For a high-impedance (current-source-like) leak, add about 6 dB (reference: load voltage without the shunt).
**40 dB is only reached below about 8 MHz (5 nH), 4 MHz (10 nH), 2 MHz (20 nH).** 40 dB at 54 MHz would need L below about 0.7 nH;
not realistic for a relay contact path.

Series resistor Rx in the shunt path (L = 10 nH): attenuation at 14 MHz is 29.0 dB (Rx 0), **10.8 dB (10 ohm), 6.6 dB (22 ohm),
3.5 dB (51 ohm)**, flat with frequency. It buys return loss (3 / 5.5 / 9.7 dB at 54 MHz) but destroys the attenuation: **worse; do not add it.**

### Open: 1-2 pF to GND (via 10 nH)
Relay alone: IL 0.001 dB, RL 35.5 dB at 54 MHz (2 pF); 41.5 dB (1 pF). Negligible.

### Open relay + limiter (54 MHz)

| | IL | RL |
|---|---|---|
| 1N5711 + 2 pF relay | 0.017 dB | 26.0 dB |
| 1N4148 + 2 pF relay | 0.031 dB | 21.5 dB |
| BAT85 + 2 pF relay | 0.225 dB | 13.4 dB |

(14 MHz: IL <= 0.02 dB, RL >= 24.7 dB in all cases.) The added capacitance does not materially change the -21 dB path
(BAT85 adds 0.2 dB at 54 MHz).

### Reflection from a hard short (coupler model, ideal cores k = 0.995, N = 10, AL = 440 nH)
TAP terminated 50 ohm vs shorted (50 mOhm + 10 nH), radio at RADIO, load at ANT:
- matched and SWR 3 (both phases): the input return loss (35 dB at 54 MHz matched, 6.2 dB at SWR 3) and the through-line loss
  (< 0.004 dB) do not change; FWD coupling stays -20.0 dB (with TAP at 50 ohm and SWR 3 the reflected wave leaks into FWD: -23.6 / -14.1 dB; with TAP shorted it
  is -20.0 / -20.0). So a short at TAP does not disturb the main line or the detector.
- The TAP current doubles versus the 50 ohm termination at SWR 3 (all in the ideal model).
- In the real design the relay sits behind the PE42540, which isolates -37 dB when unpowered; the short can only reflect the leak itself
  (<= +7 dBm), so there is no stress for the TAP or the switch from reflected power. The PE42540 sees at most its own
  leakage power. The relay is open when powered, so it does not protect while the switch is powered.
- Related fact from the same model: at SWR 3 and 100 W the TAP (reverse sample) port carries about -26 dB re the radio power,
  i.e. about +24 dBm, if the switch ever connects the SDR port during TX. A BAT85 pair gives +8.4 dBm out for +24 in (1N5711: +19.4).

## 3. T2 as two stacked FT50-43 (`sim3_stack.py`, `plot_3_stack.png`)

Ideal-core model (k = 0.995, lossless) and a crude loss case (parallel Rp = wL / tan d with tan d = f / 35 MHz, ASSUMED). The
directivity here is TAP coupling for ANT->TAP minus RADIO->TAP, from ANT/RADIO at 50 ohm.

| | 1.8 MHz | 7.4 | 15 | 27 | 54 |
|---|---|---|---|---|---|
| TAP coupling (RX dir), all cases | -20.1 dB | -20.1 | -20.1 | -20.1 | -20.1 |
| Directivity, single core (T1 = T2) | > 300 (numerical zero) | | | | |
| Directivity, T2 doubled, T1 single | **66 dB** | 54 | 48 | 43 | **37** |
| Directivity, T1 and T2 doubled | > 300 (numerical zero) | | | | |
| Through loss at 54 MHz | single 0.004 dB, T2 doubled 0.004, both 0.015 | | | | |

Coupling is set by N, not by AL, so it does not move. Doubling only T2 breaks the T1/T2 symmetry and costs directivity
in the model; doubling both keeps the cancellation. The loss case changes coupling by only 0.02 dB. **Limits:** no
inter-winding capacitance, no leakage inductance spread, no frequency-dependent mu', no saturation; the ideal model gives
infinite directivity for T1 = T2 whereas the board measured about 32 dB, so the model cannot say whether stacked cores
help the real directivity (the measured limit is parasitic, not magnetizing inductance). Needs a NanoVNA measurement.

## Conclusions

1. **Does the limiter clamp to <= 0...+3 dBm at the SDR? Only partly.** A pair of 1N5711 does not: +5.1 dBm out for +7 in,
   +7.4 for +10, +15.8 for +20 (RS = 30 ohm makes the clamp soft). 1N4148 gives +6.5 / +8.0 / +9.8. BAT85 gives +1.6 / +2.6 / +6.4,
   so it meets <= +3 dBm up to about +10 dBm in, but not at +20. Nothing here holds +20 dBm to +3 dBm; a pad (3-6 dB) moves
   BAT85 to +0.6...-0.7 dBm at +7 in and to +4...+5 dBm at +20.
2. **Is it invisible in RX? Yes at realistic levels.** IL <= 0.02 dB at 14 MHz for 1N5711/1N4148 (BAT85 0.017 dB, 0.2 dB at 54 MHz); IM3 below -115 dBc
   at -40 dBm total, even for BAT85. 1N5711 starts to produce IM3 only around -20...-10 dBm (-108...-77 dBc). The 54 MHz return loss is
   29.5 dB (1N5711), 23.5 dB (1N4148), 14 dB (BAT85).
3. **Does the relay shunt give >= 40 dB up to 54 MHz? No.** With 5-20 nH the closed relay gives 51-41 dB at 1.8 MHz, 35-23 dB at 14 MHz and
   23.5-11.7 dB at 54 MHz, set by the inductance. 40 dB holds only below about 2-8 MHz. Still, even 10 nH takes +7 dBm at 54 MHz down to about -10 dBm,
   which is not dangerous for the SDR input. A series resistor makes it worse (10 ohm: 10.8 dB; 51 ohm: 3.5 dB).
4. **Recommended parts and values** (conditional on the model uncertainty below):
   - Relay: NC shunt with the shortest possible contact path (target <= 5 nH, no series resistor), mounted at the SMA. It is a leak
     killer for the unpowered case, not a >= 40 dB broadband short.
   - Limiter: BAT85 (or another low-Vf small Schottky, such as BAT54/BAS70, which were not simulated) antiparallel pair at the SMA, short SMD leads,
     downstream of the relay. Not 1N5711 as the only protection (it does not clamp below +5 dBm at +7 in). With the relay
     open the pair adds <= 0.23 dB at 54 MHz.
   - If a hard <= +3 dBm at +20 dBm is required: add a 3-6 dB pad before the BAT85 pair, at the cost of 3-6 dB RX sensitivity, or
     use a two-stage design (not simulated).
   - Do not assume the limiter covers a TX-time switch fault at SWR 3 (+24 dBm at the SDR port); BAT85 only brings that to about +8 dBm.

## Uncertain parameters

- 1N5711 IS/RS (the datasheet table was scrambled in extraction); IS differs by 14x from the old models.lib. RS dominates the clamp. The real part and
  the temperature (27 C assumed) will move the numbers.
- 1N4148 set recalled from memory; not re-fetched.
- BAT85 model fetched through a summarising tool.
- Lead L = 1 nH, relay 50 mOhm + 5-20 nH, 1-2 pF open: as given, unmeasured. Relay-open C includes 10 nH in series (assumption).
- Sim 3: ideal cores, loss law assumed, no parasitics.
- Linear-superposition IM3 below the ngspice floor is the analytic memoryless model (it under-reads 1N4148/BAT85 where Cj/TT matter).
- Mismatch: the SDR input is modelled as pure 50 ohm resistive. A real SDR input with its own capacitance, filters and an LNA
  would change the 54 MHz return loss and the pulse peak.
- The 14 MHz CW results were not repeated at 1.8 or 54 MHz for the limiter transfer curve.

## Files

Netlists are generated inside the driver scripts; `limiter_cw.cir`, `limiter_ac.cir`, `relay_closed.cir` are standalone examples (run with `ngspice -b`). Run `python3 simXX.py` from this directory.
- Drivers: `common.py`, `models_rigiq.lib`, `sim1a_transfer.py`, `sim1b_sparams.py`, `sim1c_imd.py`, `sim1d_edge.py`, `sim1e_pad.py`,
  `sim2_relay.py`, `sim3_stack.py`
- Plots: `plot_1a_transfer.png`, `plot_1b_sparams.png`, `plot_1c_im3.png`, `plot_1d_edge.png`, `plot_2_relay_closed.png`,
  `plot_2_relay_open_combo.png`, `plot_3_stack.png`
- Raw results: `sim*_results.json`, `sim1a_summary.json`, `sim2_coupler.json`, `sim1d.log`, `sim3.log`
