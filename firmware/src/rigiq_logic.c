#include "rigiq_logic.h"

/*
 * CFG ladder: R45 10k from 3V3; JP1 adds 10k to GND, JP2 adds 20k to GND.
 *   none  -> 1023, JP1 -> 512, JP2 -> 682, both -> 409 (ideal values).
 * Thresholds sit at the midpoints between neighbouring codes.
 */
rigiq_cfg_t rigiq_decode_cfg(uint16_t adc)
{
    rigiq_cfg_t cfg;
    bool cw_hang;
    bool rx_ant;

    if (adc >= 853u) { /* (682 + 1023) / 2 */
        cw_hang = false;
        rx_ant = false;
    } else if (adc >= 597u) { /* (512 + 682) / 2 */
        cw_hang = false;
        rx_ant = true;
    } else if (adc >= 460u) { /* (409 + 512) / 2 */
        cw_hang = true;
        rx_ant = false;
    } else {
        cw_hang = true;
        rx_ant = true;
    }

    cfg.input = rx_ant ? RIGIQ_SEL_RXANT : RIGIQ_SEL_TAP;
    cfg.hang_ticks = RIGIQ_MS_TO_TICKS(cw_hang ? RIGIQ_HANG_SHORT_MS : RIGIQ_HANG_LONG_MS);
    return cfg;
}

void rigiq_init(rigiq_state_t *s, rigiq_cfg_t cfg, uint16_t now)
{
    s->cfg = cfg;
    s->last_tx = now;
    s->settled = false;
}

rigiq_sel_t rigiq_step(rigiq_state_t *s, bool tx, uint16_t now)
{
    if (tx) {
        s->last_tx = now;
        s->settled = false;
        return RIGIQ_SEL_NONE;
    }

    /* The settled flag makes the decision immune to 16-bit tick wrap
     * (~64 s) during long receive periods. */
    if (!s->settled) {
        if ((uint16_t)(now - s->last_tx) < s->cfg.hang_ticks) {
            return RIGIQ_SEL_NONE;
        }
        s->settled = true;
    }
    return s->cfg.input;
}
