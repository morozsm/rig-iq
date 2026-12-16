# Independent review: PR #5 "rev 0.7: 50 ohm wide HF through line (review N2)"

Branch `hf-line-wide`, commit a3d20c3, compared with `origin/main` ffc96ee. Board `kicad/rig-iq-rev07/rig-iq-rev07.kicad_pcb`.
Reviewer: independent pass, 2026-12-16. No design file was changed.

## Verdict

**APPROVE for a D4-Lite prototype order. 0 M (must fix), 4 N (should), 7 O (observations).**

The change is surgical and clean. Only the three HF through-line nets and the GND vias in the corridor changed. All
other tracks, pads and zone fills are identical to `main`. Z0 of the new cross-section is credible at 50 to 52 ohm. The
54 MHz, SWR 3 hot-spot rise is **8 to 18 K (nominal 12 K)**, not 8.4 K, but it is still inside the 20 K design limit.
The author's numbers are at the optimistic end for two reasons. They ignore dielectric heating, which is now as large
as conductor loss on the wide line. They also assume a symmetric 100 mm board, but the line is 10 mm from the edge.

The serious open thermal risk is outside this PR and not new. It is the 0.34 mm **VU strip in D4 / VU builds** at
2 m / 70 cm power (N1). For D4 the statement "D4 builds closed" is true only for the HF line.

## Method (all independent of the author's scripts)

Scripts are in `/tmp/review` (reviewer sandbox, not committed).

* `pcb.py`, `geo.py`: my own s-expression reader. The geometry uses the filled zone polygons, pads (footprint rotation
  applied), tracks and vias, all in shapely. Origin (100, 100) is subtracted, so the coordinates match the report.
* `diff.py`, `diffz.py`: the same extraction on `origin/main`, then a set difference of segments, vias, pads and zone fills.
* `em2d.py`: a 2-D quasi-static finite-difference solver (scipy.sparse, non-uniform grid, cell permittivity, thick
  conductors). Mask is 30.5 um on laminate and 15.2 um on copper, er 3.8. Conductor loss uses the surface-charge
  (air-problem current) method, converged down to a 3.5 um grid. Closed forms used: Hammerstad-Jensen and the
  conformal-mapping CPWG with a lower ground (Ghione / Wadell).
* `thermal.py`: a 2-D finite-volume conduction model across the board, written by me. It has the real layer stack:
  mask, the L1 strip and pour, prepreg, the L2 void, core, L3, prepreg, L4 pour at 70 % coverage and the bottom mask.
  The board edges are at the real distance from the line. Convection plus radiation goes to both faces. The via fence
  is smeared as a vertical copper column. Strip (conductor) heat and laminate (dielectric) heat are treated separately.
* I read the Gerber In1 render (`output/gerber-l2.png`): the void is in the Gerber over the full width.

## 1. Impedance of the new cross-section [SIM]

| Case (w 2.0 mm, L1 pour gap 1.0 mm, L2 void half width 3.6 mm, h 1.2906 mm to L3) | Z0 ohm | eps_eff |
|---|---|---|
| My FD solver, 35 um copper, mask (grid 20 / 10 / 6 um: 50.19 / 50.24 / 50.26) | **50.2** | 3.17 |
| Same, 40.6 um (plated) copper | 50.1 | 3.17 |
| No mask | 50.8 | 3.10 |
| JLC etch profile (mean width -0.018 mm) | 50.5 | |
| w 1.95 / 2.05 | 50.9 / 49.6 | (13 ohm/mm) |
| L2 void edge at 1.3 mm or 1.0 mm (= pour edge) from the strip edge | 50.2 / 49.8 | |
| er 4.3 / 4.2 (core / pp) or 4.8 / 4.6 | 51.5 / 49.3 | |
| Core 5 % thinner | 49.4 | |
| **If L2 were NOT removed (void missing in fab data)** | **15.0** | |
| Conformal CPWG, zero thickness, no mask, series-mixed er 4.56 | 52.1 | 3.19 |
| Author (t8) | 50.1 to 50.3 | 3.17 |

Cross-check against the JLC calculator (non-coplanar, run today):

