# rig-iq Lite: delta-sigma audio ADC at 384 / 768 kHz (middle option)

Research date: 2026-12-07. Research only; no hardware, no git. Follow-up to `/home/claude/rig-iq-wideband-adc.md` (AD7380 path ~$80 finished; PCM1820 192 kHz path ~$55).

Tag legend on every number: **[DS]** vendor datasheet, **[DIST]** distributor page (date = date of the cached copy the fetch tool returned, which is often older than today), **[EST]** my estimate/calculation, **[MEM]** memory, not re-verified. Datasheets were downloaded and read from PDF (text extracted; filter plots viewed as images where noted).

---

## 0. Bottom line

1. **The premise only half holds.** An audio delta-sigma ADC does give 85-94 dB of digital stopband attenuation, but the usable *flat, alias-clean* span is nowhere near the Nyquist edge. Real numbers [DS]:
   - AKM AK5552/AK5572 at 384 kHz: -1 dB at +/-114 kHz, stopband (85 dB) starts at 277 kHz, so alias-free (>=85 dB) only for |f| < 107 kHz.
   - AKM at 768 kHz is **not better**: -1 dB at +/-84 kHz, -3 dB at 144.5 kHz, alias-free to 128 kHz. Its filter is the same gentle shape in absolute Hz; the extra rate buys almost no span.
   - TI TLV320ADC3120/ADC6120 (and PCM1820 family) **degrade badly at high rate**: linear-phase passband is spec'd only to 0.212 fs at 384 kHz (81 kHz) and **0.113 fs at 768 kHz (87 kHz)**. No span gain at all over 192 kHz.
   - ESS ES9821 in 64FS mode (705.6/768 kHz) is the only one with a genuinely wide response: flat to about 330 kHz, -3 dB at 0.57 fs (about 438 kHz at 768 kHz), 94 dB stopband from 0.91 fs [DS]. But because the transition band is wide, alias-protected span at 768 kHz is about +/-110 kHz at 60 dB, +/-175 kHz at 40 dB, +/-230 kHz at 20 dB [EST, read off the datasheet plot].
2. **So "+/-192 ... +/-384 kHz" is not reachable with an audio ADC.** Realistic spans: **+/-~110 kHz clean (AKM at 384 kHz)** and **+/-~230 kHz with a ragged edge (ES9821 at 768 kHz)**. Compare PCM1820 at 192 kHz: flat only to **+/-57.6 kHz** (see 2.4), and AD7380 path +/-500 kHz at about 40-45 dB edge alias.
3. **Best price/benefit: AKM AK5552VN, run at 384 kHz (and natively at 192 kHz for compat).** About +$5-6 over the PCM1820 receiver, finished Lite about **$60-62** [EST]; span roughly 1.9x PCM1820's flat span. ADC is $3.47 @100 at DigiKey [DIST 2026-10-15], 14,420 in stock.
4. **Interface is feasible.** ADC as clock master, CH32V305 receives as **SPI slave, RX-only, 16-bit frames, DMA** (72 MHz max [DS]). 384 kHz (BICK 24.576 MHz) is comfortable; 768 kHz (BICK 49.152 MHz) is feasible but with ~2 ns timing margin [EST]. Do **not** use the I2S peripheral above 8 MHz: the datasheet limits it to 8 MHz.
5. **Side finding for the existing PCM1820 path:** it can only run 192 kHz as a *slave* (its master mode is 44.1/48 kHz only), so the MCU must supply BCLK/FSYNC, and the MCU's I2S is limited to 8 MHz in the datasheet. 32-bit slots (12.288 MHz) do not meet that spec; 16-bit slots (6.144 MHz) do. Details in 2.4.
6. **Recommendation:** primary AK5552VN @384 kHz (one design that also serves 192 kHz compat); backup ES9821Q @768 kHz (bigger span, riskier supply/docs); keep AD7380 as the real wide SKU.

---

## 1. Candidate audio ADCs

### 1.1 Comparison table (2-channel parts that list 384 and/or 768 kHz)

