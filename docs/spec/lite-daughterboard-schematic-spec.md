# rig-iq Lite / Lite-Wide receiver daughterboard: schematic specification (netlist level)

> **Coordinator decisions (2026-12-07), these override the text below where they differ:**
> - **A1 RF4 / Lite feed: accepted with a change.** The Lite input takes the PE42540 RFC output after the LNA, but NOT as a plain T with the SDR SMA:
>   use a small SPDT (or a 0 Ω option for the prototype) so the selected signal goes either to the SDR SMA (Switch / external SDR) or to the Lite input. RF4 stays terminated in 49.9 Ω.
> - **A2 detectors: accepted.** One detector output and one comparator per band, combined in hardware logic into the override (logical OR of TX on either band); keep the DNP 0 Ω R_TIE. Both FWD levels go to MCU ADC pins. The blank-MCU override invariant must hold.
> - **LPF bank (Lite open question 6): adopt six branches** — add a 160 m branch (f_c ≈2.3 MHz) and a 20–15 m branch (f_c ≈22.5 MHz) via a second mux pair, so 3f rejection is ≥ ~40 dB on every band. 7th-order Chebyshev kept.
> - Pin numbers marked unverified (PE42540, U10, 2.5 V LDO) must be taken from datasheets during schematic capture; HSMS-28xx parts are consigned to JLC.
> - **Fix round 1 (after the 2026-12-07 review):** J1 is a 2 x 12 **male pin header on the bottom side** (not a socket), mating a female socket on the main board (`lite-header-pinout.md`). Lite-Wide uses a 6th-order anti-alias filter of OPA2365 stages for fs = 1.92 MS/s (`sim/lite/wide_antialias.py`), replacing the OPA2356 and the placeholder of section 9.2. D_IN is SMS7621-005LF. Details: `kicad/rig-iq-lite/SCHEMATIC-REPORT.md`, "Fix round 1".


Status: DRAFT 1, 2026-12-07. Companion of `rev07-main-schematic-spec.md` (section 12 has the mating header). Authority: `plan/rev07-dual-band-plan.md` L1-L13. Written for a later KiCad-capture step.

## 0. Conventions and assumptions

Tags: **DS** read in a datasheet in this work; **DIST(2026-12-07)** distributor/LCSC listing seen that day; **SIM** from `sim/qsd/RESULTS.md` or from a script run in this work (`lpf*.py`, `mfb2.py`, scratchpad); **EST** estimate or recall, verify. "TBD" in an LCSC column = not verified (none invented). Package column gives body width where it was a past ordering issue (narrow vs wide SOIC).

* **B1** This is ONE PCB with two ADC footprints. **Lite** populates AK5552 (U5); **Lite-Wide** populates AD7380 (U6) and the Wide-variant passives (section 9). Both share the RF front end, LO and header.
* **B2** RF input: net `LITE_RF` from the main board U.FL `J_LITE_RF` (assumption A1 in the main file: it is a branch of the switch output after the optional LNA).
* **B3** The rev 0.6 netlist is not relevant here (the receiver is new). The QSD breadboard is not validated (plan P9), so every value in this file is preliminary and several are marked "bench".
* **B4** Single solid GND plane, no analog/digital split. Supplies: `+5V_L` (from the main board, 4.6-5.1 V after PTC/ferrite, EST), `3V3A`, `3V3D`.

## 1. Block diagram and signal chain

```
J2 U.FL LITE_RF -> PAD 6 dB (Pi) -> LPF_IN --[U1 half 1: 4:1 mux]--> LPF1/LPF2/LPF3/LPF6
      (cal tone injected at LPF_IN) --[U1 half 2: 4:1 mux]--> LPF_OUT -> (3 dB pad, DNP)
 -> C_IN 100 nF -> QSD_IN (1A of U2, bias 1.65 V)
 U2 (CBTLV3253): 1B1..1B4 -> 4 x 1.5 nF to Vref(1.65 V) -> 4 x [Cc 2.2 uF, MFB LPF, G = 10] (U3, U4 OPA2365)
 -> differential I (AIN1) and Q (AIN2) -> AK5552 U5  (or AD7380 U6 in Wide)
 LO: Si5351A U7 (25 MHz XTAL/TCXO) CLK0 -> divide-by-4 Johnson counter (U8, U9) -> U10 mux -> S1/S0 of U2
                                  CLK1 -> direct quadrature path (6 m, fallback) -> U10
                                  CLK2 -> calibration tone -> SW_CAL -> LPF_IN
 AK5552 MCLK from X2 24.576 MHz XO.   Link to main board over J1 (ADC_CLK, ADC_D0, ADC_D1, ADC_CS, I2C, selects).
```

Level plan (all calc, from `sim/qsd/RESULTS.md` conversion gain 1.73 as differential-out per source EMF):

| Quantity | Value | Tag |
|---|---|---|
| ADC full scale (AK5552) | 2.8 Vpp differential | DS |
| Chain gain QSD-out -> ADC | 10 (per-leg MFB, differential legs) | calc |
| Full scale at the QSD input | -17.7 dBm | SIM / calc |
| Level chain to the antenna (bypass LNA) | FS_ant = -17.7 + 21 (tap) + 6 (pad) + 1.7 (LPF + mux IL) = +11 dBm | calc |
| Level chain with LNA, gain 20 dB | FS_ant = -9 dBm | calc |
| Droop of the chain at 107 / 192 kHz | -0.40 / -1.4 dB (Tayloe -0.22/-0.65, MFB -0.01/-0.06, differential RC -0.17/-0.65) | calc |

## 2. Header J1 and RF input J2

J1: 2 x 12, 2.54 mm socket (mates the main board header; pin table is in the main file section 12 and must match exactly).

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1,2 | `+5V_L` | 3,4 | GND |
| 5,6 | `3V3A` | 7 | `3V3D` |
| 8 | GND | 9 | `ADC_CLK` |
| 10 | GND | 11 | `ADC_D0` |
| 12 | GND | 13 | `ADC_D1` |
| 14 | `ADC_CS` | 15 | `I2C_SCL` |
| 16 | `I2C_SDA` | 17 | `LPF_S0` |
| 18 | `LPF_S1` | 19 | `LNA_EN_LITE` (unused here, NC) |
| 20 | `LO_DIRECT` | 21 | `CAL_EN` |
| 22 | `ADC_PDN` | 23 | `LITE_ID` |
| 24 | GND | | |

`LITE_ID`: R_ID 10 k to GND = Lite (AK5552), 22 k = Lite-Wide (AD7380) [EST, main reads it on PC2].
J2: U.FL receptacle (Hirose U.FL-R-SMT-1 class, TBD LCSC), `LITE_RF` centre, GND shell.