| Case | JLC width for 50 ohm | My FD at that width, mask / no mask | My FD 50 ohm width | Hammerstad at JLC width |
|---|---|---|---|---|
| L1 over L3, h 1.2906 | 2.4653 mm | 48.1 / 48.5 ohm | 2.30 mm | 48.8 ohm |
| L1 over L2, h 0.2104 | 0.3586 mm | 49.1 / 50.9 ohm | about 0.34 mm | 51.1 ohm |

JLC sits 1 to 2 ohm on the high-Z side of a full-wave FD with mask in both cases, so this is a consistent calculator
offset, not a stackup error. Applied to the CPWG, JLC would report about 51 to 52 ohm for 2.0 mm, and the conformal
formula gives 52.1 ohm (about 51 ohm after thickness and mask). The coplanar pour lowers Z0 by about 3.5 ohm
compared with plain microstrip (author: 53.7 ohm without pour at 2.0 mm; mine agrees).

**50 ohm is credible.** Expected range is 50 to 52 ohm nominal, 48.5 to 53.5 ohm over er, thickness and etch
tolerance. That is more than 30 dB return loss against 50 ohm, irrelevant at 54 MHz (the line is 0.03 lambda), and
small at 450 MHz (D1 only). No width change is warranted, whatever 1.9 to 2.2 mm JLC's coplanar mode returns.

## 2. Thermal: 54 MHz, SWR 3 (2.12 A at the current maximum), 100 W [SIM/EST]

Loss, my solver, copper at 70 C (rho 2.0e-8), smooth copper, 54 MHz (skin depth 9.7 um, Rs 2.07 mOhm):

| Line | R' strip | R' L3 | R' L1 pour | R' total | Author (from t8 dB/m, scaled to 70 C, without x1.1) |
|---|---|---|---|---|---|
| new 2.0 mm | 0.86 | 0.135 | 0.15 | **1.13 ohm/m** | 1.08 |
| old 0.34 mm | 3.7 | | | **4.9 ohm/m** | 4.56 |

* Edge crowding is in the FD (the strip value creeps up 7 % from a 10 um to a 3.5 um grid). Roughness: JLC standard
  ED foil on the treated side, Delta rms 1.5 to 4 um against 9.7 um skin depth, gives x1.05 to x1.2 (Hammerstad /
  Groiss). The strip is under mask, so the HASL / ENIG finish does not carry strip current.
* Dielectric loss (tan d 0.016 to 0.020, er 4.5): alpha_d = 0.0177 Np/m at tan d 0.02, the same as the author's
  0.154 dB/m. Matched, 100 W, that is **2.8 to 3.5 W/m, more than the conductor loss of the wide line (2.4 to
  2.8 W/m).** t7 / t8 leave it out. Laminate heat warms the strip about 0.69 times as much as strip heat (my model).
* SWR 3 standing wave: P(x) = P_c,match (1.25 + cos) + P_d,match (1.25 - cos). The line is short, so it can sit
  wholly at a current maximum or wholly at a voltage maximum. I evaluated both and give the worse.

Thermal resistance, strip heat to strip peak: 1.61 K m/W with a symmetric 100 mm board (the author's set-up, which
gives 1.57). It is 1.89 K m/W with the real edge 10 mm away, and 2.48 K m/W enclosed (h 6 / 4 W/m2K). The L1 pour
path is worth about 10 % (2.09 without the pour). The via fence is worth about 3 %. L2 removal costs little because
board-to-air spreading dominates.

| Case (worst of the two standing-wave positions) | optimistic | **nominal** | pessimistic | Author |
|---|---|---|---|---|
| New 2.0 mm, 54 MHz, 100 W, SWR 3 | 8.4 K | **12.0 K** | 17.8 K | 8.4 K |
| New 2.0 mm, 54 MHz, 100 W, matched | 6.1 K | **9.2 K** | 14.0 K | 3.7 K |
| New 2.0 mm, 28 MHz, 100 W, SWR 3 | 5.9 K | 8.4 K | 12.5 K | 6.0 K |

