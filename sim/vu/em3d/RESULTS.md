> **Review status (2026-12-01):** independently reviewed in `../REVIEW-em3d-vs-qs.md`.
> Corrections: the 3-D line comes out 47.9 ohm (mesh artefact; static solution 49.99 ohm), which
> alone explains the lower directivity at 0.2 pF (with 47.9 ohm ports the 3-D D is 36.3/30.5 dB);
> the mesh-convergence claim below is wrong (Z rises with mesh density); the IL rescaling overstates
> loss (re-derived 0.147 dB at 450 MHz, not 0.180); the mitred-bend suggestion has no effect (+0.1 dB).
> Design numbers to use: D ~25 dB typical, ~20 dB worst case; 0.2 pF nominal, trim per board.

# rig-iq rev 0.7: 3-D full-wave (openEMS FDTD) check of the VHF/UHF coupler

Scope: check the quasi-static (QS) coupler design of `../RESULTS.md` in 3-D, with ideal 50 ohm lumped ports and with an SMA-pad approximation.
Everything here is **simulation**; nothing was measured, nothing was committed. Tools: openEMS v0.37 (FDTD), own Python driver `coupler3d.py`.
All plots are in `plots/`, S-parameters in `data/` (CSV with dB/deg for S11, S21, S31, S41; the `.npz` files hold the complex data), the full auto-generated tables in `tables.md`.

## 0. Summary

Geometry checked (authoritative: `../RESULTS.md` and `../data/key_numbers.json`): coupled microstrip on L1 over the solid L2 plane, **w = 0.337 mm (modelled 0.34), gap 0.35 mm, parallel length 41 mm**, bridging C0G caps at both ends of the coupled section.
Note on the plan doc: the plan document's "gap 0.40, about 50 mm" is the *optional strict-IPC variant* in `../RESULTS.md` (`t1_refine.py`); the recommended design in `RESULTS.md` and `key_numbers.json` is gap 0.35 mm / 41.2 mm / 2 x 0.2 pF. I simulated the recommended one (41 mm). The 0.40/50 mm variant was **not** simulated.

| quantity | quasi-static (QS) | 3-D, secondary bends away at the section ends (`bend0`, primary) | 3-D, secondary runs straight 3 mm past the section (`lead3`) |
|---|---|---|---|
| plain coupler directivity (41 mm) | 8-11 dB | 10.6 dB @144, 9.2 dB @450 | 10.5 / 8.9 dB |
| 0.2 pF bridge: coupling S31 @144 / @450 | -30.0 / -21.3 dB | **-30.0 / -21.1 dB** | -29.1 / -20.5 dB |
| 0.2 pF bridge: directivity @144 / @435 / @450 | 29.5 / 31.0 / 31.1 dB | **25.2 / 24.3 / 24.3 dB** | 30.8 / 23.6 / 23.3 dB |
| 0.2 pF: worst D over 144-148 and 420-450 | 29.6 dB | **24.3 dB** | 23.3 dB |
| 0.2 pF, C -25 % / +25 % (0.15 / 0.25 pF), worst D | 24.8 / 20.3 dB | 21.4 / 18.9 dB | 18.6 / 22.4 dB |
| through loss, estimated total (see 3.4) @144 / @450 | 0.054 / 0.154 dB | 0.051 / 0.180 dB | 0.052 / 0.191 dB |
| return loss, ideal ports, @144 / @450 | > 34 dB (ideal ports, no launches) | 33.8 / 25.7 dB (through line alone: 37.8 / 29.6) | 33.7 / 25.7 dB |

* **The QS model is confirmed where it should be**: coupling agrees within 0.0-0.2 dB (`bend0`), the plain coupler's directivity (9-11 dB) agrees, and so does the 0.1 pF case (16.0 dB 3-D vs 16.7 dB QS at 450 MHz).
* **Directivity with the bridge is lower in 3-D**: 24 dB worst case at 0.2 pF instead of 29.6 dB (QS), and the compensation is less deep. It is still 15 dB better than the plain coupler and above the 20 dB working target for the nominal value. With +-25 % tolerance of the capacitor it falls to **19-21 dB**.
* **Best bridge value: 0.2 pF per end** (worst-case D 24.3 dB over all test bands, flat within 25.2...24.3 dB from 144 to 450 MHz). The 3-D optimum of the worst case is 0.175-0.2 pF (D 30.8 dB @144 for 0.175 pF but 23.9 dB @450); 0.1 pF gives 16.0 dB, 0.3 pF 15.5 dB. So of the standard values (0.1 / 0.2 / 0.3 pF) take **0.2 pF**; keep 0.1/0.3 pF pads only for trimming.
* **Layout rule found by the simulation**: the bridge capacitor must sit at the *physical end of the parallel run*, i.e. where the secondary leaves the main line. If the secondary stays parallel for 3 mm beyond the capacitors (`lead3`), coupling rises by 0.6-0.9 dB, the D(f) slope becomes steep (30.8 dB @144 falling to 23.3 dB @450) and the optimum capacitor moves up to about 0.225 pF.
* **SMA edge-launch approximation** (0.3-0.5 pF shunt at each connector plane): directivity falls by 1.2 / 1.8 / 2.3 dB (0.3 / 0.4 / 0.5 pF) at 430-450 MHz (0.2 pF bridge, `bend0`: 24.3 -> 23.1 / 22.5 / 22.0 dB), nothing at 144 MHz (< 0.4 dB). Return loss at 450 MHz goes from 25.7 dB to 23.9 / 23.1 / 22.4 dB. This is an approximation, see 4.
* **Concern (insertion loss)**: the estimated through loss of the 41 mm coupler at 450 MHz is **0.18 dB** (QS: 0.154 dB), before connectors. With two SMA launches (0.02-0.05 dB each) the 0.2 dB budget at 450 MHz will most likely be exceeded (0.22-0.28 dB). See 3.4 and 6.

## 1. Setup

