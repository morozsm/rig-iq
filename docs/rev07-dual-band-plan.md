# rig-iq rev 0.7: one PCB for HF and VHF/UHF (plan)

Status: planning started 2026-11-30 (Sergey: "plan and develop"). Owner of
decisions below: coordinator agent; Sergey reviews. Replaces D1 of
`docs/architecture.md` ("VHF/UHF is a separate board later").

## Goal

One board design that covers HF + 6 m and 2 m + 70 cm through assembly
variants, so there is one schematic, one layout, one firmware and one
stencil. Rev 0.7 is a real step (dual band, new MCU, fail-safe), not a
fix-only respin of 0.6.

## Board concept

```
 HF strip (edge A)          common core (middle)                VHF/UHF strip (edge B)
 ANT_HF ─T1/T2─ RADIO_HF    MCU CH32V305, USB-C, LDO, LEDs      ANT_VU ─microstrip coupler─ RADIO_VU
   │ TAP_HF   │ FWD_HF      PE42540 SP4T ── fail-safe ── SDR SMA        │ TAP_VU   │ FWD_VU
   └───────┐  └──────┐      (NC relay + BAT85 pair)                     │          │
           └─ diplexer ─────► RF3 (combined tap)  ◄─────────────────────┘          │
              LPF ~60 MHz / HPF ~120 MHz                                           │
           FWD_HF ── detector ─┐                                                   │
           FWD_VU ── detector ─┴─ diode-OR ─ comparator ─ override (BAT54C) ◄──────┘
                                   └─ MCU ADC: FWD_HF, FWD_VU (power, band)
 RF2 = RX ANT (unchanged), RF1 = 50 Ω isolate, RF4 = internal Lite feed (U.FL / pad)
```

## Decisions (proposed 2026-11-30)

| # | Decision | Why |
|---|---|---|
| P1 | Two through-line strips on opposite board edges, common core in the middle, ground fence between the strips | Shared core is most of the design effort; edge separation limits coupling from the standing HF toroids into the VHF/UHF coupler |
| P2 | HF strip = rev 0.6 tandem match (FT50-43, N = 10), both cores stacked per the T2 thermal finding | Measured and working on 0.6 |
| P3 | VHF/UHF strip = coupled microstrip on L1 over L2 (JLC 4-layer stack), w 0.337 mm, gap 0.40 mm, ≈50 mm long, with bridge caps 0.1/0.2/0.3 pF (pick on the NanoVNA) at both ends for directivity. Sim (`sim/vu`): −30 dB at 144 MHz, ≈−21.5 dB at 420–450 MHz, loss 0.05–0.15 dB, directivity ≈30 dB for an ideal 50 Ω line (8–11 dB without the caps). 3-D openEMS check + independent review 2026-12-01 (`sim/vu/em3d`, `sim/vu/REVIEW-em3d-vs-qs.md`): coupling confirmed within 0.2 dB; design for D ≈25 dB typical / ≈20 dB worst case (null is very sensitive to line Z and prepreg h); keep 0.2 pF nominal, pads to trim 0.1–0.25 pF per board; caps at the physical end of the parallel run; add a 50 Ω test coupon | Ferrite tandem match does not work at 144/430 MHz; a short coupled line needs no parts. Coupling rising with frequency is acceptable for an RX tap (flat within each band) |
| P4 | Both taps go through an on-board diplexer into ONE PE42540 input (RF3), so one external SDR sees both bands at once | Removes "one SDR, two boards"; keeps RF2 for RX ANT and RF4 free |
| P5 | Separate FWD detector per strip, OR-ed at one hold node into the existing comparator; both FWD levels to MCU ADC pins. VU detector: HSMS-2850 behind 2.2 kΩ with an HSMS-2860 clamp pair, 49.9 Ω 2512 termination; trips at ≈0.5 W on 2 m and 70 cm | Keeps the hardware safety invariant; firmware knows which band is transmitting |
| P6 | Assembly variants: HF only; VU only; Dual (four connectors, for radios with separate HF and VHF/UHF jacks, e.g. FTX-1, FT-991); Dual-1-jack (internal link RADIO→HF strip→link→VU strip→ANT, middle connectors not fitted, e.g. IC-705) | One PCB, product chosen by what is fitted |
| P7 | MCU moves to WCH CH32V305/307 now (USB HS with PHY, I2S, internal flash, ≈$1.5–2) | Needed for Lite anyway; one firmware for every variant; same toolchain and wchisp |
| P8 | Fail-safe SDR port in all variants: NC signal relay with a ≤5 nH path to ground (−23 dB at 54 MHz, only −6 dB at 450 MHz) + an antiparallel **HSMS-286x** pair at the SMA (BAT85 is unusable above ≈100 MHz: 1.3 dB loss at 144, ≈7 dB at 450) | Unpowered PE42540 leaks (bring-up 2026-11-05) |
| P9 | Lite receiver NOT on rev 0.7. Reserve RF4 → internal U.FL/pad plus an I2S/I2C/3.3 V analog header for a Lite daughterboard | The QSD breadboard is not validated yet; a plug-in lets 0.7 test Lite without another main-board spin |
| P10 | Power class: ≤100 W on HF/6 m; **50 W on 2 m and 70 cm** (design target; verified at 75 W = 1.5x margin; decision L26, 2026-12-16, replaces ≤100 W on 2 m / ≤75 W on 70 cm) | Target radios; owner decision L26 |
| P12 | Switch-input clamp at RF3 (after the diplexer) with the same low-capacitance HSMS-286x pair instead of BAV99; must hold ≤ +20 dBm (PE42540 abs-max) at +29 dBm reflected tap | 0.6's BAV99 clippers are too capacitive at 450 MHz |
| P13 | Diplexer: LPF 150/220/150 nH with 68/68 pF; HPF 24/15/24 pF with 47/47 nH (0603). Sim: ≤0.45 dB HF, ≤0.39 dB VU, ≥43 dB between branches | One SDR sees both bands |
| P11 | **SMA on every port, prototype and product** (Sergey, 2026-11-30); replaces D12's SO-239 plan. Product: SMA anchored to the enclosure wall (bulkhead nut or a board-edge launch clamped by the case) so a heavy PL-259 adapter cannot lever the PCB joint | Rated for 100 W on HF and 75 W at 450 MHz; NanoVNA-friendly; one connector type |