## 3. Power on the daughterboard

### 3.1 Domains

| Net | Source | Loads |
|---|---|---|
| `3V3_QSD` | `3V3A` via FB1 (600 ohm, 0603) + 10 uF + 100 nF | U1, U2 (mux supply) |
| `3V3_LO` | `3V3A` via FB2 + 10 uF + 100 nF | U7 (Si5351 VDD, VDDO), U10, U11, U14 input |
| `3V3_ADC` | `3V3A` via FB3 + 10 uF + 100 nF | U5 TVDD, X2 XO, X1 TCXO option |
| `VCC25` | U14 TPS7A2025 (2.5 V, EST orderable name) from `3V3_LO` | U8, U9 |
| `AVDD_A` | boost+LDO (3.2) or direct link (3.3) | U5 AVDD, U3/U4 V+, bias divider, VREFH1 |
| `VREF_Q` (1.65 V) | 3V3_QSD divider R 10 k / 10 k + 10 uF + 100 nF | QSD input bias and sampling-cap return |
| `VBIAS` (about 2.5 V = 0.50 x AVDD) | AVDD_A divider 2 x 4.99 k 0.1 % + 10 uF + 100 nF | MFB + inputs, AK5552 input bias (DS: 0.49-0.51 x AVDD, external) |

Ferrite beads: Murata BLM18KG601SN1D class, 0603, TBD LCSC [EST].

### 3.2 5 V analog rail for the AK5552 (AVDD 4.5-5.5 V [DS])

**Decision: boost + LDO (option A)**, with a direct filtered link as a populate-either option B for A/B bench comparison.

Option A: `+5V_L` -> U12 TPS61023 boost to about 5.4 V -> U13 TPS7A2050 (5.0 V, 300 mA, 7 uVrms, PSRR 75 dB at 100 kHz and 45 dB at 1 MHz [DS SBVS338H]) -> LC (ferrite + 10 uF) -> `AVDD_A`. USB VBUS (4.75-5.25 V) minus PTC and ferrite is about 4.6-5.1 V, which is at the edge of the 4.5 V minimum; the boost removes the dependence. TPS61023 enters pass-through mode when VIN > VOUT [DS], so a charger at 5.4+ V does not break it.

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U12 | boost, VIN 0.5-5.5 V, 1 MHz PWM, auto PFM at light load | SOT-563 / DRL, 1.2 x 1.6 mm | TI TPS61023DRL (orderable suffix to confirm) | TBD | pins [DS]: 1 FB, 2 EN, 3 VIN, 4 GND, 5 SW, 6 VOUT. Vref 595 mV |
| L12 | 1 uH, Isat >= 3 A, DCR low | 2.5 x 2.0 mm class | TBD | TBD | DS typical 1 uH |
| C_B_IN | 10 uF X5R 10 V | 0805 | generic | TBD | CIN eff. 1 uF min |
| C_B_OUT | 2 x 10 uF X5R 10 V | 0805 | generic | TBD | COUT eff. 4-1000 uF [DS] |
| R_FB1 | 806 k 1 % | 0402 | generic | TBD | |
| R_FB2 | 100 k 1 % | 0402 | generic | TBD | VOUT = 0.595 x (1 + 806/100) = 5.39 V [calc] |
| R_EN | EN tied to VIN via 100 k | 0402 | generic | TBD | |
| U13 | LDO 5.0 V | SOT-23-5 DBV (body 1.6 mm) | TI TPS7A2050PDBVR | TBD | pins [DS]: 1 IN, 2 GND, 3 EN, 4 N/C, 5 OUT; CIN >= 1 uF, COUT 1-200 uF; dropout 145 mV at 300 mA |
| C_L5 | 10 uF X5R in + 10 uF out | 0805 | generic | TBD | |
| FB4 + C | 600 ohm bead + 10 uF + 100 nF | 0603/0805 | Murata BLM18KG601 class | TBD | AVDD_A post-filter |

Estimated AVDD load: AK5552 about 45 mA + 4 op-amp sections about 9 mA = about 55 mA [EST]. At 85 % boost efficiency the input draw is 5.4 x 0.055 / (0.85 x 5.0) = 70 mA [calc]. **Open issue:** PFM ripple and boost noise at light load; at the 55 mA load check whether TPS61023 stays in PWM (1 MHz) and measure ripple at `AVDD_A` (Q4).

Option B: DNP U12, L12, U13; fit `R_5V_LINK` (0 ohm) from `+5V_L` through FB4 + 100 uF + 10 uF to `AVDD_A`. No switching noise; AVDD tracks VBUS minus drops, with a risk of falling below 4.5 V under load.

### 3.3 2.5 V for the divider logic

| Ref | Value | Package | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U14 | 2.5 V LDO | SOT-23-5 DBV | TI TPS7A2025PDBVR | TBD | EST: orderable name by analogy with TPS7A2033/2050; verify the 2.5 V option exists |
| C | 2.2 uF in/out, 100 nF at each logic IC | 0603/0402 | generic | TBD | |

## 4. RF input, pad and LPF bank

### 4.1 6 dB input pad (kept)

Reasons to keep: it gives the LPF bank a defined 50 ohm source and absorbs the reactive mux and cable mismatch (return loss of a mismatched termination improves by 2 x 6 dB = 12 dB [calc]); after the LNA (20 dB gain) its noise cost is negligible; with the LNA bypassed (low bands) the system noise figure is already dominated by the 21 dB tap (system NF about 46 dB [EST]) and the band noise is above the receiver noise. Cost: 6 dB sensitivity.

Pi attenuator 6 dB (K = 2): R_shunt = Z0 (K+1)/(K-1) = 150 ohm, R_series = Z0 (K^2-1)/(2K) = 37.5 ohm [calc]. Fit E96: `R_P1` 150 (shunt at J2), `R_P2` 37.4 (series), `R_P3` 150 (shunt at LPF_IN), 0603 1 %, 0.1 W (input power is below 0 dBm in operation; protection discussion in 4.5). Bypass option: `R_PB` 0 ohm in parallel footprint with `R_P2` and R_P1/R_P3 not fitted (pad removed).

### 4.2 LPF bank (plan L7): topology and mux