**Stack** (as in the QS study): JLC04161H-7628 L1-L2 prepreg h = 0.2104 mm, eps_r = 4.4, tan d = 0.0168; L2 is a solid ground plane (PEC at z = 0).
**Copper**: 40.6 um thick, modelled as a PEC box (one z-cell); **conductor loss is not modelled** (PEC). Dielectric loss is modelled with a constant conductivity kappa that matches tan d at 300 MHz (kappa = 1.23e-3 S/m); consequently the 3-D dielectric loss is exact at 300 MHz only (about +-50 % at 144/450 MHz). The tables report the raw 3-D numbers; section 3.4 gives a corrected estimate (dielectric scaled with f, conductor loss taken from the QS model).
**Soldermask**: included, eps_r = 3.8: flush with the copper top on bare laminate (40.6 um, also coats the side walls; JLC nominal is about 30 um) and 15.2 um on top of the copper. This is the same 0.6 mil over copper as the QS study but a little thicker between the traces. Mask in the 3-D model matters: without it the line is 55 ohm instead of 50 ohm.
**Geometry** (`coupler3d.py`, all mm): main line y = 0, w = 0.34, from x = -4.5 to L + 4.5 (L = 41, so the line is 50 mm long between the port planes). Secondary line parallel at gap 0.35 for x in [0, 41] (centre y = -0.69). Secondary leaves the coupled section with a **90 degree un-mitred bend** (`bend0`) down to y = -8 (7.3 mm lead, port at the end); alternative `lead3`: straight for 3 mm past the section before the bend. Port 1 = main left (excited), port 2 = main right, **port 3 = coupled port next to port 1**, port 4 = isolated port next to port 2 (so S31 = coupling, S41 = isolation, D = |S41| - |S31| in dB).
Bridging capacitor: `LumpedElement` C (openEMS) across the gap, 0.5 mm wide (one 0402 pad width), z-extent = copper thickness, at x = [0, 0.5] and [40.5, 41] on the *inside* edge of the section. The lumped C was verified separately: a 2 pF series C in a 50 ohm line gives |S21| = -14.67 / -9.08 / -6.22 dB at 150 / 300 / 450 MHz against -14.65 / -9.05 / -6.16 dB ideal (`data/val_seriesC2pF.*`).
**Ports**: openEMS `LumpedPort`, R = 50 ohm, one cell (0.5 mm) long, vertical from ground to the strip, at the end of each line; reference planes are the port boxes (no de-embedding: the S-parameters include the 4.5 mm main-line leads and the secondary leads; the leads of the plain through-line reference are identical to those of the coupler runs). MSL ports were tried first and dropped: with 40 um thick copper their current probe does not enclose the strip properly.
**Excitation / boundaries**: Gaussian 50-600 MHz (f0 = 325 MHz, fc = 275 MHz); S-parameters on a 1 MHz grid, 50-600 MHz, from port 1 excitation only (reciprocity gives the rest). Closed box: PEC walls at y = -20 / +12 mm and z = 12.7 mm above the board, Mur absorbing boundaries at the two x ends (12 mm beyond the ports); the box is below cut-off in the whole band. Every run ended on the **-60 dB energy decay criterion** (EndCriteria 1e-6; about 3e5 time steps, 3 min on 2 CPUs).
**Mesh**: graded tensor mesh (own `axis_lines()`, geometric grading <= 1.3 per cell where it matters): 6 cells across each strip and the gap in y (0.057 / 0.058 mm), 6 cells in the 0.2104 mm substrate, cells of 0.0119-0.0406 mm in the copper/mask layers, 1.0 mm (0.5 mm near the capacitors) along x. About 2.3e5 cells per coupler run.
**What is simplified**: PEC copper (no conductor loss), uniform tan d via kappa, lumped ideal capacitors without ESL or pad/land-pattern parasitics (this is the largest unmodelled item, see 6), ideal lumped ports, un-mitred 90 degree bends, soldermask a little thicker between the traces than real, no SMA body (see 4), no surface roughness, no radiation (closed box), no 100 W effects.

## 2. Validation

| check | result |
|---|---|
| single 50 ohm through line (w = 0.34, 41 mm + 2 x 4.5 mm leads, same stack), requirement |S11| < -25 dB | **|S11| = -37.8 dB @144, -32.3 @300, -29.6 dB @450; worst -28.4 dB over 50-600 MHz** (`data/through41.*`) |
| line parameters extracted from the through line (ABCD) | Z0 = 47.9 ohm, eps_eff = 3.43; QS 2-D solver for the same section: 50.1 ohm, 3.40. The 4 % lower impedance is a discretisation effect at the strip edges (in the convergence tests of an earlier version of the mask model, Z0 rose from 46.1 to 47.5 ohm when the transverse mesh was refined from 4 to 8 cells per strip; 47.9 ohm with the production mesh) and sets the S11 floor. |
| through loss, line only (dielectric only, kappa at 300 MHz) | 0.039 dB @144, 0.040 dB @450 (50 mm line) = analytic tan d loss at 300 MHz (0.037 dB) |
| plain coupler vs QS | 3-D `bend0` plain 41 mm: S31 -32.6 / -23.3 dB @144 / @450, D 10.6 / 9.2 dB; QS plain (same 41.2 mm): -32.8 / -23.7 dB, D 9.2 / 8.6 dB. Plain 57.6 mm (`lead3` arrangement): D 7.8 dB min vs QS 7.9 dB |
| QS vs 3-D bridged coupler (41.2 mm, fixed length) | see section 3.3 |
| mesh convergence (C = 0.2 pF, `lead3`): ny = nz = 8, x cells 0.5 mm (4.4e5 cells) vs production mesh | S31 within 0.1 dB, S41 within 0.3 dB, **D within 0.4 dB** at 144/222/435/450 MHz (30.4 / 28.3 / 23.7 / 23.5 vs 30.8 / 28.4 / 23.6 / 23.3 dB); S11 1 dB better (-34.7 vs -33.7 dB @144) |
| termination/lead sensitivity (C = 0.2 pF, `lead3`) | shortening the vertical secondary leads from 7.3 to 3.3 mm: D 29.5 / 23.0 dB @144 / @450; secondary straight lead 1.5 mm instead of 3 mm: 28.2 / 24.3 dB. So lead geometry moves D by 1-3 dB (the S41 level is -58 dB) |

The impedance of the simulated line is 4 % low and the S11 values include the port transitions. The coupler return loss in the tables is therefore a **lower bound estimate**; relative changes (caps, launches) are reliable, absolute RL to about +-3 dB.

## 3. Results (ideal 50 ohm lumped ports)

Coupling S31 / isolation S41 / directivity D = |S41| - |S31| (dB) at the requested frequencies.
Family `bend0` (secondary bends away right at the section ends, 41 mm, w 0.34, gap 0.35). Plots: `plots/bend0_coupling_isolation.png`, `plots/bend0_directivity.png`, `plots/bend0_IL_RL.png`.

