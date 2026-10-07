/*
 * Rig IQ v1 control logic — hardware independent, unit-testable on a host.
 *
 * Safety note: this logic only decides when the SDR may be CONNECTED.
 * Isolation on TX is enforced in hardware (comparator + BAT54C override);
 * firmware can delay reconnection, never defeat isolation.
 */
#ifndef RIGIQ_LOGIC_H
#define RIGIQ_LOGIC_H

#include <stdbool.h>
#include <stdint.h>

/* Tick rate of the free-running timer (RTC clocked from the 1.024 kHz ULP). */
#define RIGIQ_TICK_HZ 1024u

#define RIGIQ_HANG_LONG_MS 200u /* SSB / digital */
#define RIGIQ_HANG_SHORT_MS 30u /* CW / QSK, CW_HANG jumper closed */

#define RIGIQ_MS_TO_TICKS(ms) ((uint16_t)(((uint32_t)(ms) * RIGIQ_TICK_HZ + 999u) / 1000u))

typedef enum {
    RIGIQ_SEL_NONE = 0,  /* V1 = V2 = 0: RF1 (50 ohm load), SDR isolated */
    RIGIQ_SEL_TAP = 1,   /* CTL1 high (PE42540 V2): RF3, coupler tap -> SDR */
    RIGIQ_SEL_RXANT = 2, /* CTL2 high (PE42540 V1): RF2, RX antenna -> SDR */
} rigiq_sel_t;

typedef struct {
    rigiq_sel_t input;   /* input to connect when not transmitting */
    uint16_t hang_ticks; /* quiet time required after TX before reconnect */
} rigiq_cfg_t;

typedef struct {
    rigiq_cfg_t cfg;
    uint16_t last_tx; /* tick of the last observed TX activity */
    bool settled;     /* hang time has fully elapsed since last_tx */
} rigiq_state_t;

/* Build the configuration from the two solder jumpers (true = closed). */
rigiq_cfg_t rigiq_make_cfg(bool cw_hang, bool rx_ant);

/* Start in the "TX just ended" state: the SDR is connected only after
 * one full hang time of quiet following power-up or a watchdog reset. */
void rigiq_init(rigiq_state_t *s, rigiq_cfg_t cfg, uint16_t now);

/* One control step. tx = comparator reports RF power (CMP_N low). */
rigiq_sel_t rigiq_step(rigiq_state_t *s, bool tx, uint16_t now);

#endif /* RIGIQ_LOGIC_H */
