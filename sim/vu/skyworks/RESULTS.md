# Skyworks / Infineon replacements for the HSMS-285x/286x positions (rig-iq rev 0.7)

**Updated [rev07 calculation and BAT15 check](REV07.md).** Use that report for the captured SC-79 detector, fitted BAT15-03W alternatives and new bench checks. The original part comparison below uses the legacy fit and normalized controls. The linked tables were regenerated [SIM] with ngspice 47. No measurement or survival qualification is implied.
All simulation numbers below are [SIM]. Component model inputs are [DS] or [EST] as marked in section 1.

## 0. Summary

| Position (spec ref) | Was | Recommended | LCSC | Package / wiring | Value change |
|---|---|---|---|---|---|
| Detector rectifier D_HF1, D_VU1 (7.4) | HSMS-2850 | **SMS7630-079LF** (single, SC-79) or **SMS7630-005LF** (series pair, one junction used) | C4468530 / C2936884 | SC-79: anode at N, cathode to OUT. SOT-23 -005LF: pin 1 (anode) to N, pin 3 (centre) to OUT, pin 2 not connected | Captured SC-79 with SMS7621, RX pin 74.38 mV, VU 0.633 / 0.523 / 0.534 W, HF 0.611 W at 14 MHz |
| Detector clamp D_HC1+D_HC2, D_VC1+D_VC2 (7.4) | HSMS-2860 pair | **SMS7621-005LF** | C74287 | SOT-23 series pair, **pins 1 and 2 tied together = antiparallel pair** between that node and pin 3: pin 1+2 to N, pin 3 to GND | none (see above). Do **not** use SMS7630 here (see 3.2) |
| RF3 clamp D_RF3A/B (9.3) | HSMS-286x antiparallel | **2 antiparallel pairs of BAT15-03W** (4 x SOD-323, all in parallel from RF3_IN to GND) | C5310874 (BAT15-03W E6327) | SOD-323 singles, two in each antiparallel pair | none; output at +29 dBm in: +10.2 ... +12.8 dBm (nominal), +13.0 ... +14.5 dBm with max-VF BAT15 (limit +20) |
| Fail-safe clamp D_FS1/D_FS2 (10.1) | HSMS-286x antiparallel | same as RF3 clamp (2 antiparallel BAT15-03W pairs); alternative **3 x SMS7621-005LF** (each wired as above) | C5310874 / C74287 | as above | none; SDR-port level with the relay closed (unpowered) at 450 MHz/+27.5 dBm: +10.6 dBm (BAT15) / +12.8 dBm (SMS7621) vs +15.0 dBm for the HSMS pair |
| Rejected | | SMS7630 as clamp (+21.3 dBm out, fails), SMS7621 single pair (+20.2 ... +20.6, fails by 0.2-0.6 dB), BAT62 (Rs ~120 ohm: +27.5 dBm, no clamping; D1 6 mV: unusable) | | | |

Caveats that matter (details in section 7):
* **LCSC stock is 0 for every part below as of 2026-12-07** (product pages exist, schema.org availability = OutOfStock). See `data/lcsc_check_2026-12-07.json`. The "C150863" you listed is **SMS7630-061 in an 0201 package, not SOD-323**.
* BAT15 and BAT62 have **no SPICE table in the Infineon datasheets**; their parameters are my fits to datasheet VF/CT points (low confidence for BAT62, moderate for BAT15). SMS7630/SMS7621/HSMS rows use the published SPICE tables.
* The HSMS 56 mV level is a normalization reference. The loaded comparator input is 74.38 mV in RX. See T2 and T4 for results at this pin.
* **HSMS-2850 abs max PIV is 2.0 V** (Broadcom datasheet, `ref/hsms285x.txt`); earlier notes used 3.8 V (that is the SPICE BV). D1 peak reverse is 0.53 / 0.66 V, so the baseline is still safe; SMS7630 (min VB 1 V @100 uA) sees 0.55 / 0.68 V: margin 1.5x.
* T6 compares temperature after normalization. See [rev07](REV07.md) for absolute thresholds and sensitivity.