| case | 144 | 148 | 222 | 420 | 435 | 450 | D min (144-148, 420-450) |
|---|---|---|---|---|---|---|---|
| plain, 41 mm | -32.6 / -43.2 / **10.6** | -32.4 / -42.9 / **10.6** | -28.9 / -39.3 / **10.3** | -23.8 / -33.2 / **9.4** | -23.6 / -32.9 / **9.3** | -23.3 / -32.6 / **9.2** | 9.2 |
| bridge 0.1 pF/end | -31.2 / -50.7 / **19.5** | -31.0 / -50.4 / **19.4** | -27.6 / -46.3 / **18.7** | -22.7 / -39.0 / **16.4** | -22.4 / -38.6 / **16.2** | -22.2 / -38.2 / **16.0** | 16.0 |
| bridge 0.15 pF/end | -30.6 / -60.3 / **29.7** | -30.4 / -59.9 / **29.6** | -27.0 / -53.9 / **26.9** | -22.1 / -44.1 / **21.9** | -21.9 / -43.5 / **21.7** | -21.7 / -43.0 / **21.4** | 21.4 |
| bridge 0.175 pF/end | -30.3 / -61.1 / **30.8** | -30.0 / -60.8 / **30.7** | -26.7 / -55.4 / **28.8** | -21.8 / -46.3 / **24.5** | -21.6 / -45.8 / **24.2** | -21.4 / -45.3 / **23.9** | 23.9 |
| **bridge 0.2 pF/end** | -30.0 / -55.2 / **25.2** | -29.7 / -54.9 / **25.2** | -26.4 / -51.4 / **25.0** | -21.6 / -46.0 / **24.4** | -21.4 / -45.7 / **24.3** | -21.1 / -45.4 / **24.3** | **24.3** |
| bridge 0.225 pF/end | -29.7 / -51.1 / **21.4** | -29.5 / -50.9 / **21.4** | -26.1 / -47.6 / **21.5** | -21.3 / -43.5 / **22.2** | -21.1 / -43.4 / **22.2** | -20.9 / -43.2 / **22.3** | 21.4 |
| bridge 0.25 pF/end | -29.4 / -48.3 / **18.9** | -29.2 / -48.0 / **18.9** | -25.8 / -44.8 / **19.0** | -21.1 / -40.9 / **19.8** | -20.9 / -40.8 / **19.9** | -20.7 / -40.6 / **20.0** | 18.9 |
| bridge 0.3 pF/end | -28.9 / -44.4 / **15.5** | -28.6 / -44.2 / **15.5** | -25.3 / -40.9 / **15.6** | -20.6 / -36.9 / **16.2** | -20.4 / -36.7 / **16.3** | -20.2 / -36.6 / **16.3** | 15.5 |

Through loss -S21 and return loss RL (port 1), dB (raw 3-D numbers, dielectric loss only, see 3.4):

| case | 144 | 148 | 222 | 420 | 435 | 450 |
|---|---|---|---|---|---|---|
| through line only (same leads) | 0.039 / 37.8 | 0.039 / 37.6 | 0.037 / 34.5 | 0.040 / 30.0 | 0.040 / 29.8 | 0.040 / 29.6 |
| plain 41 mm | 0.039 / 38.4 | 0.040 / 38.2 | 0.043 / 35.1 | 0.059 / 30.6 | 0.061 / 30.4 | 0.062 / 30.2 |
| bridge 0.1 pF | 0.042 / 35.8 | 0.042 / 35.6 | 0.045 / 32.4 | 0.065 / 28.1 | 0.067 / 27.9 | 0.069 / 27.7 |
| bridge 0.2 pF | 0.043 / 33.8 | 0.043 / 33.5 | 0.049 / 30.4 | 0.075 / 26.1 | 0.077 / 25.9 | 0.079 / 25.7 |
| bridge 0.3 pF | 0.046 / 32.1 | 0.046 / 31.9 | 0.053 / 28.7 | 0.088 / 24.5 | 0.090 / 24.3 | 0.093 / 24.2 |

### 3.1 Plain coupler (no caps)
Coupling -32.6 dB @144 and -23.3 dB @450 (the 8-10 dB frequency slope is the coupled-line law), directivity 10.6 dB falling to 9.2 dB: this reproduces the QS prediction of 8-11 dB, so the 3-D bends and leads add no extra surprise for the uncompensated case. For the plain coupler S41 is -43 dB / -33 dB, i.e. the "isolation" is almost entirely the velocity mismatch of the even and odd modes.

### 3.2 Bridging capacitor
Directivity rises from 9 dB (none) through 16 dB (0.1 pF) to 24-25 dB (0.2 pF) and then falls again: 21.4 dB at 0.225, 18.9 dB at 0.25, 15.5 dB at 0.3 pF. The curve is sharply peaked, the 144 MHz peak (30.8 dB) is at about 0.175 pF and the 450 MHz peak is at about 0.2 pF, so 0.2 pF is the best broadband compromise and the only standard value near the optimum. The directivity curve D(f) at 0.2 pF is flat to within 1.5 dB from 50 to 600 MHz (25.2 dB at 144 MHz, 24.3 dB at 450 MHz), with no resonance in the range.
**Bridge-cap recommendation: 0.2 pF per end.** Tolerance: +-12 % (0.175 / 0.225 pF) gives 23.9 / 21.4 dB, +-25 % gives 21.4 / 18.9 dB worst-case directivity (QS: 24.8 / 20.3 dB). A C0G 0.2 pF part has +-0.05 pF (+-25 %) (tolerance class as stated by the vendors from memory, please verify in the datasheet), so plan on 19-24 dB or tune on the bench (see 6).
Bridge effect on the through line: S11 falls from 38.4 to 33.8 dB @144 and from 30.2 to 25.7 dB @450 (the two bridge pads), and the through loss rises by 0.004 dB @144 / 0.017 dB @450.

### 3.3 QS model against 3-D (same 41 mm length; QS evaluated at 41.2 mm, 3-D at 41.0 mm)

| bridge C | QS S31/S41/D @144 | 3-D `bend0` @144 | QS @450 | 3-D `bend0` @450 | 3-D `lead3` @144 / @450 |
|---|---|---|---|---|---|
| none | -32.8 / -42.1 / 9.2 | -32.6 / -43.2 / 10.6 | -23.7 / -32.3 / 8.6 | -23.3 / -32.6 / 9.2 | -31.5 / -42.0 / 10.5 ; -22.4 / -31.3 / 8.9 |
| 0.1 pF | -31.3 / -49.3 / 18.0 | -31.2 / -50.7 / 19.5 | -22.4 / -39.1 / 16.7 | -22.2 / -38.2 / 16.0 | 17.7 ; 14.4 dB (D) |
| 0.2 pF | -30.0 / -59.6 / 29.5 | -30.0 / -55.2 / 25.2 | -21.3 / -52.4 / 31.1 | -21.1 / -45.4 / 24.3 | 30.8 ; 23.3 dB (D) |
| 0.3 pF | -28.9 / -45.2 / 16.3 | -28.9 / -44.4 / 15.5 | -20.3 / -36.5 / 16.2 | -20.2 / -36.6 / 16.3 | 18.0 ; 19.1 dB (D) |

