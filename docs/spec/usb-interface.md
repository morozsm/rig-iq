# rig-iq USB interface: device identity and control-port messages

Status: specification draft, 2026-12-08 (plan decision L20). Firmware implements it on the CH32V305 (rev 0.7 and the Lite daughterboard). Audience: RigPlane Pro / Core developers and the firmware author. Everything here extends the existing rev 0.6 protocol (`firmware/README.md`) without breaking it.

## 1. One composite USB device

Every rig-iq is ONE USB 2.0 High Speed device. What it exposes depends on the model:

| Interface | Switch | Lite | Lite-Wide | Used by |
|---|---|---|---|---|
| CDC ACM control port | yes | yes | yes | RigPlane (status, commands, LO) |
| UAC2 audio input, stereo I/Q | — | always, 192 kHz | when mode = `uac` | HDSDR, SDR++, any "sound card I/Q" program |
| Vendor bulk stream (full rate) | — | always, 384 kHz | when mode = `full` | the rig-iq SoapySDR driver → RigPlane |
| SoftRock vendor requests (LO set/get) | — | yes | yes | HDSDR ExtIO_Si570, usbsoftrock, SDR Console |

## 2. Stable identity

| Field | Value | Notes |
|---|---|---|
| VID:PID | `1209:xxxx` from pid.codes (free for open hardware) — **to be requested**; development builds use the test pair `1209:0001` | one PID for the whole rig-iq family; the model is in the product string and in `CAPS` |
| iManufacturer | `MSMSoft` | |
| iProduct | `rig-iq Switch` / `rig-iq Lite` / `rig-iq Lite-Wide` | the model is decided at runtime (daughterboard detect + ADC fitted) |
| iSerialNumber | 24 hex digits = the CH32 96-bit unique ID, e.g. `3A1F00C2915B4D27E8806611` | never changes for a unit; the key that ties all interfaces of one unit together |
| CDC interface string | `rig-iq control` | |
| UAC2 interface / terminal string | `rig-iq Lite I/Q` (Lite-Wide: `rig-iq Lite-Wide I/Q`) | the name the OS shows for the sound card |
| Vendor bulk interface string | `rig-iq stream` | |

How the parts look on each OS (all share the same serial number):

| OS | Control port | Sound card | Full stream |
|---|---|---|---|
| Linux | `/dev/serial/by-id/usb-MSMSoft_rig-iq_Lite_<serial>-if00` | ALSA card id `rigiqLite`, name `rig-iq Lite I/Q` | libusb, VID:PID + serial |
| macOS | `/dev/cu.usbmodem<…>`; match by IORegistry `USB Serial Number` | CoreAudio device `rig-iq Lite I/Q` (its UID contains the serial/location) | libusb / IOUSBHost, VID:PID + serial |
| Windows | `COMx`; match by `USB\VID_1209&PID_xxxx\<serial>` | audio endpoint "rig-iq Lite I/Q" (Windows may prefix "Line" / "Microphone") | WinUSB (MS OS 2.0 descriptors, no driver install) |

**Rule for host software:** group interfaces by `(VID, PID, serial)`. One unit = one source in the UI. Match the sound card by the interface/terminal name `rig-iq … I/Q` plus the serial where the OS exposes it (Linux, Windows); on macOS use the CoreAudio UID/location to pair it with the USB device. Never key on the COM port number, `/dev/tty*` index or ALSA card number — they change between boots.

## 3. Control port messages (CDC)

Line-based ASCII as in rev 0.6: `\n` terminated, case-insensitive commands, `key=value` fields separated by single spaces, frequencies in **integer Hz**, rates in samples/s. Maximum line length rises from 47 to **120** characters. Unknown keys must be ignored by the host (forward compatibility); the device ignores unknown keys in commands it does know.

### 3.1 Commands (host → device), additions to rev 0.6

