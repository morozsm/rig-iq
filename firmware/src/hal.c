/* Rig IQ hardware layer for CH32X035, see hal.h. */
#include "hal.h"

#include "ch32fun.h"

#define PIN_CMP_N 0u  /* GPIOA */
#define PIN_CTL1 1u   /* GPIOA */
#define PIN_CTL2 2u   /* GPIOA */
#define PIN_CFG_CW 5u /* GPIOA */
#define PIN_CFG_RX 1u /* GPIOC */
#define PIN_DET_DIV 4u /* GPIOA, ADC channel 4 */
#define ADC_CH_DET_DIV 4u

#define MASK_CTL1 (1u << PIN_CTL1)
#define MASK_CTL2 (1u << PIN_CTL2)

/* Replace the 4-bit mode/CNF field of one pin in a CFGLR (pins 0..7). */
static inline void cfglr_set(volatile uint32_t *cfglr, unsigned pin, uint32_t mode)
{
    uint32_t v = *cfglr;
    v &= ~(0xFu << (4u * pin));
    v |= mode << (4u * pin);
    *cfglr = v;
}

void hal_outputs_init_low(void)
{
    RCC->APB2PCENR |= RCC_APB2Periph_GPIOA;
    /* Latch LOW in the output data register while the pins are still
     * inputs, then switch them to push-pull outputs. BCR clears bits only. */
    GPIOA->BCR = MASK_CTL1 | MASK_CTL2;
    cfglr_set(&GPIOA->CFGLR, PIN_CTL1, GPIO_CFGLR_OUT_2Mhz_PP);
    cfglr_set(&GPIOA->CFGLR, PIN_CTL2, GPIO_CFGLR_OUT_2Mhz_PP);
}

void hal_inputs_init(void)
{
    RCC->APB2PCENR |= RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOC;

    /* PA0: plain floating input (comparator drives it push-pull). */
    cfglr_set(&GPIOA->CFGLR, PIN_CMP_N, GPIO_CFGLR_IN_FLOAT);

    /* Pull-up inputs: CNF = 10 (pull), direction selected by OUTDR bit = 1.
     * BSHR low half sets bits only, so other pins of the port are untouched. */
    GPIOA->BSHR = 1u << PIN_CFG_CW;
    cfglr_set(&GPIOA->CFGLR, PIN_CFG_CW, GPIO_CFGLR_IN_PUPD);
    GPIOC->BSHR = 1u << PIN_CFG_RX;
    cfglr_set(&GPIOC->CFGLR, PIN_CFG_RX, GPIO_CFGLR_IN_PUPD);

    Delay_Us(50); /* let the pull-ups settle before the one-time jumper read */
}

bool hal_cfg_cw_hang(void)
{
    return (GPIOA->INDR & (1u << PIN_CFG_CW)) == 0u;
}

bool hal_cfg_rx_ant(void)
{
    return (GPIOC->INDR & (1u << PIN_CFG_RX)) == 0u;
}

bool hal_tx_active(void)
{
    return (GPIOA->INDR & (1u << PIN_CMP_N)) == 0u;
}

void hal_write_sel(rigiq_sel_t sel)
{
    uint32_t set = 0u;

    switch (sel) {
    case RIGIQ_SEL_TAP:
        set = MASK_CTL1;
        break;
    case RIGIQ_SEL_RXANT:
        set = MASK_CTL2;
        break;
    case RIGIQ_SEL_NONE:
    default: /* anything unexpected fails safe to isolated */
        set = 0u;
        break;
    }

    /* Single BSHR write: low half sets, high half resets. The unselected
     * line is reset in the same store, so CTL1 and CTL2 are never both high
     * (at most one bit can be in 'set' by construction above). */
    uint32_t reset = (MASK_CTL1 | MASK_CTL2) & ~set;
    GPIOA->BSHR = set | (reset << 16);
}

/* ---- Tick: SysTick at HCLK/1, auto-reload, IRQ every 48 MHz/1024 ---- */

