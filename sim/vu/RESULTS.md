# rig-iq rev 0.7 — VHF/UHF strip design study

Scope: coupler, diplexer, TX detector, fail-safe, HF-strip-at-VHF, PE42540 at 450 MHz.
Everything here is **closed-form / quasi-static / lumped-model simulation plus datasheet numbers**.
openEMS could not be installed (`apt-get install openems python3-openems`: no candidate; pip: no distribution),
so **no 3-D EM check was done**. Cross-section fields were solved with my own 2-D finite-integration solver
(`fdsolver.py`, validated against Hammerstad–Jensen: Z0 within 1–2 % for w/h = 1.2–3.8, see `python3 fdsolver.py`).
Nothing here was measured. Nothing was committed or pushed.

Key numbers in machine-readable form: `data/key_numbers.json` (plus one JSON per task in `data/`).

## 0. Summary table

| # | Item | Result | Basis |
|---|------|--------|-------|
| 1 | Coupler (recommended) | coupled microstrip L1/L2, **w 0.337 mm, gap 0.35 mm, length 41 mm**, + **2 × 0.2 pF C0G (≥200 V, 0402) bridging the two lines at each end** | quasi-static even/odd model, 2-D FD solver |
| 1 | Coupling | −30.0 dB @144, −29.8 @148; −21.7…−21.3 dB over 420–450 (limit −18 OK) | model |
| 1 | Through IL / RL | 0.054 dB @144, 0.154 dB @450 (0.14–0.18 over roughness 0–4 µm); RL > 34 dB 100–460 MHz (ideal ports, no launches) | model |
| 1 | Directivity | plain microstrip **8–11 dB**; with 0.2 pF bridges **≈30 dB nominal, 20–25 dB at ±25 % C**, 16 dB at ±50 % | model |
| 1 | 100 W | 100 V pk (150 V at VSWR 3); 0.8 W conductor loss @144 (ΔT ≈ 10 K), 1.2 W @450/75 W (ΔT ≈ 16 K) | model + thermal assumption |
| 2 | Diplexer | LPF 5-pole Chebyshev: L 150/220/150 nH, C 68/68 pF; HPF 5-pole: C 24/15/24 pF, L 47/47 nH | MNA simulation |
| 2 | Diplexer perf. (0603 parasitics) | HF branch IL ≤ 0.45 dB (1.8–54), RL ≥ 17 dB; VU branch IL ≤ 0.39 dB (144–450), RL ≥ 19.6 dB; port rejection ≥ 46 dB (HF port @144–450), ≥ 43 dB (VU port @1.8–54) | simulation, assumed coil Q 50 |
| 3 | TX detector | HSMS-2850 rectifier + 2.2 kΩ series + antiparallel HSMS-2860 clamp; trips 0.50 W @144, 0.42–0.43 W @430/450 | large-signal model |
| 3 | VU termination | 49.9 Ω 2512 (≥1 W), L2 cut-out under pads; needs to absorb 0.1 W @144, 0.56 W @450 | datasheet-class parasitics (estimate) |
| 3 | Diode-OR | works as a shared hold node; HF branch needs a 2.2 kΩ/510 Ω divider to equalise 0.5 W output | model |
| 4 | BAT85 pair | **unusable above ~100 MHz**: 1.3 dB @144, ≈7 dB @450 | datasheet Cd + model |
| 4 | Recommended clamp | antiparallel **HSMS-286x** (2× HSMS-2860 or HSMS-2865/286K): IL < 0.02 dB 1.8–450 MHz | model + datasheet |
| 4 | Relay shunt (5 nH) | −50 dB @1.8, −23 @54, **−15 @144, −6 @450 MHz** | closed form |
| 5 | HF strip 1.8–450 MHz | nominal IL 0.26 dB / RL 16 dB @450 (range 0.13–0.71 dB; 2.9 dB if the ferrite is a lossy sleeve at VHF) — **estimate** | lumped estimate |
| 6 | PE42540 @450 MHz | IL ≈ 0.65 dB, isolation ≈ 80 dB (read from datasheet graphs; no tabulated 450 MHz row) | datasheet |

### Things the study turned up that need a decision before layout

