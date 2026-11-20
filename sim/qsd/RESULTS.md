# QSD (Tayloe detector) breadboard simulation - results

Status: pre-build simulation, not committed. Numbers are in `key_numbers.json`, raw ngspice results in `spice_results.json`.

**Provenance caveats (read first)**
- The repo could not be cloned (GitHub access for `morozsm/rig-iq` was not enabled in this session and the attach request was denied), so this work is in `/home/claude/rig-iq-qsd/sim/qsd/`. I did **not** read `docs/lite-qsd-breadboard.md` or `sim/failsafe/`; the circuit is built from the summary in the task. Check it against the doc before trusting component-level conclusions.
- Microchip's MCP6022 SPICE model download is blocked (HTTP 403), so the op amp is a **behavioral macromodel**: GBW 10 MHz, A0 100 dB, SR 7 V/us, rail-to-rail in/out (output stops 25 mV from the rails), 6 pF input capacitance. The output current limit and the input noise are not modeled in the transient (loads are under 1 mA). The 8.7 nV/rtHz is used only in the analytic noise estimate (Q5b).
- Switch model: voltage-controlled switch, Ron 5 ohm, Roff 100 Mohm, 5 pF per B pin, 10 pF at node 1A, break-before-make decode of (S1,S0) with 2 ns edges. Ron is constant: the real CBT3253 Ron-vs-voltage nonlinearity and charge injection are **not** modeled.
- Two engines were used and cross-checked. **ngspice** transient with lock-in demodulation (single and multi-tone) is the reference. An **exact periodically-time-varying (LPTV) solver** in numpy (`qsdlib.py`, ideal switches with Ron, matrix exponentials, ideal-opamp virtual-short amplifier) is used for dense sweeps and the Monte Carlo. They agree to within 0.25 dB in gain (0.15 percent at 50 kHz offset), 0.0001 deg in I/Q phase, and about 3 percent in Zin.
- "S9 = -73 dBm at the antenna, after the -21 dB coupler" is read as **-94 dBm at the detector** (S9+40: -54 dBm). The table in Q5 also lists -73/-33 dBm at the detector in case that was meant.

## Summary of findings

| # | Question | Result | Verdict |
|---|---|---|---|
| 1 | DC point | Vref 2.50000 V, 1A and B1..B4 2.49999 V, outputs 2.4997 V (model offset 0.3 mV); 2.50 V headroom to each rail (clip at about +/-2.475 V pk) | OK |
| 2 | Baseband response (F = 7.1 MHz) | Low-frequency gain 17.3 V/V per V of source EMF (24.8 dB, includes x10 amp). -3 dB at **74 / 49 / 34 kHz** for C = 10 / 15 / 22 nF. F-d sideband is 1 to 2 kHz wider and 0.1 to 0.2 dB hotter | OK; C sets the IF bandwidth |
| 3 | I/Q sign | Q **leads** I by +90.000 deg for F+d (USB) and lags by 90 deg for F-d. I+jQ = exp(-j w t) for USB, so USB lands at negative baseband frequency | **Swap I/Q** (or invert spectrum) in the SDR |
| 4 | Image rejection (MC, N=300 per row) | Median / 10th percentile at 50 kHz offset: caps +/-1%, LO error 0 deg: **47.9 / 41.0 dB**; LO error 0-3 deg uniform: **38.9 / 34.5 dB**; caps +/-5%, 0-3 deg: 38.6 / 31.5 dB. After static SW IQ correction: 40.8 / 36.4 dB (1% caps), 41.3 / 33.5 dB (5% caps) | LO phase error dominates; 35-45 dB typical |
| 5 | Levels | Conversion gain per channel: dBV = P(dBm) + 17.6 at 10 kHz offset (+17.8 near DC, +14.7 at 50 kHz). S9 (-94 dBm at detector): 0.15 mV rms = -76 dBV = -74 dBu. S9+40 (-54 dBm): 15.1 mV rms = -36 dBV = -34 dBu. Op amp reaches the rails at **-12.8 dBm** at the detector (1 dB compression -10.8 dBm); the switch node 1A is only 0.28 Vpp then | Gain x10 is right; op amps limit before the switch or the Scarlett |
| 6 | Zin / S11 (50 ohm ref) | 7.05 MHz: 15+j41 ohm (-3.1 dB); 7.10 MHz: 206-j21 ohm (-4.3 dB); 7.15 MHz: 13-j41 ohm (-2.6 dB). Within +/-100 kHz of the LO |S11| is only -2.2 to -4.5 dB (VSWR 4 to 6) | Poor match; add a pad |
| 7 | Harmonics | Unfiltered: 3F -9.4 dB, 5F -14.0 dB, 7F -16.8 dB relative to F+d (the ideal 1/n law); 2F and 4F below -120 dB. With a 5-pole 9 MHz LPF: 3F **-51 dB**, 5F -81 dB, 7F -75 dB (5F/7F near the simulation floor). In-band cost: -1.0 to +1.5 dB ripple | Filter is needed; band-switch it |
| 8 | Not simulated | Noise (only an analytic estimate), Si5351 phase noise and phase resolution, layout, switch nonlinearity | see end |

