/* CDC ACM transport on ch32fun fsusb, see usb_cdc.h. */
#include "usb_cdc.h"

#include "ch32fun.h"
#include "fsusb.h"

/* How the USB PHY is configured for the supply voltage:
 *   0 = auto: fsusb.c measures VDD with the PVD (like the WCH ROM bootloader)
 *   1 = force 3.3 V (1.5k D+ pull-up, V33 PHY mode)
 *   2 = force 5 V   (10k D+ pull-up)
 * Select with `make fw USB_VDD=3v3|5v|auto`. */
#ifndef RIGIQ_USB_VDD_MODE
#define RIGIQ_USB_VDD_MODE 0
#endif

#define EP_CDC_OUT 2
#define EP_CDC_IN 3
#define EP_SIZE 64u

/* ---- Serial number string descriptor (RAM, filled from the chip UID) ---- */

uint8_t usb_serial_desc[USB_SERIAL_DESC_LEN];

static void serial_from_uid(void)
{
    const uint32_t uid[3] = {ESIG->UID0, ESIG->UID1, ESIG->UID2};
    unsigned pos = 2;

    usb_serial_desc[0] = USB_SERIAL_DESC_LEN;
    usb_serial_desc[1] = 3; /* string descriptor */
    for (unsigned w = 0; w < 3; w++) {
        for (int shift = 28; shift >= 0; shift -= 4) {
            unsigned nib = (uid[w] >> shift) & 0xFu;
            usb_serial_desc[pos++] = (uint8_t)(nib < 10 ? '0' + nib : 'A' + nib - 10);
            usb_serial_desc[pos++] = 0;
        }
    }
}

/* ---- Receive ring: filled by the USB interrupt, drained by the main loop ---- */

#define RX_SIZE 256u /* power of two, divides 65536 so the free-running indices wrap safely */

static volatile uint8_t rx_buf[RX_SIZE];
static volatile uint16_t rx_head; /* written by the ISR only */
static volatile uint16_t rx_tail; /* written by the main loop only (and reset on disconnect) */
static bool rx_gap;               /* ISR only: a packet was dropped, marker not yet queued */

/* Called from the USB interrupt. A packet is stored whole or not at all; after a
 * drop, a 0x00 marker is queued before any further data so the parser can tell
 * exactly where bytes are missing. */
static void rx_push_packet(const uint8_t *d, unsigned len)
{
    uint16_t head = rx_head;
    unsigned free_bytes = RX_SIZE - (uint16_t)(head - rx_tail);

    if (rx_gap && free_bytes >= 1u) {
        rx_buf[head++ & (RX_SIZE - 1u)] = 0;
        free_bytes--;
        rx_gap = false;
    }
    if (!rx_gap && free_bytes >= len) {
        for (unsigned i = 0; i < len; i++) {
            rx_buf[head++ & (RX_SIZE - 1u)] = d[i];
        }
    } else {
        rx_gap = true;
    }
    rx_head = head; /* publish last */
}

size_t usb_cdc_read(uint8_t *dst, size_t max)
{
    uint16_t tail = rx_tail;
    size_t avail = (uint16_t)(rx_head - tail);
    size_t n = avail < max ? avail : max;

    for (size_t i = 0; i < n; i++) {
        dst[i] = rx_buf[tail++ & (RX_SIZE - 1u)];
    }
    rx_tail = tail;
    return n;
}

/* ---- Transmit ring: main loop only ---- */

#define TX_SIZE 256u

static uint8_t tx_buf[TX_SIZE];
static uint16_t tx_head, tx_tail;

bool usb_cdc_configured(void)
{
    return *(volatile uint8_t *)&USBFSCTX.USBFS_DevConfig != 0;
}

bool usb_cdc_write(const char *src, size_t n)
{
    if (!usb_cdc_configured() || n == 0 || n > TX_SIZE - (uint16_t)(tx_head - tx_tail)) {
        return false;
    }
    for (size_t i = 0; i < n; i++) {
        tx_buf[tx_head++ % TX_SIZE] = (uint8_t)src[i];
    }
    return true;
}

