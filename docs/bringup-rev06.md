# Bring-up log: v1 board, schematic rev 0.6

Boards: JLCPCB assembly, ENIG, delivered 2026-10-19. T1, T2 and J7 are
hand-soldered (not in the JLC assembly).

## 2026-10-27: coupler (T1/T2) wound, fitted and measured

### Assembly

- [x] U1 (PE42540) fitted by JLC
- [x] U30 package confirmed: CH32X035 in TSSOP-20 (matches `firmware/README.md`)
- [x] T1 and T2 wound per `docs/winding-guide-ru.md`: FT50-43, 26 AWG
      secondary, RG-316 single-turn primary
- [x] Each winding checked open to the core/braid before soldering
- [x] After T1: ANT/RADIO vs GND open, ANT–RADIO through. Case closes
- [x] After T2: RADIO–GND, TAP–GND and FWD–GND read ≈0 Ω. Expected: DC
      path through the T2 and T1 secondaries, not a fault

Notes:

- Hand winding takes about 1 h per transformer. Consider pre-wound or
  SMD transformers in a later revision.
- Strip the RG-316 jacket to ≈13 mm. The first try at ≈22 mm was too
  long for the arch to sit flat on the pads.

### NanoVNA-H measurement

#### Equipment

| Item | Use | Notes |
|---|---|---|
| NanoVNA-H, 2.8" screen | S11/S21, 1.8–54 MHz | firmware version: TBD |
| SMA cal kit: OPEN, SHORT, LOAD (male) | calibration; LOAD also terminates the far port of the DUT | stock NanoVNA kit |
| SMA cable from PORT1 | drive the through line (ANT or RADIO SMA); THRU standard | stock ≈20 cm; calibration reference plane is at its end |
| SMA–BNC adapter on PORT2 | interface for the probe | |
| BNC-to-alligator clip lead | probe on T1 pad 4 (red, TAP) and pad 3 (black, GND) | length TBD; not de-embedded |

Not used: the 50 W dummy load and the SMA attenuator. They are kept for
the TX test.

#### Method

1. **Range first.** Set the sweep to START 1.8 MHz, STOP 54 MHz, 101
   points, IF BW 1 kHz, before calibrating. A first attempt calibrated
   over the default 50 kHz–900 MHz sweep. With 101 points that leaves
   about six points inside HF, so it was discarded.
2. **Calibrate.** CAL → RESET → CALIBRATE:
   - OPEN, SHORT and LOAD on the end of the PORT1 cable.
   - ISOLN: LOAD on the PORT1 cable, clip lead on PORT2 with the clips
     apart.
   - THRU: the PORT1 cable screwed straight into PORT2 (no adapter),
     clip lead removed.
   - DONE, then save to slot 4. Slots 0–3 hold the full-span
     calibrations; slot 0 loads at power-on.
   - Calibration check: LOAD reads 50.4 + j2.7 Ω, S11 ≈ −31 dB.
3. **Probe.** Refit the clip lead on PORT2: red clip to T1 pad 4 (TAP),
   black clip to T1 pad 3 (GND). Clip on bare solder, keep the clips
   apart (pads are 6.4 mm apart), and route the lead away from the
   through line where possible.
4. **Contact check.** Wiggle the red clip; the trace must not jump. Lift
   the red clip; S21 must drop by ≥ 20 dB. A floating clip shows up as a
   trace rising with frequency (capacitive pickup), not a flat one.
5. **Measurement A** (antenna → radio, the RX sample direction). PORT1
   cable to ANT SMA, LOAD on RADIO SMA. Record S21 (LOGMAG, PHASE) and
   S11 (LOGMAG, Smith) and photograph the screen.
6. **Measurement B** (radio → antenna, the TX direction). Swap: PORT1
   cable to RADIO, LOAD on ANT. Do not touch the clips between A and B.
   Record the same traces.
7. **Directivity** = S21(A) − S21(B) at each frequency.
8. **Readout.** Use marker M1 at 54 MHz for the exact values. The 1.8 MHz
   values were read off the 10 dB/div grid in the screen photos (±2 dB).

The board is unpowered throughout, so U1 (PE42540) sits in its
unpowered state.

#### Possible sources of error (presumed, not verified)

None of these has been isolated by a separate measurement yet. They are
our best explanations, and each is labelled with how it probably shifts
the result.

Probe and fixture:

- **Clip lead pickup (main suspect for the 6 m drop).** The lead is not
  de-embedded. Its loop over the through line couples capacitively and
  inductively, and that coupling grows with frequency. It adds a leakage
  term that mostly hurts measurement B, so directivity probably reads
  *worse* than the board alone at the top of the band. The rising B
  trace (≈3–4 dB/octave) fits this.
- **Clip contact (checked).** Alligator clips on a small pad can make
  intermittent contact. Ruled out here: the wiggle and lift-off tests
  were done, and the A trace is flat with a smooth phase. A floating
  clip would show a trace rising ≈6 dB/octave.
- **Clip lead outside the calibration.** THRU was taken without the clip
  lead, so its loss and phase are not calibrated out. At HF this is
  probably a few tenths of a dB on the absolute level. It does not
  affect A − B, because both use the same lead.

Load on TAP:

- **TAP is not a defined 50 Ω port.** It sees the VNA's 50 Ω in parallel
  with the T2 winding and the unpowered U1. That probably explains why
  coupling reads −26…−28 dB instead of the textbook −20 dB for N = 10.
  It may also shift the balance between the current and voltage samples,
  and so the directivity.
- **U1 unpowered.** The PE42540 RF ports are in an undefined state
  without supply. The coupler's termination will differ once the board
  is powered and U1 selects the SDR port.

Calibration and instrument:

- **Isolation standard.** ISOLN was taken with the clip lead open on
  PORT2, not with a second 50 Ω load. NanoVNA-H isolation is about
  −70…−80 dB on HF, far below the −47…−61 dB measured in B, so the
  effect is probably negligible.
- **Instrument floor.** The NanoVNA-H S21 floor on HF is roughly
  −70…−80 dB. The deepest B value (≈ −61 dB at 1.8 MHz) is only about
  10–15 dB above it, so a better coupler null at the low end would not
  be resolved, and directivity there may be understated.

Readout:

- **Values read from photos.** Only the 54 MHz values are exact (marker
  M1). The 1.8 MHz values were read off the 10 dB/div grid on a photo
  taken at an angle: ±2 dB, with parallax. An earlier quick read gave
  −29 dB instead of −25.5 dB for A at 1.8 MHz.
- **Point density.** 101 points over 1.8–54 MHz is about 0.5 MHz per
  step. Enough for these broadband traces, not for narrow features.

Coupler itself (real effects, not measurement errors):

- **Directivity falls with frequency.** The inter-winding capacitance of
  the 10-turn secondaries on FT50-43, and the T1/T2 phase error, both
  grow with frequency. A share of the 6 m drop is probably real.
- **Braid grounding.** The braid is grounded at side A only (pad 5).
  Its layout relative to the through line affects capacitive coupling.
  A different dress of the coax could move 6 m directivity by a few dB.

#### For a publishable measurement

- Solder an SMA pigtail (RG-316, short) to TAP/GND instead of the clip
  lead. Better still, measure at the SDR SMA with the board powered and
  U1 switched to the SDR port.
- Export Touchstone files (NanoVNA-Saver over USB) for A and B. Plot full
  curves and directivity per band: 1.8, 3.5, 7, 14, 21, 28 and 50 MHz.
- Record a probe baseline: S21 with the red clip lifted a few mm from
  pad 4, in both A and B, to show how much of the leakage is the probe.
- Note the NanoVNA firmware version and cable lengths.
- Use a second 50 Ω termination: the 50 W dummy load (SO-239) through a
  PL-259 to SMA adapter. Check its S11 on the NanoVNA first, up to
  54 MHz. Use it as the DUT far-end termination and for ISOLN, not as
  the calibration LOAD standard.

#### Results

![Coupler directivity](img/coupler-directivity.svg)

| Measurement | Connection | 1.8 MHz | 54 MHz |
|---|---|---|---|
| A: antenna → radio | P1 on ANT, 50 Ω on RADIO | ≈ −25.5 dB | −28.25 dB |
| B: radio → antenna (TX) | P1 on RADIO, 50 Ω on ANT | ≈ −61 dB | −47.01 dB |
| **Directivity (A − B)** | | **≈ 35 dB** | **≈ 19 dB** |
| Through line S11, case A | | | −28.96 dB, 52.34 + j2.80 Ω |
| Through line S11, case B | | | −30.08 dB, 52.06 + j2.45 Ω |

