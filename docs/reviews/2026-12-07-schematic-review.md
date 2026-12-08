# Independent schematic review: rig-iq rev 0.7 main board and Lite / Lite-Wide daughterboard

Reviewer: independent agent (did not write either schematic). Date: 2026-12-07. Review only, no git.
Material: `main/kicad/rig-iq-rev07/` (12 sheets, 236 components in the netlist) and `lite/kicad/rig-iq-lite/` (10 sheets, 270 components), their specs, the Coordinator box, `lite-header-pinout.md`, and the plan (P1-P13, L1-L14).

## 0. Method and limits

* Netlists `rig-iq-rev07.net` and `rig-iq-lite.net` were parsed with my own s-expression parser. Every net, every single-node net, every IC pin-to-net map, near-duplicate net names, local-vs-global label clashes and decoupling per supply net were checked by script.
* Variant DNP states were re-evaluated independently from the `.kicad_sch` `(variant ...)` blocks and compared with the `Variants` field and with spec 0.3 (main) and the Lite / Lite-Wide BOMs.
* Datasheet evidence actually read in this review:
  * from the branch (`lite/sim/vu/ref/`): PE42540 (Peregrine 70-0299-09), HSMS-286x (Avago);
  * fetched from the web: PE4239, AK5552 (pin table), AD7380, SN74AUC2G79, TPS61023, TPS7A20, G6K (partial).
  * The `reference/` folder named in the task is **not in the extract**.
* Pinouts I could not check against a primary source here, and relied on the authors' claim plus my own recall of the standard pinout: CH32V305 (LQFP64, matches the STM32F103 LQFP64 layout), SN74CBTLV3253, SN74LVC157A, SN74LVC1G66, SN74LVC1G11, MCP6561 (SC-70-5), OPA2365/2356, TLV9002, PCA9536, SN74AUC1G04, ERA-3SM+, HSMS-2850 (read from the 286x sheet, same lead code 0). Each of these is consistent with the standard pinout.
* There is no KiCad in this environment, so there was no GUI view and no re-run of ERC. I checked the ERC reports and the ignored-check lists instead.

Severity: BLOCKER = must fix before layout. MAJOR = fix before ordering boards; most are small schematic edits. MINOR = clean-up or note.

## 1. ERC "0/0" with ignored checks: what was hidden

Ignored in both projects: "global label appears once", "four connection points joined", SPICE model, footprint filters. The `.kicad_pro` files carry no ERC overrides (all other rules at default severity), and `PWR_FLAG` exists on the power sheets.

* **Single-node nets:** the only ones are KiCad `unconnected-(...)` nets. All 16 on the main board and all 12 on the Lite were inspected. Every one is a legitimate NC: SBU1/SBU2, HSMS-2850 pin 2, relay NO pins 4 and 5, LDO pin 4, MCU PA11/PA12/PB4/PB9/PC13-15, LVC157 3Y/4Y outputs, unused CBTLV3253 B ports on U15, PCA9536 P2/P3, J1 pin 19, TCXO X1 EN (see Lite m3). **No dangling functional net.**
* **Near-duplicate or case/spelling variants:** none (normalised comparison of all names). No local label that shadows a global of the same name. No same-base local labels on different sheets.
* **A masked four-way junction or a lone global label** would show up as a wrong pin list on some net. I read all 143 + 158 nets and found none.
* **Spec nets missing:** only `REV_HF` (see main M6). All other spec nets are present, some renamed: `RF3_CL` is `RF3_IN`, `V_REF_HF/VU` are `REF_HF/REF_VU`, and `MCLK_24M` is `AK_MCLK`. Test points TP1-TP13 per spec 14 are present.

## 2. MAIN BOARD (rev 0.7)

### BLOCKER

**M-B1 (shared with Lite-B1). Header mating is undecided, and it fixes the J1101 footprint.**
* Evidence: `J1101` = `Connector_IDC:IDC-Header_2x12_P2.54mm_Vertical` (shrouded, keyed). Lite `J1` = `PinSocket_2x12_P2.54mm_Vertical`. Both reports and `lite-header-pinout.md` list it as open.
* A plain socket body inside a box-header shroud is a mechanical question (shroud inner width, key notch), and the board-to-board stand-off follows from it.
* The pin-1 / odd-even mirror when the daughterboard is flipped over (socket on its bottom side) must be checked.
* Fix: choose a plain 2x12 pin header on the main board (the usual mate) and a socket on the daughterboard bottom. If a shrouded header is kept, state the key orientation and the stack height. Update both schematics and `lite-header-pinout.md` together. Pin names, directions and the 6 GND pins match on both sides (section 4).