Four branches, 7th-order Chebyshev 0.1 dB, 50 ohm, shunt-C at both ends. **The plan says 5th order; this spec uses 7th order** because the QSD responds at 3f and 5f of the LO (about 1/n amplitude, -9.5 dB at 3f) and 5th order only gives 6-15 dB at 3 x f_lo on the lower bands (script run, ideal parts, band edge 3 x f_lo): LPF1 -6.0 dB, LPF2 -14.7 dB, LPF3 -11.5 dB [SIM]. 7th order gives -15 / -30 / -25 dB with mux parasitics and finite Q [SIM].

Branch selection: U1 (SN74CBTLV3253, dual 4:1) half 1 selects the branch input, half 2 the branch output, both from the same `S1:S0` (`LPF_S1`, `LPF_S0` from the main board):

| `LPF_S1,S0` | A port = | Branch | Bands covered | f_c |
|---|---|---|---|---|
| 00 | B1 | LPF1 | 160 m, 80 m (1.8-4.0 MHz) | 4.5 MHz |
| 01 | B2 | LPF2 | 60, 40, 30 m (5.3-10.15 MHz) | 11.5 MHz |
| 10 | B3 | LPF3 | 20, 17, 15, 12, 10 m (14-29.7 MHz) | 32 MHz |
| 11 | B4 | LPF6 | 6 m (50-54 MHz) | 60 MHz |

Function table [DS SCDS039K]: OE L, S1 S0 = LL -> B1, LH -> B2, HL -> B3, HH -> B4. `/1OE` and `/2OE` tied to GND.

### 4.3 Values (computed in this work)

Method: Chebyshev 0.1 dB 7-element prototype g = 1.1812, 1.4228, 2.0967, 1.5734, 2.0967, 1.4228, 1.1812; C_k = g_k / (2 pi f_c Z0), L_k = g_k Z0 / (2 pi f_c); snapped to E24; mux modelled as 26 pF shunt at each end plus 6 ohm series each [SIM, capacitance from DS Cio(OFF): A port 20.5 pF, B port 5.5 pF; Cio(on) and the exact split are EST]; the 26 pF is absorbed into the end shunt capacitors. Inductor Q 40 (LPF1), 50 (LPF2), 60 (LPF3, LPF6) [EST]. Monte-Carlo: 300 runs, C +-2 %, L +-5 %, uniform. All numbers [SIM].

| Branch | Ideal (C1, L2, C3, L4, C5, L6, C7) | Snapped fit values | IL max in band (Q, mux Ron) | 3 x f_lo | 5 x f_lo | MC worst IL / worst 3f |
|---|---|---|---|---|---|---|
| LPF1 f_c 4.5 MHz | 835 pF, 2.52 uH, 1.48 nF, 2.78 uH, 1.48 nF, 2.52 uH, 835 pF | **C 820 pF, L 2.4 uH, C 1.5 nF, L 2.7 uH, C 1.5 nF, L 2.4 uH, C 820 pF** | 1.8 dB | 5.4 MHz: -15.0 dB | -58.5 dB | 1.97 dB / -12.4 dB |
| LPF2 f_c 11.5 MHz | 327 pF, 985 nH, 580 pF, 1.09 uH, 580 pF, 985 nH, 327 pF | **C 300 pF (mux absorbed), L 1.0 uH, C 560 pF, L 1.1 uH, C 560 pF, L 1.0 uH, C 300 pF** | 1.7 dB | 15.9 MHz: -30.0 dB | -68.9 dB | 1.75 dB / -27.8 dB |
| LPF3 f_c 32 MHz | 117.5 pF, 354 nH, 209 pF, 391 nH, 209 pF, 354 nH, 117.5 pF | **C 91 pF, L 360 nH, C 200 pF, L 390 nH, C 200 pF, L 360 nH, C 91 pF** | 1.7 dB | 42 MHz: -24.7 dB | -65.0 dB | 1.81 dB / -22.3 dB |
| LPF6 f_c 60 MHz | 62.7 pF, 189 nH, 111 pF, 209 nH, 111 pF, 189 nH, 62.7 pF | **C 36 pF, L 180 nH, C 110 pF, L 200 nH, C 110 pF, L 180 nH, C 36 pF** | 1.5 dB | 150 MHz: -72.9 dB | -105.9 dB | 1.64 dB / -71.5 dB |

The in-band IL of 1.5-1.8 dB is mostly the two mux Ron (about 12 ohm in series = about 1 dB) and inductor loss; it is acceptable because it sits before or after a high-NF chain (only the 4.5 MHz LPF matters when the LNA is bypassed).

Known weak points (open, Q7): **160 m**: 3 x 1.8-2.0 MHz = 5.4-6.0 MHz is inside LPF1's own transition (ripple-free ideal -6.0 dB, with parasitics -15 dB). A dedicated 160 m filter with f_c 2.3 MHz gives -69 dB there (7th order, ideal) at the cost of one more branch. **20 m**: -24.7 dB at 42 MHz; a 20/17/15 m filter f_c 22.5 MHz gives -53 dB at 42 MHz (ideal, 7th order) and a 12/10 m filter at 32 MHz gives -68 dB. Options (a 4:1 mux pair holds only four branches): fit a second CBTLV3253 pair `U1B` (DNP footprint) with `LPF1a` (160 m, f_c 2.3 MHz, values by the same script) and `LPF3a` (20-15 m, f_c 22.5 MHz); to be decided after the breadboard (Q7). Broadcast and TV signals inside 3f_lo bands are the practical risk.

### 4.4 Parts

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U1 | dual 4:1 FET mux/demux, 3.3 V | TSSOP-16 PW (body 4.4 mm wide, 5.0 mm long) | Nexperia 74CBTLV3253PW,118 | C546447 [DIST(2026-12-07)] | also TI SN74CBTLV3253PWR (C105246), Active; Nexperia SOIC-16 narrow 3.9 mm body `74CBTLV3253D,118` is C458759 (different footprint!) |
| L_1x .. L_6x | per table 4.3 | 0805 / 1008 for L >= 1 uH (ceramic-core wire-wound), 0603 for <= 390 nH | Coilcraft 0805CS / 1008CS (1-2.7 uH), Murata LQW18AN (<= 270 nH) and LQW2BA / Coilcraft 0603CS-xx for 360-390 nH | TBD | EST: wire-wound ceramic-core (no multilayer ferrite chips, plan L7); check SRF >= 5 x the highest passband frequency and Q at f_c |
| C_1x .. C_6x | per table 4.3 | 0603 (>= 100 pF) / 0402 (< 100 pF) | C0G 50 V, 2 % (1 % for LPF6) | TBD | |
| C_IN | 100 nF X7R | 0402 | generic | TBD | |
| R_PAD ... | per 4.1 | 0603 | generic | TBD | |
| R_3DB1..3 | 3 dB pad after the LPF: 292 / 17.6 / 292 ohm (shunt/series/shunt, E96 294 / 17.8 / 294) | 0603 | generic | TBD | DNP footprint, with 0 ohm bypass `R_3DBB`; [calc: K = 1.414, shunt = 50 x 2.414 / 0.414 = 291.6, series = 50 x 1.0 / 2.83 = 17.7] |

