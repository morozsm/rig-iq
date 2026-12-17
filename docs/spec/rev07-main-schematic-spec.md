# rig-iq rev 0.7 main board: schematic specification (netlist level)

> **Coordinator decisions (2026-12-07), these override the text below where they differ:**
> - **A1 RF4 / Lite feed: accepted with a change.** The Lite input takes the PE42540 RFC output after the LNA, but NOT as a plain T with the SDR SMA:
>   use a small SPDT (or a 0 Ω option for the prototype) so the selected signal goes either to the SDR SMA (Switch / external SDR) or to the Lite input. RF4 stays terminated in 49.9 Ω.
> - **A2 detectors: accepted.** One detector output and one comparator per band, combined in hardware logic into the override (logical OR of TX on either band); keep the DNP 0 Ω R_TIE. Both FWD levels go to MCU ADC pins. The blank-MCU override invariant must hold.
> - **LPF bank (Lite open question 6): adopt six branches** — add a 160 m branch (f_c ≈2.3 MHz) and a 20–15 m branch (f_c ≈22.5 MHz) via a second mux pair, so 3f rejection is ≥ ~40 dB on every band. 7th-order Chebyshev kept.
> - Pin numbers marked unverified (PE42540, U10, 2.5 V LDO) must be taken from datasheets during schematic capture; HSMS-28xx parts are consigned to JLC.
> - **Fix round 1 (2026-12-07, after `docs/reviews/2026-12-07-schematic-review.md`).** J_LITE is a female socket on the main board (see `lite-header-pinout.md`); the BAT54C override is replaced by a 74LVC2G08 AND with a hardware hold-off (12-20 ms);
>   DC blocks fitted on the SDR port and RX ANT; HSMS-28xx replaced by SMS7630 / SMS7621 / BAT15-03W (`sim/vu/skyworks/RESULTS.md`). The HF strip follows rev 0.6: there is no separate `REV_HF` net, the reverse port is `TAP_HF`.


Status: DRAFT 1, 2026-12-07. Written for a later KiCad-capture step (no KiCad available when written).
Authority for decisions: `plan/rev07-dual-band-plan.md` (P1-P13, L1-L13). Companion file: `lite-daughterboard-schematic-spec.md`.

## 0. Conventions, tags, assumptions

### 0.1 Tags on every number

| Tag | Meaning |
|---|---|
| DS | read in a manufacturer datasheet in this work (document named) |
| DIST(2026-12-07) | distributor / LCSC listing seen on that date |
| SIM | taken from the project simulations (`sim/vu/RESULTS.md`, `sim/qsd/RESULTS.md`) or from a script run in this work |
| EST | engineering estimate or recall; must be verified before ordering |

"TBD" in an LCSC column means no listing was verified. No LCSC number in this file was invented.

### 0.2 Assumptions (the rev 0.6 netlist was NOT found)

* **A0** The rev 0.6 schematic/netlist is not in the cloud workspace. Everything marked "rev 0.6" below comes from the firmware sources (`hal.h`, `hal.c`, `rigiq_logic.h`), the bring-up notes and the plan. Where a rev 0.6 part is unknown (comparator, LEDs, PE42540 pin map, HF-strip winding detail) this file proposes one and marks it EST. **Before capture, compare with the rev 0.6 KiCad files and replace the proposal by the rev 0.6 part where it differs and works.**
* **A1 (RF4)** The brief says "RF4 internal Lite feed". PE42540 is SP4T: RFC is the common pin and RF1..RF4 are throws. This file reads it as: RFC is the switched output ("SDR side"), RF4 is NOT used as a signal input; the **Lite feed is a branch of the RFC node** (after the optional LNA, net `RXOUT`), brought out on a U.FL (`J_LITE_RF`) and the Lite header. RF4 is terminated in 49.9 ohm (a second isolate throw) and firmware must never select it (state `V1=V2=1` is also blocked by the override). *If the coordinator meant RF4 as a real throw to RFC, the Lite RF input would have to come from another source; flag and re-decide.*
* **A2 (hold node)** The plan text says "diode-OR hold node". SIM (`RESULTS.md` section 3) says the two D1 rectifier diodes are themselves the OR when their cathodes share one node. That also makes both detector outputs equal (the idle detector sees the active one), so the plan's "both FWD levels to MCU ADC pins (power, band)" cannot be read per band from a shared node. This spec therefore keeps **one output node per detector (OUT_HF, OUT_VU), one comparator per detector, and a digital AND of the two comparator outputs**. A footprint `R_TIE` (0 ohm, DNP) joins OUT_HF and OUT_VU if the literal shared-node form of the plan is wanted. The hardware-override invariant is unchanged (section 8). Reason and numbers in 8.4.
* **A3** Net names follow rev 0.6 firmware where known: `CMP_N`, `CTL1`, `CTL2`, `DET_*`. New nets are named here.
* **A4** USB-C input only (no barrel jack). USB 2.0 default current 500 mA (Rd 5.1 kohm). Budget in 2.3.
* **A5** The PE42540 pin numbers are NOT in this file. The datasheet was not fetched in this session. The pin-to-net table in 9.2 uses pin FUNCTION names (RFC, RF1..RF4, V1, V2, VDD, GND); take the pin numbers from the datasheet when drawing the symbol.
* **A6** Board is JLC 4-layer, e_r 4.4 [EST per JLC stack data used in `sim/vu`], ENIG or leaded HASL (plan phase 4).

### 0.3 Variants and per-variant fitting

Variants: **HF** (HF strip only), **VU** (VHF/UHF strip only), **D4** (Dual, four connectors), **D1** (Dual-1-jack: RADIO -> HF strip -> internal link -> VU strip -> ANT, middle connectors not fitted). Product tiers (Switch / Lite / Lite-Wide) are orthogonal: they decide only whether `J_LITE` and the Lite daughterboard are fitted.
F = fitted, X = not fitted (DNP), o = optional.

| Block / part group | HF | VU | D4 | D1 | Note |
|---|---|---|---|---|---|
| Power 2, MCU 3, LEDs, test points | F | F | F | F | common |
| HF strip T1/T2, HF detector, HF divider (R2 510) | F | X | F | F | |
| VU coupled-line strip, bridge caps, 2512 termination, VU detector | X | F | F | F | the copper is on every board; parts follow the variant |
| Diplexer LPF (150/220/150 nH, 68/68 pF) | X | X | F | F | HF-only/VU-only use `R_BYP_HF` / `R_BYP_VU` |
| Diplexer HPF (24/15/24 pF, 47/47 nH) | X | X | F | F | |
| `R_BYP_HF` (0 ohm, TAP_HF straight to RF3) | F | X | X | X | |
| `R_BYP_VU` (0 ohm, TAP_VU straight to RF3) | X | F | X | X | |
| RF3 clamp (HSMS-286x pair) | F | F | F | F | |
| PE42540, fail-safe SDR port, relay | F | F | F | F | plan P8: all variants |
| SMA `J_ANT_HF`, `J_RADIO_HF` | F | X | F | F (RADIO only) | D1: `J_RADIO_HF` is "RADIO", `J_ANT_HF` not fitted |
| SMA `J_ANT_VU`, `J_RADIO_VU` | X | F | F | F (ANT only) | D1: `J_ANT_VU` is "ANT", `J_RADIO_VU` not fitted |
| `R_LINK` (0 ohm, ANT_HF net to RADIO_VU net) | X | X | X | F | the internal link of D1 |
| SMA `J_SDR`, `J_RXANT` | F | F | F | F | |
| LNA + bypass switches (section 11) | o | o | o | o | fit for Lite / Lite-Wide; Switch may omit and use `R_NOLNA` |
| `J_LITE` header, `J_LITE_RF` U.FL | o | o | o | o | fit for Lite / Lite-Wide |
| PTT/SEND input | o | o | o | o | |
| REV detector footprint | X | X | X | X | DNP everywhere in rev 0.7 |
| FM notch footprint | X | X | X | X | DNP, bench decision |