### Recommendations for the breadboard

1. **Sampling caps:** 15 nF (C0G/NP0 or film, 1% or better, matched from one reel/bin) for a 96 kHz Scarlett setting (-3 dB at 49 kHz, close to Nyquist). Use 10 nF at 192 kHz (-3 dB at 74 kHz). 22 nF is only suitable for 48 kHz.
2. **Amp gain:** keep **x10** (10k / 100k). It reaches the rails at +8 dBm at the coupler input (-12.8 dBm at the detector), i.e. about S9+81 dB, and S9+40 is only 15 mV rms. Socket Rf so x20 (200k) can be tried if the Scarlett gain knob has to be turned up a lot (x20 clips about 6 dB lower, still S9+75).
3. **Lower the resistor values for noise:** 2.2k input / 22k feedback and Rg (instead of 10k/100k) cost only 0.6 dB gain (BW 54 vs 50 kHz) and improve the analytic noise figure by about 4 dB (Q5b). 1% resistors minimum.
4. **Input low-pass filter** between the coupler tap and C1 (see Q7): for the 40 m breadboard, 5-pole Butterworth, 50 ohm, **220 pF - 1.5 uH - 680 pF - 1.5 uH - 220 pF** (about 9 MHz). Band-switched plan for LO 7-54 MHz is in the Q7 table (5 filters, fc about 1.25 x band top).
5. **Match / coupler protection:** put a **6 dB pad** (worst-case return loss 14 dB instead of 2 dB) between the coupler tap and the filter, or accept degraded coupler directivity. A 10 dB pad gives 22 dB. The pad costs the same amount of noise figure.
6. **Transmit protection (not in the simulation, but follows from the numbers):** the detector reaches the rails at -12.8 dBm. A 100 W transmitter through a -21 dB tap delivers about +29 dBm. Add a Schottky diode limiter or a TX-mute relay ahead of the filter, and check the doc for how TX is handled.
7. **LO phase accuracy:** keep the S0/S1 phase error under 1 deg if possible. With LO phase error of 1-3 deg, static SW correction leaves only 35-45 dB of image rejection (Q4).

---

## Q1. DC operating point
Averaged over 200-400 us of the transient with no signal, starting from the quiescent point (`.ic`). Ripple on every node is below 6 uV pp.

| node | mean V |
|---|---|
| Vref | 2.499999985 |
| 1A | 2.499992 |
| 1B1 / 1B2 / 1B3 / 1B4 | 2.499992 / 2.499992 / 2.499992 / 2.499992 |
| I out, Q out (before the 10 uF) | 2.49973 / 2.49973 |