### 4.5 Input protection

Under a failed-isolation event the main board feeds `LITE_RF` up to about +7 dBm (unpowered PE42540 leakage, 100 W, SWR 3 [SIM]); after the pad this is about +1 dBm, 0.28 Vpk on a 1.65 V bias: inside the 0-3.3 V mux range. DNP footprint `D_IN1/D_IN2`: HSMS-286x antiparallel pair on `LPF_IN` (TBD LCSC) for a higher-energy event.

### 4.6 U1 net list

| Pin | Name | Net |
|---|---|---|
| 1 | /1OE | GND |
| 2 | S1 | `LPF_S1` |
| 3 | 1B4 | `LPF6_IN` |
| 4 | 1B3 | `LPF3_IN` |
| 5 | 1B2 | `LPF2_IN` |
| 6 | 1B1 | `LPF1_IN` |
| 7 | 1A | `LPF_IN` |
| 8 | GND | GND |
| 9 | 2A | `LPF_OUT` |
| 10 | 2B1 | `LPF1_OUT` |
| 11 | 2B2 | `LPF2_OUT` |
| 12 | 2B3 | `LPF3_OUT` |
| 13 | 2B4 | `LPF6_OUT` |
| 14 | S0 | `LPF_S0` |
| 15 | /2OE | GND |
| 16 | VCC | `3V3_QSD` |

Pin map from the DS pin table [DS SCDS039K]. 100 nF at VCC. The unselected branch ends float (off, 5.5 pF each).

## 5. QSD mixer (Tayloe detector)

### 5.1 Circuit

U2 = second SN74CBTLV3253PW. Common 1A = `QSD_IN` (from `C_IN`); 1B1..1B4 = sampling-cap nodes `P0, P1, P2, P3`. The second half (2A, 2B1-4) is unused: `/2OE` = VCC, `2A`, `2B*` tied to GND via 0 ohm DNP-able links (inputs of an off FET switch need no tie; pins left open is allowed but tie to GND per the usual rule).

| Item | Value | Calc / tag |
|---|---|---|
| Sampling caps C_S0..C_S3 | 1.5 nF C0G +-2 % (1 % reel-matched), 0603, 50 V, each from `Pk` to `VREF_Q` | |
| R_eff = 4 (Rs + Ron) | 4 x (50 + 7) = 228 ohm | calc; Ron 5 typ / 7 max at 3 V, 10 typ / 15 max at VI = 2.4 V [DS] |
| -3 dB corner 1/(2 pi R_eff C) | 465 kHz | calc |
| Droop at 107 / 192 kHz | -0.22 / -0.65 dB | calc |
| Conversion gain (differential out per source EMF) | about 1.73 | SIM |
| Raw image rejection | 35-45 dB (LO phase error dominates; keep < 1 degree = -41 dB) | SIM |
| Response to harmonics | about 1/n (3f only -9.5 dB): LPF bank needed | calc |
| Input bias | R3 10 k from `QSD_IN` to `VREF_Q` (1.65 V), C1 100 nF; `C_IN` 100 nF series | |

Phase mapping: Johnson counter state (Q1, Q2) -> (S1, S0) = 00 -> 10 -> 11 -> 01; the DS function table gives B1, B3, B4, B2 in that order. So the four samples are `B1 = 0 deg, B3 = 90 deg, B4 = 180 deg, B2 = 270 deg`: **I = P0(1B1) - P3(1B4)**, **Q = P2(1B3) - P1(1B2)** (sign convention of Q swapped if the opposite sideband appears; verified on the bench, Q3). A cold start can land in any of the four states, which rotates (I, Q) by a constant 90 degree multiple (a fixed phase factor, no spectral inversion); firmware identifies it with the calibration tone (Q8).

Mux timing risk [DS SCDS039K]: S -> A/B tpd 1-5.5 ns, ten 4 ns, tdis 5.5 ns, **no guaranteed break-before-make**. At 54 MHz the quarter period is 4.6 ns: adjacent caps may be briefly connected together. Bench-test the 6 m path (Q3); mitigation is a faster analog switch for 6 m or accepting the loss in image rejection (the DSP I/Q correction, plan L9, absorbs a static error).

U2 net list (same pin map as 4.6): 1 /1OE GND; 2 S1 `LO_S1`; 3 1B4 `P3`; 4 1B3 `P2`; 5 1B2 `P1`; 6 1B1 `P0`; 7 1A `QSD_IN`; 8 GND; 9 2A GND; 10 2B1 GND; 11 2B2 GND; 12 2B3 GND; 13 2B4 GND; 14 S0 `LO_S0`; 15 /2OE `3V3_QSD`; 16 VCC `3V3_QSD`.

### 5.2 Per-leg op-amp stage (4 legs, 2 x OPA2365)

Each of `P0..P3` goes through `Cc` 2.2 uF X7R 0603 (DC block, 0.85 V across it, corner 33 Hz with 2.2 k) into an inverting multiple-feedback (MFB) 2nd-order low-pass, gain 10, + input at `VBIAS` (2.5 V).

MFB transfer: H(s) = -(R3/R1) / [1 + s C2 (R2 + R3 + R2 R3/R1) + s^2 R2 R3 C1 C2], C1 from the R1/R2/R3 node to `VBIAS` (AC ground), C2 from the inverting input to the output.

| Ref | Value | Package | Note |
|---|---|---|---|
| R1 | 2.2 k 0.1 % | 0402 | input; loads the 1.5 nF node (about 1.8 dB lower for 1 k, 0.8 dB for 2.2 k [calc, EST]) |
| R2 | 1.0 k 1 % | 0402 | |
| R3 | 22 k 0.1 % | 0402 | gain 10 |
| C1 | 180 pF C0G | 0402 | |
| C2 | 7.5 pF C0G | 0402 | |
| U3, U4 | OPA2365AIDR dual, 50 MHz GBW, 2.2-5.5 V, rail-to-rail in/out | SOIC-8 **narrow, 3.9 mm body** | C130011 [DIST(2026-12-07)]; I channel legs P0, P3 on U3A/U3B, Q channel legs P2, P1 on U4A/U4B |