## 1. Sources of parameters (full table T1 below)

| Item | Source (files in `ref/`) |
|---|---|
| SMS7630 (IS 5e-6, RS 20, N 1.05, TT 1e-11, CJO 0.14 pF, M 0.4, EG 0.69, XTI 2, FC 0.5, BV 2, IBV 1e-4, VJ 0.34) | Skyworks SMS7630-061 data sheet 201295H Table 3 (`ref/sms7630_061.pdf`, from LCSC C150863 datasheet) and Skyworks 200041AB Table 5 (`ref/lcsc_sms7621.pdf`, LCSC datasheet of SMS7621-005LF); identical values. Min VB 1 V @100 uA, CT 0.3 pF @0.15 V, VF 135-240 mV @1 mA, abs max VR = rated VB, IF 50 mA, PD 75 mW |
| SMS7621 (IS 4e-8, RS 12, N 1.05, TT 1e-11, CJO 0.10 pF, M 0.35, VJ 0.51, BV 3, IBV 1e-5) | Skyworks 200041AB Table 5. Min VB 2 V @10 uA, CT 0.25 pF @0 V, VF 260-320 mV @1 mA |
| Package inductance | Skyworks 200041AB Table 1: SOT-23 LS 1.5 nH, SC-79 0.7 nH, SOD-882 0.45 nH; SMS7630-061 0201: CP < 0.05 pF, LS < 0.2 nH |
| HSMS-2850 (IS 3e-6, RS 25, N 1.06, CJO 0.18, VJ 0.35, M 0.5, BV 3.8, IBV 3e-4) | Avago/Broadcom HSMS-285x data sheet (`ref/hsms285x.txt`, rs-online mirror). CT 0.30 pF typ (SOT-23), PIV 2.0 V |
| HSMS-2860 (IS 5e-8, RS 6, N 1.08, CJO 0.18, VJ 0.65, M 0.5, BV 7, IBV 1e-5) | HSMS-286x data sheet, as fetched in the earlier study (`../ref/hsms.txt`). CT 0.30 pF (SOT-23/143), PIV 4 V, theta-jc 500 C/W. No IF or PD abs max is given |
| BAT15 | Legacy fit retained for comparisons. See [rev07](REV07.md) for the BAT15-03W datasheet and updated fits. |
| BAT62 | Infineon BAT62 data sheet (`ref/bat62.pdf`): VR 40 V, VF 0.58 V typ @2 mA, CT 0.35 pF @0 V, R0 225 kohm, IF 20 mA. **No SPICE table**: fit from the IF(VF) and CT(VR) curves: IS 1.5e-8, N 1.1, RS 120 ohm (low confidence; the curve says ~0.42 V at 1 mA) |

Package model used for every part: lead inductance in series with each junction (value above), a package capacitance across each junction chosen so that the total at 0 V equals the datasheet CT (HSMS 0.12 pF, SMS7630-005 0.15, SMS7621-005 0.15, SMS7630-061 0.08, BAT15 0.05), plus 0.3 nH board via to ground in the clamp branch. The HSMS baseline is run with the same package assumptions (HSMS lead L is my assumption: the SOT-23 value of the Skyworks table).
Antiparallel pair from a **series-pair SOT-23** (HSMS-2862, SMS7621-005, SMS7630-005): tie pins 1 and 2; the two junctions then conduct in opposite directions between that node and pin 3. (This also means HSMS-2862, which the spec called "wrong", would have worked.) Pin numbering assumed standard SOT-23 (1, 2 bottom, 3 top centre; datasheet Table 1 symbol shows anode of D1 at the left foot, common node at the top, cathode of D2 at the right foot); check against Skyworks Figure 10 at capture.

## 2. Method and validation