- The 54 MHz values come from marker M1.
- The 1.8 MHz values are read off the screen grid, ±2 dB.

Result: **PASS** on HF; 6 m is borderline against the ≥ 20 dB criterion.

- **Coupling.** About −26 to −28 dB, flat across the band. That is lower
  than the bare −20 dB (N = 10), because TAP also sees the T2 winding
  and the unpowered U1 in parallel with the VNA's 50 Ω.
- **T2 phase.** Directivity exists, and the strong direction is antenna
  → radio. That proves T2 is alive and wound in the correct sense. With
  T2 reversed, A and B would swap.
- **Directivity vs frequency.** It falls with frequency, at roughly
  3–4 dB per octave in case B. This looks like capacitive leakage: the
  clip leads over the through line plus inter-winding capacitance. Part
  of it is the probe, so the board alone is probably slightly better.
- **Through-line match.** Clean: SWR ≈ 1.07 at 54 MHz.

### First power-up and flashing (2026-10-27, evening)

- [x] USB-C from a charger through a USB tester: current below the
      tester's resolution (blank MCU + power LED ≈ 0.6 mA)
- [x] LED2 (power) on, LED1 (TX) off at idle
- [x] 3V3 at J7 pin 1: 3.296 V
- [x] USB ISP: BOOT held at plug-in, `wchisp info` on macOS reports
      CH32X035F7P6 (48 KiB), bootloader 02.60, flash unprotected,
      UID CD-AB-52-5E-A2-BD-C1-C7. The first attempt was missed (BOOT
      released too early or the macOS accessory prompt); hold BOOT 2–3 s
      after plugging in. The ROM bootloader times out after a while
      without traffic
- [x] Bring-up firmware (`firmware/`, commit 2194a41) flashed with
      `wchisp flash`: 1024 bytes written, verify OK, device reset into
      the application
- [x] Functional check of the firmware: done 2026-11-05, see below

## 2026-11-05: firmware functional check, directivity at the SDR port

Setup: NanoVNA-H, calibration slot 4, 1.8–54 MHz, IFBW 100 Hz, 101
points. P2 on the SDR SMA through a plain SMA cable (no clip lead), 50 Ω
on the far end of the through line. Board powered from USB, JP1/JP2
open, bring-up firmware (commit 2194a41).

| Measurement | Connection | S21 at SDR, 54 MHz | Across 1.8–54 MHz |
|---|---|---|---|
| Board unpowered | P1 on ANT, 50 Ω on RADIO | −36.8 dB | flat |
| Powered, A (antenna → radio) | P1 on ANT, 50 Ω on RADIO | −21.05 dB | flat, ≈ −21 dB |
| Powered, B (radio → antenna, TX) | P1 on RADIO, 50 Ω on ANT | −52.97 dB | ≈ −53…−55 dB |
| **Directivity (A − B)** | | **≈ 32 dB** | **≈ 32–33 dB, flat** |
| USB unplugged again, A | P1 on ANT, 50 Ω on RADIO | −36.83 dB | back to the unpowered level |
| USB unplugged, B | P1 on RADIO, 50 Ω on ANT | −73.2 dB | at the NanoVNA noise floor |
| Through line S11 | | −28.8…−29.2 dB, 52.2–52.5 + j2.7 Ω | |

Through line, board powered, P1 on ANT, P2 on RADIO (S21 at 1 dB/div):
insertion loss ≈ 0.1 dB at 1.8 MHz rising to 0.16 dB at 54 MHz; S11
−32.0 dB, 50.73 + j2.43 Ω at 54 MHz (far end terminated by the VNA port).

Spreadsheet with all values and formulas: `docs/measurements/2026-11-05-nanovna-bringup.xlsx`.

Findings:

- **Through line is nearly transparent.** 0.1–0.16 dB, which includes
  the ≈1 % (−21 dB) tapped by the coupler, the ferrites and the SMAs.
- **Firmware works.** After power-up U1 selects RF3 (coupler TAP → SDR):
  S21 rises from −36.8 dB to −21 dB.
- **Coupling ≈ −21 dB, flat.** This matches the design value: −20 dB for
  N = 10, plus ≈1 dB loss in U1 and traces. The −26…−28 dB seen on
  2026-10-27 came from probing TAP with the clip lead while the
  unpowered U1 also loaded it.
