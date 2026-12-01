# Independent review: 3-D FDTD (openEMS) study vs quasi-static (QS) study of the rig-iq rev 0.7 VHF/UHF coupler

Reviewer's own work; the two studies' files were only read (the QS module was imported read-only to reproduce its numbers). Scripts, data and plots are in `review/`.
Nothing here was measured. All numbers are simulation, and the 3-D numbers inherit that simulator's limits (section 3).

## 0. Verdict in ten lines

1. **Do the studies differ?** Only in one thing: the directivity of the bridged coupler at the compensation null. Coupling (within 0.0–0.2 dB), plain-coupler directivity (within 1.4 dB), 0.1 and 0.3 pF directivity (within 1.5 dB), and through loss (0.147 vs 0.154 dB at 450 MHz once the 3-D estimate is done correctly) agree. D at 0.2 pF is 29.5/31.1 dB (QS) against 25.2/24.3 dB (3-D) at 144/450 MHz, a gap of 4–7 dB.
2. **Why?** The 3-D line is a **47.9 ohm line driven from 50 ohm ports**. The coupler's even/odd null is a few-percent effect, so a 4 % reference-impedance error is enough. Re-running the same 3-D geometry and mesh with ports set to 47.9 ohm gives D = 36.3 / 30.5 dB at 144 / 450 MHz and RL 40.9 / 34.3 dB, the QS values. Putting a 47.9 ohm line into the QS model gives 24.2 / 24.7 dB, almost exactly the 3-D numbers.
3. **Is the 47.9 ohm real?** It is a discretisation artefact of the FDTD mesh. The static field solution for the 3-D study's own stack (flush mask) is 49.99 ohm for the w = 0.34 mm line (my FEM; on the QS-style stack the QS study's own solver agrees with it to 0.3 %). Z0 of the FDTD line rises with mesh density: 47.94 (6 cells per strip/substrate, production), 48.23 (10), 48.71 (14). At 10 cells the coupler's D rises by 1.3–1.5 dB (25.7 dB at 450 MHz) with no other change.
4. **Not the cause:** the un-mitred 90 degree bends (a 50 % mitre changes D by +0.1 dB), the capacitor's finite pad, dispersion. The 3-D study said it "could not identify the single dominant term"; this is it.
5. **The 3-D study's convergence claim ("D within 0.4 dB, so not a mesh artefact") is wrong.** It tested ny = nz = 8 on the `lead3` layout only, where Z0 barely moves. D is extremely sensitive to Z0 (about 0.3–0.5 dB per 0.1 ohm near the null).
6. **Neither number is "the" hardware number.** A real board's line impedance deviates from the 50.0 ohm design by a few percent (JLC's impedance tolerance is commonly quoted as +-10 %, verify with the board house; h, w and er each contribute), and D at the null is a steep function of that deviation, of the capacitor value and of the connector reflections. QS with realistic spreads (section 5) gives a median of about 24–26 dB at 0.2 pF and P(D >= 20 dB) of about 80–90 %, which is, by luck, the number the 3-D study ended up recommending (20–25 dB). With the cap chosen per board from a 0.05 pF-step set on the NanoVNA, about 30 dB is reachable (median 30, P(D >= 25) of 93–99 %).
7. **h = 0.2104 mm is confirmed** as JLC's calculator value for the 7628 prepreg between L1 and L2 (JLC's public FAQ shows only the nominal "0.2 mm"). A wrong h would hurt mostly through Z0 and the null location: h = 0.200 mm gives sqrt(ZeZo) = 48.6 ohm and D(0.2 pF) = 24.8 dB; section 2.
8. **Real errors found**: QS: the D closed form in the text is off by a factor 2 (6 dB; numbers are from the exact model and are right), linear gap interpolation makes k 2 % high (coupling 0.14 dB too strong, 1 mm too short), D claimed for a perfect-50 ohm line without a Z0 sensitivity. 3-D: the Z0 bias and the wrong convergence claim above, an IL rescaling that overstates loss by about 0.03 dB (0.180 vs about 0.147 dB), RL numbers contaminated by the same 4 % line error, and the SMA-launch sensitivity measured on that biased baseline. Details in section 6.
9. **Design for** about 25 dB typical / 20 dB worst case at the VNA ports (not 30), and about 22-24 dB (rms) in the system at 450 MHz once real connector launches (RL 25 dB) are in. 0.2 pF stays as the nominal value, but treat 0.15–0.25 pF as the trim range (section 5).
10. IL: coupler alone about 0.15 dB at 450 MHz (QS 0.154 dB, 3-D re-derived 0.147 dB, independent 0.152 dB). The honest uncertainty is the conductor loss (0.072 dB in QS; an empirical Hammerstad-Jensen formula would give about 0.10 dB, i.e. IL about 0.18 dB), so the 0.2 dB budget with two launches is at risk, but less so than the 3-D study states.

![D vs C and Z](review/plots/D_vs_C_and_Z.png)

(`review/plots/D_vs_C_and_Z.png`. Left: min D vs bridge C. Black squares are the 3-D study (ports 50 ohm), stars are my 3-D runs with ports 47.9 ohm, the dashed curve is QS with a 47.9 ohm line, the solid curve QS with a 50.0 ohm line. Right: D vs line impedance error.)

---

## 1. Independent re-derivation of the QS numbers (task 1)

### 1.1 Modal data (w = 0.3375 mm, gap 0.35 mm, h = 0.2104, er = 4.4, t = 40.6 um, mask 3.8)

I used three things that share no code with `fdsolver.py`:

* **Hammerstad-Jensen / Kirschning-Jansen closed forms** (`qs_indep.py`: `hj_single`, `kj_coupled`). They do not include metal thickness or soldermask, so they can only check the geometry without those.
* **Own 2-D FEM** (`fem2d.py`, scikit-fem P1 triangles, graded mesh, strips with true thickness, mask as in the studies, box 20 mm; 60 mm gives the same numbers to 0.01 ohm).
* The QS study's own `fdsolver.py` (run read-only for comparison).

| case | Z0e | Z0o | eps_e | eps_o | sqrt(ZeZo) | k |
|---|---|---|---|---|---|---|
| closed form (KJ), t = 0, no mask | 59.62 | 51.15 | 3.486 | 3.049 | 55.2 | |
| my FEM, t = 0, no mask | 59.31 | 50.93 | 3.484 | 3.051 | 55.0 | |
| study FD, t = 6.6 um, no mask | 58.70 | 50.20 | 3.460 | 3.015 | 54.3 | |
| **my FEM, QS-study stack** (t = 40.6 um, mask 30.5/15.2 um, 15.2 um side coat) | **55.21** | **45.26** | **3.603** | **3.131** | **49.99** | **0.0990** |
| study FD, same stack (grid-snapped) | 55.25 | 45.46 | 3.607 | 3.143 | 50.12 | 0.0972 |
| QS key numbers (interpolated in gap) | 55.34 | 45.19 | 3.61 | 3.14 | 50.01 | 0.1010 |
| my FEM, **3-D-study stack** (mask flush with copper, 15.2 um on top), w = 0.3375 | 55.00 | 44.98 | 3.631 | 3.170 | 49.74 | 0.1003 |
| same, w = 0.34 (as simulated in 3-D) | 54.78 | 44.82 | 3.632 | 3.171 | 49.55 | |
| single line w = 0.34, t = 40.6 um: QS-style mask / 3-D-style mask / no mask | 50.24 / 49.99 / 52.13 | | eps 3.39 / 3.43 / 3.15 | | | |

* My FEM reproduces the closed form to 0.5 % (so the FEM is trustworthy) and the QS study's solver to 0.1–0.4 % on the actual stack. The study's solver is 1.5 % low in the t ~ 0, no-mask comparison (partly its 6.6 um thickness, the rest its 8 mm box); that is irrelevant for the real stack.
* skrf `MLine` (HJ + Kirschning) single line w = 0.34, t = 40.6 um, no mask: 52.22 ohm, which agrees with my FEM (52.13).
* **Mask and thickness drop Z0 from about 55 to 50 ohm.** A 3-D model without mask gives 55 ohm, as the 3-D study notes. Both stacks give 50.0 for the single 0.34 mm line, so a correct 3-D solver must give about 50, not 47.9.
* The QS study's modal data are correct. One small flaw: it interpolates Ze, Zo linearly between sweep gaps of 0.3036 and 0.396 mm, which gives k = 0.1010 against 0.0990 solved directly at 0.35 mm. Effect: coupling 0.14 dB too strong (my model: -30.14 dB at 41.2 mm, 42.2 mm needed for -30.0 dB). Immaterial for the design.

### 1.2 Coupler S-parameters, bridge-cap theory, D formula

* Two independent implementations of the coupler: (a) my analytic even/odd ABCD code and (b) a **brute-force circuit**: a 412-section coupled LC ladder (L and C matrices built from Ze, Zo, eps_e, eps_o; mutual C and L) with the capacitor as an explicit element between the two line-end nodes, solved by nodal analysis with four 50 ohm terminations (`t_ladder.py`). They agree to every printed digit (S11, S21, S31, S41 at 144/222/450 MHz for 0, 0.1, 0.2, 0.3 pF). This verifies both the S-matrix algebra (S31 = (S11e - S11o)/2 etc.) and the **"bridging C = 2C shunt in the odd mode only"** statement. (Odd mode: lines at +V and -V, voltage across the cap 2V, so each line sees 2C to the symmetry plane; even mode: no current.)
* First-order null condition (checked against the exact model): S41 ~ 0.5 e^(-j theta)(-j(theta_e - theta_o) + j 2 omega C Z0), so **C_opt = delta * l * sqrt(eps_avg)/(c * Z_port)**, delta = (sqrt(eps_e) - sqrt(eps_o))/(sqrt(eps_e) + sqrt(eps_o)) = 0.035, l = 41.2 mm. That gives 0.177 pF; the exact optimum is 0.186 pF. The null is frequency independent to first order, which is why 0.2 pF works at both 144 and 450 MHz in the model. It also shows that C_opt scales with the **coupled length l and delta**, and that the null depth is set by how closely C, l, delta and Z_port/Z0 match; each of these is a few-percent quantity.
* **D formula in the QS text is wrong by a factor 2.** `RESULTS.md` says D ~ 20 log(2k/Delta) with Delta ~ 0.035 and "at k ~ 0.1 that is ~ 10 dB". With those numbers 20 log(0.2/0.035) = 15.1 dB, not 10. The correct plain-coupler result is D ~ 20 log(k/delta) = 20 log(0.099/0.035) = 9.0 dB (|S31| ~ k theta, |S41| ~ delta theta). All numerical results in the study come from the exact model and match this (8.3–9.2 dB), so only the explanatory sentence is wrong.

### 1.3 My independent QS values (L = 41.2 mm, ideal 50 ohm ports, 144 / 450 MHz)