Optimistic: roughness x1.05, tan d 0.016, symmetric board, kz 0.35, h 12 / 10. Nominal: x1.1, 0.018, real edge,
kz 0.30, h 10 / 8. Pessimistic: x1.2, 0.020, real edge, kz 0.25, h 6 / 4 (closed box, still air). None of these
includes the ambient rise inside the enclosure.

**Result:** 39 K becomes 8 to 18 K, nominal 12 K. That is under the 20 K design limit and well under the 40 K bench
gate, but it is not 8.4 K. 2-D only, so local hot spots are not included: the 1.2 mm launch pads, which are short
and sunk by the SMA pin, and R307 (O4).

## 3. Geometry in the board file

| Check | Result |
|---|---|
| L2 copper in the corridor y 6.4 to 13.6, x 0 to 100 | **0.000 mm2**. Zone "L2 void under the HF through line" (In1 keepout). Confirmed in the Gerber render |
| L2 elsewhere | Fill identical to `main` outside y > 16 (symmetric difference 0.000 mm2). L2 is now **two** polygons: 8036.8 mm2 and a north strip of 597.4 mm2 (y 0.3 to 6.4). The north strip is stitched by **89 GND vias** (largest gap 7.5 mm) and carries no non-GND copper on any layer above it. Nothing else references it. No other cut, no other island |
| Tracks crossing the corridor on L1 | Only the HF nets, plus the T302 tap (0.34 mm, 3.8 mm over the void at about 100 ohm, in the author's stub model) and LINK_HF 0.68 mm at R306.2 (pad is inside the corridor; probe "LINK_HF 0.981 mm2", harmless) |
| L3 under the 2.0 mm strip | 93.6 % GND. The only voids are the T301 pad antipads (4.45 mm2 at each pad, x 41.4 and 62.6). Strip + 1.0 mm: 94.4 %. Strip + 2.6 mm: 96.7 %. 3V3D in the corridor: 0 |
| Foreign tracks / vias / pads on L3 or L4 within 2.6 mm of the strip edge | **none** (tracks 0, non-GND vias 0, pads 0). L4 GND pour 96.7 % within 2.6 mm |
| Fence | Rows at y 7.7 / 12.3 (2.3 mm from the axis), x 5.6 to 92.85. N: 46 vias, S: 43 vias, median pitch 1.80 mm. Gaps over 3 mm: only S 26.2 to 31.25 (5.05 mm, T302 tap; report says 4.8) and S 72.5 to 78.45 (5.95 mm, selector). The fence continues between the T301 pads. Fine to well beyond 1 GHz |
| L1 clearance (300 V rule) | L1 pour, GND vias and GND pads to RADIO_HF / ANT_HF / ANT_HF_J / LINK_HF: **1.000 mm** minimum. Between HV nets: ANT_HF to ANT_HF_J 1.488 mm, ANT_HF to LINK_HF 1.363 mm, ANT_HF_J to LINK_HF 2.104 mm |
| SMA launches J301 / J302 | Centre pad 4.8 x 1.2 mm unchanged. L3 under the pad 100 %. Steps 1.5 / 1.8 mm, 1 mm each. My Z0: launch pad 64 to 67 ohm (author about 60), 1.5 mm 58 ohm, 1.8 mm 53 ohm. Each is under 5 degrees at 450 MHz, so 30 dB or better from the PCB part |
| T301 pads | 2.6 mm round, 1.3 mm drill, unchanged. Their In1 rings float inside the void (fine). L3 antipad as above |
| R306 / R307 | Pads unchanged (shared pad 1 at (75, 10), 1.75 mm square). ANT_HF ends at x 74.5 and ANT_HF_J starts at 78.4, so both round caps lie inside the pads. The 2.0 mm track is 0.125 mm wider than the 1.75 mm pad on each side, under mask. Harmless |

## 4. Regressions

* Segment diff against `main`: 4 removed, 10 added, all on RADIO_HF / ANT_HF / ANT_HF_J in the corridor. Vias: 66
  removed, 89 added, all GND, all at y < 16. **Pads changed: 0.** Zone fills: F.Cu differs only at y < 16 (99 mm2
  less pour beside the wider line). B.Cu, L3 GND and both 3V3D areas are identical.
* It follows that M1 (L4 gates, keep-outs), M2 (stubs), M3 (coupler pour 1.050 / 1.053 mm), N1 (launch keep-outs;
  J301 / J302 re-checked: L3 100 %), N3 (probe), N4 (FID3 at (30, 96.5)) and N6 (hop ground vias) are unchanged
  because nothing outside the corridor moved.
* VU coupler: TL401 pads at y 94.000 / 93.313, x 42.0 to 83.2. **w 0.337, gap 0.350, 41.2 mm, unchanged.** USB pair:
  segments identical to `main`.
* DRC (`output/drc.txt`): the same 7 silk warnings as on `main` (2 silk_edge J101, 1 silk_overlap U701 / R705,
  4 silk_over_copper J801 / R804 and J1001 / R1011; only their order changed). 0 unconnected, 0 footprint errors.
  I could not re-run KiCad DRC (no kicad-cli here). My own geometric checks above agree.

## 5. D1 variant (100 W, 54 MHz through LINK_HF and the 0.34 mm VU strip)

Confirmed: in D1, LINK_HF (85 mm, 0.34 mm over L2) and the VU strip / RADIO_VU / ANT_VU (0.34 / 0.337 mm) still carry
the 100 W HF / 6 m current. My numbers are higher than the author's 39 to 41 K:

| D1, 0.34 mm line, 100 W, 54 MHz | optimistic | nominal | pessimistic |
|---|---|---|---|
| SWR 3 | 39 K | **54 K** | 78 K |
| SWR 2 | 31 K | 44 K | 63 K |
| matched | 20 K | 29 K | 41 K |

This agrees with the 2026-12-08 re-check (40 to 70 K). The 40 K bench gate will most likely fail at SWR 3 in D1.

**For an order of D4-Lite only, this is acceptable.** D1 differs only by fitting R306 / R308 instead of R307 / R309.
The bare board is the same, and D4 does not pass HF current through LINK_HF (R306 is DNP, the link floats). D1 must
not be built for 100 W on 6 m without the derating (N3).

## 6. Fab / DFM

* The 5 In1 gaps under 0.127 mm: three are new. **They are not "L2 pad rings meeting the void edge"** as the report
  says. They are **ring-to-ring gaps between adjacent GND vias inside the void** (vias keep their 0.6 mm rings on In1,
  and there is no plane around them there):
  (6.6, 7.7) / (7.25, 7.6) gap 0.058 mm; (6.6, 12.3) / (7.25, 12.4) gap 0.058 mm; (26.2, 12.325) / (26.468, 12.945)
  gap 0.075 mm. The nearest L2 fill is 0.36 to 1.0 mm away. Both vias of each pair are GND, so a bridge has no
  effect. Hole edge to hole edge is 0.36 / 0.38 mm, above JLC's minimum. **Not harmful.** JLC's DFM may still flag
  them. Optional clean-up: drop one via of each pair (fence and stitching vias collided).
* The void is only 15.2 um of inner copper. Resin fill and imbalance are negligible (h changes by at most 0.015 mm,
  about 0.2 ohm). No other DFM concern from the change.

## Findings

### M (must fix before order)

None.

### N (should)

**N1. The VU strip in D4 / VU builds is not "closed": 2 m / 70 cm power heats the 0.34 mm strip by 36 to 120 K.**
(Pre-existing, outside PR #5, but plan L25 and the report say "D4 builds closed", and the order is D4-Lite.)
Location: VU through line (RADIO_VU, TL401 main line, ANT_VU), y about 94. Evidence: my model with plan P10 (up to
100 W on 2 m, up to 75 W on 70 cm), conductor plus dielectric loss:

| case | optimistic / nominal / pessimistic |
|---|---|
| 144 MHz, 100 W, matched | 36 / 53 / 78 K |
| 144 MHz, 50 W, SWR 3 | 32 / 46 / 66 K |
| 430 MHz, 50 W, matched | 36 / 55 / 81 K |
| 430 MHz, 75 W, matched (scaled) | about 54 / 82 / 121 K |
| 430 MHz, 50 W, SWR 3 | 57 / 82 / 117 K |

The author's own t8 table shows 24.5 K (430 MHz, 50 W, matched) and 55 K (SWR 3) for this geometry, without
dielectric loss, which is about half the heat at 430 MHz. Why it matters: the 70 cm case can reach the laminate's
Tg region inside a box. Fix (no Gerber change is possible in this spin, because the coupler geometry is fixed):

* correct L25 and the report so that "closed" applies to the HF line of D4 only;
* add a bench gate for the VU strip: 144 MHz at 100 W and 430 MHz at 75 W, CW, IR camera, ramping up from 25 W;
* specify the VU derating in firmware (duty or power limit, and SWR fold-back).

**N2. The thermal numbers in the report are optimistic. Restate them as a range.** Location: `LAYOUT-REPORT.md`
section 2, `sim/vu/t8_hf_wide.py` `thermal()`. Evidence: 12 K nominal (8 to 18 K) against 8.4 K at 54 MHz SWR 3,
and 9 K (6 to 14 K) against 3.7 K matched. Why: dielectric heat is left out (2.8 to 3.5 W/m at 100 W, larger than
the wide line's conductor loss), the board is modelled as symmetric (line 50 mm from each edge instead of 10 mm,
+17 %), and h 10 W/m2K is used on both faces (closed box: +30 %). The conclusion (under 20 K) still holds. Fix:
add the P_d term and the real edge distance in t8, and quote a range.

**N3. D1 rise is about 54 K, not 39 to 41 K. The D1 derating must be stricter than "SWR 2 full duty".** Location:
report section 2 ("Not widened") and plan L25. Evidence: D1, 54 MHz, 100 W, SWR 2 is 31 / 44 / 63 K, and matched is
20 / 29 / 41 K. Fix: no 100 W D1 at 6 m above about SWR 1.5 at full duty (or 50 % duty at SWR 2). Keep the 40 K
bench gate. Not relevant to the D4-Lite order.

**N4. Statements in the report that do not match the file.** (a) The In1 sliver explanation (see section 6). (b) The
T302 fence gap is 5.05 mm (x 26.2 to 31.25), not 4.8 mm. (c) Plan L25 says "fence at 1.8 mm pitch" and the report
says "at most 3.0 mm". Both are true (median 1.8, maximum 3.0 outside the two branches); state them as such.

### O (observations)

* **O1.** Z0 is credible at 50 to 52 ohm (FD 50.2 ohm, conformal 52 ohm, JLC-calibrated about 51 to 52 ohm). Keep
  2.0 mm. If JLC impedance control is ordered for this trace, give it as "coplanar single-ended, L1, reference L3
  (L2 removed), w 2.0, gap 1.0", and accept JLC's figure if it is within 50 ohm ±10 %.
* **O2.** The safety margin of the whole concept rests on the In1 keepout reaching the Gerbers: without the void the
  line is about 15 ohm. Verified in this Gerber set. Re-check the In1 image after every re-generation, and in JLC's
  Gerber viewer before paying.
* **O3.** The launch pads are 64 to 67 ohm for 4.8 mm (the author assumed about 60). This changes nothing at 54 MHz
  and costs only a few dB of the 30 dB launch return loss at 450 MHz. The SMA footprint sets the pad width.
* **O4.** R307 (D4 / HF) now limits the current in the HF path: 2.12 A rms at SWR 3 in a 1206 0 ohm part. The LCSC
  C2988666 rating is still not confirmed (N5 from round 2 is still open). Confirm a rating of 3 A or more, or
  hand-fit a 5 A class part.
* **O5.** The duplicate GND vias at x 6.6 / 7.25 (both rows) and at (26.2, 12.325) / (26.468, 12.945) are
  redundant. Removing one of each pair would also clear 3 In1 DFM flags.
* **O6.** In D1 the floating ANT_HF_J branch is now 2.0 mm wide (about 2.3 pF to ground, about 0.1 pF coupled to
  ANT_HF across 1.49 mm). Negligible.
* **O7.** The north L2 strip (y 0 to 6.4) is now a separate island, held only by vias. It is well stitched (89 vias)
  and no signal references it. No action.