### MAJOR

**M1. TX override low level is only typical-case, and it is the safety path.**
* Evidence: `D701` (BAT54C) pins 1 and 2 go to `CTL1` and `CTL2`, pin 3 to `CMP_N`. `CTL1` has `R710` 100 k (MCU) and `R712` 100 k (GND). PE42540 V_IL max is **0.4 V** (DS Table 3, "VCTRL Control Voltage Low").
* Worst case: MCU drives high through 100 k, so about 30 uA flows through the diode. BAT54 Vf at 30 uA is about 0.2-0.25 V at 25 C and rises when cold (about 0.3-0.35 V near 0 C), plus U703 V_OL (about 0.1 V, with the LED on the same node), so about 0.35-0.45 V. That is at or above the guaranteed limit.
* Opposite leakage case: with `CMP_N` high (RX), reverse leakage of D701 (3.3 V across the diode) flows into `CTL` with only about 50-100 k to ground. At 85 C the leakage is several uA, which can lift `CTL` by 0.3-1 V. The "blank MCU gives RF1" invariant is then only true at room temperature. The report's own open question 10 says the same; its 47 k / 47 k fallback only halves the problem.
* Fix: replace the diode override by logic. `CTLx_PE = CTLx_MCU AND CMP_N` with a 74LVC2G08 (or two 1G08) on `3V3D`, 100 k pull-downs kept on the gate outputs and inputs. This gives full 0 / 3.3 V levels, so V_IL margin is 3 V instead of 0.05 V, and the blank-MCU invariant still holds (pull-down, then AND). Keep D701 only as an optional extra.
* Also take LED_TX current (1.9 mA) off `CMP_N` (use a buffer or transistor), or at least keep it away from the override node.

**M2. No hold-off after a detector trip; re-opening between SSB syllables relies on firmware latency.**
* Evidence: `CMP_N` (`U703.4`) is combinatorial. Detector release is about 10 us (`R603` 100 k with `C601` 100 pF). PE42540 switching is 5-8 us and settling 14-18 us (DS Table 1).
* When the envelope dips below the 0.5 W trip, `CMP_N` rises and D701 releases `CTL`. If the MCU still commands RF3, the switch re-opens at once. The next envelope peak arrives before the path has isolated again.
* What reaches the SDR in that window: RF3 clamp level (about +16 dBm per the sim) at the switch, then the ERA-3SM+ input (abs max +13 dBm) when the LNA is selected, then the SDR port diode pair.
* Firmware can latch within a couple of us of the `PA0` edge, but that is a firmware-only protection of a hardware path. The plan text speaks of a "hold node"; none exists in hardware.
* Fix: add an RC + diode stretch (about 50-200 ms) on the `CMP_N` signal that feeds the override gate (not on the MCU copy). It uses no MCU, so the blank-MCU invariant is kept. Cost: 1 diode, 1 R, 1 C.

**M3. SDR port has no DC block; a bias-T in the SDR will short to ground or reach DC-intolerant RF pins.**
* Evidence: `J1001` -> `R1007` (0 ohm) -> `FS_NODE` (`D1001` HSMS-286K pair, relay COM `K1001.3/.6`, `R1006`) -> `RXOUT_SDR` (`U1001.3`, `R1005` 100 k) -> PE4239 / PE42540.
* RSPdx, Airspy and similar SDRs have a software bias-T. With it on, 5 V is applied to `D1001` (Vf about 0.3 V: it conducts), to the relay shunt, and to PE4239 RF2.
* PE42540 DS note 2 and PE4239 DS both say all RF pins must be DC blocked or held at 0 VDC.
* Fix: fit a 100 nF C0G 0402 at the `R1007` position (SDR side of the clamp), which keeps the clamp and relay on the board side. The footprint is already there as `R_FS2`.

**M4. RX ANT (RF2): DC block not fitted and no clamp, with an exposed SMA.**
* Evidence: `C803` (10 nF) DNP, `R803` 0 ohm fitted (`/rf_switch/RXANT_IN` -> `RXANT_SW` -> `U801.7`), `D802` DNP, only `R804` 100 k bleed.
* PE42540: DC block or 0 VDC (DS note 2), ESD 1 kV HBM on all pins except RFC (2 kV), abs max 20 dBm on unselected ports.
* Rev 0.6 had the DC block fitted, and the report (open Q6) suggests fitting C803.
* Fix: fit `C803` (and leave `R803` DNP) by default, with 100 nF if LF reception below 100 kHz is wanted. Consider fitting `D802`, or a GDT / TVS on the SMA.

