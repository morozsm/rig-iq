# rig-iq Lite / Lite-Wide daughterboard: independent layout review 2 (draft D)

Reviewed: branch `lite-layout` at be1503b, `kicad/rig-iq-lite/rig-iq-lite.kicad_pcb` (KiCad 10.0.6, stored fills), `output/bom-lite*.csv`, `fab/`. The main board used for mating is `origin/main` a109da9. Its board file has not changed since review 1. No design file was changed.

**Verdict: the layout can be ordered after one mechanical decision (M1). All 9 findings of review 1 are closed or deferred with a reason. DRC, ERC and mating are clean. M1 is a screw-head interference at H1 / H2: it is fixed in the hardware BOM, not in the copper.**
Counts: M 1, N 5, O 16. The N items are small local copper edits plus one schematic capacitor (N5).

## 0. Method

* I used KiCad's own `pcbnew` Python (10.0.6) on a scratch copy, with my own scripts, not the designer's probe:
  * the shortest copper path from pad centre to pad centre, over tracks, vias and pad shapes;
  * edge-to-edge proximity on the same layer and on the adjacent layer (L3 / L4 are 0.21 mm apart);
  * stored GND fills, sampled for plane voids and for the reference plane under each track.
* Coordinates are board-local mm (file minus 100, origin top left, y down), as in `LAYOUT-REPORT.md`. L1 = F.Cu, L2 = In1.Cu, L3 = In2.Cu, L4 = B.Cu.
* EST marks a closed-form estimate.
* **The can datasheet was not obtained.** The Wurth and Masach pages I could read do not list 3670473 / 3671473 / MS473. The land, height and paste figures below are therefore checked against the designer's transcription in `kicad/tools/pcblite_can.py` (Wurth rev 002.000), not against the PDF.

## 1. Review 1 findings: status

