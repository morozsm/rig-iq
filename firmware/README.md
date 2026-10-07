# Rig IQ firmware (CH32X035)

Target: WCH CH32X035F7P6 (schematic rev 0.6). The ATtiny202 prototype
firmware was retired when the board moved to a USB-capable MCU; the
hardware-independent control logic (`src/rigiq_logic.c`) is kept and
host-tested.

## Safety model

The MCU does **timing and convenience only**. Isolation on TX is done in
hardware: the comparator output (CMP_N, low on TX) pulls both PE42540
control lines low through a BAT54C, overriding the MCU's 100 kΩ drive.
V1 = V2 = 0 selects RF1, which is terminated in 50 Ω: the SDR is isolated.
A blank, crashed, resetting or USB-bootloader MCU leaves its pins high-Z
and the 100 kΩ pull-downs keep the switch isolated.

## Pin map (U30, TSSOP-20)

| Pin | Port | Net | Use |
|---|---|---|---|
| 6 | PA0 | CMP_N | Comparator output, low = TX (input) |
| 7 | PA1 | MCU_CTL1 | → 100k → PE42540 V2 → RF3 (coupler tap) |
| 8 | PA2 | MCU_CTL2 | → 100k → PE42540 V1 → RF2 (RX antenna) |
| 9 | PA3 | — | Not used (ADC channel 3 is broken on some lots, see errata) |
| 10 | PA4/A4 | DET_DIV | FWD detector after divider → ADC ch4 (power meter) |
| 11 | PA5 | CFG_CW | JP1 to GND = 30 ms hang (internal pull-up) |
| 5 | PC1 | CFG_RX | JP2 to GND = RX antenna input (internal pull-up) |
| 17/18 | PC16/PC17 | USB D−/D+ | USB FS device; PC17 high at power-up (SW1 BOOT) = USB ISP |
| 19/20 | PC18/PC19 | SWDIO/SWCLK | J7, WCH-LinkE (recovery/debug) |

Never reconfigure PC16–PC19 as outputs: it disables USB ISP and SWD.
PC10/PC11 are bonded to PC17/PC16 inside the TSSOP-20 package: leave them
as floating inputs, never enable pull-ups or outputs on them.

ADC errata: channels 3, 7, 11 and 15 do not work on some CH32X035 lots, so
the power meter uses PA4 (ch4). PA6 (ch6) is the spare ADC input for a
future reflected-power detector (SWR).

USB ISP entry is "PC17 (D+) high at power-up". Some chargers (Apple,
some "smart" chargers) bias D+ and can start the MCU in the bootloader.
That is safe: the MCU pins stay high-Z, the pull-downs keep the switch
isolated and the TX detector still works; only the hang timer and USB
status are missing until the next power cycle on a normal port.

## To do

- CH32X035 HAL: GPIO, SysTick tick, IWDG watchdog, internal pull-ups.
- USB CDC: status (TX, selected input), configuration, power readings.
- Power meter: ADC on DET_DIV, per-unit calibration table (diode
  detector is non-linear below ~1 W), average and PEP.
- Toolchain: GCC RISC-V + WCH EVT/ch32fun; flashing via wchisp (USB ISP)
  or WCH-LinkE (SWD).

```
make test   # host unit tests of src/rigiq_logic.c
```