The QS model reproduces the coupling to 0.2 dB and all three mismatched cases (none, 0.1, 0.3 pF) to 1.5 dB in D. The only real difference is at the compensation optimum, where the 3-D isolation is -55 dB @144 and -45 dB @450 instead of -60 and -52 dB: the *null is not as deep in 3-D*. At 450 MHz the difference is 7 dB. I did not isolate the cause: candidates are the un-mitred 90 degree corners and the pad region next to the capacitor (3-D effects with the secondary), microstrip dispersion (the QS model has none), and the finite 0.5 mm size of the lumped cap; mesh refinement moves D by less than 0.4 dB, so it is not a numerical artefact of the mesh (but see 6 for what the 3-D model still does not contain).
QS reference values: `data/qs_reference.json` (computed with the QS scripts, L = 41.2 mm fixed).

### 3.4 Through loss (insertion loss)
The 3-D runs contain dielectric loss only (PEC copper, kappa matched at 300 MHz). Estimate of the total loss of the 41 mm coupler: IL_est = (|S21|_3D - 0.18 |S21|_line) x f/300 MHz + conductor loss from the QS model (0.034 dB @144, 0.072 dB @450); the factor 0.18 removes the 9 mm of port leads, the f/300 scaling converts the constant-kappa dielectric loss to tan d = const.

| case | 144 MHz | 222 MHz | 450 MHz |
|---|---|---|---|
| plain 41 mm (3-D estimate) | 0.050 dB | 0.072 | 0.154 |
| 0.1 pF | 0.051 | 0.073 | 0.164 |
| **0.2 pF** | **0.051** | 0.076 | **0.180** |
| 0.3 pF | 0.053 | 0.080 | 0.200 |
| QS model (0.2 pF, 41.2 mm) | 0.054 | - | 0.154 |

At 144 MHz 3-D and QS agree (0.051 vs 0.054 dB). At 450 MHz the plain 41 mm line gives 0.154 dB in my estimate, the same as the QS number for the bridged coupler, and the two bridges add 0.026 dB in 3-D (0.180 dB; about 0.01 dB of that is additional reflection, RL 25.7 dB with bridges against 30.2 dB without, the rest is the larger stored/coupled field at the pads). Treat the estimate as +-0.02 dB (the f-scaling of the dielectric loss and the borrowed conductor loss are the weak points). **With two SMA launches (0.02-0.05 dB each in the QS note; my SMA approximation adds only +0.006 dB because it contains no connector loss) the 450 MHz through loss will be about 0.22-0.28 dB, i.e. the 0.2 dB budget at 70 cm is at risk.**

### 3.5 Geometry family `lead3` (secondary straight for 3 mm past the section)
Everything above was also run for this geometry (names `cap*_41`, `plain41`, `plain57`; plots `plots/lead3_*.png`; table in the appendix). Differences: the secondary runs parallel to the main line for 3 mm beyond each capacitor (an effective coupled length of 47 mm for the electromagnetic part, with the capacitors 3 mm inside), coupling is 0.6-0.9 dB stronger, directivity at the nominal 0.2 pF is 30.8 dB @144 but only 23.3 dB @450 (slope), and the best worst-case capacitor moves to 0.225 pF (24.1 dB). This is the layout rule in the summary: terminate the parallel run at the capacitors.

## 4. SMA edge-launch approximation (APPROXIMATION, not a connector model)

What was modelled: at each of the two **main-line** connector planes (the port boxes, i.e. the line ends) a lumped shunt capacitor to ground (vertical lumped element, 0.5 mm x 0.34 mm x 0.21 mm) of **0.3 / 0.4 / 0.5 pF**, standing for the pad plus the centre-pin overlap of an edge-launch SMA. The 4.5 mm of 50 ohm line between the connector plane and the coupler act as the lead-in. Not modelled: pin inductance, the real pad shape, connector body, ground-via fence, and launches on the secondary ports 3 and 4 (kept ideal). Reference planes are the connector planes. Plots: `plots/sma_approx_bend0.png` (and `_lead3`).

Coupler with 0.2 pF bridges, `bend0`:

| case | D @144 | D @435 | D @450 | D min (144-148, 420-450) | RL @144 / @435 / @450 | -S21 @144 / @450 (raw) |
|---|---|---|---|---|---|---|
| ideal ports | 25.2 | 24.3 | 24.3 | 24.3 | 33.8 / 25.9 / 25.7 | 0.043 / 0.079 |
| + 0.3 pF shunt per launch | 25.0 | 23.2 | 23.1 | 23.1 | 31.9 / 24.0 / 23.9 | 0.044 / 0.083 |
| + 0.4 pF | 24.9 | 22.7 | 22.5 | 22.5 | 31.1 / 23.3 / 23.1 | 0.045 / 0.085 |
| + 0.5 pF | 24.8 | 22.1 | 22.0 | 22.0 | 30.5 / 22.6 / 22.4 | 0.045 / 0.086 |
| through line only, + 0.4 pF | - | - | - | - | 34.2 / 26.0 / 25.8 | 0.038 / 0.044 |
| plain coupler, + 0.4 pF | 10.5 | 8.9 | 8.8 | 8.8 | 34.3 / 26.2 / 26.0 | 0.041 / 0.065 |

Degradation at 430-450 MHz: **directivity -1.2 / -1.8 / -2.3 dB** for 0.3 / 0.4 / 0.5 pF (to 22-23 dB, still above 20 dB), **return loss -1.8 / -2.6 / -3.3 dB** (to 23-24 dB), through loss +0.004...0.007 dB; at 144 MHz the effects are below 0.4 dB in D and 2-3 dB in RL (33.8 -> 30.5...31.9 dB). The same run for `lead3` gives D min 21.5 / 20.9 / 20.3 dB. Reflections from the connector planes degrade D because a wave reflected at the output connector re-enters the coupler as a backward wave and couples into port 4; with RL = 24 dB and coupling -21 dB this adds a leakage of about -45 dB, comparable to the intrinsic S41 of -45 dB at 450 MHz. A real SMA launch with a 40 um copper pad will be somewhat better or worse than 0.3-0.5 pF; if the connector RL at 450 MHz is better than 25 dB the above is pessimistic.

## 5. Recommendation