Design numbers [SIM, `mfb2.py`, finite-GBW nodal solution with A(s) = GBW/s]: with an ideal Butterworth fc = 450 kHz set (C1 360 pF, C2 15 pF) the finite 50 MHz GBW gives -7.4 dB at 450 kHz (GBW/(G fc) is only 11), so the capacitors are halved: **C1 180 pF, C2 7.5 pF** gives gain deviation 0.00 dB at 50 kHz, +0.01 dB at 107 kHz, -0.06 dB at 192 kHz, -0.51 dB at 300 kHz, -2.36 dB at 450 kHz, -13 dB at 1 MHz, -32 dB at 3 MHz, -53 dB at 10 MHz (relative to the 1 kHz gain). A 200 MHz GBW part would give a flatter result (-0.08 dB at 450 kHz for the 0.4x scaling), so a faster dual (OPA2354 / OPA2356 class, SOIC-8, TBD, EST) is the alternative if the OPA2365 shows peaking on the bench. Op-amp tolerance and the 7.5 pF capacitor (parasitic about 0.3 pF) shift this: tune C2 on the bench (Q4).

ADC input network per AKM application circuit [DS AK5552]: after each op-amp output: `R_AI` 10 ohm in series, `C_AIG` 100 pF C0G to GND (per leg), `C_AID` 15 nF C0G (1206, or PPS film) across AIN+/AIN-. Differential pole 1/(2 pi x 20 ohm x 15 nF /... ) = about 530 kHz [calc]. Output stability with the 7.5 nF effective load: the 10 ohm isolation resistor gives a zero at about 2 MHz; verify in ngspice (Q9).

Nets: `AIN1P` = U3A.OUT (leg P0) after R_AI; `AIN1N` = U3B.OUT (leg P3); `AIN2P` = U4A.OUT (leg P2); `AIN2N` = U4B.OUT (leg P1).
U3/U4 pin map (OPA2365 / standard SOIC-8 dual): 1 OUT_A, 2 IN-_A, 3 IN+_A, 4 V-, 5 IN+_B, 6 IN-_B, 7 OUT_B, 8 V+ [EST, standard dual-op-amp pinout; verify against the DS]. V+ = `AVDD_A`, V- = GND, 100 nF + 1 uF at each.

## 6. AK5552 ADC (Lite)

### 6.1 Part and configuration

AKM AK5552VN, 48-QFN 7 x 7 mm, exposed pad to AVSS [DS 015099871-E-03]; LCSC C2651617, stock thin and JLC Extended [DIST(2026-12-07)]. 32-bit, 768 kHz max, differential input, 2.8 Vpp full scale, Rin 10.4 kohm, PSRR 60 dB [DS].

Mode chosen: I2C control mode (I2C pin H, PSN pin L), master mode (MSN = H), PCM, 384 kHz. Clock: CKS3-0 = H, L, L, L gives MCLK 24.576 MHz (64 fs) for fs = 384 kHz [DS table 5 as extracted]; CKS3-0 = LLLL with MSN = H gives MCLK 24 MHz class (128 fs) for 108-216 kHz (the native 192 kHz mode for UAC2). BICK = 64 fs in non-TDM master mode (24.576 MHz at 384 kHz). A clock-mode change needs a reset (PDN low). Data: 32-bit (DIF1 = H), MSB-justified (DIF0 = L) [DS pin table: DIF0 L = MSB justified, H = I2S; DIF1 L = 24-bit, H = 32-bit]. In serial control mode the CKS/DIF/etc. are written through I2C registers; pins that are not driven are tied to defined levels (all digital inputs must not float [DS]).

### 6.2 Pin-to-net table

| Pin | Name | Net / connection |
|---|---|---|
| 1 | NC | AVSS (DS: NC connect to AVSS) |
| 2 | VREFL1 | AVSS |
| 3 | VREFH1 | `VREFH` node: 20 ohm from `AVDD_A`; 0.1 uF in parallel with 100 uF (tantalum/polymer/X5R) between VREFH1 and VREFL1 |
| 4 | AIN2N | `AIN2N` (leg P1) |
| 5 | AIN2P | `AIN2P` (leg P2) |
| 6 | AVDD | `AVDD_A` (4.5-5.5 V), 0.1 uF + 10 uF |
| 7 | AVSS | GND |
| 8-11 | TESTIN1-4 | AVSS |
| 12 | NC | AVSS |
| 13, 14 | TESTIN5, 6 | AVSS |
| 15 | TEST | DVSS (GND) |
| 16 | MCLK | `MCLK_24M` from X2, 33 ohm series |
| 17 | TVDD | `3V3_ADC` (3.0-3.6 V with LDOE = H), 0.1 uF + 10 uF |
| 18 | DVSS | GND |
| 19 | VDD18 | 4.7 uF + 0.1 uF to GND (internal 1.8 V LDO stabilisation) |
| 20 | PDN | `ADC_PDN` (from J1), 100 k pull-down to GND (held in reset at power-up) |
| 21, 22, 23 | PW0, PW1, PW2 | 10 k to `3V3_ADC` (H), all channels on [DS Table 11: HHH = ch1 and ch2 on, ODP = L]; in serial mode these may be overridden by the PW bits |
| 24 | MSN | 10 k to `3V3_ADC` (master) |
| 25 | BICK | `ADC_CLK` via 33 ohm (output, 24.576 MHz at fs = 384 kHz) |
| 26 | LRCK | `ADC_D1` via 33 ohm (output, fs = 384 kHz, captured as data by the main board) |
| 27 | TDMIN / DSDOR1 | GND (DVSS) |
| 28 | SDTO1 | `ADC_D0` via 33 ohm (I slot 1, Q slot 2) |
| 29 | TESTO1 | open (test pad) |
| 30 | OVF | test pad `OVF` (open to the main board; spare) |
| 31 | SDA (CKS0) | `I2C_SDA` |
| 32 | CAD0_I2C (CKS1) | 10 k to GND (address bit 0 = L) |
| 33 | SCL (CKS2) | `I2C_SCL` |
| 34 | CAD1 (CKS3) | 10 k to GND (address bit 1 = L) |
| 35 | SLOW | 10 k to GND (sharp roll-off, in serial mode set by register) |
| 36 | SD | 10 k to GND (normal delay) |
| 37 | DIF0 | 10 k to GND (MSB-justified) |
| 38 | DIF1 | 10 k to `3V3_ADC` (32-bit) |
| 39 | TDM0 | GND |
| 40 | TDM1 | GND |
| 41 | PSN / CAD0_SPI | GND (I2C control mode when I2C = H) |
| 42 | I2C | 10 k to `3V3_ADC` |
| 43 | DP | GND (PCM mode) |
| 44 | HPFE | 10 k to `3V3_ADC` (DC offset removal on) [EST] |
| 45 | LDOE | 10 k to `3V3_ADC` (internal 1.8 V LDO enabled, TVDD 3.0-3.6 V) |
| 46 | ODP | 10 k to GND |
| 47 | AIN1P | `AIN1P` (leg P0) |
| 48 | AIN1N | `AIN1N` (leg P3) |
| EP | | AVSS, via array |

