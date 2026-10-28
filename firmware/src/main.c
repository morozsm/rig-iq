/*
 * Rig IQ bring-up firmware, CH32X035F7P6 @ 48 MHz HSI.
 *
 * Polls the RF-sense comparator (PA0, LOW = TX) and drives the PE42540
 * control lines (PA1/PA2) through the hardware-independent logic in
 * rigiq_logic.c. Isolation on TX is enforced in hardware; this firmware only
 * decides when the SDR may be reconnected.
 */
#include "ch32fun.h"
#include "hal.h"
#include "rigiq_logic.h"

int main(void)
{
    SystemInit(); /* ch32fun: 48 MHz HSI, flash wait states */

    /* First thing: both RF switch control lines LOW (SDR isolated). */
    hal_outputs_init_low();

    hal_inputs_init();
    rigiq_cfg_t cfg = rigiq_make_cfg(hal_cfg_cw_hang(), hal_cfg_rx_ant());

    hal_tick_start();
    hal_iwdg_start();

    rigiq_state_t st;
    rigiq_init(&st, cfg, hal_tick());

    for (;;) {
        bool tx = hal_tx_active();
        hal_write_sel(rigiq_step(&st, tx, hal_tick()));
        hal_iwdg_feed();
    }
}