- **Directivity ≈ 32 dB across the whole band**, including 6 m. On
  2026-10-27 the clip-lead probe measured ≈19 dB at 54 MHz. Most of
  that drop was probe pickup, as suspected, not the coupler.
- **Unpowered U1 isolates poorly.** RF leaks to the SDR port at
  −36.8 dB, only ≈16 dB below the selected TAP. That is acceptable,
  because on TX the board is always powered and the comparator forces
  RF1. Still, never rely on an unpowered board to protect an SDR.

## 2026-11-05: TX test with IC-7300 and T2 heating

Setup: IC-7300 → RADIO, ANT → 50 W dummy load (SO-239), 50 Ω cal-kit
load on the SDR port, board on USB, bring-up firmware. FM carrier,
14.1 MHz unless noted. Temperatures from a thermal camera on the black
ferrite (shiny brass/chrome and tinned parts read ~38 °C from
reflections and must be ignored), confirmed by touch.

TX detection and match:

- LED1 (TX) lights at every power level, down to RF POWER 0 % on the
  IC-7300 (a fraction of a watt). Threshold ≤ the radio's minimum
  power. To check later: no false trips from nearby stations on a real
  antenna.
- SWR on the radio: 1.0 at 5 W, 1.1 at 25 W, ≈1.2–1.3 at 50 W. Probably
  dummy-load heating; to confirm, measure the load alone at 50 W.

T2 heating (T1 stays at room temperature, 24 °C):

| Run | Power | Start | End | Rise |
|---|---|---|---|---|
| Single 10 s | 50 W | 30–32 °C | 40 °C | +8…10 °C |
| 1st 30 s | 25 W | 24 °C | 35 °C | +11 °C |
| 30 s pause | — | 35 °C | 31 °C | −4 °C |
| 2nd 30 s | 25 W | 31 °C | 39 °C | +8 °C |
| 30 s pause | — | 39 °C | 32 °C | −7 °C |
| 3rd 30 s | 25 W | 32 °C | 40 °C | +8 °C (model predicted 39–40 °C) |

First-order fit:

- Time constant: ≈55–65 s.
- Steady-state rise: ≈+26 °C at 25 W.
- Loss in T2: ≈0.5–0.65 W at 25 W, ≈1 W at 50 W. Consistent with the
  0.16 dB through-line loss measured small-signal. Nearly all board loss
  is in the T2 ferrite, which carries the full line voltage across
  10 turns.

Predicted steady-state core temperature at 24 °C ambient, assuming loss
scales with power:

| Continuous carrier | T2 core |
|---|---|
| 25 W | ≈50 °C |
| 50 W | ≈75–80 °C |
| 100 W (FT8, RTTY) | ≈130 °C: not acceptable (near the 43-material Curie point, enamel limit) |
| SSB/CW at 100 W | ≈50–75 °C depending on duty cycle |

Conclusion: FT50-43 for T2 is fine for SSB/CW and for continuous
carrier up to ~25–50 W, but not for 100 W digital modes. Options for the
next revision:

- two stacked FT50-43 cores for T2;
- FT82-43 for T2 (new footprint, taller case);
- a lower-loss material.

The board needs no change for the current bring-up.

## 2026-11-05: first panorama on a real antenna

Setup: antenna → ANT, IC-7300 → RADIO, SDRplay RSPdx (Ant A/B, 50 Ω)
→ SDR port, board on USB, SDRconnect on macOS, 20 m.

- The panorama shows the same stations as the IC-7300 scope. Signals up
  to ≈S7, no RSPdx overload. After the −21 dB coupler, band noise still
  dominates the RSPdx noise floor on 20 m.
- The evenly spaced comb of vertical lines on the waterfall is the
  inverter air conditioner in the shack, not the board.
- To do: a TX check with the RSPdx behind a 10–20 dB attenuator. The
  waterfall should blank while LED1 is on and return ≈200 ms after
  unkey. Also compare SNR on a quiet band (10/6 m).

## 2026-11-05: TX with the RSPdx on the SDR port (real antenna)

Setup: as for the first panorama, plus a 10–20 dB attenuator in front of
the RSPdx. IC-7300 at 5 W.

- **FM carrier, 5 W.** LED1 on; own signal on the RSPdx ≈S7, i.e.
  ≈−85 dBm, assuming S9 = −73 dBm. Isolation from the line (+37 dBm) to
  the SDR port is ≈100–110 dB. Safe, and seeing one's own signal faintly
  on the panorama is useful.
