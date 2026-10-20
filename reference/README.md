# Reference: datasheets and manuals

Datasheets of the parts rig-iq uses (`v1/`, the board in `kicad/`) and of the candidates for the
v2 SDR receiver (`sdr-v2/`). Fetched by `fetch_datasheets.py` on 2026-10-20; `index.json` is the
machine-readable list. Parts with an LCSC number come from the LCSC page of that exact part (the
part JLC places), so the maker matches the BOM. Re-run the script to refresh (`--force` re-downloads).

The PDFs are copyright of their manufacturers and are kept here as engineering reference only.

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