Conductor loss by Wheeler's incremental-inductance rule on my FEM (all metal walls recede by delta, ground included; delta-converged: 1.21 dB/m smooth at 450 MHz for the single line, independent of mesh and delta), dielectric loss with the usual filling-factor formula (matches skrf's 1.08 dB/m), 2 um rms Hammerstad roughness as in the QS study.

| | S31 | S41 | D | IL | RL |
|---|---|---|---|---|---|
| plain | -33.0 / -23.9 | -42.0 / -32.2 | 9.0 / 8.3 | 0.051 / 0.139 | 62 / 53 |
| 0.1 pF | -31.5 / -22.5 | -49.1 / -38.9 | 17.6 / 16.4 | 0.052 / 0.144 | 49 / 41 |
| 0.2 pF | -30.1 / -21.4 | -60.3 / -53.3 | 30.2 / 31.9 | 0.053 / 0.152 | 41.9 / 34.3 |
| 0.3 pF | -29.0 / -20.5 | -45.3 / -36.7 | 16.3 / 16.2 | 0.055 / 0.163 | 38.1 / 30.7 |

Optimum C (min D over 144–148 and 420–450 MHz): 0.186 pF, D_min 36.7 dB (QS study 0.184 pF, 36.5 dB). 0.2 pF is a slightly high standard value; D_min = 30.2 dB there.
Plain coupler at 57.6 mm: D_min 7.5 dB (QS 7.9).
IL at 450 MHz for 0.2 pF: 0.152 dB total, of which 0.034 dB is simply the power delivered to the coupled port; roughness 0 / 2 / 4 um: 0.134 / 0.152 / 0.173 dB (QS study 0.136 / 0.154 / 0.176).

**Conclusion of task 1: the QS study's modal data, coupler algebra and numbers are reproduced** (S31 to 0.1 dB, D to 0.7 dB, IL to 0.003 dB, RL to 0.2 dB). The only mistakes are the D prose formula and the gap interpolation.

**One genuine uncertainty:** the conductor loss. An empirical Hammerstad-Jensen formula (skrf `MLine`) gives 2.0 dB/m smooth at 450 MHz (w = 0.34, t = 40.6 um) against 1.21 dB/m from Wheeler on the FEM fields (and 1.27 in the QS study). I trust Wheeler more (skin depth 3 um is far below all dimensions; it is the standard exact approach), but if HJ were right the 450 MHz IL would be about 0.18 dB instead of 0.15.

---

## 2. Is h = 0.2104 mm right? (task 2)

* A public copy of JLCPCB's impedance-calculator stack data lists JLC04161H-7628 as: L1 Cu 0.035 mm, **prepreg 7628 (49 % RC) L1-L2 0.2104 mm**, L2 Cu 0.0152, core 1.065 mm (er 4.43), prepreg L3-L4 0.2104 mm, "post-lamination thickness"; **er = 4.4 for the 7628 prepreg ("calculated backward by measurements")**. Source: gist `biergaizi/21954da168b29b4435d420730ff26b17` (via gist-githubusercontent mirror). So 0.2104 mm and er 4.4 are confirmed. I could not fetch a primary JLCPCB page that prints the number: the JLCPCB FAQ shows the nominal "JLC7628 stackup ... Prepreg 7628 0.2 mm", and the JLCPCB impedance-calculator guide lists only copper (1.6 mil outer), mask (er 3.8, 1.2/0.6 mil) and notes that thicknesses are post-lamination.
* Caveats: the number assumes JLC's standard residual-copper rate; an L2 that is a solid plane under the coupler (high residual copper) tends to give a slightly thinner/thicker dielectric than the nominal calculator figure (unknown, order 5 %). The tolerance must be treated as about +-5 %.
* **Effect of a different h** (QS model re-run with my FEM modal data; w = 0.3375, gap 0.35, L = 41.2 mm, 0.2 pF; `t_h_effect.py`):

| h [mm] | sqrt(ZeZo) | k | S31@144 / 450 | D(0.2 pF) min | best C, D_min there |
|---|---|---|---|---|---|
| 0.180 | 45.7 | 0.082 | -31.4 / -22.8 | 18.7 | 0.150 pF, 23.4 |
| 0.190 | 47.2 | 0.088 | -31.0 / -22.3 | 21.4 | 0.162, 26.2 |
| 0.200 | 48.6 | 0.093 | -30.6 / -21.9 | 24.8 | 0.174, 30.1 |
| **0.2104** | **50.0** | **0.099** | **-30.1 / -21.4** | **30.2** | **0.186, 36.7** |
| 0.220 | 51.2 | 0.104 | -29.8 / -21.0 | 41.9 | 0.196, 51.4 |
| 0.230 | 52.5 | 0.110 | -29.4 / -20.6 | 34.2 | 0.210, 37.2 |

Coupling moves by only 0.2 dB per 0.01 mm of h. The null moves by a lot: the optimum C follows h (0.15 to 0.21 pF over 0.18 to 0.23 mm) and D at a fixed 0.2 pF swings from 19 to 42 dB. With h = 0.200 mm instead of 0.2104 (the rounded nominal) the design would be 25 dB, which is the 3-D study's number.

---

## 3. Audit of the 3-D setup (task 3)

### 3.1 What I checked in `coupler3d.py` and what I found

