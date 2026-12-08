# rig-iq: a panadapter adapter for transceivers without USB panorama

Sergey Morozik, KN4KYD · December 2026 · early draft for discussion

rig-iq is a small box in the coax between a transceiver and its antenna that gives a live panorama and waterfall to radios that cannot stream a panorama over USB. The radio is not modified: no internal IF taps and no PTT cable.

## Why it is needed

Many good transceivers have no panorama over USB, or none at all: older and budget HF rigs, many VHF/UHF radios, some portables. The usual answer is an SDR next to the radio. But connecting an SDR to the same antenna is risky: during transmit the SDR input sees real power, and a few hundred milliwatts destroy its front end.

rig-iq solves this as follows:

- a directional coupler samples a small part of the signal in the antenna line and sends it to the SDR;
- it detects transmit from the RF itself, with no PTT wire, and disconnects the SDR within microseconds;
- it keeps the SDR safe even when rig-iq itself is unpowered;
- the higher models contain their own receiver, so no external SDR is needed.

We develop it for our remote-operation project RigPlane / RigStation, but it also works on its own with any SDR and common SDR software.

## How it works

![rig-iq block diagram: signal path and protection](rig-iq-block-diagram-en.png)

The antenna signal passes from the transceiver to the antenna with almost no loss (tenths of a dB). The coupler takes a weak copy of it and feeds it through the switch and an LNA to the SDR or to the built-in receiver.

- **Receive.** The SDR sees what the radio sees: a panorama on the same antenna.
- **Transmit.** The detector senses power and puts the switch into its safe position within microseconds. This is done in hardware: protection works even if the microcontroller hangs or has no firmware. After transmit the SDR returns with a delay, so it does not toggle during SSB and CW pauses.
- **Unpowered.** A normally-closed relay and a limiter keep the SDR jack shorted while rig-iq has no power.
- **Separate RX antenna.** Another antenna can be connected to RX ANT and received directly, bypassing the coupler.

## Product line: one main board and a swappable receiver

Every model is built from one main board plus an optional receiver daughterboard that plugs in on top. That makes upgrades simple: buy the Switch, add the Lite board later, then Lite-Wide, without replacing the unit.

| Model | Inside | Panorama | For whom |
| --- | --- | --- | --- |
| Switch | switch, couplers, protection | on your own SDR (RSPdx, Airspy, etc.) | owners of a good SDR |
| Lite | Switch + built-in receiver | ±100 kHz around the operating frequency, HF and 6 m | panorama out of the box |
| Lite-Wide | Switch + receiver with a fast ADC | ±500 kHz, like the IC-7300 built-in scope | those who want a wide span |

The main board comes in four assembly variants for different radios:

| Variant | Jacks | Example radios |
| --- | --- | --- |
| HF | antenna + radio, HF and 6 m | most HF transceivers |
| VHF/UHF | antenna + radio, 2 m and 70 cm | VHF/UHF rigs |
| Dual band, 4 jacks | separate pairs for HF and VHF/UHF | FTX-1, FT-991 |
| Dual band, 1 jack | one line through both couplers | IC-705 |

In every variant the SDR connects to one output and sees HF and VHF/UHF at the same time: a diplexer combines the taps of both couplers. All RF jacks are SMA.

## Main board: couplers, detectors and protection

The main board has two couplers on opposite edges, a common digital core in the middle, and an RF switch with several layers of protection.

**HF coupler (1.8–54 MHz).** A classic tandem match on two FT50-43 ferrite cores. Proven on the rev 0.6 prototype:

- coupling about −21 dB, flat across the band;
- directivity about 32 dB;
- through-line loss 0.10–0.16 dB.

**VHF/UHF coupler (2 m and 70 cm).** A ferrite tandem match no longer works at 144 and 430 MHz, so this one is a pair of coupled microstrip lines on the board itself, with no parts. Tiny capacitors of about 0.2 pF at the ends of the parallel run improve directivity. From the 2D model and a 3D openEMS simulation:

- coupling −30 dB at 144 MHz and about −21 dB at 430 MHz;
- loss about 0.15 dB at 450 MHz;
- directivity about 25 dB typical, 20 dB worst case.

**TX detectors.** Each band has its own RF Schottky detector and its own comparator. The threshold is about 0.5 W. The microcontroller reads both detector levels, so it knows which band is transmitting and can show power.

**SDR protection, three layers:**

1. **Hardware lockout on transmit.** The comparators drive the switch into its safe position through logic, bypassing the microcontroller. Release delay 12–20 ms. The lockout works even with a blank microcontroller.
2. **Protection when unpowered.** A normally-closed relay shorts the SDR jack while rig-iq has no power.
3. **Limiters.** Antiparallel RF diodes at the switch input and at the SDR jack. Simulated: +29 dBm in gives +10 to +13 dBm out, with about 0.05 dB of loss at 450 MHz.

The SDR and RX ANT jacks have DC blocking capacitors, so an SDR's antenna bias-T voltage never reaches the switch.

**Digital core.** A WCH CH32V305 microcontroller with USB High Speed. It drives the switch and the LNA, reads the receiver ADC and talks to the computer over USB. Power comes from USB-C. Line power: up to 100 W on HF, 6 m and 2 m, up to 75 W on 70 cm.

## Built-in Lite receiver

The Lite receiver is a classic Tayloe quadrature mixer (a SoftRock-style design) with a modern ADC and I/Q over USB. It covers HF and 6 m; the VHF/UHF panorama goes to an external SDR.