1. **Bridge capacitors: 0.2 pF C0G 0402 (>= 200 V), at both ends**, placed at the physical end of the parallel run (where the secondary line leaves the main line). 3-D worst-case directivity 24.3 dB (QS 29.6 dB), 22-23 dB with SMA launches, coupling -30.0 dB @144 and -21.1 dB @450 (matches QS to 0.2 dB, within the -18 dB limit).
2. **Keep the footprint option for tuning**: pads for 0.1 / 0.2 / 0.3 pF as in the QS note, but expect the optimum within +-0.04 pF of 0.2 pF (3-D: 0.175-0.2 pF for the 144 MHz peak, 0.2 pF at 450 MHz) and a capacitance tolerance (+-0.05 pF) that already costs 3-6 dB. Pick the part on the NanoVNA (S41 against S31, as before), do not rely on the nominal value; 20-25 dB is the realistic expectation, not 30 dB.
3. Do **not** let the secondary run parallel past the capacitors; bend it away (90 degrees is fine) right at the end of the 41 mm section. Lead lengths of 3.3-7.3 mm beyond the bend change D by 1-3 dB at 144 MHz, so do not count on a precise number there either.
4. The 3-D through loss at 450 MHz is 0.18 dB for the coupler alone (QS 0.154 dB), so the 0.2 dB budget cannot be met with two launches unless the launches are very good. Shortening the coupler buys little: by length scaling 35 mm instead of 41 mm would save only about 15 % of the line loss (about 0.02 dB) and lower the coupling by about 1.4 dB (to about -31.4 dB @144, -22.5 dB @450); I did **not** simulate other lengths in 3-D. The better lever is to accept 0.2-0.25 dB at 450 MHz for this path or to pick low-loss launches.

## 6. Concerns and what the 3-D model does not contain

* **3-D directivity is about 5 dB lower than QS at the nominal point (24.3 vs 29.6 dB), 7 dB lower at 450 MHz.** The mesh is converged to 0.4 dB, so the difference is physical within the model (non-quasi-static effects: corners, pad region, dispersion), but I could not identify the single dominant term. A geometry change that would probably help: a mitred (or 45 degree) bend instead of the un-mitred 90 degree corner at each end of the secondary, and a wider/shorter bridge pad. Not simulated.
* **Largest unmodelled effect: land pattern of the capacitor.** The lumped C bridges a 0.35 mm gap with 0.5 mm wide ideal terminals. A real 0402 has a 1.0 mm body and a ~0.5 mm land-to-land spacing, so the traces have to be locally pushed apart or the pads extended over the gap; the resulting pad/gap capacitance and extra coupling (0.02-0.1 pF) is of the same order as the 0.2 pF to be placed, and the curve above is steep (a shift of 0.025 pF = 5-9 dB in D). Re-simulate with the real land pattern once the footprint is drawn.
* **Capacitor tolerance**: +-25 % costs 3-5 dB (21.4 / 18.9 dB) in 3-D, similar to the QS statement. The null is asymmetric: too much C is worse than too little (0.25 pF: 18.9 dB; 0.15 pF: 21.4 dB).
* **Insertion loss**: see 3.4. 0.18 dB at 450 MHz without connectors, estimated, conductor loss from the QS model.
* **Return loss** of the coupler alone is 33.8 dB @144 and 25.7 dB @450 in this model (through line alone 37.8 / 29.6 dB). The simulated line impedance is 47.9 ohm (4 % low), so the absolute RL has about +-3 dB uncertainty. The caps cost 3-4 dB of RL; a small notch/shaping of the line at the bridge pads would be worth trying.
* **Terminations**: ports 3 and 4 are ideal 50 ohm. With real termination (detector / 49.9 ohm load, RL 20-25 dB) the system directivity falls further, as already noted in the QS study (Deff = -20 log(10^(-D/20) + |Gamma|)): with D = 24 dB and RL 25 dB, Deff is about 18.5 dB.
* Copper is PEC: no conductor loss, no roughness, no thickness-dependent edge loss. Dielectric loss uses a constant kappa matched at 300 MHz. No radiation / enclosure effects (closed PEC box), no 100 W heating, no ESL of the capacitor, no SMA body. Single excitation (port 1) only: S22/S33/S44 and reciprocity are not checked.
* Mask: 40.6 um flush with the copper on bare laminate (JLC nominal about 30 um) and 15.2 um over copper; without mask the 3-D line impedance would be 55 ohm and the coupling and D would shift.
* Everything is simulation of an idealised model; nothing was measured.

## 7. Files and how to reproduce

* `coupler3d.py`: parametrised model + runner (openEMS python). Example: `python coupler3d.py --name b0_cap0.2_41 --L 41 --lead 0 --Cc 0.2` (options: `--L --gap --w --Cc <pF> --sma <pF> --lead <mm> --yp <mm> --through --nomask --ny --nz --tcu --endcrit --port lumped|msl`; results land in `data/<name>.npz/.csv`).
* `run_all.sh [batch1..batch6]`: all cases (each about 3 min on 2 CPUs; batch1 = `lead3` baseline + sweep, batch2 = SMA `lead3`, batch3 = fine C `lead3`, batch4 = diagnostics, batch5/6 = `bend0` sweep, fine C and SMA). `chain*.sh` are the wrappers that queued them. `analyze.py`: tables (`tables.md`), plots, `data/summary.json`. `fitline.py`: ABCD extraction of line Z0/eps_eff from S-parameters. `quick.py`: print helper.
* Environment: `export LD_LIBRARY_PATH=/home/claude/oems/opt/lib; /home/claude/mm/env/bin/python ...`, run from `em3d/`.
* `data/`: `<case>.csv` (S11, S21, S31, S41 as dB/deg, 1 MHz steps 50-600 MHz), `<case>.npz` (complex), `summary.json`, `qs_reference.json`; `data/dev/` = exploratory runs from setup debugging (earlier mesh/mask versions, not used for the results above; kept for transparency). `work/` = run logs.
* Naming: `plain41`, `plain57` (L = 57.6 mm), `cap<C>_41`: `lead3`; `b0_*`: `bend0`; `*_sma<C>`: with SMA-pad approximation; `through41`: through line only; `diag_*`: diagnostics; `val_seriesC2pF`: lumped-C validation.

## Appendix: all tables (auto-generated by `analyze.py`, file `tables.md`)

### Geometry family `lead3`: secondary straight 3 mm past the section

Coupling S31 / isolation S41 / directivity D (dB), ideal 50 ohm lumped ports:

| case | 144 MHz | 148 MHz | 222 MHz | 420 MHz | 435 MHz | 450 MHz | D min (144-148, 420-450) |
|---|---|---|---|---|---|---|---|
| plain, L = 41 mm | -31.5 / -42.0 / **10.5** | -31.2 / -41.7 / **10.5** | -27.8 / -38.1 / **10.2** | -22.9 / -32.0 / **9.1** | -22.6 / -31.7 / **9.0** | -22.4 / -31.3 / **8.9** | 8.9 |
| plain, L = 57.6 mm | -28.9 / -39.2 / **10.3** | -28.7 / -38.9 / **10.2** | -25.4 / -35.2 / **9.8** | -21.0 / -29.1 / **8.1** | -20.8 / -28.7 / **7.9** | -20.6 / -28.4 / **7.8** | 7.8 |
| bridge 0.05 pF/end, L = 41 mm | -30.9 / -44.2 / **13.3** | -30.7 / -44.0 / **13.3** | -27.3 / -40.2 / **12.9** | -22.4 / -33.8 / **11.4** | -22.2 / -33.5 / **11.3** | -21.9 / -33.1 / **11.2** | 11.2 |
| bridge 0.1 pF/end, L = 41 mm | -30.3 / -47.9 / **17.7** | -30.0 / -47.7 / **17.6** | -26.7 / -43.7 / **17.0** | -21.9 / -36.6 / **14.8** | -21.6 / -36.2 / **14.6** | -21.4 / -35.8 / **14.4** | 14.4 |
| bridge 0.15 pF/end, L = 41 mm | -29.7 / -54.3 / **24.6** | -29.5 / -53.9 / **24.5** | -26.1 / -49.1 / **23.0** | -21.4 / -40.5 / **19.1** | -21.1 / -40.0 / **18.9** | -20.9 / -39.5 / **18.6** | 18.6 |
| bridge 0.175 pF/end, L = 41 mm | -29.4 / -59.3 / **29.9** | -29.2 / -58.9 / **29.7** | -25.8 / -52.7 / **26.8** | -21.1 / -42.8 / **21.7** | -20.9 / -42.3 / **21.4** | -20.7 / -41.8 / **21.1** | 21.1 |
| bridge 0.2 pF/end, L = 41 mm | -29.1 / -59.9 / **30.8** | -28.9 / -59.5 / **30.6** | -25.6 / -54.0 / **28.4** | -20.9 / -44.8 / **23.9** | -20.7 / -44.3 / **23.6** | -20.5 / -43.8 / **23.3** | 23.3 |
| bridge 0.225 pF/end, L = 41 mm | -28.9 / -54.8 / **25.9** | -28.6 / -54.6 / **25.9** | -25.3 / -50.9 / **25.6** | -20.7 / -45.0 / **24.4** | -20.4 / -44.7 / **24.3** | -20.2 / -44.4 / **24.1** | 24.1 |
| bridge 0.25 pF/end, L = 41 mm | -28.6 / -51.0 / **22.4** | -28.4 / -50.8 / **22.4** | -25.0 / -47.5 / **22.4** | -20.4 / -43.3 / **22.9** | -20.2 / -43.1 / **22.9** | -20.0 / -43.0 / **23.0** | 22.4 |
| bridge 0.3 pF/end, L = 41 mm | -28.1 / -46.1 / **18.0** | -27.9 / -45.9 / **18.0** | -24.6 / -42.7 / **18.1** | -20.0 / -38.9 / **18.9** | -19.8 / -38.8 / **19.0** | -19.6 / -38.7 / **19.1** | 18.0 |
| bridge 0.35 pF/end, L = 41 mm | -27.7 / -42.9 / **15.3** | -27.4 / -42.7 / **15.3** | -24.1 / -39.5 / **15.4** | -19.6 / -35.6 / **16.0** | -19.4 / -35.5 / **16.1** | -19.2 / -35.4 / **16.1** | 15.3 |
| bridge 0.4 pF/end, L = 41 mm | -27.2 / -40.6 / **13.4** | -27.0 / -40.4 / **13.4** | -23.7 / -37.2 / **13.5** | -19.3 / -33.1 / **13.9** | -19.1 / -33.0 / **13.9** | -18.9 / -32.8 / **14.0** | 13.4 |

Through loss -S21 [dB] / return loss RL [dB] (port 1 side):

| case | 144 | 148 | 222 | 420 | 435 | 450 |
|---|---|---|---|---|---|---|
| through line only (same leads, no coupler) | 0.039 / 37.8 | 0.039 / 37.6 | 0.037 / 34.5 | 0.040 / 30.0 | 0.040 / 29.8 | 0.040 / 29.6 |
| plain 41 mm | 0.042 / 38.3 | 0.041 / 38.1 | 0.044 / 35.0 | 0.064 / 30.6 | 0.066 / 30.3 | 0.068 / 30.2 |
| plain 57.6 mm | 0.056 / 36.2 | 0.056 / 36.0 | 0.064 / 33.1 | 0.093 / 29.3 | 0.095 / 29.1 | 0.097 / 29.0 |
| bridge 0.05 pF | 0.042 / 37.0 | 0.042 / 36.8 | 0.046 / 33.6 | 0.067 / 29.2 | 0.069 / 29.0 | 0.071 / 28.8 |
| bridge 0.1 pF | 0.043 / 35.7 | 0.043 / 35.5 | 0.047 / 32.4 | 0.071 / 28.0 | 0.073 / 27.8 | 0.075 / 27.6 |
| bridge 0.15 pF | 0.043 / 34.7 | 0.043 / 34.5 | 0.050 / 31.3 | 0.077 / 27.0 | 0.079 / 26.8 | 0.081 / 26.6 |
| bridge 0.175 pF | 0.044 / 34.2 | 0.044 / 34.0 | 0.050 / 30.8 | 0.078 / 26.5 | 0.081 / 26.3 | 0.083 / 26.2 |
| bridge 0.2 pF | 0.044 / 33.7 | 0.044 / 33.5 | 0.052 / 30.3 | 0.082 / 26.1 | 0.084 / 25.9 | 0.087 / 25.7 |
| bridge 0.225 pF | 0.045 / 33.3 | 0.045 / 33.1 | 0.052 / 29.9 | 0.084 / 25.6 | 0.086 / 25.5 | 0.089 / 25.3 |
| bridge 0.25 pF | 0.046 / 32.9 | 0.046 / 32.6 | 0.054 / 29.4 | 0.087 / 25.2 | 0.090 / 25.1 | 0.092 / 24.9 |
| bridge 0.3 pF | 0.046 / 32.1 | 0.047 / 31.8 | 0.057 / 28.7 | 0.095 / 24.5 | 0.098 / 24.3 | 0.100 / 24.2 |
| bridge 0.35 pF | 0.048 / 31.4 | 0.049 / 31.1 | 0.059 / 27.9 | 0.101 / 23.8 | 0.104 / 23.7 | 0.107 / 23.5 |
| bridge 0.4 pF | 0.050 / 30.7 | 0.050 / 30.5 | 0.062 / 27.3 | 0.109 / 23.2 | 0.112 / 23.1 | 0.115 / 22.9 |