| ID | Status | Evidence (measured on draft D) |
|---|---|---|
| M1 U2 decoupling | **Fixed**, small residual | U2 pin 16 to C501 is 1.79 mm and pin 15 to C501 is 2.44 mm, with no vias (the target was under 1.5 mm; U2's courtyard limits it). C501's GND pad is 1.33 mm from the nearest GND via. All 29 segments of `3V3_QSD` are 0.35 mm. C303 to U2 pin 16 is 9.7 mm with 2 vias. |
| M2 `VREF_Q` returns | **Fixed** (paired, not identical) | C503 / C504 are 2.16 / 2.15 mm from C218 and C502 / C505 are 3.63 / 3.62 mm, all on L1 with no vias. C218's GND pad has a GND via at 0.83 mm. |
| M3 Lite-Wide routing | **Fixed** | Copper / vias: `W_AP` 8.1 / 2, `W_AN` 7.9 / 0, `W_BP` 3.2 / 0, `W_BN` 7.1 / 2. `W3_P2` U20 to R823 is 9.0 mm with 2 vias. C844 / C845 are 1.48 / 1.36 mm from U6, with no vias. ADC digital nets within 0.5 mm of any Wide node, same or adjacent layer: **0 mm**. Residual coupling from the LO lines: see N1. |
| N1 decoupling | **Fixed, 2 just over target** | U10 1.37, U9 1.46, U5 pin 3 1.18, U18 1.96 mm. Over the 2 mm target: U5 pin 19 to C714 2.34 mm; U7 pin 7 to C304 3.24 mm (its 10 uF, C904, is at 5.16 mm). |
| N2 `LO_S1` beside `P3` | **Fixed except at the U2 pins** | 4.31 mm within 1 mm and 1.23 mm within 0.4 mm. The minimum gap, 0.18 mm, is between adjacent U2 pins 2 / 3 and cannot be avoided. |
| N3 L2 slots under U5 | **Improved** | Largest L2 void below U5: 2.1 mm2 (x 38.15 to 40.65, y 50.3 to 51.8), was 6.1 x 2.45 mm. 17 fast-net vias have no GND via within 1.5 mm. The ones that matter (layer changes to L4) are in N4. |
| N4 LPF inductors | **Partly fixed; deferral accepted** | All 18 inductors have a GND via within 1.71 mm. All 18 are still at 90 degrees (coaxial columns). The reason for the deferral (it re-does six 50 ohm columns for an estimated coupling) is stated, and the stop band stays a bench gate (O15). |
| N5 H3 standoff side | **Fixed** | No non-GND copper on L4 within 3.2 mm of H3, and no pad within 4 mm. The nearest copper is `VCOM` on L3 at 1.8 mm (inner layer) and `LEG_P2` on L1 at 2.8 mm. |
| N6 bottom fiducials | **Fixed** | FID4 to FID6 on B.Cu at (1.6, 52.9), (57.4, 52.9), (1.6, 26.5). |
| O1 J1 at the edge | Deferred to the coordinator (report section 14, item 1) | Unchanged: 0.21 mm. |
| O6 `VCOM` bypass | Deferred as a schematic change | Raised to N5 below: the digital lines beside it have grown. |

## 2. Must fix before order (M)

### M1. H1 / H2: the screw head has zero or negative worst-case clearance to the frame wall and the cover skirt
* **Location:** H1 (3.5, 2.7) and H2 (55.5, 2.7). The frame outline is x 5.85 to 53.15 and the cover outline x 5.55 to 53.45. MECH4 in both BOMs.
* **Evidence:**
  * From the screw axis, the frame wall is **2.35 mm** away and the cover skirt **2.05 mm**. The land is cut back to r = 2.40 mm. My land samples show that the 0.3 mm wall overhangs the land edge over 1.4 mm at each screw. The minimum land width there is 0.84 mm.
  * MECH4 specifies a cheese head of 4.5 mm or less (radius 2.25) and 1.7 mm high or less, "ISO 1207 / DIN 84 class". ISO 1207 M2.5 allows dk up to 4.5 mm and k up to **1.8 mm**.
  * Lateral: 2.35 - 2.25 = 0.10 mm, nominal. An M2.5 screw in a 2.7 mm hole can move 0.10 mm, so the worst case is **0.00 mm**, before any frame placement or reflow offset. The 1.5 mm land lets a 0.3 mm wall float.
  * Vertical: the head reaches 0.2 mm under the cover skirt in plan. The skirt's lower edge is 1.8 mm above the board (5.3 - 3.5, nominal and unverified, see O5). A standard head is up to 1.8 mm high, so the clearance is **0 mm**.
  * The report states that the project's own 2.5 mm keep-out is not met (section 14, item 0).
* **Why it matters:**
  * The head may not seat, which leaves the stack unclamped at the two screws next to J1.
  * Or the head pushes on the frame or blocks the cover.
  * It is found only at assembly, after JLC has soldered the frame.
* **Fix (BOM and mechanics only; no copper change). Decide before the parts order:**
  * (a) M2 hardware at H1 / H2 (or at all three, for one standoff type). The holes on both boards are 2.7 mm. An M2 ISO 1207 head is 3.8 x 1.3 mm: 0.45 mm nominal to the wall (0.10 mm with the screw fully off-centre) and 0.5 mm under the skirt.
  * Or (b) nylon snap-in PCB spacers at H1 / H2, with no head on top.
  * Either way, specify a real MPN for the screw, not a class, and run a 3D stack check with the maker's STEP models of the frame and cover.
  * Keep "check on the first board" in the report.

## 3. Should fix (N)

### N1. The LO select lines run broadside over a Lite-Wide stage-1 output; the report's "3.7 mm" leaves them out
* **Location:** `LO_S0` (L3, x 43.9) and `LO_S1` (L3, x 44.65), y 20 to 24.2, directly above `W2_P3` (L4, U17 output). The worst points are (43.86, 24.19) and (44.65, 22.54).
* **Evidence:**
  * LO-class copper within 0.5 mm of a Wide filter node, same or adjacent layer: **15.3 mm in total**. Report section 12 gives 3.7 mm, because it counts only `LO_I2` and `SI_CLK1`.
  * Largest items:
    * `LO_S0`-`W2_P3` 3.32 mm and `LO_S1`-`W2_P3` 3.02 mm, overlapping in plan (0.21 mm dielectric);
    * `SI_CLK1`-`Net-(C831-Pad1)` 1.85;
    * `Q1`-`Net-(C804-Pad1)` 1.40;
    * `LO_I2`-`W2_P0` 1.32;
    * `LO_S1`-`Net-(U17B-+)` 1.31;
    * `LO_S0`-`Net-(C811-Pad1)` 1.20;
    * `XO24_OUT`-`W3_P2` 1.0 (L1, 0.40 mm).
  * `Net-(U17B-+)` is an op-amp input, which is high impedance.
* **Why it matters:**
  * About 0.15 to 0.2 pF EST of broadside coupling at f_LO, from 3.3 V edges, into a node that feeds the AD7380 through stage 2.
  * Products of f_LO with the sample rate can alias into the band. In Lite, `W2_P3` is 23 mm of floating copper that bridges the select lines to its other neighbours.
* **Fix:**
  * Move `W2_P3` (and the `U17B-+` / `C811` stubs) off the x 43.9 to 44.65 corridor on L4 at y 20 to 24, or give L4 ground under the selects there.
  * Correct the table in report section 12.
  * Keep the bench item "Lite-Wide LO-related spurs".

### N2. The frame land is 0.2 mm from the top board edge over 44 mm
* **Location:** SH1 land, outer edge y = 0.20 (land outline x 5.25 to 53.75, y 0.20 to 24.70). Mask opening from y = 0.40.
* **Evidence:**
  * The board's copper-to-edge rule is 0.2 mm. It was introduced for J1 pins 23 / 24 only, which the main board fixes.
  * The land now uses that rule along **44.3 mm** of the routed edge (sampled at y = 0.25).
  * The land runs 0.6 mm outside the wall's outer face (y 0.8), which no fillet needs.
* **Why it matters:** this is at JLC's routed-edge minimum. Outline tolerance and edge burr can expose or lift copper on the one ground seam that the can relies on.
* **Fix:** trim the land's outer edge along the top side to y ≥ 0.35 (0.45 mm still left outside the wall), or confirm in the JLC DFM before ordering.

### N3. J1 pins 1 / 2 (`+5V_L`) are 0.31 mm from the exposed GND frame land, on the hand-soldered side
* **Location:** J1 pins 1 / 2 at (9.90, 25.70) / (7.36, 25.70), 1.7 mm pads. The frame land is cut back to y 24.55; the wall's outer face is at y 24.1.
* **Evidence:**
  * The copper gap from both pins to the land is **0.31 mm** (DRC minimum 0.127).
  * The mask web is about 0.35 mm.
  * J1 is placed on the bottom, so it is soldered by hand on top, after JLC has reflowed the frame there.
  * The 5.3 mm wall is 1.6 mm from the pin centres.
* **Why it matters:** a solder bridge here shorts the main board's `+5V_L` to ground. The iron's access is also restricted by the wall.
* **Fix:**
  * Trim the land locally to y ≤ 24.25, which leaves 0.15 mm outside the wall and gives a 0.6 mm gap.
  * Add an assembly note: solder pins 1 / 2 with a fine tip, and measure `+5V_L` to GND before the first power-up.

### N4. Layer changes to L4 on the LO quadrature lines have no nearby GND via
* **Evidence:** L1 to L4 vias (L1 references L2, L4 references the L3 pour), with the distance to the nearest GND via:
  * `Q1` (34.45, 31.18) 1.64 and (39.90, 32.53) **2.00 mm**;
  * `Q2` (39.90, 30.57) **2.35** and (31.25, 31.82) 1.15 mm;
  * `LO_I2` (35.80, 35.05) 1.53, (28.40, 34.50) **2.49** and (33.10, 35.15) 1.90 mm.
  * Digital: `ADC_CS` (33.30, 51.10) 2.02, `AK_SDTO` (38.55, 50.70) 1.71, `ADC_CLK` (35.80, 53.45) 1.65 mm.
  * `Q1` / `Q2` are otherwise well matched: 11.96 / 11.78 mm, 2 / 2 vias.
* **Why it matters:** the return current has to jump from L2 to the L3 pour at each of these vias. The two quadrature lines see different return loops (1.64 + 2.00 mm against 2.35 + 1.15 mm), which adds an I/Q phase error on top of the static skew.
* **Fix:** one GND via within 0.8 mm of each listed via. I did not check the room for each one; DRC will show it.

### N5. `VCOM` still has no bypass, and the digital lines beside it have grown
* **Location:** `VCOM` (U3 / U4 non-inverting inputs): 63 mm of copper, 6 vias (L3 31.0, L1 16.1, L4 16.1 mm).
* **Evidence:**
  * Digital copper within 0.4 mm, same or adjacent layer:
    * `ADC_CS` **5.41 mm** (min 0.095 mm lateral, adjacent layer);
    * `AK_SDTO` 2.62 mm (min 0.10);
    * `ADC_CLK` (BICK) 1.49 mm (overlapping crossing);
    * `I2C_SCL` 0.51 mm.
  * In review 1 this was 6.7 mm in total, on the same layer only.
  * No capacitor on the net is closer than R213 / C220 (review 1 O6). That item is deferred in report section 14.
* **Why it matters:**
  * The pickup is mostly common-mode for the AK5552, but resistor mismatch converts part of it to differential.
  * `AK_SDTO` and BICK run during every capture, so the pickup is synchronous with the data.
* **Fix:** the 100 nF at the U3 / U4 pin 3 / 5 junction (schematic change), and move `ADC_CS` off the `VCOM` run on L3 / L4 in the cleanup pass.

## 4. Draft C / D costs listed by the author: verified

| Cost claimed | Measured | Verdict |
|---|---|---|
| LO clocks within 0.5 mm of Wide nodes: 3.7 mm | **15.3 mm** when the select lines, `Q1` / `Q2` and `XO24_OUT` are counted | Undercounted. See N1. |
| 10 bottom pads under the `LPF_IN` run | **0** bottom pads overlap `LPF_IN` copper in plan. The nearest are R812 0.26 mm, C811 0.37 mm and R811 0.46 mm, with L2 + L3 ground between. | Harmless. The report is conservative. |
| Longer op-amp stubs in Lite | Op-amp to Wide resistor: `LEG_P0` 34.7 / 4 vias, `LEG_P1` **51.1 / 5**, `LEG_P2` 35.3 / 5, `LEG_P3` 24.6 / 2. Lite path to the AK resistor is unchanged: 13.4 / 19.3 / 11.0 / 13.3 mm. | Acceptable. See O2. |
| BICK / SDTO difference 4.6 mm | BICK 3.18 + 39.45 = 42.63 mm (5 vias), SDTO 2.62 + 44.69 = 47.31 mm (6 vias): **4.68 mm** | Inside the 5 mm spec, with a 0.32 mm margin (O9). |
| 3 signal vias near RF | `P0` 0.44 mm from `QSD_IN`, `3V3_QSD` 0.45 mm from `LPF_OUT`, `LPF_S1` 0.60 mm from `LPF_IN` / `LPF6_IN` | Confirmed. Minor. |
| LO selects equal | `LO_S0` / `LO_S1` 23.04 / 23.08 mm, 2 / 2 vias. L3 share 16.4 / 11.2 mm: about 6 ps EST of extra delay on `LO_S0`, 0.1 degree at 54 MHz. | OK. |

## 5. Shield can (SH1)

| Check | Result |
|---|---|
| Fit of the footprint to the cited land | Copper ring outer 48.5 x 24.5 mm (x 5.25 to 53.75, y 0.20 to 24.70), 1.5 mm wide, R2.6; this matches the transcription. Mask 1.1 mm (deviation, stated); minimum 0.64 mm at the cut-backs. Paste stripe 0.5 mm, with 16.9 mm of the 136.8 mm perimeter left paste-free; the reading of the paste note is unconfirmed (O5). The frame paste is in the F.Paste of both Gerber zips. |
| Land continuity | Continuous ring. Under 1.0 mm wide only at H1 / H2 (26 samples of 0.1 mm; minimum 0.84 mm), where the wall overhangs the land edge by 0.05 mm or less over 1.4 mm (M1). The land is cut back 0.31 mm from J1 pins 1 / 2 (N3). |
| Height of parts under the cover | 70 top parts inside the frame: 0402 / 0603 / 0805 / 1008 chips, 3 x TSSOP-16, 1 x SOT-23, 3 test pads. The tallest is a 1008 wirewound (Coilcraft 1008CS class, about 2.3 mm max EST) against 5.0 mm inner height: at least 2.7 mm margin. No part straddles the wall. Nothing lies in the band between the frame and the cover outline. |
| Stitching | 85 GND vias within 1.4 mm of the land centre line. The largest gap is **2.51 mm**, at (8.7 to 11.2, 24.8) beside J1 pin 1; everywhere else 2.01 mm or less. That is under λ/1000 at 54 MHz: fine. |
| Signals under the wall | None on L1. **30 tracks of 22 nets** cross the frame outline on L3 / L4, not the 8 nets on L3 listed in `can-check.txt` (O3). All are below the solid L2, so outside the shielded volume. `LITE_RF` (L3 stripline, 0.27 mm) has L2 and L4 ground at the crossing and GND vias at 0.96 / 1.03 / 1.33 mm. |
| RF parts inside | All 56 listed RF parts are inside, and J2 is outside: confirmed. |
| BOM / CPL | SH1 is in both JLC BOMs and CPLs at (29.5, 42.25), rotation 0 (frame centre, lower-left origin; correct). But see O4. |

## 6. Observations and bench checks (O)

1. **Direct-mode I/Q clocks are unequal.** I: U7.10 to R902 to U10.3 is 3.5 + 22.3 = **25.8 mm, 0 vias**. Q: U7.9 to R903 to U10.6 is 7.7 + 27.5 = **35.3 mm, 8 vias**. That is about 60 ps EST, 1.2 degrees at 54 MHz. The skew is static and calibrated out, but measure image rejection in direct mode as well as divider mode.
2. **Open op-amp stubs in Lite** (section 4). These are 25 to 51 mm on the U3 / U4 outputs, partly under the RF section and across the LO selects. That is a few pF EST and different on each leg. In a later revision, a DNP 0 ohm at each op-amp output would remove the stubs from Lite.
3. **`can-check.txt` undercounts the wall crossings.** On L4 it misses `3V3_QSD`, `VREF_Q`, `VOPA`, `LEG_P2`, `W2_P3`, `Net-(U17B-+)`, `LPF_S0`, `LPF_S1`, `LPF_OEA_N` and `LPF_OEB_N`. On L3 it misses `VBIAS`, `LEG_P3` and `U2_UNUSED`. This is harmless, because everything is below L2. But the report's sentence "every signal passes the wall on L3" is wrong.
4. **SH1 footprint attributes.** In the board file SH1 is `board_only`, `exclude_from_pos_files` and `exclude_from_bom`. It is anchored at the board origin (0, 0), and the frame is offset inside the footprint. It has no courtyard. JLC gets it only through `fab_export.py`. A KiCad-native position or BOM export, or a JLC plugin, silently drops the frame. Also, DRC cannot catch a part that is moved onto the wall later.
5. **Can data unverified (section 0).** These need the PDF, or a sample:
   * cover height 3.5 mm, which gives the 1.8 mm skirt in M1;
   * wall thickness 0.3 mm;
   * the paste note.
   
   The Wurth WE-SHC family page says "Tape & Reel"; the report says tray. Ask JLC whether it accepts the frame as a global-sourced or consigned part before you commit to placement by JLC.
6. **`AVDD_A`** (class PWR) is now 0.2 mm on all 59 segments, 73 mm and 15 vias (review 1: 0.35 mm). C707 is 2.35 mm from U5 pin 6, so the DC drop is negligible. Widen it in the cleanup.
7. **AK5552 bulk capacitors far away:**
   * C713 (4.7 uF, internal LDO) is 10.0 mm from pin 19;
   * C712 (10 uF) is 16.4 mm / 2 vias from pin 17. Its 100 nF, C711, is at 2.26 mm.
   
   Check the AK5552 data sheet's placement note for VDD18.
8. **`XO24_OUT`** (24.576 MHz) runs for 1.0 mm at 0.40 mm beside `W3_P2` on L1 at (32.1, 41.9). Draft C's "no clock within 0.5 mm" covers L3 / L4 only.
9. **BICK / SDTO margin** is 0.32 mm (section 4). Do not lengthen SDTO (`ADC_D0`) in the cleanup.
10. **L2 void** of 3.1 mm2 at x 30.45 to 32.8, y 38.9 to 42.15. It is formed by the merged antipads of six vias (`3V3_ADC`, `AVDD_A`, `W3_P2`, `Net-(U20A-+)` x 2, `AK_PW0`). None of the fast nets I checked loses its L2 reference there.
11. **Variant BOMs:** they agree with the JLC BOMs and CPLs:
    * Lite has 208 JLC references and 0 bottom parts; Lite-Wide has 216, with 69 on the bottom (J1 in the BOM only);
    * no DNP part is in a JLC BOM;
    * no part is in the wrong variant.
    
    But the **DNP column is empty in both files**. Unfitted parts are left out instead of being marked, including the 12 option parts (C214, C905, C906, R204, R303, R308, R309, R311, R907, R910, R911, X1). Add DNP rows, at least for R910 / R911 (the direct-mode links).
12. **J1 MPN is TBD.** MECH3's 11 mm standoff assumes a 2.5 mm insulator and mating pins that suit the PM254-2-12-Z-8.5 socket. Choose the header and check both.
13. **Mechanical BOM, otherwise checked:**
    * 6 screws for 3 F-F standoffs;
    * thread engagement 3.4 mm, or 2.9 mm at H3 with the washer;
    * coax J1002 (22.25, 53.25) to J2 (31.7, 45.3): 12.4 mm in plan and 12.6 mm in height, so 50 mm is enough;
    * the MECH6 washer is now optional (N5 is fixed on L4; `LEG_P2` on L1 is 2.8 mm from the axis, outside a 5 mm washer).
14. **Bottom test points** TP701/702/705/706/709/710 and TP801 to TP804 cannot be reached in the stack. This is unchanged from review 1.
15. **LPF stop band** (N4 deferral): measure each branch with the cover on and off.
16. **Process gates, unchanged:**
    * JLC impedance calculator;
    * DFM and placement preview, including the bottom-side rotations (for example U6 is 0 degrees in KiCad and 270 in the CPL);
    * a Gerber viewer pass;
    * the price of 325 vias at 0.45 / 0.2.

## 7. Verified OK (with numbers)

| # | Item | Result |
|---|---|---|
| 1 | DRC (rerun, `--severity-all --schematic-parity --refill-zones`) | 0 errors, **0 unconnected, 0 parity**, 2 warnings (J1 B.Silkscreen clipped by the edge) |
| 2 | ERC (rerun) | 0 violations |
| 3 | Refill against stored fills | GND fill areas identical (L1 1165.1, L2 2879.1, L3 2377.3, L4 1962.3 mm2) |
| 4 | J1 against J1101 | Pin 1 offset (129.5, 135.8) in file coordinates; all 24 pins within **0.000 mm**; net names agree on every pin (pin 19 is the spare) |
| 5 | H1 to H3 against H1101 to H1103 | (3.5, 2.7), (55.5, 2.7), (55.5, 44.2); 2.7 mm NPTH on both boards; exact |
| 6 | Underside | 80 bottom footprints (Lite-Wide). None overlaps the J1101 socket body (x 6.09 to 11.17, y 24.43 to 54.91). Tallest is SOIC-8. Main-board parts under the outline are unchanged since review 1 (SOIC-8 U601, SSOP-8 U705, LGA U801, WW107, 2512 R401). |
| 7 | AK5552 inputs | `AIN1P/N`, `AIN2P/N`: no digital or LO copper within 0.4 mm, same or adjacent layer |
| 8 | Rules / JLC | Tracks: 0.15 mm minimum (11 segments, `SI_CLK2` and `Net-(U17A-+)`), RF 0.34 mm. Clearance 0.127 mm. Vias 0.45/0.2 (325) and 0.5/0.25 (343), annular ring 0.125 mm minimum, PTH ring 0.15 mm minimum. Copper to edge: J1.23/24 0.21 mm, C621 0.275 mm, and the frame land 0.20 mm (N2). |
| 9 | Rails | `+5V_L`, `3V3A`, `VCC25`, `V_BOOST`, `V5_PRE`, `VOPA` and `3V3_QSD` are 0.35 mm throughout. `3V3_ADC` has 6 segments at 0.2 mm and `3V3_LO` 3 at 0.25 mm. `AVDD_A`: see O6. |
| 10 | Fab files | CPL positions are on the board's lower-left origin (U2 (49.0, 42.4), J2 (2.2, 45.2), U6 (31.4, 5.1) bottom). BOM and CPL references agree; J1 is in the BOM only. |