1. **Input filters.** Six switched 7th-order LC low-pass filters built from SMD parts. A Tayloe mixer also responds at the 3rd and 5th harmonics of the LO, and the filters keep strong broadcast signals higher up from appearing on the panorama.
2. **Mixer.** A 4:1 analog switch with sampling capacitors and fast op-amp difference amplifiers.
3. **Local oscillator.** An Si5351 synthesizer at four times the frequency plus a divide-by-4 Johnson counter: the I/Q phase is set by logic and the whole of HF is covered from 160 m. On 6 m the Si5351 direct quadrature mode is used if the synthesizer cannot reach 216 MHz.
4. **ADC.** Lite uses the AKM AK5552 audio ADC at 384 kHz: about ±107 kHz of clean span without alias images. Lite-Wide uses the 16-bit ADI AD7380 SAR ADC at 1.92 MS/s with a 6th-order filter: ±500 kHz. Both share one board; only the fitted parts differ.
5. **Calibration.** A spare Si5351 output provides a weak calibration tone. With it the unit aligns I/Q phase and amplitude and refines the frequency by itself.

Hardware image rejection is expected at 35–48 dB; software I/Q correction raises it to 60–70 dB. With a separate antenna on RX ANT, Lite also works as a standalone HF receiver.

## Preliminary specifications

The figures are targets and simulation results; only the rows marked "measured, rev 0.6" have been measured on hardware so far.

| Parameter | Value | Source |
| --- | --- | --- |
| Bands | 1.8–54 MHz; 144–148 and 420–450 MHz | design |
| Line power | up to 100 W (HF, 6 m, 2 m), up to 75 W (70 cm) | design |
| Through-line loss, HF | 0.10–0.16 dB | measured, rev 0.6 |
| Coupler directivity, HF | about 32 dB | measured, rev 0.6 |
| Coupling to SDR, HF | about −21 dB | measured, rev 0.6 |
| SDR isolation during transmit | about 106 dB | measured, rev 0.6 |
| Coupling, VHF/UHF | −30 dB (144 MHz), about −21 dB (430 MHz) | 2D and 3D models |
| Directivity, VHF/UHF | about 25 dB typical, 20 dB worst case | 3D model and Monte Carlo |
| TX detector threshold | about 0.5 W | simulation |
| Panorama, Lite / Lite-Wide | ±107 kHz / ±500 kHz | calculation |
| Image rejection, Lite | 35–48 dB, 60–70 dB with correction | simulation |
| Power and data | USB-C (USB 2.0 High Speed) | design |
| Connectors | SMA on every RF port | design |

## Software and RigStation integration

rig-iq works with common SDR software and is integrated more deeply into our RigStation.

- **Switch with your SDR.** The unit is transparent: the SDR connects as usual and runs in its own software. Switching on transmit is automatic; no driver is needed.
- **Lite as a sound card.** In compatibility mode the unit enumerates as USB audio (UAC2) up to 192 kHz, left channel I, right channel Q. It works with HDSDR, SDR++ and other programs that take I/Q from a sound card. For LO control we plan compatibility with the SoftRock protocol.
- **Full span.** The wide stream (384 kHz for Lite, 1.92 MHz for Lite-Wide) uses our own USB High Speed protocol. On the computer a SoapySDR driver reads it, so any SoapySDR program can use it.
- **RigStation.** In our remote-operation server (a Raspberry Pi) the rig-iq panorama appears like the radio's built-in scope. Clicking a signal tunes the transceiver over CAT, and the panorama follows the radio's frequency. I/Q correction and frequency calibration run in RigStation.

The microcontroller firmware updates over USB, without a programmer.

## Development status

The first HF prototype (rev 0.6) is built and works with real SDRs and an IC-7300. The next revision, dual band with a receiver, is in progress.

| Stage | State |
| --- | --- |
| Prototype rev 0.6 (HF, no receiver) | built, measured, panorama with an RSPdx works |
| Simulation of the VHF/UHF coupler, diplexer, detectors, protection | done (2D, 3D openEMS, ngspice) |
| Schematics for rev 0.7 and the Lite receiver | drawn, independently reviewed |
| Main board layout | in progress |
| Tayloe mixer breadboard | parts on hand, build ahead |
| Firmware for the new microcontroller | ahead |

Before ordering boards we check on the bench:

- whether the Si5351 runs at 216 MHz (four times 6 m, above its 200 MHz rating);
- how the HF coupler behaves at 144 and 430 MHz (needed for the 1-jack variant);
- mixer I/Q balance and image rejection on the breadboard;
- the AK5552 ADC link to the microcontroller at 384 kHz;
- the VHF/UHF detector threshold at 0, 25 and 45 °C.

## Open hardware license and questions for fellow hams

rig-iq will be open hardware: schematics and boards under CERN-OHL-S-2.0, firmware under MIT. The full sources (layout, specifications, firmware) will be published at release, once verified on hardware. This document is an early description for discussion.

All criticism is welcome. We would especially like to hear:

1. Which transceiver do you have, and does it have a panorama? Would you buy such a unit, and which model?
2. Is a ±100 kHz panorama enough, or do you need ±500 kHz like the IC-7300?
3. Do 2 m and 70 cm matter to you, or are HF and 6 m enough?
4. Are SMA jacks everywhere acceptable, or does HF need SO-239?
5. Which software do you use for a panorama, and what must work out of the box?
6. Comments on the circuits: SDR protection, the TX detector, the couplers, the receiver.

Contact: Sergey Morozik, KN4KYD.