Pin assignments from the DS pin table. Parallel-control fallback (no I2C): the same board with the strap set I2C = H, PSN = H, CKS3-0 = H, L, L, L, MSN = H, DIF1 = H, DIF0 = L, HPFE = H, ODP = L, PW = HHH needs pins 31-34 strapped; this changes pins 31-34 away from the I2C bus (not supported by the single board; only by rework).

Input bias: both ADC inputs must sit at 0.49-0.51 x AVDD [DS]; `VBIAS` = AVDD_A x 4.99k/(4.99k + 4.99k) = 0.500 x AVDD_A (0.1 % resistors give 0.5 % worst; plus the divider tracks AVDD_A) [calc].

MCLK source: X2 24.576 MHz XO, 3.3 V, 3225, +-25 ppm, low jitter, TBD (EST); the Si5351 has only three outputs (CLK0 divider/4f, CLK1 direct, CLK2 calibration tone), so it cannot also provide MCLK. X2 is always on; `PDN` low until MCLK is stable.

### 6.3 Parts (AK5552 group)

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U5 | 2-ch 32-bit delta-sigma ADC | QFN-48, 7 x 7 mm | AKM AK5552VN | C2651617 [DIST(2026-12-07)] | Lite only; thin stock, check lifecycle before ordering |
| X2 | 24.576 MHz XO | 3225 | TBD (e.g. SiTime/ Epson 3.3 V) | TBD | EST |
| C_VREFH | 100 uF (6.3 V X5R 1210 or polymer) + 0.1 uF | 1210 / 0402 | generic | TBD | DS application circuit |
| R_VREFH | 20 ohm 1 % | 0402 | generic | TBD | |
| R_STRAP | 10 k (14 pieces) | 0402 | generic | TBD | levels listed in 6.2 |
| R_SER | 33 ohm (4 pieces: BICK, LRCK, SDTO1, MCLK) | 0402 | generic | TBD | |

## 7. LO: Si5351A, divider, direct quadrature, select logic, calibration tone

### 7.1 Si5351A (U7) [DS Si5351 rev 1.3]

| Item | Value | Tag |
|---|---|---|
| Part | Silicon Labs Si5351A-B-GT (original) or MS5351M (pin- and register-compatible), 10-MSOP, body 3.0 mm | LCSC C529366 [DIST(2026-12-07)] |
| Pins | 1 VDD, 2 XA, 3 XB, 4 SCL, 5 SDA, 6 CLK2, 7 VDDO, 8 GND, 9 CLK1, 10 CLK0 | DS |
| Output range / duty | 2.5 kHz-200 MHz; duty 45-55 % below 160 MHz, 40-60 % above | DS |
| Period jitter | 70 ps pk-pk typ, 155 ps max (all outputs running) | DS |
| Phase offset | 7-bit, step = 1/4 VCO period (about 333 ps at 750 MHz) | DS |
| Crystal | 25 MHz, CL 8-10 pF using the internal 8-10 pF load option (no external caps) | DS: 25-27 MHz, CL 6-12 pF, internal 0/6/8/10 pF |
| I2C | address 0x60; SDA/SCL pull-ups on the main board (2.2 k to `3V3D`, 1 k minimum) | DS |
| TCXO option | drive XA through 0.1 uF with about 1 Vpp, XB floating [DS Fig 14] | DS |

Net list: VDD, VDDO = `3V3_LO` (100 nF + 10 uF each pin group); XA/XB = Y1 or X1 (below); SDA/SCL = `I2C_SDA/SCL`; CLK0 = `LO4F` (4 x f_lo, or f_lo in direct mode), CLK1 = `LO_I2` (f_lo, phase-shifted, direct mode), CLK2 = `CAL_CLK`. Output drive 4 mA; 33 ohm series at each output [EST].

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U7 | clock generator | MSOP-10 (3.0 mm) | Silicon Labs Si5351A-B-GT; alt MS5351M | C529366 | |
| Y1 | 25 MHz crystal, CL 10 pF, +-10 ppm | 3225 | TBD | TBD | EST |
| X1 | TCXO 25 MHz, 3225, clipped sine | 3225 (4-pad) | TBD (footprint compatible, DNP) | TBD | plan L10: plain crystal first, TCXO-compatible footprint |
| C_X1 | 100 nF series from TCXO output to XA | 0402 | generic | TBD | DNP unless X1 fitted |

Frequency plan (calc, from the DS rules: PLL 600-900 MHz, integer MS above 150 MHz):
* 4f mode: CLK0 = 4 x f_lo; f_lo 1.8-54 MHz gives 7.2-216 MHz. For f_lo = 54 MHz: 216 MHz = PLL 864 MHz / 4 (integer MS, PLL ratio 34.56 fractional). **216 MHz is above the 200 MHz spec: bench open item (Q1).**
* Direct quadrature (fallback and 6 m): CLK0 = f_lo, CLK1 = f_lo with phase offset = MS divider integer N (phase step 1/4 VCO period: 90 degrees of the output period is exactly N steps when N is an integer), VCO = N x f_lo in 600-900 MHz. At 54 MHz: N = 16, VCO 864 MHz, offset register = 16. Works above about 4.7 MHz (N <= 127 at VCO 600 MHz). The direction of the phase delay must be confirmed (S0 = S1 delayed by 90 degrees).

### 7.2 Divide-by-4 Johnson counter (4f -> quadrature)

Chosen: **U8 = TI SN74AUC2G79** (dual positive-edge D flip-flop, Q only, single die) plus **U9 = TI SN74AUC1G04** (inverter) in the Q2 -> D1 feedback path, VCC = 2.5 V (`VCC25`).