- **USB, PTT held, no speech.** LED1 stays off: RF is below the
  comparator threshold, so U1 keeps the coupler on the SDR, and the RSPdx
  shows ≈S9+20 (≈−53 dBm). This is the radio's residual carrier and TX
  noise. Part of it reflects from the antenna (not perfectly matched) and
  is sampled in the coupler's forward direction (−21 dB). With speech,
  the comparator trips and the level drops to ≈S7. Pauses longer than the
  200 ms hang reconnect the SDR.
- **Where the TX signal on the RSPdx comes from** (FM, 5 W, antenna,
  same frequency; RSPdx S-meter and SNR):

  | RSPdx input | Level | SNR |
  |---|---|---|
  | 50 Ω load on the RSPdx input | S6 | 31 dB |
  | SDR cable, far end open (board not connected) | ≈S9 | 40–41 dB |
  | SDR cable on the board's SDR port | S9 | 42 dB |

  The board adds only ≈1–2 dB over what the cable picks up from the air.
  The ≈90–100 dB "isolation" figure is limited by stray pickup in the
  shack (5 W radiated from a nearby antenna); the board's own leakage is
  lower. A true number needs a shielded setup: the board in its case,
  double-shielded coax, ferrites on the RSPdx USB cable, or the dummy
  load instead of the antenna.
- **Power steps, FM, antenna, RSPdx behind a 20 dB attenuator**
  (SDRconnect gain unchanged, AGC on):

  | TX power | RSPdx level | SNR | LED1 | Overload |
  |---|---|---|---|---|
  | 5 W | S9 | 42 dB | on | no |
  | 25 W | S9+0 | 44 dB | on | no |
  | 50 W | S9+4 | 46 dB | on | no |

  The level rises much less than the power (+10 dB power → +4 dB),
  probably because of AGC. No overload at 50 W; most of the signal is
  stray pickup (see the table above).
- **Broadband junk on the RSPdx during TX into the antenna** (FM 5 W,
  RSPdx behind a 20 dB attenuator, no Overload): while PTT is held, the
  whole 385 kHz span lights up. Inside it, bright blocks form a comb
  spaced ≈70 kHz. It is continuous for the whole TX, so it is not
  switching clicks.

  | Condition | Broadband junk |
  |---|---|
  | RSPdx with a 50 Ω load on its input | no (only a weak 70 kHz comb) |
  | SDR cable on the RSPdx, far end open | no |
  | SDR cable on the board, TX into the antenna | **yes** |
  | SDR cable on the board, TX into the dummy load | no: clean carrier + modulation |

  Into the dummy load, the own carrier on the RSPdx is S8, SNR 43 dB:
  ≈−79 dBm at the RSPdx, ≈−59 dBm at the SDR port behind the 20 dB
  attenuator. (Recorded as 5 W; the run was actually at 50 W, see below.) It is still an upper bound on leakage, because the dummy
  load and its coax may radiate a little.

  Conclusion: common-mode RF from the radiating antenna gets into the
  RSPdx. It travels on the feedline shields and board ground, into the
  SDR cable shield, then the RSPdx case and USB. Neither the switch nor
  the coupler causes it. It is an installation issue: fix it with a
  clip-on ferrite/choke on the SDR cable and the RSPdx USB cable, a
  metal case for the board, and station grounding. It disappears with
  the receiver inside rig-iq.

  Confirmed with clip-on ferrites. Note: the broadband/comb runs above
  were at 50 W, not 5 W, because RF POWER was left at 50 W after the power
  steps. With 50 W into the dummy load, the own carrier reads S8 →
  ≈−59 dBm at the SDR port vs +47 dBm on the line: **≈106 dB TX
  isolation** (upper bound on board leakage).

  - One ferrite on the SDR cable at the RSPdx removed the broadband haze
    at 50 W. The ≈70 kHz comb remained; it is RSPdx/radio-related, also
    seen with the RSPdx input terminated.
  - A second ferrite (on the RSPdx USB cable) made it worse at 50 W:
    common-mode currents redistributed. The first ferrite does most of the
    work; several turns through one core on the SDR cable work better
    than many clip-ons.
  - At 5 W with both ferrites into the antenna, the waterfall shows only
    the own FM carrier: no haze, no comb.
  - At 50 W with both ferrites into the antenna: no broadband haze. The
    ≈70 kHz comb is present but weak, plus one faint full-width line at
    unkey (a switching or radio transient; cosmetic).

  Installation recommendation: a ferrite (HF material, e.g. Fair-Rite
  31, 2–3 turns) on the SDR cable at the SDR end.
