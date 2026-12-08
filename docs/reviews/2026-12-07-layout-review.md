# rig-iq rev 0.7 main board: independent layout review

Reviewer scope: layout only (no files of the design were changed, no git). Date of the reviewed files: 2026-12-07 (`rig-iq-rev07.kicad_pcb`, KiCad 10.0.6, fills present).

**Verdict: not ready to order as it stands. No BLOCKER found, but 4 MAJOR items and 3 process gates must be closed first.**
After the MAJOR fixes (all are routing or rule changes, no schematic change except M2) and the gates (section 3), I would order. The hand-routed RF core (coupler, switch, clamps, relay, SMA launches) is better than the "generated layout" worry suggested; the weak spots are everything the autorouter touched near RF, and the unverified fab assumptions.

Counts: BLOCKER 0, MAJOR 4, MINOR 17, verified OK 25.

## 0. Method

* Parsed the `.kicad_pcb` with my own s-expression reader (stdlib) and built shapely geometry: tracks, vias, pads, and the **filled** zone polygons written by KiCad (so pour clearances and L2/L3 holes are real, not the generator's model).
* All coordinates below are **board-local mm** (file coordinate minus 100, y down), as in `LAYOUT-REPORT.md`. Layers: L1 = F.Cu, L2 = In1.Cu (solid GND), L3 = In2.Cu, L4 = B.Cu.
* Closed-form checks (Hammerstad microstrip, conformal-map CBCPW, IPC-2221 ampacity, via/stub inductance) are my estimates and are labelled as such. Nothing here is a field-solver result.
* Images looked at: `output/layout-top.png`, `layout-vu.png`, `layout-rf-core.png`, `layer1-top.png`, `layer2-gnd.png`, `layer3-power.png`, `layer4-bottom.png` (pixel = (mm + 1) x 14 in the layer images).

---

## 1. MAJOR

### M1. L3 tracks run directly under the L4 RF lines (TAP_HF 35 mm, BYP_LINE); ADC_CLK_S3 is the worst
The report says "digital under RF is met on L1/L2, not on L3/L4" and only considers L1 RF lines shielded by L2. Two RF nets are routed on **L4**, whose reference plane is **L3** (0.2104 mm away), not the solid L2 (1.29 mm away):

| RF line (L4) | What lies in the L3 reference plane / right under it | Evidence |
|---|---|---|
| `TAP_HF` (45.5, 30.0) to (45.5, 65.0), 35 mm, w 0.34 | `3V3A` w 0.35 (37.5, 53.0)-(47.38, 53.0); `+5V_RF` w 0.2 (46.5, 53.62)-(33.75, 53.62); **`ADC_CLK_S3`** w 0.2 (40.88, 54.5)-(45.88, 59.5) crosses x = 45.5 at y about 59.1 | In the 0.6 mm strip around the line the L3 copper is 82 % GND, 7 % 3V3D, **11 % void** (shapely on filled L3). See `layer3-power.png` (diagonal green track at px (650..690, 830)) and `layer4-bottom.png` (vertical line at px x = 650). |
| `BYP_LINE` L4 (31.35, 54.4)-(28.15, 54.4)-(27.0, 55.55), 4.8 mm | **`ADC_CLK_S3` on L3 (26.75, 54.62)-(30.25, 54.62), 0.22 mm lateral offset, 0.21 mm below, 3.5 mm long**; second piece (30.88, 55.25)-(32.75, 55.25); via at (26.125, 54.75) | L3 under the bypass trace is only 20-33 % GND (67-80 % void). My estimate for the coupling: about 0.03-0.05 pF, i.e. harmonics of a tens-of-MHz clock arrive on the post-LNA receive path at roughly -55 dBm each (estimate, 3.3 V edges, 25 ohm half-line). The SDR noise floor is about 60 dB lower. |

Same cause, wider effect: the router also lets ADC clock and I2C nets pass through the RF corridor. Nets whose **vias** sit 0.46-0.55 mm (edge to edge) from L1 RF lines: RF3_IN: FWD_HF_ADC 0.46, LNA_EN 0.48, ADC_CLK_S2 0.53, CFG_CW 0.55; FS_NODE: 3V3D 0.48, RLY_COIL 0.53, CFG_CW 0.53, **ADC_CLK_S3 0.53**; RXOUT: ADC_CLK_S3 0.47; TAP_VU: I2C_SCL 0.49, FWD_VU_ADC 0.57. `ADC_CLK_S3` totals 63 mm (L1 11.4, L4 19.2, **L3 32.3**), 7 vias, running from the MCU through the RF core to J1101.

Why the generator did it: `pcb07_route.py` routes on L1/L4/L3 (`LAYERS = (F, B, I2)`); the only deny zone for L3 is the 3V3D polygon (`deny`). The hand-routed L4 RF lines are ordinary obstacles for L4 only, so L3 and L4 tracks cross under them freely.

Fix:
1. Add router keep-outs on **L3 and L4** under every RF route (width + 1.0 mm), including the two L4 RF lines, and re-run. Forbid router vias within 1.0 mm of RF nets.
2. Route `ADC_CLK*`, `ADC_D*`, I2C along the south/east side, not through x 25-47, y 48-66 (the RF core). Moving J1101 toward the MCU (the report's own suggestion) removes most of it.
3. Alternative for TAP_HF: keep it on L1 and use a longer detour; or add a solid L3 ground strip 2 mm wide under it with no foreign tracks within 1 mm.
4. 3V3A and +5V_RF should not cross the RF core on L3 either.

### M2. D4 (HF-only 4-connector) has an 88 mm open stub on the 100 W HF through line; D1 has a 25 mm stub on the VU path
Already listed in the report (section 8, item 1); I checked the geometry: junction on `ANT_HF` at (75, 10); J301 branch 22.3 mm to (97.3, 10); link (75, 10)-(75, 33.5)-(91, 49.5)-(91, 91.07), 87.7 mm, to R306 pad 1. In D4 R306 is DNP, so the link is a dangling 88 mm line on the HF line, connected at the strip centre. My numbers agree with the report (open stub 88 mm, 10.4 degrees at 54 MHz: RL about 21 dB, SWR about 1.2 on 6 m); I add that the stub is **lambda/4 at about 460 MHz** (v about 1.63e8 m/s), so it short-circuits harmonics there. In D1 the 25 mm empty J301 branch gives about 14 dB RL at 450 MHz.
This is an actual product defect in the main variant, not a polish item. The report marks it "decide before ordering": I agree it must be decided before ordering.
Fix (schematic change): two 0 ohm selectors, one at the junction (75, 10) and one at the RADIO_VU end (R306 position), so the link and the J301 branch are never both connected. Cheaper alternative: put R306 at the junction and add a second 1206 at J402; D1 fits both, D4 neither. A layout-only alternative does not exist because the stub is the net itself.

### M3. The coupler is flanked by coplanar ground at 0.306 mm on both sides; the simulation had none
Measured on the filled F.Cu GND pour: upper pour edge y = 92.839 (secondary trace edge 93.145: **0.306 mm**), lower pour edge y = 94.474 (main trace edge 94.168: **0.306 mm**), constant along the whole 41.2 mm (x = 43...180 sampled). Cause: DRU "50 ohm RF to pour 0.3 mm". `sim/vu/REVIEW-em3d-vs-qs.md` rule 5.3.5 says keep other copper >= 3 gaps (1.05 mm) away; the fence vias are at 1.45 mm, the pour is not. Effects:
* Z0: my CBCPW conformal-map estimate shows only about -0.5 ohm (-0.9 %) for the single line, because h is small; but the review itself says the null is sensitive to Z0 (4 % low Z cost 5 dB of D). The offset is small and the cap trim can absorb it, but the layout no longer matches the simulated geometry and nobody has re-run the solver with the pour.
* Voltage: IPC-2221 B4 (coated external) wants 0.4 mm for 101-250 V. At 100 W the line sees 100 V pk matched, 150 V at VSWR 3, 200 V pk into an open antenna. The pour is 24 % under that value (the 0.35 gap between the lines is 12 % under, as the report says). Physically safe (air breakdown at 0.3 mm is above 1 kV) but it is a deviation the HF side does not have (HF line: 1.000 mm to pour).
Fix: DRU rule `(A.NetClass=='RF' && A.Name matches ANT_VU/RADIO_VU/TAP_VU/FWD_VU) -> pour clearance 1.05 mm` (or a keepout polygon x 40-86, y 91.0-96.5), keeping the fence vias where they are; re-run the 2-D solver with the real pour edge; at minimum use 0.4 mm on the VU through lines (ANT_VU, RADIO_VU) outside the coupler.

### M4. Fab assumptions not yet checked (process gates; see section 3)
JLC impedance calculator not run for w 0.34 / 0.337 / gap 0.35; Gerbers never opened in a viewer; no JLC DFM / placement preview. The whole VU function depends on Z0 within a few percent of 50 ohm. My closed-form check is consistent with the sim (bare Hammerstad 55.4 ohm for w 0.34, h 0.2104, er 4.4; about 50-52 ohm with 35 um copper plus mask), but that is not a substitute for JLC's model.

---

## 2. MINOR

1. **DNP bridge-cap sites carry paste and mask openings.** `F_Paste.gtp` has apertures for all 12 bridge-cap pads (X 181.59, 142.93, 143.61, 182.27 ... in file coordinates), although only C402/C405 (0.2 pF) are fitted. Six solder bumps per line, 0.5 x 0.337 mm each, on a 0.35 mm gap that the report says is sensitive to 0.01-0.05 pF. Removing `F.Paste` from the 0.1 pF / 0.3 pF sites (or using a stencil without them) avoids unwanted bumps; mask webs between sites are 0.18 mm (JLC min bridge 0.1 mm after its own expansion: marginal, they may merge).
2. **SMA launch cut-out equals the pad outline.** L2 is cut at x 94.9-99.7, y +-0.6 around the centre line (1.2 mm wide, same as the pad), so the pad edges still see the L2 edge 0.21 mm below. My closed form: pad Z0 about 18 ohm over L2 (RL about 23 dB at 450 MHz) vs about 73 ohm over L3 (RL about 31 dB); the real value is in between because of fringing. The coupon (J403/J404) will measure it; widen the cut to pad + 2 x 0.3 mm if the coupon shows less than 28 dB at 450 MHz. L2 cut-outs have the right geometry otherwise (x from the pad end to the pad end, no extension under the 0.34 line).
3. **Coupon environment differs from the real lines.** Coupon fence vias are 1.02 mm from the line centre (edge gap 0.55 mm), the coupler fences are at 1.45 mm. Also no coupled neighbour. Add one more coupon with the same pour keep-out as the coupler once M3 is fixed.
4. **USB HS pair is not a 90 ohm pair as claimed.** Report: "w 0.22, gap 0.15". Actual: DP/DM are 0.28 mm apart near the MCU (x 16.05-18.33, y 76.75/77.25), 0.28-0.5 mm near the connector, and **1.68 mm apart across D102** (y 74.05 / 75.95, x 10.36-12.64): no segment has gap 0.15. My closed form: w 0.22 over h 0.2104 gives Z0 about 69 ohm; Zdiff about 105 ohm at gap 0.15, about 120 ohm at 0.28, about 138 ohm where uncoupled. A 90 ohm pair needs about w 0.30 / gap 0.15. Length is short (about 12 mm total: DP 11.65-12.65, DM 12.51-15.90 incl. the A7/B7 loop stub 3.4 mm vs A6/B6 loop 2.2 mm), so this will probably enumerate, but the claim in the report is wrong. L2 is continuous under the pair (95 % covered, small antipad voids near the MCU).
5. **HF through line heating is probably 2x the report's 25 K.** w 0.34 mm, 35 um: IPC-2221 external gives about 1.8 A at 30 K, 2.0 A at 40 K. Matched 100 W is 1.41 A rms, VSWR 3 gives about 2.1 A. At 54 MHz skin depth is 9 um, so loss is higher than DC (typical 0.26-0.5 dB/m, about 7 mW/mm at 100 W matched vs about 4.5 mW/mm allowed at 30 K): my estimate is 50 K matched, about 80 K at VSWR 3 for FT8-type 100 % duty. Option: widen the HF straight sections to 1-1.5 mm (HF is electrically short; only D1 needs 50 ohm). No vias on the line (good). R306 (1206 0R, "ge 2 A") is also rated at the edge for VSWR 3.
6. **Fail-safe relay: pole B is behind 7 mm of 0.34 mm trace.** Pins 3 and 6 are the commons, tied by `FS_NODE` straight through the relay footprint (111.5, 59.5)-(118.5, 59.5). The line enters at pin 3, so pole A is at the node and pole B is 7 mm (about 2.9 nH at 0.42 nH/mm) downstream. Board share per pole: three 0.8 mm wide stubs of 0.88 mm plus 0.21 mm vias, my estimate about 0.1 nH. Pole A alone sets the shunt at UHF; the "5 nH" budget is therefore the relay's internal inductance (pole A) plus about 0.1 nH, the second pole does not help above about 100 MHz. No layout fix; keep the bench test (report item 4).
7. **PE42540 ground pins reach the paddle through 0.2 mm tracks (about 1.2 mm each, about 0.5 nH by my estimate).** Generator `fanout()` uses `add_track(... 0.2 ...)` from each GND pad to the exposed pad. Use 0.3 mm or add a via beside each pad; the 5 vias in the paddle are 0.21 mm from L2 (about 0.1 nH each), fine.
8. **PE42540 paddle vias are via-in-pad (0.6/0.3, untented?).** Five vias, in the gaps of the windowpane paste; JLC does not plug them, solder can wick. Same as rev 0.6, accepted; ask JLC for "tented / epoxy filled" if voiding shows up.
9. **RF3_IN and RXANT_IN fences are partial** (49-82 % and 48-67 % coverage within 2.2 mm); fine below 450 MHz, no change needed, but the plan said "fence everywhere".
10. **Crystal OSC_OUT is 10.95 mm long with two vias on L4** (vias at (24.125, 87.25) and (22.125, 80.375)); the pad-to-pad distance is 4.6 mm. OSC_IN is 2.6 mm. Load capacitance is 15 pF; stray adds about 1-2 pF, acceptable, but route OSC_OUT on L1.
11. **Decoupling C206 is 5.2 mm from U201 pin 48** (report: 5.5 mm). Others 1.7-2.2 mm. Move C206 or add a second cap.
12. **Long high-impedance DC nets:** `OUT_HF` is 62.7 mm on L1 + 31.8 mm on L4 + 6 vias (detector at (14, 39) to the comparator/ADC op-amp at (71, 69)). It is the HF detector output; the buffer is at the far end. Noise or an ADC-clock harmonic can false-trip or disturb the HF reading. Put a buffer at the detector or reroute along ground. `OUT_VU` (44 mm) similar but shorter.
13. **PTT inputs close to the 100 W lines.** `PTT_RAW` (diagnostic, 79 mm antenna) has a via at (38.625, 93.0) **0.53 mm** and an L1 segment 0.73 mm from ANT_VU, 3.4 mm before the coupler; `PTT_IN` has a via 1.03 mm and a segment 1.23 mm from ANT_HF. `PTT_N` is a hardware AND input. Add 100 pF to ground at J701 and keep 3 mm.
14. **Digital tracks on L4 under the VU line:** `LPF_S2` (36...15.88, 93.62) (20 mm long) and `PTT_RAW` (39.25...43, 93.62)-(44.75, 91.88) run under ANT_VU and under the first 2.75 mm of the coupler, shielded by solid L2 (confirmed: L2 under ANT_VU has only the SMA cut-out missing). Harmless today, but the coupler rule "keep the area under uninterrupted" is cheap to extend: add an L3/L4 keep-out under x 40-86, y 91-96.
15. **CPL rotation table covers only SOT-23, SOT-353, TSSOP.** `fab_export.py ROT_FIX` has no entries for LED_0603 (D201, D202, D702), SOD-323/SOD-523 diodes (clamps, SMS7630 anode mark), SOT-363 (U901, U902, U1001), SOIC-8, SSOP-8. My check: CPL equals PCB positions and the table, 155 + 194 rows, 0 differences (y flip 100 - y correct). That says nothing about JLC's library orientation; use the JLC placement preview, as the report says (add polarity of LEDs and diodes explicitly).
16. **BOM/CPL only for D4 and D4-Lite** ("others on request"). The Gerbers are shared, so only paperwork. `J1101` (through-hole socket) is in the D4-Lite CPL; JLC economic SMT cannot place it.
17. **Mechanics:** T302 courtyard ends at y = 34.6, the Lite outline starts at 35.8, so 1.2 mm margin to a 13 mm tall hand-wound toroid (the shield pad 5 of T302 is at (31.5, 31.5), 4.3 mm from the outline); H1101 standoff (33, 38.5) is 3.9 mm from the toroid body. OK on paper, tight for hand winding. M3 holes (20, 3.8), (80, 3.8), (4.2, 84.5), (95.8, 76) are irregular, check against the enclosure; there are no fiducials (JLC panel handles it); about 30 % of the board (upper middle and upper right, x 60-95, y 12-40 apart from link and coupon) is empty, so 100 x 100 mm is justified by the strips, not by area.

---

## 3. Process gates before the order (not layout defects)

1. JLC impedance calculator or an impedance-controlled order for JLC04161H-7628 (w 0.34 over L2 with the coplanar 0.3 mm clearance; w 0.337 / gap 0.35 for the coupled pair; USB pair). Select the stackup in the order form.
2. Open the Gerbers in a viewer (coupler region, SMA cut-outs, mask over the coupler, LGA windowpane paste, the 12 cap pads).
3. JLC DFM and placement preview for every IC, LED and diode (SMS7630 anode mark, J101 orientation, relay, PE42540 pin 1; the footprint pin order is counter-clockwise with pin 1 silk dot at the footprint corner, consistent with the datasheet convention, but I could not check the datasheet pin table).

---

## 4. Verified OK (with numbers)

| # | Item | Result |
|---|---|---|
| 1 | Coupler geometry | Pads `TL401`: main line y = 94.000, secondary 93.313 (pitch 0.687), w 0.337: **gap 0.350 mm**, x 42.0-83.2: **41.2 mm**. Sim: w 0.337, gap 0.35, 41.2 mm. Exact. |
| 2 | Bridge-cap pads | 0.5 x 0.337 mm pads lie on the traces (no stubs). 0.2 pF sites C402 (42.25) and C405 (82.95) are flush with the ends of the run (pad 42.0-42.5 and 82.7-83.2). 0.1 / 0.3 pF sites are 0.68 / 1.36 mm inside. |
| 3 | Secondary bend-out | 45 degrees: left (42.0, 93.313)-(40.29, 91.603) then 20.1 mm vertical; right (83.2, 93.313)-(84.3, 92.213) into R401. No stub. |
| 4 | L2 under the coupler | Solid: shapely says the only L2 copper missing under the strip of ANT_VU (39.3 mm, +-0.5 mm) is the SMA cut-out (2.26 mm2) + 0.005 mm2. No vias inside +-1.0 mm of the section (nearest GND vias at the ends: (41.25, 95.02), (83.5, 95.02), 1.02 mm from the line centre). |
| 5 | Fence rows | y = 91.863 and 95.45 (1.45 mm from the line centres, edge gap about 0.98 mm = 3 gaps), pitch 1.5 mm, vias 0.6/0.3. |
| 6 | R401 (49.9 R 2512) | Pad 1 (84.3, 91.56) 3.35 x 1.225 mm, 1.65 mm from the main line, 0.97 mm from the secondary trace edge; L2 and L3 cut x 82.625-85.975, y 90.95-92.175 and 85.025-86.25 only under the two pads, nearest cut edge 0.97 mm from the coupler. Six GND vias on 0.8 mm stubs around pad 2. Pad capacitance to L2 would have been about 0.7 pF by my estimate, so the cut is justified. |
| 7 | VU detector | N_VU (high-Z node) is 3.2 mm of track at (77-80, 90.75-90.9), above the fence row; R604 2.2k next to R401; D603/D604 within 8 mm. |
| 8 | 50 ohm width on RF nets | All hand-routed RF segments are 0.34 mm (0.35 on a few power-class pieces, 0.25 only for 0.7-0.9 mm necks at PE42540 pins: RF3_IN 0.79 mm, ISO50 0.7 mm, RXANT_SW 0.8 mm, RXOUT_RAW 0.89 mm). Stackup in the file: 0.2104 / 1.065 / 0.2104 mm, er 4.4 / 4.6, ENIG, matches JLC04161H-7628. |
| 9 | L2 reference under L1 RF lines | 132 RF segments: voids under the strip (w + 0.6) only at SMA cut-outs, THT toroid pads, PE4239 body vias. TAP_VU 20.1 mm: 0.021 mm2 missing. |
| 10 | SMA edge launch | Pads 4.8 x 1.2 mm end 0.3 mm short of the edge (jack at x = 97.3, edge 100.0); GND pads +-2.55 mm on F.Cu and B.Cu with solid connection (DRU); GND vias at (97.3, +-1.55) (0.95 mm from the centre pad) and 4 around each GND pad; L2 cut under the centre pad only; all 8 launches use the same pattern. |
| 11 | Test coupon | J403 (97.3, 22) to J404 (97.3, 33): 36.3 mm, w 0.34, two 45 degree bends, same launch, fenced (1.02 mm), 7-10 mm from the HF link. Present and plausible. |
| 12 | HF through line | ANT_HF 123.5 mm (incl. 88 mm link), RADIO_HF 48.6 mm, w 0.34, **no vias**; pour clearance 1.000 mm, nearest foreign copper 1.03 mm (PTT_IN via) and 1.1 mm (GND vias): 1.0 mm rule holds for 200 V pk (IPC B4 0.4 mm, factor 2.5). |
| 13 | Toroid footprints | Nothing under either core body (T301 x 147-157, y 103.4-116.6; T302 x 119-129, y 120.4-133.6: no tracks, vias or pads); pads 2.6 mm rings / 1.3 mm drill; the winding pads sit outside the cores. |
| 14 | HF toroids vs VU coupler | T302 69 mm and T301 84 mm from the coupler; the HF link passes 7.8 mm east of the coupler end. |
| 15 | PE42540 | Pads 0.3 x 0.55 mm, 0.2 mm gaps (rule 0.127); EP 3.08 mm2 with 5 vias (0.9 mm cross pattern) in the paste gaps; windowpane paste 4 x 1.1 mm; RF3 trace neck 0.25; VDD pad 1.0 mm from C802 (1 nF); the footprint pin order is counter-clockwise. |
| 16 | Clamps | RF3: D801/D803/D804/D805 at (39.45/43.05, 60.9/62.8): 2.7-4.6 mm from pin 23, stubs 0.75 mm; RF2 clamps 4.5-5.3 mm from pin 7; every clamp GND pad has a via 0.62 mm away (via to L2 is 0.21 mm). SDR clamps at (7.3/9.4, 57/62), after C1003, 4.6-6.7 mm from the jack. |
| 17 | Relay NC path | Pins 2 and 7 (GND): three 0.8 mm wide stubs of 0.88 mm each with vias; K1001 pads solid-connected by DRU; NO pins 4/5 left open. Board part about 0.1 nH per pole (my estimate). |
| 18 | DC blocks | C803 1.6 mm and C1003 3.7 mm from their jacks. |
| 19 | Diplexer | Fits in x 36-47, y 65-73; LPF and HPF are 9 mm apart; L501/L502 are in line 3.0 mm pitch (gap 1.4 mm), L504/L505 side by side 3.4 mm; no inductor within 1.4 mm of another. R501/R502 bypass stubs are pad-length only in the dual build. |
| 20 | LNA | ERA-3SM+ (Micro-X) land pattern from case drawing; both GND pads have 3 vias at 0.91 mm (pad ends) plus one more; in/out DC blocks 1.6-2.5 mm from the pins; PE4239 centre pins via 0.45/0.2 under the body. |
| 21 | Override / blank-MCU nets | `CMP_HF_N`, `CMP_VU_N`, `PTT_N`, `CMP_N`, `HOLD_RC`, `TX_HOLD_N`, `CTL1_IN`, `CTL2_IN`, `CTL1`, `CTL2` all routed and DRC-connected; pull resistors R723/R724 (100k) sit at U705 pins; detector nodes N_HF 4.2, N_REV_HF 4.0, N_VU 3.2 mm. CTL1/CTL2 are 32.5 and 27.7 mm to U801, long but DC. |
| 22 | Digital / USB / power | USB pair reference plane 95 % solid L2; USB path 12 mm; MCU decoupling 1.7-2.2 mm (except C206); crystal pad to MCU pin 2.4 mm; VDDA filter next to pin 13. |
| 23 | Zone priority | L3 3V3D polygons priority 2-4, GND L3 priority 0 (correct); F/B/L2 pours single zone; islands removed. L2 fill 9302 mm2, voids only at THT pins, mounting holes and the SMA cut-outs (largest foreign void 16.7 mm2 at the toroid pads). |
| 24 | Manufacturability | 1622 vias: 1619 x 0.6/0.3, 3 x 0.45/0.2 (ring 0.125, JLC 4-layer minimum); THT pads 2.6/1.3, 1.7/0.9, 2.0x2.6/1.1; copper to edge 0.3; no via-in-pad except the 5 under U801 (one 0.6 mm partial overlap at D102); DRC log has only the 2 USB-C silk warnings (verified: file contains no `rule_severities` override, only the default ignored checks). |
| 25 | Fab outputs | Gerber zip has 16 files: 4 copper, 2 mask, 2 paste, 2 silk, Edge.Cuts, PTH + NPTH drills, drill maps, job file; BOM/CPL consistent with the board (see minor 15). |

---

## 5. Generator (`pcb07_*.py`): systematic findings

* **L3 is a router layer with no RF awareness** (`LAYERS = (F, B, I2)`, deny only for the 3V3D polygon): root cause of M1. Same for vias: the router has a 0.45 mm RF clearance but no RF keep-out on inner or bottom layers beneath RF lines.
* **RF is hand-routed from tables** (`pcb07_layout.routes()`), all 0.34 mm; only `FENCED` nets get fences, and `via_row` silently skips positions where a via does not fit (no coverage check; see minor 9).
* **Clearance to pour for RF is a global DRU value (0.3 mm)**; the generator never states the coupler's own requirement (>= 3 gaps): root cause of M3.
* **The generator's own checks are not DRC** (`check()` covers clearance, connectivity, courtyards); KiCad DRC is the real check. It does not test L3/L4 under L4 RF routes, via proximity to RF, paste on DNP pads, nor the pair gap of USB.
* **Hand routes use absolute coordinates** (e.g. the link, coupon); parts moved later do not move them. Fine now, dangerous after the first manual edit (the report already says: stop the generator).
* **Net-class patterns by exact name** (`ANT_HF` global but `/hf_strip/RADIO_HF` hierarchical): works now; renaming a sheet silently drops the HV class.
* Y flip, rotation, aux origin for CPL are consistent (verified on all rows).

---

## 6. Order of work I would suggest

1. M2 (decide the link selector, one schematic edit), M3 (pour keep-out and re-run the 2-D solver with the real pour), M1 (router keep-outs, rerun, re-check with the same shapely probe).
2. Minor 1, 4, 7, 10, 12, 13 are cheap in the same pass.
3. Gates (section 3), then order with impedance control and the coupon on the panel.
