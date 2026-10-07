# Rig IQ v1 firmware (ATtiny202)

The MCU does **timing and convenience only**. Isolation on TX is done in
hardware: the comparator output (CMP_N, low on TX) pulls both F2912
control lines low through a BAT54C, overriding the MCU's 22 kΩ drive.
A blank, crashed or resetting MCU leaves its pins high-Z and the 100 kΩ
pull-downs keep the switch isolated.

## What it does

- Reconnects the SDR only after CMP_N has been inactive for the hang
  time (200 ms, or 30 ms with the CW_HANG jumper).
  The hang counts from the end of TX.
- After power-up or a watchdog reset it waits one hang time before
  connecting.
- Selects the input once at boot from the CFG jumper ladder:
  RX_ANT jumper → RX antenna (F2912 RF2), otherwise coupler tap (RF1).
- Never drives CTL1 and CTL2 high together (break before make).
- Watchdog 16 ms (locked on by fuse), brown-out reset at 2.6 V.

## Build, test, flash

```
make test                      # host unit tests of src/rigiq_logic.c
make                           # avr-gcc >= 12, or: make DFP=<ATtiny_DFP dir>
make flash PORT=/dev/tty.usbserial-XXXX
make fuses PORT=/dev/tty.usbserial-XXXX
```

UPDI programming: any USB-serial adapter + 4.7 kΩ resistor (pymcuprog
"serialupdi"), connected to J7 (1 = 3V3, 2 = UPDI, 3 = GND).

Status (2026-10-06): builds to 332 bytes with avr-gcc 7.3 + Microchip
ATtiny DFP 3.1.260; host tests pass; not yet run on hardware.