**M5. Fail-safe relay K1001: pin function and coil polarity were not confirmed from the datasheet.**
* The safety function depends on COM = pins 3 and 6 (`FS_NODE`), NC = pins 2 and 7 (GND), coil = pins 1 (+5V) and 8 (drain of Q1001).
* The Omron G6K page I could read says "check carefully the coil polarity" and gives no usable pin text.
* The report claims "pinout verified"; I could not reproduce that.
* The 5 nH shunt path and the contact C/L (plan P8) are also unproven. Footprint `Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y` is a stock KiCad one.
* Fix: check against the G6K-2F-Y "internal connections (bottom view)" drawing before layout. A wrong NC/NO or polarity inverts the fail-safe (SDR shorted only while energised).

**M6. HF strip cannot be verified without the rev 0.6 netlist; one spec net is missing.**
* Evidence: spec section 4 lists `REV_HF` (winding output to the REV footprint). The netlist has no `REV_HF`. The DNP REV detector input `R615.1` is on `TAP_HF`, and `TAP_HF` is also the RX-tap node (`T301.4`, `T302.1`, `R305`, `R501`, `L501`).
* T302 is drawn as 2 stacked cores and T301 as 1, the opposite of or a reduction of plan P2 ("both cores stacked"). The report asks this as open Q1.
* In the drawn topology `TAP_HF` is the node between the I-secondary and the V-secondary, and `FWD_HF` the far end. I cannot confirm that the REV detector or the 50 ohm RF3 load sees the intended signal.
* Fix: diff `hf_strip.kicad_sch` against rev 0.6 net by net (pins `T301.1-5`, `T302.1-5`) before layout. The toroid footprint (5 pins, single core) needs a final decision.

### MINOR

* **m1. PTT divider margin.** `R715` 47 k pull-up with `R716` 4.7 k gives `PTT_N` about 0.48 V at SEND = 0.2 V, but about 0.94 V at SEND = 0.7 V (above the LVC1G11 V_IL of 0.8 V). All of J701, R716, D703 are DNP in every variant. If PTT is wanted, use `R716` 1 k and `R715` 100 k (about 0.1 V and about 0.3 V).
* **m2. USB.** Net cap on `+5V` is about 20 uF base and more than 40 uF with Lite (report open Q5): inrush above the USB 10 uF rule. PTC `F101` (0.5 A hold at 23 C) derates to about 0.35-0.4 A warm; my estimate is about 265 mA total (main about 120 mA, Lite about 140 mA), so margin is fine at room temperature only. USBLC6 at about 3.5 pF per line is marginal for 480 Mb/s (spec Q13).
* **m3. PE4239 VDD.** 3V3D is 3.3 V +1 %, on the edge of the recommended 2.7-3.3 V (abs max 4.0 V). The control pin is driven by an MCU 3.3 V output through 1 k, fine.
* **m4. Header.** Pin 13 `ADC_D1` (LRCK-class 384 kHz edge) has no ground neighbour (pins 11, 14, 15 are D0, CS, SCL), contrary to the spec note "every signal pin has a GND neighbour". Pin 7 `3V3D` is unused by the daughterboard and could be GND.
* **m5. Comparator offset.** MCP6561 Vos up to +-10 mV against a 64.8 mV reference gives +-15 % in voltage, more than 2:1 spread in trip power. Acceptable only with the `R702` trim; the report flags it (open Q9).
* **m6. MCU debug pins.** PA15 `BYP_SEL`, PB3 `ADC_CLK_S3`, PB4 NC: confirm in firmware that the JTAG default is off on CH32V30x.
* **m7. Variant coverage.** KiCad variants exist only for HF, VU, D4, D1, D4-Lite. There are no HF+Lite, VU+Lite, D1+Lite, and no Lite-Wide on the main board (R1104/R1106 are DNP everywhere). `Option` is a text field not evaluated by KiCad. Only `bom-base.csv` (D4) is delivered. Add per-variant BOMs and the missing combinations.
* **m8. BOM LCSC.** About 90 % of passives are `TBD`, the three HSMS parts are consigned, and PE42540G-Z had 73 in stock on 2026-11-01 (the part is a 2010-2012-era datasheet; check lifecycle). Use one BAT54C manufacturer: D701 is a JSCJ part (C2135) while the spec names Nexperia.
* **m9. Presentation.** The sheets are stubs and net labels generated by `gen_rev07_sch.py`, so edits are overwritten if the generator is re-run. PDF pages are readable only with zoom. No GUI review was done by the authors either.
* **m10. Clamp IMD.** The HSMS pair on `RF3_IN` (D801) and the SDR port (D1001) sits at zero bias, so its small-signal conductance (about 2.5 kohm across 50 ohm) adds IMD for strong out-of-band signals at the tap; check in the bench IMD test. HSMS-286x is HBM class 0, so it is no ESD protection.