Estimated total through loss of the 41 mm coupler, IL_est = (|S21|_3D - 0.18*|S21|_through) * f/300 MHz + QS conductor loss (0.034 dB @144, 0.072 dB @450); 0.18 removes the 9 mm of leads; kappa of the 3-D model is matched to tan-delta at 300 MHz so its dielectric loss is scaled with f:

| case | 144 MHz | 222 MHz | 450 MHz |
|---|---|---|---|
| plain | 0.051 | 0.073 | 0.162 |
| plain | 0.057 | 0.088 | 0.207 |
| 0.1 pF | 0.051 | 0.075 | 0.173 |
| 0.2 pF | 0.052 | 0.079 | 0.191 |
| 0.3 pF | 0.053 | 0.082 | 0.211 |
| quasi-static model (0.2 pF, 41.2 mm) | 0.054 | - | 0.154 |

### Geometry family `bend0`: secondary bends away at the section ends

Coupling S31 / isolation S41 / directivity D (dB), ideal 50 ohm lumped ports:

| case | 144 MHz | 148 MHz | 222 MHz | 420 MHz | 435 MHz | 450 MHz | D min (144-148, 420-450) |
|---|---|---|---|---|---|---|---|
| plain, L = 41 mm | -32.6 / -43.2 / **10.6** | -32.4 / -42.9 / **10.6** | -28.9 / -39.3 / **10.3** | -23.8 / -33.2 / **9.4** | -23.6 / -32.9 / **9.3** | -23.3 / -32.6 / **9.2** | 9.2 |
| bridge 0.1 pF/end, L = 41 mm | -31.2 / -50.7 / **19.5** | -31.0 / -50.4 / **19.4** | -27.6 / -46.3 / **18.7** | -22.7 / -39.0 / **16.4** | -22.4 / -38.6 / **16.2** | -22.2 / -38.2 / **16.0** | 16.0 |
| bridge 0.15 pF/end, L = 41 mm | -30.6 / -60.3 / **29.7** | -30.4 / -59.9 / **29.6** | -27.0 / -53.9 / **26.9** | -22.1 / -44.1 / **21.9** | -21.9 / -43.5 / **21.7** | -21.7 / -43.0 / **21.4** | 21.4 |
| bridge 0.175 pF/end, L = 41 mm | -30.3 / -61.1 / **30.8** | -30.0 / -60.8 / **30.7** | -26.7 / -55.4 / **28.8** | -21.8 / -46.3 / **24.5** | -21.6 / -45.8 / **24.2** | -21.4 / -45.3 / **23.9** | 23.9 |
| bridge 0.2 pF/end, L = 41 mm | -30.0 / -55.2 / **25.2** | -29.7 / -54.9 / **25.2** | -26.4 / -51.4 / **25.0** | -21.6 / -46.0 / **24.4** | -21.4 / -45.7 / **24.3** | -21.1 / -45.4 / **24.3** | 24.3 |
| bridge 0.225 pF/end, L = 41 mm | -29.7 / -51.1 / **21.4** | -29.5 / -50.9 / **21.4** | -26.1 / -47.6 / **21.5** | -21.3 / -43.5 / **22.2** | -21.1 / -43.4 / **22.2** | -20.9 / -43.2 / **22.3** | 21.4 |
| bridge 0.25 pF/end, L = 41 mm | -29.4 / -48.3 / **18.9** | -29.2 / -48.0 / **18.9** | -25.8 / -44.8 / **19.0** | -21.1 / -40.9 / **19.8** | -20.9 / -40.8 / **19.9** | -20.7 / -40.6 / **20.0** | 18.9 |
| bridge 0.3 pF/end, L = 41 mm | -28.9 / -44.4 / **15.5** | -28.6 / -44.2 / **15.5** | -25.3 / -40.9 / **15.6** | -20.6 / -36.9 / **16.2** | -20.4 / -36.7 / **16.3** | -20.2 / -36.6 / **16.3** | 15.5 |

Through loss -S21 [dB] / return loss RL [dB] (port 1 side):

| case | 144 | 148 | 222 | 420 | 435 | 450 |
|---|---|---|---|---|---|---|
| through line only (same leads, no coupler) | 0.039 / 37.8 | 0.039 / 37.6 | 0.037 / 34.5 | 0.040 / 30.0 | 0.040 / 29.8 | 0.040 / 29.6 |
| plain 41 mm | 0.039 / 38.4 | 0.040 / 38.2 | 0.043 / 35.1 | 0.059 / 30.6 | 0.061 / 30.4 | 0.062 / 30.2 |
| bridge 0.1 pF | 0.042 / 35.8 | 0.042 / 35.6 | 0.045 / 32.4 | 0.065 / 28.1 | 0.067 / 27.9 | 0.069 / 27.7 |
| bridge 0.15 pF | 0.042 / 34.7 | 0.042 / 34.5 | 0.047 / 31.3 | 0.070 / 27.0 | 0.072 / 26.8 | 0.074 / 26.6 |
| bridge 0.175 pF | 0.042 / 34.2 | 0.042 / 34.0 | 0.048 / 30.8 | 0.073 / 26.5 | 0.075 / 26.3 | 0.078 / 26.2 |
| bridge 0.2 pF | 0.043 / 33.8 | 0.043 / 33.5 | 0.049 / 30.4 | 0.075 / 26.1 | 0.077 / 25.9 | 0.079 / 25.7 |
| bridge 0.225 pF | 0.044 / 33.3 | 0.044 / 33.1 | 0.050 / 29.9 | 0.078 / 25.7 | 0.080 / 25.5 | 0.083 / 25.3 |
| bridge 0.25 pF | 0.044 / 32.9 | 0.044 / 32.7 | 0.051 / 29.5 | 0.081 / 25.3 | 0.083 / 25.1 | 0.086 / 24.9 |
| bridge 0.3 pF | 0.046 / 32.1 | 0.046 / 31.9 | 0.053 / 28.7 | 0.088 / 24.5 | 0.090 / 24.3 | 0.093 / 24.2 |

Estimated total through loss of the 41 mm coupler, IL_est = (|S21|_3D - 0.18*|S21|_through) * f/300 MHz + QS conductor loss (0.034 dB @144, 0.072 dB @450); 0.18 removes the 9 mm of leads; kappa of the 3-D model is matched to tan-delta at 300 MHz so its dielectric loss is scaled with f:

| case | 144 MHz | 222 MHz | 450 MHz |
|---|---|---|---|
| plain | 0.050 | 0.072 | 0.154 |
| 0.1 pF | 0.051 | 0.073 | 0.164 |
| 0.2 pF | 0.051 | 0.076 | 0.180 |
| 0.3 pF | 0.053 | 0.080 | 0.200 |
| quasi-static model (0.2 pF, 41.2 mm) | 0.054 | - | 0.154 |

