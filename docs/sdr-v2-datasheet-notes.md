# v2 SDR receiver: notes from the datasheets (2026-10-20)

Option B of `claude/rig-iq-sdr-options.md` (project doc): TI ADC3544 with its on-chip DDC, a
USB 2.0 HS bridge, RigStation as host through an own SoapySDR module. Sources are in
`reference/sdr-v2/`; section and table numbers below refer to them.

## ADC3544 (SBASA45, Dec 2022)

- 14 bit, 125 MS/s, single 1.8 V supply, 40-WQFN 5 × 5 mm. Input full scale 2.25 Vpp differential,
  common mode 0.95 V (VCM pin, external DC bias required). Absolute maximum on AIN/CLK pins:
  −0.3 V to min(2.1 V, AVDD + 0.3 V): the front end must clip below this.
- Clock: differential CLKP/M (single-ended supported via register 0x11, at reduced performance).
  Aperture jitter 230 fs.
- DDC (§8.3.4): complex decimation by 2/4/8/16/32 with a 32-bit NCO; real decimation (low pass only)
  as an alternative. Filter pass band ≈ 80 % of the output rate, stop band ≥ 85 dB, 20-bit internal
  arithmetic, output truncated to 14/16/18/20 bit by the output formatter (Table 8-2).
- Useful settings at 125 MS/s (Table 8-2):

  | Complex decimation | Output rate | Usable bandwidth | Bytes/s at 16-bit I + Q |
  |---|---|---|---|
  | /16 | 7.8125 MS/s | 6.25 MHz | 31.25 MB/s |
  | /32 | 3.90625 MS/s | 3.125 MHz | 15.625 MB/s |

- Complex mixing costs 6 dB; register 0x26 MIX GAIN adds it back. A new NCO frequency only takes
  effect after toggling MIX RES (0x26 bit 5) or the SYNC pin (§8.3.4.3, §8.3.4.5).
  NCO word = f_NCO × 2^32 / F_S (negative frequencies: (f_NCO + F_S) × 2^32 / F_S).
- FS/4 mixing (0x26 bit 4): the complex result is sent as a real stream at twice the rate, centred at
  F_out/4 (§8.3.4.2).

### Output interface with decimation (§8.3.4.6, the deciding point)

- Parallel CMOS with complex decimation is **DDR only**: 16 bits wide, I on one DCLK edge, Q on the
  other (Figure 8-30). DCLK = F_S × 2 / N: 7.8125 MHz at /32, 15.625 MHz at /16 (Table 8-3).
  Parallel SDR exists only for real decimation (Table 8-4). Parallel output is limited to 16 bit.
- Serial CMOS with complex decimation, 16 bit: 2-wire lanes run at F_S × 2 × 16 / 2 / N =
  62.5 Mb/s per lane at /32 with DCLK 31.25 MHz on both edges (Table 8-5); 1-wire doubles that.
- Configuration order (Table 8-10, example in §8.3.5.6.1): bit mapper 0x07, e-fuse load 0x13,
  buffer power-down 0x0A–0x0C, FCLK 0x18/0x19/0x1F/0x20–0x22, resolution 0x1B, decimation enable
  0x24, decimation setting 0x25 (bits 6–4: 011 /8, 100 /16, 101 /32; bit 3 REAL OUT), NCO 0x2A–0x2D,
  I/Q order and Q delay 0x27, mixer gain and restart 0x26. Steps 1–2 first: the e-fuse load
  resets earlier writes.

## CH32V307: DVP and USB HS (datasheet V3.4, reference manual CH32FV2x_V3xRM-EN V2.2)

- DVP (RM chapter 25): 8, 10 or 12 data bits, sampled on one PCLK edge; 10/12-bit words are
  zero-extended to 16 bit in memory. PCLK up to 96 MHz in the RM (the datasheet's Table 4-36 says
  144 MHz). Built-in FIFO, DMA into two alternating buffers; "JPEG" mode needs no HSYNC and sets the
  buffer switch by the DMA length, so it can take a continuous byte stream.
- DVP pin D5 moves when USB HS is enabled (RM Table 10-43): check the pin map with both on.
- USB 2.0 HS device with built-in PHY. Sustained bulk throughput is not specified; to measure.

## Consequence for the data path

- The ADC cannot feed the CH32V307 directly: complex output needs 16-bit DDR capture, DVP takes
  at most 12 bits on one edge. Cutting to 12 bits would put the quantisation noise
  (≈ 74 dB SNR over the 3.9 MHz output band, ≈ −140 dBFS/Hz) about 13 dB above the ADC's own
  −153 dBFS/Hz noise floor. The serial CMOS lanes (62.5 Mb/s at /32) are too fast for the MCU's
  SPI slaves.
- Earlier direction (superseded 2026-10-20, see below): iCE40UP5K between ADC and CH32V307,
  packing the 16-bit DDR bus into an 8-bit DVP stream.