Rejected (datasheet checks): SN74AUP2G79 (fclock 260 MHz min at 3.3 V but no /Q: the inverter loop is too slow); NC7SV74A (fMAX 200 MHz at 3.0-3.6 V, below 216 MHz); SN74LVC2G74 (175 MHz); SN74AUP1G74 (90 MHz) [DS].

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U8 | dual D flip-flop | VSSOP-8 DCU (body 2.0 mm) or SSOP-8 DCT (2.8 mm) | TI SN74AUC2G79DCUR or DCTR | DCTR: C2677827 [DIST(2026-12-07), JLC listing]; DCUR not found | choose DCT if DCU is unavailable (different footprint, pick at capture) |
| U9 | inverter | SOT-23-5 DBV (1.6 mm) or SC-70-5 DCK (1.25 mm) | TI SN74AUC1G04DBVR / DCKR | TBD | Cpd 14-19 pF [DS] |

U8 pin-to-net (8-pin): 1 1CLK `LO4F`; 2 1D `NQ2` (inverter output); 3 2Q `Q2`; 4 GND; 5 2CLK `LO4F`; 6 2D `Q1`; 7 1Q `Q1`; 8 VCC `VCC25` [pin table DS]. U9 (DBV): 1 NC (GND), 2 A `Q2`, 3 GND, 4 Y `NQ2`, 5 VCC `VCC25`.

Sequence (Q1, Q2): 00 -> 10 -> 11 -> 01 -> 00: Gray code, all four states legal (no lock-up state).

Timing check at 216 MHz (T = 4.63 ns) [DS, VCC = 2.5 V +-0.2 V]: fclock >= 275 MHz; tpd CLK -> Q 0.3-1.3 ns (CL 15 pF); tsu 0.5 ns; th 0.1 ns; inverter tpd max about 1.6 ns. Loop: 1.3 + 1.6 + 0.5 = 3.4 ns < 4.63 ns, margin 1.2 ns [calc].
Power: Cpd for the FF 1.1-2.7 pF [DS]; dynamic power dominated by load: P = C V^2 f: 5 pF x 2.5^2 x 54 MHz = 1.7 mW per output; inverter Cpd 16 pF x 6.25 x 54 MHz = 5.4 mW [calc]. Total divider supply current under 10 mA at 2.5 V (earlier rough 27 mW per FF was an overestimate).
Inputs: Si5351 CLK0 at 3.3 V into U8 inputs: DS absolute maximum is 3.6 V on inputs [DS], so 3.3 V is allowed, with 33 ohm series at the source to damp overshoot. Outputs: VOH >= VCC - 0.1 V = 2.4 V, above U10's VIH (2.0 V at 3.3 V supply) [DS].
Skew budget: FF clock-to-Q mismatch 0.1 ns = 1.9 degrees at 54 MHz [calc]; U10 mux channel mismatch EST 0.1-0.2 ns; total up to 0.2-0.3 ns = 4-6 degrees = about -30 dB raw image rejection [calc, 20 log (2/epsilon)]; corrected by DSP and calibration tone (L9). Route Q1 and Q2 with equal length and load.

### 7.3 Select logic U10 and the direct path

U10 = dual 2:1 multiplexer 74LVC2G157 class (VSSOP-8, body 2.0 mm; TI SN74LVC2G157DCU, TBD LCSC; pin numbers per DS, not captured here), VCC = `3V3_LO`. Sel = `LO_DIRECT` (from J1). Channel 1: A = `Q1`, B = `LO_I1` (CLK0 direct, via 33 ohm); channel 2: A = `Q2`, B = `LO_I2` (CLK1 direct, phase offset 90 degrees). Outputs `LO_S1`, `LO_S0` go to U2 S1, S0. `LO_DIRECT` low = divider, high = direct. In direct mode CLK0 still drives U8 (idle, ignored).

### 7.4 Calibration tone (L9)

Si5351 CLK2 (`CAL_CLK`, square 3.3 V, frequency f_lo + about 20 kHz, different MS divider on the shared PLL) -> `R_CAL` 330 k -> `SW_CAL` (SN74LVC1G66 SPST analog switch, SC-70-5 DCK 1.25 mm, TBD LCSC; pins A 1, B 2, GND 3, C 4, VCC 5 [EST]; control `CAL_EN`, VCC `3V3_LO`) -> `LPF_IN` (injected after the pad, ahead of the LPF, so tone harmonics are filtered).
Level: square wave 3.3 Vpp has a fundamental of (4/pi) x 1.65 = 2.1 Vpk; divided by 330 k + 50 ohm into 50 ohm: 2.1 x 50 / 330k = 0.32 mVpk, P = (0.32e-3)^2 / (2 x 50) = 1.0e-9 W = -60 dBm [calc]. A second harmonic path exists through the Si5351 pin capacitance: bench check that the tone is below the real band noise when `CAL_EN` is low.

## 8. J1 / J2 net summary for the daughterboard

Everything crosses J1 as listed in section 2; the 33 ohm series resistors on `ADC_CLK`, `ADC_D0`, `ADC_D1` are at the source (U5). Keep BICK and SDTO equal length (within 5 mm) and referenced to solid GND.

## 9. Lite-Wide variant (AD7380)

Decision: **same PCB, second ADC footprint**, population variant "Wide" (plan L3: AD7380, +-500 kHz span, external anti-alias only 40-45 dB). Not populated on Lite; U5 not populated on Wide. Everything below is preliminary (values EST, a later SKU).

### 9.1 AD7380 (U6): LFCSP-16, 3 x 3 mm, LCSC C578426 [DS, DIST(2026-12-07)]

Dual simultaneous-sampling 16-bit SAR, 4 MSPS; VCC 3.0-3.6 V (1 uF); VLOGIC 1.65-3.6 V; internal reference 2.5 V; input common mode VREF/2 = 1.25 V; SCLK min period 12.5 ns; 16 SCLK per conversion per lane [DS].

| Pin | Name | Net |
|---|---|---|
| 1 | GND | GND |
| 2 | VLOGIC | `3V3_ADC`, 1 uF |
| 3 | REGCAP | 1 uF to GND |
| 4 | VCC | `3V3_ADC` (from `3V3A`), 1 uF + 100 nF |
| 5 | AINB- | `W_BN` |
| 6 | AINB+ | `W_BP` |
| 7 | AINA- | `W_AN` |
| 8 | AINA+ | `W_AP` |
| 9 | REFCAP | 0.1 uF to GND |
| 10 | GND | GND |
| 11 | REFIO | 1 uF to GND |
| 12 | CS | `ADC_CS` |
| 13 | SDOA | `ADC_D0` via 33 ohm |
| 14 | SDOB / ALERT | `ADC_D1` via 33 ohm |
| 15 | SDI | GND (default configuration; EST: DS requires a defined level) |
| 16 | SCLK | `ADC_CLK` (input from the main board, SPI master) |
| EP | | GND |

Input network per DS example: 33 ohm per leg, C1 68 pF per leg to GND, C2 330 pF differential [DS; corner about 7 MHz, calc].