| item | finding |
|---|---|
| mesh | 6 cells across each strip and across the 0.35 mm gap (0.057 / 0.058 mm), 6 cells in the 0.2104 mm substrate (0.035 mm), 1–3 cells in the 40.6 um copper, 1 cell in the 15 um mask, 1.0 mm (0.5 near caps) along x, about 2.3e5 cells. Coarse for the strip-edge field singularities; see 3.2 (Z0 not converged). |
| ports | openEMS `LumpedPort`, 50 ohm, one 0.5 mm cell, at the end of each line; no de-embedding; reference planes are the port boxes; 4.5 mm main-line leads and 7.3 mm secondary leads included. The ABCD extraction of a through line (47.9 ohm) is not a port artefact: fitting the through-line S11/S21 with Z0, eps_eff, loss plus series L / shunt C at each port gives Z0 = 47.94 (plain) or 48.07 (with parasitics, fitted L about 0, C about 0). The S11 ripple alone (-37.8 dB @144, -29.6 dB @450) is exactly that of a 47.9 ohm line in a 50 ohm system: Gamma = 0.0215, |S11| = 2 Gamma sin(beta l) = -38.6 / -29.7 dB. |
| S-parameters | `uf_ref / uf_inc` of port 1, all ports identical; correct for single-port excitation (I confirmed the R = 47.9 run is self-consistent: coupling unchanged, RL jumps to the QS value). |
| termination | closed PEC box 12–13 mm from the board, Mur at the x-ends, below cut-off (TE10 of a 32 mm box is about 4.7 GHz); no concern. Static box effect on Z0 is nil (FEM: 20 mm vs 60 mm box differ by 0.01 ohm). |
| lumped C | validated against a series-C line (good); 0.5 mm wide, centred 0.25 mm inside the section end; first-order position-independent (see 3.4). |
| numerical floor | EndCriteria 1e-6 (-60 dB energy). S41 values of -55 to -66 dB (D > 30 dB at 144 MHz) are close to what a -60 dB truncation can resolve; treat D above about 30 dB at 144 MHz as +-3 dB. At 450 MHz S41 is -45 to -52 dB, safe (the repeat runs agree to 0.3 dB). |
| IL estimate | see 3.5. |

### 3.2 The 47.9 ohm line is an FDTD artefact, and it biases D

* **Static reference.** FEM on the 3-D study's exact stack (flush mask 40.6 um between traces, 15.2 um over the strip footprint): single w = 0.34 mm line 49.99 ohm, eps_eff 3.425; coupled pair at w = 0.34: sqrt(ZeZo) = 49.55 ohm. The FDTD gives 47.9 ohm with eps_eff matching: the velocity is right and the impedance 4.2 % low, i.e. C about 4 % too large and L about 4 % too small, the usual PEC-edge signature.
* **Convergence of the FDTD line (through line 50 mm, ny = nz = n, review runs):**

| cells per strip / substrate (n) | Z0 [ohm] (ABCD, 100–450 MHz) | S11 at 450 MHz |
|---|---|---|
| 6 (production) | 47.94 | -29.6 dB |
| 10 | 48.23 | -30.9 |
| 14 | 48.71 | -33.5 |
| static field solution (FEM) | 49.99 | |

Z0 climbs monotonically and is clearly not converged; the extrapolation is uncertain (about 49–50). So "Z0 error is a discretisation effect" is right (the 3-D study says so itself), but it concluded the effect "sets the S11 floor" only. **It also sets D.**
* **Proof 1 (reference impedance).** Same geometry, same mesh, same bend, ports changed to 47.9 ohm (`rv_b0_cap0.2_R47.9`), 0.2 pF, `bend0`:

| | S31 @144/450 | S41 @144/450 | D @144 / 450 | D min over bands | RL @144 / 450 |
|---|---|---|---|---|---|
| 3-D study, ports 50 | -29.97 / -21.15 | -55.2 / -45.4 | 25.2 / 24.3 | 24.3 | 33.8 / 25.7 |
| **review run, ports 47.9** | -29.97 / -21.12 | -66.3 / -51.7 | **36.3 / 30.5** | **30.5** | **40.9 / 34.3** |
| QS (my FEM data, 50.0 ohm line) | -30.1 / -21.4 | -60.3 / -53.3 | 30.2 / 31.9 | 30.2 | 41.9 / 34.3 |

Coupling is identical; isolation improves by 11 / 6 dB; RL becomes the QS value. The 5 dB directivity gap is a **reference-impedance mismatch**, nothing else. At 0.175 pF with ports 47.9 (`rv_b0_cap0.175_R47.9`): D = 30.8 (144) / 25.0 (450), min 25.0, so the matched-3-D optimum is at or above 0.2 pF (QS: 0.186), which is a +0.01–0.02 pF shift; not bracketed with only two points.
* **Proof 2 (QS reproduces the 3-D study with the wrong Z0).** In the QS model (independent code) scale Ze, Zo by 47.9/50 while keeping eps and the 50 ohm ports: D(0.2 pF) = 24.0 / 24.0 / 24.1 / 24.3 / 24.3 dB at 144 / 148 / 222 / 435 / 450 MHz (3-D study: 25.2 / 25.2 / 25.0 / 24.3 / 24.3), D(0.1 pF) = 20.1 / 17.4 (3-D 19.5 / 16.0), D(0.3 pF) 14.9 / 15.1 (3-D 15.5 / 16.3), RL 35.1 / 26.6 dB (3-D 33.8 / 25.7). The whole family of 3-D curves is reproduced to 1–2 dB with one change. (`t_mismatch.py`, plot left panel.)
* **Proof 3 (mesh).** Production mesh n = 6: D = 25.2 / 24.3 (144 / 450); n = 10 (`rv_b0_cap0.2_n10`, line Z0 48.2): **26.5 / 25.7**, RL 35.3 / 27.4 dB. D moves 1.3–1.5 dB for 0.3 ohm of Z0. The study's check (ny = nz = 8, `lead3`) showed 0.4 dB because that run does not move Z0 much; it did not test what matters.
* **Why D is so sensitive to Z0.** C_opt depends on Z_port/Z_line (the shunt susceptance 2 omega C is compared with the 50 ohm port), and the null depth is 20 log(k / (delta * dC/C_opt)): a 4 % impedance error costs as much D as a 25 % capacitor error at 0.2 pF (both give about 24 dB). The sensitivity curve (right panel of the plot): D(0.2 pF) is 30.0 dB at 0 %, 24.0 at -4 %, 19.1 at -10 %, but 43.6 at +4 % (the null is on the other side) and 26.4 at +10 %.