Headroom: 2.50 V to 5 V and 2.50 V to ground, so a symmetric swing of about +/-2.475 V pk (1.75 V rms, +7.1 dBu) before the macromodel clips. A real MCP6022 has up to +/-0.5 mV offset, which at a noise gain of 11 is +/-5.5 mV of output DC; it is removed by the 10 uF coupling (high-pass about 0.27 Hz into 60 kohm).

Conclusion: the DC point sits at mid-supply everywhere with full headroom.

## Q2. Baseband response
Plot: `q2_baseband.png`. 15 offsets 1 kHz to 300 kHz from one multi-tone ngspice run per capacitor, plus the LPTV solver on a fine grid.

| C | gain at low offset | -3 dB, F+d | -3 dB, F-d | gain at 100 kHz / 150 kHz / 300 kHz (rel.) |
|---|---|---|---|---|
| 10 nF | 17.32 V/V (24.8 dB) | 73.9 kHz | 76.3 kHz | -4.5 / -7.0 / -12.3 dB (LPTV) |
| 15 nF | 17.32 V/V | 49.3 kHz | 50.8 kHz | -7.0 / -10.0 / -15.7 dB (ngspice -7.06 / -10.1 / -15.9) |
| 22 nF | 17.31 V/V | 33.6 kHz | 34.6 kHz | -9.8 / -13.1 / -18.9 dB (LPTV) |

Max difference ngspice vs LPTV over the 15 points: 0.22 / 0.23 / 0.23 dB. The roll-off is roughly a single pole at 1/(2 pi * 4 * (Rs+Ron) * C) = 48 kHz for 15 nF (measured 49 kHz; the 10k loading shifts it slightly). The 3 dB point is inversely proportional to C. The baseband gain is not 6 dB lower than the EMF: the caps average the EMF over a quarter period with no resistive loss, so the detector has a conversion voltage gain of about 1.73 before the x10 amp (ideal 2 * 2 * sqrt(2) / pi = 1.80 for the difference of two caps a half period apart).

Conclusion: choose C from the sample rate; 15 nF gives a 49 kHz 3 dB corner.

## Q3. I/Q phase and sign
Plot: `q3_iq_phase.png`. Single ngspice run with F+50 kHz and F-70 kHz tones (lock-in on I and Q).

| tone | baseband | Q/I amplitude | phase of Q relative to I |
|---|---|---|---|
| F+50 kHz (USB) | 50 kHz | 1.00003 | **+90.00 deg** (Q leads) |
| F-70 kHz (LSB) | 70 kHz | 1.00003 | **-90.00 deg** (Q lags) |

With the stated mapping (1B2 = 0, 1B4 = 90, 1B3 = 180, 1B1 = 270; I = 1B2 - 1B3, Q = 1B4 - 1B1) and S1 delayed 90 deg behind S0, USB gives I = cos, Q = -sin, so z = I + jQ rotates as exp(-j w t): the upper sideband appears at **negative** baseband frequency. If I goes to the left channel and Q to the right (the usual convention, positive frequency = upper sideband) the spectrum is mirrored. Either swap I and Q (Q + jI = j * conj(I + jQ) restores it), flip the spectrum in SDR++ ("swap IQ" / "invert"), or swap the two cable ends / swap 1B2<->1B4 and 1B3<->1B1 wiring. The LPTV solver shows the same sign for every offset 1 to 300 kHz; the amplitude imbalance is below 0.003 percent in the nominal circuit.

Conclusion: an I/Q swap is needed in software (or in wiring); this is a one-time sign choice.

## Q4. Image rejection with mismatch
Plot: `q4_irr_mc.png`. LPTV exact solver, N = 300 trials per row, uniform tolerances. Resistors (all 8 in the two difference amps) +/-1%; sampling caps +/-1% or +/-5%; LO phase error = S1 delay error of 0-3 deg; IRR = (F+d wanted at its sideband) / (F-d image leaking into the same sideband), measured at d = 10, 50, 100 kHz. Median / 10th percentile in dB:

| caps | LO phase error | raw 10 kHz | raw 50 kHz | raw 100 kHz | after static correction (fit at 50 kHz, any d) |
|---|---|---|---|---|---|
| +/-1% | 0 deg | 48.5 / 41.7 | 47.9 / 41.0 | 47.8 / 40.5 | 60.7 / 52.2 |
| +/-1% | 1 deg | 47.8 / 41.0 | 43.2 / 38.4 | 42.2 / 36.4 | 45.5 / 42.8 |
| +/-1% | 2 deg | 44.7 / 39.3 | 37.7 / 34.6 | 35.8 / 32.6 | 39.1 / 37.7 |
| +/-1% | 3 deg | 41.7 / 37.8 | 34.6 / 32.2 | 32.7 / 30.1 | 35.7 / 34.8 |
| +/-1% | 0-3 deg uniform | 44.7 / 39.3 | **38.9 / 34.5** | 37.4 / 32.4 | 40.8 / 36.4 |
| +/-5% | 0 deg | 46.4 / 40.7 | 41.4 / 34.4 | 40.4 / 32.5 | 45.8 / 37.9 |
| +/-5% | 0-3 deg uniform | 44.0 / 39.3 | **38.6 / 31.5** | 37.4 / 29.4 | 41.3 / 33.5 |
| +/-1%, Ron +/-10% | 0-3 deg uniform | 45.4 / 39.5 | 39.7 / 34.3 | 38.6 / 32.2 | 42.2 / 36.2 |

What the numbers say:
- With perfect LO phase, 1% caps and resistors give about 48 dB median. The raw image rejection gets worse with offset because cap mismatch becomes a frequency-dependent amplitude and phase error near the cap corner.
- **LO phase error matters most.** 3 deg is about 34.6 dB at 50 kHz. It also unbalances the slot widths (I slots T/4+e, Q slots T/4-e), which makes the I and Q bandwidths different by about 7 percent at 3 deg. That gives a frequency-dependent imbalance (|Q/I| 1.010 at 10 kHz, 0.979 at 50 kHz, 0.96 at 100 kHz).
- **Software-correctable:** a static (frequency-flat) gain and phase imbalance, i.e. the mean of the I/Q error over both sidebands (cap/resistor ratio errors, a constant LO phase offset in the ideal case), and DC offsets. SDR++ IQ correction is a static 2x2 correction, so it gets the fitted rows above: about +13 dB at 0 deg LO error (to 60.7 dB median), but only +1 to +2 dB when the LO error is 1-3 deg.
- **Not correctable by a static fix:** the part that changes with baseband frequency (cap bandwidth mismatch, slot-width asymmetry from LO phase error) and anything that depends on signal level or the RF frequency (Ron nonlinearity, Si5351 phase/duty error that changes per band). This sets a floor of roughly 35-45 dB at 1-3 deg of LO error.
- My "correction" fit is the sideband average at 50 kHz, which is what a blind (image-minimizing) adaptive balancer converges to; the SDR++ algorithm itself was not simulated.

Conclusion: expect 35-45 dB raw image rejection, about 40 dB after SW correction, unless the LO phase is held under 1 deg.

## Q5. Levels and gain
Plot: `q5_levels.png`. Gain at 10 kHz offset (per channel, x10 amp included): 16.93 V/V per V of source EMF peak; EMF peak = sqrt(8 * 50 * P).

| available power at detector | EMF pk | out pk | out rms | dBV | dBu | note |
|---|---|---|---|---|---|---|
| -94 dBm | 12.6 uV | 0.214 mV | 0.151 mV | -76.4 | -74.2 | S9 at the antenna |
| -73 dBm | 141.6 uV | 2.40 mV | 1.70 mV | -55.4 | -53.2 | S9 at the detector (if the coupler loss is already included) |
| -54 dBm | 1.26 mV | 21.4 mV | 15.1 mV | -36.4 | -34.2 | S9+40 at the antenna |
| -33 dBm | 14.2 mV | 240 mV | 170 mV | -15.4 | -13.2 | S9+40 at the detector |