A fitting table per reference designator is in section 17 (BOM groups carry the variant column).

## 1. Top-level connectivity (net groups)

```
J_RADIO_HF -T1/T2- J_ANT_HF            J_RADIO_VU -coupler- J_ANT_VU
 TAP_HF  FWD_HF (HF strip)              TAP_VU (ANT end)   FWD_VU (RADIO end)
   |       |                               |                  |
   |   det_HF (2.2k/510 + 2850/2860)     HPF 24/15/24      det_VU (2.2k + 2850/2860)
 LPF 150/220/150 ---- common ---- RF3_IN ----- clamp D_RF3 ----- PE42540 RF3
                                               PE42540 RF1 (49.9 ohm), RF2 (J_RXANT), RF4 (49.9 ohm)
 PE42540 RFC -> RXOUT_RAW -> [LNA / bypass] -> RXOUT -> fail-safe network -> J_SDR
                                     \-> J_LITE_RF (U.FL), J_LITE header
 OUT_HF, OUT_VU -> comparators -> AND (+PTT) -> CMP_N -> MCU PA0
 CMP_N -> BAT54C -> CTL1, CTL2 (override)  [no MCU needed]
```

## 2. Power

### 2.1 Parts

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Lifecycle / stock note |
|---|---|---|---|---|---|
| J1 | USB-C receptacle, 16-pin, USB 2.0 | SMD+THT shell | TBD (choose a JLC Basic/Extended 16P part) | TBD | pick the part already used on rev 0.6 |
| R_CC1, R_CC2 | 5.1 k 1 % | 0402 (0.5 mm) | generic | TBD | Rd [DS USB-C spec] |
| F1 | PTC 0.5 A hold / 1 A trip, 6 V | 1206 | Bourns MF-MSMF050-2 class | TBD | EST |
| D_USB | ESD array for D+/D-, C <= 4 pF | SOT-23-6 (body 1.6 mm) | ST USBLC6-2SC6 | TBD | EST: 3.5 pF at HS is marginal; see 3.5 |
| FB1 | ferrite bead 220 ohm @ 100 MHz, 2 A | 0603 (0.8 mm) | Murata BLM18PG221SN1D | TBD | EST |
| U_LDO_D | 3.3 V LDO, 300 mA (`3V3D`) | SOT-23-5 DBV (body 1.6 mm) | TI TPS7A2033PDBVR | TBD | datasheet read: 300 mA, Vin 1.6-6 V, dropout 145 mV at 300 mA [DS SBVS338H] |
| U_LDO_A | 3.3 V LDO low noise (`3V3A`) | SOT-23-5 DBV (1.6 mm) | TI TPS7A2033PDBVR | TBD | 7 uVrms noise, PSRR 95 dB at 1 kHz, 75 dB at 100 kHz, 45 dB at 1 MHz [DS] |
| C_IN1 | 10 uF 10 V X5R | 0805 (1.25 mm) | generic | TBD | input of each LDO |
| C_OUT_D, C_OUT_A | 2.2 uF 10 V X5R | 0603 | generic | TBD | EST (DS minimum is below this; recheck) |
| C_BYP | 100 nF X7R | 0402 | generic | TBD | |
| FB2 | ferrite bead 600 ohm @ 100 MHz | 0603 | Murata BLM18KG601SN1D class | TBD | `+5V` to `+5V_RF` (LNA) and `+5V_L` (Lite header) |
| C_5V | 10 uF + 100 nF per branch | 0805 + 0402 | generic | TBD | |

### 2.2 Net list

| Net | From | To | Note |
|---|---|---|---|
| `VBUS` | J1.VBUS (4 pads) | F1 -> `VBUS_F` | |
| `VBUS_F` | F1 | FB1, C_IN1 | optional VBUS TVS (SMAJ5.0A class) as DNP footprint; D_USB protects D+/D- only |
| `+5V` | FB1 out | U_LDO_D.IN, U_LDO_A.IN, relay coil supply, FB2 (x2) | 10 uF + 100 nF |
| `3V3D` | U_LDO_D.OUT | MCU VDD pins, comparators, AND gates, op-amps, PE42540 VDD, pull-ups | 2.2 uF + 100 nF per pin group |
| `3V3A` | U_LDO_A.OUT | MCU VDDA (through 10 ohm + 100 nF + 1 uF), `J_LITE` pins, nothing else | separate from `3V3D` |
| `+5V_RF` | FB2 | LNA bias resistor (section 11) | |
| `+5V_L` | FB2 (second) | `J_LITE` pins 1,2 | 10 uF at connector |
| `GND` | plane | all | single solid plane, no analog/digital split |

LDO pin map (both identical, TPS7A20xx SOT-23-5 DBV) [DS SBVS338H]: 1 IN, 2 GND, 3 EN (tie to IN; internal 500 k pull-down), 4 N/C, 5 OUT. CIN >= 1 uF, COUT 1-200 uF [DS].

### 2.3 Current budget (all EST)

| Load | mA |
|---|---|
| MCU CH32V305 at 144 MHz core, USB HS | 60 |
| PE42540, comparators, gates, op-amps, LEDs, I2C pull-ups | 15 |
| Relay coil (Omron G6K class, 5 V, about 36 mA, EST) | 36 |
| LNA ERA-3SM+ class (35 mA, EST) | 35 |
| Main board total | about 150 |
| Lite daughterboard (AK5552 45-60 mA analog rail, Si5351 about 30, dividers about 30, XO, mux) | about 200-250 |
| **Sum** | **about 350-400 mA, USB 2.0 limit 500 mA** |

Margin is thin. Rule: firmware keeps the relay energised only when the SDR path is wanted. If bench shows more than 450 mA, drop the relay to the 3.3 V domain or fit a latching relay (open question Q12).

### 2.4 Power sequencing and the safety invariant

`3V3D` is derived only from `VBUS_F`. With a blank MCU: all MCU pins are floating inputs, `CTL1`, `CTL2` are held low by 100 kohm pull-downs, the PE42540 sits in RF1 (49.9 ohm), and the comparators (powered from `3V3D`, no firmware) still act. This is the rev 0.6 invariant "comparator-based hardware TX override works with a blank MCU"; section 8.6 states how it is preserved.

## 3. MCU: WCH CH32V305RBT6 (LQFP64M 10 x 10 mm)

### 3.1 Selection

CH32V305RBT6 [DS CH32V30x datasheet V3.6]: 128 kB flash / 32 kB SRAM, 51 GPIO, USB HS PHY on PB6/PB7, USB FS on PA11/PA12, I2S via SPI2/SPI3, I2C1/I2C2. LCSC C5187529 [DIST(2026-12-07)]. **RCT6 (256 kB / 64 kB) is the drop-in SRAM insurance**: same package and pins, no LCSC listing found. Firmware work: 32 kB SRAM may be tight for 384 kHz DMA buffers + USB HS FIFOs (open question Q6).