### SMA edge-launch approximation (shunt C at both main-line connector reference planes)

| case | 144 MHz | 148 MHz | 222 MHz | 420 MHz | 435 MHz | 450 MHz | D min (144-148, 420-450) |
|---|---|---|---|---|---|---|---|
| b0_cap0.2_sma0.3 | -30.0 / -55.0 / **25.0** | -29.7 / -54.7 / **25.0** | -26.4 / -51.0 / **24.6** | -21.6 / -44.9 / **23.3** | -21.4 / -44.6 / **23.2** | -21.2 / -44.2 / **23.1** | 23.1 |
| b0_cap0.2_sma0.4 | -30.0 / -54.9 / **24.9** | -29.7 / -54.6 / **24.9** | -26.4 / -50.8 / **24.4** | -21.6 / -44.4 / **22.8** | -21.4 / -44.0 / **22.7** | -21.2 / -43.7 / **22.5** | 22.5 |
| b0_cap0.2_sma0.5 | -30.0 / -54.8 / **24.8** | -29.7 / -54.5 / **24.8** | -26.4 / -50.6 / **24.2** | -21.6 / -43.9 / **22.3** | -21.4 / -43.5 / **22.1** | -21.2 / -43.2 / **22.0** | 22.0 |
| b0_plain41_sma0.4 | -32.6 / -43.1 / **10.5** | -32.4 / -42.9 / **10.5** | -28.9 / -39.1 / **10.2** | -23.8 / -32.8 / **9.0** | -23.5 / -32.4 / **8.9** | -23.3 / -32.1 / **8.8** | 8.8 |
| cap0.2_sma0.3 | -29.1 / -58.7 / **29.6** | -28.9 / -58.3 / **29.4** | -25.6 / -52.5 / **26.9** | -20.9 / -43.0 / **22.1** | -20.7 / -42.5 / **21.8** | -20.5 / -42.0 / **21.5** | 21.5 |
| cap0.2_sma0.4 | -29.1 / -58.3 / **29.1** | -28.9 / -57.9 / **29.0** | -25.6 / -51.9 / **26.4** | -20.9 / -42.3 / **21.4** | -20.7 / -41.8 / **21.2** | -20.5 / -41.3 / **20.9** | 20.9 |
| cap0.2_sma0.5 | -29.1 / -57.8 / **28.7** | -28.9 / -57.4 / **28.5** | -25.6 / -51.4 / **25.8** | -20.9 / -41.7 / **20.8** | -20.7 / -41.2 / **20.5** | -20.5 / -40.7 / **20.3** | 20.3 |
| plain41_sma0.4 | -31.5 / -41.9 / **10.4** | -31.2 / -41.7 / **10.4** | -27.8 / -37.9 / **10.1** | -22.8 / -31.6 / **8.7** | -22.6 / -31.2 / **8.6** | -22.4 / -30.8 / **8.5** | 8.5 |

-S21 / RL [dB]:

| case | 144 | 148 | 222 | 420 | 435 | 450 |
|---|---|---|---|---|---|---|
| b0_cap0.2_sma0.3 | 0.044 / 31.9 | 0.044 / 31.6 | 0.050 / 28.4 | 0.079 / 24.2 | 0.081 / 24.0 | 0.083 / 23.9 |
| b0_cap0.2_sma0.4 | 0.045 / 31.1 | 0.045 / 30.9 | 0.051 / 27.7 | 0.080 / 23.5 | 0.083 / 23.3 | 0.085 / 23.1 |
| b0_cap0.2_sma0.5 | 0.045 / 30.5 | 0.045 / 30.2 | 0.052 / 27.0 | 0.082 / 22.8 | 0.084 / 22.6 | 0.086 / 22.4 |
| b0_plain41_sma0.4 | 0.041 / 34.3 | 0.041 / 34.1 | 0.043 / 30.8 | 0.061 / 26.4 | 0.063 / 26.2 | 0.065 / 26.0 |
| cap0.2_sma0.3 | 0.046 / 31.7 | 0.046 / 31.5 | 0.053 / 28.3 | 0.085 / 24.1 | 0.087 / 24.0 | 0.090 / 23.8 |
| cap0.2_sma0.4 | 0.045 / 31.0 | 0.045 / 30.8 | 0.054 / 27.6 | 0.088 / 23.4 | 0.090 / 23.2 | 0.093 / 23.1 |
| cap0.2_sma0.5 | 0.046 / 30.4 | 0.046 / 30.1 | 0.054 / 26.9 | 0.088 / 22.7 | 0.091 / 22.5 | 0.093 / 22.4 |
| plain41_sma0.4 | 0.042 / 34.1 | 0.042 / 33.9 | 0.046 / 30.7 | 0.067 / 26.3 | 0.069 / 26.1 | 0.071 / 25.9 |
| through41_sma0.4 | 0.038 / 34.2 | 0.038 / 33.9 | 0.039 / 30.7 | 0.043 / 26.2 | 0.044 / 26.0 | 0.044 / 25.8 |

### Diagnostics at C = 0.2 pF (lead3 family)

| case | 144 MHz | 148 MHz | 222 MHz | 420 MHz | 435 MHz | 450 MHz | D min (144-148, 420-450) |
|---|---|---|---|---|---|---|---|
| reference (ny=6, nz=6, hx=1.0, yp=-8, lead=3) | -29.1 / -59.9 / **30.8** | -28.9 / -59.5 / **30.6** | -25.6 / -54.0 / **28.4** | -20.9 / -44.8 / **23.9** | -20.7 / -44.3 / **23.6** | -20.5 / -43.8 / **23.3** | 23.3 |
| diag_fine_cap0.2 | -29.2 / -59.7 / **30.4** | -29.0 / -59.3 / **30.3** | -25.6 / -54.0 / **28.3** | -21.0 / -45.0 / **24.0** | -20.8 / -44.5 / **23.7** | -20.6 / -44.0 / **23.5** | 23.5 |
| diag_lead1.5_cap0.2 | -29.5 / -57.8 / **28.2** | -29.3 / -57.5 / **28.2** | -26.0 / -53.3 / **27.3** | -21.2 / -45.9 / **24.6** | -21.0 / -45.5 / **24.5** | -20.8 / -45.0 / **24.3** | 24.3 |
| diag_yp4_cap0.2 | -29.2 / -58.6 / **29.5** | -28.9 / -58.3 / **29.4** | -25.6 / -53.2 / **27.6** | -20.9 / -44.4 / **23.5** | -20.7 / -43.9 / **23.2** | -20.5 / -43.5 / **23.0** | 23.0 |