Compression sweep (ngspice, -90 to +3 dBm, tone at F+10 kHz, 13 runs): the response is linear to better than 0.001 dB up to -15 dBm. The op amp reaches the rail at **-12.8 dBm** (extrapolated), and the 1 dB compression point is **-10.8 dBm at the detector (+10.2 dBm at the antenna with 21 dB coupler loss)**. At -12 dBm the third harmonic of the baseband tone is already -32 dBc (clipping), at -15 dBm it is below the -94 dBc simulation floor. Node 1A is only 0.28 Vpp at the onset of clipping, 0.20 Vpp at -15 dBm, so the switch (an ideal one here) is nowhere near its signal limits; the real switch nonlinearity is not modeled. Second harmonic stays at about -90 dBc, which is the numerical floor, not a result.

The Scarlett line input clips at +10 to +22 dBu = 2.45 to 9.75 V rms (3.5 to 13.8 V pk), but the circuit cannot exceed +/-2.475 V pk (+7.1 dBu), so the op amps clip first at any Scarlett gain setting where the input is still at +10 dBu or more. If the Scarlett gain knob is raised so its clip point drops below +7 dBu, the Scarlett clips first.

Recommended gain: **x10 (100k/10k)**. S9+40 only uses about 0.6 percent of the swing, the headroom to the rails is S9+81 dB at the coupler input, and the dynamic range of the Scarlett (used with some analog gain) is sufficient.

### Q5b. Noise (analytic estimate only, not simulated)
Op-amp en 8.7 nV/rtHz and resistor thermal noise at the output, referred to the detector input against the 50 ohm source noise (odd-harmonic folding factor pi^2/8, I and Q combined). Ron and kT/C noise are ignored, so the true number is probably 1 to 3 dB worse.

| R in / Rf, Rg | out noise per channel | NF (detector + amp) | NF at the antenna incl. 21 dB coupler | gain at 50 kHz offset |
|---|---|---|---|---|
| 10k / 100k | 211 nV/rtHz | 22.9 dB | 43.9 dB | 12.2 V/V |
| 4.7k / 47k | 160 nV/rtHz | 20.5 dB | 41.5 dB | n/a |
| 2.2k / 22k | 130 nV/rtHz | 18.7 dB | 39.7 dB | 11.7 V/V |
| 1k / 10k | 113 nV/rtHz | 17.5 dB | 38.5 dB | 11.1 V/V |

For the 10k/100k design the output noise is 65 uV rms in 96 kHz (-83.7 dBV) and the 0 dB SNR level in 2.4 kHz is about -96 dBm at the antenna, so S9 (-73 dBm) has about 23 dB SNR. For the Scarlett, if its ADC noise is near -100 dBFS with +22 dBu full scale (an assumption, please check the data sheet), the amp noise and the ADC noise are comparable at minimum gain, so add Scarlett gain or use the lower-resistor variant.

Conclusion: x10 is right; the sensitivity is limited by the amp resistors and the 21 dB tap, not by the mixer.

## Q6. Input impedance seen from the 50 ohm source
Plot: `q6_zin.png`. Impedance looking into the node after the source resistor (before C1; C1 is 0.2 ohm at 7 MHz), fundamental at the RF tone frequency; ngspice lock-in vs LPTV.

| f | Zin ngspice | Zin LPTV | S11 (50 ohm) ngspice | VSWR (LPTV) |
|---|---|---|---|---|
| 7.05 MHz (F-50k) | 15.2 + j40.9 | 14.8 + j40.7 | -3.1 dB | 5.7 |
| 7.10 MHz (F) | 206 - j21 | 198 - j16 | -4.3 dB | 4.0 |
| 7.15 MHz (F+50k) | 12.8 - j41.4 | 13.4 - j41.1 | -2.6 dB | 6.4 |