### 3.2 Parts

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U1 | MCU | LQFP64M, 10 x 10 mm body | WCH CH32V305RBT6 | C5187529 [DIST(2026-12-07)] | active; RCT6 TBD |
| Y1 | 8 MHz crystal, CL 12 pF, 20 ppm | 3225 (3.2 x 2.5 mm) | generic | TBD | HSE 8 MHz is the USBHS PHY PLL reference (3/4/5/8 MHz allowed) [DS RM V2.2] |
| C_Y1, C_Y2 | 15 pF C0G | 0402 | generic | TBD | EST: 2 x (12 - 4 pF stray) = 16 pF -> 15 pF |
| C_VDD x5 | 100 nF X7R | 0402 | generic | TBD | one per VDD/VIO pin |
| C_BULK | 4.7 uF + 10 uF | 0603 / 0805 | generic | TBD | |
| R_VDDA | 10 ohm 1 % | 0402 | generic | TBD | `3V3A` to VDDA |
| C_VDDA | 1 uF + 100 nF | 0402 | generic | TBD | |
| R_NRST | 10 k (pull-up) + 100 nF | 0402 | generic | TBD | EST |
| R_BOOT0 | 10 k pull-down | 0402 | generic | TBD | `TP_BOOT0` pad with jumper to `3V3D` for ISP |
| R_USB | 0 ohm x2 (optional series) | 0402 | generic | TBD | D+/D- serial resistors DNP (HS) |
| J_SWD | 1x4 pads, 1.27 mm: 3V3D, SWDIO, SWCLK, GND (Tag-Connect or pogo) | pads | n/a | n/a | |

### 3.3 Pin-to-net table (LQFP64M)

Pin numbers from the datasheet pin table [DS V3.6].

| Pin | Name | Net | Direction | Note |
|---|---|---|---|---|
| 1 | VBAT | `3V3D` (via 100 nF) | power | RTC not used |
| 2 | PC13 | NC | | low-drive pin, leave open |
| 3 | PC14 | NC | | |
| 4 | PC15 | NC | | |
| 5 | OSC_IN (PD0) | Y1.1 | in | |
| 6 | OSC_OUT (PD1) | Y1.2 | out | |
| 7 | NRST | R_NRST, SWD pad | in | |
| 8 | PC0 (ADC10) | `REV_ADC` (REV detector, DNP path) | in | 0.6 had PA6 for this |
| 9 | PC1 (ADC11) | `CFG_RX` jumper | in | same as 0.6 (PC1) |
| 10 | PC2 (ADC12) | `LITE_ID` | in | analog ID resistor from daughterboard, detects Lite/Wide variant |
| 11 | PC3 (ADC13) | `PTT_RAW` (monitor, optional) | in | diagnostics only; PTT_N AND input is hardware |
| 12 | VSSA | GND | power | |
| 13 | VDDA | `3V3A` filtered | power | |
| 14 | PA0 | `CMP_N` | in | **same as 0.6**: LOW = TX (comparator AND output) |
| 15 | PA1 | `CTL1_MCU` | out | same as 0.6: PE42540 V2, selects RF3 TAP; through 2.2 k to `CTL1` |
| 16 | PA2 | `CTL2_MCU` | out | same as 0.6: V1, selects RF2 RX ANT; through 2.2 k to `CTL2` |
| 17 | PA3 | `RLY_CLOSE` | out (open-drain) | pulls relay gate low (closes SDR shunt) |
| 18 | VSS_4 | GND | power | |
| 19 | VDD_4 | `3V3D` | power | |
| 20 | PA4 (ADC4) | `FWD_HF_ADC` | in | same ADC channel as 0.6 `DET_DIV` |
| 21 | PA5 | `ADC_CLK_M` | out | SPI1_SCK master in Wide mode. **0.6 `CFG_CW` moved to PC6** |
| 22 | PA6 | `ADC_D0_W` | in | SPI1_MISO in Wide mode. 0.6 SWR reservation moved to PC0 |
| 23 | PA7 (ADC7) | `FWD_VU_ADC` | in | |
| 24 | PC4 | `LPF_S0` | out | |
| 25 | PC5 | `LPF_S1` | out | |
| 26 | PB0 | `ADC_CS` | out | timer pin (TIM3_CH3) for Wide CS pulse |
| 27 | PB1 | `ADC_PDN` | out | |
| 28 | PB2 / BOOT1 | `TP_BOOT1`, 10 k pull-down | in | keep low at reset |
| 29 | PB10 | `I2C_SCL` (I2C2) | od | 2.2 k pull-up to `3V3D` |
| 30 | PB11 | `I2C_SDA` (I2C2) | od | 2.2 k pull-up |
| 31 | VSS_1 | GND | power | |
| 32 | VIO_1 | `3V3D` | power | VIO <= VDD |
| 33 | PB12 | `CMP_HF_N` (monitor) | in | per-band TX flag from comparator HF |
| 34 | PB13 | `ADC_CLK_S2` | in | SPI2_SCK slave (both modes) |
| 35 | PB14 | `CMP_VU_N` (monitor) | in | per-band TX flag from comparator VU |
| 36 | PB15 | `ADC_D1` | in | SPI2_MOSI slave: AK mode = LRCK captured as data, Wide mode = SDOB |
| 37 | PC6 | `CFG_CW` jumper | in | moved from PA5 |
| 38 | PC7 | `LNA_EN` | out | |
| 39 | PC8 | `LO_DIRECT` | out | |
| 40 | PC9 | `CAL_EN` | out | |
| 41 | PA8 (MCO) | `MCO` test pad | out | |
| 42 | PA9 | `UART_TX` pad | out | USART1 debug |
| 43 | PA10 | `UART_RX` pad | in | |
| 44 | PA11 | NC (USB FS unused) | | HS port is used |
| 45 | PA12 | NC | | |
| 46 | PA13 | `SWDIO` | io | |
| 47 | VSS_2 | GND | power | |
| 48 | VDD_2 | `3V3D` | power | |
| 49 | PA14 | `SWCLK` | io | |
| 50 | PA15 | `BYP_SEL` | out | LNA bypass switch control |
| 51 | PC10 | `LED_ST` | out | status LED |
| 52 | PC11 | `LED_SPARE` | out | spare |
| 53 | PC12 | NC | | |
| 54 | PD2 | `NC` / spare pad | | |
| 55 | PB3 | `ADC_CLK_S3` | in | SPI3_SCK slave (AK mode, BICK) |
| 56 | PB4 | NC (SPI3_MISO) | | |
| 57 | PB5 | `ADC_D0_A` | in | SPI3_MOSI slave (AK mode, SDTO) |
| 58 | PB6 (USBHS DM) | `USB_DM` | io | to J1 D- through D_USB |
| 59 | PB7 (USBHS DP) | `USB_DP` | io | to J1 D+ through D_USB |
| 60 | BOOT0 | R_BOOT0 | in | |
| 61 | PB8 | NC | | I2C1 remap spare |
| 62 | PB9 | NC | | |
| 63 | VSS_3 | GND | power | |
| 64 | VIO_3 | `3V3D` | power | |

