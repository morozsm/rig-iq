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
(unit-tested on the host). A USB CDC serial port (`src/usb_cdc.{c,h}`,
`src/usb_config.h`) carries the host protocol parsed by `src/rigiq_cmd.{c,h}`
(also unit-tested on the host). Runtime support (startup, vector table, register
headers, USB FS device library `extralibs/fsusb.c`) comes from
[ch32fun](https://github.com/cnlohr/ch32fun).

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
- PA4 (DET_DIV, forward-power detector after a divider) is an analog input read
  on ADC channel 4 (channels 3, 7, 11 and 15 are broken on some X035 lots and are
  not used): one software-triggered conversion every 2 ticks (512 Hz), collected
  on a later loop pass (never waited for), averaged over the last 16 samples.
  The raw 0..4095 average is reported as `fwd=`. No calibration yet.
- USB: PC16/PC17 (D-/D+) are configured only by the ch32fun USB library, exactly
  as the ROM bootloader does it (PC16 floating input, PC17 input with pull-up,
  internal D+ pull-up). PC18/PC19 (SWDIO/SWCLK) and PC10/PC11 (bonded to
  PC17/PC16 inside the TSSOP-20, never give them pull-ups or outputs) are never
  configured. All other pins stay at their reset default.
- Software TX: the host can assert TX itself (`TX 1`); it is OR-ed with the
  hardware flag in front of `rigiq_step()`, so it can only isolate the SDR.

### USB serial port and protocol

The board enumerates as a USB CDC ACM device (VID:PID `1209:0001`, the pid.codes
test pair, development only; product string `rig-iq`, serial number = the 96-bit
chip UID as 24 hex digits). On macOS it shows up as `/dev/tty.usbmodem*`, on Linux
as `/dev/ttyACM*`. Baud rate, parity etc. are ignored (it is not a real UART).

```sh
screen /dev/tty.usbmodem* 115200      # leave with Ctrl-A K
```

The protocol is line based ASCII, `\n` terminated, commands and arguments are
case-insensitive. The device also accepts `\r` (what a terminal sends for Enter)
and `\r\n`; blank lines are ignored. Lines longer than 47 characters are
discarded and answered with `ERR long`. Everything the device sends ends in a
plain `\n`, so `screen` shows it as a staircase; use `picocom --imap lfcrlf
/dev/tty.usbmodem*` if that bothers you.

| Host sends   | Device answers | Meaning |
|--------------|----------------|---------|
| `VER`        | `OK rig-iq fw <version> <build date>` | firmware identification |
| `GET`        | one status line | read the state now |
| `TX 1`       | `OK TX 1` | software TX on (see expiry below) |
| `TX 0`       | `OK TX 0` | software TX off |
| `HANG <ms>`  | `OK HANG <ms>` | hang time after TX, 10..2000 ms, RAM only (lost at reset) |
| `HANG`       | `OK HANG <ms>` | report the current hang time |
| anything else | `ERR unknown` | also `ERR arg` (missing/extra/malformed argument), `ERR range` (HANG outside 10..2000), `ERR long` |

The default hang time comes from the CW jumper (30 ms closed, 200 ms open) and
is restored at every reset.

Status line (sent for `GET`, on every change, and once per second):

```
ST tx=<0|1> swtx=<0|1> sel=<NONE|TAP|RXANT> hang=<ms> fwd=<raw 0..4095>
```

- `tx`: hardware TX, the RF-sense comparator (CMP_N low).
- `swtx`: software TX is currently asserted (and has not expired).
- `sel`: what the control logic selects right now; `NONE` = SDR isolated.
- `hang`: current hang time in ms.
- `fwd`: forward-power detector, raw ADC average (no calibration, no scaling).

A line is sent immediately when `tx`, `swtx`, `sel` or `hang` changes, and at
least once per second otherwise. `fwd` alone never triggers a line. A host that
connects gets a status line at once.

**Software TX and its safety expiry.** RigStation knows the TX state from CAT and
can tell the device with `TX 1` before RF appears. While it is asserted the
firmware treats it exactly like hardware TX: the SDR is isolated, and the normal
hang time applies after it ends. `TX 1` **expires by itself 2 s after the last
`TX 1`**, so a crashed host or an unplugged cable cannot leave the SDR isolated
forever. The host must therefore resend `TX 1` at least every 1 s while
transmitting, and send `TX 0` when done. Software TX can only isolate the SDR,
never connect it: the hardware comparator (CMP_N) always wins.

Example session:

```
VER
OK rig-iq fw 0.2.0 Nov  5 2026
GET
ST tx=0 swtx=0 sel=TAP hang=200 fwd=37
HANG 50
OK HANG 50
ST tx=0 swtx=0 sel=TAP hang=50 fwd=37
TX 1
OK TX 1
ST tx=0 swtx=1 sel=NONE hang=50 fwd=37
```

**No host connected** (e.g. powered from a charger): the control loop behaves
exactly as without USB. All USB work (enumeration, receive) happens in the
USBFS interrupt, and the main-loop USB calls only move bytes between ring buffers
and the endpoint buffer; none of them waits for the host. Status lines and
replies are queued only while a host has configured the device, and are dropped,
never waited for, if the host does not read them. The watchdog is fed from the
main loop only, once per pass, as before.

USB supply voltage: ch32fun's library asks the PVD whether VDD is about 3.3 V or
5 V and sets the D+ pull-up accordingly (as the ROM bootloader does). If the
board does not enumerate, force it with `make fw USB_VDD=3v3` (1.5 k pull-up) or
`make fw USB_VDD=5v` (10 k pull-up).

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

Release BOOT and reset the board afterwards. This firmware has no command to
jump to the bootloader, so re-enter it with BOOT held at power-up for every
re-flash. The bootloader runs before this firmware starts, so the USB serial port
does not interfere with that.

## To do

- USB CDC: verify on hardware (enumeration, protocol, `fwd=` scaling); final VID/PID.
- Power meter: ADC on DET_DIV, per-unit calibration table (diode
  detector is non-linear below ~1 W), average and PEP.

```
make test   # host unit tests of src/rigiq_logic.c
```
