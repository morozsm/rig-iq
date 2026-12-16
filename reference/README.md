# Reference: datasheets and manuals

Datasheets of the parts rig-iq uses (`v1/`, the board in `kicad/`) and of the candidates for the
v2 SDR receiver (`sdr-v2/`). Fetched by `fetch_datasheets.py` on 2026-10-20; `index.json` is the
machine-readable list. Parts with an LCSC number come from the LCSC page of that exact part (the
part JLC places), so the maker matches the BOM. Re-run the script to refresh (`--force` re-downloads).

The PDFs are copyright of their manufacturers. **They are not in this public repository**: the folder is a
local cache (git-ignored). Run `python3 reference/fetch_datasheets.py` to download them; archived copies are
in the private repository rig-iq-biz (`datasheets/`). The links in the table work after the download.

| File | Part (maker) | LCSC | Used for |
|---|---|---|---|
| [v1/PE42540_SP4T-switch.pdf](v1/PE42540_SP4T-switch.pdf) | PE42540G-Z (pSemi) | C17553633 | U1 |
| [v1/MCP6561_comparator.pdf](v1/MCP6561_comparator.pdf) | MCP6561T-E/LT (MICROCHIP) | C144221 | U10 |
| [v1/CH32X035_datasheet.pdf](v1/CH32X035_datasheet.pdf) | CH32X035F7P6 (WCH) | C56121189 | U30 |
| [v1/USBLC6-2SC6_usb-esd.pdf](v1/USBLC6-2SC6_usb-esd.pdf) | USBLC6-2SC6 (ST) | C7519 | U31 |
| [v1/TPS7A2033_ldo.pdf](v1/TPS7A2033_ldo.pdf) | TPS7A2033PDBVR (TI) | C2862740 | U20 |
| [v1/XC6206P332MR_ldo-alt.pdf](v1/XC6206P332MR_ldo-alt.pdf) | XC6206P332MR-G (TOREX) | C5446 | U20 alternative |
| [v1/BAV99_diode.pdf](v1/BAV99_diode.pdf) | BAV99,215 (Nexperia) | C2500 | D1-D4 |
| [v1/BAT54S_schottky.pdf](v1/BAT54S_schottky.pdf) | BAT54S,215 (Nexperia) | C47546 | D5 |
| [v1/BAT54C_schottky.pdf](v1/BAT54C_schottky.pdf) | BAT54C (JSCJ) | C2135 | D11 |
| [v1/1N5711W_schottky.pdf](v1/1N5711W_schottky.pdf) | 1N5711W-7-F (DIODES) | C154843 | D10 |
| [v1/SMF5.0A_tvs.pdf](v1/SMF5.0A_tvs.pdf) | SMF5.0A (MDD(Microdiode Semiconductor)) | C193402 | D20 |
| [v1/R-2512-200R-1W.pdf](v1/R-2512-200R-1W.pdf) | 25121WJ0201T4E (UNI-ROYAL) | C25474 | R1-R4 |
| [v1/BWSMA-KE-P001_sma.pdf](v1/BWSMA-KE-P001_sma.pdf) | BWSMA-KE-P001 (BAT WIRELESS) | C496550 | J1-J4 |
| [v1/TYPE-C-31-M-12_usb-c.pdf](v1/TYPE-C-31-M-12_usb-c.pdf) | TYPE-C-31-M-12 (Korean Hroparts Elec) | C165948 | J6 |
| [v1/tactile-switch_boot.pdf](v1/tactile-switch_boot.pdf) | PTS810SJG250SMTRLFS (C\u0026K) | C221895 | SW1 |
| [sdr-v2/ADC3544_14b-125MSPS.pdf](sdr-v2/ADC3544_14b-125MSPS.pdf) | ADC3544 | — | ADC, option B |
| [sdr-v2/ADC354x_14b-10-65MSPS.pdf](sdr-v2/ADC354x_14b-10-65MSPS.pdf) | ADC354x | — | ADC3543 sibling |
| [sdr-v2/CH32V307_datasheet.pdf](sdr-v2/CH32V307_datasheet.pdf) | CH32V307VCT6 (WCH) | C2943979 | MCU, DVP + USB HS |
| [sdr-v2/MS5351M_clock-gen.pdf](sdr-v2/MS5351M_clock-gen.pdf) | MS5351M (Hangzhou Ruimeng Tech) | C1509083 | LO, option A |
| [sdr-v2/PCM1808_audio-adc.pdf](sdr-v2/PCM1808_audio-adc.pdf) | PCM1808PWR (TI) | C55513 | I/Q ADC, option A |
| [sdr-v2/iCE40UP5K_fpga.pdf](sdr-v2/iCE40UP5K_fpga.pdf) | ICE40UP5K-SG48I (Lattice) | C2678152 | glue, option B2 |
| [sdr-v2/FT232H_usb-fifo.pdf](sdr-v2/FT232H_usb-fifo.pdf) | FT232HL-REEL (FTDI) | C51997 | USB FIFO, option B2 |
| [sdr-v2/CTS-634-122.88MHz_xo.pdf](sdr-v2/CTS-634-122.88MHz_xo.pdf) | 634L12283C2T (CTS) | C2014652 | ADC clock candidate |
| [sdr-v2/PE4312_step-attenuator.pdf](sdr-v2/PE4312_step-attenuator.pdf) | PE4312 | — | front end |
| [sdr-v2/CH32V30x_reference-manual.pdf](sdr-v2/CH32V30x_reference-manual.pdf) | CH32V30x | — | CH32FV2x_V3xRM-EN V2.2 (mirror; WCH serves it only through its web app): DVP, USBHS |
| [sdr-v2/Si5351A-B_clock-gen.pdf](sdr-v2/Si5351A-B_clock-gen.pdf) | Si5351A-B | — | MS5351M is a drop-in; register-compatible |
| [sdr-v2/AN619_Si5351-register-map.pdf](sdr-v2/AN619_Si5351-register-map.pdf) | AN619 | — | Si5351/MS5351M register programming |

