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

Setup:

- NanoVNA-H 2.8", 1.8–54 MHz, 101 points, SOLT + isolation + thru
  calibration saved to slot 4
- Port 2 connects to T1 pad 4 (TAP) and pad 3 (GND) through an SMA-BNC
  adapter and a clip lead
- The board is unpowered, so U1 sits in its default (unpowered) state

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

### Next

- [ ] First power-up on USB-C: check 3.3 V, WCH ISP enumeration in BOOT
- [ ] Test firmware: hold U1 on TAP → SDR (PA1) except on TX
- [ ] VNA through the SDR port (switch powered), through-line insertion loss
- [ ] TX test with IC-7300 into a 50 W dummy load. Never put the NanoVNA
      or the RTL-SDR on a port that carries TX; use the attenuator on the
      SDR port
- [ ] Core heating at 100 W carrier