### 3.3 Do the 90 degree bends, the cap placement or the pads explain the gap?

* **Bends: no.** 50 % mitre of both secondary corners (`rv_b0_cap0.2_mitre`, ports 50): D = 25.3 / 24.3 vs 25.2 / 24.3 un-mitred (+0.1 dB), coupling and RL identical to 0.1 dB. The 3-D study's guess that a mitred bend "would probably help" is falsified.
* **Cap position: first-order irrelevant.** For a shunt element in the odd mode the S41 contribution is e^(-j theta_o) (y/2) independent of where along the line the element sits, so the 0.25 mm offset of the lumped C inside the section end does not matter. What does matter is coupled length beyond the cap: the `lead3` layout (3 mm parallel secondary beyond each cap) adds about 14 % coupled length, so by C_opt ~ l the optimum moves from 0.19 to 0.21–0.22 pF, as that study observed (0.225), and D(f) acquires a slope because the extra length is uncompensated. That is a correct and useful finding of the 3-D study (layout rule 5.3).
* **Pad parasitic: not in the 3-D model, but small.** A 2-D FEM of a 0402 body (0.5 mm tall, over the gap, 0.5 mm wide) adds 0.007 pF (eps 4.4) / 0.018 pF (eps 10) / 0.05 pF (eps 30, an upper bound) to the bridging C; the trace gap itself carries 0.004 pF per 0.5 mm. So real parasitics shift the effective C by about 0.01–0.05 pF (5–25 %), enough to matter (a 20 % C error costs about 8 dB near the null) but not to explain 5 dB by themselves, and in the 3-D model they are absent anyway.

### 3.4 Residual QS vs 3-D difference after the artefact is removed

