# rig-iq Lite: TV/SDR bridge chip (RTL2832U, MSi2500) as "ADC + USB" behind the QSD

Research date: 2026-12-07. Research and light numeric estimation only; no hardware, no git. Follow-up to `/home/claude/rig-iq-wideband-adc.md` (AD7380 path, finished about $80) and `/home/claude/rig-iq-audio-adc-384-768.md` (AK5552 @384 kHz, finished about $60).

Tag legend on every number: **[DS]** vendor datasheet (here: the Realtek RTL2832U Rev 1.4 confidential datasheet, see 2.1 for provenance), **[SRC]** source code I read (librtlsdr master, Linux kernel msi2500.c), **[DIST]** distributor/broker page (date = date of the page copy the fetch tool returned; some are cached), **[PUB]** published third-party measurement or article, **[EST]** my estimate/calculation, **[MEM]** memory, not re-verified.

Limits of this research (honest list):
- LCSC, JLCPCB and DigiKey are not scrapable from here (Akamai blocks / empty search pages). **I could not obtain an LCSC or JLCPCB listing, stock or price for RTL2832U or MSi2500.** Absence in my search results is not proof of absence.
- The MSi2500 has no public datasheet that I could retrieve; what I know comes from the Linux driver, SDRplay documents about the RSP1 and forum/blog articles.
- SoapyMiri's repository page could not be read (fetch service rate limit / error), so its license is unverified.

---

## 0. Bottom line

1. **Technically the RTL2832U works as a tuner-less "dual 8-bit ADC + DDC + USB 2.0 HS" behind a QSD.** The silicon has a true Zero-IF mode with both I and Q differential ADC inputs, AC-coupled, with automatic DC cancellation and I/Q mismatch compensation [DS]. librtlsdr already drives that exact register set for E4000/FC0012/FC2580-type zero-IF tuners, and with no tuner present it can be put into it with one call (`rtlsdr_set_direct_sampling(dev, 0)`) [SRC]. Span at 2.048-2.4 MS/s is roughly +/-0.9 to +/-1.0 MHz usable [EST], about 2x the AD7380 plan and 9x the AK5552 plan.
2. **But dynamic range is poor and cannot be fixed by the QSD:** 8-bit output, estimated about 85 dB noise-floor-to-full-scale in 500 Hz and about 70 dB two-tone spur-free in the ADC alone [EST], versus 125-131 dB and >100 dB for AD7380 and AK5552 [DS-derived EST]. On a busy 40 m evening without a preselector the RTL path is ADC-limited by roughly 15-30 dB; the QSD itself (about 95 dB SFDR [EST]) would be wasted.
3. **Supply is the real blocker.** RTL2832U is not on the DigiKey/Mouser franchise lines (a DigiKey forum answer in 2023 says DigiKey does not carry it [DIST]); the only loose-chip offers I found are brokers at **about $17-25 each** at 1-20 pcs [DIST OEMsTrade, undated cache], with no visible date codes and obvious counterfeit/relabel risk. RTL-SDR Blog says the V4's R828D tuner is out of production and the V4L's R828S is a one-year stockpile [PUB 2026-05-14, 2026-08-11], and the RTL-SDR ecosystem is visibly shaky (tuners, not the RTL2832U itself, are EOL). I found no EOL notice for the RTL2832U itself.
4. **MSi2500 is not a viable part:** no public datasheet, Mirics is gone (website no longer resolves; zero stock at LCSC/JLCPCB Feb-Nov 2026 per one article [PUB 2026-11-14]), chips in clones have a "mystery" origin, SDRplay API is closed and hardware-tied, and I cannot confirm that its analog inputs accept external baseband I/Q. **Reject.**
5. **Verdict:** QSD + RTL2832U is a clever "free firmware, free driver" experiment, but **not** a sensible product path for Lite, and **not** a sensible replacement for AD7380 as the wide SKU: it is 20-40 dB worse on dynamic range, supply is broker-only, and it only wins on span and (if the MCU is dropped) on effort. If you want to try it, do it as a **bench experiment with one RTL-SDR Blog V3 board modified** (2 hours of work, below), not as a design commitment. Ranking in section 7.

---

## 1. Availability and lifecycle

### 1.1 RTL2832U

