# rev07 detector and BAT15-03W check

**Disposition.** Keep the current build as the reference. A direct substitution fails the detector sensitivity check. A series string in each direction is worth testing on a separate coupon. None of the alternatives is qualified for RF protection. This study changes no fitted values, footprints, copper or manufacturing files.

All calculated results below are [SIM] from ngspice 47. Circuit values and part locations follow [rev07](../../../kicad/tools/rev07_design.py) and [Lite](../../../kicad/tools/lite_sch_gen.py). All tuning options and extrapolations are [EST]. No hardware measurements were used.

## Comparator network

[SIM] R701/R702 alone give 64.83 mV. In RX both MCP6561 outputs are high even on HF-only or VU-only builds. In the absent channel the detector input is grounded. With the optional trims open each output sees TP701 through 1 MΩ plus 1 kΩ. For ideal 0 V and 3.3 V outputs H and U,

```
TP701  = (3.3/49900 + (H + U)/1001000) / (1/49900 + 1/R702 + 2/1001000)
REF_HF = TP701 + (H - TP701)/1001
REF_VU = TP701 + (U - TP701)/1001
```

[SIM] With R702 = 1 kΩ, TP701 is 71.16 mV and both pins are at 74.38 mV. When one output falls, its pin first falls to 71.09 mV. C701 then relaxes with a 97.84 µs time constant to 67.93 mV at TP701 and 67.86 mV at that pin. Changing R702 to 866 Ω moves **both** RX pins to 65.04 mV. It is not a channel trim.