3-D (ports 47.9) vs QS (50.0 ohm line): coupling identical, RL identical, D 36.3 / 30.5 vs 30.2 / 31.9 (144 / 450), and the 3-D optimum at or above 0.2 pF vs 0.186 pF in QS. Residual differences are within what a 5–10 % shift in the effective bridging C or coupled length produces (the lumped cap sits inside a 0.5 mm region, the secondary's vertical leg adds some coupled length at each end, the 144 MHz S41 is near the numerical floor). This is within the accuracy of both models.

### 3.5 Loss rescaling for IL

The 3-D study's IL_est = (|S21|_3D - 0.18 |S21|_line) f/300 MHz + QS conductor loss multiplies the **whole** simulated loss by f/300, but only the dielectric part scales that way. The raw 3-D -S21 at 450 MHz (0.2 pF, 0.0795 dB) contains 0.0336 dB of power delivered to the coupled port (frequency-dependent through the coupling law, not through tan delta), 0.0116 dB of mismatch loss (caused by the 47.9 ohm artefact: 0.0016 dB in my matched-port run) and 0.0338 dB of kappa-dielectric dissipation. Scaling all three by 1.5 overstates by (0.5)(0.034 + 0.012) = 0.023 dB at 450 MHz. Redone from the same S-parameters (`il_check.py`): dielectric dissipation of the section x f/300 + coupling loss + QS conductor loss:

| | 144 MHz | 450 MHz |
|---|---|---|
| QS study | 0.054 | 0.154 |
| 3-D study estimate | 0.051 | 0.180 |
| 3-D re-derived (study's data, 0.2 pF) | 0.053 | 0.147 |
| 3-D re-derived (my matched-port run) | 0.052 | 0.147 |
| independent QS | 0.053 | 0.152 |

So there is no 3-D versus QS disagreement on IL. It also does not independently check the conductor loss: both use the same 0.072 dB (see 1.3 for the Wheeler vs HJ spread, 1.2 vs 2.0 dB/m).

---

## 4. Comparison table (task 4)

144 / 450 MHz unless stated. L = 41.2 mm (3-D: 41.0 mm), w = 0.3375 (3-D 0.34), gap 0.35, ideal 50 ohm ports. "3-D" = `bend0` family of the 3-D study. "3-D @47.9" = my run with the same mesh but ports 47.9 ohm (0.2 pF only; 0.175 pF run in the text). "Mine 50" = my FEM + analytic coupler (line 50.0); "mine 47.9" = same with the line scaled to 47.9 ohm (what the 3-D line does).

| parameter | QS study | 3-D study | mine, 50.0 ohm line | mine, 47.9 ohm line | 3-D @ports 47.9 | Delta (3-D - QS) | verdict |
|---|---|---|---|---|---|---|---|
| line Z0 (single 0.34, static) / sqrt(ZeZo) | 50.1 / 50.0 | **47.9** (ABCD) | 50.0 (49.99) / 49.99 | 47.9 | 47.9 | -2.1 ohm | **3-D mesh artefact** (static 3-D stack = 49.99; FDTD 47.94 / 48.23 / 48.71 at 6 / 10 / 14 cells) |
| coupling S31 (0.2 pF) | -30.0 / -21.3 | -30.0 / -21.1 | -30.1 / -21.4 | -30.2 / -21.5 | -30.0 / -21.1 | 0 / +0.2 | agree (QS k is 2 % high, 0.14 dB) |
| coupling plain (41 mm) | -32.8 / -23.7 | -32.6 / -23.3 | -33.0 / -23.9 | -33.1 / -24.0 | | +0.2 / +0.4 | agree |
| isolation S41, plain | -42.1 / -32.3 | -43.2 / -32.6 | -42.0 / -32.2 | -43.0 / -32.9 | | -1.1 / -0.3 | agree |
| isolation S41, 0.1 pF | -49.3 / -39.1 | -50.7 / -38.2 | -49.1 / -38.9 | -51.6 / -40.1 | | -1.4 / +0.9 | agree |
| **isolation S41, 0.2 pF** | -59.6 / -52.4 | -55.2 / -45.4 | -60.3 / -53.3 | -54.4 / -46.3 | **-66.3 / -51.7** | +4.4 / +7.0 | **artefact** (47.9 ohm line vs 50 ohm ports) |
| isolation S41, 0.3 pF | -45.2 / -36.5 | -44.4 / -36.6 | -45.3 / -36.7 | -44.0 / -35.7 | | +0.8 / -0.1 | agree |
| D plain | 9.2 / 8.6 | 10.6 / 9.2 | 9.0 / 8.3 | 9.9 / 8.9 | | +1.4 / +0.6 | agree (Z0 shift explains the +1) |
| D, 0.1 pF | 18.0 / 16.7 | 19.5 / 16.0 | 17.6 / 16.4 | 20.1 / 17.4 | | +1.5 / -0.7 | agree |
| **D, 0.2 pF (D min over bands)** | 29.5 / 31.1 (29.5) | 25.2 / 24.3 (24.3) | 30.2 / 31.9 (30.2) | 24.2 / 24.7 (24.2) | **36.3 / 30.5 (30.5)** | **-4.3 / -6.8** | **artefact**; 3-D with matched ports agrees with QS; n = 10 mesh already +1.4 dB |
| D, 0.3 pF | 16.3 / 16.2 | 15.5 / 16.3 | 16.3 / 16.2 | 14.9 / 15.1 | | -0.8 / +0.1 | agree |
| IL (coupler section, estimated) | 0.054 / 0.154 | 0.051 / 0.180 | 0.053 / 0.152 | 0.054 / 0.159 | 0.052 / 0.147 | -0.003 / +0.026 | 3-D estimate overstated by the f/300 scaling; physically 0.147–0.159 |
| RL (ideal ports, 0.2 pF) | 42.0 / 34.5 | 33.8 / 25.7 | 41.9 / 34.3 | 35.1 / 26.6 | 40.9 / 34.3 | -8.2 / -8.8 | **artefact** (3-D line mismatch); real RL will be set by launches, about 25 dB |
| RL plain | 62 / 52 | 38.4 / 30.2 | 62 / 53 | 41 / 32 | | | artefact |
| optimum C (maximises D min) | 0.184 pF (36.5 dB) | about 0.19 pF (24.5 dB, parabola through the sweep) | 0.186 pF (36.7 dB) | 0.173 pF (27.7 dB) | >= 0.2 pF (0.2: 30.5; 0.175: 25.0) | about +0.01 | agree within 10 %; 0.2 pF is within 0.02 pF of every optimum |
| D(C +-25 %) around 0.2 pF | 24.8 / 20.3 (ideal Z) | 21.4 / 18.9 (0.15 / 0.25 pF) | 24.3 / 20.4 | | | | agree; the real sensitivity is larger once Z0 spread is added (section 5) |

---

## 5. Practical conclusions (task 5)

### 5.1 What to design for

* **D of the coupler** (VNA ports, matched terminations): **about 25 dB typical, 20 dB as the limit you can count on** across 144–148 and 420–450 MHz. Not 30 dB: that needs a 50.0 ohm line, the exact C, ideal ports. Not "24 dB because the physics is worse in 3-D": that figure is an FDTD artefact, but it happens to be about right for a real board.
* Monte-Carlo with the independent QS model (20 000 draws, `mc_yield.py`; draws: line Z0 sigma 3.3 % (JLC +-10 % = 3 sigma), velocity mismatch eps_e - eps_o sigma 5 %, pad parasitic sigma 0.03 pF, C0G +-0.05 pF uniform on a 0.2 pF part):

| bridge C fitted | median D | P(D >= 20 dB) | P(D >= 25 dB) |
|---|---|---|---|
| 0.15 pF | 23.0 | 70 % | 38 % |
| 0.175 pF | 24.9 | 83 % | 49 % |
| **0.2 pF** | **24.5** | **81 %** | 46 % |
| 0.225 pF | 22.6 | 68 % | 36 % |
| 0.3 pF | 16.0 | 21 % | 7 % |
| best of {0.1, 0.2, 0.3}, chosen on the VNA | 26.0 | 99 % | 58 % |
| **best of {0.1, 0.15, 0.2, 0.25, 0.3}, chosen on the VNA** | **29.7** | **100 %** | **93 %** |

  With a tighter process (Z0 sigma 2 %, dEps 3 %, pad 0.02 pF) the 0.2 pF median is 26 dB and the 5-value selection gives 30.3 dB median and 99 % >= 25 dB. Scenario table in `data/mc_yield.json`.
* **System directivity** is lower still because of the terminations and connector reflections, as both studies note: D_eff = -20 log(10^(-D/20) + |Gamma|). With an intrinsic 30 dB: RL 25 dB gives 21.3 (worst phase) / 23.9 (rms), RL 30 dB gives 24.2 / 27.2. With an intrinsic 25 dB and 25 dB RL, about 19 / 22 dB. Design the 49.9 ohm termination and launches for >= 30 dB RL at 450 MHz if the tap matters at 70 cm.
* **IL:** 0.15 dB at 450 MHz for the coupler section (0.05 dB at 144), plus launches; plan 0.19–0.25 dB at 450 MHz including two SMAs, and note the conductor-loss uncertainty (+0.03 dB).

### 5.2 Does 0.2 pF stay?

Yes as the nominal part and as the centre of the trim set. All models put the optimum total bridging capacitance between 0.17 and 0.21 pF (QS 0.184, mine 0.186, 3-D matched >= 0.2), and 0.2 pF is within 0.02 pF of every optimum. But: (a) the real board adds 0.01–0.05 pF of body/pad capacitance on top of the part's nominal value, so the best *part* may be 0.15 pF; (b) the part tolerance on a 0.2 pF C0G (+-0.05 pF in the usual class; verify the datasheet, +-0.1 pF classes also exist) is as large as the whole null width; (c) the null moves with Z0 and h (section 2, 3.2). So **provide pads for 0.1 / 0.15 / 0.2 / 0.25 pF (0.05 pF-step 0402 C0G >= 200 V, check availability) at each end, and pick on the VNA**; the selection table above shows this is worth 5 dB median and moves P(D >= 25 dB) from 46 % to 93 %. Both ends should carry the same value (they act as two shunts of 2C in the odd mode; the exact split matters less than the sum).

### 5.3 Layout rules

1. **Cap at the physical end of the parallel run.** Put the 0402 across the gap at the ends of the coupled section, with the secondary leaving the main line right there. Coupled length beyond the caps is uncompensated and moves C_opt up by about 1 % per 0.4 mm of extra length (C_opt ~ coupled length), adds 0.6–0.9 dB to the coupling and puts a slope on D(f) (3-D `lead3`, correct finding).
2. **Bend style does not matter** (50 % mitre vs 90 degrees: 0.1 dB). Use a simple 45-degree or mitred corner for RF hygiene, but spend no effort here; keep the secondary leads short and 50 ohm (lead length 3–7 mm changed D by 1–3 dB at 144 MHz in the 3-D study because it changes the termination phase).
3. **Land pattern.** A 0402 (1.0 mm long, terminals 0.25 mm) fits across a 0.35 mm gap with the terminals landing directly on the two traces (trace centres are 0.69 mm apart; terminals sit at 0.25–0.5 mm from the cap centre). Use the trace itself as the pad (no extension beyond the 0.34 mm width, no stubs, mask opening only as needed); any copper that sticks out past the traces adds shunt C to the L2 plane and gap capacitance of the order of 0.01–0.03 pF, which moves the null by 5–15 %. Keep the L2 plane unbroken under the pads. Keep mask over the rest of the coupler (it is part of the 50 ohm calculation: without mask the line is 52–55 ohm and the null is elsewhere).
4. **Hold Z0 close to 50 ohm at the actual board**: fix w and gap with the board house's impedance model (not the 0.2 mm nominal; use h = 0.2104 mm, er 4.4, flush/1.2 mil mask), ask for impedance control, and add a plain 50 ohm coupon (w = 0.34, 30–40 mm, SMA both ends) on the panel to measure Z0 on the same board.
5. **Keep the coupler uninterrupted**: no vias, no cut-outs in L2, and keep other traces away by >= 3 gaps.
6. **Launches and terminations** matter as much as the coupler: SMA edge-launch pads with an L2 cut-out under the pad if the board stackup requires it, and a 49.9 ohm 2512 termination with RL >= 30 dB at 450 MHz.

### 5.4 What to measure on the NanoVNA (to 900 MHz)

Calibrate (SOLT) at the SMA planes, 401 points, lowest IFBW/averaging, 3 segments if needed; terminate unused ports with good 50 ohm loads (RL >= 35 dB; a poor termination adds a leakage of -20 log10 (Gamma) in the same way as the connector).
1. **Coupon**: S11 and S21 of the 50 ohm coupon. From the S11 ripple |Gamma| = |S11|max / (2 sin(beta l)): Z0 within +-2 ohm (the 47.9 case shows up as -29.7 dB @450 MHz for 50 mm, so a 2 ohm error gives about -32 dB at 41 mm). Also check S21 (IL per 40 mm: about 0.1 dB at 450 MHz).
2. **Coupling and isolation, no caps stuffed**: S31 (-33 dB @144, -24 dB @450 for 41 mm, plain), S41 (-42 / -32 dB). The gap between them is the plain D (9–10 dB); S31 tells you k (any h/er/gap error shows as dS31: 0.2 dB per 0.01 mm h).
3. **With each cap value stuffed** (same value both ends): S31, S41 over 100–500 MHz; D(f) = S41 - S31; choose the value that maximises min D over 144–148 and 420–450 MHz (QS/3-D shapes: flat to +-1 dB across the band at the optimum; S41 about -60 dB @144 and -50 dB @450 at the null). Reverse measurement (drive port 2: S32 should equal S41) cross-checks leakage from the terminations. The null depth at 144 MHz (-55 to -65 dB) is near the NanoVNA's noise floor; use averaging, and treat anything below -60 dB as 'at least'.
4. **Through**: S21 at 144 and 450 MHz with all ports terminated (expect 0.05 / 0.15 dB plus launches) and S11 (expect 25–30 dB at 450 MHz with launches).
5. Repeat with the final terminations and a 'worst' antenna-side mismatch (e.g. a 6 dB attenuator + open) to see the system D_eff.

---

## 6. List of errors and weaknesses found

**QS study (`RESULTS.md`, `fdsolver.py`, `t1_*.py`)**
1. D closed-form sentence (D ~ 20 log(2k/Delta) with Delta ~ 0.035 gives 15 dB, not 10 dB; correct form is 20 log(k/delta)). Numerical results unaffected.
2. Linear interpolation of Ze, Zo in gap: k 2 % high, S31 0.14 dB too strong, length for -30 dB 1 mm (2.4 %) too short. Immaterial.
3. D = 29.6 dB is quoted for a coupler whose sqrt(ZeZo) is tuned to exactly 50.0 ohm with ideal ports. No sensitivity to Z0 / h / er; only +-25 % C was studied. The null is as sensitive to Z0 as to C (section 3.2, 5.1).
4. h = 0.2104 mm was "from memory"; it is correct (section 2). er 4.4 and tan delta 0.0168 come from JLC's table (1 GHz values).
5. Solver box 8 mm / t ~ 0 test: 1.5 % low versus HJ and my FEM; negligible on the real stack (0.1–0.4 %).
6. Conductor loss uses Wheeler on its FD fields (right) but there is a factor 1.6 between Wheeler and the empirical HJ formula; no experimental calibration. IL 0.15 dB +0.03 dB.
7. Honest caveats of the study (no launches, no bends, no pads, ideal terminations) were already stated and are right.

**3-D study (`em3d/RESULTS.md`, `coupler3d.py`, `analyze.py`)**
1. **Z0 = 47.9 ohm is a mesh artefact and it is the cause of the D gap**; the study calls the D gap "physical within the model" and "mesh converged to 0.4 dB". Wrong (section 3.2).
2. The recommendation "a mitred bend would probably help" is untrue (0.1 dB).
3. IL estimate: f/300 scaling of coupling and mismatch loss; 0.180 dB should be about 0.147 (0.155 at worst). The conclusion "0.2 dB budget exceeded with two launches" is overstated by about 0.03 dB.
4. RL numbers (33.8 / 25.7 dB) and "the caps cost 3-4 dB of RL" are contaminated by the same 4 % line error; the matched run gives 40.9 / 34.3 dB.
5. SMA-launch sensitivity (D -1.2 / -1.8 / -2.3 dB) was measured on the biased baseline. The physical mechanism (reflection re-entering as a backward wave, leakage about -21 dB - RL) is right and is the real limit of D_eff (22–23 dB at 450 MHz with a 25 dB RL launch); the dB increments on an unbiased baseline are larger, but the absolute D_eff is similar.
6. The 144 MHz isolation values of -55 to -66 dB are near the -60 dB truncation floor; D > 30 dB there is +-3 dB.
7. Positive findings that stand: coupling and plain-coupler agreement with QS; layout rule of the cap at the end of the parallel run (`lead3` effect); the lumped-C validation; the Z0 / mask discussion (mask is needed to get 50 ohm).

---

## 7. Review runs and files

3-D runs done (6 of the allowed 6; `review/coupler3d_rev.py` is a copy of `coupler3d.py` with `--rport` and `--mitre` added; each about 3 min on 2 CPUs; ran with `run_chain.sh`):

| run | purpose | result |
|---|---|---|
| `rv_b0_cap0.2_R47.9` | ports 47.9 ohm | D 36.3 / 30.5, RL 40.9 / 34.3 |
| `rv_b0_cap0.175_R47.9` | second C at matched ports | D 30.8 / 25.0 |
| `rv_b0_cap0.2_mitre` | 50 % mitred corners | D 25.3 / 24.3 (+0.1 dB) |
| `rv_through_n10`, `rv_through_n14` | Z0 convergence (through line) | Z0 48.23, 48.71 (n = 6: 47.94) |
| `rv_b0_cap0.2_n10` | coupler with 10 cells per strip/substrate | D 26.5 / 25.7 (+1.4 dB), RL 35.3 / 27.4 |

Scripts (all in `review/`): `qs_indep.py` (closed form, coupler algebra, ladder), `fem2d.py` / `fem2d_blk.py` (own FEM), `t_modes.py`, `t_fem_check.py`, `t_fem_coupled.py` (modal data), `t_ladder.py` (ladder vs analytic), `indep_numbers.py` (independent QS numbers), `t_mismatch.py` (QS with the 3-D line impedance), `t_h_effect.py` (h sweep), `t_loss*.py` (conductor loss, skrf), `mc_yield.py` (tolerance Monte-Carlo), `fit_line.py` (through-line Z0 fit), `il_check.py`, `make_table.py`, `make_plots.py`, `show3d.py`. Data: `review/data/*.json|npz|csv`, plot `review/plots/D_vs_C_and_Z.png`.
Environment note: scipy, pandas, scikit-rf and scikit-fem were pip-installed into `/home/claude/mm/env` to run my scripts (the QS code was run read-only through the same interpreter).

Sources for h: JLCPCB FAQ stackup page (nominal 0.2 mm), JLCPCB impedance-calculator guide (copper, mask, post-lamination note), gist copy of the calculator's JLC04161H-7628 data (0.2104 mm, er 4.4, 4.43 for the core), jitx JLC-materials table (er, Df, from the QS study).