- **Not harmful at this level.** Overload in SDRconnect came from high
  RSPdx gain. But it shows a gap: RF sensing cannot see "PTT pressed,
  almost no RF". Worst case: power just below the threshold with a poor
  antenna SWR.
- **Action:** add a PTT/SEND input (IC-7300 ACC SEND is pulled to
  ground on TX). Isolate the SDR on PTT, and keep the comparator as the
  independent backup. Confirmed: silent USB TX into the dummy load
  gives a much weaker signal on the RSPdx than into the antenna. What
  remains is the coupler's reverse leakage (≈−53 dB) plus the load's
  own SWR ≈1.1–1.3.

## 2026-11-05: unpowered board on a real antenna (fail-safe check)

USB to rig-iq unplugged, RSPdx on the SDR port behind 20 dB, IC-7300 on
RADIO, antenna on ANT. TX runs at **50 W** FM; first recorded as 5 W,
corrected by Sergey.

- **RX.** Nothing from the antenna on the RSPdx: band noise and stations
  vanish. The unpowered U1 passes the TAP ≈16 dB weaker, below the RSPdx
  floor. This makes an unpowered board look "off and safe" — it is not.
- **TX, FM 50 W into the antenna:**
  - unpowered: own signal S9+36 ≈ −37 dBm at the RSPdx, ≈ −17 dBm at the
    SDR port;
  - powered, same setup: S9+1 → the unpowered board is ≈35 dB worse.
- **Back-calculation.** −17 dBm = +47 dBm + reflection − 36.8 dB (unpowered
  path) gives an antenna reflection of ≈−27 dB, i.e. this antenna is well
  matched at 14.33 MHz (SWR ≈1.1).
- **Scaling:**
  - this antenna at 100 W: ≈−14 dBm at the SDR port;
  - SWR 2 at 100 W: ≈+4 dBm;
  - SWR 3 at 100 W: ≈+7 dBm. That is enough to damage HackRF/RTL-SDR-class
    inputs.
- **The unpowered response is non-linear and noisy** (RSPdx behind 20 dB,
  AGC on; readings scatter by ~10 dB between runs):

  | Unpowered board | RSPdx |
  |---|---|
  | Antenna, RF POWER min (≈0.1–0.5 W) | S9+20…30 |
  | Antenna, 5 W | S9+42 (one run) |
  | Antenna, 50 W | S9+30…40 |
  | Dummy load, 5 W | S8, SNR 39 dB |
  | Dummy load, 50 W | S9+20, SNR 57–58 dB |
  | Powered board, dummy load, 5 W (for comparison) | S7, SNR 32 dB |
  | Powered board, dummy load, 50 W (for comparison) | S8, SNR 44 dB |

  Comparison into the dummy load (SNR is more consistent than the
  S-meter here; AGC on):

  | TX power | Powered (SNR) | Unpowered (SNR) | Unpowered worse by |
  |---|---|---|---|
  | 5 W | 32 dB | 39 dB | ≈7 dB |
  | 50 W | 44 dB | 57–58 dB | ≈14 dB |

  From 5 to 50 W the powered leak grows by ≈12 dB and the unpowered leak
  by ≈18–19 dB. The unpowered PE42540 opens up with RF swing (its FETs
  are unbiased), so the gap widens with power: ≈7 dB at 5 W, ≈14 dB at
  50 W, presumably more at 100 W. The S-meter suggests ≈26 dB at 50 W
  (S8 vs S9+20), but its readings scatter.
  (This replaces an earlier guess that the unpowered switch self-biases
  and isolates better at high power; the dummy-load data contradicts it.)
  To do: a controlled run with AGC off, fixed gain, 40 dB in front of the
  RSPdx, and 5/25/50 W.
- **Action:** fail-safe SDR port in the next revision (TODO: NC shunt
  and/or limiter); try both as bodges on rev 0.6 first. Until then, never
  connect an SDR to an unpowered rig-iq; keep an attenuator on the SDR
  port.

## 2026-11-05: USB CDC firmware on hardware