#define TICK_PERIOD_COUNTS (FUNCONF_SYSTEM_CORE_CLOCK / RIGIQ_TICK_HZ) /* 46875 */

static volatile uint16_t g_tick;

void SysTick_Handler(void) INTERRUPT_DECORATOR;
void SysTick_Handler(void)
{
    SysTick->SR = 0; /* clear the compare-match flag */
    g_tick++;
}

void hal_tick_start(void)
{
    SysTick->CTLR = 0;
    SysTick->SR = 0;
    SysTick->CNT = 0;
    /* With STRE the counter restarts from 0 on reaching CMP, so the period is
     * exactly CMP+1 counts and does not accumulate interrupt latency. */
    SysTick->CMP = TICK_PERIOD_COUNTS - 1u;
    g_tick = 0;
    NVIC_EnableIRQ(SysTick_IRQn);
    SysTick->CTLR = SYSTICK_CTLR_STE | SYSTICK_CTLR_STIE | SYSTICK_CTLR_STCLK | SYSTICK_CTLR_STRE;
}

uint16_t hal_tick(void)
{
    return g_tick; /* aligned 16-bit load: atomic on this core */
}

/* ---- ADC (PA4 / channel 4), software-triggered single conversions ---- */

void hal_adc_init(void)
{
    RCC->APB2PCENR |= RCC_APB2Periph_GPIOA | RCC_ADC1EN;

    /* PA4 analog input (CNF=00, MODE=00). */
    cfglr_set(&GPIOA->CFGLR, PIN_DET_DIV, GPIO_CFGLR_IN_ANALOG);

    RCC->APB2PRSTR |= RCC_ADC1RST;
    RCC->APB2PRSTR &= ~RCC_ADC1RST;

    ADC1->CTLR2 |= ADC_ADON;
    ADC1->CTLR3 = (ADC1->CTLR3 & ~ADC_CTLR3_CLK_DIV) | ADC_CTLR3_CLK_DIV_3; /* as in ch32fun adc_polled */

    /* Regular sequence: one conversion, channel 4. */
    ADC1->RSQR1 = 0;
    ADC1->RSQR2 = 0;
    ADC1->RSQR3 = ADC_CH_DET_DIV;
    ADC1->SAMPTR2 |= ADC_SMP4; /* longest sample time for the divider's source impedance */

    ADC1->CTLR2 |= ADC_ADON | ADC_EXTSEL; /* EXTSEL = all ones: software trigger */
    Delay_Us(20);                         /* ADC power-up; caller runs this before hal_tick_start() */
}

void hal_adc_start(void)
{
    ADC1->CTLR2 |= ADC_SWSTART;
}

bool hal_adc_read(uint16_t *raw)
{
    if (!(ADC1->STATR & ADC_EOC)) {
        return false;
    }
    *raw = (uint16_t)(ADC1->RDATAR & 0x0FFFu); /* reading RDATAR clears EOC */
    return true;
}

/* ---- Independent watchdog ---- */

/* LSI nominally ~40 kHz: /32 -> 1.25 kHz, reload 400 -> ~320 ms. */
#define IWDG_PRESCALER IWDG_Prescaler_32
#define IWDG_RELOAD 400u

void hal_iwdg_start(void)
{
    IWDG->CTLR = 0x5555; /* unlock PSCR/RLDR */
    IWDG->PSCR = IWDG_PRESCALER;
    IWDG->CTLR = 0x5555;
    IWDG->RLDR = IWDG_RELOAD;
    /* Wait (bounded) for the LSI-domain update flags to clear. */
    for (uint32_t i = 0; i < 100000u && (IWDG->STATR & (IWDG_PVU | IWDG_RVU)); i++) {
    }
    IWDG->CTLR = 0xAAAA; /* load the counter */
    IWDG->CTLR = 0xCCCC; /* start */
}

void hal_iwdg_feed(void)
{
    IWDG->CTLR = 0xAAAA;
}