Notes on this table:
* `ADC_CLK`, `ADC_D0` are shared nets at the header: `ADC_CLK` -> PB3 (AK slave SCK), PB13 (second slave SCK) and, in Wide mode, PA5 (master SCK, drives out). Each fan-out leg has a 33 ohm series resistor; Lite fits `R_CLK_S3`, `R_CLK_S2`, not `R_CLK_M`; Lite-Wide fits `R_CLK_M`, `R_CLK_S2`, not `R_CLK_S3`. `ADC_D0` -> PB5 (AK) or PA6 (Wide), same pattern. `ADC_D1` -> PB15 only.
* The I2C1 default pins (PB6/PB7) collide with USBHS; I2C2 on PB10/PB11 is used [DS V3.6].
* I2S is only guaranteed to 8 MHz by the datasheet, SPI to 72 MHz [DS V3.6]; this is why the ADC link is SPI slave (plan L5). AK5552 BICK = 64 fs = 24.576 MHz at 384 kHz exceeds the SPI-slave rate the datasheet gives (see Q5).
* Firmware impact vs rev 0.6: `CFG_CW` PA5 -> PC6; SWR reservation PA6 -> PC0. `PA0, PA1, PA2, PA4, PC1` unchanged.

### 3.4 Clock and reset

* HSE 8 MHz [DS]. PLL to the system clock and to the USBHS PHY per the reference manual. System clock target 144 MHz [EST].
* SWD: PA13/PA14. ISP: BOOT0 high then reset, over the USB port (wchisp), same toolchain as 0.6 [plan P7].

### 3.5 USB

`USB_DP/USB_DM` go J1 -> D_USB -> MCU (PB7/PB6) with 90 ohm differential routing, no stubs. 480 Mb/s capture requires a low-capacitance ESD part; USBLC6-2SC6 at about 3.5 pF per line [EST] is marginal. Alternative: a 0.5 pF array (TBD) or leave the ESD part DNP for the first spin and rely on the MCU. Open question Q13.

## 4. HF strip (T1/T2, tandem match)

The rev 0.6 netlist for the HF strip was not found. **Reproduce the rev 0.6 HF strip sheet unchanged** (plan P2, T2 thermal finding: both FT50-43 cores stacked). What this file fixes is the interface:

| Item | Value | Tag |
|---|---|---|
| Cores | 2 x FT50-43 (stacked, N = 10) | plan P2 |
| Through conductor | 1 turn through both cores | EST (standard tandem match) |
| Tap ratio | about -21 dB at the TAP_HF port (N = 10 gives -20 dB plus load) | SIM (`RESULTS.md` section 3, "HF tap -21 dB @ 144") |
| Interface nets | `ANT_HF`, `RADIO_HF` (through line), `TAP_HF` (to the diplexer LPF or `R_BYP_HF`), `FWD_HF` (to the HF detector); the reverse port is `TAP_HF` itself (REV footprint, DNP) | |
| Insertion loss | 0.10-0.16 dB over 1.8-54 MHz measured on rev 0.6 | measured, plan |
| At 450 MHz | 0.26 dB nominal / range 0.13-0.71 dB, 2.9 dB bound if the ferrite is a lossy sleeve | EST (`RESULTS.md` section 5) |

Do not fit anything new on the through line. The 450 MHz behaviour is an open question (Q2) that matters for D1 only.

## 5. VU strip: coupled microstrip, bridge caps, termination

### 5.1 Geometry (plan P3, review of 2026-12-01)

| Parameter | Value | Tag |
|---|---|---|
| Stack | JLC 4-layer, L1 microstrip over unbroken L2 ground, soldermask over everything | plan |
| Line width (each line) | 0.337 mm (50 ohm) | SIM (plan P3) |
| Gap | 0.40 mm | SIM (plan P3, review) |
| Coupled length | about 50 mm | SIM (plan P3) |
| Coupling | -30 dB at 144 MHz, about -21.5 dB at 420-450 MHz, loss 0.05-0.15 dB | SIM |
| Directivity | about 30 dB nominal ideal line; design for 25 dB typical, 20 dB worst; 8-11 dB without bridge caps | SIM |
| Sensitivity | null is very sensitive to line impedance and prepreg height | SIM (review) |
| Bridge caps | 0.2 pF C0G nominal per end, trim pads 0.1 / 0.2 / 0.3 pF, placed at the physical ends of the parallel run, each bridging L1(through) to L2(tap) | SIM / plan |
| Termination | 49.9 ohm 2512 at the tap's RADIO-end port, with a copper cut-out in L2 under the pads | SIM |
| Test coupon | 50 ohm line, w = 0.34 mm, 30-40 mm long, SMA both ends, same stack; for NanoVNA line-Z check | plan |

Port assignment (backward-wave coupler):
* Tap line end at the **RADIO end** = forward coupled port: net `FWD_VU`. It sits on the 49.9 ohm 2512 termination (`R_TERM_VU`); the detector taps this node.
* Tap line end at the **ANT end** = receive/reflected port: net `TAP_VU`, to the diplexer HPF. This is the port that sees the received signal and also the reflected TX (levels: section 10.2).

### 5.2 Parts

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| C_BR1A, C_BR1B, C_BR1C | 0.1 / 0.2 / 0.3 pF C0G, >= 200 V, +-0.05 pF | 0402 (0.5 mm) | Murata GJM1555C2E series (e.g. GJM1555C2ER20WB01 for 0.2 pF) | TBD | EST part naming; verify voltage and tolerance. Default fit: C_BR1B only |
| C_BR2A, C_BR2B, C_BR2C | same at the other end | 0402 | same | TBD | |
| R_TERM_VU | 49.9 ohm 1 % 1 W | 2512 (3.2 mm) | Yageo RC2512FK-0749R9L class | TBD | tap power at 100 W = 0.1 W, margin 10 x [SIM, plan] |
| J_ANT_VU, J_RADIO_VU | SMA edge launch | THT (board edge) | BWSMA-KE-P001 | C496550 [DIST (plan P11)] | plan P11 |

### 5.3 Net list

| Net | Members |
|---|---|
| `ANT_VU` | J_ANT_VU centre, L1 line end A |
| `RADIO_VU` | J_RADIO_VU centre, L1 line end B (D1: `R_LINK` to `ANT_HF`) |
| `FWD_VU` | tap line end at B side, R_TERM_VU.1, VU detector input |
| `TAP_VU` | tap line end at A side, diplexer HPF input |
| `GND` | R_TERM_VU.2, all return paths |

## 6. Diplexer (plan P13)

| Branch | Topology | Values | Tag |
|---|---|---|---|
| LPF | series L_LP1 - node a (shunt C_LP1 to GND) - series L_LP2 - node b (shunt C_LP2) - series L_LP3 | L 150 / 220 / 150 nH, C 68 / 68 pF | SIM |
| HPF | series C_HP1 - node c (shunt L_HP1) - series C_HP2 - node d (shunt L_HP2) - series C_HP3 | C 24 / 15 / 24 pF, L 47 / 47 nH | SIM |
| Performance | IL <= 0.45 dB (HF), <= 0.39 dB (VU), >= 43 dB between branches, wire-wound 0603 inductors | SIM | |
| FM broadcast | HPF gives only 2-9 dB at 88-108 MHz | SIM | footprint `FM_NOTCH` below |

Common port `DIPLEX_OUT` goes to `RF3_IN` (section 9). `LPF in` = `TAP_HF`, `HPF in` = `TAP_VU`.

