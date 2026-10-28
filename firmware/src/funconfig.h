/* ch32fun configuration for the Rig IQ bring-up firmware (CH32X035). */
#ifndef _FUNCONFIG_H
#define _FUNCONFIG_H

/* 48 MHz HSI, no PLL on X035. HCLK also drives SysTick (no /8). */
#define FUNCONF_SYSTICK_USE_HCLK 1

/* No debug-printf channel, no UART printf, no CSS: we use none of them. */
#define FUNCONF_USE_DEBUGPRINTF 0
#define FUNCONF_USE_UARTPRINTF 0
#define FUNCONF_USE_CLK_SEC 0

#endif
