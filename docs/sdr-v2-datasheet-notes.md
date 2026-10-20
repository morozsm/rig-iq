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
- Chosen direction: **iCE40UP5K between ADC and MCU.** It captures the 16-bit DDR bus (I, Q),
  packs 4 bytes per complex sample and drives DVP in 8-bit "JPEG" mode: PCLK 15.625 MHz at /32,
  31.25 MHz at /16, well inside the 96 MHz limit. The CH32V307 forwards the DMA buffers over USB HS
  bulk. Fallback if the CH32V307 USB HS rate falls short: iCE40 → FT232H synchronous FIFO
  (40 MB/s; libftdi is LGPL, link it dynamically).
- Cost effect: +iCE40UP5K (LCSC $5–8) + SPI configuration flash + 1.2 V core LDO, about +$8 per
  unit over the earlier estimate of option B.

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