### 9.2 Differences in the analogue path for Wide

| Item | Lite (AK5552) | Wide (AD7380) |
|---|---|---|
| Sampling caps | 1.5 nF | 560 pF (QSD corner 1/(2 pi 228 x 560 pF) = 1.25 MHz [calc]) |
| MFB stage | G = 10, C1 180 pF, C2 7.5 pF (corner about 500 kHz) | G = 4, R1 2.2 k, R3 8.8 k -> E96 8.87 k, R2 1.0 k, C1 about 150 pF, C2 about 3 pF scaled for fc about 1.5 MHz (EST; needs a faster op-amp, OPA2354-class, 250 MHz, TBD) |
| Anti-alias filter | 2nd order + AKM input network | extra 2nd-order section footprints (DNP on Lite) in front of the ADC, for the 40-45 dB target |
| Bias | `VBIAS` = 0.50 x AVDD (2.5 V) | `VCM_W` = 1.25 V: divider 8.2 k / 5.1 k from `3V3_ADC` = 1.27 V, or buffered from REFIO (EST) |
| Op-amp rail | `AVDD_A` 5.0 V | `3V3_ADC`; the boost/LDO is not fitted |
| Link | AK5552 master, BICK 24.576 MHz | MCU SPI1 master (SCK on PA5), CS pulse at the sample rate from a timer pin |
| Full scale at the QSD input | -17.7 dBm | about -4.9 dBm at G = 4 and 2.5 Vpk differential [calc] |
| Link rate | 2 x 32 bit at 384 kHz | 2 x 16 bit at about 1 MSPS: 4 MB/s (USB HS bulk) [calc] |

Shared nets: `ADC_CLK`, `ADC_D0`, `ADC_D1`, `ADC_CS`, `ADC_PDN` (unused on Wide), I2C (Si5351 only).
`LITE_ID` resistor 22 k identifies Wide.

## 10. Test points and layout notes

TPs: `AVDD_A`, `VBIAS`, `VREF_Q`, `LO4F` (via 1 k from U7), `LO_S1`, `LO_S0`, `QSD_IN`, `P0`, `AIN1P`, `AIN1N`, `MCLK_24M`, `BICK`, `OVF`, GND x3.
Layout rules (EST): keep LPF inductors orthogonal and separated by at least 2 x body width, ground vias around each inductor, no ground cut between the branches, the QSD sampling caps within 5 mm of U2 and their return to `VREF_Q` through a local plane via, the MFB resistors close to the op-amps, and the Si5351 / divider / mux clock traces away from the RF input and the op-amp inputs; the AK5552 analogue side over solid ground, digital I/O only on the TVDD side.

## 11. Full parts table summary (verified LCSC only)

| Part | LCSC | Note |
|---|---|---|
| SN74CBTLV3253 (Nexperia PW,118 / TI PWR / Nexperia D,118) | C546447 / C105246 / C458759 | TSSOP-16 4.4 mm / TSSOP-16 / SOIC-16 narrow 3.9 mm |
| OPA2365AIDR | C130011 | SOIC-8 narrow 3.9 mm |
| AK5552VN | C2651617 | thin stock, Extended |
| AD7380 | C578426 | Wide |
| Si5351A-B-GT | C529366 | |
| SN74AUC2G79DCTR | C2677827 | JLC listing |
| BAT54C,215 (main board) | C37704 | |
| All other parts | TBD | no listing verified |

## 12. Open questions (bench or datasheet needed)

| # | Question | Plan / closure |
|---|---|---|
| Q1 | **Si5351A and MS5351M at 216 MHz** (4f mode for 6 m, out of the 200 MHz spec); fallback = direct quadrature N = 16 | `tools/pico/si5351_test.py`, RSPdx; note the highest clean frequency |
| Q2 | HF strip at 450 MHz (main file Q2) | NanoVNA-H |
| Q3 | **QSD breadboard**: CBTLV3253 at 54 MHz (no break-before-make), Ron at 2.4 V, image rejection raw, conversion gain 1.73 | breadboard; faster mux if needed |
| Q4 | **AK5552 at 384 kHz**: master-mode clocks (CKS = HLLL), noise of boost + LDO AVDD, the MFB tuning (C2 7.5 pF), SPI-slave capture at 24.576 MHz BICK on CH32V305 | dev-board test (TODO item), scope AVDD ripple, A/B with option B |
| Q5 | Option A vs B 5 V rail (PFM ripple at 55 mA) | measurement |
| Q6 | 6 dB pad kept or removed; NF numbers | NF measurement with and without |
| Q7 | LPF bank weak points: 160 m and 20 m 3f rejection; second mux pair | ngspice Monte-Carlo with real inductor S-parameters |
| Q8 | Johnson counter start-up rotation (4 states) and U10 mux skew | calibration tone detection; measure |
| Q9 | MFB stability with 10 ohm / 100 pF / 15 nF load; OPA2365 vs 200 MHz GBW dual | ngspice + bench |
| Q10 | AD7380: SDI handling, VCM source, op-amp choice | Wide bring-up |
| Q11 | LCSC numbers TBD for all other parts; AUC2G79DCU listing | BOM step |
| Q12 | U1 Cio(on) and total shunt capacitance at the filter ends (assumed 26 pF) | S-parameter measurement of a mux in a coupon |

## 13. Summary of main choices

* Chain: 6 dB Pi pad -> four 7th-order Chebyshev branches (4.5 / 11.5 / 32 / 60 MHz) through SN74CBTLV3253 -> CBTLV3253 Tayloe detector with 1.5 nF caps -> four MFB stages (OPA2365, G = 10, fc about 500 kHz) -> AK5552 at 384 kHz (I2C mode, master, MCLK 24.576 MHz XO).
* AVDD 5 V from a TPS61023 boost to 5.39 V plus TPS7A2050; direct filtered VBUS link as option B.
* LO: Si5351A with 4f -> Johnson counter SN74AUC2G79 + SN74AUC1G04 at 2.5 V (loop margin 1.2 ns at 216 MHz); direct quadrature (CLK0/CLK1, phase = N) for 6 m / fallback via a 2:1 mux; CLK2 as a -60 dBm calibration tone through 330 k and a switch.
* Lite-Wide: same board, AD7380 footprint and a variant table (560 pF caps, G = 4, faster op-amp, SPI master).
* Open: 216 MHz Si5351, QSD at 54 MHz, AK5552 at 384 kHz and link capture, LPF 3f margins on 160 m and 20 m, all TBD LCSC numbers.
