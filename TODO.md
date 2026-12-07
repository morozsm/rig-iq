# TODO

## Buy (2026-10-06)

- [x] DigiKey SO 102103985 (2026-10-07; invoice 134094546, $53.12 total):
      - 25 × Fair-Rite 5943000301 (FT50-43, 12.7 × 7.15 × 4.9 mm)
      - 10 × Fair-Rite 5943000601 (FT82-43, 21.0 × 13.2 × 6.35 mm; not a
        drop-in fallback for T2: it needs a new footprint and a taller
        case, see `docs/pcb.md`)
      - 3 ft RG-316 (PTFE) coax (9212762B0086): through conductor for both
        cores (cut ≈45 mm per core, trim to 40 mm after a test fit, see `docs/winding-guide-ru.md`); RG-58
        not needed
      - SparkFun PRT-11363 magnet wire kit: 22 AWG 40 ft, 26 AWG 75 ft,
        30 AWG 200 ft. Use 26 AWG. The enamel is not sold as
        solder-strippable: scrape or sand the ends
      (on hand 2026-10-19)
- [x] SMA connectors — assembled by JLC (C496550)
- [x] WCH-LinkE programmer (ordered 2026-10-07)
- [x] CH32X035 development board (WeAct / WCH, ~$3–5) (on hand 2026-10-19)
- [ ] Reserve PE42540G-Z (LCSC C17553633, 83 pcs in stock) via JLC parts
      pre-order when the PCB is ready — check on received boards whether
      U1 is fitted (2026-10-19)

## Build and measure

- [x] v1 boards (schematic rev 0.6) delivered assembled by JLCPCB, ENIG
      (2026-10-19); T1, T2, J7 not fitted (hand-solder). Not tested yet
- [x] Verify U30 package on received boards: TSSOP-20 confirmed (2026-10-27)
- [x] Bring-up: T1/T2 wound and fitted, NanoVNA polarity check passed
      (2026-10-27, `docs/bringup-rev06.md`)
- [x] First power-up on USB-C and flashing (2026-10-27, `docs/bringup-rev06.md`)
- [ ] Wind one tandem-match coupler (N = 10) on FT50-43 (baseline; FT37-43
      only as an optional experiment); measure with
      NanoVNA: coupling, directivity, through-line SWR/insertion loss,
      1.8–54 MHz
- [ ] Primary conductor experiment (RG-316 prep is the slow, fiddly step):
      wind one T1/T2 pair with each option and repeat the A/B directivity
      measurement (`docs/bringup-rev06.md`), IFBW ≤ 100 Hz:
      1. RG-316 (baseline, measured 2026-10-27)
      2. Hand-formable .086" coax (RG-405 class, tin-soaked braid: cuts
         clean, no loose strands), e.g. Micro-Coax UT-085C-FORM,
         Huber+Suhner SUCOFORM_86_CU (84084633); quickest source: cut an
         SMA–SMA .086" hand-formable jumper
      3. Bare PTFE-insulated wire, no shield (expect lower 6 m directivity)
      4. Bare wire inside a copper-foil or thin brass-tube shield, grounded
         at one end only (keeps the electrostatic screen without coax prep)
      Production option if 3 or 4 holds directivity: have a winder supply
      the secondary on a pinned toroid header; the primary becomes a plain
      wire or pin through the header, no coax stripping on the line
- [x] Core heating (2026-11-05, `docs/bringup-rev06.md`): T2 loses ≈1 W at
      50 W; predicted ≈50 °C at 25 W and ≈75–80 °C at 50 W continuous,
      ≈130 °C at 100 W. Not OK for 100 W digital modes
- [ ] T2 for 100 W continuous. Options:
      1. Two stacked FT50-43 on the current footprint (fits: same 12.7 mm
         height, 9.8 mm along the coax). Stack BOTH T1 and T2: ngspice shows
         that doubling only T2 breaks the T1/T2 balance (directivity drops).
         Try first, together with the
         hand-formable coax. Prediction: about half the core loss, ≈70 °C at
         100 W continuous instead of ≈130 °C, double inductance; watch
         6 m directivity (longer winding)
      2. FT82-43 standing: new footprint, case raised by ≈5–6 mm (lid
         height is acceptable)
      3. FT82-43 lying flat, primary passing vertically through the board
         (plated hole under the core centre): low profile, larger footprint
      4. Lower-loss material (check coupling at 160 m)
      Measure each: A/B directivity at the SDR port + 25 W heating curve
      (3 × 30 s TX / 30 s pause)