Within +/-100 kHz of the LO |S11| varies between -2.2 and -4.5 dB. The detector looks like a narrow high-impedance resonance (about 200 ohm, loaded by the 10k and 110k resistors) with reactive skirts that flip sign between the upper and lower sideband. A coupled-port termination this poor degrades the directivity of the tandem-match coupler by roughly the same amount, so a pad is recommended: 3 dB pad gives 8.2 dB worst return loss, **6 dB gives 14.2 dB**, 10 dB gives 22.2 dB (each costs the same in noise figure).

Conclusion: the detector is a bad 50 ohm termination (S11 about -3 dB); use a 6 dB pad if the coupler's directivity matters.

## Q7. Harmonic responses and input filter
Plot: `q7_harmonics.png`. Multi-tone ngspice at LO = 7.1 MHz with tones at F+d, 3F+25k, 5F+35k, 7F+45k (distinct baseband bins), each relative to the in-band F+d gain at the same baseband offset d.

| tone | ideal 1/n | LPTV unfiltered | ngspice unfiltered | ngspice with 5-pole 9 MHz LPF | filter improvement |
|---|---|---|---|---|---|
| 3F | -9.5 dB | -9.4 dB | -9.4 dB | **-51.4 dB** | 42 dB |
| 5F | -14.0 dB | -14.0 dB | -14.1 dB | -81.4 dB (near the floor) | 67 dB |
| 7F | -16.9 dB | -16.8 dB | -16.7 dB | -74.8 dB (near the floor) | 58 dB |

LPTV, unfiltered, for 9F / 11F / 13F / 15F: -19.1 / -20.7 / -22.3 / -23.4 dB. Even harmonics (2F, 4F, 6F) are below -120 dB in the nominal circuit because the differential I and Q cancel them; mismatch (Q4) leaks some, which was not quantified separately.

Filter: 5-pole Butterworth, 50 ohm, 220 pF - 1.5 uH - 680 pF - 1.5 uH - 220 pF, between the 50 ohm source and C1. Ideal LC attenuation: 0.4 dB at 7.1 MHz, 37.4 dB at 3F, 59.6 dB at 5F. In the circuit the detector (not 50 ohm) loads the filter, so the in-band gain changes by -1.0 dB at 10 kHz offset to +1.5 dB at 70 kHz (ngspice), within the +/-1.5 dB range; the 3F attenuation actually seen is 42 dB.

Band-switched plan for an LO of 7-54 MHz (5-pole Butterworth, 50 ohm, fc = 1.25 x band top, ideal values; build with E12/E24 parts and check with the real detector load):

| band | LO range, MHz | fc, MHz | C1 = C5, pF | C3, pF | L2 = L4, uH | loss at band top | 3F attenuation at band bottom | 5F attenuation |
|---|---|---|---|---|---|---|---|---|
| 40 m | 7.0-7.3 | 9.1 | 216 | 698 | 1.41 | 0.5 dB | 36 dB | 58 dB |
| 30/20 m | 10.1-14.35 | 17.9 | 110 | 355 | 0.72 | 0.5 dB | **23 dB** | 45 dB |
| 17/15 m | 18.07-21.45 | 26.8 | 73 | 237 | 0.48 | 0.5 dB | 31 dB | 53 dB |
| 12/10 m | 24.89-29.7 | 37.1 | 53 | 172 | 0.35 | 0.5 dB | 30 dB | 53 dB |
| 6 m | 50-54 | 67.5 | 29 | 94 | 0.19 | 0.5 dB | 35 dB | 57 dB |

