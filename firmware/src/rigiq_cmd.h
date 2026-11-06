/*
 * Rig IQ host protocol: line parser, software TX, status reporting.
 *
 * Hardware independent (no register access, no libc beyond stdint/stddef) so
 * it can be unit-tested on a host. The USB transport lives in usb_cdc.c.
 *
 * Protocol (ASCII, '\n' terminated; '\r' is also accepted as a terminator on
 * input; commands and arguments are case-insensitive):
 *
 *   host -> device            device -> host
 *   VER                       OK rig-iq fw <version> <build date>
 *   GET                       ST tx=<0|1> swtx=<0|1> sel=<NONE|TAP|RXANT> hang=<ms> fwd=<0..4095>
 *   TX 1 | TX 0               OK TX 1 | OK TX 0
 *   HANG <ms>                 OK HANG <ms>        (10..2000, RAM only)
 *   HANG                      OK HANG <ms>
 *   anything else             ERR unknown | ERR arg | ERR range | ERR long
 *
 * The device also sends an unsolicited ST line whenever tx, swtx, sel or hang
 * changes, and at least once per second (fwd alone never triggers a line).
 *
 * Software TX ("TX 1") expires by itself RIGIQ_SWTX_TIMEOUT_MS after the last
 * TX 1; the host must refresh it at least every second while transmitting.
 * It is OR-ed with the hardware TX flag in front of rigiq_step(), so it can
 * only isolate the SDR, never connect it.
 */
#ifndef RIGIQ_CMD_H
#define RIGIQ_CMD_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "rigiq_logic.h"

#define RIGIQ_FW_VERSION "0.2.0"
#define RIGIQ_FW_DATE __DATE__

/* Line terminator of everything the device sends. */
#define RIGIQ_EOL "\n"

#define RIGIQ_HANG_MIN_MS 10u
#define RIGIQ_HANG_MAX_MS 2000u
#define RIGIQ_SWTX_TIMEOUT_MS 2000u
#define RIGIQ_STATUS_PERIOD_MS 1000u

/* Longest accepted line is RIGIQ_CMD_LINE_MAX - 1 characters (terminator excluded). */
#define RIGIQ_CMD_LINE_MAX 48u
/* Output buffer size that always suffices for one reply or status line. */
#define RIGIQ_REPLY_MAX 80u

/* ---- Host-controlled runtime state ---- */

typedef struct {
    bool swtx;           /* software TX asserted (may have expired, see below) */
    uint16_t swtx_tick;  /* tick of the last "TX 1" */
    uint16_t hang_ms;    /* runtime hang time, RAM only */
} rigiq_ctl_t;

/* Default hang time for the CW jumper (true = closed): 30 ms, else 200 ms. */
uint16_t rigiq_default_hang_ms(bool cw_hang);

void rigiq_ctl_init(rigiq_ctl_t *c, uint16_t default_hang_ms);

/* True while software TX is asserted. Applies the expiry: call it every
 * control pass with the current tick. Safe against 16-bit tick wrap as long
 * as it is called at least once per minute (the tick wraps every ~64 s). */
bool rigiq_ctl_swtx_active(rigiq_ctl_t *c, uint16_t now);

/* ---- Status ---- */

typedef struct {
    bool tx;          /* hardware TX (comparator, CMP_N low) */
    bool swtx;        /* software TX asserted and not expired */
    rigiq_sel_t sel;  /* what the control logic currently selects */
    uint16_t hang_ms;
    uint16_t fwd;     /* averaged raw ADC, 0..4095 */
} rigiq_status_t;

/* Format one NUL-terminated status line including RIGIQ_EOL. Returns its
 * length, or 0 (and an empty string) if cap is too small. */
size_t rigiq_format_status(char *buf, size_t cap, const rigiq_status_t *st);

/* ---- Unsolicited status policy: on change of state, plus once per second ---- */

typedef struct {
    rigiq_status_t last;
    uint16_t last_tick;
    bool valid;
} rigiq_report_t;

void rigiq_report_init(rigiq_report_t *r);

/* True when a status line is due now. Does not modify r. */
bool rigiq_report_due(const rigiq_report_t *r, const rigiq_status_t *cur, uint16_t now);

/* Record that cur was actually sent at tick now (periodic, change-driven or GET). */
void rigiq_report_sent(rigiq_report_t *r, const rigiq_status_t *cur, uint16_t now);

/* ---- ADC averaging (boxcar over the last RIGIQ_AVG_N samples) ---- */

#define RIGIQ_AVG_N 16u

typedef struct {
    uint16_t buf[RIGIQ_AVG_N];
    uint8_t idx;
    uint8_t count;
    uint32_t sum;
} rigiq_avg_t;

void rigiq_avg_init(rigiq_avg_t *a);
void rigiq_avg_push(rigiq_avg_t *a, uint16_t raw); /* clamps to 4095 */
uint16_t rigiq_avg_get(const rigiq_avg_t *a);      /* rounded mean, 0 if empty */

/* ---- Line parser ---- */

typedef struct {
    char line[RIGIQ_CMD_LINE_MAX];
    uint8_t len;
    bool overflow; /* current line is being discarded */
} rigiq_cmd_t;

void rigiq_cmd_init(rigiq_cmd_t *p);

/*
 * Feed one received byte. When the byte completes a line that needs a direct
 * reply, the reply (with RIGIQ_EOL) is written to out and its length returned;
 * otherwise 0. cap must be at least RIGIQ_REPLY_MAX.
 *
 * GET produces no reply here: *want_status is set to true instead (it is never
 * cleared by this function), so the caller can send a status line that
 * reflects the control state after the command. Commands act on ctl directly;
 * now is the tick used to time-stamp TX 1.
 *
 * A NUL byte means "data was lost in transport": the line it is part of is
 * discarded (answered with ERR long, like an over-long line). Empty lines,
 * including the second half of a CRLF, are ignored silently.
 */
size_t rigiq_cmd_feed(rigiq_cmd_t *p, rigiq_ctl_t *ctl, uint8_t ch, uint16_t now, char *out,
                      size_t cap, bool *want_status);

#endif /* RIGIQ_CMD_H */