- [x] PCB layout v1 (docs/pcb.md), coupler on board (two standing toroids)
- [x] Layout review (docs/pcb.md, "Layout review")
- [ ] Check JLC rotations in the placement preview; if rails are added,
      top/bottom edges only
- [x] Verify the LGA-32 footprint (EasyEDA import) against the pSemi drawing
- [x] LCSC numbers for all machine-assembled parts
- [x] Rev 0.6 review fixes: DET_DIV on PA4 (ADC errata), 100k MCU drive,
      RX ANT DC block, 4 W FWD termination, EP windowpane paste, CPL rotations

## Next board revision

Decision 2026-11-05 (revised the same evening):
- The ADC3544 + STM32U5A5 receiver is too expensive (≈$120 cost at 100 pcs,
  level with an RSPdx at retail), so it goes to the archive.
- Product line, built from ONE PCB with assembly variants (parts not fitted):
  - **rig-iq Switch**: rev 0.6 front end + fixes. For users with their own
    SDR (any SoapySDR device, e.g. RSPdx, Airspy). Target cost ≈$30–45.
  - **rig-iq Lite**: Switch + a built-in Tayloe (QSD) receiver (MS5351M LO,
    analog switch, op-amps, 96–192 kHz audio ADC), streamed as USB audio
    (≈±48…96 kHz panorama around the operating frequency, like a radio's
    built-in scope). Target cost ≈$55, retail ≈$99–129.
- No RTL-SDR in the product: no module inside the enclosure and none
  bundled (the earlier v1/v2 plan is dropped).
- rev 0.6 with bodges stays the test bed and daily panadapter.
- Open design points for the shared board:
  - one MCU for both builds: switch control + USB CDC (+ USB audio and I2S
    for Lite). CH32X035 has no I2S; candidates are RP2040 (PIO I2S +
    USB FS) or an STM32 with I2S + USB FS;
  - routing of the PE42540 SDR output: SMA (Switch) vs the internal
    receiver (Lite). Use a 0 Ω/solder option or a second small RF switch
    so Lite can still feed an external SDR;
  - the fail-safe SDR port (NC shunt + BAT85 pair) is needed in both
    builds;
  - QSD prototype first: panorama quality, I/Q balance, LO from MS5351M,
    TX behaviour.


- [ ] rig-iq Lite / Lite-Wide decisions 2026-12-07: see
      `docs/rev07-dual-band-plan.md` L1–L13 (AK5552 384 kHz for Lite,
      AD7380 for Lite-Wide, Si5351A + 4f/÷4 LO, LPF bank, LNA with bypass,
      I/Q correction in Core). The PCM1820 item below is superseded by L2
- [ ] Bench: Si5351A and MS5351M at 216 MHz (`tools/pico/si5351_test.py`,
      watch on the RSPdx); note the highest clean frequency for each
- [ ] Dev-board check: AK5552 → CH32V305 SPI-slave capture at 384 kHz with
      LRCK alignment; USB HS sustained throughput
- [ ] ngspice Monte-Carlo: LPF bank values and tolerances; ÷4 divider timing
- [ ] Info package in Russian for fellow hams (after schematic with
      preliminary values)
- [ ] (superseded by L2) rig-iq Lite audio ADC: PCM1820 (113 dB, 192 kHz, active, ≈$2–3;
      PCM1821 106 dB pin-compatible fallback). CS5361/CS5381 are obsolete.
      Test the dynamic range enhancer (DRE, up to 123 dB) on vs off: strong
      carrier plus a weak one in the same panorama, look for gain-step
      spurs and noise-floor pumping in the waterfall. Default: DRE off
- [ ] rig-iq Lite MCU: WCH CH32V305/307 (USB High Speed with on-chip PHY,
      I2S, internal flash, ≈$1.5–2, same toolchain as CH32X035). Needed for
      192 kHz × 24-bit stereo over USB Audio 2.0; USB Full Speed (RP2040,
      RP2350) tops out at 96 kHz × 24 or 192 kHz × 16. Prototype path:
      Nucleo U5A5 as UAC2 device (tone generator, then PCM1808 module)
