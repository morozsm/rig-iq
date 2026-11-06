/*
 * USB CDC ACM (virtual serial port) transport for the Rig IQ firmware, on top
 * of ch32fun's USB FS device library (extralibs/fsusb.c).
 *
 * Everything here is non-blocking: the USB work happens in the USBFS interrupt
 * (enumeration, receive into a ring), and the functions called from the main
 * loop only move bytes between rings and the endpoint buffers. Without a host
 * nothing is ever pending and every call returns immediately.
 */
#ifndef RIGIQ_USB_CDC_H
#define RIGIQ_USB_CDC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Bring up the USB device (D+ pull-up on, interrupt enabled). Uses Delay_*,
 * so call it before hal_tick_start() reconfigures SysTick. Bounded (~1 ms). */
void usb_cdc_init(void);

/* True once the host has configured the device (and again false after a bus
 * reset / unplug). */
bool usb_cdc_configured(void);

/* Copy up to max received bytes into dst; returns how many. A 0x00 byte in
 * the stream marks a gap where received data had to be dropped (ring full). */
size_t usb_cdc_read(uint8_t *dst, size_t max);

/* Queue n bytes for the host. All or nothing: returns false (nothing queued)
 * when not configured or the transmit ring lacks room. */
bool usb_cdc_write(const char *src, size_t n);

/* Main-loop service: hand queued bytes to the IN endpoint when it is free,
 * drop stale state after a disconnect. Never waits. */
void usb_cdc_poll(void);

#endif /* RIGIQ_USB_CDC_H */