### HSMS-28xx locations (to swap for Skyworks SMS7630/SMS7621 later)

* HSMS-2850 detector diodes: `D602`, `D604`, `D606` (REV, DNP), SOT-23 single, anode pin 1, cathode pin 3, pin 2 NC.
* HSMS-286K SOT-363 antiparallel pairs (pins 1 and 4 to the signal, 2, 3, 5, 6 to GND): `D601`, `D603`, `D605` (DNP) at the detector nodes `N_HF`, `N_VU`, `N_REV`; `D801` RF3 clamp; `D802` RX ANT clamp (DNP); `D1001` SDR-port clamp. (Lite: `D301`, HSMS-2862, DNP.)
* Swap effect: SMS7630 has a lower Vf (about 135-240 mV at 1 mA, against 250-350 mV for the 286x) and a lower breakdown (2 V min, against 4 V). The clamp levels, the 64.8 mV `V_REF`, the 0.5 W trip and the sim in `sim/vu` must be redone. The SOT-363 pin map will change.

### Verified OK (main)

* PE42540 `U801`: RF4=2, RF2=7, RFC=13, RF1=18, RF3=23, VDD=27, V1=29, V2=30, VssEXT=31 (GND), pad=33; all 25 GND pins present. Truth table V1/V2: 00=RF1, 10=RF2, 01=RF3, 11=RF4. `CTL2`->V1 (RF2), `CTL1`->V2 (RF3) matches the firmware map. VDD 3.3 V within 3.0-3.55 V. All unused RF throws sit at 0 V DC through 49.9 ohm (`R801`, `R802`).
* PE4239 (`U901`, `U902`, `U1001`): pins 1=RF1, 2=GND, 3=RF2, 4=CTRL, 5=RFC, 6=VDD. CTRL high = RF1, low = RF2.
  * `BYP_SEL` low -> RF2 = bypass line; default bypass confirmed.
  * `SEL_LITE` low -> RF2 = SDR (`RXOUT_SDR`), RF1 = `LITE_RF`. Pull-downs `R907`, `R1002` make the blank-MCU defaults bypass and SDR.