- [ ] rig-iq Lite USB control: composite device = UAC2 stereo input
      (left I, right Q) + CDC (rig-iq protocol) + the SoftRock/PE0FKO Si570
      vendor-request protocol, so HDSDR (ExtIO_Si570), SDR Console, CuteSDR
      and usbsoftrock tune the LO with no rig-iq software. Check which apps
      still support it and the USB VID/PID they expect
- [ ] rig-iq Lite analog supply: separate low-noise LDO (e.g. LP5907 /
      TPS7A20 class, ≈6–7 µVrms) for the QSD, op amps and ADC AVDD. A clean
      5 V cannot come from 5 V USB, so run the analog chain at 3.3 V:
      SN74CBTLV3253 instead of SN74CBT3253, MCP6022 at 3.3 V, Vref 1.65 V.
      Re-check headroom and Ron in sim/qsd before the layout
- [ ] Optional PTT/SEND input (keep RF sensing as the primary, cable-free
      path; rig-iq must work with no wiring to the radio). Silent SSB TX
      stays below the comparator threshold, so the SDR stays on the coupler
      and sees the radio's residual carrier reflected from the antenna
      (≈S9+20 on the RSPdx, ≈−53 dBm). That is harmless for the RSPdx and
      matters only for fragile SDRs at very low power with a poor SWR. If
      fitted, use it as an extra isolation source, OR-ed with CMP_N. The
      cable-free alternative: RigStation already knows TX state over CAT
      and could send "TX" to rig-iq over USB CDC (firmware forces RIGIQ_SEL_NONE)
- [ ] T2 core for 100 W continuous (see "Build and measure")
- [ ] **Fail-safe SDR port when rig-iq is unpowered** (found 2026-11-05).
      Unpowered PE42540 isolates poorly: the SDR port is only ≈16 dB below the
      selected TAP (−36.8 dB from the line, direction antenna → radio).
      TX with the board unpowered: the wave reflected from the antenna is
      sampled in the forward direction. At 100 W and SWR 1.5–3, that puts
      roughly 0…+7 dBm on the SDR port, enough to damage HackRF/RTL-SDR-class
      inputs and marginal for others. Candidate fixes, combinable:
      1. A normally-closed (NC) signal-relay contact or depletion-mode FET that
         shunts the SDR port to ground/50 Ω while unpowered and opens when
         5 V is present;
      2. A passive limiter at the SDR connector (series R + antiparallel
         Schottky/PIN diodes to ground), clamping to a few dBm;
      3. Until then: document "never connect an SDR to an unpowered rig-iq",
         and use an attenuator.
      ngspice (2026-11-05, `sim/failsafe/RESULTS.md`):
      - 1N5711 clamps weakly (RS ≈30 Ω): +7 dBm in → +5.1 dBm out, +20 → +15.8.
        BAT85 pair: +7 → +1.6, +10 → +2.6, +20 → +6.4 dBm. 0.2 dB loss at 54 MHz,
        invisible in RX (IM3 < −115 dBc at −40 dBm).
      - The NC relay shunt is limited by contact-path inductance: 10 nH gives
        46 / 29 / 23 / 17.5 dB at 1.8 / 14 / 28 / 54 MHz. Keep it ≤5 nH and put
        no series resistor. Still enough to bring +7 dBm to ≈−10 dBm at 6 m.
      - Plan: an NC relay with a short path, then a BAT85-class Schottky pair;
        a 3–6 dB pad if ≤+3 dBm at +20 dBm in is required.
      Verified 2026-11-05: unpowered, 50 W into a well-matched antenna
      (SWR ≈1.1) → ≈−17 dBm at the SDR port (S9+36 on the RSPdx behind
      20 dB; powered: S9+1). ≈−14 dBm at 100 W on this antenna; up to ≈+7 dBm
      at 100 W and SWR 3.

## Firmware (CH32X035)

- [x] Minimal: GPIO, tick, watchdog, hang timer, input select (port of
      `firmware/src/rigiq_logic.c`); flashed and verified 2026-11-05
- [x] USB CDC: status, configuration, forward power (verified on hardware 2026-11-05)
- [ ] Power meter calibration (per unit) and PEP/average

## Later

- [ ] SWR meter (needs a separate bridge; PA6 reserved)
- [ ] SWR alarm → USB → RigStation unkeys the radio over CAT (second
      protection stage on top of the radio's own SWR fold-back; needs the
      reflected-power detector above)
- [ ] Check which radios expose a USB panorama (e.g. FTDX101) to refine
      the target list