* `det.py`: detector solved in ngspice by the forced-hold-node method: the hold node is forced to a voltage v_o, the mean D1 current I1(v_o) is measured in transient steady state, and the equilibrium is I1(v_o) = v_o / R_L (R_L 100 k, same condition as `t3_detector.vout_dc`). Source = tap Thevenin voltage sqrt(2 * 50 * P * 10^(C/10)) with C = -30.0 dB @144, -21.56 @430, -21.28 @450 (coupler, `../data/t1_final.json`), -21 dB for the HF tap.
* `clamp.py`: 50 ohm source (EMF 2 Vt), shunt antiparallel pair(s), 50 ohm load; fundamental and total power, peak current, dissipation, H3; small-signal IL by .ac; IM3 with two tones 0.5 MHz apart, tight tolerances, spline resampled.
* Validation of the updated operating point, power balance and mismatch case is in `test_rev07.py`. IM3 uses second-order Gear integration to avoid startup failures on ngspice 47. Treat very small intermodulation products as indicative only.
* Source/level assumptions kept from the earlier study: available powers up to +29 dBm at the RF3 and SDR nodes, 50 ohm source and load. The PE42540 port capacitance is not modelled.


## 3. (a) Detectors

### 3.1 What decides the trip point
At the node after R_S the diode path is: series R 2.2 k, antiparallel clamp (zero-bias shunt conductance 2 IS / (N VT)), D1 into 100 k. Two things matter: D1 sensitivity and **the clamp pair's zero-bias leakage**: SMS7630 has IS = 5 uA, so a pair is a 2.7 kohm shunt at zero signal and attenuates the node by about 5 dB.

### 3.2 Recommended combination (S3 = SMS7630 D1 + SMS7621 clamp)
* The S3 sweep uses the SOT-23 rectifier. T2 gives the absolute VU trip and a separate frequency comparison at its own normalized level.
* The captured SC-79 rectifier with the 510 Ω shunt trips at 0.610–0.617 W across the HF sweep [SIM].
* **D1 reverse peak** at 100 W/144 and 75 W/450: 0.55 / 0.68 V (limit: SMS7630 min VB 1 V @100 uA). HF 100 W: 0.63 V. Clamp node swing +-0.30 V.
* Do not use the normalized resistor choices as recommendations for the captured circuit.
* S4 retains the legacy BAT15 model. The updated hybrid option is covered in [rev07](REV07.md).
* SMS7630-061 (0201) as D1 instead of the SOT-23 -005LF changes nothing (S1b vs S1: +0.7 mV); the SC-79 single is in between.

### 3.3 Retune table and detector tables
See [generated tables](data/tables.md). T3 is a normalized comparison and T4 uses the loaded RX pin.

### 3.4 Comparison with the HSMS baseline in the same engine
The HSMS VU baseline at the loaded pin is 0.746 / 0.688 / 0.704 W at 144 / 430 / 450 MHz [SIM].

### 3.5 Temperature (indicative, T6)
T6 uses a separate reference for each variant at 27 °C. Use the fixed comparator pin sweeps in [rev07](REV07.md) to evaluate the captured detector.


## 4. (b) RF3 clamp (table T7, T8; plot `plots/s3_clamp.png`)

Requirement: power into the PE42540 RF3 port <= +20 dBm with up to +29 dBm available. Output (total power incl. harmonics) for +29 dBm in, per frequency 1.8 / 28 / 54 / 144 / 450 MHz:

| Clamp | 1.8 | 28 | 54 | 144 | 450 MHz | verdict |
|---|---|---|---|---|---|---|
| HSMS-2860 pair (baseline) | 16.7 | 16.7 | 16.7 | 16.9 | 18.1 | pass (450 MHz only 1.9 dB margin) |
| SMS7630-005LF pair | 21.3 | 21.3 | 21.3 | 21.3 | 21.4 | **fail** |
| SMS7621-005LF pair | 20.2 | 20.2 | 20.2 | 20.3 | 20.6 | **fail by 0.2-0.6 dB** |
| SMS7621-005LF, 2 pairs parallel | 16.6 | 16.6 | 16.6 | 16.7 | 17.0 | pass, 3.0 dB |
| SMS7621-005LF, 3 pairs parallel | 14.4 | 14.4 | 14.4 | 14.5 | 14.8 | pass, 5.2 dB |
| BAT15-03W pair | 13.6 | 13.7 | 13.7 | 14.2 | 16.8 | pass (450 MHz limited by 1.8 nH lead L) |
| **BAT15-03W, 2 pairs parallel** | 10.2 | 10.2 | 10.2 | 10.5 | 12.8 | pass, 7.2 dB; with max-VF/RS 5.5 ohm BAT15: 13.0 / 13.1 / 14.5 dBm at 1.8 / 144 / 450 |
| BAT62 pair | 27.5 | 27.5 | 27.5 | 27.5 | 27.5 | **no clamping** |

