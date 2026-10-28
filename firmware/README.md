# Rig IQ firmware (CH32X035)

Target: WCH CH32X035F7P6 (schematic rev 0.6). The hardware-independent
control logic (`src/rigiq_logic.c`) is host-tested; `src/main.c` and
`src/hal.{c,h}` run it on the MCU (bring-up firmware, no USB yet).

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

## Bring-up firmware (CH32X035F7P6)

`src/main.c` + `src/hal.{c,h}` drive the PE42540 RF switch from the RF-sense
comparator, using the hardware-independent logic in `src/rigiq_logic.c`
(unit-tested on the host). Runtime support (startup, vector table, register
headers) comes from [ch32fun](https://github.com/cnlohr/ch32fun).

What it does:

- Runs from the 48 MHz HSI. PA1 and PA2 are driven LOW first thing in `main()`.
- PA0 (CMP_N, floating input, LOW = TX) is polled continuously; the result goes
  through `rigiq_step()` and is written to PA1 (MCU_CTL1, RF3, coupler TAP ->
  SDR) and PA2 (MCU_CTL2, RF2, RX antenna -> SDR). The two outputs are updated in
  one BSHR write and are never both high. NONE = both low (SDR isolated).
- PA5 (CFG_CW) and PC1 (CFG_RX) are inputs with pull-up, read once at startup
  (jumper to GND = closed = true) into `rigiq_make_cfg(cw_hang, rx_ant)`.
- Tick: SysTick at HCLK/1 (48 MHz), auto-reload at 46875 counts, interrupt at
  1024 Hz incrementing a `volatile uint16_t`.
- IWDG, prescaler /32, reload 400: about 320 ms nominal with a 40 kHz LSI. It is
  fed once per main-loop pass. Isolation on TX stays a hardware function; a
  watchdog reset restarts the logic in the "TX just ended" state.
- PC16..PC19 (USB D-/D+, SWDIO/SWCLK) and PC10/PC11 are never configured. No USB
  stack. All other pins stay at their reset default.

### Build

Toolchain: GNU RISC-V bare-metal GCC plus picolibc headers (Ubuntu 24.04:
`apt-get install gcc-riscv64-unknown-elf picolibc-riscv64-unknown-elf`,
GCC 13.2.0). Another prefix works with `make fw PREFIX=riscv-none-elf`; set
`LIBC_INC=` if the libc headers live elsewhere.

```sh
# from the repository root
git clone https://github.com/cnlohr/ch32fun.git third_party/ch32fun
git -C third_party/ch32fun checkout 84799bb3ae73cf7c7e54a7126dbb21b12de6eab2

cd firmware
make test   # host unit tests
make fw     # build/rigiq.elf, build/rigiq.bin, build/rigiq.map
```

Use another ch32fun checkout with `make fw CH32FUN=/path/to/ch32fun`.

### Flash

Install [wchisp](https://github.com/ch32-rs/wchisp). Connect USB, hold the BOOT
button while powering up or pressing reset (the MCU enters the ROM bootloader),
then:

```sh
make flash      # runs: wchisp flash build/rigiq.bin
```

Release BOOT and reset the board afterwards. This firmware has no USB
functions, so re-enter the bootloader with BOOT for every re-flash.

## To do

- USB CDC: status (TX, selected input), configuration, power readings.
- Power meter: ADC on DET_DIV, per-unit calibration table (diode
  detector is non-linear below ~1 W), average and PEP.

```
make test   # host unit tests of src/rigiq_logic.c
```