1. **PE42540 unselected-port limit.** The part is *absorptive*; Pmax into the internal termination is **20 dBm (abs. max, 6 MHz–8 GHz)**. In TX with a poor antenna the reflected wave reaches the SDR-tap port at +23 dBm (HF, VSWR 3) … +29 dBm (HF, open/short), +14…+20 dBm at 144, +21…+27.5 dBm at 450 MHz (Section 4). If RF3 is the unselected port while the detector has isolated the SDR, RF3 is over its rating unless something upstream (pad ≥ 10 dB, or a clamp/limiter before the switch) already limits it. I do not know whether rev 0.6 has such a pad — please check; this applies to the existing HF strip too.
2. **A plain microstrip coupler at −30 dB has only 8–11 dB directivity** (even/odd velocity mismatch, ε_eff 3.6 vs 3.1). The cheap fix is the bridging capacitor, but it is a tuned fix.
3. **BAT85 is not a VHF/UHF part** (Cd ≤ 10 pF @1 V per datasheet → > 6 dB loss at 450 MHz). Replace by HSMS-286x.
4. **The NC relay shunt protects almost nothing at UHF** (−6 dB). Protection at 144/450 MHz rests on the PE42540 isolation + clamp + the detector.
5. **Direct-connected detector diodes die at 100 W**: reverse voltage 6 V (144/100 W) and 15 V (450/75 W) vs. SMS7630 1 V, HSMS-285x/286x 4 V abs. max. A series R + clamp pair is required (or a ≥ 30 V diode, which has ≥ 1.6 pF).
6. **FM broadcast (88–108 MHz) is attenuated only 2–9 dB by the HPF branch** (and by 3 dB of coupler slope); a notch or a higher HPF edge may be wanted.
7. SMS7630-079LF is listed **obsolete** on DigiKey (Peak reverse 1 V there); avoid it for new designs.

---

## 1. VHF/UHF coupler

**Stack used.** 4-layer JLC04161H-7628: L1–L2 prepreg h = 0.2104 mm, εr = 4.4, tan δ = 0.0168 (both at 1 GHz).
Sources: εr and Df from the JLC materials table reproduced at docs.jitx.com (jitxlib.jlcpcb.materials); outer copper 1.6 mil (40.6 µm), soldermask εr 3.8, mask thickness 1.2 mil on laminate / 0.6 mil on copper from the JLCPCB impedance-calculator guide.
**h = 0.2104 mm is from the brief/my memory, not re-verified** (the JLC pages I could fetch did not state it in text).
Grid-snapped to 0.2112 mm in the solver. The solver gives a 50 Ω single line at **w = 0.340 mm** with mask.
Copper roughness 2 µm rms assumed (Hammerstad factor), conductor loss by Wheeler incremental-inductance rule from the FD solver (check: 1.2 dB/m at 450 MHz, smooth Cu, w = 0.37 mm).

**Model.** Even/odd-mode data (Ze, Zo, ε_eff,e, ε_eff,o) from the 2-D solver, quasi-static (no dispersion; h ≪ λ). Coupler S-parameters from even/odd 2-ports with complex γ (conductor + dielectric loss), ports ideal 50 Ω (coupled and isolated port both 50 Ω). Bridging capacitor between the lines at each end appears as 2·Cc shunt in the odd mode only. Scripts: `fdsolver.py`, `t1_sweep.py`, `t1_coupler.py`, `t1_fixes.py`, `t1_joint.py`, `t1_refine.py`, `t1_final.py`.

**Coupling coefficient and gap** (`plots/t1_comp_and_k.png`, `plots/t1_k_vs_gap.png`)

| gap [mm] | w for 50 Ω [mm] | k = (Ze−Zo)/(Ze+Zo) | ε_eff even / odd |
|---|---|---|---|
| 0.20 | 0.323 | 0.179 | 3.61 / 3.07 |
| 0.25 | 0.331 | 0.143 | 3.61 / 3.10 |
| 0.30 | 0.335 | 0.117 | 3.61 / 3.12 |
| 0.40 | 0.340 | 0.085 | 3.60 / 3.16 |
| 0.50 | 0.342 | 0.063 | 3.58 / 3.20 |

**Why directivity is poor.** For a weakly coupled backward coupler |S31| ≈ k·θ but the leakage |S41| ≈ Δθ/2 does not scale with k, so D ≈ 20·log(2k/Δ) with Δ ≈ (√ε_e − √ε_o)/(√ε_e + √ε_o) ≈ 0.035. At k ≈ 0.1 that is ≈ 10 dB, as computed.

**Options at gap 0.35 mm** (length re-solved to hit −30.0 dB @144 MHz in every case; `plots/t1_coupler.png`)

| variant | length | D min over 144–148 & 420–450 | IL @450 | C @450 |
|---|---|---|---|---|
| plain microstrip | 57.6 mm | **7.9 dB** | 0.203 dB | −21.6 dB |
| **bridging C 0.2 pF per end** | **41.2 mm** | **29.6 dB** (D 29.6 @144, 31.2 @450) | **0.154 dB** | −21.3 dB |
|  … Cc −25 % / +25 % (L fixed) | | 24.8 / 20.3 dB | | |
|  … Cc ±50 % | | 16.7 / 16.2 dB | | |
| wiggly line (odd path +7.2 %) | 55.7 mm | 43 dB ideal, **22 dB at ±20 % path error** | ≈ 0.20 dB | |
| asymmetric stripline on L2 (0.5 oz), gap 0.20 | 25.5 mm, w 0.248 | 36.5 dB | 0.125 dB* | |
| asymmetric stripline on L2, gap 0.25 | 32.0 mm, w 0.254 | 37.4 dB | 0.144 dB* | |

\* stripline loss without roughness and with t = 20 µm assumed, so optimistic (≈ +20 %).