## `lite/`: Lite / Lite-Wide receiver daughterboard (`kicad/rig-iq-lite/`)

Fetched on 2026-12-07 to verify pinouts for schematic capture.

| File | Part (maker) | LCSC | Used for | Source |
|---|---|---|---|---|
| [lite/SN74CBTLV3253.pdf](lite/SN74CBTLV3253.pdf) | SN74CBTLV3253 (TI); the BOM part is Nexperia 74CBTLV3253PW,118 | C546447 | U1, U2, U15 | https://www.ti.com/lit/ds/symlink/sn74cbtlv3253.pdf |
| [lite/OPA2365.pdf](lite/OPA2365.pdf) | OPA2365AIDR (TI) | C130011 | U3, U4 | https://www.ti.com/lit/ds/symlink/opa2365.pdf |
| [lite/OPA2356.pdf](lite/OPA2356.pdf) | OPA2356AIDR (TI) | — | U3, U4 on Lite-Wide | https://www.ti.com/lit/ds/symlink/opa2356.pdf |
| [lite/TPS61023.pdf](lite/TPS61023.pdf) | TPS61023DRLR (TI) | — | U12 | https://www.ti.com/lit/ds/symlink/tps61023.pdf |
| [lite/TPS7A20.pdf](lite/TPS7A20.pdf) | TPS7A2050 / TPS7A2025 (TI) | — | U13, U14 | https://www.ti.com/lit/ds/symlink/tps7a20.pdf |
| [lite/SN74AUC2G79.pdf](lite/SN74AUC2G79.pdf) | SN74AUC2G79DCTR (TI) | C2677827 | U8 | https://www.ti.com/lit/ds/symlink/sn74auc2g79.pdf |
| [lite/SN74AUC1G04.pdf](lite/SN74AUC1G04.pdf) | SN74AUC1G04 (TI) | — | U9 | https://www.ti.com/lit/ds/symlink/sn74auc1g04.pdf |
| [lite/SN74LVC157A.pdf](lite/SN74LVC157A.pdf) | SN74LVC157APWR (TI) | — | U10 | https://www.ti.com/lit/ds/symlink/sn74lvc157a.pdf |
| [lite/SN74LVC2G157.pdf](lite/SN74LVC2G157.pdf) | SN74LVC2G157 (TI) | — | rejected for U10: single mux, not dual | https://www.ti.com/lit/ds/symlink/sn74lvc2g157.pdf |
| [lite/SN74LVC1G66.pdf](lite/SN74LVC1G66.pdf) | SN74LVC1G66DCK (TI) | — | U11 | https://www.ti.com/lit/ds/symlink/sn74lvc1g66.pdf |
| [lite/PCA9536.pdf](lite/PCA9536.pdf) | PCA9536DGKR (TI) | — | U16 | https://www.ti.com/lit/ds/symlink/pca9536.pdf |
| [lite/HSMS-286x.pdf](lite/HSMS-286x.pdf) | HSMS-2862 (Avago / Broadcom) | — | D301 (DNP, consigned) | https://www.farnell.com/datasheets/89210.pdf |
| [lite/AK5552VN.pdf](lite/AK5552VN.pdf) | AK5552VN (AKM) | C2651617 | U5 | LCSC page of C2651617 (URL in `index.json`) |
| [lite/AD7380.pdf](lite/AD7380.pdf) | AD7380BCPZ-RL7 (ADI) | C578426 | U6 | LCSC page of C578426 (URL in `index.json`) |
| [lite/SMS7621.pdf](lite/SMS7621.pdf) | SMS7621-005LF (Skyworks 200041AB) | C74287 | D301 | https://datasheet.lcsc.com/datasheet/pdf/ab827c9376e34837ba08557c65cf4bd4.pdf?productCode=C74287 |

Package drawings used for the footprints (manufacturer drawings inside the datasheets above):

* AK5552VN, p. 68 "Outline Dimensions": 7.00 x 7.00 mm, pitch 0.50, lead 0.23 x 0.40, **exposed pad 5.1 x 5.1 mm**.
* AD7380, p. 31, Figure 44 (CP-16-45): 3.00 x 3.00 mm, pitch 0.50, lead 0.25 x 0.40, **exposed pad 1.10 mm square** (1.00-1.20).