| Host sends | Device answers | Meaning |
|---|---|---|
| `CAPS` | `OK CAPS model=<switch\|lite\|wide> fw=<ver> serial=<24hex> lo_min=<Hz> lo_max=<Hz> rate_full=<sps> rate_uac=<sps> modes=<both\|full,uac>` | what this unit can do; read once after opening the port |
| `LO <Hz>` | `OK LO <Hz>` (the frequency actually set, after synthesizer rounding) | set the receiver centre (LO) frequency |
| `LO` | `OK LO <Hz>` | query |
| `MODE <full\|uac>` | `OK MODE <mode>` | Lite-Wide only: which stream is active. Lite answers `OK MODE both` to any MODE command |
| `MODE` | `OK MODE <both\|full\|uac>` | query |
| `HELLO <client-name>` | `OK HELLO` | optional: tag this port's commands with a client name (≤ 16 chars, no spaces), reported as `src=cdc:<name>`, e.g. `HELLO rigplane` |
| `STREAM` | `OK STREAM uac=<on\|off> full=<on\|off> rate_uac=<sps> rate_full=<sps>` | which streams a host currently has open |

Errors as in rev 0.6: `ERR unknown`, `ERR arg`, `ERR range` (e.g. LO outside `lo_min..lo_max`), `ERR long`, plus `ERR mode` (MODE not allowed on this model) and `ERR busy` (mode switch refused while the other stream is open — see 3.4).

### 3.2 Events (device → host), sent on change

```
EV lo=<Hz> src=<source> seq=<n>
EV mode=<both|full|uac> src=<source> seq=<n>
EV stream=<uac|full> state=<on|off> rate=<sps> seq=<n>
```

- `src` = who caused the change: `cdc:<name>` (this control port, name from `HELLO`, or `cdc` if none), `softrock` (SoftRock vendor request, e.g. HDSDR), `fw` (firmware default at power-up or a reset), `host` (a host-side SoapySDR call that went through the bulk interface's control requests, if that path is used).
- `seq` increments by 1 on every EV line; a host that sees a gap knows it missed events and should re-query (`LO`, `MODE`, `STREAM`).
- An `EV` line is also sent to the control port when the change came from that same port, so the host has one code path for "frequency changed".

### 3.3 Status line, extended

The rev 0.6 status line keeps all its fields and gains new ones at the end:

```
ST tx=<0|1> swtx=<0|1> sel=<NONE|TAP|RXANT> hang=<ms> fwd=<raw> lo=<Hz> lsrc=<source> mode=<both|full|uac>
```

Sent for `GET`, on every change of `tx/swtx/sel/hang`, and once per second; `lo`, `lsrc` and `mode` changes are reported by `EV` lines, not by extra ST lines.

### 3.4 Rules

- **One LO, last writer wins.** `LO` from the control port and SoftRock requests both set the same synthesizer. Every change produces `EV lo=… src=…`. RigPlane shows "LO controlled by `<src>`" when `src` is not itself and may take control back by sending `LO <Hz>`.
- **Mode switching (Lite-Wide).** `MODE full` while the UAC2 stream is open (or `MODE uac` while the bulk stream is open) → `ERR busy`, unless the host sends `MODE <m> force`, which stops the other stream (the OS sees the audio stream drop out). RigPlane should ask the user before forcing.
- **Safety unchanged.** None of these commands can connect the SDR during transmit; the hardware TX path always wins (rev 0.6 rules for `TX` stay).
- **Persistence.** LO, MODE and HELLO are RAM only; after reset the device sends `EV lo=<default> src=fw` and `EV mode=<default> src=fw` once a host opens the port.

## 4. Example session (Lite)

```
CAPS
OK CAPS model=lite fw=0.7.0 serial=3A1F00C2915B4D27E8806611 lo_min=1800000 lo_max=54000000 rate_full=384000 rate_uac=192000 modes=both
HELLO rigplane
OK HELLO
LO 14074000
OK LO 14074000
EV lo=14074000 src=cdc:rigplane seq=17
EV stream=full state=on rate=384000 seq=18
EV lo=7074000 src=softrock seq=19          <- HDSDR retuned the LO
LO 14074000                                 <- RigPlane takes it back
OK LO 14074000
EV lo=14074000 src=cdc:rigplane seq=20
```

## 5. Open items

- Request the pid.codes PID (needs the public repo link and the CERN-OHL-S license).
- SoftRock compatibility details (which vendor requests, the VID/PID HDSDR's ExtIO expects — it may require the classic `16C0:05DC` pair, which conflicts with one-PID-for-all; decide after testing).
- The bulk stream framing (sample format, timestamps, LO/sequence tags per buffer) is specified separately with the SoapySDR driver.