| | **AK5552VN** (primary) | **AK5572EN** | **ES9821Q** (backup) | **TLV320ADC3120 / ADC6120** (TI) | PCM1820 (current, for reference) |
|---|---|---|---|---|---|
| Vendor | AKM (Asahi Kasei) | AKM | ESS Technology | Texas Instruments | Texas Instruments |
| Max fs | 768 kHz [DS] | 768 kHz [DS] | 768 kHz PCM (64FS mode) [DS] | 768 kHz [DS] | 192 kHz [DS] |
| Channels / input | 2, fully differential [DS] | 2, fully differential [DS] | 2, differential, Hi-Z pins IN_Px/IN_Mx [DS] | 2, diff or single-ended, AC-coupled [DS] | 2, diff or SE, AC-coupled [DS] |
| Dynamic range (low rate) | 115 dB, S/(N+D) 106 dB @48k [DS] | 121 dB, S/(N+D) 112 dB @48k [DS] | 120 dB DNR, THD+N -112 dB @48k [DS] | ADC3120: 106 dB DR, THD+N -95 dB; ADC6120: 113 dB DR (DRE off) [DS] | ~106 dB class [DS family table] |
| DR / THD at 384/768 | **Not specified** (DR/THD given at 48/96/192 only; S/(N+D) at 192k = 106 dB, BW 40 kHz) [DS] | **Not specified** (192k: S/(N+D) 110 dB, BW 40 kHz) [DS] | **Not specified**; "ultra-low noise floor bandwidth 200 kHz" [DS] | Not specified at 384/768 | n/a |
| Full-scale input | 2.8 Vpp diff, bias about 0.5xAVDD (0.502-0.522) [DS] | 2.8 Vpp diff [DS] | 2 Vrms diff, Rin 833 ohm +/-15% [DS] | 2 Vrms diff (3.3 V AVDD), Rin 2.5/10/20 kohm selectable [DS] | same as TI family |
| Input resistance | 10.4 kohm typ [DS] | 3.6 kohm typ [DS] | 833 ohm [DS] | 2.5-20 kohm [DS] | 2.5-20 kohm |
| Driver needed | Differential drive from op-amps, AKM example: 2nd-order LPF fc=351 kHz [DS] | same, but 3.6 kohm load is harder to drive | Inverting op-amp stage, ESS ref: 2.8k in, 600 ohm || 1 nF feedback (265 kHz pole, must be changed for 768k) [DS Fig. 28] | Simple AC coupling | Simple AC coupling |
| Interface | I2S / MSB-justified / TDM, 24/32-bit [DS] | same | I2S / TDM / S/PDIF, **32-bit or 16-bit slots** [DS] | TDM / I2S / LJ, **16/20/24/32-bit** [DS] | TDM / I2S / LJ, 16-32 bit [DS] |
| BCLK for 2ch | see 2.1 | see 2.1 | see 2.1 | see 2.1 | 12.288 MHz @192k/32-bit |
| Master mode at high fs | Yes: 384/768 kHz, BICK = 64 fs (TVDD 3.3 V) [DS] | Yes, same | Yes (I2S master tables to 384 kHz; 768k via 64FS mode, details thin) [DS] | Yes (needs MCLK pin) [DS] | **44.1/48 kHz only** [DS] |
| Clock | Needs external MCLK (no PLL): 24.576 MHz for 768k/32fs, 49.152 MHz for 64fs [DS] | same | MCLK 24.576/49.152 MHz, or on-chip PLL (DNR drops to 110 dB with PLL) [DS] | Integrated PLL, MCLK-less in slave mode [DS] | Integrated PLL |
| Supply | AVDD 4.5-5.5 V, TVDD 3.0-3.6 V or 1.7-1.98 V [DS]; 83 mW @48k [DS] | AVDD 4.75-5.25 V; 148 mW @48k [DS] | AVCC/AVCC_ADC 3.3 V +/-5% only, DVDD internal [DS] | 3.3 V or 1.8 V [DS] | 3.3 V |
| Package | QFN-48, 7 x 7 mm, 0.5 mm pitch [DS] | QFN-48, 7 x 7 mm [DS] | QFN-28, 5 x 5 mm [DS] | WQFN-20, **3 x 3 mm** [DS] | WQFN-20, 3 x 3 mm |
| Temp range | -40 to +105 C [DS] | -40 to +105 C [DS] | **-20 to +85 C** [DS] | -40 to +125 C [DS] | -40 to +125 C |
| Status | Active [DIST DigiKey] | Active [DIST] | Active [ESS site]; datasheet v0.5.3 (preliminary-looking numbering) [DS] | Active [TI] | Active |
| Price @1 / @100 | $5.43 / **$3.47** (DigiKey, cached 2026-10-15) [DIST] | $8.72 / **$5.74** (DigiKey, cached 2026-10-23) [DIST] | $7.39 / **$5.17** (X-On Electronics, 2026-12-07; stock 0) [DIST]. Mouser lists it as a new product, no price retrieved | ADC3120: $4.10 / **$2.57** (DigiKey, cached 2026-10-17) [DIST]. ADC6120: not retrieved | $4.27 / **$2.68** (DigiKey 2026-12-07 fetch) [DIST] |
| Stock / lead | DigiKey 14,420; lead 22 wk [DIST] | DigiKey 1,958; lead 22 wk [DIST] | X-On stock 0 [DIST] | DigiKey 4,804; lead 12 wk [DIST] | DigiKey 1,714; lead 26 wk [DIST] |
| LCSC / JLC | **C2651617**, "from $4.383", stock 1 at fetch (date not reported) [DIST]; JLCPCB **Extended** [DIST] | no LCSC listing found | no LCSC listing found | ADC3120 **C2875075**, from $3.6968, 31 in stock (cached 2026-11-25) [DIST]; ADC6120 C2874822; ADC5120 C5183767 | **C5215004**, from $3.9911, **out of stock** (cached 2026-11-28) [DIST] |

Other parts looked at and rejected for this job:

- **ESS ES9822QPRO** (2ch, 125 dB DNR, QFN-40): X-On $13.46 / **$9.26 @100**, stock 1,234 (2026-12-07) [DIST]. Overkill on dynamic range for a Tayloe front end, 2x ES9821 price. ES9826 (28-QFN, 123 dB) and ES9820 exist [ESS site]; same 768 kHz family, not examined further.
- **AKM AK5574/AK5578** (4/8 ch): LCSC C2651665 / C2651626 (AK5578 $21.03, 25 in stock) [DIST]. Channel count is wasted here.
- **Everest ES7210 / ES7243**: ES7210 is 8-100 kHz sampling [DS]. No Chinese 384+ kHz audio ADC turned up in my searches (Chinese-language search returned only TI/ADI/Cirrus pages).
- **Cirrus CS5361/CS5381, TI PCM4202, PCM1865**: 192-216 kHz class [MEM, not re-verified]. Not candidates for 384/768.