`HSMS-286x.pdf` is no longer used (D301 is now the SMS7621).

## Not here

- CH32X035 reference manual (CH32X035RM.PDF): WCH serves it only through its web app; download it by hand from
  https://www.wch-ic.com/downloads/CH32X035RM_PDF.html and add it as `v1/CH32X035_reference-manual.pdf`.
- STM32U5A5 datasheet and reference manual RM0456 (v2 MCU): st.com blocks scripted downloads
  (bot protection on curl and Python); fetch by hand and add as `sdr-v2/STM32U5A5_datasheet.pdf`
  and `sdr-v2/RM0456_STM32U5_reference-manual.pdf`:
  https://www.st.com/resource/en/datasheet/stm32u5a5zj.pdf,
  https://www.st.com/resource/en/reference_manual/rm0456-stm32u5-series-armbased-32bit-mcus-stmicroelectronics.pdf
- Toroid cores FT50-43 (T1, T2): see `docs/winding-guide-ru.md`.
- Passives (0603 R/C) and LEDs: generic, no datasheet kept.

Notes taken from these documents for the v2 receiver: `docs/sdr-v2-datasheet-notes.md`.

## rev07/ (rig-iq rev 0.7 main board)

Fetched 2026-12-07 during schematic capture; used to verify pinouts, packages and limits.

| File | Part (maker) | Source URL |
|---|---|---|
| [rev07/PE4239_spdt.pdf](rev07/PE4239_spdt.pdf) | PE4239 SPDT (pSemi) | https://www.psemi.com/pdf/datasheets/pe4239ds.pdf |
| [rev07/ERA-3SM+_mmic.pdf](rev07/ERA-3SM+_mmic.pdf) | ERA-3SM+ (Mini-Circuits) | https://www.minicircuits.com/pdfs/ERA-3SM+.pdf |
| [rev07/Mini-Circuits_WW107_case.pdf](rev07/Mini-Circuits_WW107_case.pdf) | case WW107 | https://www.minicircuits.com/case_style/WW107.pdf |
| [rev07/Mini-Circuits_PL-075_layout.pdf](rev07/Mini-Circuits_PL-075_layout.pdf) | PCB layout PL-075 | https://www.minicircuits.com/pcb/98-pl075.pdf |
| [rev07/HSMS-286x_detector-diodes.pdf](rev07/HSMS-286x_detector-diodes.pdf) | HSMS-286x (Avago/Broadcom, Farnell copy) | https://www.farnell.com/datasheets/89210.pdf |
| [rev07/HSMS-285x_zero-bias-diode.pdf](rev07/HSMS-285x_zero-bias-diode.pdf) | HSMS-285x (Agilent/Broadcom, Farnell copy) | https://www.farnell.com/datasheets/57844.pdf |
| [rev07/SN74LVC1G11_and-gate.pdf](rev07/SN74LVC1G11_and-gate.pdf) | SN74LVC1G11 (TI) | https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf |
| [rev07/TLV9002_opamp.pdf](rev07/TLV9002_opamp.pdf) | TLV9002 (TI) | https://www.ti.com/lit/ds/symlink/tlv9002.pdf |
| [rev07/G6K_relay.pdf](rev07/G6K_relay.pdf) | G6K-2F-Y (Omron) | https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf |
| [rev07/AO3401A_pmos.pdf](rev07/AO3401A_pmos.pdf) | AO3401A (AOS) | https://www.aosmd.com/pdfs/datasheet/AO3401A.pdf |
| [rev07/SN74LVC2G08_dual-and.pdf](rev07/SN74LVC2G08_dual-and.pdf) | SN74LVC2G08 (TI), override gate | https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf |
| [rev07/SN74LVC1G97_configurable-gate.pdf](rev07/SN74LVC1G97_configurable-gate.pdf) | SN74LVC1G97 (TI), hold-off gate | https://www.ti.com/lit/ds/symlink/sn74lvc1g97.pdf |
| [rev07/BAT54WS_diodes.pdf](rev07/BAT54WS_diodes.pdf) | BAT54WS-7-F (Diodes Inc.), hold-off diode | https://www.diodes.com/datasheet/download/BAT54WS.pdf |
| [rev07/SMS7621_SMS7630_skyworks.pdf](rev07/SMS7621_SMS7630_skyworks.pdf) | SMS7621 / SMS7630 (Skyworks 200041AB) | LCSC datasheet of C74287, copied from `sim/vu/skyworks/ref/` |
| [rev07/BAT15-03W_infineon.pdf](rev07/BAT15-03W_infineon.pdf) | BAT15-03W (Infineon), clamps | copied from `sim/vu/skyworks/ref/` |

The Omron G6K sheet (`rev07/G6K_relay.pdf`, pages 6-7) gives the K1001 pin map and coil polarity. The HSMS
sheets are no longer used by the schematic.

The PE42540, MCP6561, TPS7A2033 (`v1/`) and CH32V30x (`sdr-v2/CH32V307_datasheet.pdf`) documents
already here were used as well.
