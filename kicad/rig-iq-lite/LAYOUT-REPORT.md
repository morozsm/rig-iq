# rig-iq Lite / Lite-Wide daughterboard: layout report (draft D, 2026-12-08)

**Status: a draft. Do not order.** Nothing has been built or measured. The bench-gated risks of
`SCHEMATIC-REPORT.md` section 8 come first. Draft B worked through the findings of
`docs/reviews/2026-12-08-lite-layout-review.md`, draft C closed M3 (section 15). **Draft D replaces the partial
fence by a standard two-piece shield can over the RF section** (section 7; fix log in section 12; mechanical BOM in
section 16). Drafts C and D have not been independently reviewed.
**Decisions that are not the layout's to take are in section 14. The first one is a screw-head clearance that does
not meet the 2.5 mm keep-out.**

![floorplan](output/floorplan.png)

| Top (frame fitted) | Bottom |
|---|---|
| ![top](output/render-top.png) | ![bottom](output/render-bottom.png) |

| Cover on, from above | Cover on, tilted (envelope model, not the maker's STEP) |
|---|---|
| ![cover](output/render-top-cover.png) | ![cover tilted](output/render-cover.png) |

## 1. Result

| Check | Result |
|---|---|
| DRC (`kicad-cli pcb drc --severity-all --schematic-parity --refill-zones`, 10.0.6) | **0 errors, 0 unconnected, 0 parity issues**, 2 warnings: J1 silk reaches past the board edge, as in draft A (`output/drc.txt`) |
| ERC | **0 violations** (`output/erc.rpt`) |
| Probe of the filled board (`output/probe.txt`) | sections 4 to 6; review items in section 12 |
| Mating, re-checked against the merged `main` board file (rev 0.7 with silk labels) | J1 / J1101 24 pins and H1 to H3 / H1101 to H1103: **0.000 mm**; pin 19 is the spare (`HDR_P19` there, unconnected here) |
| Manufacturing verdict | **INCOMPLETE**: no JLC DFM or placement preview, no Gerber viewer, 161 / 156 parts without an LCSC number (the shield frame is one of them) |

DRC rules that are looser than KiCad's defaults, each for a stated reason:

* copper to edge 0.2 mm (JLC routed outline): J1 pins 23 and 24 are 0.21 mm from the edge, and both the pins and the
  edge are fixed by the main board;
* J1 ground pins may have one thermal spoke; U5 / U6 thermal-via pads connect solid;
* clearance 0.127 mm; RF class 0.2 mm, plus a custom rule of 0.4 mm from RF to any pour.

The KiCad review and manufacturing skills expect Konnect MCP tools, which were not available. The checks above use
`kicad-cli` and the project's own scripts.

## 2. Outline fit

**The outline is unchanged: 59.0 x 54.7 mm. The circuit fits only with parts on both sides in Lite-Wide.**

Courtyards add up to about 2000 mm2 on 3245 mm2. On one side that is about 66 % fill, too dense for a left-to-right
RF floorplan. So the parts that only Lite-Wide fits went to the bottom.

| Variant | Placed by machine | of these on the bottom |
|---|---|---|
| Lite | 206 | **0** (single-sided SMT) |
| Lite-Wide | 214 | **69** (two-sided assembly) |

Also on the bottom: C214 (DNP option) and the secondary test points TP701/702/705/706/709/710 and TP801 to TP804.
A larger outline would be needed for single-sided Lite-Wide; I did not size it, and it would change the main board.

Mating, read back from the board file (mm from the daughterboard's top-left corner = main board (29.5, 35.8)):

| Item | Daughterboard | Main board |
|---|---|---|
| J1 pin 1 (bottom side) | (9.90, 25.70) | J1101 pin 1 (39.4, 61.5) |
| J1 pin 2 / pin 23 | (7.36, 25.70) / (9.90, 53.64) | as `lite-header-pinout.md` |
| H1 / H2 / H3 (M2.5) | (3.5, 2.7) / (55.5, 2.7) / (55.5, 44.2) | H1101 / H1102 / H1103 |

* H3: L4 carries only ground pour within 3.2 mm of the hole centre (review N5). The inner-layer `LEG_P0` under it
  has no contact with the standoff.
* Toroid clearance is set by the outline, which stays inside the main board's keep-out (1.2 mm, main report).
* Bottom-side part height of Lite-Wide was checked by the review: about 7.5 mm of vertical gap, worst case. Draft C
  moved the bottom parts but changed none of them.

## 3. Floorplan

1. J2 (U.FL): top left, **outside the can**, 1.6 mm from the frame wall. `LITE_RF` passes under the wall on L3.
2. Under the can: input pad and clamp (a column left of U1), LPF bank between U1 (x = 12.4) and U15 (x = 43.15), the
   3 dB pad option above the mixer, mixer U2 right of U15, sampling capacitors below it.
3. I and Q op-amps (U3, U4) below the can on the right, with identical placement cells.
4. AK5552 at the bottom with mirrored input networks; AD7380 on the bottom side.
5. LO (Y1, Si5351A, dividers, select mux) across the middle, outside the can.
6. 5 V boost (U12, L201) bottom left.

**Boost ground return:** there is no separate ground net or L2 split. L2 stays solid; the boost parts are grouped so
that their loop closes locally, far from the sensitive blocks. Treat boost spurs as a bench item.

## 4. Stackup, RF and planes

JLC **JLC04161H-7628** (select it in the order form), as the main board.

| Layer | Use | Dielectric below |
|---|---|---|
| L1 | RF, signals, ground pour | prepreg 7628, 0.2104 mm, er 4.4 |
| L2 | **solid ground, no tracks** | core 1.065 mm, er 4.6 |
| L3 | ground pour, signals | prepreg 0.2104 mm |
| L4 | signals, ground pour, Lite-Wide parts | |

RF is **0.34 mm** microstrip. The main-board 2-D solver gives 49.99 ohm (48.97 ohm with a pour at 0.4 mm). The JLC
calculator was not run.

| Probe item | Result |
|---|---|
| RF to top pour | 0.400 mm minimum |
| Signal vias within 0.65 mm of RF tracks or pads | **3** (was 0): the `P0` via to `QSD_IN` 0.44 mm, a `3V3_QSD` via to `LPF_OUT` 0.45 mm, an `LPF_S1` via to `LPF6_IN` 0.60 mm |
| Bottom-side pads under RF | **10** (draft C 14): C214, C811, C855, R811, R812, R821 pads under the `LPF_IN` run, with L2 and L3 ground between |
| L3 / L4 copper in the U.FL and mixer keep-out boxes | only the nets that belong there: `LITE_RF` (the stripline), and under the mixer `LO_S0`, `LO_S1`, `P1`, `U2_UNUSED`, all on L3 |
| L2 under RF and LO | solid except via antipads. **More of them than draft C:** the stripline ends (2 mm2), the two bus hops and the two taps on `LPF_IN` (5.7 mm2 under that net), the LO select and divider layer changes |

**Deviation: tracks do pass under RF and LO lines.** No clock, I2C, SPI or I2S net does. What does:

* on L4 under RF (L2 and L3 between): static controls `LPF_S0`, `LPF_S1`, `LPF_OEA_N`, `LPF_OEB_N`; rails
  `3V3_QSD`, `VOPA`; bias `VREF_Q`; op-amp outputs `LEG_P0`, `P2`, `P3` on their way to the Lite-Wide filter; and
  **Lite-Wide filter nodes** (`W2_P*`, `W3_P3`, several RC and op-amp input nodes). These are analog nodes behind two
  planes, but they are signals, not DC. No ADC input node (`W_A*`, `W_B*`) is among them any more;
* next to `Q2` and `LO_S1` on L3 / L4: ground, `LO_I2`, `VBIAS`, `VCC25` and one filter node
  (`Net-(C824-Pad1)`) (list in `output/probe.txt`).

**Under the can wall** (`output/can-check.txt`): `LITE_RF`, `LPF_IN` (its tap to U11 / R305), `LO_S0`, `LO_S1`
and `P0` to `P3` cross on **L3**; nothing but ground is on L1 near the land. `LITE_RF` there is a 0.27 mm stripline
between L2 (1.065 mm above) and L4 (0.21 mm below), about 50 ohm by a closed-form estimate (no field solver, 2.6 mm
long). Ground vias: above it at x = 4.7 and 7.1, below at 4.7, 5.2 and 6.8.

**RF option stubs:** the DNP resistors R303 (pad bypass) and R308 / R309 / R311 (3 dB pad) leave pad stubs of
about 1.5 to 2 mm on four RF nets, the same in both variants. At 54 MHz they are electrically negligible.

**LPF inductors are parallel**, not orthogonal as the spec's layout rules suggest (marked EST there, review N4).
Draft D did not rotate them: the can fixed the bank's height, and the columns moved 1.35 mm left as they were.
Coupling between branches can limit stop-band rejection: measure it.

## 5. LO and I/Q symmetry

Shortest copper path, pad centre to pad centre:

| LO path | mm | vias |
|---|---|---|
| `LO_S0` R909 to U2 / `LO_S1` R908 to U2 (draft C 29.74 / 29.73, 0 vias) | **23.04 / 23.08** | 2 / 2 |
| `LO_Y2` / `LO_Y1`, mux to series R | **1.43 / 1.43** | 0 / 0 |
| `Q1` / `Q2`, flip-flop to mux | **11.96 / 11.78** | 2 / 2 |
| `LO4F` to U8 clock 1 / clock 2 | 11.72 / 17.07 | 0 |

`LO4F` grew by 7 mm on both branches (it now goes over C908, review N1); their difference is unchanged at 5.35 mm,
about 35 ps or 0.7 degrees at a 54 MHz LO, inside the spec's skew budget.

**Deviation: the I/Q baseband is not length matched.** The op-amp cells are identical, the connections between the
blocks are not.

| Leg | mixer to sampling cap | to coupling cap | op-amp to ADC resistor |
|---|---|---|---|
| I+ (`P0`) | 2.8 (was 5.0) | 26.3, 2 vias (24.0) | 13.4 |
| I- (`P3`) | 4.1 (was 3.8) | 11.6, 2 vias (11.1, none) | 13.3 |
| Q+ (`P2`) | 3.6 (was 3.5) | **37.9, 4 vias** (31.0, 2) | 11.0 |
| Q- (`P1`) | 3.0 (was 4.0) | 15.8, 2 vias (10.7, 2) | 19.3 |

By my estimate this does not matter at baseband (under 0.01 degree at 200 kHz, tens of milliohms against kiloohm
level resistors), but pickup is not equal on the legs. Check image rejection on 40 m and 6 m.

## 6. ADC digital lines

| Line | source pin to 33 ohm | 33 ohm to J1 |
|---|---|---|
| BICK / `ADC_CLK` | 3.2 mm | 39.5 mm |
| SDTO / `ADC_D0` | 2.6 mm | 44.7 mm |
| LRCK / `ADC_D1` | 2.5 mm | 35.8 mm |

BICK and SDTO differ by **4.6 mm** in total (spec: within 5 mm; draft B had 1.0 mm). `ADC_CLK`, `ADC_CS` and
`ADC_D0` were re-routed in draft C and have 5, 4 and 6 vias. Draft D did not touch these lines.

`AK_MCLK` is 6.6 mm.

## 7. Shielding

**A standard two-piece can: Wurth WE-SHC seamless, frame 3670473 + cover 3671473**, tin-plated steel, frame
47.3 x 23.3 x 5.3 mm, cover 47.9 x 23.9 x 3.5 mm, inner height 5.0 mm (requirement: 3.0). Masach MS473-10F / -10C
has the same outline. Footprint `rig-iq-lite:WE_SHC_3670473_Frame` (SH1), drawn from the Wurth datasheet of
3670473 (rev 002.000). No hand-bent screen.

![floorplan with frame and cover outlines](output/floorplan.png)

**Why this one**

| Candidate | Result |
|---|---|
| (a) LCSC / JLC library frame + cover | none of this size found (jlcsearch queries: only clips and small items, plus the BMI-S-205 frame C7429170, which is too narrow) |
| (b) Laird BMI-S-210 (44 x 30.5 x 3) | does not fit: 30.5 mm of height cannot be placed above J1's pins and between H1 / H2, and 44 mm does not hold the pad, the bank, both muxes and the mixer side by side |
| (c) Wurth WE-SHC 44 / 50 mm squares, Laird BMI-S-230 (50.8 x 38.1) | do not fit between J1 and the screws |
| **Wurth 3670473 / Masach MS473-10** | **the only catalogue size found that holds the whole RF section in this outline**, with the one compromise below |

The search covered Wurth, Laird, Masach and the LCSC index; Leader Tech, Harwin and TE catalogues were not readable
or not checked.

**Price and supply** (not checked at a distributor; an undated aggregator listing of Mouser prices): frame about
USD 3.4, cover about USD 3.2 at 10 pieces. **No LCSC number.** The frame is in the JLC BOM and CPL as SH1 so that JLC
can machine-place it as a global-sourced or consigned part (it has a pick-up disc; tray packed). Whether JLC accepts
it was not checked. The cover is a loose part.

**Fit** (board-local mm, from the board's top left)

| Item | Value |
|---|---|
| Centre | (29.5, 12.45), midway between H1 and H2 |
| Frame outline / cover outline | x 5.85 to 53.15 / 5.55 to 53.45; y 0.8 to 24.1 / 0.5 to 24.4 |
| J1 | pin pads start 0.15 mm below the datasheet land; the land is cut back to 0.3 mm there |
| H1 / H2 | **frame wall 2.35 mm and cover skirt 2.05 mm from the screw axis: the 2.5 mm keep-out is not met** |
| H3 | not near the can |
| J2 | outside; signal pad 1.6 mm from the wall |
| Under it | all 56 RF parts checked: input pad, D301, LPF bank, U1, U15, U2, C502 to C505, C218 (`output/can-check.txt`) |

**The H1 / H2 compromise.** The cover's lower edge is 1.8 mm above the board (5.3 - 3.5, nominal). A screw head of
4.5 mm diameter and 1.7 mm height or less clears the frame wall by 0.1 mm and passes under the cover edge. That means
a **cheese-head M2.5 (ISO 1207 / DIN 84 class) with no washer at H1 and H2**; check the head height of the actual
screw (ISO 1207 allows 1.8 mm), and check the fit on the first board. A pan head (5 mm) does not fit.

**Land, mask, paste**

| Layer | Drawn | Datasheet |
|---|---|---|
| Copper | continuous ring, 1.5 mm wide, outer 48.5 x 24.5, R2.6; cut back to 2.4 mm radius at H1 / H2 and 0.3 mm at J1 | 1.5 mm, 48.5 x 24.5, R2.6 |
| Mask opening | **1.1 mm** wide: deviation, so that the stitching vias beside it stay tented | read as 1.5 mm |
| Paste | 0.5 mm stripe, broken every 7 mm by 0.8 mm | "0,5 recommended tin paste mask layer": I read this as the stripe width. **Confirm with the maker or the assembler** |

**Ground and crossings** (`pcblite_cancheck.py`)

* 85 ground vias along the land. Largest pitch **2.5 mm at one place**, (9.9, 23.9): J1 pin 1 on one side and the
  `LPF_IN` line on the other leave no room. Everywhere else 2.05 mm or less.
* No signal track or signal pad on L1 within 0.127 mm of the land. Every signal passes the wall on L3.
* 22 via pads reach 0.025 mm into the mask opening; no drill hole does.

**Not covered**

* The baseband op-amps, the ADCs and the LO are outside the can.
* **No second can over the LO is provided.** A 16.5 x 16.5 mm can would cover Y1, U7 and U9 only (not U8 / U10),
  and its land would hit 21 L1 nets and 14 parts as placed now. Adding it needs its own re-placement of the LO.
* The cover has no coax notch and needs none.
* Total height above the main board: 11 mm stack + 1.6 mm board + 5.3 mm can, about 18 mm. Check it against the
  enclosure.

## 8. Manufacturing files

`python3 kicad/tools/fab_export.py lite` writes to `fab/`:

* `rig-iq-lite-{Lite,Lite-Wide}-gerbers.zip`: common copper, mask, silk and drill; paste only on the pads of parts
  that variant fits;
* `*-bom-jlc.csv`, `*-cpl-jlc.csv` per variant, and `missing-lcsc.txt`.

Gerbers, drill and CPL share one origin, the lower left board corner. (The main board's export takes Gerbers from
the page origin and the CPL from the board corner; check the alignment in its placement preview.)

Checked: BOM and CPL references agree (J1 is in the BOM only: through-hole, solder by hand, **bottom side**); no
unfitted part in a CPL; SH1 (shield frame) is in both BOMs, both CPLs and the paste layer; Lite has no bottom paste; outline 59.0 x 54.7 mm. Holes: 350 x 0.2 mm, 343 x 0.25 mm, one
0.33 mm, 24 x 1.0 mm, 3 x 2.7 mm non-plated. The 0.2 mm drills (via 0.45 / 0.2) may cost extra, and there are more of
them than in draft A.

**CPL rotation offsets** (added to the KiCad angle; community JLCKicadTools table, **not verified against JLC**):
SOT-23 -90, SOT-353 180, SOT-363 180, TSSOP / SSOP / SOIC / VSSOP / MSOP / QFN / VQFN 270, tantalum (CP_EIA) 180.
No offset for chip R / C / L, crystals, U.FL, SH1. **Check every polarised part in the placement preview**, and the
bottom-side parts of Lite-Wide in particular.

## 9. Open items

1. Bench gates below, before any order.
2. LCSC numbers: 161 (Lite) / 156 (Lite-Wide) parts have none, SH1 among them. Stock risks are in `SCHEMATIC-REPORT.md` section 10.
3. X1, X2, Y1: no part chosen; footprints assume the usual 3225 pinout.
4. JLC impedance calculator, DFM upload, placement preview, a Gerber viewer pass.
5. The review fixes and drafts C and D have not had a second independent review.
6. Section 14: decisions for the coordinator.
7. Autorouted nets are clean in DRC but untidy: many short segments, corners and detours. Hand cleanup in KiCad is
   worthwhile.

## 10. Bench checks

| Check | Where |
|---|---|
| CBTLV3253 switching overlap at 54 MHz | TP902 / 903 (`LO_S1`, `LO_S0`), TP501 (`QSD_IN`), TP502 to 505, TP601 to 604 |
| BICK 24.576 MHz into the CH32V305 | TP704, TP707, TP708, TP703, ground TP711; 33 ohm R728 to R730 |
| Si5351A at 216 MHz | TP901, TP904 / 905, ground TP906; `LO_DIRECT` high, or move the 0 ohm links R908 / R909 to R910 / R911 |
| Image rejection before and after calibration | I/Q baseband test points |
| LPF branch response and stop band (parallel inductors), cover on and off | `LITE_RF` to TP501 |
| Shield: screw heads at H1 / H2 clear the frame and cover; frame solder joint all round | first assembled board |
| Boost spurs in the baseband spectrum, boost on and off | Lite, `AVDD_A` |
| MCU and I2C spurs through the stack, with and without the screen | ADC output |
| Fit: header mating, standoffs, toroid and underside clearance | assembled stack |
| Ripple at f_LO on U2 pin 16 and on the `VREF_Q` returns (M1, M2) | C501, the island under C502 to C505 |
| Image rejection against frequency on 6 m (M2) | I/Q baseband |
| Supply ripple at U10 and U9 (N1) | C909, C908 |
| Lite-Wide: spurs synchronous with the SPI readout (M3) | AD7380 data, inputs terminated |
| Lite-Wide: LO-related spurs in direct mode and divider mode (section 15, LO lines beside filter nodes) | AD7380 data |

## 11. How it is made

```
python3 kicad/tools/pcblite_gen.py            # placement, hand routes, frozen copper, silk, board, BOM / CPL
sh kicad/tools/pcblite_kicad.sh               # DRC, ERC, renders, assembly drawings, layer images, probe
python3 kicad/tools/pcblite_cancheck.py       # shield rules on the finished board
python3 kicad/tools/pcblite_mech.py           # mechanical rows of the variant BOMs
python3 kicad/tools/fab_export.py lite
```

* Placement and hand routes are tables in `kicad/tools/pcblite_layout.py`. The positions the first draft's auto
  placer chose are frozen in `pcblite_placed.py`; the review fixes are in `MOVES`, the draft C positions in `WIDE_C`.
* **`output/route-cache.json` now holds all copper of the board.** The generator replays it and routes nothing, so a
  regeneration takes seconds and gives the committed board. A part moved in the tables does not drag its copper.
* `pcblite_can.py` holds the can: dimensions, land, paste, stitching vias. `pcblite_3d.py` makes the envelope
  models and the renders with the cover.
* `pcblite_shield.py` (input `output/shield-base.json`, draft C's copper) is the record of how draft D was routed: one
  run from that input, then resumed runs and a few point edits of the frozen copper. **Running it again does not
  reproduce the board.** Draft C's `pcblite_wide.py` no longer runs against this generator and was removed (git
  history has it).
* `pcblite_finish.py` now uses negotiated congestion. The earlier one-victim rip-up queue did not converge on the new
  placement.
* `pcblite_wtable.py` makes the table of section 15, `pcblite_cudiff.py` lists which nets' copper differs between
  two board files.
* Silk is `pcblite_silk.py` (rules and geometry of the main board's `pcb07_tp.py` / `pcb07_refs.py`), assembly
  drawings `pcblite_assembly.py`.
* **After the first manual edit in KiCad, stop running the generator.**

## 12. Review fix log

Numbers from `output/probe.txt` (section "REVIEW"), shortest copper path unless said otherwise.

| ID | Status | What changed | Before -> after |
|---|---|---|---|
| M1 | **fixed** | C501 beside U2 pins 15 / 16 with its own ground via; fed from C303 by a direct 0.35 mm track (2 vias, L4, outside the mixer box); all of `3V3_QSD` 0.35 mm | pin 16 to nearest capacitor 77.1 mm / 5 vias -> 1.4 mm / 0; C303 to C501 11.6 mm; narrowest 0.15 -> 0.35 mm |
| M2 | **fixed; the four returns are paired, not identical** | one 0.9 mm L1 `VREF_Q` island joins the returns of C502 to C505 and C218 (now under them, 2 ground vias). P1 and P2 drop to inner / bottom layers above their capacitors so nothing crosses the island. C217 (10 uF) moved from 30 mm away to 9 mm | 6.4 to 10.6 mm with 2 to 4 vias -> C503 / C504 2.2 mm, C502 / C505 3.8 mm to C218, no vias, all L1 |
| M3 | **fixed in draft C** (section 15) | Lite-Wide section re-placed and re-routed | `W_AN` 128.9 mm / 19 vias -> 7.9 / 0 |
| N1 | **mostly fixed** | C909, C908, C709, C714, C304, C853 at their pins; LO4F, AIN2 and the ADC escapes moved to make room | U10 11.0 -> 1.4; U9 8.3 -> 1.5; U5 pin 3 4.4 -> 1.2; U5 pin 19 6.5 -> 2.3; U7 pin 7 7.0 -> 3.2; U18 9.4 -> 2.1 mm; no vias. The review asked for under 2 mm: C714, C304 and C853 miss it. C713 (4.7 uF) is 10.9 mm from pin 19 (was 9.3) |
| N2 | **fixed except at the U2 pins** | LO_S1 run moved west, P3 moved down and left; both LO selects kept equal | 11.0 mm within 0.4 mm, gap 0.31 -> 2.3 mm within 1 mm, only at the neighbouring U2 pins (gap 0.42 mm) |
| N3 | **improved** (draft C: 12 of 44 digital vias without a ground via within 1.5 mm) | L2 zone clearance 0.25 -> 0.18 mm, so the web between neighbouring vias survives; ground vias beside digital vias where there is room | largest void below U5 6.1 x 2.45 mm -> 2.3 x 2.3 mm (2.7 mm2). **16 digital vias still have no ground via within 1.5 mm** (no room) |
| N4 | **ground vias done, rotation left** | a ground via within 2 mm of every LPF inductor (10 added). Not done: rotating the middle inductor of each branch. It re-does the 50 ohm geometry of all six columns for a coupling that is only estimated | 12 of 18 without a via -> 0. Stop-band stays a bench gate |
| N5 | **fixed** | 3.2 mm copper keep-out on L4 around H3; `LEG_P1` and the autorouted legs moved out | `LEG_P2` 1.8 mm from the centre -> only ground pour inside 3.2 mm |
| N6 | **fixed** | FID4 to FID6 on the bottom, opposite FID1 to FID3 | 0 -> 3 |

Observations (O1 to O12) of the review: O1 is in section 14. O2 to O5, O7, O9 to O12 need no layout change or are
bench / process items. O6 (`VCOM` bypass) is a schematic change, section 14. O8 (stitching) is not worked on
separately. O7 (floating Wide copper in Lite) is
much reduced with draft C (Wide filter and input nets: 378 mm in draft B, 182 mm now), but the `LEG_P*` branches to
the Wide filter grew (section 15).

### Draft D: standard shield can

Before = draft C (d1ef36f), after = draft D. From `output/probe.txt` unless said otherwise.

| Item | Draft C | Draft D |
|---|---|---|
| Screen | partial fence, 46 % of the perimeter, hand-formed screen | standard frame + cover, continuous land |
| M1: C501 to U2 pin 16 / pin 15 | 1.4 mm / n.a., no vias | **1.8 / 2.4 mm**, no vias. Worse: U2's courtyard now limits how close C501 can sit (copper gap about 0.55 mm). The review asked for under 1.5 mm |
| M1: C303 to C501; narrowest `3V3_QSD` | 11.6 mm; 0.35 | 7.9 mm; 0.35 |
| M2: `VREF_Q` returns C503 / C504 and C502 / C505 to C218 | 2.2 and 3.8 mm, no vias | 2.2 and 3.6 mm, no vias, all on the L1 island |
| M3: `W_AP` / `W_AN` / `W_BP` / `W_BN` copper | 8.1 / 7.9 / 3.2 / 7.0 mm | 8.1 / 7.9 / 3.2 / 7.1 mm |
| M3: `W3_P2` U20 to R823; C844 / C845 to U6 | 11.8 mm; 1.5 / 1.4 mm | same |
| M3: digital copper within 0.5 mm of a filter node on L3 / L4 | none | none |
| LO clock copper within 0.5 mm of a filter node | 10.7 mm | 3.7 mm (`LO_I2` 1.7, `SI_CLK1` 1.9) |
| `W2_P3` copper (re-routed) | 16.3 mm | **23.4 mm** |
| N1 pin to capacitor distances | section 12 table | unchanged (C713 10.0 mm) |
| N2: `LO_S1` within 1 mm of `P3`, same layer | 2.3 mm | **4.3 mm** (at the U2 pins and where both enter the mixer area) |
| N4: LPF inductors with a ground via within 2 mm | 18 of 18 | 18 of 18; not rotated |
| N5: L4 copper under the H3 standoff | ground only | ground only |
| Lite bottom-side parts | 0 | 0 |
| DRC / parity / ERC | 0 / 0 / 0, 2 J1 silk warnings | same |

**Costs beside the table:** the I/Q legs to the coupling capacitors are longer and less alike (section 5); the LO
select lines now have two vias each; three signal vias are near RF (section 4); `AIN2P` / `AIN2N`, `LO_I1` and
`LO_I2` and 60-odd other nets have changed copper (`pcblite_cudiff.py`); `Q1`, `Q2`, `LO_Y1` / `LO_Y2`, the Si5351
clock and crystal nets and `AIN1P` / `AIN1N` are unchanged.

## 13. Silk labels and assembly drawings

All texts 0.8 or 1.0 mm high, 0.15 mm stroke, 0 or 90 degrees; off pads, mask openings, bodies, RF and LO lines,
the frame land and other silk; inside the board; and **on the same side of the can wall as their part**. Counts from
`output/silk.txt`:

| Class | On silk | Not on silk |
|---|---|---|
| Test points | **36 / 37** | TP901 (`LO4F`): no room on its side of the wall |
| ICs / connectors / crystals / diodes | 20 / 2 / 3 / 1, all | none |
| Inductors / ferrites | 16 / 23 | L411, L412, L413, L421, L422, L423, L433 (draft C: 4 missing) |
| Resistors | 35 / 104 | listed in `output/silk.txt` |
| Capacitors | 42 / 135 | listed in `output/silk.txt` |

* Short forms on the silk: **`QS` = `QSD_IN` (TP501)**, `S0` / `S1` = `LO_S0` / `LO_S1`, `LP0` to `LP3` = `LEG_P0` to
  `LEG_P3`, `VREFQ` = `VREF_Q`, `AVDD` = `AVDD_A`, `MCLK` / `BICK` / `LRCK` / `SDTO` / `TESTO` = the `AK_` nets.
* Leader lines: FB201, FB202, FB204, L401, L403, L432, TP803, U1, U11, U12, U7, U9, Y1.
* Pin-1 / polarity marks are those of the library footprints.

Every reference is on the assembly drawings: [`output/assembly-top.pdf`](output/assembly-top.pdf) / `.png` and
[`output/assembly-bottom.pdf`](output/assembly-bottom.pdf) / `.png` (bottom seen from below).

![silk labels, close-up](output/render-top-labels.png)

## 14. Open decisions for the coordinator

None of these was done; each needs a decision outside the layout.

0. **Shield can (section 7).** Accept the Wurth 3670473 / 3671473 can with 2.35 mm from H1 / H2 axis to the frame
   wall (keep-out asked: 2.5) and cheese-head screws there. The alternatives are a larger daughterboard outline
   (which changes the main board) or a custom-stamped frame. Also: confirm that JLC can source and place the frame,
   and the reading of the datasheet's paste note.

1. **J1 at the board edge (review O1).** Pins 23 / 24 are 0.21 mm from the edge and the header body overhangs it;
   this is the source of the two DRC warnings. Options: (a) leave it, and let JLC DFM judge; (b) move the lower edge
   0.5 mm down (59.0 x 55.2 mm), which needs the main board's keep-out (main y 90.5 to 91.0) confirmed.
2. **Lite-Wide (M3): the layout defect is closed in draft C** (section 15). Still to decide before a Lite-Wide build:
   an independent review of draft C, and whether the costs listed in section 15 are acceptable. Ordering Lite only is
   unaffected either way: Lite stays single-sided.
3. **`VCOM` bypass (review O6).** Add 100 nF at the U3 / U4 non-inverting inputs: schematic change.
4. **Local bypass per sampling capacitor (alternative in review M2)** and a second 100 nF at U2 pin 15 (review M1):
   schematic additions. Not needed if the bench ripple check passes.
5. **R902 only in direct-mode builds (review O5):** a BOM variant change.
6. **Orthogonal LPF inductors (N4):** wants more board area. Decide after the stop-band measurement.

## 15. Draft C: the Lite-Wide section re-placed (M3)

All op-amp stages, their R / C, the AD7380 input network and TP801 to TP804 were re-placed as one chain above U6
(stage 1 U17 / U19, then stage 2 U18 / U20, then 33 ohm and capacitors at the ADC pins). The outline, the Lite
parts and U6 are where they were; C844 moved 0.3 mm. The placement was found by simulated annealing against draft B's
vias and clock lines, then routed with the rest of the board held.

| Goal | Result |
|---|---|
| `W_AN`, `W_BN`, `W_AP`, `W_BP` under 15 mm and at most 3 vias | **met**: longest pad-to-pad 10.8 / 6.9 / 11.4 / 4.0 mm, vias 0 / 2 / 2 / 0 |
| `W3_P2`, U20 to R823 under 15 mm | **met**: 11.8 mm, 2 vias (draft B 21.2) |
| No test-point stub over 5 mm | **met**: 1.8 to 2.5 mm |
| No SPI / I2S / clock net of the ADCs on L3 / L4 within 0.5 mm of a `W*` node | **met** on every filter node for `ADC_*`, `AD_SDO*`, `AK_BICK` / `LRCK` / `SDTO` / `MCLK` / `TESTO`, I2C, `XO24_OUT` and `OVF`. **Not for the LO clock inputs**, below |
| Solid L3 ground under the AD7380 input network | **met**: no signal track in x 25.0 to 34.4, y 41.0 to 48.0; 89 % filled (rest is via antipads; draft B 23 %) |
| C844 and C845 at their pins, own ground via | **met**: 1.5 and 1.4 mm, no vias in the signal path, one ground via each |
| Lite single-sided | **met**: 0 bottom parts in the Lite CPL |
| DRC / ERC | **0 errors, 0 unconnected, 0 parity**, the 2 J1 silk warnings; ERC 0 |

Op-amp supply pins, which draft B had left as far as 119 mm from their capacitors (`VOPA`): the 100 nF is now 2.0 to
2.4 mm from U17 to U20 pin 8, the 1 uF 4.1 to 4.7 mm, no vias.

**What it cost, and what is not clean**

* **LO clock lines pass near filter nodes.** `LO_I1`, `LO_I2` and `SI_CLK1` were not touched (Lite LO copper), and
  the filter now sits over parts of them. Within 0.5 mm on L3 / L4: `LO_I1` by `W2_P2` 1.8, `Net-(C801-Pad1)` 2.0,
  `Net-(C821-Pad1)` 2.4 mm; `LO_I2` by `W2_P0` 3.3, `W2_P1` 1.3, `Net-(U17A-+)` 0.6, `Net-(C801-Pad1)` 0.1 mm;
  `SI_CLK1` by `Net-(C831-Pad1)` 2.3 mm (about 14 mm in all; draft B about 27 mm). `LO_I1` is driven at 4f even in
  divider mode (review O5). None of this reaches an ADC input node.
* `W2_P1` and `W2_P3` (stage 1 outputs, op-amp driven) are 19.5 and 19.1 mm from end to end. The 15 mm goal was not
  set for them. `W3_P2` is 15.5 mm to its far end, the feedback capacitor.
* **14 bottom pads now lie under the `LPF_IN` run** (section 4).
* **The `LEG_P0` to `LEG_P3` branches to the Wide filter are longer**: total copper per net 23.5 / 39.1 / 32.7 / 30.5
  -> 48.6 / 69.9 / 47.9 / 45.4 mm. In Lite these are open stubs on the op-amp outputs (a few pF, EST). The path
  op-amp to AK5552 resistor is unchanged.
* **Other Lite nets were re-routed to make room**: 34 nets differ from draft B, among them supplies, I2C, the AK5552
  straps, `ADC_CLK` / `ADC_CS` / `ADC_D0`, `VBIAS`, `VCOM` and one op-amp feedback node (`Net-(C612-Pad1)`).
* **Unchanged copper, checked segment by segment and via by via** (`pcblite_cudiff.py`): all RF, LO, quadrature and
  select nets, `P0` to `P3`, `VREF_Q`, `3V3_QSD`, the Si5351 and crystal nets, the AK5552 inputs. M1 and M2 probe
  numbers are identical to draft B (U2 pin 16 to C501 1.4 mm; `VREF_Q` returns 2.2 / 3.8 mm, no vias). Ground
  stitching vias were redone below y = 23.9 mm only.
* The routing was finished by script with several targeted repairs; it is DRC clean but not tidy.

**Every Lite-Wide node, draft B (before) and draft C (after)**

| net | copper mm / vias, before | after | longest pad-to-pad mm / vias, before | after | digital within 0.5 mm on L3 / L4, before | after |
|---|---|---|---|---|---|---|
| `W_AN` | 128.9 / 19 | 7.9 / 0 | 131.5 / 19 | 10.8 / 0 | AK_MCLK 2.4, I2C_SCL 11.3, I2C_SDA 3.7 | none |
| `W_AP` | 15.8 / 2 | 8.1 / 2 | 15.7 / 2 | 11.4 / 2 | none | none |
| `W_BN` | 16.4 / 3 | 7.0 / 2 | 14.8 / 2 | 6.9 / 2 | none | none |
| `W_BP` | 10.9 / 3 | 3.2 / 0 | 9.8 / 3 | 4.0 / 0 | none | none |
| `W2_P0` | 18.3 / 0 | 4.8 / 0 | 22.6 / 0 | 6.6 / 0 | none | none |
| `W2_P1` | 18.9 / 3 | 15.5 / 0 | 19.5 / 2 | 19.5 / 0 | I2C_SCL 1.9, I2C_SDA 5.6 | none |
| `W2_P2` | 11.7 / 4 | 6.3 / 0 | 16.5 / 4 | 10.9 / 0 | I2C_SCL 2.1 | none |
| `W2_P3` | 15.7 / 0 | 16.3 / 2 | 20.4 / 0 | 19.1 / 2 | none | none |
| `W3_P0` | 18.6 / 5 | 9.5 / 0 | 23.1 / 5 | 13.5 / 0 | AK_MCLK 0.5, I2C_SDA 4.8 | none |
| `W3_P1` | 27.5 / 5 | 11.7 / 2 | 24.0 / 5 | 14.3 / 2 | I2C_SCL 1.4, I2C_SDA 2.4 | none |
| `W3_P2` | 21.9 / 2 | 11.1 / 2 | 23.9 / 2 | 15.5 / 2 | I2C_SCL 3.0, I2C_SDA 4.6 | none |
| `W3_P3` | 26.9 / 2 | 10.8 / 2 | 28.3 / 2 | 14.9 / 2 | I2C_SCL 1.5, I2C_SDA 2.0 | none |
| `Net-(C801-Pad1)` | 2.3 / 0 | 2.9 / 2 | 2.7 / 0 | 3.5 / 2 | none | none |
| `Net-(C804-Pad1)` | 21.6 / 3 | 10.6 / 2 | 23.5 / 3 | 12.4 / 2 | none | none |
| `Net-(C811-Pad1)` | 2.6 / 0 | 1.7 / 0 | 3.6 / 0 | 2.9 / 0 | none | none |
| `Net-(C814-Pad1)` | 5.3 / 0 | 7.0 / 2 | 6.9 / 0 | 8.8 / 2 | none | none |
| `Net-(C821-Pad1)` | 2.4 / 0 | 2.9 / 0 | 3.9 / 0 | 4.1 / 0 | I2C_SDA 1.7 | none |
| `Net-(C824-Pad1)` | 3.6 / 0 | 6.3 / 2 | 5.1 / 0 | 6.2 / 2 | I2C_SCL 1.0, I2C_SDA 4.3 | none |
| `Net-(C831-Pad1)` | 5.8 / 2 | 4.7 / 2 | 7.7 / 2 | 6.4 / 2 | I2C_SCL 0.6 | none |
| `Net-(C834-Pad1)` | 2.8 / 0 | 6.8 / 0 | 4.1 / 0 | 8.9 / 0 | none | none |
| `Net-(U17A-+)` | 15.0 / 2 | 2.8 / 0 | 17.2 / 2 | 4.7 / 0 | none | none |
| `Net-(U17B-+)` | 12.3 / 0 | 3.5 / 0 | 14.0 / 0 | 5.4 / 0 | none | none |
| `Net-(U18A-+)` | 10.6 / 0 | 2.4 / 0 | 9.2 / 0 | 4.4 / 0 | none | none |
| `Net-(U18B-+)` | 30.6 / 2 | 3.8 / 0 | 33.6 / 2 | 4.9 / 0 | none | none |
| `Net-(U19A-+)` | 8.1 / 0 | 2.7 / 0 | 9.4 / 0 | 4.7 / 0 | I2C_SDA 2.9 | none |
| `Net-(U19B-+)` | 14.3 / 2 | 1.9 / 0 | 17.1 / 2 | 3.7 / 0 | I2C_SDA 7.5 | none |
| `Net-(U20A-+)` | 7.4 / 0 | 6.0 / 2 | 9.2 / 0 | 7.7 / 2 | none | none |
| `Net-(U20B-+)` | 12.6 / 0 | 3.5 / 0 | 14.6 / 0 | 5.5 / 0 | I2C_SCL 2.2 | none |

## 16. Mechanical BOM

Rows with `SpecRef = MECHANICAL` in `output/bom-lite.csv` and `output/bom-lite-wide.csv`, the same for both variants.

| Ref | Qty | Part | MPN / spec | LCSC | Who fits it |
|---|---|---|---|---|---|
| SH1 | 1 | Shield frame 47.3 x 23.3 x 5.3 mm | Wurth 3670473 (alt. Masach MS473-10F) | none | **JLC machine placed** (global sourcing or consigned) |
| MECH1 | 1 | Shield cover 47.9 x 23.9 x 3.5 mm | Wurth 3671473 (alt. MS473-10C) | none | loose in the box |
| MECH2 | 1 | U.FL to U.FL jumper, 1.13 mm micro-coax, 50 ohm, 50 mm (100 mm works too) | generic | none | loose |
| MECH3 | 3 | Standoff M2.5 x 11 mm, female-female, 5 mm across flats or less | generic | none | loose |
| MECH4 | 2 | Screw M2.5 x 5, cheese head, head 4.5 mm dia x 1.7 mm high or less (H1, H2 top); nylon preferred | ISO 1207 / DIN 84 class | none | loose |
| MECH5 | 4 | Screw M2.5 x 5, head up to 5 mm (H3 top, and 3 from under the main board) | generic | none | loose |
| MECH6 | 1 | Nylon washer M2.5, 5 mm OD x 0.5 mm (under the screw head at H3) | generic | none | loose |

* **Standoff length:** 8.5 mm socket J1101 (HCTL PM254-2-12-Z-8.5) plus the 2.5 mm insulator of a standard 2.54 mm
  header = 11 mm, as in `docs/spec/lite-header-pinout.md`. J1 itself (BOM, hand soldered, bottom side) needs standard
  6 mm mating pins. Check the real header's insulator height.
* **Coax:** main J1002 is at main-board (22.25, 53.25), outside the daughterboard outline; J2 is at (31.7, 45.3).
  About 12 mm apart in plan and 13 mm in height, so 50 mm leaves slack.