## Lite receiver and product line (decided 2026-12-07)

Sergey agreed these after the ADC studies (`docs/lite-wideband-adc.md`,
`docs/lite-audio-adc-384-768.md`, `docs/lite-tvchip-adc.md`). Numbers are
estimates at 100 pcs until a real BOM with LCSC part numbers exists.

| # | Decision | Why |
|---|---|---|
| L1 | Three products from one PCB: **Switch** (no receiver, user's own SDR), **Lite** (built-in QSD, AK5552), **Lite-Wide** (same QSD, AD7380) | One design; buyer picks span and price |
| L2 | Lite ADC = **AKM AK5552 at 384 kHz**: alias-clean span ≈±107 kHz (PCM1820 at 192 kHz is flat only to ±57.6 kHz). Native 192 kHz mode for the UAC2 sound-card compatibility mode, no MCU decimation. Finished Lite ≈$66–70 | ≈2× the span for ≈+$5; on-chip decimation filter ≈85 dB, so only a 2nd-order anti-alias stage |
| L3 | Lite-Wide ADC = **ADI AD7380** (AD7381 14-bit / AD7383 same footprint): ±500 kHz like the IC-7300 scope. Finished ≈$86–90. Weak point: external anti-alias filter only ≈40–45 dB. Later SKU, after Lite is validated | AD7381 is only ≈10 % cheaper (ADI 1ku list $17.56 vs $19.50); AD7383 not cheaper |
| L4 | Rejected: RTL2832U / MSi2500 as ADC behind the QSD (8-bit ≈70 dB two-tone DR, no franchised source; MSi2500 unobtainable). Rejected: Si4732-class receivers (demodulated audio only, no I/Q) | See `docs/lite-tvchip-adc.md` |
| L5 | ADC link: ADC is clock master, CH32V305 receives over **SPI slave RX + DMA** (CH32V305 datasheet guarantees I2S only to 8 MHz; SPI to 72 MHz). LRCK alignment needs a workaround (second SPI slave or timer capture). Wide mode: custom USB HS bulk stream + SoapySDR driver in Core; ≤192 kHz: UAC2 | Verify on a dev board before layout |
| L6 | LO = **original Si5351A** (MS5351M is pin- and register-compatible; footprint takes either). **4f LO + ÷4 flip-flop divider** for 1.8–30 MHz (covers 160/80 m, which direct quadrature mode below ≈4.8 MHz cannot); fast flip-flop (74AUC74 / NC7SV74 class, not 74LVC74). 6 m: 216 MHz is above the 200 MHz spec, so bench-test (`tools/pico/si5351_test.py`); fallback = direct quadrature mode (phase offset) on 6 m | LCSC Si5351A-B-GTR ≈$0.64 @100, 9k in stock (Findchips, 2026-12-07) |
| L7 | **Switched input LPF bank** before the QSD (Tayloe responds at 3f/5f): LPF ≈4.5 MHz (160/80), ≈11.5 MHz (60/40/30), ≈32 MHz (20–10), separate 6 m branch; 5th-order, wirewound ceramic-core SMD inductors (no multilayer ferrite chips), C0G caps; analog mux. ≈$3–5. Values and tolerance by ngspice Monte-Carlo | Removes harmonic false signals; replaces the single LPF |
| L8 | **LNA with bypass** after the PE42540 (protected in TX), per-band default: bypass on 80/40/20 m, on for 15/10/6 m and VHF/UHF; user override. ≈$1–3 | Tap costs 21–30 dB; LNA on low HF only eats overload headroom |
| L9 | **I/Q imbalance correction in Core** (host DSP, blind adaptive) + spare Si5351 output as a calibration tone for self-calibration of phase, frequency and level | 35–48 dB raw image rejection → 60–70 dB, free |
| L10 | Plain crystal + one-time software frequency calibration; footprint compatible with a 3225 TCXO | Drift of tens to hundreds of Hz is invisible on a panorama |
| L11 | Standalone receiver mode: antenna on **RX ANT** (PE42540 RF2, bypasses the coupler) — firmware mode only. Marketed as a bonus, not as a general SDR (RSP1B ≈$130 covers 1 kHz–2 GHz / 10 MHz) | No hardware change |
| L12 | Later / to think: digital step attenuator with a "see your own TX" panorama mode (needs a safety review of the TX isolation invariant); REV detector for SWR (≈$1) | Sergey: "интересно, пока думаем" |
| L13 | After schematic + preliminary values: a Russian-language info package for fellow hams (schematic, device and function description) to gather feedback before the open-hardware release; no critical unreleased details | Sergey, 2026-12-07 |
| L14 | Two boards for prototype AND as the default product layout: main board (Switch) + plug-in Lite daughterboard (stacked on standoffs; RF via U.FL, SPI/I2C/GPIO + 5 V / analog 3.3 V on a header). One daughterboard PCB with two assembly variants: Lite (AK5552) and Lite-Wide (AD7380); differences by fitted parts and values. Upgrade path Switch → Lite → Lite-Wide without replacing the main unit. Merge into one board only if tests show shielding is not needed and cost matters | Sergey, 2026-12-07 |
| L15 | RF Schottky diodes (SMS7630/SMS7621/BAT15) via JLC Global Sourcing (LCSC out of stock 2026-12-07) | Sergey, 2026-12-07 |
| L16 | LNA fitted on every main-board variant (not only Lite), so the Switch → Lite upgrade works by adding the daughterboard only; also helps external SDRs on VHF/UHF. Found by the business case (`docs/business/`) | coordinator, 2026-12-07 |
| L17 | Whole-band view is a wish, not a requirement: Lite shows ≈±107 kHz (≈214 kHz screen) around the operating frequency; no LO stepping/stitching. Coverage: Lite shows 160/60/30/17/12 m whole, 40 m ≈70 %, 20 m ≈60 %, 15 m ≈50 %, 80 m ≈40 %; Lite-Wide (≈1 MHz screen) shows every HF band whole except 10 m (lower 1 MHz) and 6 m (lower 1 MHz). Lite-Wide stays a later SKU | Sergey, 2026-12-07 |
| L18 | Band-overview mode by LO stepping + stitching: post-launch software feature (firmware + RigStation), no hardware change. Notes: 15–20 ms per window, overlap ~1/3 to cut the DC spike and filter roll-off, per-window I/Q calibration, re-check the ÷4 counter phase after each step, overview only while not operating (missed short signals, less integration per window). Effort: firmware days, RigStation 1–2 weeks | Sergey, 2026-12-07 |
| L19 | No SWR meter in rig-iq: modern CAT radios report SWR measured at the same point; RigStation reads it over CAT for monitoring, alarms and the 6 m heating foldback (warn / ask the radio to reduce power). The DNP REV-detector footprint stays on the rev 0.7 prototype only; remove it from the production board unless a reason appears. Supersedes the SWR part of L12 | Sergey, 2026-12-08 |
| L20 | USB interface model. Lite enumerates as ONE composite USB HS device exposing all interfaces at once: UAC2 sound card 192 kHz ("rig-iq Lite I/Q", I left / Q right) for HDSDR, SDR++ etc.; CDC control port (status, commands, LO); vendor bulk stream at full rate (384 kHz) for the SoapySDR driver / RigPlane; SoftRock LO-control compatibility. The AK5552 runs at 384 kHz and the MCU decimates ×2 for the UAC2 stream (replaces L2's "native 192 kHz" plan). Lite-Wide: one of the two at a time (full 1.92 MS/s stream OR the 192 kHz sound card), switched by a CDC command from the host — no jumpers or buttons. One LO for all consumers: last writer wins; firmware reports LO changes and their source over CDC; Pro shows "LO controlled by another app" and can take it back. Pro identifies rig-iq by USB VID/PID and device name and maps the sound card to the same device (one source in the UI); user picks a device, Pro picks the path | Sergey, 2026-12-08 |
| L21 | Lite RF shield = standard two-piece Würth WE-SHC frame 3670473 + cover 3671473 (47.3 × 23.3 × 5.3 mm), machine-placed; J2 U.FL outside the can, RF enters under the wall on an inner layer; no hand-bent screens | Sergey, 2026-12-08 |
| L22 | Production revision: fixture-ready test points (one side, pads ≥1 mm, pitch ≥2.54 mm, ≥2–3 mm from tall parts, two tooling holes) for a pogo-pin fixture built from JLC parts + 3D-printed frame; firmware TEST self-test command over the CDC control port (synthesizer, ADC, detectors, relays → one result line). Not for prototypes | Sergey, 2026-12-08 |
| L23 | Daughterboard stack hardware is M2 (screws, 11 mm standoffs, nylon washer at H3) at all three holes, because of the shield frame next to H1 / H2 (Lite layout review 2, M1). The 2.7 mm holes on both boards stay | coordinator, 2026-12-08 |
| L24 | BOM made orderable at JLC (details and numbers: `docs/bom-resolve-2026-12.md`): LCSC numbers live in the generators; same-value same-package same-dielectric substitutions approved (C0G stays C0G, ±5 % or better on filter / QSD parts); 100 nF X7R for the DC blocks C803 / C1003; multilayer 1 uH for L901 as a bench-check item; bridge caps must be rated ≥ 200 V (the 50 V part was refused); PE4239 stays (PE4259 is not specified below 10 MHz); SN74AUC2G79DCTR, TPS7A2025PDBVR, SMS7630, SMS7621, BAT15-03W, Würth 3670473 via Global Sourcing (no third-party TPS7A2025 clone); Lite LPF0-LPF2 re-designed around stocked inductor values | coordinator, 2026-12-16 |
| L25 | HF 100 W through line (J302 to J301) widened to 2.0 mm and kept at 50 ohm by referencing it to L3: L2 removed in a 7.2 mm corridor along the line, L1 pour 1.0 mm from the strip edge (grounded coplanar), L3 solid ground and no foreign copper on L3 / L4 within 2.6 mm (2 h) of the strip edge, ground via fence at 1.8 mm pitch; stepped transitions to the SMA launch pads. Solver Z0 50.1 ohm, 54 MHz SWR 3 100 W CW rise about 8 K (was about 39 K). Closes review N2 for HF, HF-Lite/Wide and D4 builds. NOT widened: LINK_HF and the VU strip (D1 sends 100 W HF through them; mounting hole H4 and the coupler stop it): D1 keeps the derating plus bench gate of N2. Details: `kicad/rig-iq-rev07/LAYOUT-REPORT.md` section 2 (N2), `sim/vu/t8_hf_wide.py` | coordinator, 2026-12-16 (implemented by the layout agent) |
| L26 | VU power class is **50 W on 2 m and 70 cm, with margin** (owner, Sergey, 2026-12-16): design target 50 W, thermal verification at 75 W (1.5x, coordinator). The VU through segments outside the 41.2 mm coupled section (ANT_VU, RADIO_VU, the J402 selector link) are widened to a 50 ohm grounded coplanar line over L3 (L2 void, 2.0 mm, pour 1.05 mm, void and L3 / L4 keep-out 1.3 mm from the strip edge, Z0 50.4 ohm), same method as L25; the coupled section (w 0.337, gap 0.350, 41.2 mm, pour 1.05 mm), bridge caps and coupon are unchanged. Result with the improved thermal model (conductor + dielectric loss, real edge distance, closed box, `sim/vu/t9_vu_heat.py`): the target of 20 K at 50 W / SWR 3 is NOT met: wide segments 22 K at 144 MHz and 66 K at 430 MHz, coupled section 39 to 53 K at 144 MHz and 81 to 96 K at 430 MHz (dielectric loss at 430 MHz sets the floor). Open for the coordinator: derating, shorter coupler, coupler over L3, thermal path to the enclosure (`LAYOUT-REPORT.md` section 2). LINK_HF is NOT widened: in D1 the 0.337 mm coupled section carries the same 100 W at 54 MHz and stays the bottleneck (36 K matched, 64 K at SWR 3 at 100 W), so D1 6 m is derated to 50 W (SWR up to 2) in firmware. Return loss of the VU through path (model) 32 dB or better to 450 MHz, was 37 dB (`sim/vu/t10_vu_rl.py`). Selector jumper R306 to R309 changed to a part with a documented rating (see report) | coordinator, 2026-12-16 (owner decision on power; implemented by the layout agent) |

## Phases

1. **Design studies (cloud, simulation)** — done 2026-11-30, `sim/vu/RESULTS.md`. Open: clamp level of the HSMS-286x pair at +29 dBm.
   VHF/UHF coupler geometry and performance on the JLC stack, diplexer,
   VHF/UHF detector, how the HF strip behaves up to 450 MHz (needed for
   Dual-1-jack), PE42540 and fail-safe parts at 450 MHz. Output: `sim/vu/`.
2. **Bench checks on rev 0.6 (Sergey, NanoVNA-H to 900 MHz)**: HF through
   line ANT→RADIO S21/S11 from 1.8 to 450 MHz; SDR path at 144/430 MHz.
3. **Schematic rev 0.7** in KiCad through the repo generators: core on
   CH32V305, VU strip, diplexer, dual detector, fail-safe, Lite header.
   ERC clean; review by a separate agent.
4. **Layout, DRC, fab outputs** (kicad-jlcpcb-production skill), ENIG or
   leaded HASL, BOM with package-width/lifecycle/stock checks
   (rf-electronics-dev skill). Sergey places the order.
5. **Firmware port** to CH32V305 (USB CDC protocol unchanged, dual FWD
   ADC), then bring-up of 0.7 with the same measurement set as 0.6 plus
   144/430 MHz.

## Open questions

- 220 MHz (1.25 m) and 6 m on the VU strip instead of the HF strip?
- Enclosure: the mechanical work in `mechanical/enclosure/` must grow to
  four connectors for the Dual variant (coordinate with that session).