Firmware `afa2f38` (USB CDC, protocol in `firmware/README.md`) flashed
with `wchisp`. After flashing, the chip resets back into the ROM
bootloader (the bootloader holds the D+ pull-up). Unplug and replug USB
without BOOT to start the application.

- **Enumeration.** macOS enumerates it as "rig_iq", 1209:0001, serial =
  chip UID; port `/dev/cu.usbmodem1101`.
- **Commands.** `VER` → `OK rig-iq fw 0.2.0`. `GET`, `HANG` (300 → 200
  ms) and `TX 1` / `TX 0` behave as specified; `FOO` → `ERR unknown`.
- **Software TX expiry.** After a single `TX 1`, `swtx` drops at 2.00 s
  and `sel` returns to TAP at 2.20 s (200 ms hang).
- **Hardware TX** (IC-7300 FM into the dummy load, status polled at
  10 Hz). `tx=1`/`sel=NONE` for the whole transmission; `sel=TAP`
  returns 0.20 s after `tx=0` on every run.
- **Forward-power detector** (`fwd=`, raw ADC 0..4095, 16-sample
  average; idle `fwd=0…1`):

  | TX power | fwd (median) |
  |---|---|
  | 5 W | 327 |
  | 25 W | 889 |
  | 50 W | 1458 |

  The response is monotonic and stable within a few counts. It follows a
  diode detector: roughly ∝ P^0.6–0.7 over this range. Extrapolated
  100 W ≈2100, so there is headroom to 4095. A per-unit calibration table
  will need more points, including below 5 W and at 100 W.

### Next

- [ ] TX test with IC-7300 into a 50 W dummy load. Never put the NanoVNA
      or the RTL-SDR on a port that carries TX; use the attenuator on the
      SDR port
- [ ] Core heating at 100 W carrier

## 2026-11-06: 1N5711 limiter bodge on the SDR port

Antiparallel pair of 1N5711 (DO-35, through-hole) soldered across the SDR
SMA: center pin to the two ground legs, one diode per ground leg, both on
the top side. Leads form loops of ≈1 cm (≈8–10 nH). Purpose: rehearsal of
the fail-safe limiter and a check of the SPICE model before the BAT85
arrives (`sim/failsafe/RESULTS.md`).

Diode check (multimeter diode mode): single 1N5711 Vf = 0.273 V; pair in
place, signal to ground, 0.269 V in both directions.

NanoVNA-H, calibration slot 4, 1.8–54 MHz, 101 points, board on USB,
JP1/JP2 open. Same connections as on 2026-11-05.

| Measurement | Connection | 2026-11-05, no diodes | 2026-11-06, 1N5711 pair |
|---|---|---|---|
| Unpowered, A | P1 ANT, P2 SDR, 50 Ω on RADIO | −36.8 dB | −36.9 dB |
| Powered, A, 54 MHz | P1 ANT, P2 SDR, 50 Ω on RADIO | −21.05 dB | −21.48 dB |
| Powered, B, 54 MHz | P1 RADIO, P2 SDR, 50 Ω on ANT | −52.97 dB | −53.65 dB |
| Directivity (A − B), 54 MHz | | ≈32 dB | ≈32.2 dB |
| Through line S21, 54 MHz | P1 ANT, P2 RADIO | −0.16 dB | −0.17 dB |
| Through line S11, 54 MHz | P1 ANT, P2 RADIO | −32.0 dB | −31.2 dB, 50.3 + j2.7 Ω |

Findings:

- **The limiter costs ≈0.4 dB of coupling at 54 MHz** (diode capacitance
  ≈2 pF for the pair plus the lead loops). Invisible in RX on HF/6 m:
  band noise is tens of dB above the receiver floor.
- **Directivity and the through line are unchanged.** The diodes stay
  off at NanoVNA levels.
- **Measurement pitfall.** The first attempt showed S11 ≈ 0 dB
  (1.3 − j123 Ω, an open with ≈24 pF) at ANT with or without the load on
  RADIO. Load and cable were fine on their own; DC continuity ANT↔RADIO
  was fine. After reseating the SMA on ANT everything read normal: a
  half-mated SMA. Check S11 on the input port first; ≈0 dB means a bad
  connection, not a board fault.

Next: TX test with the limiter (powered and unpowered, RSPdx behind
20 dB), then BAT85 in place of 1N5711 with short leads, no loops.
