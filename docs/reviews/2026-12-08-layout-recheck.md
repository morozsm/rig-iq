# rig-iq rev 0.7 main board: independent re-check after fix round 1

Reviewer: second independent pass. Date of the files checked: 2026-12-08 (`rig-iq-rev07.kicad_pcb`, KiCad 10.0.6, fills present).
Scope: layout only. No design file was changed, no git.

## 0. Verdict

**No BLOCKER. The board is ready to order as a prototype once one MAJOR item (N1, debug nets and rails under three SMA launches) is fixed or knowingly accepted, and the three process gates in section 6 are done by Sergey.**

| Review finding | Status |
|---|---|
| M1 digital under RF | **PARTIAL** (L1 RF lines and the L4 hop are clean; the same defect remains at three SMA launches, see N1) |
| M2 open stubs | **FIXED** |
| M3 pour beside the VU coupler | **FIXED** |
| M4 fab assumptions | **PARTIAL** (impedance plausible, Gerbers complete and clean; JLC calculator, DFM and placement preview still open, as the author says) |
| L16 LNA on every variant | **FIXED** |

New: 0 BLOCKER, 2 MAJOR (N1 launches, N2 HF line heating at 54 MHz), 7 MINOR.

## 1. Method

* Parsed the `.kicad_pcb` with my own s-expression reader (stdlib) and shapely. Counts agree with the report: 279 footprints, 2943 segments, 1565 vias. Filled zone polygons written by KiCad were used for all pour, L2 and L3 questions (pad angle in this file format is absolute; I fixed my own first-pass double rotation before relying on any pad number).
* Variants: refs fitted per variant taken from `output/bom-<variant>.csv` (all 12), not from the report.
* Gerbers read back with `gerbonara` (layer stack recognised: 4 Cu, 2 mask, 2 paste, 2 silk, outline, 2 drill files), plus the supplied PNGs.
* Field solving: my own numpy 2-D finite-difference solver (cell-centred permittivity, thick conductors, 30 um mask on laminate, 15 um over copper, er 3.8, stack from the board file). It is independent of `sim/vu/t6_coplanar.py`.
* My own copper clearance check (all four layers, tracks, vias and pads of different nets, zones excluded): **0 pairs under 0.127 mm**. I could not re-run KiCad DRC (no `kicad-cli` in this sandbox); `output/drc.txt` (0 errors, 7 silk warnings) is taken as the author's.

## 2. First-review major findings

### M1. Digital under RF: PARTIAL

What I measured:

| Check | Result |
|---|---|
| RF copper on L4 | 2 segments only (BYP_LINE hop 4.83 mm, w 0.34, between vias at (31.35, 54.4) and (27.0, 55.55)). All other RF (118 segments) is on L1 over L2 |
| Foreign tracks within 1.2 mm of the hop (any layer) | only `SW_CTL` (DC), 0.67 mm on L4. ADC_CLK_S3 is gone |
| L3 under the hop strip (w + 1.2 mm) | 66.7 % GND; the rest are the antipads of the two transition vias. L2 the same. One transition via has a GND via 0.85 mm away, the other **1.72 mm** (minor, N6) |
| Digital nets nearest to any RF copper (tracks, pads, vias, all layers) | ADC_CLK 2.6, ADC_D0/D1 2.6, I2C_SCL 2.1, USB 2.1+, SWD 5.1, OSC_IN/OUT 5.5, CFG_RX 1.7, CAL_EN 0.75 (L3, DC). **Except** MCO, UART_RX, NRST, PD2_SPARE: 0.0 mm (see N1) |
| Non-GND vias near RF copper | none within 0.65 mm of an RF *track* (author's claim holds for tracks). Near RF *pads*: 3V3D vias 0.22 mm edge to edge from the T302 pad 2 and R601 pad 1 (FWD_HF net), 0.44 to 0.48 mm from three SMA launches, NRST via 0.48 mm from the J401 pad. The probe does not count pads |
| L4 DC / static "gates" under L1 RF | I confirm the six gates. Directly under RF copper: 3V3D 8.0 mm in total (22 mm within +-0.3 mm of an edge), 19 other nets 0.3 to 1.2 mm each (single crossings, the shallowest about 17 degrees: LED_SPARE 1.16 mm). **Nothing runs parallel under an RF line.** Nets are supply, LED, relay coil, control, comparator and detector DC / ADC inputs; no clock, data, I2C, USB, SWD or crystal (outside the N1 nets). L2 and L3 lie between the crossing and the line |
| L2 under L1 RF (strip w + 0.6 mm) | solid. Voids only: SMA centre-pad cut-outs (1.58 mm2 each), T301/T302 pads (FWD_HF 1.55 mm2, TAP_HF 2.0 mm2, RADIO_HF 4.3 mm2, ANT_HF 1.5 mm2), R401 pads (1.4 mm2), hop antipads (1.1 mm2). L2 is one polygon of 9296 mm2 |

Judgement of the gates: acceptable. Orthogonal DC crossings 1.3 mm below the line with a continuous 15 um ground plane between are electrically negligible (a few fF), and the plan-view rule of 0.65 mm for everything else holds. The author's deviation from the brief ("keep-outs under every RF route") is justified by the closed-area topology, and the one undeclared item (two 3V3D tracks under the 0.2 mm FWD_HF branch at (13.6, 30.1), (14.1, 35.6)) is declared in the report and harmless.

Why PARTIAL: "No clock, data, I2C, USB, SWD or crystal net crosses RF" is **not true at the SMA launches** (N1). The author's probe looks at RF tracks and not at connector launch pads, so it missed them.

### M2. Open stubs: FIXED

Fitted selectors per variant (from the BOM files): HF and HF-Lite/Wide: R307. VU, VU-Lite/Wide: R309. D4 (all three): R307 + R309. D1 (all three): R306 + R308. R306/R308 are DNP in every other variant; R306/R307 share pad 1 at (75.0, 10.0), R308/R309 share pad 1 at (89.5, 94.0).

My own graph analysis (copper graph per RF net, terminals = pads of fitted refs, dead copper = everything off the shortest paths between terminals), all 12 variants:

* ANT_HF, RADIO_HF, RADIO_VU, ANT_VU, TAP_HF, TAP_VU, link, J301 / J402 branches: **no dead copper attached to a live path**. The unused branch is a separate, unconnected copper island (LINK_HF 85.4 mm in HF, VU, D4; the J301 branch 19.4 mm and the J402 branch 4.9 mm in D1), separated from the live line by the DNP selector gap (about 1.5 mm). That is a floating strip, not a stub; a series capacitance of the order of 0.1 to 0.2 pF in front of it is negligible at 54 MHz and below 1 percent of a reflection at 450 MHz.
* Largest real stubs: RF3_IN 0.75 mm to the unfitted R501/R502 pad (HF and VU variants, the author says 1.01 mm), LNA_IN/OUT 0.88 mm to the fitted shunt parts. FWD_VU shows 1.31 mm in my graph only because the bridge-cap pads C404/C406 sit on the coupler polygon, which is a footprint graphic and not a track. Not a stub.
* Physical check of the D4 case that was the original defect (88 mm link on the 100 W line): link is now floating in D4, in HF and in VU. Fixed.

Caveat (BOM, not layout): R306 to R309 are "TBD" (no part, no LCSC number), see N5.

### M3. Pour beside the coupler: FIXED

Measured on the filled F.Cu zone, vias, pads and tracks:

| Item | Result |
|---|---|
| Coupler geometry (footprint `TL401`, custom pads) | main line y = 94.000, secondary y = 93.313, **w 0.337 mm, gap 0.350 mm, x 42.0 to 83.2 = 41.2 mm**: unchanged |
| Bridge-cap pads | 0.5 x 0.337 mm at x 42.0 to 42.5 (C402) and 82.7 to 83.2 (C405), flush with the ends; 0.1 / 0.3 pF sites at 42.68 / 43.36 and 82.02 / 81.34. Gerber agrees |
| Pour to secondary (upper side) | **1.050 mm** (1.092 mm to the nearest fence via) |
| Pour to main line (lower side) | **1.053 mm** |
| RADIO_VU, COUPON, RADIO_VU_J | 1.050, 1.050, 1.068 mm |
| ANT_VU | 0.905 mm, at the J401 launch vias only |
| HF through line (ANT_HF, RADIO_HF, LINK_HF) | 1.000 / 1.001 mm to pour, 1.0 to 1.1 mm to the nearest via |
| Every other RF track | 0.400 mm to pour (min); at IC pins the pad pitch gives 0.225 mm to the neighbouring GND pad, which is the part, not a pour rule |
| L2 under the coupler strip | solid, no void |

### M4. Fab assumptions: PARTIAL

Impedance, my solver against the author's (w 0.34 over L2, h 0.2104, er 4.4, mask on):

| Case | Mine | Author (drawn / JLC etch profile) |
|---|---|---|
| Single 0.34 mm | 50.95 (no mask 52.65) | 49.99 / 50.66 |
| with the JLC trapezoid (top 0.7 mil narrower) | 51.32 | 50.66 |
| with 1.05 mm coplanar ground | 50.90 | 49.95 / 50.61 |
| with 0.4 mm coplanar ground | 50.00 | 48.97 / 49.65 |
| Coupled pair 0.337 / gap 0.35, Ze / Zo | 54.63 / 45.41 | 54.93 / 45.03 |
| sqrt(Ze Zo), k | **49.80, 0.092** (trapezoid: 50.18, 0.090) | 49.75, 0.0985 |
| USB pair w 0.21 / gap 0.15, Zdiff | 93.7 | 89.7 / 92.5 |

The table is plausible: everything agrees within about 1 ohm (2 %) and the pour 1.05 mm has no effect on Z0. My k is 6 percent lower than the author's (about 0.5 dB at the null); the bridge-cap trim on the bench absorbs that. Closed form agrees (Hammerstad with thickness about 52 ohm, minus about 1.5 ohm for mask).

The USB pair is coupled for about 3 mm only; the rest is uncoupled (about 120 to 135 ohm differential) and the pair is split 1.9 mm centre to centre over the USBLC6 (D102, 4.3 mm). At about 14 to 17 mm total this will enumerate; it is not a 90 ohm pair and the report says so honestly.

Gerber set: 16 files present (4 Cu, F/B mask, F/B paste (B empty), F/B silk (B nearly empty), outline, PTH/NPTH drills and maps, job file). Read back, no defect found:

* Coupler: paste apertures only at C402 and C405 (0.5 x 0.337 mm), mask openings at all six bridge sites (0.5 x 0.337 mm, 0.18 mm webs), no opening anywhere else over the coupler. The first review's DNP paste finding is fixed.
* L2 gerber: solid with the SMA cut-outs, toroid and header antipads. L3: GND plane with the two 3V3D areas (MCU side 15-27 x 72-82 mm; logic side 54-88 x 36-89 mm; neither under the HF or VU strip, and L2 sits between them and every L1 line). Paste image: PE42540 windowpane, no paste on non-fitted sites.
* The author's own DFM flags stand: 5 mask webs under 0.10 mm (U.FL J1002, R804 and R1011 on the SMA launches; JLC will merge the openings, bridging risk on the U.FL pads), 19 holes of 0.2 mm, copper gaps under 0.127 mm (13 on L1, notches in the same net).
* CPL: I recomputed position (y flip about the aux origin), angle and rotation correction for all rows of 8 variants (HF, VU, D4, D1, D4-Lite, D1-Wide, HF-Lite, VU-Wide): **0 differences**, and no DNP part in a CPL, no fitted SMT part missing. This only proves self-consistency; JLC's library orientation remains unverified (N6).

Still open (process gates, not layout): JLC impedance calculator, impedance-controlled order, DFM upload and placement preview (section 6).

## 3. Other items the task asked about

### L16: LNA and bypass fitted on all variants: FIXED
All LNA-block refs (C901 to C906, L901/L902, Q901/Q902, R902 to R907, U901/U902/U903) are in the BOM of all 12 variants; the SDR chain 10xx parts are in all, except J1002 (U.FL), which is Lite/Wide only, as intended.

### USB pair: FIXED (as reported)
Geometry: w 0.21, DP/DM 0.5 mm pitch at the connector (gap 0.29), 0.15 mm gap near the MCU only; 1.69 mm gap across D102. Lengths from the graph, pad centre to MCU pad via the 0 ohm: DP 14.98 (A6) / 13.98 (B6); DM 17.11 (A7) / 13.72 (B7). Mismatch **2.13 mm (A side) and 0.26 mm (B side)**, which is the author's 2.14 / 0.25. About 14 ps at worst against a 25 ps class limit; acceptable.

### Crystal and decoupling: FIXED
OSC_OUT 5.78 mm on L1, no vias; OSC_IN 8.5 mm of copper including both branches (crystal and C201), no vias. Nearest 100 nF to each supply pin: pins 19, 32, 48: 1.6 mm (pad centres); pin 64: 1.96; pin 1: 2.7. C206 is now 1.59 mm from pin 48. Each cap GND pad has a GND via within 0.68 to 0.80 mm.

### PTT routing: FIXED
PTT_IN is at least 3.61 mm from LINK_HF and 9.2 mm from ANT_HF; PTT_RAW at least 4.36 mm from LINK_HF (author: 3.6 / 4.4). PTT_RAW does run 0.66 to 0.76 mm from TAP_HF, RXOUT_RAW and ISO50_4 on L1, but only for 0.1 to 0.2 mm of length each: fine.

### PE42540 ground tracks: FIXED
0.3 mm on all GND pads (0.2 mm on the five corner dummy pads), as claimed.

### OUT_HF: as reported
61.1 mm (22 mm of segments on L1, 9 on L4); buffer not moved. Bench item.

### HF line heating (15 to 18 K at 1.8 MHz, 41 to 49 K at 54 MHz SWR 3): see N2
I ran `t7_hf_line_heat.py` and cross-checked by hand. The 1.8 MHz figure is fine. The 54 MHz figure is the favourable end of what I get, and it exceeds the report's own 20 K criterion by a factor of 2. Details in N2.

### New problems from the rework
* **J1101 and the Lite daughterboard: consistent.** Pin 1 (39.4, 61.5), pin 2 (-2.54, 0), pin 3 (0, +2.54), pin 23 (39.4, 89.44), H1101 / H1102 / H1103 at (33.0, 38.5) / (85.0, 38.5) / (85.0, 80.0) all equal the offsets in `docs/spec/lite-header-pinout.md` (H -6.4,-23.0 / 45.6,-23.0 / 45.6,18.5; outline -9.9..49.1, -25.7..29.0 = x 29.5 to 88.5, y 35.8 to 90.5). Inside the outline there is no tall part: only J1101, the three M2.5 holes, C1101 (0805), U601 (SOIC-8), U801, R401. T302 courtyard ends at y = 34.6 (1.2 mm to the outline), as before. Watch: the J1101 pads are 1.08 mm from the TAP_VU line (a live VHF/UHF tap that feeds the SDR chain) and ADC_CLK / ADC_D0 / ADC_D1 pads are 2.6 mm from RF; bench item 8 already covers the spurs. J1101 is not in the CPL (hand-soldered) although it is in the BOM with LCSC C2897413: say so on the order.
* **Fiducials:** three, all F.Cu, 1 mm with a 2 mm mask opening and the pour 1.1 mm away. FID1 3.0 mm and FID2 3.5 mm from the edge, **FID3 (30, 98) is 2.0 mm from the edge** (N4).
* **Silkscreen:** the 7 DRC warnings are as listed (J101 silk at the edge, J801/J1001 silk over R804/R1011 pads, U701/R705). Harmless; the Gerber silk is subtracted from the mask.

## 4. New issues

### N1 (MAJOR). Debug nets and supply rails run under three SMA launches, where L2 is cut out
The SMA launches cut L2 under the centre pad (by design). The reference below the void is then L3, which should be solid ground (it is 100 % GND under J301, J302, J402, J403, J404). It is not under three others, and foreign tracks sit there:

| Launch | Foreign copper within 1 mm of the centre pad, L3 / L4 | L3 GND under the pad |
|---|---|---|
| **J401 ANT_VU (100 W VHF/UHF antenna)** | **NRST (L4, 7.9 mm), UART_RX (L3, 4.6 mm), MCO (L3, 3.8 mm; MCO is the MCU clock output), PD2_SPARE (L3, 3.4 mm)**; NRST via 0.48 mm from the pad | 67 % |
| J801 RX ANT | 3V3D L3 7.9 mm, L4 6.5 mm | 69 % |
| J1001 SDR out | 3V3A (L3), +5V_RF (L3), 3V3D (L4) | 67 % |

Causes: the four J401 nets are test-point nets (TP204 to TP207 at y = 97) that the router led around the MCU, over 60 to 98 mm, through the corner at the J401 launch. Consequences: (a) the first review's M1 defect is still present at the launch of the highest-power port: a clock, a UART input and the reset line run 1.3 mm below a pad that sees up to 140 V peak at 144 / 430 MHz, and nothing shields them (L2 is void there); my estimate is a few mA of RF injected at the 100 W level, a fraction of a volt on a UART or reset input in TX; (b) launch return loss at 450 MHz, which the first review said the coupon would measure, is now different for 3 of 8 launches, so the coupon no longer represents them; (c) the author's statement that none of these nets cross RF is wrong.
Fix: keep-out on L3 and L4 under every launch (pad area plus 1.5 mm, no tracks, no vias) and re-route NRST, MCO, UART_RX and PD2_SPARE (move the test points next to the MCU or give them a route along the south edge, 98 mm detour is the problem). If the router is touchy, delete the tracks of those nets and route by hand in KiCad. Then re-run the probe with pads included.

### N2 (MAJOR, decision needed). HF through line heating at 54 MHz
Report: 8.7 W/m, 15 to 18 K at 1.8 MHz, "under the 20 K limit, so the line keeps its 50 ohm width", and 41 to 49 K at 54 MHz SWR 3. The 54 MHz case is twice the report's own limit; the conclusion "keeps its width" is drawn from the 1.8 MHz case only.
My cross-check: loss at 54 MHz R' = Rs/w with Rs = 1.9 mOhm/sq (skin depth 9 um) gives 5.6 ohm/m, 7.8 ohm/m with edge crowding (author 5.3 ohm/m, from the sqrt(f) scaling of a 450 MHz figure); at 2.12 A that is 24 to 35 W/m. IPC-2221 (no plane credit) at 2.12 A DC gives 44 K; the author's own table shows 98 K "bare" for 54 MHz and 49 K after an assumed factor of 0.5 for the plane. The 2-D conduction model gives 1.72 K per W/m; my crude spreading estimate is up to 2.9. My range is **40 to 70 K at SWR 3, full duty, 6 m**, with 18 K matched (it scales with I-squared: SWR 2 is about 32 K). 45 K above ambient is not acceptable as a design target (hot spot about 70 degrees C at 25 degrees C ambient, 85 to 95 degrees C inside a closed box), but it is acceptable for a prototype with a known derating and a bench gate, because it needs 100 W continuous key-down at SWR 3 on 6 m.
Note that a second ounce of copper does not help at 54 MHz (skin depth 9 um, the loss is set by the width), and thermal vias beside the line do not help (the path to L2 through the 0.21 mm prepreg dominates).
Mitigations, in order of cost:
1. Firmware / hardware: the TX-trip comparator (CMP_HF_N) or a firmware foldback to limit 6 m to SWR 2 at full duty (about 32 K) or SWR 3 at 50 % duty (about 25 K).
2. Bench gate on the first board: 100 W CW at 54 MHz into a 3:1 mismatch, thermocouple or IR on the line near the toroids, 3 minutes. Accept at or under 40 K.
3. Next spin, HF-only and D4 builds (the HF strip carries at most 54 MHz there): widen the straight sections to 0.6 mm (R' falls 1.8 times, about 25 K at SWR 3; Z0 about 38 ohm, mismatch over 125 mm about 15 degrees electrical at 54 MHz, return loss about 23 dB). D1 sends 144 / 430 MHz through the same line and has to stay at 50 ohm; for D1 the only remedy is the derating of item 1.
4. R306 to R309 (1206 0 ohm): the same 2.1 A at 54 MHz; take 5 A class parts (N5).

### N3 (MINOR). The probe misses pads
`output/probe.txt` counts RF tracks and vias only. Add RF pads (SMA launches, toroid pins, FWD_HF detector pads) to "foreign tracks / signal vias within 0.65 mm": 3V3D vias at 0.22 mm edge to edge from T302.2 and R601.1, and at 0.44 to 0.48 mm from J801 / J1001 launches. Electrically harmless for DC rails; it is the reason N1 was not caught.

### N4 (MINOR). FID3 is 2.0 mm from the board edge
JLC wants fiducials at least 3 mm inside the edge (and the SMA edges need rails). Move FID3 to y = 96.5 or less.

### N5 (MINOR, order paperwork). Parts without LCSC numbers
Every BOM has "TBD" lines (9 to 12 per variant): selectors R306 to R309 (1206 0 ohm, at least 3 A, one or two per board carrying 100 W), C803 / C1003 (100 nF C0G 0603), PE4239 x3, 1 uH choke, crystal, relay, bridge caps. For the selector a normal 1 A 1206 jumper is not enough: 2.12 A rms at SWR 3 plus skin effect; pick a 5 A class 0 ohm part before ordering assembly or hand-fit it. The two footprints on the shared pad 1 overlap in the CAD; harmless because only one is ever fitted, but a JLC DFM warning is likely.

### N6 (MINOR). CPL orientation list for the JLC placement preview
No correction rule and not verified against JLC: D_SOD-323 x 14 (BAT15 clamps, 1N4148, BAT54), D_SOD-523 x 3 (SMS7630: anode mark), LED_0603 x 3, D_SMF, crystal Y201, U801 (custom LGA, CPL 180), U903 (custom Micro-X), J101 (CPL 270, rev 0.6 preview supports it), SW201. With a rule but still unverified: SOT-23 / -5 / -6 (-90), SOT-353, SOT-363 (180), LQFP U201 (270), SOIC, SSOP, relay. The bypass hop transition via near the LNA output has no GND via within 1.7 mm (add one within 0.5 mm; same for the other, 0.85 mm).

### N7 (MINOR). Silk text names a variant
The F.Silk line "D1: R306+R308" is correct for D1 only. Suggest the full list (HF R307, VU R309, D4 R307+R309, D1 R306+R308) or move it to the fab notes. The silkscreen also carries a call sign; confirm that is wanted.

## 5. First-review minors, status

| # | Item | Status |
|---|---|---|
| 1 | paste on DNP bridge pads | FIXED (verified in the Gerber) |
| 2 | SMA cut-out equals pad | open as the author says; coupon to decide. See N1, the launch state differs between connectors |
| 3 | coupon environment | FIXED (1.050 mm pour, same as the line) |
| 4 | USB pair | FIXED / honest, see section 3 |
| 5 | HF heating | PARTIAL, N2 |
| 6 | relay pole B | open, no layout fix (bench) |
| 7 | PE42540 GND tracks | FIXED |
| 8 | PE42540 paddle vias open | open (the author lists it) |
| 9 | partial fences RF3_IN / RXANT_IN | not re-measured by author; I did not either |
| 10 | OSC_OUT | FIXED |
| 11 | C206 | FIXED |
| 12 | OUT_HF | open, bench |
| 13 | PTT | FIXED |
| 14 | digital under the VU strip | FIXED (no foreign track within 1.3 mm of the strip except the N1 nets at the J401 launch) |
| 15 | CPL table | extended, unverified, N6 |
| 16 | BOM / CPL | FIXED (12 variants, 0 differences, J1101 / J701 out) |
| 17 | mechanics, fiducials | FIXED except N4 |

## 6. What Sergey still has to do (manual gates)

1. JLC impedance calculator (inputs in `LAYOUT-REPORT.md` section 3, all consistent with my solver) and order with impedance control and JLC04161H-7628; DFM upload.
2. Placement preview: every polarised part in N6 (SMS7630, BAT15, LEDs, TVS, USB-C, PE42540 pin 1, LQFP, relay).
3. After N1: a final look at L3 and L4 under all eight launches; the coupon (J403 / J404) then represents all of them.
4. Decide the selector part (N5) and the TBD lines.
5. Accept or mitigate N2 (derating and bench gate, or a wider line for HF / D4 in a next spin).

## 7. Summary

* M2, M3, L16 closed; I measured the 12 variants, the coupler (w 0.337, gap 0.350, 41.2 mm, pour 1.050 / 1.053 mm), and the pad copper by myself.
* M1 is closed on every L1 RF line and on the L4 hop (the L4 DC crossings are all orthogonal, static or analog DC, with L2 and L3 between). It is **not** closed at the J401, J801 and J1001 launches: reset, UART, MCU clock output and supply rails run under pads whose L2 is cut out (N1). Cheap to fix.
* The impedance table agrees with an independent solver to about 1 ohm; Gerbers are complete and clean; CPL is self-consistent but JLC orientation is untested.
* The HF line heating figure (41 to 49 K at 54 MHz, SWR 3) is the optimistic end (my range 40 to 70 K) and is above the report's own 20 K limit. Accept only with a derating plus a bench test; widening is possible for HF and D4 builds but not for D1.
* Order the prototype after N1, N4 and the selector part are settled and Sergey's gates (section 6) are done.