## Decision 2026-10-20: ADC3544 + STM32 directly, no FPGA

- Use the ADC's **FS/4 mixing with real output** (§8.3.4.2, register 0x26 bit 4 FS/4 MIX A): complex
  decimation by N, then the result is sent as a *real* stream at twice the complex rate, centred at
  F_out/4. For real output §8.3.4.6.1 allows **parallel SDR** (one DCLK edge), 16 bit wide:

  | Complex decimation | Real output rate | Usable bandwidth | Bytes/s (16 bit) |
  |---|---|---|---|
  | /32 | 7.8125 MS/s | 3.125 MHz | 15.625 MB/s |
  | /16 | 15.625 MS/s | 6.25 MHz | 31.25 MB/s |

- Host side (RigStation): multiply by the sequence 1, −j, −1, +j (shift by −F_out/4), low-pass and
  decimate by 2 to get complex I/Q back. Cheap on a Pi.
- **To confirm with TI before the schematic:** the datasheet does not say in so many words that the
  FS/4 real output may use the parallel SDR interface (it says "real output with SDR and DDR"; Table 8-4
  covers real decimation). Question drafted for TI E2E. If the answer is no, the fallback is the iCE40
  bridge above.
- MCU: **STM32U5A5** (Cortex-M33, 160 MHz, 4 MB flash, 2.5 MB SRAM): USB OTG HS with embedded PHY and
  an 8/16-bit PSSI (parallel synchronous slave interface) with DMA (STM32U5A5 datasheet, Features). PSSI
  needs HCLK ≥ 2.5 × PDCK (ST community PSSI FAQ), i.e. PDCK ≤ 64 MHz at 160 MHz; we need 7.8 or
  15.6 MHz. Run PSSI without DE/RDY (DERDYCFG = 000) as a continuous capture into GPDMA ping-pong
  buffers. Known PSSI erratum (DE and RDY both enabled in output mode) does not apply to receive.
  Price ≈ $12 at 100 pcs (TME, out of stock on 2026-10-20). Packages LQFP64…TFBGA216; check which
  package brings out PSSI D0–D15, PDCK and the HS PHY pins together.
- STM32F723 is out: the F72x/F73x line has the HS PHY but no camera interface.
- CH32V307 is out for this path: DVP is 12 bits at most (about 10 dB of quantisation-noise penalty
  on the 15.6 MS/s real stream).
- Still to measure: STM32U5 USB HS sustained bulk rate (≥ 16 MB/s at /32, ≥ 32 MB/s at /16).

## Clock

- Jitter-limited SNR = −20·log10(2π·f·t_j), t_j combining clock jitter and the 230 fs aperture jitter:

  | Clock | 7 MHz | 30 MHz | 54 MHz |
  |---|---|---|---|
  | CTS 634 (0.5 ps typical phase jitter) | 92 dB | 80 dB | 75 dB |
  | Si5351A / MS5351M (70 ps pk-pk period jitter, ≈ 12 ps rms) | 66 dB | 53 dB | 48 dB |

  The Si5351 class is unusable as the ADC clock; it stays useful as a general LO (option A).
- `634L12283C2T` (LCSC C2014652) is 122.88 MHz LVDS at **2.5 V** (supply code 2); a 3.3 V part is
  supply code 3. 122.88 MHz keeps 0–61 MHz in the first Nyquist zone.

## Open

1. Measure CH32V307 USB HS bulk throughput (target ≥ 16 MB/s for /32, ≥ 32 MB/s for /16).
2. Front-end level budget from the TAP at 100 W against the 2.25 Vpp full scale and the 2.1 V absolute
   maximum; limiter, PE4312 attenuator, ~55 MHz LPF, transformer or FDA driver.
3. iCE40 gateware: DDR capture, I/Q packing, DVP framing; SPI pass-through for ADC configuration or
   ADC SPI from the MCU directly.

## Question for TI E2E (draft, to post)

> **ADC3544: FS/4 mixing with real output on the parallel SDR CMOS interface?**
>
> We plan to use the ADC3544 at 122.88–125 MSPS with complex decimation by 16 or 32, the NCO, and
> FS/4 mixing (register 0x26 bit 4) so that the DDC result leaves the device as a real stream at twice
> the complex output rate. The receiver is a microcontroller parallel port that samples on one clock
> edge only. §8.3.4.6.1 says parallel CMOS supports "complex decimation output with DDR CMOS interface
> and real output with SDR and DDR CMOS interface".
>
> 1. Is the FS/4-mixed real output supported on the 16-bit parallel SDR interface (0x07 = 0xC8)?
> 2. If yes, is DCLK then equal to the real output rate (2 × F_S / N, i.e. 15.625 MHz for N = 16 at
>    125 MSPS), with the same tDV/setup timing as Table 7 (SDR CMOS)?
> 3. Are there extra register settings beyond Table 8-10 for this mode (OP ORDER / Q-DEL in 0x27,
>    FS/4 MIX PH)?
