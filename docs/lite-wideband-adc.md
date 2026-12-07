# rig-iq Lite: wideband (about +/-500 kHz) ADC study

Date of research: 2026-12-07. Research only; no hardware, no git.
Tag legend used on every number: **[DS]** = vendor datasheet or vendor product page, **[DIST]** = distributor page (DigiKey, Mouser, LCSC, JLCPCB), **[EST]** = my estimate or calculation, **[MEM]** = from memory, not re-verified.
Note on freshness: the page-fetch tool served some pages from a cache dated 2026-11-04 to 2026-12-06. LCSC and JLCPCB block direct scraping (Akamai "Access Denied"), so LCSC prices and stock are mostly not retrievable. LCSC part numbers below are real listings found by search.

---

## 0. Bottom line

1. **There is no cheap dual simultaneous 16-bit >=2 MS/s ADC.** Everything that fits the spec costs about $20-35 at 100 pcs. This is the main finding, and it is what drives the cost increase. A 1 MS/s part (ADS7854, ADS8354, ADS8363) gives no Nyquist guard for +/-500 kHz, so I reject them.
2. **Primary: ADI AD7380** (16-bit, dual, differential, 4 MS/s, 3.3 V only, 3x3 LFCSP-16). **Backup: TI ADS9326** (16-bit, dual, 3 MS/s, 3.3 V or 5 V, 3.5x3.5 VQFN-22). In the same footprint as the AD7380 you can drop in the AD7381 (14-bit) or AD7383 (16-bit pseudo-differential).
3. **CH32V305 is sufficient.**
   - Wide mode needs only 7.7 MB/s on SPI, DMA and USB HS, which is easy.
   - The UAC2 192 kHz decimation mode is feasible at roughly 60% CPU [EST], with no big margin.
   - The real risks are SPI capture timing at 72 MHz, only 32 KB SRAM, and no independent USBHS throughput benchmark. All three are testable cheaply on an eval board.
4. **Analog:** replace the 10-15 nF sampling caps with about 0.5-1 nF C0G. Replace the MCP6022 (10 MHz GBW) with the **OPA2365AIDR** (50 MHz GBW, 4.5 nV/rtHz, LCSC C130011, in stock). Add a 4th to 6th order active anti-alias filter. Realistic alias rejection is about 40-45 dB, not 70+ dB, at fs = 1.92 MS/s (see 3.4).
5. **Cost:** finished Lite goes from about $55 to about **$80** at 100 pcs (range $70-92 depending on ADC price). Suggested retail: **$129-149** (core $139). The old $99-129 target no longer holds a sane margin at $80 cost.

---

## 1. Candidate ADCs

### 1.1 Comparison table