Parts (all 0603, wire-wound L, C0G):

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| L_LP1, L_LP3 | 150 nH, Q > 40 at 100 MHz | 0603 (0.8 mm) | Murata LQW18AN series / Coilcraft 0603CS (e.g. LQW18ANR15G00D) | TBD | EST naming. SRF > 800 MHz needed (150 nH is the stressed part) |
| L_LP2 | 220 nH | 0603 | same family | TBD | SRF check at 450 MHz |
| C_LP1, C_LP2 | 68 pF C0G 50 V | 0402 | generic | TBD | |
| C_HP1, C_HP3 | 24 pF C0G | 0402 | generic | TBD | |
| C_HP2 | 15 pF C0G | 0402 | generic | TBD | |
| L_HP1, L_HP2 | 47 nH | 0603 | same family | TBD | |
| `R_BYP_HF`, `R_BYP_VU` | 0 ohm | 0402 | generic | TBD | single-strip variants |

`FM_NOTCH` (DNP): series L 100 nH + C 27 pF to GND at `RF3_IN`; resonance 1/(2 pi sqrt(LC)) = 96.9 MHz [EST]. At 144 MHz the shunt branch is +49 ohm inductive, which costs about 1.2 dB, so fit only if FM breakover is seen on the bench (Q10).

## 7. Dual FWD detectors (HF and VU)

### 7.1 Circuits (from SIM, `RESULTS.md` section 3)

VU detector (strip VU, tap node `FWD_VU`):

```
FWD_VU --R_S_VU 2.2k--+-- N_VU --D_VU1 HSMS-2850 (anode N, cathode OUT_VU)
                       |                         |
              D_VC1/D_VC2 HSMS-2860          C_O_VU 100 pF  R_O_VU 100 k  to GND
              antiparallel N -> GND
```

HF detector: identical, plus **R2 510 ohm from N_HF to GND** (divider 0.19) to target 0.5 W (see updated section 8.4 for actual thresholds); the HF tap is 9 dB hotter [SIM].

Reverse-stress check on the idle detector: its output is the active detector's output only if the nodes are tied (they are not, see A2).

### 7.2 Numbers

| Quantity | Value | Tag |
|---|---|---|
| Trip power, VU | about 0.50 W at 144, 0.42-0.43 W at 430/450 MHz | SIM |
| Vout VU at 0.2 / 0.5 / 1 / 5 / 100 W (144 MHz) | 32 / 64 / 96 / 159 / 223 mV | SIM |
| Vout VU at 450 MHz | 36 / 70 / 103 / 163 / 226 mV | SIM |
| Vout HF at 0.2 / 0.5 / 1 / 100 W | 32 / 64 / 100 / 273 mV | SIM |
| HSMS-2860 abs. max reverse | 4 V; peak reverse in this circuit 0.5-0.6 V at 100 W | DS Avago / SIM |
| Detector time constants | attack about 0.2 us, release about 10 us | SIM |
| Vf tempco | -1.5 to -2 mV/K -> a few dB trip shift over temperature | SIM (not modelled) |
| HF at 450 MHz: parasitic coupling | HF detector may trip by itself on a 70 cm transmission (+3.4 dBm nominal vs trip +5.9 dBm; high case +11 dBm) | SIM (section 5) |

### 7.3 ADC gain stage

Outputs to the MCU ADC need gain (223-273 mV at 100 W against a 3.3 V full scale).

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U_ADC1 | dual rail-to-rail op-amp, 3.3 V | SOIC-8, narrow 3.9 mm body | TI TLV9002IDR (candidate) | TBD | EST, check input common mode at 0 V and offset; MCP6002 equivalent |
| R_F1, R_F2 | 9.1 k 1 % | 0402 | generic | TBD | gain 1 + 9.1/1 = 10.1 [calc] |
| R_G1, R_G2 | 1.0 k 1 % | 0402 | generic | TBD | |
| R_A1, R_A2 | 1 k | 0402 | generic | TBD | series to ADC pin |
| C_A1, C_A2 | 1 nF C0G | 0402 | generic | TBD | |

Results: VU 100 W: 223 mV x 10.1 = 2.25 V; HF 100 W: 273 mV x 10.1 = 2.76 V; both below 3.3 V with at least 0.5 V headroom [calc]. Offset (EST 0.4-1.6 mV) x 10.1 gives 4-16 mV at the output, i.e. under 2.5 % of the 0.64 V trip level.

Net list: `OUT_HF` -> U_ADC1A.+IN, `OUT_VU` -> U_ADC1B.+IN; `FWD_HF_ADC` (PA4), `FWD_VU_ADC` (PA7). The comparator inputs go to `OUT_HF`/`OUT_VU` directly (not through the op-amp).

### 7.4 Parts (detectors)

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| D_HF1, D_VU1 | HSMS-2850 Schottky detector | SOT-23 (body 1.3 mm) | Broadcom HSMS-2850 | TBD | no LCSC listing found; JLC consigned part or Mouser/DigiKey |
| D_HC1+D_HC2, D_VC1+D_VC2 | HSMS-2860 pair wired antiparallel | SOT-143 HSMS-2865 or SOT-363 HSMS-286K (body 1.25-1.3 mm) | Broadcom HSMS-2865 / HSMS-286K | TBD | HSMS-2862 is a SERIES pair: wrong. Check pin map of the chosen package before routing |
| R_S_HF, R_S_VU | 2.2 k 1 % | 0603 | generic | TBD | |
| R2_HF | 510 1 % | 0603 | generic | TBD | HF only |
| C_O_HF, C_O_VU | 100 pF C0G | 0402 | generic | TBD | |
| R_O_HF, R_O_VU | 100 k 1 % | 0402 | generic | TBD | |
| R_TIE | 0 ohm | 0402 | generic | TBD | DNP |

BAT85 is not used on any RF path: it is unusable above about 100 MHz [SIM, plan P8].

## 8. Comparator, AND, override, LEDs (safety path)

### 8.1 Why this differs from the plan text

See A2. Per-detector comparators and a digital AND give per-band flags to the MCU, no analog OR loss, and the same hardware-only override.

### 8.2 Parts

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U_CMP | dual comparator, push-pull, 2.7-5.5 V, input range to GND | VSSOP-8 (3.0 mm) or SOIC-8 narrow | TI TLV3202 (candidate; rev 0.6 part unknown, A0) | TBD | EST: about 40 ns, no hysteresis; verify |
| U_AND | 3-input AND, 3.3 V | SOT-23-6 (1.6 mm) | TI SN74LVC1G11DBV | TBD | EST; powered from `3V3D` |
| D_OVR | BAT54C common-cathode pair | SOT-23 (1.3 mm) | Nexperia BAT54C,215 | C37704 [DIST(2026-12-07)] | also Diodes BAT54C-7-F C134405 |
| R_REF1 | 49.9 k 1 % | 0402 | generic | TBD | |
| R_REF2 | 1.0 k 1 % | 0402 | generic | TBD | `V_REF` = 64.8 mV unloaded only [calc], see 8.4 |
| C_REF | 100 nF | 0402 | generic | TBD | |
| R_HYS1, R_HYS2 | 1 M | 0402 | generic | TBD | positive feedback, about 3 mV [calc, below] |
| R_OV1, R_OV2 | 2.2 k | 0402 | generic | TBD | MCU series resistors on CTL lines |
| R_PD1, R_PD2 | 100 k | 0402 | generic | TBD | CTL pull-downs |
| R_PU_PTT | 10 k | 0402 | generic | TBD | |
| LED_TX | red, Vf about 2.0 V | 0603 (0.8 mm) | generic | TBD | EST: lit when `CMP_N` low (TX isolate) |
| R_LED_TX | 680 ohm | 0402 | generic | TBD | (3.3 - 2.0)/680 = 1.9 mA [calc] |
| LED_ST | green | 0603 | generic | TBD | `LED_ST` GPIO |
| R_LED_ST | 1 k | 0402 | generic | TBD | |