void usb_cdc_poll(void)
{
    static bool was_configured;
    bool cfg = usb_cdc_configured();

    /* The ISR updates the library state behind the compiler's back. */
    __asm__ volatile("" ::: "memory");

    if (!cfg) {
        if (was_configured) { /* unplugged or bus reset: forget stale data */
            was_configured = false;
            tx_tail = tx_head;
            rx_tail = rx_head;
        }
        return;
    }
    was_configured = true;

    uint16_t pending = (uint16_t)(tx_head - tx_tail);
    if (pending == 0) {
        return;
    }
    uint8_t *ep = USBFS_GetEPBufferIfAvailable(EP_CDC_IN); /* NULL while the last packet is in flight */
    if (!ep) {
        return;
    }
    unsigned n = pending < EP_SIZE ? pending : EP_SIZE;
    for (unsigned i = 0; i < n; i++) {
        ep[i] = tx_buf[(uint16_t)(tx_tail + i) % TX_SIZE];
    }
    if (USBFS_SendEndpoint(EP_CDC_IN, (int)n) == 0) {
        tx_tail = (uint16_t)(tx_tail + n);
    } /* else EP0 is busy: retry on the next pass, the bytes stay queued */
}

/* ---- CDC class handling (called from the USB interrupt by fsusb.c) ---- */

static uint8_t line_coding[7] = {0x00, 0xC2, 0x01, 0x00, 0x00, 0x00, 0x08}; /* 115200 8N1 */

/* Nothing to supply on IN tokens: bulk data is pushed from usb_cdc_poll(). */
int HandleInRequest(struct _USBState *ctx, int endp, uint8_t *data, int len)
{
    (void)ctx;
    (void)endp;
    (void)data;
    (void)len;
    return 0; /* NAK until the main loop arms the endpoint again */
}

void HandleDataOut(struct _USBState *ctx, int endp, uint8_t *data, int len)
{
    if (endp == 0) {
        /* Data stage of a control OUT request. */
        if (ctx->USBFS_SetupReqCode == CDC_SET_LINE_CODING && len >= 7) {
            for (int i = 0; i < 7; i++) {
                line_coding[i] = data[i];
            }
        }
        ctx->USBFS_SetupReqLen = 0; /* lets the library ACK the status stage */
    } else if (endp == EP_CDC_OUT && len > 0) {
        rx_push_packet(data, (unsigned)len);
    }
}

int HandleSetupCustom(struct _USBState *ctx, int setup_code)
{
    int req_len = ctx->USBFS_SetupReqLen;

    if (!(ctx->USBFS_SetupReqType & USB_REQ_TYP_CLASS)) {
        return 0; /* stall vendor requests */
    }
    switch (setup_code) {
    case CDC_SET_LINE_CODING:
    case CDC_SET_LINE_CTLSTE:
    case CDC_SEND_BREAK:
        return req_len ? req_len : -1; /* accept, nothing to do */
    case CDC_GET_LINE_CODING:
        ctx->pCtrlPayloadPtr = line_coding;
        return req_len ? (req_len < 7 ? req_len : 7) : -1;
    default:
        return 0; /* stall */
    }
}

/* ---- Bring-up ---- */

void usb_cdc_init(void)
{
    serial_from_uid();

    /* fsusb.c reads the PVD to find the supply voltage, but enables the PWR
     * clock through the wrong RCC register and never sets PVDE. Do both here. */
    RCC->APB1PCENR |= RCC_APB1Periph_PWR;
    PWR->CTLR |= PWR_CTLR_PVDE;

    USBFSSetup(); /* D+ pull-up on, USB interrupt enabled */

#if RIGIQ_USB_VDD_MODE == 1
    AFIO->CTLR = (AFIO->CTLR & ~(UDP_PUE_MASK | UDM_PUE_MASK)) | USB_PHY_V33 | UDP_PUE_1K5 | USB_IOEN;
#elif RIGIQ_USB_VDD_MODE == 2
    AFIO->CTLR = (AFIO->CTLR & ~(UDP_PUE_MASK | UDM_PUE_MASK | USB_PHY_V33)) | UDP_PUE_10K | USB_IOEN;
#endif
}