The 30/20 m band is the weakest (23 dB at 3F plus the detector's own 9.5 dB); split it into 30 m and 20 m, or use a 5-pole Chebyshev or a 7th-order filter there. The third harmonic of the 10 m band (84-89 MHz) falls into FM broadcast and that of 6 m (150-162 MHz) into VHF services, so those filters matter most. At 50 MHz and above, the real LC parasitics (inductor self-resonance, capacitor ESL) will limit the stopband well before these ideal numbers; they are not in the model.

Conclusion: the unfiltered detector accepts 3F at only -9.4 dB; a 5-pole input filter takes it to about -51 dB and a band-switched set covers 7-54 MHz.

## Q8. What simulation cannot show
1. **Noise floor.** Only an analytic estimate is given (Q5b); ngspice transient noise of the switching mixer, kT/C aliasing noise, real op-amp 1/f and input current noise, and the Scarlett's own noise floor are not simulated.
2. **Si5351 phase noise and jitter**, i.e. reciprocal mixing (strong nearby signals mixing LO noise into the display), spurs, and the LO phase accuracy. From my recollection (check the data sheet) the quadrature phase offset resolution is a quarter of the VCO period, which is fine at 7 MHz (about +/-0.4 deg) but coarse at 54 MHz (about +/-2.7 deg), in the range where Q4 shows IRR drops to about 34 dB.
3. **CBT3253 non-idealities:** Ron versus signal voltage (distortion), Ron matching between the four paths beyond the +/-10% tested, charge injection and clock feedthrough, true break-before-make timing, Vcc dependence, leakage between B channels, and input capacitance versus bias.
4. **Layout and breadboard parasitics:** stray capacitance and lead inductance (a breadboard adds 2-5 pF per node and 20-50 nH per lead), ground return and crosstalk between the I and Q channels, LO radiation into the input and the coupler, and the supply decoupling of the Vref node and the op-amp rails.
5. **Real op-amp behavior:** the actual MCP6022 model (offset, output current limit, phase margin driving the 10 uF and cable load, overload recovery), which could not be downloaded.
6. **Scarlett input stage:** the real input impedance (modeled as 60 kohm), its high-pass and anti-alias filters, and the real clip level.
7. **Transmit and large-signal events:** the detector at TX power (no limiter was simulated) and ESD.
8. **The coupler itself:** its frequency response, directivity (which the poor Zin degrades), and its impedance at the tap.

## Files
- `qsdlib.py` - netlist generator, ngspice runner, lock-in, LPTV solver.
- `run_spice.py` - all ngspice jobs (`python3 run_spice.py`, about 10-15 minutes on 2 cores; cached in `_work/spice.json`).
- `analyze.py` - LPTV sweeps, Monte Carlo, plots, `key_numbers.json` (about 10 s).
- `netlists/` - representative generated ngspice decks (DC, C=15 nF sweep, sideband, Zin, level, harmonics with and without filter).
- `spice_results.json`, `key_numbers.json` - results.
- `q2_baseband.png`, `q3_iq_phase.png`, `q4_irr_mc.png`, `q5_levels.png`, `q6_zin.png`, `q7_harmonics.png`.

## Review notes (coordinator, 2026-11-19)

- **TX protection is already in the design.** The Lite receiver sits behind
  the same PE42540 SDR switch as the external SDR port (≈106 dB TX isolation
  measured on rev 0.6, `docs/bringup-rev06.md`), plus the antiparallel
  Schottky limiter. The +29 dBm figure applies only with no switch. Unpowered
  board: the receiver is unpowered too; the measured leak was ≈−14 dBm at
  100 W, below the −12.8 dBm rail limit.
- **Si5351 quadrature.** In integer mode the phase offset register counts
  quarter VCO periods, so setting it equal to an even output divider gives
  exactly 90°; the residual error comes from output skew, edge mismatch and
  CLK0/CLK1 trace length (≈50 ps per cm, ≈1° at 54 MHz). Keep the two LO
  traces short and matched. The "±2.7° at 54 MHz resolution" note in the
  hand-back was unverified and is not used.
- **Bandwidth.** −3 dB at 49 kHz with 15 nF fits a 96 kHz ADC. For a 192 kHz
  ADC use ≈6.8–10 nF (10 nF gives 74 kHz).
- **Inputs not read by the simulation agent:** `docs/lite-qsd-breadboard.md`
  (the clone failed); the circuit came from the task brief and matches it.