### 8.3 Pin-to-net

U_CMP (VSSOP-8 / SOIC-8, assumed standard dual-comparator pinout; verify with the DS): pin 1 OUT_A -> `CMP_HF_N`; 2 IN-_A -> `OUT_HF`; 3 IN+_A -> `V_REF_HF`; 4 V- -> GND; 5 IN+_B -> `V_REF_VU`; 6 IN-_B -> `OUT_VU`; 7 OUT_B -> `CMP_VU_N`; 8 V+ -> `3V3D`. Output goes low when the detector exceeds the reference (inverting configuration), so low = TX.

U_AND (SOT-23-6): inputs `CMP_HF_N`, `CMP_VU_N`, `PTT_N`; output `CMP_N`; VCC `3V3D`, GND. `CMP_N` = low if any input is low.

Reference nets: `V_REF_HF` = `V_REF_VU` = node of R_REF1/R_REF2; each comparator + input also gets R_HYS from its own output.

Unfitted half (single-strip variants): the unused comparator `OUT_x` net is tied to GND by a 0 ohm (`R_NC_HF`/`R_NC_VU`, DNP in dual variants), so its output stays high.

### 8.4 Numbers

* [SIM] The captured circuit uses two MCP6561s. With 3.3 V ideal high outputs, each feedback path adds 1.001 Mohm from 3.3 V to TP701. The unloaded divider is 64.83 mV. TP701 settles at 71.16 mV in RX and R703/R704 raise both comparator pins to 74.38 mV. Both paths remain fitted on single-band builds.
* [SIM] One output going low drops its local reference immediately by 3.30 mV. With C701 at 100 nF the shared reference relaxes with a 97.84 us time constant. The active pin settles at 67.86 mV. This excludes comparator offset and internal hysteresis. See the [detector check](../../sim/vu/skyworks/REV07.md) before setting R702 or accepting a trip-power target.
* Why not one shared node: with both D1 cathodes tied, both detector outputs are equal, so per-band ADC data is lost. A real diode OR costs one Vf (200-350 mV at 1 mA, 100+ mV at uA currents) against a 64 mV signal [SIM], so an extra OR diode is not possible; a resistive OR with 10 k each loses 0.7 dB and cross-feeds 17 % into the idle ADC node [calc]. The AND of two comparators costs nothing.

### 8.5 Override network

```
MCU PA1 --R_OV1 2.2k--+--> CTL1 --> PE42540 V2   (R_PD1 100k to GND)
                      |
             D_OVR.A1 (anode)   BAT54C common cathode (pin 3) --> CMP_N
MCU PA2 --R_OV2 2.2k--+--> CTL2 --> PE42540 V1   (R_PD2 100k to GND)
                      |
             D_OVR.A2 (anode)
```

If `CMP_N` is low, the diode conducts and pulls `CTL1` and `CTL2` to about Vf + V_OL: MCU current (3.3 - 0.3)/2.2k = 1.4 mA, Vf about 0.3 V [DS-typical BAT54, EST] -> CTL about 0.35 V [calc]. The PE42540 logic-low limit must be at least 0.35 V; the datasheet was not re-read in this session (A5), so verify V_IL(max) (open question Q9). Both control lines low = RF1 (49.9 ohm isolate).

### 8.6 Invariant check (blank MCU)

With no firmware: MCU pins are Hi-Z -> `CTL1/CTL2` pulled low by R_PD1/R_PD2 -> RF1 (isolate). `CMP_N` generated by the comparators, AND gate and `3V3D` only. `CMP_N` low additionally clamps CTL low via D_OVR even if a faulty MCU drives them high. Nothing in the TX-protect path needs the MCU. PASS by construction (EST until bench).

### 8.7 PTT/SEND input (optional)

`PTT_N`: pad `J_PTT` (2-pin, pitch 2.54): pin 1 `PTT_IN`, pin 2 GND. `PTT_IN` -> R 47 k -> `PTT_N` node, with R_PU_PTT 10 k to `3V3D`, two clamp diodes (one BAT54C, anode/cathode wired as a rail clamp: cathode side to `3V3D`, anode side to GND) from `PTT_N` to the rails [EST]. Radio SEND is open-collector to GND (low = TX), up to about 13 V [EST], hence the 47 k + clamp. `PTT_N` is the third AND input, so SEND forces isolation like a detector trip. Unplugged: pulled high = RX.

### 8.8 LEDs

* `LED_TX`: anode through R_LED_TX to `3V3D`, cathode to `CMP_N` (U_AND sinks about 1.9 mA, within its output rating [EST]). Lights on TX-isolate without MCU.
* `LED_ST`: PC10, cathode to GND through R_LED_ST. Rev 0.6 had two LEDs (A0); these two replace them.

## 9. PE42540 SP4T and its control

### 9.1 Parts

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U_SW | SP4T RF switch, 9 kHz-8 GHz | QFN (4 x 4 mm), exposed pad | pSemi PE42540G-Z | C17553633 [DIST(2026-12-07), 83 in stock per TODO] | unselected-port limit +20 dBm abs. max [SIM]; IL about 0.65 dB, isolation about 80 dB at 450 MHz [SIM] |
| R_RF1, R_RF4 | 49.9 ohm 1 % | 0603 | generic | TBD | |
| C_DB2 | 10 nF C0G (footprint) | 0402 | generic | TBD | RF2 DC block, DNP by default; RF3 and RFC are DC-free by design (HF tap is transformer-coupled, VU tap sits behind the HPF series caps, LPF branch has no DC source) |

### 9.2 Pin-to-net (functions, A5)

| Function | Net |
|---|---|
| RFC | `RXOUT_RAW` (to the LNA/bypass network, section 11) |
| RF1 | `ISO50` -> R_RF1 49.9 ohm -> GND |
| RF2 | `RXANT_SW` -> `J_RXANT` (through R_RXA 0 ohm, protection pads) |
| RF3 | `RF3_CL` = diplexer output after the clamp |
| RF4 | R_RF4 49.9 ohm -> GND (second isolate, A1) |
| V1 | `CTL2` |
| V2 | `CTL1` |
| VDD | `3V3D` + 100 nF (decoupling per DS, value EST) |
| GND, exposed pad | GND, via array |

Truth table: (CTL1,CTL2) = 00 -> RF1 isolate; 01 -> RF2 RX ANT; 10 -> RF3 TAP; 11 -> RF4 (never used). Mapping from the rev 0.6 firmware: PA1 CTL1 = V2 selects RF3, PA2 CTL2 = V1 selects RF2; both low = RF1.

### 9.3 RF3 clamp (plan P12)

`D_RF3A`, `D_RF3B`: HSMS-286x antiparallel pair (HSMS-2865 / 286K) from `RF3_IN` to GND, placed at the switch pin. The pair must hold the node at or below +20 dBm (PE42540 abs max) with a +29 dBm reflected tap [SIM: the pair passes +16 dBm at +28 dBm input]. The SIM open item (clamp level at +29 dBm) is still open. Package choice same as 7.4. LCSC TBD.