| | **AD7380** (primary) | **ADS9326** (backup) | AD7381 / AD7383 (same footprint as AD7380) | AD7357 | SGM51633S2 (watch item) |
|---|---|---|---|---|---|
| Vendor | Analog Devices | Texas Instruments | Analog Devices | Analog Devices | SG Micro (China) |
| Bits / channels | 16 / 2 simultaneous | 16 / 2 simultaneous | 14-bit (AD7381), 16-bit pseudo-diff (AD7383) / 2 | 14 / 2 simultaneous | 16 / 2 simultaneous |
| Rate per channel | 4 MS/s [DS] | 3 MS/s [DS] (ADS9327 sibling: 5 MS/s) | 4 MS/s [DS] | 4.2 MS/s [DS] | 3 MS/s [DS] |
| Input | True differential, +/-VREF, CM 0.2 to VREF-0.2 V [DS] | True differential, +/-VREF, each input 0..AVDD, CM = VCMOUT +/-40 mV [DS] | AD7381 diff; AD7383 pseudo-diff [DS] | Differential, VCM +/- VREF/2 (VREF 2.048 V internal), CM 0.5-1.6 V [DS] | "Unipolar fully differential", range not stated [DS] |
| SNR typ | 92.5 dB (3.3 V ext ref), about 91.1 dB (2.5 V int ref) @1 kHz [DS]; 89 dB @100 kHz [DS] | 93.7 dB (5 V), about 91 dB (3.3 V) @2 kHz [DS] | AD7381: 85.4 dB [DS]; AD7383: 87.5 dB [DS] | 76.5 dB @500 kHz [DS] | 93 dBFS (ch A), 91 dBFS (ch B) @2 kHz [DS] |
| THD / SFDR | THD -113 dB, SFDR -110 dB @1 kHz; THD -104 dB @100 kHz [DS] | THD -115 dB / SFDR 115 dB @2 kHz; -100/100 dB @1 MHz [DS] | not retrieved | THD -80 dB, SFDR -82 dB @500 kHz [DS] | THD -110 dB (A) / -105 dB (B); SFDR not stated [DS] |
| Reference | Internal 2.5 V, 1 ppm/C typ [DS] | Internal (2.5 V at 3.3 V AVDD; 4.096/2.5/3.3 V at 5 V) [DS] | Internal 2.5 V [DS] | Internal 2.048 V [DS] | Internal / buffered ext / ext [DS] |
| Supply | VCC 3.0-3.6 V (+VLOGIC) [DS]; 83 mW typ [DS] | AVDD 3.1-3.5 or 4.5-5.5 V; **plus a 1.8 V rail (1.75-1.85 V)**; IOVDD 1.75-3.5 V [DS] | 3.0-3.6 V [DS] | VDD 2.5 V +/-10%, VDRIVE 2.25-3.6 V [DS] | single 5 V [DS] |
| Serial interface | SPI, 1 or 2 data lines (SDOA/SDOB). **16 SCLK/conversion (2-wire), 32 (1-wire)**, +CRC option [DS] | SPI, 1/2/4 lanes, daisy-chain [DS] | same as AD7380 | 16 SCLK per read (32 on one line) [DS] | SPI + byte-parallel [DS] |
| SCLK max | 80 MHz (12.5 ns min period) [DS] | 80 MHz [DS] | 80 MHz | 80 MHz [DS] | not stated |
| Hardware oversampling/averaging | Yes (normal average OSR, resolution boost) [DS] | Yes (averaging; moving average keeps full rate) [DS] | Yes | No (not mentioned) | "Data averaging" [DS] |
| Package | 16-lead LFCSP 3x3 mm, 0.5 mm pitch [DS] | VQFN-HR 22-pin 3.5x3.5 mm [DS] | 16-lead LFCSP 3x3 mm | TSSOP-16 (4.4 mm body) or LFCSP-18 [DS] | TQFN-5x5-32 [DS] |
| Status | Production [DS] | Active [DS] (new: datasheet May 2025) | Production | Production [DS] | Active [DS] |
| Price | 1ku list $19.50 [DS]. DigiKey (cut tape) $45.61 / 1, $34.30 / 100 [DIST] | ADS9327VAER (5 MS/s sibling): EUR 21.70 @3,000 units ex-VAT [DIST]. ADS9326 price not retrieved | AD7383 DigiKey: $40.10 / 1, $29.84 / 100, $26.50 / 1500 reel [DIST]. AD7381 price not retrieved (1ku list likely about $14-19 [EST]) | 1ku list $18.10 [DS]. Mouser: $27.74 / 1, $26.01 / 96 [DIST] | not published; **my guess $10-15 @100 [EST, low confidence]** |
| Stock / lead time | DigiKey 1,178 in stock, lead 52 wk [DIST]; Arrow: out of stock [DIST] | DigiKey: not stocked, lead 26 wk [DIST] | AD7383 DigiKey 1,254, lead 52 wk [DIST] | Mouser: 2 pcs [DIST] | unknown |
| LCSC / JLCPCB | LCSC C578426 (AD7380BCPZ-RL7), C650888 (-RL). Stock/price not retrievable | no LCSC listing found | AD7381-4: LCSC C7459594 (4-ch variant only) | JLCPCB C650854, **Extended** part [DIST] | no LCSC listing found |

### 1.2 Notes per candidate