[DS] [MCP6561 DS20002139E](https://ww1.microchip.com/downloads/en/DeviceDoc/MCP6561-1R-1U-2-4-1.8V-Low-Power-Push-Pull-Output-Comparator-DS20002139E.pdf) specifies ±10 mV input offset at VCM = VSS. The sweep applies that magnitude as a sensitivity check [EST]. Internal hysteresis, actual output swing, tolerances, rail variation, and propagation time are excluded.

## Detector comparison

[SIM] Nominal crossing power in W at 27 °C. R601 = 2.2 kΩ, R702 = 1 kΩ, C601/C602 = 100 pF, R603/R605 = 100 kΩ unless shown. The HF coupling is −21 dB, with −30 / −21.562 / −21.281 dB on VU [EST from the prior coupler model]. The two bands use separate detectors. D605/D606 are DNP. The main-board BOM and Lite use different reference namespaces.

| Rectifier and clamp per band | R602 / R604 (Ω) | 1.8 MHz | 14 MHz | 28 MHz | 54 MHz | 144 MHz | 430 MHz | 450 MHz |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| SMS7630-079LF and SMS7621-005LF as captured | 510 / 2200 | 0.610 | 0.611 | 0.612 | 0.617 | 0.633 | 0.523 | 0.534 |
| SMS7630-079LF and one BAT15 pair | 510 / 2200 | 0.635 | 0.635 | 0.637 | 0.642 | 0.743 | 0.614 | 0.627 |
| BAT15 and one BAT15 pair | 510 / 2200 | 1.434 | 1.438 | 1.443 | 1.449 | 1.805 | 1.256 | 1.290 |
| BAT15 and one BAT15 pair, retuned | 1200 / 1000 | 0.493 | 0.496 | 0.500 | 0.509 | 0.732 | 0.311 | 0.314 |
| BAT15 and two in series per polarity | 887 / 1870 | 0.492 | 0.494 | 0.496 | 0.501 | 0.630 | 0.407 | 0.412 |
| Same strings, R603 = 10 kΩ | 1780 / — | 0.499 | 0.500 | 0.502 | 0.510 | — | — | — |

[SIM] Each point solves the RF-cycle mean rectifier current at the comparator pin voltage against the bleed current. A missing root through 128 W is null. The steady mean threshold differs from the first instantaneous crossing when ripple is large. A sine burst starting at zero was also simulated with the real hold RC, over 30 µs on HF and 5 µs on VU. The first crossing excludes all subsequent control and switch delays. It may be too short to operate the comparator.

[SIM] At 14 MHz and 1 W, first crossings were 0.383 µs as captured, 1.515 µs for the retuned single pair, 0.660 µs for the strings and 0.231 µs for the strings with a 10 kΩ bleed. At 0.5 W the retuned single pair took 9.60 µs at 14 MHz and did not cross at 54 MHz in the simulated interval.

### Why a nominal retune is insufficient

[DS] [Infineon BAT15-03W, Table 3](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bat15-03w-ds-en.pdf) gives low / typical / high VF of 0.16 / 0.25 / 0.32 V at 1 mA and 0.25 / 0.35 / 0.41 V at 10 mA at 25 °C. [EST] The new fits solve IS and RS for each paired set with N = 1.05, CT = 0.28 pF, LS = 1.8 nH and the existing temperature law. The vendor does not guarantee correlated extrema or this extrapolation to µA currents. The old BAT15 fit is retained as a control. [SIM] At 14 MHz it predicts 1.269 W with R602 = 510 Ω and 0.514 W with 820 Ω and R702 = 866 Ω. The new typical fit gives 1.438 W and 0.587 W respectively. [DS] The captured SC-79 uses 0.7 nH per [Skyworks 200041AH](https://www.skyworksinc.com/-/media/SkyWorks/Documents/Products/201-300/Surface-Mount-Schottky-Diodes_200041AH.pdf). Package capacitance remains an estimate.

[SIM] At 14 MHz with the retuned single pair, ±10 mV shifts the nominal trip to 0.365–0.688 W at 27 °C. The typical fit at −20 °C gives 1.257 W. With a high-VF rectifier and low-VF clamp, the hold node peaks at only 55.9 mV at 100 W in the final cycles and never reaches the pin voltage in the burst. Swapping the extremes gives 0.184 W at equilibrium. These are sensitivity cases, not estimates of failure probability.

[SIM] Two series diodes in each direction plus a single rectifier use five BAT15 devices. With 887 Ω and 100 kΩ the same unfavorable mixed case crosses at 2.65 W. The nominal 100 W output reaches 434 mV at 14 MHz, requesting 4.39 V from the existing ×10.1 ADC amplifier on 3.3 V. The 10 kΩ option still clips and the unfavorable case moves to 7.51 W. At 1.8 MHz and 100 W that option has 289–413 mV ripple extrema. Prefer the 887 Ω coupon for further work. Re-scale ADC gain and calibration before evaluating power readout. No common VU resistor in the tested grid restores the target across both bands.

## RF clamps and Lite

[SIM] The RF3_IN, RXANT_SW and FS_NODE banks each use two **parallel** antiparallel pairs. The current probes already sample the first pair. Average real pair power is mean(v × (ia + ib)). Multiply by the pair count only for a matched bank. Peak and positive mean are branch currents including displacement current. At +29 dBm, 1.8 MHz with a 50 Ω source and load:

| Fit | Branch peak / positive mean (mA) | First / second pair (mW) |
|---|---:|---:|
| Original BAT15 | 159.8 / 49.8 | 79.2 / 79.2 |
| Updated typical | 157.4 / 49.0 | 87.5 / 87.5 |
| Low VF and typical | 195.0 / 62.5 | 95.5 / 58.8 |

[SIM] The separate legacy high-VF stress model gives 104 mW **per pair**. With two separate SOD-323 packages and symmetric drive this is about 52 mW per device. [DS] Infineon Table 2 lists 110 mA and 100 mW per device at TS ≤ 78 °C for the power rating. An RF peak alone cannot qualify pulse operation. Check duty, pulse length, solder temperature, unequal sharing and real isolation time. Do not reduce these banks or infer continuous survival. The switch input criterion does not establish SDR safety.

[SIM] Lite and Wide D301 were tested behind the 150 / 37.4 / 150 Ω pad with a matched 50 Ω load, C301 approximated as a short. For 13.5 and 14 MHz at −20 dBm per tone, IM3 is −109.5 dBc with SMS7621, −99.1 dBc with one typical BAT15 pair and −117.6 dBc with two in series per direction. At +20 dBm single-tone input the peaks are respectively 0.763, 0.523 and 0.896 V. Stacking improves nominal linearity while passing more overload voltage. Neither real filter impedance nor mixer, noise or recovery is included. Verify on the actual receiver. Single BAT15-03W parts require layout changes at all SMS positions.

## Reproduction and bench decision

Run `sh run_all.sh` here with ngspice, Python, NumPy, SciPy and Matplotlib. Use `python3 test_rev07.py` for the independent DC reference, current-sharing and mismatch regression checks. The older T3 and T6 are normalized controls. T2/T4 use the loaded RX pin. T7–T9 retain the legacy fit.

* [Grid](data/s8_grid.json), [temperature and mismatch](data/s8_corners.json), [RC bursts](data/s8_burst.json), [strings](data/s8_stack.json), [string bursts and control](data/s8_stack_burst.json), [sharing and D301](data/s9_banks.json).
* [EST] Compare reference and coupon using a generator, attenuation and dummy loads. Characterize low-current VF across lots and temperature first. Measure both TP701 and the active pin, first and sustained detector crossings, actual RF isolation, residual power, ADC clipping and two-tone receiver response. Keep the SDR disconnected. Require measured margins against actual downstream limits before adopting a substitute.