### 9.4 RX ANT path

`J_RXANT` (SMA) -> `R_RXA` (0 ohm 0402) -> `RXANT_SW` -> RF2. Optional (DNP): antiparallel HSMS-286x pair from `RXANT_SW` to GND for ESD / overload; ESD per IEC 61000-4-2 is not covered by this pair.

## 10. Fail-safe SDR port (plan P8)

### 10.1 Topology

```
RXOUT --- (R_FS 0 ohm) ---+--- relay COM ---- NC to GND (<=5 nH path)
                          |
                          +--- D_FS1/D_FS2 HSMS-286x antiparallel to GND
                          |
                          +--- J_SDR (no DC block: the SDR input is assumed DC-blocked; add 0402 0 ohm pad `R_FS2`)
```

The relay shunt and the diode pair sit at the SMA. The relay is normally closed to ground (NC contact to GND, COM on the RF line): unpowered = SDR port shorted to ground. Coil energised -> contact opens -> SDR live.

### 10.2 Levels reaching the SDR port without protection (SIM)

HF +23..+29 dBm; 144 MHz +14..+20 dBm; 450 MHz +21..+27.5 dBm. The unpowered PE42540 leaks about -37 dB (up to about +7 dBm at 100 W, SWR 3) [SIM, bring-up 2026-11-05]. Relay shunt at <= 5 nH: -50 dB @ 1.8, -23 @ 54, -15 @ 144, -6 @ 450 MHz [SIM], so at 450 MHz the diode pair does the work (passes +16 dBm at +28 dBm in [SIM]). Total SDR-port stress is therefore: below about +16 dBm at the SMA at worst, which exceeds most SDR front-ends (RSPdx abs max about +10 dBm, EST): the clamp is protection against damage, not isolation. Open question Q8.

### 10.3 Parts

| Ref | Value | Package | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| K1 | signal relay, DPDT halves paralleled, 5 V coil, <= 5 nH path | THT/SMD | Omron G6K-2F-Y DC5 (candidate, not verified) | TBD | EST: coil about 36 mA; verify contact inductance and capacitance |
| D_K1 | flyback diode | SOD-323 (1.3 mm) | 1N4148WS class | TBD | |
| Q_K1 | N-MOSFET | SOT-23 (1.3 mm) | 2N7002 | TBD | |
| R_K_D | 1 M | 0402 | generic | TBD | delay resistor |
| C_K_D | 220 nF | 0402 | generic | TBD | tau = 0.22 s [calc] |
| R_K_G | 100 k | 0402 | generic | TBD | gate pull-down |
| R_K_M | 1 k | 0402 | generic | TBD | `RLY_CLOSE` series |
| D_FS1/D_FS2 | HSMS-286x antiparallel pair | SOT-143 / SOT-363 | HSMS-2865 / 286K | TBD | same as 7.4 |
| R_FS | 0 ohm | 0402 | generic | TBD | |
| J_SDR | SMA | board edge | BWSMA-KE-P001 | C496550 | |

### 10.4 Relay drive net list

* Net `RLY_G`: R_K_D from `+5V`, C_K_D to GND, gate of Q_K1, R_K_G to GND, R_K_M from PA3 (`RLY_CLOSE`, open-drain low = close the relay).
* Q_K1 drain -> K1 coil -, coil + -> `+5V`, D_K1 across the coil.
* Power-on: gate rises with tau 0.22 s, coil energises, shunt opens after about 0.2-0.3 s [calc]. MCU may close the shunt at any time.
* A blank MCU leaves `RLY_CLOSE` open, so the relay opens after the delay. The TX-isolation invariant (section 8.6) does not depend on the relay.

## 11. LNA with bypass after the switch (L8)

### 11.1 Decision and justification

| Quantity | Value | Tag |
|---|---|---|
| Tap loss | 21 dB (HF), 30 dB at 144 MHz, 21.5 dB at 450 MHz | SIM |
| System NF at the antenna without LNA | about 46 dB | EST (cascade) |
| System NF with a 20 dB-gain LNA | about 28 dB | EST |
| LNA NF 2 dB vs 3.5 dB | difference < 1 dB at system level behind a 21 dB tap | EST (cascade) |
| Therefore | gain about 15-20 dB and linearity (OIP3, P1dB) matter, NF does not | |
| Default state per band | bypass on 80/40/20 m (plan L8) and, by extension, 160/60/30 m; LNA on for 15 m and up through 450 MHz (15/10/6 m and VHF/UHF per L8; 17/12 m proposed on). User override | plan L8 / EST |

Pick: **Mini-Circuits ERA-3SM+ class Darlington gain block** (DC-3 GHz, Vd about 3.4 V, about 35 mA, gain 20-22 dB) **[EST: values from memory; the datasheet was not fetched; verify before ordering]**. Reasons: runs from the 5 V rail through one resistor, no constant-current source; moderate gain; low current (about 35 mA).

Datasheet-verified alternative (kept as the fallback): **Mini-Circuits GALI-74+** (DC-1 GHz, gain 25.1 dB at 100 MHz, NF 2.7 dB, OIP3 +38 dBm, P1dB +19.2 dBm, Vd 4.3-4.8-5.3 V, 80 mA, abs max 130 mA, max input +10 dBm, SOT-89 DF782; LCSC C879860) [DS Rev E; DIST(2026-12-07)]. Needs: 80 mA from 5 V with a constant-current bias (Vd must be 4.3-5.3 V, so a resistor alone from 5 V leaves no regulation), a 10 dB attenuator after it (25 dB gain), and 400 mW dissipation. GALI-84+ (5.4-6.2 V, 100 mA) is not used.

### 11.2 Parts and nets (ERA-3SM+ variant)

| Ref | Value | Package (body width) | Mfr P/N | LCSC | Note |
|---|---|---|---|---|---|
| U_LNA | gain block | SOT-89 (body 2.5 mm) | Mini-Circuits ERA-3SM+ | TBD | EST |
| R_LNA | 47 ohm 1 % 0.25 W | 0805 | generic | TBD | (5.0 - 3.4)/35 mA = 45.7 ohm -> 47 ohm [calc] |
| L_LNA | 1 uH + 100 nH series choke, SRF > 500 MHz | 0603 | Murata LQW18AN class | TBD | from 21 MHz upward only |
| C_LNA_IN/OUT | 1 nF C0G | 0402 | generic | TBD | DC blocks |
| SW_A, SW_B | SPDT RF switches, DC-1 GHz, 2.7-3.6 V, IL <= 0.5 dB at 450 MHz | SC-70-6 / DFN | candidate class: pSemi PE4259 or PE42422 | TBD | EST, **no verified candidate found**; must pass 1.8 MHz in the bypass state |
| R_NOLNA | 0 ohm | 0402 | generic | TBD | Switch product: `RXOUT_RAW` -> `RXOUT` directly, no LNA/switches |

Nets: `RXOUT_RAW` -> SW_A.RFC; SW_A.RF1 -> C_LNA_IN -> U_LNA.IN; U_LNA.OUT -> C_LNA_OUT -> SW_B.RF1; SW_A.RF2 -> bypass line -> SW_B.RF2; SW_B.RFC -> `RXOUT`. Controls `LNA_EN` (PC7) and `BYP_SEL` (PA15) drive SW_A and SW_B in parallel via a 1k series resistor each, with a 100 k pull-down so that the default (blank MCU) is bypass. LNA bias via R_LNA from `+5V_RF`, on only when `LNA_EN` is high (P-MOSFET high-side `Q_LNA`, TBD).