* Coordinator A1: Lite feed from `RXOUT` (after LNA) through SPDT `U1001`, with `R1003` (SDR, fitted in non-Lite) and `R1004` (Lite 0 ohm, DNP) as the prototype options. RF4 stays terminated (`R802` on `ISO50_4`). Exactly one source per RF net in each variant. Do not fit both `R1003` and `R1004`.
* Coordinator A2: detector per band (`OUT_HF`, `OUT_VU`), comparator per band (`U701`, `U702`: `-` on OUT, `+` on `REF_x`, output low = TX), 3-input AND (`U703.1/.3/.6` -> `.4`), `R_TIE` = `R606` DNP, `R607/R608` tie the unfitted detector to GND, both levels to `PA4`/`PA7` through the x10.1 TLV9002.
* Hardware path with a blank MCU: `CTL1/2` pulled down by `R712/R713` -> RF1; comparators, AND and D701 powered from `3V3D` only; `LNA_EN` pulled down (`R904`), `BYP_SEL` pulled down (`R907`), relay opens after about 0.15 s (gate = 5 V x 2.2 M / (1 M + 2.2 M) = 3.4 V, tau about 0.15 s; the report's E3 fix is right) and the PE42540 stays in RF1.
* Per-band detector: `D602` anode `N_HF`, cathode `OUT_HF`; the clamp pair across `N_HF`; `R602` 510 ohm HF divider only; `R604` VU with `R401` 49.9 ohm termination. HSMS-286K SOT-363: diode 1 pins 1 (A) and 6 (K), diode 2 pins 3 (A) and 4 (K), pins 2 and 5 shield. Wiring pins 1 and 4 to the signal and 2, 3, 5, 6 to GND is a true antiparallel clamp.
* `U703` SN74LVC1G11 pins (1 A, 2 GND, 3 B, 4 Y, 5 VCC, 6 C); `U701/U702` MCP6561 SC-70-5 (1 OUT, 2 VSS, 3 +IN, 4 -IN, 5 VDD), LT suffix = SC-70 (not the reversed-pinout R); `D703` BAT54S clamps to both rails (E2 is right); `D701` BAT54C pin 3 common cathode.
* MCU `U201`: all 64 pins checked against spec 3.3 and the STM32F103-type LQFP64 order. USBHS on PB6 (D-) / PB7 (D+), I2C2 on PB10/PB11, SPI slaves on PB3/PB5 and PB13/PB15, SPI1 master on PA5/PA6, BOOT0 (60) with 10 k pull-down and button, PB2/BOOT1 pull-down, 8 MHz crystal on pins 5/6, VDDA through 10 ohm + 1 uF + 100 nF, 5 VDD/VIO pins each with a 100 nF. New pins PB8 `SEL_LITE`, PC12 `LPF_S2` are noted in the report.
* USB-C: CC1/CC2 each with its own 5.1 k to GND; A6/B6 and A7/B7 paralleled to D+/D-; SBU NC; `D102` USBLC6 pins match (1/6 IO1, 3/4 IO2, 5 VBUS, 2 GND); `R205/R206` 0 ohm fitted (E5 is right).
* LDOs `U101/U102` TPS7A2033: 1 IN, 2 GND, 3 EN (tied to IN), 4 NC, 5 OUT; separate `3V3A`, `3V3D`; output caps 2.2 uF (DS minimum 0.47 uF effective).
* `D1002` flyback diode orientation (cathode on +5V); `Q1001` 2N7002 pins; `D101` TVS after the PTC; LEDs cathode toward the sink.
* ERA-3SM+ `U903` Micro-X pins (1 RF IN, 2/4 GND, 3 RF OUT/DC); bias `Q901` P-FET (pins 1 G, 2 S, 3 D) and `Q902` default off.
* Diplexer topology equals the spec (LPF `L501`-`C501`-`L502`-`C502`-`L503`; HPF `C503`-`L504`-`C504`-`L505`-`C505`; FM notch DNP). RF3 DC: HF side via the transformers and `R305`, VU side behind `C503`. Coupler footprint: pitch 0.737 mm, line 0.337 mm, gap 0.400 mm as specified, net-tie groups (1,2) and (3,4), bridge caps `C401-403` at the ANT end and `C404-406` at the RADIO end of the right nets.
* Variants: the independent DNP evaluation matches the `Variants` field for HF, VU, D4 and D1, and spec 0.3 table: HF drops diplexer, VU strip and its detector and fits `R501`/`R608`; VU fits `R502`/`R607`; D1 adds `R306` and drops `J301`/`J402`; D4-Lite adds the LNA, `U1001`, `J1002`, `J1101`, `FB102/103` and drops `R901`/`R1003`.
* LCSC spot check (15 of 15 consistent with the stated part): C546447, C130011, C529366, C5187529, C17553633 (PE42540G-Z LGA-32, 73 pcs, 2026-11-01), C879835, C144221, C2677827, C2651617, C578426, C2862740, C22548 (Yageo 1 k 0603), C4190 (2.2 k 0603), C25474 (200 ohm 2512 1 W), C2135 (JSCJ BAT54C), C304761 (49.9 ohm 0603), C7519 (USBLC6-2SC6), C165948 (TYPE-C-31-M-12), C47546 (BAT54S,215). No invented numbers.
* Packages: TLV9002 SOIC-8 narrow 3.9 mm, MCP6561 SC-70-5, PE42540 LGA-32 5x5 (the report's D1 correction is right), LNA footprint Micro-X, all custom footprints have pad numbers equal to symbol pins (LGA-32: 32 + EP 33; coupler 4; Micro-X 4; toroid 5).

### Verdict: main board: FIX FIRST

There is no netlist-level defect (no dangling net, wrong pin or wrong variant). Fix M-B1 (the header) and M1-M6 first. All are component or value level edits, about 1 day of work. Then it is ready for layout.

## 3. LITE / LITE-WIDE DAUGHTERBOARD

### BLOCKER

**Lite-B1 (same as M-B1).** `J1` socket vs main shrouded `J1101`; decide before layout, and mirror and check pin 1.

### MAJOR

**L-M1. AK5552 and AD7380 footprint exposed pads could not be confirmed.**
* Evidence: `U5` uses `QFN-48-1EP_7x7mm_P0.5mm_EP5.1x5.1mm`. `U6` uses `VQFN-16-1EP_3x3mm_P0.5mm_EP1.1x1.1mm`.
* I could not find the AK5552 package drawing in the text I could fetch. The AD7380 LFCSP-16 (3 mm) exposed pad is, as far as I recall, about 1.6-1.7 mm (the stock KiCad 1.1 mm variant belongs to a different part).
* Pin numbers are fine (see verified list). Only the EP and pad geometry are in doubt.
* Fix: take pad and EP dimensions from the AKM and ADI package drawings, and make project footprints if the stock ones differ.

**L-M2. Lite-Wide is not design-complete.**
* Evidence: the report itself says the anti-alias section (R801/R802/R811/R812/R821/R822/R831/R832 as 0 ohm, `C801/802` etc. shunts DNP, values TBD) is "a placeholder, not a filter design". The OPA2356 stability with 33 ohm / 68 pF / 330 pF load is untested.
* The Wide plan item L3 says the weak point is the anti-alias (40-45 dB). The filter order and corner are not set.
* The footprints exist, so the Lite layout can proceed. Do not release Wide.
* Fix: finish the Wide analogue chain (SPICE), or mark Wide as "not for this spin".

**L-M3. Three bench-gated design risks decide whether the Lite works (not schematic defects, listed so they stay visible).**
* (a) CBTLV3253 Tayloe mux at 54 MHz has no guaranteed break-before-make (tpd 1-5.5 ns against a 4.6 ns quarter period).
* (b) AK5552 BICK 24.576 MHz into a CH32V305 SPI slave: the spec itself notes the datasheet number is lower (spec Q5/Q4).
* (c) Si5351A at 216 MHz (above the 200 MHz spec) for the 6 m 4f mode. The direct path (`LO_DIRECT`, `U10` B inputs) is the fallback and is wired (`U10.3` `LO_I1` from CLK0, `U10.6` `LO_I2` from CLK1), so layout can go ahead.
* Fix: schedule the dev-board and breadboard tests before ordering the daughterboard.

### MINOR

* **m1. 60 m is below target.** The LPF bank gives 38 dB (nominal) and 36 dB (Monte-Carlo worst) of 3f rejection on `LPF2` (60-30 m) against the coordinator's about 40 dB. The author flags it. All other branches have 53-72 dB.
* **m2. 20-15 m and 160 m need I2C.** The default state after reset is bank A only (80 m, 60-30 m, 12-10 m, 6 m); `LPF0` (160 m) and `LPF4` (20-15 m) work only after the MCU writes PCA9536 `U16`. Firmware must write both OE bits in one transfer, and the PCA9536 power-on-reset erratum (report item 3) should be read.
* **m3. TCXO option `X1`:** pin 1 (EN) is floating (`unconnected-(X1-EN-Pad1)`). X1 is DNP, but if fitted a floating enable may not start the oscillator; tie it to `3V3_ADC` through a footprint pad or 0 ohm.
* **m4. `C710` 100 uF, 6.3 V X5R 1210** on `VREFH` sees 5.0 V: 79 % of the rating, with X5R DC-bias loss to roughly a quarter. Use a 10 V part, polymer or tantalum. `C705/C706` 15 nF 1206 is a cost note only.
* **m5. Calibration tone leakage.** `CAL_CLK` (Si5351 CLK2, a 3.3 V square wave) is permanently present at `R906`/`U11.1` even when `CAL_EN` is low; disable CLK2 in firmware when not calibrating. The authors already ask for a bench check.
* **m6. No input protection fitted.** `D301` (HSMS-2862) is DNP; the Pi pad (6 dB) alone takes the up-to-+7 dBm leak, about +1 dBm = 0.28 Vpk. This is inside the 0-3.3 V mux range, but it is the only protection of the Lite RF input.
* **m7. `ADC_CS` has no load on the Lite (AK) variant** (R841 DNP; goes nowhere), and `3V3D` on J1 pin 7 goes to a test point only. This is fine, but keep it in mind when the firmware is written.
* **m8. LCSC.** All inductors, almost all capacitors and resistors, `U9`, `U10`, `U11`, `U14`, `U16`, `U12/U13`, X2, Y1 are `TBD`. Numbers that are present are valid (see list). Supply: AK5552 is thin stock and a JLC Extended part.

### Verified OK (Lite)

* Header J1 against the main `J1101`, pin by pin: 1/2 `+5V_L`, 3/4/8/10/12/24 GND (6 pins), 5/6 `3V3A`, 7 `3V3D`, 9 `ADC_CLK`, 11 `ADC_D0`, 13 `ADC_D1`, 14 `ADC_CS`, 15 `I2C_SCL`, 16 `I2C_SDA`, 17 `LPF_S0`, 18 `LPF_S1`, 19 NC here (main: `LNA_EN` default, or `LPF_S2` via `R1108`), 20 `LO_DIRECT`, 21 `CAL_EN`, 22 `ADC_PDN`, 23 `LITE_ID`. Names and directions are identical in the netlists, in `lite-header-pinout.md` and in the specs. RF goes by U.FL (`J2`, `J1002`). `LITE_ID`: main `R1101` 10 k to `3V3A`, Lite `R101` 10 k (Lite) or 22 k (Wide) gives 1.65 V or 2.27 V. I2C pull-ups are on the main board only; 33 ohm series at the sources (AK5552 on the Lite, MCU legs `R1102-R1106` on the main).
* Six-branch LPF bank (coordinator decision): `U1` (bank A) 1B1=`LPF1` 80 m, 1B2=`LPF2` 60-30 m, 1B3=`LPF3` 12-10 m, 1B4=`LPF6` 6 m; `U15` (bank B) 1B1=`LPF0` 160 m, 1B2=`LPF4` 20-15 m, 1B3/1B4 open. Both halves of each mux use the same `S1:S0`, both muxes the same `LPF_S0/S1`, and the OE pins of `U1` and `U15` are `LPF_OEA_N` and `LPF_OEB_N` from `U16` P0/P1. CBTLV3253 pins (1 /1OE, 2 S1, 3-6 1B4..1B1, 7 1A, 8 GND, 9 2A, 10-13 2B1..2B4, 14 S0, 15 /2OE, 16 VCC) match on all three muxes. The ladders are C-L-C-L-C-L-C with the values in the report and the BOM (7th-order Chebyshev, 0.1 dB). Band coverage has no gap from 1.8 to 54 MHz.
* PCA9536 default: `R306` 10 k to GND against the device's weak pull-up gives about 0.3 V (bank A enabled); `R307` 10 k pull-up keeps bank B disabled. Address 0x41 does not clash with Si5351 (0x60) or AK5552 (CAD1=CAD0=L).
* Tayloe detector: Johnson counter `1D`=`NQ2` (inverter `U9`), `2D`=`Q1`; sequence 00-10-11-01 (Gray, all four states legal, only one bit changes per step, so no wrong-channel glitch). `LO_S1`=Q1 and `LO_S0`=Q2 through `U10`; mux order B1, B3, B4, B2 = 0, 90, 180, 270 degrees = `P0`, `P2`, `P3`, `P1`. `I` = `P0`-`P3` (U3A, U3B -> AIN1P, AIN1N), `Q` = `P2`-`P1` (U4A, U4B -> AIN2P, AIN2N) as in the spec. Sampling caps return to `VREF_Q`. `U8` SN74AUC2G79 pins (1 1CLK, 2 1D, 3 2Q, 4 GND, 5 2CLK, 6 2D, 7 1Q, 8 VCC) and `U9` SN74AUC1G04 DBV match the datasheet; `U10` is LVC157A with `/G` low and `LO_DIRECT` low = divider (author's correction to the spec is right, since the 2G157 is a single mux).
* MFB legs: each leg is `Cc` -> `R1` 2.2 k -> node X (`C1` 180 pF to `VCOM`, `R3` 22 k to the output) -> `R2` 1 k -> inverting input (`C2` 7.5 pF to the output); gain -10, + input on `VCOM`. OPA2365 SOIC-8 pins and supply (`VOPA` = `AVDD_A`) fine; ADC input network `R701-704` 10 ohm, `C701-704` 100 pF, `C705/706` 15 nF.
* AK5552 `U5`: all 48 pins match the pin table fetched from the datasheet. Straps: PW0-2 high, MSN high, DIF1 high, DIF0 low, I2C high, PSN low, HPFE high, LDOE high (TVDD 3.3 V), ODP low, CAD0/CAD1 low, SLOW/SD low, DP/TDM0/TDM1/TDMIN/TEST low, NC and TESTIN1-6 to AVSS, VREFL1 to AVSS, VREFH1 via 20 ohm from `AVDD_A` with 100 nF + 100 uF, VDD18 4.7 uF + 100 nF, `PDN` pulled low until the MCU releases it. `VBIAS` = 0.5 x `AVDD_A` from 4.99 k / 4.99 k (0.1 %). X2 is always on. Sheet nets `ADC_CLK` = BICK, `ADC_D1` = LRCK, `ADC_D0` = SDTO1 through 33 ohm.
* AD7380 `U6`: all 16 pins match (1 GND, 2 VLOGIC, 3 REGCAP, 4 VCC, 5 AINB-, 6 AINB+, 7 AINA-, 8 AINA+, 9 REFCAP, 10 GND, 11 REFIO, 12 CS, 13 SDOA, 14 SDOB, 15 SDI, 16 SCLK, EP); 1 uF on REGCAP/REFIO/VCC/VLOGIC, 100 nF on REFCAP; `VCM_W` about 1.27 V (8.2 k / 5.1 k) inside the 0.2 to VREF-0.2 V common-mode range; CS pulled high.
* Power: `U12` TPS61023 (1 FB, 2 EN, 3 VIN, 4 GND, 5 SW, 6 VOUT) with `R202/R203` = 806 k / 100 k gives 5.39 V (Vref 0.595 V); `U13` TPS7A2050 5.0 V (dropout margin 0.39 V, Vin 5.39 V is below 6.0 V); `U14` TPS7A2025 exists (2.5 V, DBV, pin 4 NC). `R204` (option B link) is DNP in both variants, so the two 5 V options cannot be fitted together. Rough load: `+5V_L` about 70 mA (boost input), `3V3A` about 100 mA (Si5351 about 20, XO about 10, AK5552 TVDD about 40, logic and 2.5 V LDO about 15), well inside the 300 mA LDO and the USB budget. Every IC supply net has a 100 nF plus bulk (list in `/tmp` scratch, not kept).
* Si5351A `U7` MSOP-10 pins (1 VDD, 2 XA, 3 XB, 4 SCL, 5 SDA, 6 CLK2, 7 VDDO, 8 GND, 9 CLK1, 10 CLK0) match; crystal on XA/XB; TCXO footprint path through `C905`.
* Variants (independent evaluation): Lite vs Lite-Wide differ exactly as the report's section 3 table and the BOMs show: Wide drops `U5`, `X2`, `U12`, `U13`, `L201`, the AK straps and the bias divider, adds `U6`, `R801-R833`, `R841-R843`, `C841-C848`, `R209/R210`, `R212/R214`; value changes `C502-505` 560 pF, `C602..` 150 pF, `C603..` 3 pF, `R603..` 8.87 k, `U3/U4` OPA2356, `R101` 22 k. Package widths: U1/U2/U15/U10 TSSOP-16 4.4 mm (not the SOIC-16 `D`), U3/U4 SOIC-8 narrow 3.9 mm, U8 DCT SSOP-8 (matches LCSC C2677827), U16 VSSOP-8.
* LCSC numbers in the Lite BOMs that are not shared with the main board (C546447, C130011, C2651617, C578426, C529366, C2677827 and the 0603 passives) were all consistent with the stated parts.
* LPF design check: the 160 m, 80 m and 12-10 m ladders follow Chebyshev 0.1 dB g-values for fc = 2.3 / 4.5 / 32 MHz with the mux capacitance absorbed (C1 = 1.1812/(2 pi fc 50) minus 20.5 pF), within E24 rounding.

### Verdict: Lite / Lite-Wide: READY FOR LAYOUT after Lite-B1 and L-M1 (header decision and the two package drawings)

Lite is netlist-clean and matches the main header. Lite-Wide is not design-complete (L-M2) and should not be released. The bench risks in L-M3 do not stop the layout; the 6 m and fallback paths are wired.

## 4. Main to Lite header, pin by pin (summary)

All 24 pins agree in name, direction and power role (table in the verified list above). The one variant-dependent pin is 19: main `LNA_EN` (R1107, Lite fits) or `LPF_S2` (R1108, fallback); the Lite leaves it NC and uses the PCA9536. Ground pins: 6 of 24. The only open item is mechanical (M-B1).

## 5. Findings counts

| Board | BLOCKER | MAJOR | MINOR |
|---|---|---|---|
| Main | 1 (header, shared) | 6 (M1-M6) | 10 |
| Lite / Lite-Wide | 1 (header, shared) | 3 (L-M1 to L-M3) | 8 |

## 6. Note on the plan and the Coordinator decisions

* A1 (Lite feed after the LNA through SPDT or 0 ohm): implemented and consistent (main `U1001`, `R1003`, `R1004`).
* A2 (detector + comparator per band, logical OR): implemented. The blank-MCU invariant holds at room temperature by construction, but its margin depends on M1 and M2.
* Six-branch LPF: on the daughterboard only, bank-switched by PCA9536. `LPF_S2` fallback on the main board exists but is not used.
* HSMS-28xx locations are listed under main MINOR, in the HSMS section.