- **AD7380.** Best electrical fit and the only one with a verified, simple 2-lane readout: 16 SCLK per conversion on SDOA and SDOB, so at 72 MHz SCLK a frame takes 222 ns. It runs from a single 3.3 V rail. The datasheet recommends ADA4896-2, ADA4940-2 or ADA4807-2 as the driver, with a charge-kick RC of R = 33 ohm, C1 = 68 pF, C2 = 330 pF. The corner of that RC is about 6-7 MHz [EST], so it does not limit our band. Input bandwidth is 25 MHz and input capacitance is 18 pF in track mode. Weak points: price, a 52-week distributor lead time, and the LFCSP-16 needs a decent PCB process (JLCPCB handles 3x3 QFN fine).
- **ADS9326.** Slightly better SNR and an explicit 1 MHz THD/SFDR figure (-100 dB), and a 5 V AVDD option gives 93.7 dB SNR. Downsides: the extra 1.8 V rail (a small LDO), the 22-pin VQFN-HR (dual-row, more awkward for hand rework), no LCSC listing, and DigiKey does not stock it. TI's reference design for a +/-500 kHz-bandwidth drive uses a THS4552, so TI also expects a differential driver here.
- **AD7381 / AD7383.** Pin-compatible with the AD7380 family footprint, so they are the cheap fallback if 14-bit is acceptable (85.4 dB SNR is still about 14 bits of dynamic range) or if you want pseudo-differential inputs (AD7383, 87.5 dB). The AD7383 DigiKey price is not lower than the AD7380 ($29.84 @100), so only the 14-bit AD7381 may save money, and I could not retrieve its price.
- **AD7357.** The friendliest package (TSSOP-16, on JLCPCB as an Extended part) and the lowest SNR of the group. At 500 kHz input it gives SNR 76.5 dB, THD -80 dB, which is mediocre. Needs a 2.5 V rail. A good prototype/bring-up part, not a product part.
- **SGM51633S2.** Dual 16-bit 3 MS/s, 93/91 dBFS SNR, single 5 V, TQFN-5x5-32, SPI + parallel. It is the only domestic dual simultaneous 16-bit >=3 MS/s part I found. No price, no stock, max SCLK and data-lane details not on the product page (the PDF datasheet is linked from the page but I could not read it). Worth ordering samples to check, not a design-in candidate yet.
- **Single-channel pairs.** Two single-channel ADCs with a shared CNV are simultaneous too, but they do not save money. Example: SG Micro SGM51623D (16-bit, 2 MS/s, 96 dBFS SNR, MSOP-10) lists $28 at 1-24 pcs and $10.40 at 1,000-9,999 pcs [DS page]. A pair is about $21 at 1k plus an external 4.096-5.1 V reference, and it needs two SPI ports or a more complex mux. No gain.

### 1.3 Rejected (and why)

| Part | Reason |
|---|---|
| TI ADS8354 (16-bit, 2 ch) | **700 kS/s only** [DS]. LCSC C2670706. Too slow. |
| TI ADS7854 (14-bit, 2 ch) | **1 MS/s**, 85-88 dB SNR, THD -95 dB, 5 V analog [DS]. EUR 12.03 @3k units, DigiKey stock 0 [DIST]. 1 MS/s complex means no guard band for +/-500 kHz. |
| TI ADS8363 (16-bit, 2 ch) | 1 MS/s [DIST description], LCSC C544606 from $26.23, 35 in stock [DIST], VQFN-32 5x5. Pricey for a 1 MS/s part. |
| TI ADS7863 (12-bit, 2 MS/s) | **Not recommended for new designs** [DS]. 71 dB SNR. LCSC C179694 from $15.51, 5 in stock [DIST]. |
| TI ADS9227 | Not found as a current part; the family I found is ADS9326/ADS9327. |

---

## 2. Feasibility on CH32V305

### 2.1 Facts from the WCH CH32V303/305/307/317 datasheet V3.6 [DS]

| Item | Value |
|---|---|
| Core | QingKe V4F, RV32IMAFC, single-precision FPU, **single-cycle multiply**, hardware divide (about 5 cycles). **No DSP/SIMD extension** mentioned. Max 144 MHz, zero-wait. |
| SPI | 3x SPI. **Max SCK 72 MHz in both master and slave** (table 4-28). Rise/fall 8 ns at 30 pF. APB1 and APB2 are both specified up to 144 MHz, so /2 gives 72 MHz and /4 gives 36 MHz. SPI1 is drawn with the APB2 group in the block diagram; SPI2/SPI3 with APB1. |
| I2S | Two I2S (on SPI2/SPI3). **Table 4-29 gives an I2S clock max of 8 MHz** (see 2.6). |
| DMA | 2 controllers, 18 channels total (DMA1: 7, DMA2: 11). SPI is a DMA peripheral. |
| SRAM / flash | V305 table lists FB and GB variants as **128 KB flash / 32 KB SRAM**, and the CC variant as 256 KB / 64 KB (configurable). |
| USB | **USBHS with internal 480 Mbps PHY**, device mode, 16 endpoints, all except EP0 allow 1024-byte packets with optional double buffering. |
| GPIO | Max 50 MHz at 30 pF. |

JLCPCB part C5123443 (CH32V305FBP6, TSSOP-20, **Extended**) is the LCSC/JLC listing for the small package.

### 2.2 SPI bandwidth and framing

Data rate: 2 ch x 16 bit x 2 MS/s = 64 Mbit/s as in the brief. I recommend a base sample rate of **fs = 1.92 MS/s** (see 2.5). That gives 61.4 Mbit/s = **7.68 MB/s** of payload [EST].