At +29 dBm the worst pair dissipation over the sweep is 144 mW for two parallel SMS7621 pairs and 80 mW for three. The legacy BAT15 model gives 79 mW per pair, branch peak 160 mA and positive mean 50 mA for two pairs. Each SMS7621 pair shares one package. Each BAT15 pair uses two packages. See T7 and the [current-sharing checks](REV07.md).
The output-power check alone does not qualify any bank for continuous or pulsed overload.

See T8 for the updated insertion loss and two-tone results.

## 5. (c) Fail-safe SDR-port clamp (T7-T9; same electrical problem as RF3)

The tables of section 4 apply unchanged (50 ohm source, shunt pair, 50 ohm SDR input), so the same ranking and the same parts. Additional items:
* **RX loss at 450 MHz from the pair's capacitance** (relay open contact 0.4 pF via 5 nH included, 0.0036 dB alone): HSMS 0.024 dB; SMS7621 1 pair 0.019, 2 pairs 0.045, 3 pairs 0.082 dB; BAT15 1 pair 0.027, 2 pairs 0.065 dB; SMS7630 0.102 dB. All negligible against the 1 dB budget; the SMS7630 figure is constant 0.08 dB at HF too.
* **Unpowered state** (NC relay closed, 5 nH + 50 mohm in parallel with the pair, T9) and the levels of spec 10.2 (HF +29, 144 MHz +20, 450 MHz +27.5 dBm available), level at the SMA, dBm (relay open / relay closed):

| Clamp | HF +29 (1.8 MHz) | HF +29 (54 MHz) | 144 MHz +20 | 450 MHz +27.5 |
|---|---|---|---|---|
| HSMS-2860 pair (baseline) | 16.7 / -21.4 | 16.7 / 5.5 | 10.3 / 4.6 | 16.8 / 15.0 |
| BAT15-03W 2 pairs | 10.2 / -21.4 | 10.2 / 4.9 | 5.8 / 3.4 | 11.7 / 10.6 |
| SMS7621-005LF 3 pairs | 14.4 / -21.4 | 14.4 / 5.4 | 8.5 / 4.3 | 13.6 / 12.8 |
| SMS7621-005LF 2 pairs | 16.6 / -21.4 | 16.6 / 5.5 | 10.0 / 4.5 | 15.8 / 14.6 |

The worst case at the SMA is about +10.6 dBm (BAT15 x4) to +15 dBm (HSMS baseline) at 450 MHz: still above an RSPdx-class abs max (about +10 dBm, EST in the spec; Q8 stays open), but the recommended replacement is 4 dB lower than the HSMS design.


## 6. Recommendation per position, with LCSC numbers

Verified on the LCSC product pages on 2026-12-07 (`data/lcsc_check_2026-12-07.json`; all **OutOfStock**, price per piece at qty 1-10 in USD in brackets):

| LCSC | MPN | Package (as listed) | Configuration | Note |
|---|---|---|---|---|
| C4468530 | SMS7630-079LF | SC-79 | single | $2.33. Preferred D1 if a single is wanted (LS 0.7 nH) |
| C2936884 | SMS7630-005LF | SOT-23 | series pair | $4.62. Use one junction (pin 1 anode, pin 3 cathode). Your listing |
| C150863 | SMS7630-061 | **0201** (not SOD-323) | single | $2.64. CP < 0.05 pF, LS < 0.2 nH; 0201 needs the right fab assembly line |
| C74287 | SMS7621-005LF | SOT-23 | series pair | $3.56 / $3.06 (10). Antiparallel pair with pins 1+2 tied. Your listing |
| C5310874 | BAT1503WE6327HTSA1 (BAT15-03W E6327) | SOD-323 | single | $0.54 / $0.43 (10). Two singles per antiparallel pair; no antiparallel BAT15-099 in SOT-143 found on LCSC |
| C5594985 | BAT62E6327 | SOT-143 | 2 independent | $0.32. Not recommended (see 4) |
| C4468492 | BAT15-099R | SOT-143-4 | listed as "2 pair common cathode"; Infineon's BAT15-099R is a cross-over ring | **not an antiparallel pair - do not use** |
| C150876 | SMS7621-079LF | SC-79 | single | $6.22; alternative for building clamp pairs from singles, expensive |

