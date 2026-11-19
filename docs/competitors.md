# Competitor review (2026-10-16)

Prior-art search for products doing what Rig IQ does: let an SDR panadapter
share the transceiver antenna and protect it during transmit. Prices and
availability as seen on 2026-10-16; spec values are vendor claims, not our
measurements.

## Summary

- The category exists and is **not empty**: RF-sensed / PTT-keyed "SDR T/R
  switches" with a receive splitter are sold today. The MFJ-1708B-SDR is
  unavailable, but Intellitron SDS-4000S ($119.95) is effectively its
  successor; Mini-Kits EME222, LZ1AQ TRX-SDR, YIHANG (Tindie) and N2EME
  SDRSwitch ($189–299) also cover the same use case.
- Nothing found on Crowd Supply. Kickstarter could not be searched (see
  "Unverified").
- No product found combines Rig IQ's architecture: directional-coupler tap
  (no 3 dB split for the radio), absorptive solid-state switch driven by a
  hardware RF detector (µs, no relay, no PTT wire), protected second RX
  input, and USB-C telemetry. All competitors found use relays and/or a
  3 dB splitter.

## Feeder-tap competitors (direct)

| Product | Vendor | Price | Status | Key specs | Overlap / difference vs Rig IQ |
|---|---|---|---|---|---|
| SDS-4000S | Intellitron | $119.95 MSRP | in stock (GigaParts) | RF-sense + PTT, matched splitter, SDR input grounded on TX, to 450 MHz, 200 W PEP, >68 dB isolation @ 50 MHz, 50 ms–4 s delay, SMA | Closest match in purpose. Splitter (~3 dB to radio) + relays vs coupler + solid-state switch |
| MFJ-1708B-SDR / -SDRS | MFJ | $139.95 | unavailable / sold out | 4 relays, matched splitter, RF-sense + PTT, to 450 MHz, TX isolation >68 dB @ 50 MHz, RX isolation >15 dB, 12 V | Original concept Rig IQ was modelled on; production ended (per docs/ideas-ru.md, May 2024) |
| EME222 SDR Receiver Antenna Switch | Mini-Kits (AU) | $103.95 kit ($94.50 export); built AU/NZ only | in stock | 0.5–54 MHz, 100 W CW, PTT + RF detector backup, >70 dB isolation, RX loss <3.7 dB, TX loss <0.15 dB, unpowered SDR terminated in 50 Ω | Same band/power as Rig IQ; relays + splitter; PTT primary |
| TRX-SDR Switch | LZ1AQ (kit) | not found | available | PTT-keyed relay, <−30 dBm at SDR on TX, limiter 1 A RF, fail-safe on PTT/control/power loss, −2.5 dB TRX / −3.5 dB SDR on RX, separate-RX-antenna mode | Closest in protection philosophy; needs PTT wire, relay, splitter |
| 100W SDR TR Switch Box | YIHANG (Tindie) | $78.88 | in stock | DC–160 MHz, 100 W, RF-sense ON <20 ms / OFF <190 ms + PTT, RX isolation >38 dB @ 144 MHz, gas discharge tube, 12 V | Cheaper, weaker protection; aimed at SDR transceivers |
| SDRSwitch / RXin-RXout | N2EME (sdrswitch.com) | $189 (0–70 MHz), $219 (0–450 MHz), $229/$299 RXin-RXout, $189 RX-only antenna switch | in stock | 100 W; focus on lowest insertion loss; base model does not split (SDR gets the antenna on RX); RXin/RXout uses radio RX-out | Has an RX-antenna model; no simultaneous low-loss RX for the radio. Switch type / RF-sense not verified |

## Non-overlapping categories