| Scheme | SCLK needed @1.92 MS/s | Verdict [EST] |
|---|---|---|
| 1 data line, 32 SCLK per pair (AD7380 1-wire) | 32 x 1.92 M = 61.4 MHz minimum, so **72 MHz** (144/2) in practice, frame 444 ns of the 521 ns period | Works on paper at 72 MHz; only 77 ns for CS high, acquisition and DMA turnaround. Tight. |
| 2 data lines, 16 SCLK each (AD7380 2-wire) | 30.7 MHz minimum, so 36 MHz (144/4) gives 444 ns frame, or **72 MHz gives a 222 ns frame** | Preferred. 72 MHz leaves 300 ns of slack per sample. 36 MHz only works if the ADC allows read-during-conversion and a short CS gap. |

Two lines need two SPI receivers on one clock. A workable arrangement is: SPI1 = master (generates SCLK, receives SDOA on MISO, RX DMA), SPI2 or SPI3 = slave (SCLK pin wired externally to the same SCLK net, receives SDOB, RX DMA). A third option is a single SPI on one line at 72 MHz.

CS/CNV framing is the awkward part. The CH32 SPI is STM32F1-like and has no NSS-pulse mode. The usual fix is: a timer (TIM1/TIM8 on APB2, 144 MHz) produces the CS pulse by PWM and also triggers a DMA channel that writes a dummy 16-bit word into SPI1_DATAR, which starts the 16-clock burst a fixed few cycles after CS falls. The AD7380 needs CS-fall to first-SCLK-fall of at least 0.4 ns (tSCLKED), CS high at least 10 ns, tCYC at least 250 ns and acquisition at least 110 ns [DS], all of which a 521 ns period satisfies. **Risk to verify on an eval board:** at 72 MHz the capture margin on MISO (half-period 6.9 ns, minus ADC clock-to-output, minus board delay, minus the MCU's input setup) could be negative. The CH32 SPI has no delayed-sampling feature. Fall-back is 36 MHz with 2 lanes, which works if the ADC accepts the shorter gap.

At 1.92 MS/s, DMA load is 2 words per 521 ns per lane, which is trivial. Use ping-pong buffers of about 4 KB per lane.

### 2.3 USB HS throughput

- Wide mode payload: 7.68 MB/s = 61 Mbit/s [EST], about 13% of the 480 Mbit/s raw rate. Bulk IN with 512-byte packets is about 15,000 packets/s, about 1.9 packets per 125 us microframe.
- Theoretical HS bulk limit is about 53 MB/s; real devices commonly reach 30-40 MB/s [MEM]. **I did not find an independent benchmark of the CH32 USBHS device**, so sustained throughput is unverified. 7.7 MB/s is low enough that it should be fine, but measure it.
- Compat mode: 192 kHz x 2 ch x 24 bit = 1.15 MB/s; trivial.
- Host-side: with 8-32 queued URBs of 16-64 KB in libusb on the Pi 4 xHCI, the controller drains the device without CPU involvement, so the 32 KB device SRAM only needs to ride out microframe-level jitter. Gaps appear only if the host stops queueing URBs. Add a sequence counter to the packet header so the SoapySDR driver can detect and report dropped blocks.
- UAC2 and the vendor bulk stream should be selectable modes (control request or alternate setting), not simultaneous.

### 2.4 SRAM budget (32 KB)

Rough plan [EST]: ADC ping-pong 2 x 4 KB x 2 lanes = 16 KB is the maximum, but 2 x 2 KB x 2 lanes = 8 KB (about 0.27 ms per half) is enough; USB endpoint buffers 4 x 512 B = 2 KB; CIC/FIR state about 1 KB; stack and misc about 4 KB. Total about 15 KB. Fits, with no room for deep queues. The CC variant (64 KB) is a cheap insurance if the firmware grows.

### 2.5 CPU budget for decimating to 192 kHz (UAC2 compat mode)

Choose fs so the ratio is an integer: **fs = 1.92 MS/s = 144 MHz / 75** (timer ARR 74), decimation 10 to exactly 192 kHz. The brief's 2 MS/s gives a ratio of 10.4167, which would need a fractional resampler; avoid it.

Proposed chain (integer, I and Q processed together):

| Stage | Work | Cycles per second [EST] |
|---|---|---|
| CIC, N = 6, R = 5, 1.92 M -> 384 kS/s | integrators: 12 adds + unpack per input pair, about 17 instr x 1.92 M | about 33 M |
| Comb sections at 384 kS/s | about 30 instr per output pair x 384 k | about 12 M |
| FIR /2, 41-tap symmetric (droop compensation + stopband), 384 -> 192 kS/s | about 21 MAC/channel at about 4 cycles = 170 cycles per output pair x 192 k | about 32 M |
| ISR/DMA/USB/UAC2 packetising overhead | | about 8-10 M |
| **Total** | | **about 85-90 Mcycles/s = about 60% of 144 MHz** |

Why N = 6: CIC N=6, R=5 droop is -4.6 dB at 90 kHz (compensated by the FIR), and alias rejection into the +/-90 kHz audio band from 294 kHz is about -64 dB [EST, computed]. N = 5 gives only -54 dB.

Verdict: **feasible but not generous.** Uncertainty is +/-30%; hand-written assembly or at least register-pinned C is needed for the integrators. If it proves too tight: (a) drop the compat mode to 96 kHz, halving the FIR work; (b) use the ADC's hardware averaging (AD7380 and ADS9326 both have it) to take a /2 or /4 stage out of the MCU, at the cost of a worse alias profile than a CIC [needs datasheet check]; (c) let the Pi do all decimation and declare UAC2 compat as a best-effort legacy mode.

### 2.6 Side finding that may affect the existing PCM1820 design

The datasheet fetch reported "I2S clock max 8 MHz" (table 4-29), and another section quoting an audio sample-rate range of 8 kHz to "562.2 kHz" (which looks like a typo, with section 2.5.11 saying 8-192 kHz). A TDM/I2S link from the PCM1820 at 192 kHz with 32-bit slots needs BCLK = 12.288 MHz, which would exceed 8 MHz; 16-bit slots need 6.144 MHz, which fits. **Worth checking in the reference manual** whether I2S slave mode has the same limit, because it affects whether the current 192 kHz path works as designed. It is irrelevant to the new SPI-based path.

### 2.7 Verdict and fallbacks

CH32V305 is **not too weak** for the wide mode (a DMA pipe, a USB pipe, and almost no CPU). It is **borderline for UAC2 decimation** (about 60% CPU, estimated). Real risks: SPI 72 MHz timing, 32 KB SRAM, USBHS maturity. Fallbacks, in order:

1. Stay on the CH32V305 and halve the compat rate or push decimation partly into the ADC (hardware averaging).
2. **CH32H417** (WCH, released 2025-12-31 [cnx-software]): dual core, QingKe V5F up to 400 MHz plus V3F at 144 MHz, 896 KB SRAM, USB 3.0 + USB HS + FS, "32-bit 125 MHz UHSIF", QFN-68/88/128. Eval board $19.99 pre-order [cnx]. Very new; supply and docs are unproven.
3. CH32V205 (192 MHz, 480 Mbps USB HS with PHY, but **only 32 KB SRAM and 2 SPI** [cnx]): slightly faster clock, but not a real upgrade for this job.
4. Non-WCH options [MEM, not researched]: STM32F723/F733 (on-chip HS PHY), STM32 H7/U5 families (some have an internal HS PHY), ESP32-P4 (USB HS, large SRAM; fits Sergey's earlier front-panel idea). RP2040/RP2350 have only full-speed USB (12 Mbit/s) and cannot carry the 61 Mbit/s wide stream.

---

## 3. Analog changes

### 3.1 QSD sampling capacitors

Tayloe-detector baseband response is a single-pole low-pass, **f(-3 dB) = 1 / (2 pi R_eff C)**, where R_eff is about 4 x (R_source + R_switch): each capacitor is connected to the source only one quarter of the time [Tayloe-detector article, https://lea.hamradio.si/~s53dz/arhiv/7-SDR/doc/303Tayloe58.pdf; that article quotes R_eff of about 200 ohm for a 50 ohm system]. This is the same model as my own first-principles derivation (tau = 4RC). The article's own worked example disagrees with its formula, so I rely on the formula, not the example.

With R_eff = 220 ohm (assumed: 4 x (50 + 5 ohm), a 50 ohm source after the pad plus CBT3253 Ron about 5 ohm [MEM]), **substitute your real number**:

| C | f(-3 dB) [EST] | Droop at 500 kHz [EST] | Droop at 960 kHz |
|---|---|---|---|
| 15 nF (current) | 48 kHz | n/a | n/a |
| 10 nF (plan for 192 kHz) | 72 kHz | n/a | n/a |
| 1.5 nF | 480 kHz | 3.1 dB | 7.0 dB |
| 1.0 nF | 720 kHz | 1.8 dB | 5.0 dB |
| 680 pF | 1.06 MHz | 0.9 dB | 3.3 dB |
| 470 pF | 1.54 MHz | 0.5 dB | 1.9 dB |

Recommendation: **C0G/NP0, 470-680 pF**, 0603 or 0805, 2% or better so I/Q match. The droop is a smooth first-order shape that the host can correct digitally. Reserve footprints for 1 nF so you can tune after measuring the real R_eff.

Observation: the plan of 10 nF for 192 kHz gives only a 72 kHz pole under this model, which would already attenuate the +/-96 kHz edge by about 3 dB. If your real R_eff is lower than 220 ohm, the numbers shift in your favour; measure it.

Since the analog side no longer needs to be tuned to 192 kHz, **the compat mode is purely digital** (same analog path, MCU decimates). That is a simplification.

### 3.2 Gain stage (MCP6022, gain 10)

- MCP6022: 10 MHz GBW [per brief]. At gain 10 the closed-loop bandwidth is about 1 MHz, so at 500 kHz you already lose about 1 dB and gain phase error, before adding any filtering. Not enough for +/-500 kHz, and it leaves nothing for an anti-alias response. Its noise is also higher (about 8.7 nV/rtHz [MEM]).
- **Recommended: TI OPA2365AIDR** [DS/DIST]: 50 MHz GBW, 4.5 nV/rtHz at 100 kHz, rail-to-rail in/out, 2.2-5.5 V single supply, SOIC-8 (3.9 mm narrow body). LCSC **C130011**, "from $1.077", **6,095 in stock** (cached page 2026-11-15) [DIST]; DigiKey China: CNY 26.94 @100 incl. 13% VAT, 720 in stock [DIST]. At gain 10 this gives about 5 MHz closed-loop bandwidth, which is 10x the span edge.
- Rejected for this role: **THS4551** fully differential amp (135 MHz GBW, 3.3 nV/rtHz, 2.7-5.4 V) at LCSC C2860660, **$10.88 from, 7 in stock** [DIST]. Excellent part, but price and stock rule it out. ADA4807-2 (3.1 nV/rtHz, 180 MHz [MEM]) is the ADI-recommended AD7380 driver but I found no LCSC listing.

### 3.3 Driving the ADC inputs

The QSD outputs I+/I- and Q+/Q- are naturally differential, but the existing design collapses them with a difference amp into a single-ended signal. Two routes:

- **Cheap: single-ended drive.** Difference amp (OPA2365, gain 10) -> AA filter -> ADC IN+, with IN- held at VCM. Costs about 6 dB of the ADC's full scale, so SNR drops from about 91 dB to about 85 dB [EST]. Still more than 14 bits of dynamic range. Fewer parts, one dual op-amp per filter section.
- **Full: pseudo-differential from the I+/I- pair.** Separate gain-10 amps on I+ and I- (referenced to VCM), then a differential filter. Two extra op-amp sections per channel; keeps the full 91 dB. Needs VCM matched to the ADC (AD7380: VCM = VREF/2 = 1.25 V with the 2.5 V internal reference; ADS9326: VCMOUT +/-40 mV).
- ADC input RC (kick-back filter): AD7380 datasheet R = 33 ohm, C1 = 68 pF, C2 = 330 pF; the ADS9326 reference design uses about 180 ohm series with a 470 pF differential cap. Both corners are in the MHz range and do not affect the signal band [DS].

### 3.4 Anti-alias filter: the unavoidable compromise

At fs = 1.92 MS/s the Nyquist edge is 960 kHz. For a +/-500 kHz display, anything in the RF input that lands at offsets of 1.42 MHz or more from the LO folds into the displayed span. The only analog filtering in the chain is the first-order Tayloe pole plus whatever active stage you add. My estimates [EST, Butterworth magnitude formula]:

| Filter (fc about 650-700 kHz) | Attenuation at 1.42 MHz | At 2.0 MHz | Op-amp sections |
|---|---|---|---|
| 4th-order Butterworth (2 x Sallen-Key, 1 dual per I/Q pair) + Tayloe pole | about 28 dB | about 43 dB | 2 duals |
| 6th-order Butterworth (3 x Sallen-Key) + Tayloe pole | about 45 dB | about 65 dB | 3 duals |

HF has strong out-of-span signals (broadcast, 60+ dB over the noise floor), so a 28 dB alias floor would show ghosts. Recommended: **6th-order**, three OPA2365 packages per I/Q pair (use two for the filter and one for the gain stage, or a Chebyshev/elliptic section for a steeper skirt). Options to relax this: run the ADC faster in wide-only mode (the AD7380 reaches 4 MS/s; ADS9326 3 MS/s), accepting more SPI timing risk and (for compat mode) double the decimation work. I would not start there.

---

## 4. Cost delta at 100 pcs

All figures [EST] unless stated; the ADC lines are anchored on the [DS]/[DIST] prices in section 1. The PCM1820 and MCP6022 prices are my assumptions, not verified.

| Line | AD7380 (primary) | ADS9326 (backup) | SGM51633S2 (if it works) |
|---|---|---|---|
| Remove PCM1820 | -2.50 | -2.50 | -2.50 |
| Remove MCP6022 | -0.60 | -0.60 | -0.60 |
| Add dual ADC | +25 (range 22-34; DigiKey @100 is $34.30 [DIST], 1ku list is $19.50 [DS]) | +22 (range 20-25) | +12.5 (range 10-15, unverified) |
| Add 3x OPA2365 | +4.00 (LCSC from $1.08 each [DIST]; I assume about $1.3) | +4.00 | +4.00 |
| Passives (C0G caps, filter resistors), ADC decoupling, LDO | +1.50 | +2.00 (extra 1.8 V LDO) | +1.50 |
| **Delta** | **+27.4** (DigiKey-priced: +36.7) | **+25.4** | **+14.9** |
| **Receiver** (was $17) | **about $44** | **about $42** | **about $32** |
| **Finished Lite** (was about $55) | **about $82** (DigiKey-priced: about $92) | **about $80** | **about $70** |

Working figure: **finished Lite = about $80 at 100 pcs** (range $70-92). The ADC alone accounts for most of the increase; the op-amp changes are about +$3.5 net.

### 4.1 Retail range and market comparison

- Old plan: cost $55, retail $99-129, a 1.8-2.35x multiple.
- At the same multiple on $80 you would get $144-188, which lands on top of the Airspy HF+ Discovery ($169) and the RX888 MkII ($150-190). That is not credible for a product with a narrower job.
- **Suggested retail: $129-149 (core price $139)**, giving gross margin of about 38-46% before payment fees, shipping and returns [EST]. If the SGM51633S2 validates (cost about $70), $119-129 is possible.
- A two-SKU option protects the original price point: keep **"Lite-192" (PCM1820 path, cost about $55, retail $99-129)** and add **"Lite-Wide" (this design, cost about $80, retail $139-149)**. This costs a second firmware/BOM variant.

| Product | Price (from brief) | Comment |
|---|---|---|
| MSI.SDR clones | $29-65 | Cheap 12-bit wideband, not comparable on dynamic range, but it sets the floor for "SDR adapter" |
| RX888 MkII | $150-190 | Direct-sampling HF coverage |
| Airspy HF+ Discovery | $169 | The closest functional rival for HF panoramas |
| RSPdx-R2 | $219 | Premium, much wider |
| **rig-iq Lite-Wide (proposed)** | **$129-149** | Undercuts Airspy and RX888; its pitch is the RF-sense TR switch and RigStation integration, not raw SDR specs |

I did not re-verify the competitor prices; the brief's numbers are used as given. (An rtl-sdr.com article indicates Airspy ran a 20% summer sale in 2026, so street prices may be below list.)

---

## 5. Recommendation

**Primary: ADI AD7380BCPZ-RL7.**
1. Verified 2-lane, 16-SCLK readout and an 80 MHz SCLK limit, which fits the CH32 SPI at 72 MHz with slack.
2. 4 MS/s capability gives a path to 2x oversampling later.
3. Single 3.3 V supply, internal 2.5 V reference, no extra rails.
4. Small 3x3 LFCSP-16 and an existing LCSC listing (C578426).
5. SNR 92.5 dB, THD -113 dB, SFDR 110 dB; strong enough that the ADC is not the limiting block.
6. The AD7381 (14-bit) and AD7383 (pseudo-differential) share the pinout, so one footprint covers a cost-down.
7. Drawbacks: price ($34.30 @100 at DigiKey), 52-week lead time at distributors; buy early or via LCSC/brokers.

**Backup: TI ADS9326.** Different vendor and supply chain, very good dynamic performance, 3.3 V or 5 V analog, hardware averaging, 80 MHz SCLK. Not pin-compatible, so it needs a separate footprint (and a 1.8 V LDO); carry it as a second-source respin option, not a populated alternate. Check TI store stock before committing.

**Also do:** order SGM51633S2 samples (cost-down experiment) and AD7357 on a TSSOP adapter (cheap bring-up while the 3x3 LFCSP boards are in fab).

### Open items to verify before layout
1. CH32V305 SPI1 master + SPI2/3 slave capturing the AD7380 two lanes at 72 MHz (and the 36 MHz fallback); eval board plus a logic analyser.
2. CS/SCLK framing via TIM + DMA, jitter, and AD7380 CS-to-SCLK timing.
3. Sustained USBHS bulk IN throughput (target at least 15 MB/s, 2x margin) on the CH32V305 and on a Raspberry Pi 4 host.
4. The CH32V305 I2S 8 MHz limit (affects the existing PCM1820 plan, see 2.6).
5. Real R_eff of the QSD (switch Ron, pad, transformer) to pick C.
6. LCSC/JLCPCB live stock and price for AD7380 / ADS9326 / OPA2365 at 100 pcs (blocked from here).
7. SGM51633S2 full PDF (max SCLK, lanes, price).
8. AD7380 oversampling/average mode: whether it can take a /2 or /4 stage out of the MCU.

---

## 6. Sources

Datasheets / vendor pages
- AD7380 product page: https://www.analog.com/en/products/AD7380.html
- AD7380/AD7381 datasheet: https://www-cce.cldnet.analog.com/media/en/technical-documentation/data-sheets/AD7380-7381.pdf
- AD738x family: https://www.analog.com/en/lp/001/ad738x-family.html
- AD7383 product page: https://www.analog.com/en/products/ad7383.html
- AD7357 product page: https://www.analog.com/en/products/ad7357.html ; datasheet: https://www.analog.com/media/en/technical-documentation/data-sheets/ad7357.pdf
- TI ADS9326: https://www.ti.com/product/ADS9326 ; datasheet (ADS9326/ADS9327): https://www.ti.com/lit/gpn/ads9326
- TI ADS8354: https://www.ti.com/product/ADS8354 ; ADS7854: https://www.ti.com/product/ADS7854 ; ADS7863: https://www.ti.com/product/ADS7863
- SG Micro SGM51633S2: https://www.sg-micro.com/product/SGM51633S2 ; SAR list: https://sg-micro.com/products/sar ; SGM51623D: https://sg-micro.com/product/SGM51623D
- WCH CH32V303/305/307/317 datasheet V3.6: https://atta.szlcsc.com/upload/public/pdf/source/20251125/FE8518A8A3DABFE0EABCF78F732726D9.pdf
- CH32V205 article: https://www.cnx-software.com/2026/04/14/192-mhz-wch-ch32v205-risc-v-mcu-offers-a-480-mbps-usb-2-0-interface/
- CH32H417 article: https://www.cnx-software.com/2026/01/03/wch-ch32h417-dual-core-risc-v-mcu-offers-usb-3-0-500mb-s-uhsif-and-fast-ethernet-interfaces/
- Tayloe detector article: https://lea.hamradio.si/~s53dz/arhiv/7-SDR/doc/303Tayloe58.pdf

Distributors
- DigiKey AD7380BCPZ-RL7: https://www.digikey.com/en/products/detail/analog-devices-inc/AD7380BCPZ-RL7/9953921
- DigiKey AD7383BCPZ-RL7: https://www.digikey.com/en/products/detail/analog-devices-inc/AD7383BCPZ-RL7/15287323
- DigiKey AD7381BCPZ-RL7: https://www.digikey.com.br/en/products/detail/analog-devices-inc/AD7381BCPZ-RL7/9921412 (price not shown in the fetched part of the page)
- Arrow AD7380BCPZ-RL7 / AD7381BCPZ-RL: https://www.arrow.com/en/products/ad7380bcpz-rl7/analog-devices , https://www.arrow.com/en/products/ad7381bcpz-rl/analog-devices
- Mouser AD7357YRUZ: https://www.mouser.com/c/?q=AD7357
- DigiKey ADS9327VAER: https://www.digikey.de/en/products/detail/texas-instruments/ADS9327VAER/27802378
- DigiKey ADS7854IRTER: https://www.digikey.de/en/products/detail/texas-instruments/ADS7854IRTER/4946338
- LCSC AD7380BCPZ-RL7 (C578426): https://lcsc.com/product-detail/Analog-to-Digital-Converters-ADC_Analog-Devices-AD7380BCPZ-RL7_C578426.html (listing exists; price/stock not retrievable)
- LCSC ADS8363 (C544606): https://www.lcsc.com/product-detail/C544606.html ; ADS7863 (C179694): https://www.lcsc.com/product-detail/C179694.html ; ADS8354IRTET datasheet (C2670706): https://lcsc.com/datasheet/lcsc_datasheet_2303011500_Texas-Instruments-ADS8354IRTET_C2670706.pdf
- LCSC OPA2365AIDR (C130011): https://www.lcsc.com/product-detail/C130011.html ; DigiKey CN: https://www.digikey.cn/en/products/detail/texas-instruments/OPA2365AIDR/3505181
- LCSC THS4551IDGKT (C2860660): https://www.lcsc.com/product-detail/C2860660.html
- JLCPCB AD7357YRUZ-RL (C650854): https://jlcpcb.com/partdetail/AnalogDevices-AD7357YRUZRL/C650854/C650854 ; CH32V305FBP6 (C5123443): https://jlcpcb.com/partdetail/wch_jiangsu_Qin_heng-CH32V305FBP6/C5123443
- Airspy summer sale note: https://www.rtl-sdr.com/airspy-2026-summer-sale-20-off-all-airspy-products/
