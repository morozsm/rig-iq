#include "rigiq_logic.h"

rigiq_cfg_t rigiq_make_cfg(bool cw_hang, bool rx_ant)
{
    rigiq_cfg_t cfg;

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
