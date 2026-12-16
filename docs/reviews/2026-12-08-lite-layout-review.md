# rig-iq Lite / Lite-Wide daughterboard: independent layout review (first draft)

Reviewed: branch `lite-layout` at 762fdf2, `kicad/rig-iq-lite/rig-iq-lite.kicad_pcb` (KiCad 10.0.6, fills present), variant BOMs and the JLC files in `fab/`. Main board for mating: `origin/main` a109da9 (`kicad/rig-iq-rev07/rig-iq-rev07.kicad_pcb`). No design file was changed.

**Verdict: not ready to order. DRC, ERC and mechanical mating are clean, but there are 3 must-fix items in the QSD core and in the Lite-Wide routing.**
Counts: M 3, N 6, O 12. M1 and M2 are small placement and routing edits. M3 is a re-route of the Lite-Wide anti-alias section. It can be deferred only if no board from this order will be built as Lite-Wide.

## 0. Method

* My own stdlib s-expression parser and scripts (not the designer's `pcblite_probe.py`):
  * shortest routed copper path pad to pad over tracks and vias. Track overlaps count as connections, because the router leaves many endpoints 0.05 to 0.1 mm apart;
  * the KiCad filled zones rasterised at 0.05 mm, for plane voids and reference-plane checks;
  * same-layer and L3/L4 adjacency for crosstalk.
* Coordinates are board-local mm (file minus 100, origin top left, y down), as in `LAYOUT-REPORT.md`. L1 = F.Cu, L2 = In1.Cu, L3 = In2.Cu, L4 = B.Cu.
* Inductances and resonances are closed-form estimates, marked EST: about 0.3 nH/mm for a 0.2 mm track 0.21 mm over its plane, and 0.5 to 1 nH per through via.

## 1. Must fix before order (M)

### M1. The mixer U2 has no local decoupling, and its whole supply net is 0.15 mm
* **Location:** U2 pins 15/16 (`3V3_QSD`) at (51.18, 10.44) / (50.53, 10.44).
* **Evidence:**
  * The nearest capacitor reached over copper is C303 (44.25, 7.55), by **77.1 mm of track and 5 vias**. The route runs from U15 pin 16 around the board, 75.9 mm.
  * C501 is the 100 nF of the qsd sheet (U2's own cap), but it sits at (44.5, 3.8): 9.5 mm straight from pin 16, 83 mm over copper, next to U15.
  * All of `3V3_QSD` (153.2 mm, 10 vias) is 0.15 mm wide, although the net is in class PWR (0.35 mm). U1 and U15 are fine: C302 and C303 are 1.2 mm from their pins.
* **Why it matters:** U2's gate drivers switch at f_LO (up to 54 MHz) through the select inputs. VCC bounce modulates the switch on-resistance and timing on all four legs, giving LO-related spurs and image rejection loss. 77 mm of 0.15 mm track is about 60 nH (EST), about 20 ohm at 54 MHz.
* **Fix:**
  * Move C501 to U2 pin 16, pin to pad under 1.5 mm, with its own GND via.
  * Widen `3V3_QSD` to the 0.35 mm class width.
  * Optional: a second 100 nF at pin 15, or feed U2 from C303 with a short direct track instead of the 76 mm loop.

### M2. The sampling-capacitor return (`VREF_Q`) is long, inductive and different on each leg
* **Location:** C502 to C505 (1.5 nF) at x 51.0 to 55.8, y 20.47. Their `VREF_Q` pads return to the only nearby bypass, C218 (100 nF, 44.75, 21.3).
* **Evidence:**
  * Routed `VREF_Q` paths to C218: C502 and C503 **10.6 mm with 4 vias**, C504 7.7 mm with 3 vias, C505 6.4 mm with 2 vias, mostly on L4 (9.6 mm for C502).
  * The 10 uF C217 (27.5, 25.75) is 29 to 34 mm away.
  * `VREF_Q` is 82 mm of copper in total, with 10 vias.
  * The `VREF_Q` and `P2` vias at (52.4, 22.1), (51.1, 22.1) and (51.75, 22.4) are 4.6 to 5.4 mm from the nearest GND via.
  * The spec (section 10) asks for "return to `VREF_Q` through a local plane via".
* **Why it matters:**
  * In the Tayloe detector the RF current flows continuously through whichever sampling cap is on, then into its return.
  * About 5 to 7 nH (EST) for C502 against 1.5 nF puts a series resonance near **50 to 55 MHz**: the cap stops acting as an integrator on 6 m. C505's shorter return resonates nearer 75 MHz (EST).
  * The legs therefore see different series impedances: an I/Q gain and phase error that changes with frequency, which the single-tone calibration cannot fully remove.
* **Fix:**
  * Put a `VREF_Q` copper island on L1 under the four cap returns, or give each cap its own 100 nF to GND at its `VREF_Q` pad.
  * Move C218 into that island, under 1.5 mm from the caps, with 2 GND vias.
  * Keep the four return paths identical (same length, same via count, no L4 detour).

### M3. Lite-Wide anti-alias and ADC input routing (the PCB is shared, so it is fixed by this order)
* **Location:** the bottom-side Wide section around U17 to U20 and U6.
* **Evidence:**
  * **`W3_P2`** (U20 output to R823): **158.7 mm routed, 22 vias**, for pads that are at most 11.9 mm apart. It is 164.5 mm of copper (L4 105.0, L3 44.3, L1 15.2). It also passes under 15 RF/LO nets, as the designer's report says.
  * **`W_BN`** (AD7380 pin 5, an ADC input): a **78.1 mm stub with 8 vias** to TP804.
  * `Net-(C804-Pad1)`: 48.5 mm with 8 vias, for a 4.5 mm span.
  * **`ADC_D0` on L3 runs 9.3 mm directly under `W_BP`** (AD7380 pin 6) on L4, 0.21 mm apart, with no plane between. In Wide this is the SDOA data stream. `ADC_CS` runs 2.5 mm beside `W_BP` at 0.37 mm.
  * L4 Wide nodes run over L3 tracks (L3 voids): `W3_P2` 20.0 mm, `W_BP` 12.5 mm, `W3_P3` 7.7 mm.
  * AD7380 `REFIO`: C844 is 3.4 mm away in a straight line but **7.8 mm and 2 vias** over copper. `REGCAP`: C845 at 4.0 mm with 2 vias.
* **Why it matters:**
  * SAR inputs see digital edges directly. With about 0.4 pF of broadside coupling (EST) into the 330 pF input capacitor, that is about 4 mV (EST), roughly 50 LSB at 16 bits, synchronous with the readout.
  * The 159 mm op-amp output route adds about 15 pF of load (EST) and acts as an antenna.
* **Fix:**
  * Re-route the Wide section by hand: U20 to R823 directly (under 15 mm).
  * Move TP804 next to C833, or drop it.
  * Keep all SPI and I2S nets off L3/L4 under the `W_*` nodes, or give L3 a solid GND area under the AD7380 input network.
  * Put C844 and C845 next to their pins.
  * If this order is Lite-only, record M3 as a known defect of the shared Gerbers.

## 2. Should fix (N)

### N1. Decoupling far from the pins (routed pin to cap)
| Pin | Nearest cap over copper | Note |
|---|---|---|
| U10 pin 16 `3V3_LO` (LO select mux) | C909 (38.5, 27.2): **11.0 mm, 2 vias** | drives the 31 mm select lines at 54 MHz |
| U9 pin 5 `VCC25` (divider inverter) | C908 (24.55, 36.45): **8.3 mm, 3 vias** | inside the divide-by-4 loop: jitter and I/Q phase |
| U5 pin 3 `VREFH` | C709: **4.4 mm, 2 vias**; C710 9.4 mm | the BOM row says "closest to pin 3" |
| U5 pin 19 `AK_VDD18` (internal LDO) | C714: 6.5 mm, 2 vias (13.7 mm of the net is 0.15 mm); C713 4.7 uF 9.3 mm | |
| U7 pin 7 VDDO | 100 nF C304: 7.0 mm (10 uF C904 at 2.4 mm) | spec: 100 nF + 10 uF per pin group |
| U18 pin 8 (Wide) | C853: 9.4 mm, 2 vias | |

For comparison, these are fine: U1/U15 1.2 mm, U3 0.7, U4 1.0, U8 1.6, U7 pin 1 1.5, U5 `AVDD` 1.9 and `TVDD` 1.8 mm (1 via).

**Fix:** move the caps listed to under 2 mm from their pins, on the same side, each with its own GND via.

### N2. `LO_S1` runs beside sampling node `P3`
* **Location:** `LO_S1` (49.75, 17.9) to (49.75, 26.0) and (44.86, 26.0) to (49.75, 26.0); `P3` at x 50.27, y 20.4 to 26.15, and (47.5 to 49.87, 26.55).
* **Evidence:** **11.0 mm within 0.4 mm, minimum gap 0.31 mm**, same layer (L1). No other LO or clock net comes within 1 mm of `P0` to `P3` or `QSD_IN`: `LO_S0` is at least 1.17 mm away, and `LO_S1` is 2.98 mm from `QSD_IN`.
* **Why it matters:** a 3.3 V edge at f_LO couples into one leg only. The injection is asymmetric, so it gives an offset and spurs on I that Q does not have.
* **Fix:** keep `LO_S1` at least 1 mm from `P3` (move the vertical run west of x 49.0), or put a GND track between them.

### N3. L2 slots under the AK5552 fan-out
* **Location:** x 36.6 to 42.7, y 50.35 to 52.8 (6.1 x 2.45 mm), below U5; x 34.65 to 36.15, y 44.0 to 49.2 (1.5 x 5.2 mm), along U5's left pin row; x 27.9 to 32.1, y 48.4 to 53.1 (under U6).
* **Evidence:**
  * The vias are at 0.5 to 1.0 mm pitch. Below U5 they carry `ADC_CLK`, `AK_LRCK`, `AK_SDTO`, `OVF`, `AK_TESTO`, `I2C_SDA`/`SCL`, `AK_SLOW` and `AD_SDOB`. On the left row they include `AK_MCLK` (35.1, 45.25).
  * The L2 antipad is 0.45 + 2 x 0.25 = 0.95 mm. The web between vias (0.05 mm or less) is below the 0.15 mm minimum fill width, so it drops out and the antipads merge into slots.
  * The return vias are far: `AK_SDTO` (36.7, 49.9) 4.7 mm, `ADC_CS` 3.7, `ADC_CLK` (37.1, 51.6) 3.5, `I2C_SCL` 3.4, `AK_LRCK` 3.2 mm. The median for the board's fast or sensitive vias is 2.0 mm.
  * Elsewhere L2 is good: no tracks, 86 % filled, and only 0.1 to 2.2 mm of L1/L3 track crosses any L2 void.
* **Fix:**
  * Space the vias at 1.2 mm pitch or more, or stagger them, so a 0.25 mm web survives.
  * Add a GND via beside each digital via pair below U5.

### N4. LPF inductors are coaxial and closer than the spec rule
* **Evidence:**
  * Every branch is a column with the three inductors on one axis.
  * Gaps along the axis: LPF1 L411 to L412 to L413 (1008) **1.4 mm**; L431 to L433 (0805) 1.9 mm; L401 to L403 and L421 to L423 (1008) 2.13 mm; 0603 branches 3.77 and 4.47 mm. Branch to branch, side by side, the gap is 2.4 to 3.0 mm.
  * The spec rule (EST) is "orthogonal, at least 2 x body width" (4 mm for 1008).
  * **No GND via within 2 mm of 12 of the 18 inductors** (L401 to L403, L411 to L413, L422, L432, L442, L452).
  * The shunt caps themselves are well grounded: two GND vias at 0.63 to 0.8 mm each.
* **Why it matters:** coaxial coupling between adjacent sections lowers the stop-band rejection that the spec needs (40 dB or more at 3f).
* **Fix:** rotate the middle inductor of each branch by 90 degrees (L4x2), and add GND vias between the inductors. Otherwise keep it as a bench gate with the screen fitted.

### N5. H3: the track is on the standoff side, not the screw-head side
* **Location:** H3 centre (55.5, 44.2).
* **Evidence:**
  * `LEG_P2` on **B.Cu** comes within **1.8 mm** of the hole centre. `LEG_P3` and `LEG_P1` (B.Cu) and a tented `LEG_P2` via come within 2.8 mm. `LEG_P0` on L3 is at 2.4 mm (inner layer, no contact).
  * F.Cu has only GND pour from 1.3 mm outward.
  * The board is screwed from the top into a standoff that sits on the bottom. An M2.5 hex standoff of 5 mm across flats covers a radius of 2.5 to 2.9 mm (EST, typical part).
  * The report's "nylon washer under the screw head" therefore protects the wrong face.
* **Why it matters:** an I/Q output under a clamped metal standoff is protected only by solder mask.
* **Fix:** a 3.2 mm radius copper keep-out on L4 around H3 (re-route the four tracks). Otherwise specify a nylon washer or nylon standoff on the **bottom** too.

### N6. No fiducials on the bottom side for two-sided Lite-Wide assembly
* **Evidence:** 69 bottom-side parts in the Lite-Wide CPL, including U6 (VQFN-16, 0.5 mm pitch). FID1 to FID3 are on the top only.
* **Fix:** add 2 or 3 bottom fiducials (1 mm copper, 2 mm mask opening) at opposite corners.

## 3. Observations and bench checks (O)

1. **J1 at the edge.** Pins 23/24 come within 0.21 mm of the routed edge, and the header body overhangs the edge by 0.21 mm (pin 23 y 53.64 + 1.27 = 54.91 against the edge at 54.70). That causes the two DRC silk warnings. The edge rule is at JLC's limit; DFM may flag it. If the main-board keep-out allows, moving the lower edge down 0.5 mm clears both (main y 90.5 to 91.0; only low-profile parts there).
2. **`ADC_CLK` stub in Lite:** the route passes by U6 pin 16. From the routed lengths (R728 to U6 9.2, J1 to U6 33.1, R728 to J1 40.5 mm) the branch is about 1 mm, not the 11.9 mm in the report. Harmless either way.
3. **I/Q leg asymmetry.** This confirms the report:
   * `P0` 29.1 mm (19.9 on L3) and `P2` 33.5 mm (25.7 on L4), against `P3` 14.1 and `P1` 12.0 mm (mixer to coupling cap);
   * op-amp to ADC resistor: I 13.4 / 13.1 mm, Q 11.0 / 19.4 mm;
   * after the 10 ohm: 7.1 / 6.8 / 6.8 / 3.7 mm.
   
   Behind AC coupling at baseband I agree this is minor. Check image rejection on 40 m and 6 m.
4. **LO divider.**
   * `Q1` / `Q2`: 11.96 / 11.78 mm with 2 / 2 vias. `LO_S1` / `LO_S0`: 29.33 / 28.99 mm, 0.2 mm wide, no vias, L2 solid underneath. These agree with the report.
   * `Q2` also drives U9 and R913, so it is not equally loaded with `Q1` (the spec asks for equal load). The skew this causes is static and can be calibrated.
   * `LO_S0` and `LO_S1` run 18.9 mm within 1 mm of each other (minimum 0.51 mm).
5. **`LO_I1` is always driven at 4f.** SI_CLK0 feeds both R901 (`LO4F`) and R902 (`LO_I1`), so in divider mode CLK0 also carries a 16.2 mm, 2-via line plus a U10 input behind 33 ohm. That is extra load at 216 MHz, where the Si5351 is already outside its spec (Q1). `LO_I1` also runs 4.9 mm beside `VBIAS` at 0.15 mm. Option: fit R902 only for direct-mode builds.
6. **`VCOM` (op-amp + inputs) has no local bypass.**
   * The 180 pF MFB caps return to it, then 12 to 24 mm to R213, then 20.4 mm and 4 vias to C220.
   * `ADC_CLK`, `AK_LRCK` and `AK_SDTO` run beside it: 3.2 / 2.2 / 1.3 mm at 0.15 to 0.26 mm.
   * The pickup is mostly common-mode. A 100 nF at the U3/U4 pin 3/5 junction is cheap (schematic addition).
7. **Floating copper in Lite:** 32 Wide-only nets with no fitted part, 702 mm in total (`W3_P2` alone is 164.5 mm). They pass beside `ADC_CLK`, `P0`, `LEG_P2` and others. The bridging is weak, because each net has about 10 pF or more to ground (EST). It goes away with M3.
8. **Stitching:** 277 GND vias (8.6 per cm2). Pour pieces larger than 1 mm2 with 0 or 1 via: F.Cu 26, L3 24, L4 31. The largest on F.Cu is 11.35 mm2 in the LPF bank (31.0 to 34.2, 9.8 to 15.3) with 1 via. Add vias in the clean-up pass.
9. **Test points** TP701/702/709/710 (AK5552 inputs) and TP705/706 are bottom pads in Lite: they cannot be reached when the boards are stacked.
10. **Boost:** the input cap C207 is 5.5 mm (routed) from U12 pin 3, and `BOOST_SW` goes through 2 vias on L3 (5.3 mm). The output caps are 0.7 to 2.2 mm away. This stays a bench item (spurs with the boost on and off).
11. **`3V3D`** (J1 pin 7) reaches only TP101. That is intended (logic reference), and nothing on this board uses it.
12. **Process gates, as for the main board:**
    * JLC impedance calculator for 0.34 mm on JLC04161H-7628;
    * DFM upload and placement preview, with every CPL rotation checked (the offset table is unverified), especially the 69 bottom parts;
    * a Gerber viewer pass;
    * the price of the 0.2 mm drills (131 vias at 0.45/0.2).

**Bench checks to add to the report's list:**
* ripple at f_LO on the `VREF_Q` cap returns and on U2 pin 16 (before and after M1 and M2);
* image rejection against frequency on 6 m (M2);
* U10 and U9 supply ripple (N1).

## 4. Verified OK (with numbers)

| # | Item | Result |
|---|---|---|
| 1 | DRC (rerun, `--severity-all --schematic-parity --refill-zones`) | 0 errors, **0 unconnected, 0 parity**, 2 warnings (J1 B.Silkscreen clipped at the edge). DRU: RF to zone 0.4 mm, J1 spokes, U5/U6 solid. |
| 2 | ERC (rerun) | 0 violations |
| 3 | J1 against J1101 | All 24 pins land on the J1101 pins **within 0.000 mm** (offset 29.5, 35.8), with the same net on each pin. J1 is on B.Cu at rotation 180, pin 1 at (9.90, 25.70), pin 2 at x minus 2.54. |
| 4 | H1 to H3 against H1101 to H1103 | (33.0, 38.5), (85.0, 38.5), (85.0, 80.0) on both boards, 2.7 mm NPTH, exact. Outline 59.0 x 54.7 equals the main-board `Dwgs.User` rectangle (29.5, 35.8) to (88.5, 90.5). |
| 5 | Parts under the stack (about 11 mm) | Tallest on the main board inside the outline: SOIC-8 U601, SSOP-8 U705, LGA U801, ERA-3SM U903, 2512 R401; everything else is 0402 to 0805 or SOD/SOT. Tallest on the Lite bottom: SOIC-8 U17 to U20 (C214, DNP, 2.1 mm). Worst case vertical gap about 7.5 mm. Nothing on the Lite bottom overlaps the J1101 socket body (lite x 6.09 to 11.17). |
| 6 | L2 | No tracks; 86.3 % filled. Voids are only via/THT antipads and the three NPTH (3.2 mm). See N3 for the merged antipads. |
| 7 | RF | All RF tracks 0.34 mm. **0 signal vias within 0.65 mm** (edge) of RF tracks. Pour 0.4 mm (DRU). LPF_IN / LPF_OUT buses at least 5.4 mm apart. |
| 8 | ADC digital | BICK U5 to J1 42.9 mm, SDTO 43.5 mm (difference 0.5 mm, spec 5 mm or less); 33 ohm at the source (BICK 2.4 mm, SDTO 2.05 mm). No clock or digital net within 0.4 mm of `AIN*` or `LEG_*`. |
| 9 | Rails | `+5V_L`, `3V3A`, `3V3_ADC`, `AVDD_A`, `VCC25`, `V_BOOST`, `V5_PRE` at 0.35 mm. 3V3A splits into FB201/202/203, each with 10 uF + 100 nF after it, as in the spec. (`3V3_QSD`: see M1.) |
| 10 | Rules / JLC | Minimum track 0.15 mm, clearance 0.127 mm, vias 0.45/0.2 (131) and 0.5/0.25 (494), annular ring 0.125 mm; vias tented on both sides; zones 0.3 mm from the edge; nearest pads to the edge: J1.23/24 0.21 mm, C621 0.275 mm. |
| 11 | Fab origin | Gerber `Edge_Cuts` starts at X0 Y54.7 (lower-left origin); CPL U2 (52.8, 41.4) = board (52.8, 54.7 minus 13.3). Gerbers and CPL agree. |
| 12 | Variant BOMs | Lite 207 / Wide 215 references. They agree with the board DNP flags (default = Lite) and with the JLC BOM/CPL (J1 is BOM only, by design). Lite-only: U5, X2, U12/U13/L201, the 7xx AK parts, R213. Wide-only: U6, U17 to U20, the 8xx parts, R212/R214, C221/C222. R101 is 10k / 22k. 12 option parts are in neither BOM (C214, C905, C906, R204, R303, R308, R309, R311, R907, R910, R911, X1). No part was found in the wrong variant. |
| 13 | Polarity marks | Silk outlines with pin-1 / polarity features are present on every IC, U.FL, crystal/XO, D301, C710 and C214 (standard KiCad footprints, not stripped). |
