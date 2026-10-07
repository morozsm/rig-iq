/*
 * Rig IQ v1 — ATtiny202 firmware (hang timer, RX input select).
 *
 * Pin map (schematic rev 0.2):
 *   PA6  CMP_N     in   comparator output, LOW = TX detected
 *   PA7  MCU_CTL1  out  -> 22k -> F2912 CTL1 (coupler tap)
 *   PA1  MCU_CTL2  out  -> 22k -> F2912 CTL2 (RX antenna)
 *   PA2  (unused)  in   internal pull-up
 *   PA3  CFG       ADC  jumper ladder (AIN3)
 *   PA0  UPDI           programming
 *
 * Isolation on TX does not depend on this code: CMP_N pulls CTL1/CTL2 low
 * through the BAT54C. While the MCU is in reset or brown-out its pins are
 * high-Z and 100k pull-downs keep the switch isolated.
 */
#include <avr/io.h>
#include <avr/wdt.h>
#include <stdbool.h>
#include <stdint.h>

#include "rigiq_logic.h"

#define PIN_CMP_N PIN6_bm
#define PIN_CTL1 PIN7_bm
#define PIN_CTL2 PIN1_bm

static void io_init(void)
{
    /* Outputs low before they are enabled: never glitch CTL high. */
    VPORTA.OUT &= (uint8_t)~(PIN_CTL1 | PIN_CTL2);
    VPORTA.DIR |= PIN_CTL1 | PIN_CTL2;

    PORTA.PIN2CTRL = PORT_PULLUPEN_bm;          /* PA2 unused: no floating input */
    PORTA.PIN3CTRL = PORT_ISC_INPUT_DISABLE_gc; /* CFG analog */
}

static void apply(rigiq_sel_t sel)
{
    switch (sel) {
    case RIGIQ_SEL_TAP:
        VPORTA.OUT &= (uint8_t)~PIN_CTL2; /* break before make */
        VPORTA.OUT |= PIN_CTL1;
        break;
    case RIGIQ_SEL_RXANT:
        VPORTA.OUT &= (uint8_t)~PIN_CTL1;
        VPORTA.OUT |= PIN_CTL2;
        break;
    default:
        VPORTA.OUT &= (uint8_t)~(PIN_CTL1 | PIN_CTL2);
        break;
    }
}

static uint16_t cfg_read_adc(void)
{
    uint16_t sum = 0;

    ADC0.CTRLC = ADC_SAMPCAP_bm | ADC_REFSEL_VDDREF_gc | ADC_PRESC_DIV16_gc;
    ADC0.MUXPOS = ADC_MUXPOS_AIN3_gc;
    ADC0.CTRLA = ADC_ENABLE_bm; /* 10-bit */

    for (uint8_t i = 0; i < 8; i++) {
        ADC0.COMMAND = ADC_STCONV_bm;
        while (!(ADC0.INTFLAGS & ADC_RESRDY_bm)) {
        }
        sum += ADC0.RES; /* reading RES clears RESRDY */
        wdt_reset();
    }

    ADC0.CTRLA = 0; /* ADC not needed after boot */
    return (uint16_t)(sum / 8u);
}

static void tick_init(void)
{
    while (RTC.STATUS) {
    }
    RTC.CLKSEL = RTC_CLKSEL_INT1K_gc; /* 1.024 kHz from OSCULP32K */
    RTC.PER = 0xFFFF;
    RTC.CTRLA = RTC_PRESCALER_DIV1_gc | RTC_RTCEN_bm;
}

static inline uint16_t tick_now(void)
{
    return RTC.CNT;
}

static inline bool tx_active(void)
{
    return !(VPORTA.IN & PIN_CMP_N);
}

int main(void)
{
    rigiq_state_t state;

    io_init();
    /* Also locked on by the WDTCFG fuse (see Makefile); harmless if locked. */
    _PROTECTED_WRITE(WDT.CTRLA, WDT_PERIOD_16CLK_gc);

    tick_init();
    rigiq_init(&state, rigiq_decode_cfg(cfg_read_adc()), tick_now());

    for (;;) {
        apply(rigiq_step(&state, tx_active(), tick_now()));
        wdt_reset();
    }
}