## 12. `J_LITE` header and `J_LITE_RF`

2 x 12, 2.54 mm, shrouded on the main board (board-to-board to the daughterboard). `J_LITE_RF`: U.FL on the main board, 1.13 mm micro-coax to the daughterboard.

| Pin | Net | Pin | Net |
|---|---|---|---|
| 1 | `+5V_L` | 2 | `+5V_L` |
| 3 | GND | 4 | GND |
| 5 | `3V3A` | 6 | `3V3A` |
| 7 | `3V3D` | 8 | GND |
| 9 | `ADC_CLK` | 10 | GND |
| 11 | `ADC_D0` | 12 | GND |
| 13 | `ADC_D1` | 14 | `ADC_CS` |
| 15 | `I2C_SCL` | 16 | `I2C_SDA` |
| 17 | `LPF_S0` | 18 | `LPF_S1` |
| 19 | `LNA_EN_LITE` (spare, same as `LNA_EN`) | 20 | `LO_DIRECT` |
| 21 | `CAL_EN` | 22 | `ADC_PDN` |
| 23 | `LITE_ID` | 24 | GND |

Notes: every signal pin has a GND neighbour (pins 10, 12). `ADC_CLK` and `ADC_D0` carry 24.576 MHz-class edges in AK mode: route as 33 ohm series-terminated 50 ohm traces, length-matched with `ADC_D1`. `3V3D` is on the header only as a logic-level reference for the daughterboard (I2C pull-ups are on the main board). `LITE_ID` (PC2) reads a resistor to GND on the daughterboard: 10 k = Lite (AK5552), 22 k = Lite-Wide (AD7380), open = absent [EST].

## 13. REV detector footprint (DNP, L12)

Footprint copy of the HF detector (7.1, with divider) fed from `TAP_HF` (the reverse port of the tandem match); output `OUT_REV_HF` -> `REV_HF_ADC` (PC0). A third op-amp section (second `TLV9002`, DNP) provides the x10. The VU strip has no separate reverse port (its ANT-end port is also the RX tap, 5.1), so VU SWR needs a different tap (open question Q14).

## 14. Test points and the 50 ohm coupon

| TP | Net | Reason |
|---|---|---|
| TP1 | `3V3D` | |
| TP2 | `3V3A` | |
| TP3 | `+5V` | |
| TP4 | `OUT_HF` | detector bench |
| TP5 | `OUT_VU` | |
| TP6 | `V_REF` | |
| TP7 | `CMP_N` | |
| TP8 | `CTL1` | |
| TP9 | `CTL2` | |
| TP10 | `RLY_G` | |
| TP11 | `RXOUT` | |
| TP12 | `RF3_IN` | RF probe pad |
| TP13 | `ADC_CLK` | |
| TP14 | GND (x3) | |
| `TP_BOOT0`, `TP_BOOT1`, `UART_TX/RX`, `MCO` | | |

50 ohm coupon (outside the board outline or on a breakaway tab): w = 0.34 mm, 30-40 mm, SMA both ends, same stack; NanoVNA S11/S21 check of the JLC stack Z0 before trimming the coupler.

## 15. Variant fitting summary by reference group

See 0.3. The rule used for capture: build one schematic with all parts, use KiCad variant fields (`DNP_HF`, `DNP_VU`, `DNP_D4`, `DNP_D1`, `DNP_LITE`) on the reference groups: strip HF (T1/T2, detector HF), strip VU (caps, R_TERM_VU, detector VU), diplexer (6), `R_BYP_*`, `R_LINK`, SMA pairs, LNA (11), header (12), PTT (8.7), REV (13).

## 16. Lite-side interface summary (see the daughterboard file for the other half)

| Main-board net | Daughterboard use |
|---|---|
| `LITE_RF` (U.FL) | input to the 6 dB pad and the LPF bank |
| `ADC_CLK`, `ADC_D0`, `ADC_D1`, `ADC_CS`, `ADC_PDN` | ADC link |
| `I2C_SCL/SDA` | Si5351 (0x60), AK5552 control (I2C mode), TCXO/XO enables |
| `LPF_S0/S1` | LPF bank select and QSD phase select are separate on the daughterboard: `LPF_S0/S1` select the bank only |
| `LO_DIRECT`, `CAL_EN` | LO path select, calibration tone switch |
| `+5V_L`, `3V3A`, `3V3D`, GND | supplies |

## 17. Open questions (need bench or rev 0.6 files)

| # | Question | How to close |
|---|---|---|
| Q1 | rev 0.6 netlist: comparator part, LEDs, HF strip details, PE42540 pins differ from A0/A5? | read the rev 0.6 KiCad repo and replace proposals |
| Q2 | HF strip at 450 MHz (nominal 0.26 dB, bound 2.9 dB, D1 variant only) and tap leakage into the HF detector | NanoVNA-H S21/S11 1.8-450 MHz on rev 0.6, plan phase 2 |
| Q3 | Si5351 at 216 MHz (Lite side, see daughterboard file) | `tools/pico/si5351_test.py` |
| Q4 | QSD breadboard: image rejection, droop, harmonic response | breadboard (daughterboard file) |
| Q5 | AK5552 at 384 kHz and SPI-slave capture at 24.576 MHz BICK on CH32V305 | dev board test (TODO item) |
| Q6 | RB (32 kB SRAM) vs RC (64 kB) | firmware buffer budget |
| Q7 | HSMS-2850/2860/286x not on LCSC: consigned parts and JLC process | procurement |
| Q8 | SDR-port stress: fail-safe passes up to about +16 dBm at 450 MHz; accept or add a pad | decide with SDR abs max |
| Q9 | PE42540 V_IL max vs 0.35 V from the override diode; control pin hysteresis | datasheet check |
| Q10 | FM broadcast breakover through the HPF; `FM_NOTCH` need | RSPdx plus FM signal |
| Q11 | HF vs VU comparator thresholds after Vf tempco; one V_REF or two | bench temperature sweep |
| Q12 | USB current budget, relay and LNA draw | measure |
| Q13 | USB HS with USBLC6 ESD part | eye check or drop ESD |
| Q14 | VU SWR/REV tap needs a separate coupler or the ANT-end port | later |
| Q15 | LNA part: ERA-3SM+ values unverified; bypass switch part unverified | DS fetch and sample |
| Q16 | A1: RF4 meaning; A2: hold-node deviation accepted? | coordinator |

## 18. Summary of main choices

* MCU CH32V305RBT6 (LQFP64M), rev 0.6 pins kept on PA0/PA1/PA2/PA4/PC1; USBHS on PB6/PB7; I2C on I2C2; ADC link over two SPI slaves.
* Hardware override works with a blank MCU: pull-downs + comparators + AND + BAT54C. One comparator per detector (deviation A2, flagged).
* VU strip per P3, P5, P13 with SIM numbers; HF strip copied from 0.6.
* Fail-safe: NC relay (5 nH path) plus HSMS-286x pair at the SDR SMA; RF3 clamp also HSMS-286x.
* LNA after the switch: ERA-3SM+ class (unverified, flagged) with GALI-74+ as the datasheet-verified fallback; bypass switches TBD.
* Biggest unknowns: rev 0.6 netlist, PE42540 pins and V_IL, 450 MHz HF strip, relay and LNA part verification, USB current budget.