### 1.2 Decimation filter at the rate that matters (all numbers [DS] unless marked)

fs = output sample rate. "Flat" = the vendor's stated passband. Alias-free half-span = fs minus stopband start (a signal at the stopband edge folds to fs minus that frequency). Group delay in 1/fs.

| Part, rate | Flat / droop points | Stopband | Alias-free half-span | Group delay |
|---|---|---|---|---|
| **AK5552/72 @192k** (sharp roll-off) | +0.001/-0.037 dB to 83.7 kHz; -6 dB at 100.2 kHz | 85 dB from 122.9 kHz | 69.1 kHz | 15/fs = 78 us |
| **AK5552/72 @384k** | -0.1 dB 81.75 kHz; -1 dB 114 kHz; -3 dB 137.6 kHz; -6 dB 157.2 kHz | 85 dB from 277.4 kHz | **106.6 kHz** | 7/fs = 18 us |
| **AK5552/72 @768k** | -0.1 dB 26.25 kHz; -1 dB 83.75 kHz; -3 dB 144.5 kHz; -6 dB 203.1 kHz | 85 dB from 640.3 kHz | **127.7 kHz** | 5/fs = 6.5 us |
| TI ADC3120/6120 @192k (linear) | +/-0.05 dB to 0.3 fs = 57.6 kHz | 70 dB from 0.473 fs = 90.8 kHz | 101 kHz | 11.9/fs |
| TI ADC3120/6120 @384k (linear) | +/-0.05 dB to 0.212 fs = 81.4 kHz | 70 dB from 0.58 fs = 223 kHz | 161 kHz (but passband-limited) | 7.2/fs = 19 us |
| TI ADC3120/6120 @384k (ultra-low latency) | +/-0.04 dB to 0.1 fs = 38 kHz | 70 dB from 0.56 fs | n/a | 4.1/fs |
| TI ADC3120/6120 @768k (linear; only filter offered) | +/-0.05 dB to **0.113 fs = 87 kHz**; -0.5 dB at about 0.15 fs [DS plot] | 75 dB from 0.58 fs = 445 kHz | 323 kHz (but passband-limited) | 5.9/fs = 7.7 us |
| **ES9821 @768k** (64FS minimum-phase) | flat to about 0.43 fs = 330 kHz [EST from plot]; -3 dB at 0.57 fs = 438 kHz | 94 dB from 0.91 fs = 699 kHz | **69 kHz at 94 dB** (spec); 110 kHz at 60 dB, 175 kHz at 40 dB, 230 kHz at 20 dB [EST from plot, +/-5%] | 1.23/fs to 2.68/fs = 1.6-3.5 us; 9 us simulated @705.6k |
| ES9821 @384k (8 presets) | e.g. minimum-phase: 0.46 fs passband (176 kHz), -79 dB at 0.55 fs | -79...-90 dB | 0.45 fs = 173 kHz (fast roll-off preset) | 2.9/fs to 33/fs by preset |

Observations:

- The TI filters were clearly designed for audio rates: at 768 kHz the "passband" is the 192 kHz-class filter in disguise. **TI is unsuitable for a wide span** and is excluded from the recommendation except as a cost floor.
- AKM at 384 vs 768: the -3 dB frequency is about 138 vs 145 kHz (same), and the flatness gets worse at 768 kHz. Run AKM at **384 kHz**, not 768 kHz.
- ES9821 at 384 kHz with the standard presets gives about +/-173 kHz at 0.45 fs [DS], which is comparable with or better than AKM at 384 kHz (-1 dB at 114 kHz). I did not verify that ES9821 presets keep this up for non-audio use; the table says "passband and stopband scale with fs" only for AKM.
- No vendor gives DR/THD at 384/768 kHz. Over a +/-130 kHz bandwidth, the noise integrates about 8 dB worse than the 20 kHz figure: AK5552 about 107 dB, AK5572 about 113 dB [EST, assumes white noise; a real shaped-noise rise could cost another 5-10 dB]. Either way that is >16 bits and far above what a Tayloe front end needs.
- **Alias protection is the real design variable**, not the passband. The decimation filter protects against everything beyond the stopband start; the band between about 0.5 fs and the stopband start (the transition band) still folds into the display. Display only the central 60-75% of fs and expect ragged edges.

### 1.3 AKM supply history and availability