Conclusions:
* The capacitive compensation works and also **shortens** the coupler (the bridge itself couples). The directivity peak is narrow: the D-vs-Cc curve (`t1_comp_and_k.png`) has its peak at ≈ 0.2 pF for gap 0.35 and falls to ~16 dB at ±50 %. A 0.2 pF C0G has ±0.05 pF tolerance (±25 %), so plan on **≈ 20–25 dB**; put 0402 footprints for 0.1/0.2/0.3 pF and pick by NanoVNA (S41 vs S31). Stuffing 0.1/0.2/0.3 pF (length fixed) moves the through IL @450 by only 0.146/0.154/0.165 dB and the coupling @144 by −31.3/−30.0/−28.9 dB, so the choice is made on directivity.
* The capacitor sees up to 150 V pk across its 0.35 mm gap: it must be an **0402 C0G rated ≥ 200 V** (e.g. a Murata GQM15-type HV part — from memory, verify); 0201 parts (25–50 V) are not acceptable.
* Wiggly line is the best on paper but needs a 7 % odd-path match to ±1.5 %: not realistic on this stack.
* Stripline on L2 gives D ≈ 35+ dB with no tuning and half the length, **but** it needs L1→L2 vias at both ends of the 100 W line (JLC 4-layer = through vias with a ≈ 1.4 mm stub; ≈ 0.5 pF each, not simulated, my estimate RL ≈ 27 dB each at 450 MHz), a keep-out in the L2 ground plane under the whole coupler, and L1/L3 ground pours. Recommend as plan B only.
* Effective directivity in the system is also limited by the termination: Deff ≈ −20log(10^(−D/20) + |Γterm|). With D = 30 dB and a termination RL of 20/25/30 dB → Deff = 17.6/21.1/24.0 dB. So above D ≈ 25 dB the 50 Ω terminations dominate (Task 3).

**Recommended geometry** (microstrip L1, reference plane L2 unbroken under the coupler, soldermask over everything):
trace width w = 0.337 mm (use 0.34), gap s = 0.35 mm, parallel length 41 mm (lines enter/leave straight, no bends within 3 mm of the section), through-line 50 Ω width 0.340 mm. Total footprint ≈ 41 mm × 1.0 mm plus launches → fits an edge < 60 mm.
Optional strict-IPC variant: gap 0.40 mm, length 50 mm, Cc 0.2 pF → D 33 dB nominal / 19.7 dB at ±25 %, IL @450 0.174 dB (`t1_refine.py`); at gap 0.38 mm (46 mm): 37 / 21.6 dB.
Sensitivity of through IL @450 (gap 0.35 design): roughness 0 µm 0.136 dB, 2 µm 0.154 dB, 4 µm 0.176 dB; tan δ 0.025 → 0.177 dB. **The < 0.2 dB budget has ≈ 0.02–0.05 dB margin once SMA launches (≈ 0.02–0.05 dB each, not modelled) are added** — keep the coupler short and prefer ≤ 41 mm.
RL > 34 dB (100–460 MHz) is for ideal ports; the real RL will be set by the SMA launches and the two bridge-cap pads (~ −25 dB expected, not simulated).