| Product | Vendor | Price | Why it differs |
|---|---|---|---|
| LP-PAN / LP-PAN 2 | TelePost (N8LP) | $175 kit / $225 built (QST 2009) | IF-based SDR (8.215/8.83/9.0/4.915/10.55/10.7 MHz IF), I/Q to sound card, ≤192 kHz. Discontinued 2019-10-14. Internal IF tap, no TX protection needed |
| Z90/Z91 panadapter | Clifton Laboratories | ~$700 (2007) | One run of ~45–50 units; IF panadapter; discontinued |
| Z10000 buffer amp | Clifton design, now DX Engineering (DXE-Z10000K2-KIT) | $61.99 | Hi-Z IF buffer inside the radio |
| PAT boards | hupRF / KD2C / SDR-Kits | not retrieved | Hi-Z IF/RF tap inside the radio; requires opening the rig |
| Ham It Up Plus v2 | Nooelec | not retrieved | HF upconverter for RTL-SDR; no T/R protection |
| RCS-4/8V/10 | Ameritron | — | Remote antenna switches only; no SDR protector |
| DXE-RTR-1A | DX Engineering | $139.95 MSRP | Receive-antenna interface, relay ~4 ms, 200 W, TX-on-ground keying only (no RF-sense). Overlaps only with Rig IQ's second RX input |

## Rig IQ differentiation

1. Directional coupler (tandem match, −20 dB): radio path loss <0.1 dB vs
   ≈3–3.7 dB for splitter designs.
2. Absorptive solid-state switch (PE42540) forced to isolation by a hardware
   detector → comparator chain in µs; the 100 W path is never switched; no
   PTT wire; MCU can only force isolation. Competitors use relays (ms).
3. Second RX input (Loop on Ground, K9AY, Beverage) with the same protection;
   competitors offer either an SDR switch or an RTR-type interface.
4. USB-C power/telemetry/power meter, open hardware (CERN-OHL-S), ≈$10 BOM
   vs $79–299 retail.
5. rig-iq Lite: built-in Tayloe (QSD) receiver streamed as USB audio,
   RigStation integration — "panorama for any radio" rather than a bare
   switch (decided 2026-11-05; the earlier built-in RTL-SDR plan is dropped).

## Weaknesses / risks

- SDR path noise figure ≈20–22 dB at −20 dB coupling (see
  architecture.md); acceptable on HF in theory, must be proven on the air,
  especially 15–6 m.
- Mid-range market already served (Intellitron, Mini-Kits, N2EME); the
  pitch must rest on the differentiators above, not on an empty segment.
- Users can avoid the problem entirely with a rig RX-out or an internal
  PAT/IF tap.

## Unverified

- Kickstarter: blocked (403 / Cloudflare); web search found nothing relevant.
- Elad, W2PA: no matching accessory found.
- Crowd Supply: "panadapter" 0 results; "sdr" and "ham radio" searches —
  only first 20 results reviewed, no protection switch.
- LP-PAN: telepostinc.com returned 500 / no connection; archive.org
  snapshot (2026-04-13) exists but downloaded corrupted; data from search
  index and QST PDF.
- DX Engineering pages block automated fetches; prices from search results.
- SDR-Kits PAT prices, LZ1AQ price, N2EME switch type / RF-sense.

## Sources

- https://intellitron.com/sds-4000s/
- https://www.gigaparts.com/intellitron-sds-4000s-sdr-rf-sensing-t-r-switch.html
- https://mfjenterprises.com/products/mfj-1708b-sdr-1
- https://www.wimo.com/en/mfj-1708bsdr
- https://www.minikits.com.au/EME222-SDR-Switch
- https://sdrswitch.active-antenna.eu/technical-documentation/trx-sdr-switch-specification/
- https://www.tindie.com/products/yihang/100w-sdr-tr-switch-box-dc-160mhz-rf/
- https://sdrswitch.com/
- https://www.telepostinc.com/LP-PAN.html, http://www.telepostinc.com/LP-PAN_detail.html, http://www.telepostinc.com/pr0902-7.pdf
- http://mailman.qth.net/pipermail/elecraft/2014-April/200797.html
- https://www.dxengineering.com/parts/dxe-z10000k2-kit
- https://huprf.com/huprf/pat-board/, https://kd2c.com/hi-z-tap-boards, https://www.sdr-kits.net/
- https://www.nooelec.com/store/sdr/sdr-addons/ham-it-up-plus.html
- https://www.universal-radio.com/catalog/switch.html
- https://www.dxengineering.com/parts/dxe-rtr-1a, https://www.eham.net/reviews/view-product/8664
- https://www.crowdsupply.com/search?q=panadapter