No LCSC listing for BAT15-099 / BAT15-098LRH (the antiparallel parts) turned up in my search; two singles are used instead. I did not check LCSC stock for BAT15-03W alternatives from other brands.

| Position | Part (LCSC) | Package | Value / wiring changes |
|---|---|---|---|
| **Detector D1** (D_HF1, D_VU1) | SMS7630-079LF (C4468530), or SMS7630-005LF (C2936884) | SC-79 / SOT-23 | Anode to N, cathode to OUT (verify SC-79 polarity against the Skyworks marking drawing). SOT-23 -005LF: pin 1 N, pin 3 OUT, pin 2 NC. See the loaded threshold study |
| **Detector clamp** (D_HC1/2, D_VC1/2) | SMS7621-005LF (C74287), one SOT-23 per detector | SOT-23 series pair | Tie pins 1 and 2 to N, pin 3 to GND (antiparallel). Not SMS7630 (zero-bias shunt), not BAT62. See [rev07](REV07.md) for the trip and alternatives. |
| **RF3 clamp** (D_RF3A/B) | 4 x BAT15-03W (C5310874) = 2 antiparallel pairs, at the PE42540 pin | 4 x SOD-323 | All four from RF3_IN to GND, two anode-up, two anode-down. Output <= +12.8 dBm (nominal) / +14.5 dBm (max-VF) at +29 dBm in; IL 0.04 dB @450. Alternative: 3 x SMS7621-005LF (pins 1+2 tied) = +14.8 dBm, package stress unresolved. **Not** one SMS7621 pair (+20.2 ... +20.6 dBm) and not SMS7630 (+21.3 dBm) |
| **Fail-safe clamp** (D_FS1/D_FS2) | same as RF3 clamp | same | Same wiring at J_SDR. 450 MHz RX loss 0.065 dB (BAT15 x4 with relay contact); SDR-port level with the relay closed at 450 MHz, +27.5 dBm: +10.6 dBm |

Do not substitute the SMS-only clamp option without verifying package dissipation.

Use the updated bench checks in [rev07](REV07.md).

## 7. What is simulated, datasheet, assumed

* **Datasheet, read by me:** SMS7630 and SMS7621 SPICE tables, VB/VF/CT/abs max/LS; HSMS-285x SPICE table, CT, PIV 2.0 V; HSMS-286x (earlier fetch); BAT15 and BAT62 electrical tables and curves; LCSC product pages.
* **Fitted:** BAT15 and BAT62 SPICE parameters; fit script is not separate - the derivation is in `models.py` comments and section 1 (BAT15: VF 1 mA and 10 mA give IS and RS; BAT62: by eye from the curves).
* **Assumed:** HSMS lead inductance 1.5 nH; package capacitances above; 0.3 nH board via; thermal resistance 500 C/W (SOT-23, from the HSMS data sheet, used also for SMS) and 690 C/W (BAT15, old datasheet); 50 ohm source/load at +29 dBm available (worst-case reflection); PE42540 port capacitance ignored; temperature model Is(T) only.
* **Not done:** no measurement; no transient survival (thermal time constant) analysis; no ESD; no layout parasitics beyond the 0.3 nH via; no BAT15-098LRH/099 (not on LCSC); LCSC stock of non-listed alternatives; no check of JLC "consigned parts" availability.
* The new SC-79 study is separate from the SOT-23 comparisons in T2–T6.

## 8. Files

Run `sh run_all.sh`. See [generated tables T1–T9](data/tables.md) and [rev07](REV07.md).