- 2020-10-20: fire at AKM's Nobeoka fab destroyed the plant that made most of AKM's audio ADCs/DACs; whole pro-audio industry was affected [Evertiq coverage, https://evertiq.com/design/49056, https://evertiq.com/design/51031].
- AKM stated in 2021 that it had started alternative production of some products at consigned manufacturers [https://evertiq.com/design/51031]. The articles I fetched do not say when or whether the Nobeoka fab restarted, and do not name AK5552/AK5572.
- Evidence of current supply: AK5552VN has **14,420 pcs at DigiKey, lead time 22 weeks, status Active** [DIST, 2026-10-15]; AK5572EN 1,958 pcs [DIST, 2026-10-23]. The AK5572 datasheet describes a revision "manufactured since October 2021" (date code with H in the 5th digit) whose recommended input bias changed; designs must use the new bias (0.502-0.522 x AVDD) or lose about 6 dB S/(N+D) [DS].
- Risks: single source (no second source with the same pinout); LCSC stock is thin (AK5552 stock 1 at fetch time), so JLC assembly would need a consigned/global-sourced part; 22-week manufacturer lead time.

---

## 2. Interface feasibility with CH32V305

### 2.1 Required bit clocks (2 channels)

| fs | 16-bit slots | 24-bit slots | 32-bit slots |
|---|---|---|---|
| 192 kHz | 6.144 MHz | 9.216 MHz | 12.288 MHz |
| 384 kHz | 12.288 MHz | 18.432 MHz | 24.576 MHz |
| 768 kHz | 24.576 MHz | 36.864 MHz | 49.152 MHz |

What each ADC allows [DS]:

- **AK5552/AK5572** output 24/32-bit only. Master mode at 384 and 768 kHz: BICK = 64 fs (24.576 / 49.152 MHz) with TVDD = 3.0-3.6 V, or BICK = 48 fs at 768 kHz (36.864 MHz) when TVDD = 1.8 V (LDOE pin low). Slave-mode limit at 768 kHz: BICK period >= 1/(48 fs), i.e. max 36.864 MHz, so 24-bit data only. Only "normal" (non-TDM) mode at 384/768 kHz.
- **ES9821**: 32-bit or 16-bit slots (register 63/5/4). Master-mode table: 384 kHz with 32-bit = 24.576 MHz, 16-bit = 12.288 MHz. 768 kHz needs ENABLE_64FS_MODE (MCLK = 64 x fs = 49.152 MHz); 64FS mode is **not available in hardware mode**, and the datasheet does not tabulate BCK or 16-bit options at 768 kHz [DS]. Verify with ESS before committing.
- **TI ADC3120/6120** at 768 kHz: only BCLK:FSYNC ratios 16, 24 and 32 are supported = 12.288 / 18.432 / **24.576 MHz** (16-bit slots with 2 channels); 24-bit slots (ratio 48) are "reserved" at 768 kHz. At 384 kHz: ratio 32/48/64 = 12.288/18.432/24.576 MHz all allowed. Master-mode BCLK maximum 24.576 MHz [DS].
- **PCM1820** at 192 kHz: ratios 16-128 allowed, so 6.144 (ratio 32), 9.216 (48), 12.288 (64) MHz are all valid [DS].

### 2.2 What the CH32V305 really supports (datasheet vs reference manual)

Sources: CH32V303/305/307/317 datasheet V3.6 (Table 4-28, 4-29) and the CH32F/V20x_V30x_V31x reference manual V2.2 chapter 20.

| Item | Datasheet V3.6 | Reference manual V2.2 |
|---|---|---|
| **SPI** SCK max | **72 MHz master and 72 MHz slave** (Table 4-28) [DS] | "highest clock frequency is half of Fpclk" = 72 MHz at 144 MHz [RM] |
| SPI slave input timing | tSU(SI) = 4 ns, th(SI) = 4 ns [DS] | n/a |
| SPI frame | n/a | **8-bit or 16-bit only**; has RXONLY bit and DMA [RM] |
| **I2S** clock max | **8 MHz master and 8 MHz slave** (Table 4-29), tr/tf 20 ns, setup 8 ns [DS] | "Audio sampling frequency 8 kHz-562.2 kHz" [RM] = 562.2 kHz x 64 = **36 MHz BCLK** at 32-bit stereo; master divider 2*I2SDIV+ODD with I2SDIV >= 2 so the minimum divide is 4 (144/4 = 36 MHz) [RM] |
| I2S data formats | n/a | 16, 24 and 32-bit data; reception is always in 16-bit packets, DMA supported [RM] |

Reconciliation: the **8 MHz in Table 4-29 is the only guaranteed I2S figure**. The reference manual's 562.2 kHz is the divider/arithmetic limit (36 MHz at 32-bit frames), not a characterised AC limit. Anything between 8 and 36 MHz is out of datasheet spec on this part, and that includes the 12.288 MHz of a 192 kHz / 32-bit link. It may well run on the bench, but it cannot be a product requirement. The SPI block, in contrast, is guaranteed to 72 MHz in both directions, so **SPI slave is the right receiver for fast ADC streams**.

### 2.3 How to receive a fast I2S-like stream on SPI (ADC = clock master)

- SPI2 or SPI3 in slave, RX-only (RXONLY), 16-bit frames, software NSS, circular DMA. BICK to SCK, SDTO to MOSI. Each stereo frame becomes 2 x (32/16) = 4 words (or 3 words for 24-bit slots).
- The SPI slave does not understand LRCK. Frame alignment options [EST]:
  1. Wire LRCK to the MOSI of a second SPI slave on the same BICK (or a spare SPI) and capture it as data; software finds the LRCK edge position once and funnel-shifts every frame by that bit offset (about 6 ALU ops per frame; at 768 kHz about 5 Mcycles/s). Re-check periodically; a missed edge is the failure mode.
  2. Start SPI on an LRCK edge via EXTI. The ISR latency (about 100 ns) is several BICK periods, so alignment is only to a fixed but unknown offset, still needing option 1's correction.
  3. NSS = LRCK would capture one channel only (NSS active low).
- Bus load: 768 kHz x 4 words x 2 B = 6.1 MB/s into SRAM. DMA load is fine; buffer 2 x 2 KB.
- Timing at 768 kHz, AKM master, BICK 49.152 MHz (T = 20.3 ns, half = 10.2 ns): SDTO changes within +/-4 ns of BICK falling edge [DS tBSD]; capture on the rising edge gives about 6.2 ns setup and hold against the MCU's 4 ns requirement [DS], i.e. **about 2 ns of margin before PCB skew** [EST]. With TVDD = 1.8 V (BICK 36.864 MHz, tBSD +/-5 ns) margin is about 8.6 ns - 4 ns = 4.6 ns, but you then need a 1.8 V to 3.3 V level translator whose delay eats part of it. At 384 kHz (BICK 24.576 MHz, half 20 ns) margin is 16 ns: comfortable.
- GPIO output speed is capped at 50 MHz per the datasheet [DS] but only affects outputs (I2C, MCLK), not the SPI inputs.

### 2.4 Verdicts

| Case | BCLK | Receiver on CH32V305 | Verdict |
|---|---|---|---|
| **AKM @384 kHz** | 24.576 MHz (master, 32-bit or 24-bit slots) | SPI slave RX, DMA | **Feasible, comfortable** (about 16 ns timing margin [EST]). 24-bit slots (18.432 MHz in slave mode) also possible. |
| **AKM @768 kHz** | 49.152 MHz (master) or 36.864 MHz (1.8 V TVDD) | SPI slave RX, DMA | **Feasible but tight**: about 2 ns margin at 49.152 MHz, needs short traces and careful layout; bench-verify. Not recommended for a product mode (see 1.2: no span benefit). |
| **ES9821 @384 kHz** | 24.576 MHz (32-bit) or 12.288 MHz (16-bit) | SPI slave RX | Feasible. |
| **ES9821 @768 kHz** | 49.152 MHz (32-bit; 16-bit slot at 768k undocumented, would be 24.576 MHz) | SPI slave RX | Feasible-but-tight at 49 MHz; unknown ES9821 output timing (not extracted). Verify BCK options with ESS. |
| **TI ADC3120/6120 @384 kHz** | 12.288 MHz (16-bit) up to 24.576 MHz | SPI slave RX or (16-bit only) I2S slave | Feasible, but filter useless for wide span. |
| **TI @768 kHz** | 24.576 MHz (16-bit slots only) | SPI slave RX | Feasible, same caveat. |
| **PCM1820 @192 kHz, 16-bit slots** | 6.144 MHz | MCU is **clock master** (PCM1820 master only at 44.1/48k) using I2S master-RX | **Fits**: 6.144 MHz < 8 MHz spec. Cost: 16-bit words (about 96 dB), no PLL needed. |
| **PCM1820 @192 kHz, 32-bit slots** | 12.288 MHz | I2S master-RX | **Does not meet the 8 MHz datasheet limit** (54% over). May work on the bench (RM allows up to 36 MHz) but unguaranteed. Do not rely on it. |
| PCM1820 @192 kHz, 24-bit slots | 9.216 MHz | I2S master-RX | 15% over the 8 MHz spec. Marginal. |
| PCM1820 @192 kHz, 32-bit, **external clock source** | 12.288 MHz | A 12.288 MHz oscillator plus a /64 divider (e.g. 74HC4040 class) makes BCLK/FSYNC for both PCM1820 (slave) and MCU SPI (slave RX) | **Feasible within spec**, adds about $0.5 [EST] and a counter-phase detail (FSYNC edge relative to BCLK). |

Also relevant to the current design: with PCM1820 as the MCU's I2S master, the clock for the I2S block must be 6.144 MHz x divider; the PLL3 source allowed by the RM can make 147.456 MHz [EST], so 192 kHz is reachable exactly.

---

## 3. USB side

### 3.1 UAC2 at 384/768 kHz

Bandwidth: 768 kHz stereo is 4.6 MB/s at 24-bit (3 bytes) or 6.1 MB/s at 32-bit. At high speed that is 96 frames per 125 us microframe = 576 B (24-bit) or 768 B (32-bit), both under the 1,024 B high-speed isochronous maximum without high-bandwidth endpoints; 384 kHz is half that [EST, arithmetic]. The CH32V305 USBHS endpoints support 1,024-byte packets [DS, previous report]. A source (IN) endpoint needs no feedback endpoint, so Windows' feedback limitation (OUT only) does not apply [Microsoft docs, https://learn.microsoft.com/windows-hardware/drivers/audio/usb-2-0-audio-drivers].

Host support, honestly graded:

| Host | 384 kHz | 768 kHz | Evidence |
|---|---|---|---|
| Linux (snd-usb-audio, ALSA) | Works | Works; ALSA was patched before 2016 to allow rates up to 768 kHz; stock `aplay` and `aloop` tools cap at 192 kHz so use `arecord`/own code | [sdrutah.org](https://sdrutah.org/info/higher_rate_16b_websdr.html) (a WebSDR group's experience) |
| Windows 10/11 (inbox usbaudio2.sys) | Works [MEM] | A Jan 2023 forum report records at 768 kHz over WASAPI in Audacity; ASIO in the same thread stopped at 384 kHz on one interface; Microsoft's driver page states no rate limit | [Audacity forum](https://forum.audacityteam.org/t/unable-to-record-at-768-khz-on-windows-via-asio/54675), [MS docs](https://learn.microsoft.com/windows-hardware/drivers/audio/usb-2-0-audio-drivers) |
| macOS (class-compliant UAC2) | Works [MEM] | Class-compliant DACs at 768 kHz exist [MEM]; I could not verify a limit from Apple documentation | [Apple KB](https://support.apple.com/en-al/108326) says nothing useful |
| HDSDR | not verified | not verified | Forum posts only mention HDSDR **output** rates up to 96 kHz; I found no statement of input-rate limits. Treat 384/768 kHz input as unproven. |
| SDR++ | not verified | not verified | The SDR++ manual lists no sound-card source (SDR hardware, server, file only) [https://www.sdrpp.org/manual.pdf]. |
| SoapyAudio (Soapy wrapper over RtAudio) | not verified | not verified | Could not read the rate table. |

Conclusion: UAC2 is good for **<= 192 kHz compat** (universal). At 384/768 kHz it works at the OS level on Linux and (likely) Windows/macOS, but nothing guarantees SDR applications will list those rates. The wide mode should be a **custom bulk stream plus SoapySDR driver** (same plan as the AD7380 path), with UAC2 as a selectable compat mode. Header with sequence counter in the bulk stream, as in the previous report.

### 3.2 Compat mode: do you even need MCU decimation?

With AKM/ES9821 **no**: change the ADC's fs register/strap to 192 kHz and the on-chip filter hands the MCU a 192 kHz stream (AKM: flat to 83.7 kHz at 192 kHz, 85 dB stopband from 122.9 kHz [DS]). The MCU only repackages. CPU about 5-8% [EST]. Cost: the ADC needs a restart and MCLK ratio change (AKM requires reset when switching MCLK ratios [DS Note 18]).

If you still want a software "zoom" mode from a wideband stream:

| Conversion | Stages | MAC/s | Cycles/s (4.5 cyc/MAC, RV32 no SIMD) | CPU @144 MHz |
|---|---|---|---|---|
| 384k -> 192k | 1 half-band, 31-tap (about 9 MAC/out/ch) | 192k x 2 x 9 = 3.5 M | about 16 M + 10 M I/O/UAC overhead | **about 18%** [EST] |
| 768k -> 192k | HB 11-tap (6 MAC) to 384k, then HB 31-tap (9 MAC) | 4.6 M + 3.5 M = 8.1 M | about 36 M + 15 M overhead | **about 35%** [EST] |

For comparison, the previous report estimated about 60% for the AD7380 1.92 MS/s -> 192 kHz CIC/FIR chain. Estimates are +/-30%. 24-bit unpack and the LRCK alignment shift (2.3) are inside the "overhead" figure.

---

## 4. Analog front end for each option

Common rule: Tayloe bandwidth is a single pole f(-3 dB) = 1 / (2 pi R_eff C), R_eff about 4 x (R_source + R_switch). The previous report assumed R_eff = 220 ohm [EST]; substitute the measured value. With 220 ohm:

| fs / ADC | Wanted Tayloe pole | C (C0G) | Droop at edge [EST] |
|---|---|---|---|
| 384 kHz AKM (display +/-110 kHz) | about 480 kHz | **1.5 nF** | -0.24 dB at 115 kHz; -0.65 dB at 192 kHz |
| 768 kHz ES9821 (display +/-230 kHz) | about 1 MHz | **680 pF** | -0.2 dB at 230 kHz |
| 192 kHz native | about 300 kHz | 2.4 nF | |

Differences versus the AD7380 plan:

- **No steep anti-alias filter.** Out-of-band energy that could alias via the modulator's own sampling (ADC modulator clocks are about 22-25 MHz [DS ES9821: ADC_CLK 22.58-24.58 MHz], AKM about 24.6 MHz MCLK-derived [EST]) is attenuated by the Tayloe pole (about 34 dB at 24.6 MHz for 480 kHz) plus the AKM-style input RC (620 ohm / 1 nF = 257 kHz, about 39 dB) = about 70 dB [EST]. A 2nd-order Sallen-Key at about 450 kHz in each leg adds about 70 dB more. The previous design needed a 6th-order filter (3 duals per I/Q pair) to get 40-45 dB at 1.4 MHz offset; here **one 2nd-order stage per leg is enough**.
- **True differential drive is available for free.** The Tayloe outputs are naturally C0/C2 and C1/C3 pairs around the bias. Drive AINn+ from the C0 buffer and AINn- from the C2 buffer (4 legs = 2 dual op-amps), bias at about 2.55 V (AK5552: 0.502-0.522 x AVDD [DS]). No difference-amp, no 6 dB penalty.
- **Op-amp:** OPA2365AIDR as before (50 MHz GBW, rail-to-rail, 2.2-5.5 V, LCSC C130011, "from $1.077", 6,095 in stock, cached 2026-11-15 [DIST, previous report]). At gain 10 it has about 5 MHz bandwidth, 10x the span. For the AK5552's 10.4 kohm input it is trivially fine; AK5572's 3.6 kohm is still OK. ES9821's 833 ohm input is a heavier load and the ESS reference has a 600 ohm feedback network with a 1 nF cap (265 kHz pole); change that cap to 220 pF or less for a 768 kHz design [EST].
- **Rails:** AK5552/5572 need a **5 V analog rail** (4.5-5.5 V / 4.75-5.25 V [DS]). USB 5 V through a ferrite and LC is workable for AK5552 (wider tolerance) but noisy; budget a low-noise 5 V stage or accept USB 5 V with filtering. ES9821 is **3.3 V only**, which simplifies the board. AKM recommends a 100 uF electrolytic on VREFH1 plus 0.1 uF, and film capacitors in the input filter [DS].
- **Clock:** AKM and ES9821 need an external MCLK (24.576 MHz XO; 49.152 MHz for AKM 64fs/ES9821 64FS); PCM1820 does not (PLL). Add about $0.8-1.2.

---

## 5. Cost at 100 pcs

Baseline from the brief: PCM1820 path receiver $17, finished Lite about $55; AD7380 path finished about $80 [previous report]. Deltas are relative to the PCM1820 path. ADC prices are the 100-piece figures in section 1.1 [DIST]; everything else [EST]. Op-amp prices assume about $1.3 per OPA2365.

| Line | AK5552 @384 | AK5572 @384 | ES9821Q @768 | TI ADC3120 @384/768 |
|---|---|---|---|---|
| ADC vs PCM1820 ($2.68) | +0.8 (3.47) | +3.1 (5.74) | +2.5 (5.17, but stock 0; $6-8 if bought via Mouser [EST]) | -0.1 (2.57) |
| MCLK oscillator (24.576 / 49.152 MHz) | +0.8 | +0.8 | +1.2 | 0 |
| Analog: 2 duals OPA2365 vs 1 dual MCP6022 (differential 4-leg 2nd-order) | +2.0 | +2.0 | +2.5 (inverting stages) | +0.7 |
| 5 V analog rail, VREFH bulk, film caps | +1.1 | +1.1 | +0.7 (3.3 V only) | 0 |
| PCB area/assembly (QFN-48 7x7 vs WQFN-20) | +0.5 | +0.5 | +0.3 | 0 |
| **Delta** | **+5.2** | **+7.5** | **+7.2** (range +5 to +10) | **+0.6** |
| **Receiver** (was $17) | **about $22** | about $25 | about $24 | about $18 |
| **Finished Lite** (was about $55) | **about $60** (range $58-64) | about $63 | about $62 (range $60-66) | about $56 |

For comparison: AD7380 finished about $80 (range $70-92) [previous report].

### 5.1 Suggested retail

Previous retail logic: about 1.8-2.35x on $55 = $99-129; at $80 cost it recommended $129-149 (core $139).

| SKU | Cost | Span (claim carefully) | Suggested retail |
|---|---|---|---|
| Lite (PCM1820 192k, existing) | about $55 | +/-57.6 kHz flat (+/-~80 kHz soft edge) | $99-109 |
| **Lite-384 (AK5552)** | **about $60** | **+/-110 kHz clean** (also 192 kHz compat at +/-84 kHz flat) | **$109-119** (about 48-50% gross margin at $119, before fees, shipping and returns [EST]) |
| Lite-Wide (AD7380) | about $80 | +/-500 kHz (about 40-45 dB edge alias) | $129-149 |
| Lite-768 (ES9821) | about $62 | +/-230 kHz ragged / +/-110-175 kHz clean | $119-129, only if you accept the supply risk; probably unnecessary as a SKU |

Since the AKM replacement costs only about $5 more, **dropping the PCM1820 SKU and shipping the AK5552 design as the single "Lite" (192/384 kHz selectable)** is simpler: one BOM, one firmware path, $109-119.

---

## 6. Recommendation

**Primary: AKM AK5552VN, running at 384 kHz (192 kHz as native compat mode).**
- Span: +/-107 kHz at >= 85 dB alias rejection, -1 dB at 114 kHz [DS]. About 1.9x the flat span of PCM1820 at 192 kHz (57.6 kHz) and 1.45x PCM1820's 192 kHz soft edge [EST]. Even at 192 kHz the AKM filter is flat to 83.7 kHz [DS], 45% wider than PCM1820.
- Interface: ADC is clock master at 384 kHz (BICK 24.576 MHz), CH32V305 SPI slave RX with DMA, comfortable timing [EST]. The 8 MHz I2S limit does not matter.
- Cost: about +$5 at 100 pcs (finished about $60), DigiKey stock 14,420 [DIST].
- Analog: 5 V analog rail, differential 4-leg op-amp front end, 2nd-order filters only; no 6th-order AA.
- Risks: AKM single source and 22-week lead; LCSC stock thin (JLC Extended part, consign via DigiKey); no DR/THD figures at 384 kHz (verify on a bench); 7 x 7 mm QFN-48 footprint.

**Backup: ESS ES9821Q** if you want a wider span than AKM can give (ES9821 at 768 kHz: flat to about 330 kHz, about +/-230 kHz usable at 20 dB edge alias, about +/-175 kHz at 40 dB). Advantages: 3.3 V only, small QFN-28, low-noise. Risks: X-On stock 0 and no Mouser/DigiKey price visible, -20 to +85 C, datasheet v0.5.3, no THD/DNR at 768 kHz, 64FS mode not in hardware mode (so I2C configuration is required), BCK/slot options at 768 kHz undocumented. Order samples and measure before committing.

**For a real wide span, AD7380 remains the answer** (+/-500 kHz, finished about $80); the audio-ADC route tops out around +/-110 to +/-230 kHz at best.

Do not use: TI TLV320ADC3120/ADC6120 for wide span (flat only to 0.113 fs at 768 kHz). PCM1820 at 192 kHz with 32-bit slots on the CH32 I2S block (out of spec at 12.288 MHz).

---

## 7. Open items to verify on the bench

1. AK5552 at 384 kHz: measured noise floor and THD over +/-130 kHz; actual S/(N+D) (vendor gives none).
2. SPI slave RX-only at 24.576 MHz (and, as an experiment, 49.152 MHz) on a CH32V305 eval board with the real AK5552 BICK/SDTO skew; LRCK alignment method (2.3).
3. ES9821: BCK and slot options at 768 kHz; whether MCLK 49.152 MHz plus 64FS mode works with 16-bit slots; output timing (tv) vs the CH32 4 ns setup.
4. Measure the real R_eff of the Tayloe to pick C (assumed 220 ohm).
5. Live LCSC/JLC stock and 100-piece prices (LCSC blocked direct scraping; figures above are from cached pages).
6. HDSDR/SDR++/SoapyAudio at 384 kHz UAC2 input: not verified; test with a Linux Pi first.
7. PCM1820 flatness: the existing design should be re-checked against the +/-57.6 kHz (0.3 fs, linear phase, only filter available at 192 kHz) figure [DS PCM1820 Table 8-14 and Fig. 8-19/8-20].

---

## 8. Sources

Datasheets / vendor pages (all fetched and read 2026-12-07 unless noted)
- AKM AK5572 datasheet (015016766-E-04, 2022/02): https://www.akm.com/content/dam/documents/products/audio/audio-adc/ak5572en/ak5572en-en-datasheet.pdf
- AKM AK5552 datasheet (015099871-E-03, 2022/02): https://www.akm.com/content/dam/documents/products/audio/audio-adc/ak5552vn/ak5552vn-en-datasheet.pdf
- ESS ES9821 datasheet v0.5.3: https://www.esstech.com/wp-content/uploads/2026/07/ES9821_Datasheet_v0.5.3.pdf ; Mouser copy v0.4: https://mouser.com/datasheet/2/1082/ES9821_Datasheet_v0_4-3534980.pdf
- ESS ADC overview: https://www.esstech.com/products-overview/analog-to-digital-converters/
- TI TLV320ADC3120 datasheet SBASA91A: https://www.ti.com/lit/ds/symlink/tlv320adc3120.pdf ; product page https://www.ti.com/product/tlv320adc3120
- TI TLV320ADC6140 datasheet SBAS992A: https://www.ti.com/lit/ds/symlink/tlv320adc6140.pdf ; TLV320ADC6120 product page https://www.ti.com/product/TLV320ADC6120
- TI PCM1820 datasheet SBASA61A: https://www.ti.com/lit/ds/symlink/pcm1820.pdf
- Everest ES7210 datasheet: https://files.waveshare.com/wiki/common/ES7210_DS.pdf
- WCH CH32V303/305/307/317 datasheet V3.6: https://atta.szlcsc.com/upload/public/pdf/source/20251125/FE8518A8A3DABFE0EABCF78F732726D9.pdf
- WCH CH32F/V20x_V30x_V31x reference manual V2.2: https://radiodetali.com/media/files/137714/pdf-137714.PDF (mirror)
- Microsoft USB 2.0 audio driver page: https://learn.microsoft.com/windows-hardware/drivers/audio/usb-2-0-audio-drivers
- Audacity forum, 768 kHz on Windows: https://forum.audacityteam.org/t/unable-to-record-at-768-khz-on-windows-via-asio/54675
- Utah WebSDR, 384/768 kHz ALSA: https://sdrutah.org/info/higher_rate_16b_websdr.html
- SDR++ manual: https://www.sdrpp.org/manual.pdf
- HDSDR output-rate comment: https://groups.google.com/g/ultra-cheap-sdr/c/Kk0050bn__U
- AKM fire coverage: https://evertiq.com/design/49056 , https://evertiq.com/design/51031

Distributors
- DigiKey AK5552VN: https://www.digikey.com/en/products/detail/asahi-kasei-microdevices-akm/AK5552VN/6097601
- DigiKey AK5572EN: https://www.digikey.com/en/products/detail/asahi-kasei-microdevices-akm/AK5572EN/5848562
- DigiKey TLV320ADC3120IRTER: https://www.digikey.com/en/products/detail/texas-instruments/TLV320ADC3120IRTER/14641470
- DigiKey PCM1820IRTER: https://www.digikey.com/en/products/detail/texas-instruments/PCM1820IRTER/14641458
- X-On ES9821Q: https://xonelec.com/mpn/esstech/es9821q ; ES9822QPRO: https://www.xonelec.com/mpn/esstech/es9822qpro
- Mouser ES9821Q new-product page: https://www.mouser.in/new/ess-technology/ess-tech-es9821q-adc/
- LCSC AK5552VN C2651617: https://www.lcsc.com/product-detail/C2651617.html ; JLCPCB: https://jlcpcb.com/partdetail/Asahi_KaseiMicrodevices-AK5552VN/C2651617
- LCSC AK5578EN C2651626: https://www.lcsc.com/product-image/C2651626.html ; AK5574EN C2651665
- LCSC TLV320ADC3120IRTER C2875075: https://lcsc.com/product-detail/ADCs-DACs-Special-Purpose_Texas-Instruments-TLV320ADC3120IRTER_C2875075.html ; ADC6120IRTER C2874822 ; ADC5120IRTER C5183767
- LCSC PCM1820IRTER C5215004: https://www.lcsc.com/product-detail/C5215004.html
- Previous report: /home/claude/rig-iq-wideband-adc.md (OPA2365 / LCSC C130011 figures, AD7380 and cost baseline)