**Power handling (100 W).**
* Voltage: Vpk = √(2·100·50) = 100 V; at a VSWR-3 voltage maximum 150 V. Across the 0.35 mm gap that is 0.43 kV/mm at 150 V, vs ≈ 1 kV Paschen minimum for a 0.35 mm air gap (and mask over it): margin > 3× even with a 2–3× edge enhancement. IPC-2221 Table 6-1 column B4 (external, solder-masked) asks 0.4 mm for 101–170 V (**from memory**): 0.35 mm is 12 % short of the generic rule, 0.40 mm complies (variant above).
* Current/heating (R'th = 0.55 K·m/W: prepreg k ≈ 0.5 W/m/K with 45° spreading — assumption): 144 MHz/100 W: IL 0.054 dB → 1.24 W total, 0.78 W in the copper (19 W/m) → ΔT ≈ 10 K. 450 MHz/75 W: IL 0.154 dB → 2.6 W total, 1.24 W copper (30 W/m) → ΔT ≈ 16 K; at VSWR-3 current maximum (×2.25) 24 K / 37 K. IPC-2221 DC-equivalent check for 1.41 A in 0.337 mm × 40.6 µm: 14 K. Acceptable; the dielectric part (≈ 1.4 W at 450 MHz) adds a few K.
* 70 cm limit of 75 W is respected in these numbers.

## 2. HF/VU diplexer (`t2_diplexer.py`, netlist `data/diplexer.cir`, plot `plots/t2_diplexer.png`)

Own nodal solver, 3-port (COM = PE42540 RF3, HF, VU), all ports 50 Ω. Topology: COM–L1–(C2)–L3–(C4)–L5–HF and COM–C1–(L2)–C3–(L4)–C5–VU.
Starting point 5-pole 0.1 dB Chebyshev (LP ripple edge 66 MHz, HP ripple edge 115 MHz), then a coordinate search over E12 (coils) / E24 (C0G caps) neighbours with parasitics included.

| part | value | part | value |
|---|---|---|---|
| L1, L5 | 150 nH | C1, C5 | 24 pF |
| L3 | 220 nH | C3 | 15 pF |
| C2, C4 | 68 pF | L2, L4 | 47 nH |

Results (−3 dB points 76 MHz LP / 102 MHz HP):

| | ideal parts | nominal 0603 (ESL 0.5 nH, coil Q 50, Cp 0.10 pF) | heavy (ESL 1 nH, Q 25, Cp 0.15 pF) |
|---|---|---|---|
| HF branch IL max 1.8–54 MHz | 0.09 | 0.45 dB (at 54 MHz) | 0.85 dB |
| HF branch RL min | 17.1 | 16.9 dB (Chebyshev ripple) | 16.7 dB |
| VU branch IL max 144–450 | 0.06 | 0.39 dB | 0.75 dB |
| VU branch RL min | 18.4 | 19.6 dB | 20.9 dB |
| HF-port rejection in VU band | 45.3 | ≥ 46.5 dB (46.5 @144, 68 @220, 107 @450) | 47.6 dB |
| VU-port rejection in HF band | 43.3 | ≥ 43.3 dB (worst at 54 MHz) | 43.3 dB |

* Parasitics: capacitor ESL 0.3–1.5 nH changes nothing below 450 MHz (< 0.01 dB IL, ±1 dB rejection); the shunt-C branches self-resonate near 700–850 MHz and RL degrades above ≈ 600 MHz (plot). **Inductor Q dominates in-band loss**: coil Q 80/50/25/15 → HF-branch IL 0.31/0.45/0.82/1.32 dB. The 150/220 nH coils at 50 MHz are probably Q 25–40 in reality, so expect 0.5–0.8 dB on the HF branch (the tap path, so it costs only SDR sensitivity). Coil SRFs (Cp 0.10 pF): 220 nH → ≈ 1.1 GHz, fine up to 450 MHz. Use wire-wound 0603 coils (Coilcraft 0603CS/HP-class), not multilayer.
* Branch interaction: at COM the two filters are separated by a deep crossover; S11 of COM is poor between ≈ 65 and 115 MHz (reflective, −1…−10 dB at 70–110 MHz) which is irrelevant for the ham bands but it means FM broadcast sees: COM→VU −9.4/−3.6/−1.9 dB at 88/100/108 MHz, COM→HF −11.8/−28.6/−35.5 dB. **FM broadcast is only lightly attenuated**; consider a notch if the SDR overloads.
* HF↔VU port isolation (direct S23): 44 dB @54 MHz, 47 dB @144 MHz, > 70 dB below 30 MHz and above 200 MHz; minimum 24 dB at the ≈ 90 MHz crossover.

## 3. VU TX detector (`t3_detector.py`, `t3_or.py`, `t3_hf.py`, `t3_hf2k2.py`, plot `plots/t3_detector.png`)

**Tap levels** (coupler of §1): P_tap = P_tx·C: 144 MHz/100 W → 0.100 W (Vpk 3.2 V into 50 Ω); 450 MHz/75 W → 0.56 W (Vpk 7.5 V); trip at 0.5 W TX → 0.5 mW (Vpk 0.22 V) @144, 3.5 mW/Vpk 0.59 V @430.

**Diodes** (SPICE parameters; sources differ — see flags):

| diode | Is, n, Rs, Cj0 | abs. max reverse | source |
|---|---|---|---|
| HSMS-2860 | 5e-8 A, 1.08, 6 Ω, 0.18 pF (0.25–0.30 pF in package) | **4 V** (SPICE BV 7 V) | **Avago datasheet, fetched**: Vf 250–350 mV @1 mA |
| HSMS-2850 | 3e-6 A, 1.06, 25 Ω, 0.18 pF | 3.8 V | **memory** |
| SMS7630 | 5e-6 A, 1.05, 20 Ω, 0.14 pF | **1 V** (DigiKey listing; SPICE BV 2 V from memory); listed obsolete | partly memory |
| BAS70 | ≈ 2e-8 A, 1.1, 15 Ω, ≈ 1.6 pF | 70 V | **memory** |
| BAT85 | 1e-7 A, 1.35, 3 Ω (fit to datasheet max-Vf points), Cj0 ≈ 12 pF assumed | 30 V | NXP datasheet fetched (Vf ≤ 0.32 V @1 mA, Cd ≤ 10 pF @1 V) |

**Result of the large-signal simulation** (R_L = 100 kΩ, quasi-static, threshold fixed so that the trip is 0.5 W @144 MHz):

| detector | Vout @0.5 W/144 | trip @430 / 450 MHz | D1 peak reverse at 100 W/144 and 75 W/450 |
|---|---|---|---|
| SMS7630, HSMS-2850, HSMS-2860, BAS70 connected directly | 0.07–0.16 V | **0.07 W** (8–9 dB too sensitive) | **6.1 V / 14.7 V** — kills all but BAS70 |
| HSMS-2850 + 1 kΩ + HSMS-2860 clamp | 108 mV | 0.21 W | 0.58 V / 0.60 V |
| HSMS-2850 + 470 Ω + clamp | 131 mV | 0.11 W | 0.66 / 0.76 V |
| **HSMS-2850 + 2.2 kΩ + HSMS-2860 antiparallel clamp** | **64 mV** | **0.42 W / 0.43 W** | **0.50 / 0.49 V** |

* The series R and the node capacitance (≈ 0.5 pF) roll the 450 MHz drive down by ≈ 7 dB, which almost exactly cancels the 9 dB higher coupling at 450 MHz — hence trip points of 0.50 / 0.42 / 0.43 W at 144 / 430 / 450 MHz (±0.7 dB). With the threshold fixed, trip vs frequency for the 1 kΩ variant: 0.89 W @100, 0.50 @144, 0.30 @220, 0.21 @430 MHz (plot).
* **Recommended VU detector**: tap node → **R_ser 2.2 kΩ (0603)** → node N; **2 × HSMS-2860 antiparallel from N to GND** (HSMS-2865 SOT-143 or HSMS-286K SOT-363 wired antiparallel; HSMS-2862 is a *series* pair — wrong); N → **D1 = HSMS-2850** (cathode to OUT; HSMS-2860 also works with ≈ half the output, ≈ 30 mV threshold); OUT: 100 pF to GND ∥ 100 kΩ. Vout at 144 MHz for 0.2/0.5/1/5/100 W: 32/64/96/159/223 mV; at 450 MHz: 36/70/103/163/226 mV. Comparator reference ≈ 65 mV (adjust on the bench; I did **not** model diode temperature drift — Vf tempco ≈ −1.5…−2 mV/K shifts the trip point by a couple of dB over the temperature range; if that matters use a matched reference diode).
* Dissipation (estimate): R_ser ≤ 15 mW worst case at 450 MHz/75 W (0603 OK), clamp diodes a few mW.
* Speed: attack time constant ≈ R_ser·C_hold ≈ 0.2 µs; release ≈ 10 µs. Isolation time is then set by the PE42540 (5 µs typ./8 µs max switching time, see §6).
* Loading of the tap: 2.2 kΩ ∥ 50 Ω → negligible (> 35 dB RL).

**50 Ω termination rating.** Dissipation: 0.10 W @144 MHz (100 W) and 0.56 W @450 MHz (75 W CW). A 0603/0805 is not enough. Parasitic model (estimates, not datasheet S-parameters):

| termination | RL @144 / @450, **with L2 plane under pads** | **with L2 cut-out** |
|---|---|---|
| 1 × 49.9 Ω 1206 (0.25 W) | 70 / 54 dB | 44 / 34 dB |
| **1 × 49.9 Ω 2512 (1 W)** | 35 / **25 dB** | 45 / **35 dB** |
| 2 × 100 Ω 2512 parallel (2 W) | 25 / 15 dB | 42 / 32 dB |
| 4 × 200 Ω 1206 in 2 × 2 (1 W) | 30 / 20 dB | 46 / 36 dB |

Use **one 49.9 Ω 2512, ≥ 1 W thick film, with the L2 plane cut out under both pads** (the pad capacitance to L2 is ≈ 1.2 pF/pad otherwise). 0.56 W is 56 % of rating — fine up to ~70 °C; for a hot enclosure use the 2 × 100 Ω 2512 variant (also with cut-out). The same applies to the **HF** TX port.

**Can the HF detector and the VU detector be OR-ed into one comparator?** Yes, by sharing the hold node (the two rectifier diodes *are* the OR; a separate OR diode would cost a Vf of 0.2–0.35 V, comparable to the signal). The HF tap is 9 dB hotter at the same TX power (−21 dB vs −30 dB @144), so the HF detector needs a less sensitive front end to trip at the same 0.5 W: **R1 = 2.2 kΩ series, R2 ≈ 510 Ω shunt (divider 0.19)** ahead of an otherwise identical clamp + D1 gives 32/64/100/273 mV at 0.2/0.5/1/100 W (flat in frequency to 54 MHz; equal to the VU output at 0.5 W). Reverse stress on the idle rectifier is ≈ Vout (≤ 0.3 V) + its own clamped node swing (≤ 0.6 V) — well below 3.8 V. Caveat: the HF detector circuit of rev 0.6 is not in my brief; the divider values assume it is the same type of diode detector fed from a −21 dB tap.

**Termination effect on directivity:** see §1 (RL 25 dB + D 30 dB → Deff ≈ 21 dB).

## 4. Fail-safe at the SDR SMA (`t4_failsafe.py`, plot `plots/t4_failsafe.png`)

Model: antiparallel pair as a shunt branch (2·Cj0 + 0.1 pF pad, 0.6 nH lead), plus large-signal time-domain solution with a 50 Ω Thevenin source and 50 Ω SDR load.

| antiparallel pair | C (pair) | IL @54 / 144 / 450 MHz (RX) | P1dB (available in) | output @ +20 / +28 dBm in | pair dissipation @ +28 dBm | IM3, 2 × −20 dBm |
|---|---|---|---|---|---|---|
| BAT85 | ≈ 26 pF (Cj0 assumed 13 pF; datasheet Cd ≤ 10 pF @1 V) | 0.21 / **1.33 / 7.4 dB** | +2.8 dBm | +8.8 / +13.1 dBm | 0.19 W | −95 dBc |
| BAS70 | ≈ 3.3 pF | 0.00 / 0.02 / 0.24 dB | +3.1 dBm | +13.6 / +20.5 dBm | 0.31 W | −103 dBc |
| **HSMS-2860** | ≈ 0.6 pF | 0.00 / 0.00 / **0.01 dB** | +1.5 dBm | +10.1 / +15.9 dBm | 0.24 W | −95 dBc |
| SMS7630 | ≈ 0.4 pF | 0.08 flat | −4.2 dBm | +14.0 / +21.4 dBm | 0.31 W | −55 dBc |
| HSMS-2850 | ≈ 0.5 pF | 0.05 flat | −2.7 dBm | +14.8 / +22.4 dBm | 0.32 W | −59 dBc |

* Even with the BAT85 datasheet's own 10 pF the 450 MHz loss is > 6 dB, so BAT85 is out for VU.
* **Recommended: antiparallel HSMS-286x pair** (2 × HSMS-2860 or HSMS-2865/-286K): flat, loss-free from 1.8 to 450 MHz, best clamp of the low-capacitance parts (Rs 6 Ω), IM3 −95 dBc at −20 dBm tones. SMS7630/HSMS-2850 compress at −4/−3 dBm and have poor IM3 (Rs 20–25 Ω, low barrier); SMS7630/HSMS-2850 clamp worst (+21/+22 dBm out at +28 dBm in); BAS70 clamps adequately but its 3.3 pF costs 0.24 dB at 450 MHz and 1 dB at 1 GHz.
* **A diode clamp alone is not a protector**: at +28 dBm available the HSMS-2860 pair still passes +16 dBm (1.9 V pk). The pair draws ≈ 0.24 W (≈ 0.12 W per diode, 0.24 A pk) at that level — fine as a short-term fail-safe, not continuous.
* Levels that can reach the SDR port (available power, antenna wave coupled into the RX tap; TX 100 W (HF, 144) or 75 W (450)): HF (−21 dB) **+23 dBm at VSWR 3, +29 dBm open/short**; 144 MHz (−30 dB) +14 / +20 dBm; 450 MHz (−21.3 dB) +21.4 / +27.5 dBm. TX-direction leakage through limited directivity (D_eff 20 dB): HF +9, 144 MHz 0, 450 MHz +7.5 dBm. These are above the PE42540 20 dBm termination rating in several cases (see top).
* **Relay shunt (path to ground ≤ 5 nH, relay released = protect state):** S21 of the SDR path: 1.8 MHz −50 dB, 54 MHz −23 dB, **144 MHz −15 dB, 450 MHz −6.2 dB**; with 3 nH: −9.9 dB @450; 8 nH: −3.5 dB. It is a good HF protector and nearly nothing at UHF, and it reflects the energy back into the coupler (coupled port sees a short). In RX (energised, contacts open) with an assumed 0.4 pF open-contact capacitance in series with the 5 nH it is invisible (< 0.004 dB).

## 5. HF tandem-match strip at VHF/UHF — ESTIMATE (`t5_hfstrip.py`, `plots/t5_hfstrip.png`)

**This is an engineering estimate, not a simulation of the real geometry.** The cascade is: SMA edge launch (series L, shunt C) – 5 mm microstrip – solder transition (series L, shunt C) – RG-316 12.5 mm – ferrite section (lumped R + L) – RG-316 12.5 mm – mirror image. RG-316 loss taken as ≈ 1 dB/m @1 GHz (memory; irrelevant at 25 mm). Three parasitic scenarios are anchored on the rev 0.6 measurement (IL 0.10–0.16 dB over 1.8–54 MHz; the "high" case still satisfies it), plus a bound.

| scenario | IL @54 / 144 / 430 / 450 / 900 MHz | RL @144 / 450 / 900 MHz |
|---|---|---|
| low parasitics (launch 0.2 nH/0.1 pF, transition 1 nH/0.1 pF, cores 1 nH) | 0.07 / 0.09 / 0.13 / 0.13 / 0.20 | 33 / 24 / 19 dB |
| **nominal** (0.4 nH/0.2 pF, 2 nH/0.2 pF, cores 3 nH + 1 Ω) | 0.11 / 0.14 / 0.25 / 0.26 / 0.47 | 26 / 16 / 12 dB |
| high (0.8 nH/0.35 pF, 4 nH/0.4 pF, cores 8 nH + 1.5 Ω) | 0.16 / 0.23 / 0.67 / 0.71 / 1.33 | 18 / 9.6 / 6.5 dB |
| bound: ferrite acts as 2 × 20 Ω lossy sleeve above ≈ 200 MHz | 0.13 / 0.83 / 2.9 / 3.0 / 3.0 | 20 / 10.6 / 9.9 dB |

* The through line is dominated by the transitions (2–4 nH of stripped centre conductor/shield pigtail), not by the 25 mm of coax. The big unknown is what the ferrite does to the through conductor above 100 MHz: with the tandem-match primary (a single turn through FT50-43), μ'' stays high to a few hundred MHz and could look like a resistive sleeve — this is why the bound exists. Without the bench test I cannot say which row applies.
* **Series variant (both strips in line):** add the coupler's 0.15 dB @450 → ≈ 0.4 dB total and RL ≈ 14–16 dB @450 MHz (nominal); worst plausible (high) 0.9 dB / ≈ 9 dB; bound 3.1 dB.
* **Parasitic coupling into TAP_HF** (capacitive path only: through line to the 10-turn winding, Cp = 0.03/0.08/0.2 pF; magnetic coupling above the winding SRF assumed negligible): S31 = −63/−55/−47 dB @144 MHz and −54/−45/−37 dB @430 MHz. After the diplexer LPF (≥ 46 dB at 144 MHz, more above) the signal at the SDR from this path at 100 W TX is −51 dBm (nominal) / −43 dBm (high) @144 and −43 / −35 dBm @430 (75 W) — far below the intended VU tap (−30 dBc) and well inside what the clamp tolerates. It does reach the **HF TX detector** unfiltered: nominal −45 dB @430 MHz → 75 W gives +3.4 dBm vs. an HF trip level of +5.9 dBm (0.5 W through −21 dB); the high case (+11 dBm) would trip it. So a 70 cm transmission may or may not trip the HF detector by itself — the VU detector is the one that must (it does, §3).

**NanoVNA bench test (to 900 MHz) to confirm:**
1. NanoVNA-H/H4 (50 kHz–900 MHz). SOLT calibration at the SMA plane with the same adapters, 3 segments (0.05–30, 30–300, 300–900 MHz), 401 points, lowest IFBW/averaging.
2. Through line: IN→OUT on CH0/CH1 with the SDR tap and TX-detector SMAs terminated by 50 Ω. Record S21 and S11. Pass: IL ≤ 0.3 dB @144, ≤ 0.5 dB @430–450; RL ≥ 15 dB @450 (nominal row). IL ≥ 1 dB @450 ⇒ ferrite is lossy at UHF (bound row) ⇒ the series variant is not viable without re-engineering.
3. Separate ferrite from transitions: measure again with the cores removed (bare 25 mm RG-316 with the same solder transitions). Δ(S21) = ferrite contribution. Add the TDR/low-pass-impulse view of S11 to locate the dominant discontinuity (pigtail vs launch).
4. Parasitic coupling: IN→TAP_HF (S21 with CH1 on TAP_HF, OUT and the detector port terminated) at 100–500 MHz; repeat IN→TX-detector port. Pass: ≤ −45 dB @144, ≤ −40 dB @430 (NanoVNA dynamic range ≈ 50–60 dB to 300 MHz, falling above — treat anything below −55 dB as noise floor).
5. Do the same two measurements on the finished VU coupler: S31 (coupling), S41 (leakage; D = S41 − S31) at 100–600 MHz, with each tap port terminated; stuff 0.1/0.2/0.3 pF bridge caps and keep the best.
The NanoVNA resolves IL only to ≈ ±0.1 dB, so always compare against the reference thru and the "no cores" case.

## 6. PE42540 at 450 MHz (datasheet 70-0299-09, fetched)

* Table 1 gives **no 450 MHz row**. Tabulated: IL 0.7 typ/1.0 max dB (10 Hz–9 kHz), 0.8/1.1 dB @3 GHz; RFX–RFX isolation 80 typ/70 min dB (10 Hz–9 kHz), 45/40 dB @3 GHz; RFC–RFX isolation 84/74 dB (10 Hz–9 kHz), 45/40 dB @3 GHz; RL (RFC to active port) 24 dB typ (LF), 23 dB @3 GHz; terminated-port RL 35 dB LF, 18 dB @3 GHz; switching time 5 typ/8 µs max; settling 14–18 µs (rise) / 15–45 µs (fall); P1dB 31–33 dBm; IIP3 58 dBm (8 GHz).
* **Read off the typical curves (graph-read, ±0.05 dB / ±5 dB):** insertion loss at 450 MHz ≈ **0.65 dB** (Figs 7, 9; all four ports alike); RFX–RFX and RFX–RFC isolation ≈ **80 dB** (Figs 10–13; the curves start at −90 dB and rise through −80 dB around 0.4–0.6 GHz). Only the typical curves are shown, no guaranteed min at 450 MHz.
* Power limits (Table 3/4, Figs 4–6): thru-path max operating power ≈ 30 dBm above ≈ 3 MHz at 25 °C (≈ 27–28 dBm at 85 °C), falling steeply below ≈ 2 MHz (graph-read ≈ 18 dBm at 1 MHz, so ≈ 26–28 dBm at 1.8 MHz with VssEXT = 0). **Pmax into the 50 Ω termination (unselected ports): 20 dBm, 6 MHz–8 GHz; abs. max.** Hot switching also 20 dBm. This is the issue at the top of this document.

---

## What is simulated, estimated, from datasheets, or from memory

**Simulated / calculated (models, with stated assumptions):** coupler even/odd modes (own 2-D FD solver, validated to 1–2 % against Hammerstad-Jensen) and S-parameters; directivity fixes; diplexer (nodal analysis with parasitic models); detector transfer and reverse stress (large-signal Lambert-W diode model); clamp compression/IM3/dissipation; relay shunt closed form.
**Estimates (judgement, not computed from a geometry):** SMA launches and the board-level discontinuities (not in the coupler numbers); HF strip at VHF/UHF (§5, three scenarios + bound); thermal rise (R'th 0.55 K·m/W); coil Q/SRF and chip-resistor parasitics; copper roughness 2 µm; relay open-contact C.
**From datasheets I fetched and read:** PE42540 (Pmax 20 dBm into termination, IL/isolation tables and curves, power curves); HSMS-286x (Vf, CT, PIV 4 V, SPICE table); BAT85 (Vf points, Cd ≤ 10 pF @1 V, IF 200 mA); JLC stack εr 4.4, Df 0.0168 (jitx table of JLC materials), JLC calculator parameters (1.6 mil copper, mask 3.8, 1.2/0.6 mil); SMS7630 PIV 1 V / obsolete (DigiKey listing text).
**From memory — please verify:** h = 0.2104 mm for 7628 in JLC04161H-7628; HSMS-2850 SPICE (Is, Rs, 3.8 V); SMS7630 SPICE (Is, Rs, Cj0, BV 2 V); BAS70 Is/Rs/Cj (≈ 1.6–2 pF); BAT85 Cj0 at 0 V (assumed 12–13 pF); IPC-2221 clearance of 0.4 mm for 101–170 V solder-masked external (B4); Murata GQM15-class ≥ 200 V 0402 C0G availability; RG-316 attenuation; HSMS-286x multi-diode package pin-outs.

Not done: any 3-D EM simulation (openEMS unavailable here), any measurement, effect of board bends/stubs/launch pads on the coupler, diode temperature drift, thermal simulation.

## Files

* Scripts: `fdsolver.py`, `t1_sweep.py`, `t1_coupler.py`, `t1_fixes.py`, `t1_joint.py`, `t1_refine.py`, `t1_final.py`, `t2_diplexer.py`, `t3_detector.py`, `t3_or.py`, `t3_hf.py`, `t3_hf2k2.py`, `t4_failsafe.py`, `t5_hfstrip.py`, `make_key_numbers.py`, `run_all.sh`.
* Plots (100 dpi): `plots/t1_coupler.png`, `t1_comp_and_k.png`, `t1_k_vs_gap.png`, `t2_diplexer.png`, `t3_detector.png`, `t4_failsafe.png`, `t5_hfstrip.png`.
* Data: `data/key_numbers.json` and per-task JSON, `data/diplexer.cir` (netlist). Datasheet extracts in `ref/` (PDFs fetched from DigiKey/Mouser mirrors/chipsmall/AAU; text in `pe.txt`, `hsms.txt`, `bat85.txt`).

## Review notes (coordinator, 2026-11-30)

- **Clamp ahead of the switch (the "decision needed").** Rev 0.6 already has
  antiparallel BAV99 clippers on each PE42540 input (architecture D6,
  ≈ +12…15 dBm), which keeps the +23…+29 dBm reflected-wave tap below the
  +20 dBm abs-max. For rev 0.7 the combined tap at RF3 carries 450 MHz, where
  BAV99 capacitance (≈1.5 pF each) costs too much: use the low-capacitance
  HSMS-286x antiparallel pair as the RF3 clamp too, and confirm its clamp
  level stays ≤ +20 dBm at +29 dBm in (add to the phase-3 simulation list).
- **Coupler clearance.** Take gap 0.40 mm / length ≈50 mm (meets the IPC
  figure with margin, still fits the edge) unless layout space forbids.
- **Bridge caps.** 0.1/0.2/0.3 pF footprints, pick on the NanoVNA. If no
  ≥200 V 0402 C0G part is in stock, use 0603 (check in the BOM step).
- **70 cm TX may trip the HF detector** through parasitic coupling. Harmless:
  both detectors only isolate; the VU detector is the one that must trip.
- **HF strip in series (Dual-1-jack)** stays open until the bench test in
  section 5 on rev 0.6.