| Item | Finding | Tag |
|---|---|---|
| Part | RTL2832U (DVB-T COFDM demod + USB 2.0), QFN-48 6x6 mm, 28.8 MHz crystal, "RTL2832U-GR"/"RTL2832UGR" are green/lead-free variants | [DS], [DIST] |
| Lifecycle | **No EOL/NRND notice found.** The RTL-SDR ecosystem EOL news is about tuners (R828D, R828S, R820T2), not the RTL2832U. CircuitDigest (2026-11-14) lists R828D/R828S/R820T2 and Mirics parts as EOL and describes the RTL2832U only as the original DVB-T chip; it does not call it EOL | [PUB https://circuitdigest.com/news/the-30-sdr-is-disappearing-as-the-tv-tuner-chips-inside-rtl-sdr-dongles-go-end-of-life, cached 2026-12-07] |
| Tuner situation (context) | RTL-SDR Blog V4: R828D no longer produced, "no more Blog V4 productions will be possible" (2026-05-14). V4L "lite" uses R828S, a "confirmed good stockpile" expected to last about one year; V5 news not before 2027 (post 2026-08-11, modified 2026-10-26). The R820T2 regular production ended around 2018 (CircuitDigest). RTL-SDR Blog V3 said to stay in production | [PUB https://www.rtl-sdr.com/rtl-sdr-blog-v4-end-of-line/ ; https://www.rtl-sdr.com/?p=66554] |
| What chip V5 uses | **Unknown.** RTL-SDR Blog says V5 is in early design, no news before 2027; no chip information published | [PUB 2026-08-11] |
| DigiKey | Not carried. A DigiKey forum thread (2023-03-31) asked for an RTL2832U alternative; the DigiKey reply: "DigiKey doesn't carry the product and has no alternative" | [DIST https://forum.digikey.com/t/alternative-for-rtl-sdr-rtl2832u/29884] |
| Mouser | Not found in any search. No franchised listing seen | [DIST, negative result] |
| LCSC / JLCPCB | **Could not verify.** Search returned many other Realtek parts (RTL8xxx Wi-Fi/BT) but no RTL2832U page; LCSC and JLCPCB search pages are not retrievable. Treat as "unknown, probably not stocked" | [negative result, low confidence] |
| Brokers (OEMsTrade aggregator, undated cache) | RTL2832U: Win Source 1,196 pcs, $25.31 @2, $20.76 @5, $19.47 @11, $16.87 @18; YIC International 1,300 pcs at $18.84 (flat 1-10,000); IC Components 3,380 pcs at $18.91 @1; GlobalTek 1.8 M pcs (RFQ, "OEM/CM only, no brokers"); Allelco 17,120 (RoHS marked "not compliant"); several RFQ-only. Variants RTL2832U-GR / UGR separately listed | [DIST https://www.oemstrade.com/search/rtl2832u] |
| Other broker | 1SourceComponents shows ~1,025 pcs "approximate", price "Request" | [DIST https://www.1sourcecomponents.com/availability/REALTEK--RTL2832U.htm] |
| Alibaba | The cached category page lists only complete dongles/receivers, no loose RTL2832U chips (cached 2026-10-18) | [DIST https://electronics.alibaba.com/product/rtl2832] |
| Price reality check | Brokers' $17-25 is small-lot "stock-photo" pricing. A volume channel price is presumably a few dollars (the RTL2832 *without* USB, a different part, shows $2.45-2.46 at YIC and IC Components) | [DIST]; "a few dollars at volume" is [EST] |
| Minimum order / risk | Realtek sells to module/dongle makers via distributors with trays (typ. 2,500 reel-class) [MEM]; for small lots you buy from brokers with no traceability. Counterfeit/relabel risk is real: RTL-SDR Blog reported its last third-party R828D stock "was counterfeit" (2026-08-11) | [PUB]; the rest [EST] |
| Datasheet | **Not public.** The Realtek document "RTL2832U DVB-T COFDM Demodulator + USB 2.0, Rev 1.4, 2010-11-01, marked confidential for development partners" (53 pages, with register descriptions) is hosted openly on a university homepage (see 2.1). Using it is a gray area; I read it for facts only | [DS], provenance caveat |

### 1.2 MSi2500 (and MSi001)

| Item | Finding | Tag |
|---|---|---|
| Part | Mirics MSi2500 USB bridge/ADC, used with the MSi001 tuner in SDRplay RSP1/RSP1A, FUNcube Dongle Pro+, CommRadio CR-1a, and "MSi.SDR" clones | [PUB https://www.rtl-sdr.com/photos-of-the-msi-sdr-dongle-a-new-sdrplay-rsp1-clone/] |
| Lifecycle | **De facto dead as a merchant part.** Mirics told a commenter it "has not distributed any chips in over 5 years" (article about the clone; commenter hearsay, article date about 2018) and the origin of clone chips is "a mystery"; CircuitDigest (2026-11-14): MSi2500 and MSi001 show **zero stock at JLCPCB and LCSC from February to November 2026**, and the Mirics website no longer resolves | [PUB], second one cached 2026-12-07 |
| Distributors | None found. avaq.com chip page returned empty; Alibaba shows only "MSi001"-related dongle listings | [negative result] |
| Datasheet | Not retrievable. Commenters mention datasheets for MSi2500/MSi001 exist (probably NDA leaks); the MSi001 R3v2.0 PDF is hosted at mikrocontroller.net but the file I fetched came back as an HTML error page, so unread | [PUB], unverified |
| Price in finished goods | MSi.SDR clones sell about $40-67 on AliExpress/eBay; RSP1A is a genuine SDRplay product | [PUB 2018-ish; chrismalau.com 2022] |

### 1.3 Other bridges I looked for

- **Fitipower FC0013 / FC0012 / FC2580 / E4000:** these are *tuners* (zero-IF or low-IF), not bridges. They still need a demod/bridge like the RTL2832U. Not useful here.
- **Other DVB-T/ISDB demods with raw baseband I/Q ADC inputs (Afatech AF9015/AF9035, ITE IT9137, Silicon Labs Si2168, MaxLinear etc.):** I found **no** documented mode that exposes raw I/Q samples to the host the way the RTL2832U's "SDR mode" does. In the RTL case this is a quirk (bypass of the TS path), not a feature, and nobody has found it on the others in public sources I could reach. Not pursued further.
- **RTL-SDR Blog V5 chip:** unpublished (see 1.1).
- **Dedicated USB-ADC bridges** (Cypress FX3, FTDI FT2232H/FT601, WCH CH569 HS, etc.) are a different class (needs an ADC + firmware) and not "mass-market TV bridge". Not covered here.

---

## 2. Interface: how baseband I/Q enters the chip

### 2.1 RTL2832U (read from the Realtek datasheet Rev 1.4 [DS], librtlsdr [SRC])

Provenance: the datasheet PDF read here is at https://homepages.uni-regensburg.de/~erc24492/SDR/Data_rtl2832u.pdf (downloaded 2026-12-07; Rev 1.4, 2010-11-01, marked confidential). It contains no analog input range and no ADC resolution figure; for those I rely on third parties.

**Pins [DS]** (QFN-48):

| Pin | Name | Function |
|---|---|---|
| 1 / 2 | VIP / VIN | Differential analog input, I path (positive/negative) |
| 4 / 5 | VQP / VQN | Differential analog input, Q path |
| 46 | VCMI | "Reference voltage for ADC AC-coupling" (common-mode bias for the inputs) |
| 48 | R12K | 10 kohm to ground (bias reference) |
| 6 | VINR | separate low-speed 7-bit ADC (RF level measurement), irrelevant here |

Reference schematic in the datasheet (Fig. 3, "IF or Zero-IF tuner interface") shows **1 nF series AC-coupling capacitors in each of the four input legs** [DS]. Section 8.2: "Tuner IF or Zero IF output is AC coupled to the RTL2832U differential ADC input. An external AC coupling capacitor is required" [DS]. So: AC-coupled, chip generates its own bias on VCMI, no DC level design needed on our side.

**Input range, impedance:** not in the datasheet. Third-party: E4000 zero-IF tuner drives it with 1 V p-p differential baseband (this is the E4000's output spec, from a hobbyist write-up that infers "+4 dBm", https://ko.datasheetq.com/pdf-html/190460/Realtek/2page/RTL2832.html [PUB, secondary]); the rtl-sdr.com Q-branch mod page measures about **3,330 ohm** input impedance and expects 200-250 ohm sources to be mismatched (https://www.rtl-sdr.com/rtl-sdr-direct-sampling-mode/ [PUB]). **My working assumption: about 1 Vpp differential full scale, a few kohm input impedance [EST, must be measured on the bench].** With a few kohm differential input, a 1 nF coupling cap gives a corner of tens of kHz, which would eat the low-frequency part of a QSD baseband (the interesting part around the LO); use **100 nF or larger** (corner below 1 kHz) [EST]. Series R (100-220 ohm) plus 100-220 pF at the pins is the usual way to tame sampling kick-back [EST].

**ADC and rates:** two ADCs sample at 28.8 MS/s (crystal-derived) [PUB https://www.pa3fwm.nl/technotes/tn20.html]; 8-bit I/Q data reach the host [PUB, same page]; N8UR on the osmocom list believes the internal converter is a very fast low-bit sigma-delta converted to 8-bit at 28.8 MS/s, but this was an unconfirmed belief [PUB https://lists.osmocom.org/pipermail/osmocom-sdr/2018-March/001680.html]. ADC resolution is **not given in the datasheet**; the common "ENOB about 7" is a community figure [PUB, kb1uif PDF: "$20 8bit ADC featuring an ENOB of 7"].

**Zero-IF mode in silicon [DS]:**
- Features list: "Supports Zero-IF input"; "Supports IF, low-IF (4.57 MHz) or zero-IF output" tuners.
- Table 4 ADC registers: `AD_EN_reg1` (page 0, 0x08 bit 6) enables ADC_Q; `AD_EN_reg0` (bit 7) enables ADC_I; `en_bbin` (page 1, 0xB1 bit 0) = "Enable Zero-IF input". Zero-IF mode = all three set to 1; IF mode = ADC_I only, `en_bbin`=0. `opt_adc_iq` (page 0, 0x06 bits 5:4) swaps I and Q.
- Section 9.2: in Zero-IF mode "output signal of the tuner often has DC bias and IQ mismatch issues; the RTL2832U will compensate"; `en_dc_est`, `en_iq_comp`, `en_iq_est` are default-enabled with `en_bbin`. Estimated gain and phase mismatch readable in registers (Est_kq, Est_sin).
- Section 9.3 gives the DDC setup for "fIF = 0 M, fADC = 28.8 M: pset_iffreq = 0x0" (zero-IF), then the resampler/decimation to the output rate.

**Which "mode" is usable? Both, in practice [SRC]:**
- *Direct sampling* ("Q branch", `rtlsdr_set_direct_sampling(dev, 2)`): enables **only one ADC** (I-phase, reg 0x08 = 0x4d; swapping I/Q for input 2), disables Zero-IF (`0xb1` = 0x1a). Real signal, 28.8 MS/s Nyquist 14.4 MHz, output is I/Q after DDC. Not useful for a QSD that supplies a complex baseband.
- *True zero-IF I/Q* (both ADCs): librtlsdr's "direct sampling off" branch for non-R82xx tuners writes `0x08 = 0xcd` (I+Q enabled), `0xb1 = 0x1b` (zero-IF + DC cancel + IQ comp), IF freq 0 [SRC]. `rtlsdr_init_baseband` also sets `0xb1 = 0x1b` at startup [SRC].
- **With no tuner detected** librtlsdr falls into `RTLSDR_TUNER_UNKNOWN` and calls `rtlsdr_set_direct_sampling(dev, 1)` ("No supported tuner found") [SRC]. Calling `rtlsdr_set_direct_sampling(dev, 0)` afterwards puts it into the E4000-style true zero-IF path (the dummy tuner has all-NULL function pointers, so `tuner->init/exit` are skipped) [SRC, my reading of the code, not run]. Consequences: `rtlsdr_set_center_freq()` will return -1 for the UNKNOWN tuner (NULL `set_freq`) but that is harmless; gain calls are no-ops. A one-line patch or a wrapper that ignores those errors is enough [EST]. The osmocom thread from 2016 where a user tried this with an R820T dongle (J-M Friedt) was inconclusive because that dongle's tuner was still present and the `direct_samp` option was confusing; the post does not answer the question [PUB https://lists.osmocom.org/hyperkitty/list/osmocom-sdr@lists.osmocom.org/thread/HDVACVU5KTNVC7IM7QOI5MT6XLIA75UK].
- Sample rate: 225,001-300,000 and 900,001-3,200,000 S/s are accepted; others rejected [SRC]. Stable rate in practice up to about 2.56 MS/s; 3.2 MS/s drops samples on some hosts [MEM].
- DDC offset: `rtlsdr_set_center_freq` in direct sampling mode writes the DDC IF frequency, which on a ZIF I/Q input would shift the digital window across the 28.8 MS/s-wide analog baseband [SRC]. This is a feature: with a wide analog baseband one could place the 2.4 MHz window off the LO to avoid the DC/1-f hole, but a wide baseband (several MHz) also lets many more strong signals hit the ADC; not recommended for HF.

**USB IDs and EEPROM [SRC]:** known_devices table includes **0x0bda:0x2832 "Generic RTL2832U"** and **0x0bda:0x2838 "Generic RTL2832U OEM"** (Realtek's own VID/PID). librtlsdr only enumerates devices whose VID/PID are in that table; a custom VID/PID needs a patch to `known_devices[]` (allowed, GPL, but then you ship the patched librtlsdr in SoapySDRServer). EEPROM (24C02-class at I2C address 0xA0) holds the strings; `rtlsdr_write_eeprom` exists in the public API. RTL-SDR Blog uses the Realtek VID/PID with custom manufacturer/product strings ("RTLSDRBlog", "Blog V4") [SRC `rtlsdr_check_dongle_model`]. Using Realtek's VID commercially without a Realtek license is a USB-IF/Realtek question; I did not find a policy statement [no source]. Cleaner: program your own VID/PID (pid.codes or an owned VID) and patch the table.

**What else is useful:** `rtlsdr_set_bias_tee_gpio(dev, gpio, on)` is in the **public** API and toggles any RTL2832U GPIO pin [SRC rtl-sdr.h]: that gives you free band-switch/relay lines from the host. An I2C master exists (`rtlsdr_i2c_write_fn`, exported in the library but not in the public header) so a Si5351A on the chip's tuner I2C bus is conceivable [SRC; unverified in hardware: the datasheet says the tuner I2C is behind a repeater (`IIC_repeat` bit) that must be enabled for each transaction].

### 2.2 MSi2500

What is publicly known:
- Linux kernel driver `drivers/media/usb/msi2500/msi2500.c` (GPL-2.0-or-later, Antti Palosaari, 2013) [SRC]. USB ID **0x1df7:0x2500** (and 0x2040:0xd300 Hauppauge). The driver exposes the device as an "ADC" band 1.2-15 MHz (sample-rate range), isochronous endpoint 3x1024 B per microframe, tuner MSi001 as an SPI sub-device. Stream formats: CS8 (504 IQ samples per packet), CU8, CS14LE and CU16LE (252 IQ per packet); two more formats (12-bit "336 IQ", "384 IQ") are compiled out, "TODO". A 32-bit "control bits" field per 16 samples is "likely used for bit shifting ... increasing actual sampling resolution" (driver comment). So the bridge does on-chip processing (decimation/gain ranging) and outputs 8-14-bit I/Q.
- SDRplay's RSP1 sheet: **12-bit native ADC, 2-10.66 MS/s, "10.4 ENOB", SNR 60 dB, SFDR 67 dB**, IF bandwidths 200 kHz-8 MHz, up to 10 MHz span [PUB https://www.sdrplay.com/docs/SDRplay_Technical_Information.pdf; the page does not name the MSi2500 explicitly, numbers belong to the RSP1 receive chain]. A blog describes the MSi.SDR as "MSi2500 14-bit ADC" (probably output format) [PUB chrismalau.com 2022].
- **What I could not establish:** pin names, analog input range, whether the ADC inputs are I/Q (zero/low-IF) or a single real IF, and whether baseband I/Q from an external source can be fed in. The MSi001 outputs a low-IF/zero-IF signal to the MSi2500 [MEM, plausible]; no public document I reached describes the input pins. **A tuner-less use is undocumented.**
- Drivers: libmirisdr (and libmirisdr-4, "flavour" option for SDRplay compatibility) are **GPL-2.0** [PUB https://github.com/f4exb/libmirisdr-4; Debian man page: "GPL version 2 or any later version"]. The SDRplay API is proprietary, closed binary, tied to SDRplay hardware identification ("most usable software is licensed only for SDRplay receivers", element14 comment [PUB]).

---

## 3. HF dynamic range estimate

### 3.1 Assumptions

- QSD baseband after the Tayloe mixer and op-amps is limited by an analog low-pass (2nd-3rd order) to about +/-1.2 MHz (RTL) or about +/-0.35 MHz (audio ADC). Everything inside that analog bandwidth hits the ADC.
- Full-scale (FS) is a sine at the ADC's clipping level. Floors are quoted **per 500 Hz** (CW/SSB receiver bandwidth) relative to FS, so numbers are comparable across converters.
- Complex I/Q, output rates: RTL 2.048-2.4 MS/s. All floors are quantisation/thermal floors from the converter only; QSD noise is separate.

### 3.2 RTL2832U (8-bit output, ENOB about 7)

| Quantity | Value | Tag |
|---|---|---|
| Ideal 8-bit quantisation SNR (full-scale sine, Nyquist band) | 6.02*8+1.76 = 49.9 dB | [EST] |
| ADC (ENOB 7) SNR over 28.8 MS/s | 6.02*7+1.76 = 43.9 dB; processing gain to 500 Hz: 10 log(28.8M/500) = 47.6 dB, so floor -91.5 dBFS/500 Hz | [EST] |
| Output re-quantisation to 8 bits at 2.048 MS/s (N8UR's point: processing gain inside the chip is lost because only 8 bits go on the wire) | floor -49.9 - 10 log(2.048M/500) = **-86 dBFS/500 Hz** | [EST]; the argument is from [PUB osmocom 2018-03] |
| Combined floor | **about -85 dBFS/500 Hz, i.e. DR about 85 dB** (a tone at exactly FS; with realistic loading 10-15 dB less, see 3.5) | [EST] |
| SFDR / two-tone | Real 8-bit ADCs give SFDR around 50-60 dBc [MEM, class figure]. Taking IMD3 about -55 dBc at tones -6 dBFS: OIP3_ADC about +21.5 dBFS, two-tone SFDR = 2/3 (21.5 - (-85)) = **about 70 dB** | [EST, low confidence on the 55 dBc] |
| Published measurement | N8UR, RTL-SDR v3 (R820T2 in circuit), 1.536 MS/s decimated to 192 kS/s, 20 dB RF gain: MDS -124 dBm, "overload 25 dBm" (Leif Asbrink suspects a typo for -25 dBm), spurs appear abruptly at about -57 dBm with high gain; he computed about 100 dB DR in 500 Hz vs 59 dB expected, unexplained; Asbrink: about 99 dB in 500 Hz, NF about 23 dB. The tuner AGC/gain structure is in the loop, so this cannot be transferred to a tuner-less ADC | [PUB https://lists.osmocom.org/pipermail/osmocom-sdr/2018-March/001678.html and /001680.html] |
| Other published | An analysis of the RTL-SDR V3 notes the 8-to-12-bit move would buy "about 15-20 dB" more DR; no MDS/IMD numbers | [PUB kb1uif PDF] |

**On-chip help:** DC cancellation and adaptive I/Q imbalance compensation are on by default in ZIF mode [DS]. For a QSD this can improve image rejection from the typical 35-45 dB of a passive-component-matched analog stage; it cannot fix the 8-bit floor. The estimator is adaptive, so strong tones can cause temporary artifacts; `en_iq_est` can be disabled by register if that happens [EST].

### 3.3 MSi2500 (12-bit, ADC 2-10.66 MS/s)

Using the RSP1's published ADC numbers (ENOB 10.4, SNR 60 dB, SFDR 67 dB) [PUB SDRplay]:
- Floor from ENOB 10.4 at 8.064 MS/s (my assumed ADC rate), to 500 Hz: 6.02*10.4+1.76 = 64.4 dB; minus 10 log(8.064M/500) = 42.1 dB gives **about -106 dBFS/500 Hz** [EST]; using the 60 dB SNR figure: -102 dBFS/500 Hz [EST].
- Two-tone: ADC SFDR 67 dBc: OIP3 about -6 + 33 = +27 dBFS; SFDR3 = 2/3 (27 + 106) = **about 88 dB** [EST].
- Measured impression: a hobbyist found the MSi.SDR "clearly better" than a V3 in Q-branch direct sampling on 80 m, but with "very minimal filtering", spurs and AM-broadcast overload [PUB chrismalau.com 2022]. Qualitative only.

### 3.4 Comparison with the two other paths (same metric)

| | RTL2832U (8-bit) | MSi2500 (12-bit) | AK5552 @384 kHz | AD7380 (16-bit, 4 MS/s) |
|---|---|---|---|---|
| Span | +/-0.9 to +/-1.0 MHz usable at 2.048-2.4 MS/s [EST] | +/-1 to +/-4 MHz possible [PUB 10 MHz] | +/-107 kHz alias-clean [from prior report] | +/-500 kHz (edge alias 40-45 dB) [prior report] |
| Floor in 500 Hz, rel. FS | -85 dB [EST] | -102 to -106 dB [EST] | about -131 dB (115 dB DR over 20 kHz, scaled) [DS-derived EST; DR at 384 kHz not specified in datasheet] | about -125 dB (SNR 89 dB @100 kHz over 2 MHz) [DS-derived EST] |
| Two-tone spur-free DR (ADC only) | about 70 dB [EST] | about 88 dB [EST] | >110 dB [EST] | about 113 dB [EST] |
| Effective in a real QSD | ADC-limited | ADC-limited (mildly) | QSD-limited | QSD-limited |

### 3.5 What this means on a busy 40 m evening [EST]

Scenario: no preselector, analog baseband +/-1 MHz around LO = 7.1 MHz. Strong in-band signals on 40 m at night: amateur S9+40 (-33 dBm) and 41 m broadcast carriers at -30 to -15 dBm. Assume total power in the ADC passband about -15 dBm and 10-12 dB crest margin, so ADC FS needs to be at about **-3 to 0 dBm** referred to the QSD input.
- RTL: floor at the antenna = FS - 85 = **-88 to -85 dBm in 500 Hz**. Typical 40 m night band noise in 500 Hz is about -105 to -95 dBm (thermal -147 dBm + F_am 40-53 dB, ITU class values [MEM]). The ADC floor is **10-20 dB above the band noise**: the receiver is deaf to weak stations, and the sensitivity can only be recovered by lowering the signal in the passband (a preselector/notch, or not running with BC present).
- Quiet conditions (total in-band -40 dBm): FS about -25 dBm, floor about -110 dBm: acceptable, matches band noise.
- AD7380 / AK5552: floor -125 to -131 dB below FS = -125 to -131 dBm even at FS 0 dBm, **far below the band noise**; gain can stay at the QSD-optimal setting.
- QSD itself: with the Tayloe mixer IIP3 about +10 dBm and NF about 12 dB [my assumption, no measured Lite data in the reports], SFDR3 in 500 Hz = 2/3 (10 - (-135)) = **about 97 dB** [EST]. Only the 16-bit/24-bit paths can exploit that; the RTL's 70 dB two-tone ADC SFDR would be the limit, i.e. about 25 dB of the mixer's capability is thrown away.

Rule of thumb: **RTL path = a good "SDR dongle" class DR (60-70 dB useful), AD7380/AK5552 = "real HF radio" class (95+ dB, QSD-limited).**

---

## 4. Software and licensing

### 4.1 Boundary rule (from the brief)

Our firmware/driver must not be GPL in-process; GPL SoapySDR modules run only in SoapySDRServer. Consequence for each chip:

| | RTL2832U | MSi2500 |
|---|---|---|
| Soapy module | SoapyRTLSDR (pothosware), **MIT** [PUB https://github.com/pothosware/SoapyRTLSDR]. It links librtlsdr | SoapyMiri (pothosware) exists [MEM]; license **not verified** (page unreadable) |
| Underlying library | librtlsdr (osmocom) **GPL-2.0-or-later** [SRC header] | libmirisdr(-4) **GPL-2.0** [PUB] |
| Boundary fits? | **Yes.** SoapyRTLSDR (MIT) + librtlsdr (GPL) live in SoapySDRServer; the combination is GPL, which is fine in a separate process behind the network/IPC boundary you already use. Any patch you make to librtlsdr (tuner-less ZIF, custom VID/PID, GPIO/I2C access) must be offered as source with whatever binary you ship | **Technically yes** for the GPL parts; but the real driver most users run is the closed SDRplay API, which only talks to SDRplay hardware IDs [PUB element14 comment]. libmirisdr is described as needing "considerable work" and giving "mostly white noise" on boards not made with Mirics input [PUB element14 community] |
| Soapy API fit | Complex CS8/CU8 stream at 2.048-2.4 MS/s, fixed sample rates; no TX; no gain elements (tuner-less) | Similar, 12-14-bit formats available in principle |

### 4.2 Legal/patent notes (not legal advice; you said you have no lawyer, so please treat this as a flag, not a conclusion)

- **Patents:** Realtek's datasheet says its DVB-T demodulation algorithms are "patent-pending" (2010) [DS]. Those cover DVB-T decoding, which we do not use. I found **no report** of Realtek asserting anything against SDR-dongle makers; RTL-SDR Blog and many others sell RTL2832U products commercially. This is absence of evidence, not clearance [EST].
- **Documentation/NDA:** the datasheet is marked confidential. Our *use* of the chip needs only what osmocom already published (the reverse-engineered register set in librtlsdr). I would not copy text or figures from the leaked datasheet into a public repo or product docs, and would base our documentation on librtlsdr and bench measurements. [EST]
- **VID/PID:** shipping with Realtek's 0x0bda IDs (as RTL-SDR Blog does) is a trademark/USB-IF gray area; own VID/PID is cleaner (see 2.1).
- **RTL-SDR as a brand/ecosystem:** "RTL-SDR" is a name used by rtl-sdr.com; do not use it in the product name. [MEM]
- **MSi2500:** Mirics is defunct; any chip you can buy is from unknown channels; the SDRplay API EULA forbids use with non-SDRplay hardware [MEM, not re-verified]; libmirisdr is GPL and incomplete. **Cannot recommend.**

---

## 5. Cost and integration

### 5.1 BOM delta versus the AK5552 path (finished AK5552 Lite about $60, AD7380 about $80, from the previous reports)

| Block | AK5552 path | RTL2832U path (single USB device, MCU dropped) | RTL2832U path (MCU kept + hub) |
|---|---|---|---|
| ADC / bridge | AK5552VN $3.47 @100 [DIST DigiKey 2026-10-15 in prior report] | RTL2832U **$17-19 broker @1-18 pcs [DIST OEMsTrade]**; volume channel price maybe $2.5-4 [EST, unverified] | same |
| MCU | CH32V305 (about $2-3 [EST]) | none (see 5.2) | CH32V305 as before |
| USB hub | none (MCU is the only USB device) | none | **CH334F** 4-port USB 2.0 HS hub, QFN-24 4x4, **$0.39 start price, 473 in stock** [DIST LCSC C5187527, cached 2026-11-08]; or USB2514B-I/M2 (Microchip, LCSC C220679) about $2-3 [EST] |
| Clock | MCU + AK5552 clocks (in prior BOM) | 28.8 MHz crystal about $0.3-0.5 (a TCXO would be about $1-2) [EST] | same |
| EEPROM | none | 24C02-class I2C EEPROM about $0.1 [EST] (strings/VID/PID) | same |
| Regulators/inductor/passives | existing | 3.3 V plus the chip's internal 1.2 V switcher (pins ENSWREG/REG_OUT) [DS], extra caps/inductor about $0.5-0.8 [EST] | same |
| Analog | 2nd-order filter per leg | 1-2 poles per leg (28.8 MS/s oversamples; far out-of-band aliasing is a non-issue) [EST] | same |
| **Net BOM vs AK5552 path** | baseline | **about -$1 to +$16** depending on which RTL2832U price is real: -$1.5 if channel price $2.5-4 and MCU saved; +$14-16 at broker price | **+$1 to +$17** |

Because the hub is cheap ($0.39), the *hub* is not the cost problem. The **chip price and sourcing** are.

### 5.2 Architectural options

- **A. RTL2832U only (no CH32V305, no hub).** The host talks to one USB device. Si5351A LO control would have to go through the RTL2832U's I2C bus (tuner I2C, repeater) and band switching through its GPIO pins [SRC: `rtlsdr_set_bias_tee_gpio` public; `rtlsdr_i2c_write_fn` exported]. Needs a patched librtlsdr and unverified timing (USB control transfers per frequency change, a few ms). If the Lite's RF-sense antenna switch (the original Rig IQ idea) or fast LO hopping needs a real-time MCU, this does not work. [EST]
- **B. Hub + CH32V305 + RTL2832U.** Pi 4 sees one cable to a CH334F, behind it the MCU (control, Si5351A, switch) and the RTL2832U (samples). Two USB devices, two Soapy/driver stacks: SoapySDRServer opens the RTL via SoapyRTLSDR; our own control path via the MCU. Adds $0.39 + layout. [EST]
- **C. RTL2832U on a second Pi USB port** (two cables). Zero extra BOM but product UX is worse. [EST]

**Board complexity:** QFN-48 6x6 with a 28.8 MHz crystal and a 1.2 V on-chip switching regulator needs a careful layout (the RTL-SDR V3 design is a proven reference but its schematic is public only as a product schematic, and the datasheet is confidential). Moderate. Compared with the AK5552 path there is no SPI capture timing at 25-72 MHz and no CH32V305 DMA work. [EST]

**Resulting span:** +/-0.9 to +/-1.0 MHz usable at 2.048-2.4 MS/s (the chip's decimation FIR gives about 35 dB stopband from about 2.2 MHz per a third-party plot [PUB https://www.pa3fwm.nl/technotes/tn20.html], so the outer 10-15% of the band folds with only about 35 dB plus whatever the analog filter gives); host load 4.1-4.8 MB/s at 8-bit I/Q, trivial for a Pi 4 [EST].

---

## 6. Practical bench experiment (if you still want to try it)

Cheap, reversible, 1-2 hours, no design commitment:
1. Buy an RTL-SDR Blog V3 (retail about $30-35, still produced [PUB]). The V3's Q-branch pads (pins 4/5) are already used by the Blog's direct sampling mod, but for ZIF you need **both I (pins 1/2) and Q (4/5)**, i.e. remove or lift the R820T2 IF outputs and inject I and Q differentially at about 0.3-0.5 Vpp via 100 nF. Expect the soldering to be hard (pads have no capacitor connection per rtl-sdr.com).
2. On the Pi: open with librtlsdr, call `rtlsdr_set_direct_sampling(dev, 0)` with the tuner unknown, set 2.048 MS/s, log the I/Q.
3. Measure with your signal generator: full-scale level, noise floor per 500 Hz, two-tone spur levels at -6/-12 dBFS, image rejection with DC/IQ estimators on and off. Compare against the estimates in 3.2. If measured SFDR is >65 dBc and the floor is better than -88 dBFS/500 Hz, revise section 3 upward.

---

## 7. Verdict and ranking

### 7.1 Is QSD + RTL2832U a Lite or "Lite-Wide" path?

- **As Lite (replacement for AK5552): no.** It adds span nobody asked for in this price tier, loses 40+ dB of dynamic range, and carries broker-only supply. AK5552 is a mainstream audio ADC with DigiKey stock.
- **As "Lite-Wide" alternative to AD7380: no, but close enough to be worth one bench afternoon.** It matches the AD7380 plan on span (better, actually) and is simpler in firmware. It loses 40 dB of dynamic range on the HF band where DR is the whole point (busy 40 m). If a "cheap panadapter, accept the DR hit" SKU is ever wanted, a **finished RTL-SDR Blog V3 used as a front-end test or an add-on** is a better product answer than putting the chip on our board.
- **MSi2500: no.** Not purchasable, not documented, no clean driver.

### 7.2 Ranking (1 = best)

| Criterion | AK5552 @384 kHz | AD7380 | QSD + RTL2832U | QSD + MSi2500 |
|---|---|---|---|---|
| Span | 4 (+/-107 kHz) | 3 (+/-500 kHz) | **1 (+/-0.9-1.0 MHz)** | 1-2 (up to +/-4 MHz, theoretically) |
| HF dynamic range | 1-2 (>100 dB, QSD-limited) | 1-2 | 4 (about 70 dB two-tone) | 3 (about 88 dB) |
| Cost (finished, relative to $60/$80) | 1 ($60) | 3 ($80) | 2-3 (about $59-77 depending on chip source) | n/a (cannot buy) |
| Supply risk | 1 (DigiKey 14,420 pcs [prior report]) | 2 (DigiKey 1,178 pcs, lead time 52 wk [prior report]) | 3 (brokers, counterfeit risk, tuner-EOL ecosystem) | 4 (dead) |
| Effort | 2 (SPI-slave capture on CH32V305) | 3 (SPI capture 2-lane + DMA, analog) | **1-2** (no firmware if MCU dropped; patch librtlsdr) | 4 (unknown input, undocumented) |
| Legal/doc risk | 1 | 1 | 3 (confidential datasheet, VID/PID) | 4 |
| **Overall** | **1** | **2** | **3** | **4 (reject)** |

### 7.3 Recommendation

Keep AK5552 @384 kHz as Lite and AD7380 as the wide SKU. If you want to keep an "off-the-shelf bridge" option alive for later, **do the 2-hour bench test in section 6** and only revisit if the measured floor and SFDR beat my estimates by 10+ dB **and** a traceable Realtek channel quote at about $3 exists.

---

## 8. Sources

- RTL2832U datasheet Rev 1.4 (confidential, hosted copy), read 2026-12-07: https://homepages.uni-regensburg.de/~erc24492/SDR/Data_rtl2832u.pdf ; short hobbyist summary https://homepages.uni-regensburg.de/~erc24492/SDR/RTL2832U.pdf
- librtlsdr source (master), read 2026-12-07: https://github.com/osmocom/rtl-sdr (`src/librtlsdr.c`, `include/rtl-sdr.h`, COPYING = GPL-2.0)
- Linux msi2500 driver: https://github.com/torvalds/linux/blob/master/drivers/media/usb/msi2500/msi2500.c
- RTL-SDR Blog V4 end of line (2026-05-14): https://www.rtl-sdr.com/rtl-sdr-blog-v4-end-of-line/ ; V4L (2026-08-11, modified 2026-10-26): https://rtl-sdr.com/rtl-sdr-blog-v4l-lite-now-available-for-purchase ; https://www.rtl-sdr.com/?p=66554
- CircuitDigest (2026-11-14): https://circuitdigest.com/news/the-30-sdr-is-disappearing-as-the-tv-tuner-chips-inside-rtl-sdr-dongles-go-end-of-life
- DigiKey forum (2023-03-31): https://forum.digikey.com/t/alternative-for-rtl-sdr-rtl2832u/29884
- OEMsTrade RTL2832U: https://www.oemstrade.com/search/rtl2832u ; RTL2832-GR (different part): https://www.oemstrade.com/search/rtl2832-gr ; 1Source: https://www.1sourcecomponents.com/availability/REALTEK--RTL2832U.htm
- RTL-SDR direct sampling: https://www.rtl-sdr.com/rtl-sdr-direct-sampling-mode/ ; PA3FWM "How RTL-SDR dongles work": https://www.pa3fwm.nl/technotes/tn20.html
- osmocom list: https://lists.osmocom.org/pipermail/osmocom-sdr/2018-March/001678.html , /001680.html ; https://lists.osmocom.org/hyperkitty/list/osmocom-sdr@lists.osmocom.org/thread/HDVACVU5KTNVC7IM7QOI5MT6XLIA75UK
- kb1uif "The RTL-SDR V3": https://www.qsl.net/k/kb1uif/downloads/Documents/Misc%20Ham%20related%20Documents/The-RTL-SDR-V3.pdf
- MSi2500 context: https://www.rtl-sdr.com/photos-of-the-msi-sdr-dongle-a-new-sdrplay-rsp1-clone/ ; https://community.element14.com/technologies/wireless/b/blog/posts/msi-chips-based-hardware ; http://chrismalau.com/2022/02/19/msi-vs-rtl.html ; https://www.sdrplay.com/docs/SDRplay_Technical_Information.pdf ; https://github.com/f4exb/libmirisdr-4 ; https://manpages.org/mirisdr
- SoapyRTLSDR (MIT): https://github.com/pothosware/SoapyRTLSDR
- CH334F: https://www.lcsc.com/product-detail/USB-HUB-Controllers_WCH-Jiangsu-Qin-Heng-CH334F_C5187527.html (cached 2026-11-08)
- Calculation script (floors/DR) was run in the scratchpad; formulas are in section 3.
