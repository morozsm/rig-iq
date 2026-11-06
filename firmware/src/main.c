/*
 * Rig IQ bring-up firmware, CH32X035F7P6 @ 48 MHz HSI.
 *
 * Polls the RF-sense comparator (PA0, LOW = TX) and drives the PE42540
 * control lines (PA1/PA2) through the hardware-independent logic in
 * rigiq_logic.c. Isolation on TX is enforced in hardware; this firmware only
 * decides when the SDR may be reconnected.
 *
 * A USB CDC serial port (usb_cdc.c, protocol in rigiq_cmd.c) lets RigStation
 * report TX state over CAT ("TX 1", software TX), change the hang time and read
 * back status. The control loop never waits for USB: with no host connected the
 * USB code is idle and the loop behaves exactly as without it.
 */
#include "ch32fun.h"
#include "hal.h"
#include "rigiq_cmd.h"
#include "rigiq_logic.h"
#include "usb_cdc.h"

/* Forward-power ADC: one conversion every 2 ticks (512 Hz), RIGIQ_AVG_N-sample
 * boxcar. A conversion that does not finish within a few ticks is abandoned. */
#define ADC_PERIOD_TICKS 2u
#define ADC_TIMEOUT_TICKS 4u

/* Bytes taken from the USB receive ring per control pass (bounds the work). */
#define RX_CHUNK 32u

typedef struct {
    rigiq_avg_t avg;
    uint16_t start_tick;
    bool busy;
} adc_t;

/* Non-blocking: start a conversion every ADC_PERIOD_TICKS, collect it on a later pass. */
static void adc_service(adc_t *a, uint16_t now)
{
    if (a->busy) {
        uint16_t raw;

        if (hal_adc_read(&raw)) {
            rigiq_avg_push(&a->avg, raw);
            a->busy = false;
        } else if ((uint16_t)(now - a->start_tick) >= ADC_TIMEOUT_TICKS) {
            a->busy = false; /* stuck: give up on this one, try again */
        }
    } else if ((uint16_t)(now - a->start_tick) >= ADC_PERIOD_TICKS) {
        a->start_tick = now;
        hal_adc_start();
        a->busy = true;
    }
}

/* Send one status line; returns false if the transmit ring had no room. */
static bool send_status(const rigiq_status_t *s)
{
    char line[RIGIQ_REPLY_MAX];
    size_t n = rigiq_format_status(line, sizeof line, s);

    return n != 0 && usb_cdc_write(line, n);
}

int main(void)
{
    SystemInit(); /* ch32fun: 48 MHz HSI, flash wait states */

    /* First thing: both RF switch control lines LOW (SDR isolated). */
    hal_outputs_init_low();

    hal_inputs_init();
    bool cw_hang = hal_cfg_cw_hang();
    rigiq_cfg_t cfg = rigiq_make_cfg(cw_hang, hal_cfg_rx_ant());

    /* These use Delay_*, which needs SysTick untouched: before hal_tick_start(). */
    hal_adc_init();
    usb_cdc_init();

    hal_tick_start();
    hal_iwdg_start();

    rigiq_state_t st;
    rigiq_init(&st, cfg, hal_tick());

    rigiq_ctl_t ctl;
    rigiq_ctl_init(&ctl, rigiq_default_hang_ms(cw_hang));
    uint16_t applied_hang_ms = ctl.hang_ms;

    adc_t adc;
    rigiq_avg_init(&adc.avg);
    adc.start_tick = hal_tick();
    adc.busy = false;

    rigiq_cmd_t parser;
    rigiq_cmd_init(&parser);
    rigiq_report_t report;
    rigiq_report_init(&report);
    bool usb_was_up = false;

    for (;;) {
        uint16_t now = hal_tick();

        adc_service(&adc, now);

        bool usb_up = usb_cdc_configured();
        if (usb_up != usb_was_up) { /* (dis)connect: start from a clean slate */
            usb_was_up = usb_up;
            rigiq_cmd_init(&parser);
            rigiq_report_init(&report); /* a fresh host gets a status line immediately */
        }

        /* Host commands first, so the control step below already sees them. */
        bool want_status = false;
        if (usb_up) {
            uint8_t rx[RX_CHUNK];
            size_t n = usb_cdc_read(rx, sizeof rx);

            for (size_t i = 0; i < n; i++) {
                char reply[RIGIQ_REPLY_MAX];
                size_t len = rigiq_cmd_feed(&parser, &ctl, rx[i], now, reply, sizeof reply,
                                            &want_status);
                if (len) {
                    (void)usb_cdc_write(reply, len); /* dropped if the host is not reading */
                }
            }
        }

        /* Control step. Software TX can only add isolation: hardware TX always wins. */
        if (ctl.hang_ms != applied_hang_ms) {
            applied_hang_ms = ctl.hang_ms;
            st.cfg.hang_ticks = RIGIQ_MS_TO_TICKS(applied_hang_ms);
        }
        bool sw_tx = rigiq_ctl_swtx_active(&ctl, now);
        bool hw_tx = hal_tx_active();
        rigiq_sel_t sel = rigiq_step(&st, hw_tx || sw_tx, now);
        hal_write_sel(sel);

        if (usb_up) {
            rigiq_status_t s = {hw_tx, sw_tx, sel, ctl.hang_ms, rigiq_avg_get(&adc.avg)};

            if ((want_status || rigiq_report_due(&report, &s, now)) && send_status(&s)) {
                rigiq_report_sent(&report, &s, now);
            }
        }

        usb_cdc_poll();
        hal_iwdg_feed(); /* the only place the watchdog is fed */
    }
}
