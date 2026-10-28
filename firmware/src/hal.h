/*
 * Rig IQ hardware layer for the WCH CH32X035F7P6 (TSSOP-20), on top of ch32fun.
 *
 * Pin map
 *   PA0  CMP_N    input, floating (comparator output is push-pull), LOW = TX
 *   PA1  MCU_CTL1 output, high = RF3, coupler TAP -> SDR
 *   PA2  MCU_CTL2 output, high = RF2, RX antenna -> SDR
 *   PA5  CFG_CW   input, pull-up, jumper to GND = closed = true
 *   PC1  CFG_RX   input, pull-up, jumper to GND = closed = true
 *
 * Deliberately NOT touched: PC16..PC19 (USB D-/D+, SWDIO/SWCLK) and
 * PC10/PC11 (bonded to PC17/PC16 in TSSOP-20). No USB stack.
 */
#ifndef RIGIQ_HAL_H
#define RIGIQ_HAL_H

#include <stdbool.h>
#include <stdint.h>

#include "rigiq_logic.h"

/* Enable GPIOA and make PA1/PA2 outputs driven LOW. Call first in main(). */
void hal_outputs_init_low(void);

/* PA0 floating input; PA5 and PC1 inputs with pull-up. */
void hal_inputs_init(void);

bool hal_cfg_cw_hang(void); /* PA5 jumper closed */
bool hal_cfg_rx_ant(void);  /* PC1 jumper closed */

/* True when the comparator reports RF power (PA0 low). */
bool hal_tx_active(void);

/* Drive PA1/PA2 for the given selection. Never drives both high. */
void hal_write_sel(rigiq_sel_t sel);

/* Start the free-running RIGIQ_TICK_HZ tick (SysTick interrupt). */
void hal_tick_start(void);
uint16_t hal_tick(void);

/* Independent watchdog: start (~320 ms nominal) and feed. */
void hal_iwdg_start(void);
void hal_iwdg_feed(void);

#endif /* RIGIQ_HAL_H */
