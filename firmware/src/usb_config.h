/*
 * USB configuration for the ch32fun USB FS device library (extralibs/fsusb.c)
 * used by the Rig IQ firmware: one CDC ACM function (virtual serial port).
 *
 * Endpoints (the layout of ch32fun's usbfs_cdc_* examples):
 *   EP0  control
 *   EP1  IN  interrupt  CDC notification (never used, always NAKs)
 *   EP2  OUT bulk       host -> device data
 *   EP3  IN  bulk       device -> host data
 */
#ifndef _USB_CONFIG_H
#define _USB_CONFIG_H

#include "funconfig.h"
#include "ch32fun.h"

#define FUSB_BUFFERS_NUMBER 4 /* EP0 + one buffer for each of EP1/EP2/EP3 */
#define FUSB_EP1_MODE USBFS_EP_MODE_TX
#define FUSB_EP2_MODE USBFS_EP_MODE_RX
#define FUSB_EP3_MODE USBFS_EP_MODE_TX
#define FUSB_SUPPORTS_SLEEP 0
#define FUSB_HID_INTERFACES 0
#define FUSB_CURSED_TURBO_DMA 0
#define FUSB_HID_USER_REPORTS 0
#define FUSB_IO_PROFILE 0
#define FUSB_USE_HPE 0
#define FUSB_USER_HANDLERS 1 /* HandleInRequest/HandleDataOut/HandleSetupCustom in usb_cdc.c */
#define FUSB_USE_DMA7_COPY 0
#define FUSB_VDD_5V 0 /* ignored by the X03x code path, which detects the supply itself */

#include "usb_defines.h"

/* TODO: pid.codes test VID/PID (1209:0001) is for development only. Request a
 * real PID from pid.codes (https://pid.codes) before shipping any hardware. */
#define FUSB_USB_VID 0x1209
#define FUSB_USB_PID 0x0001
#define FUSB_USB_REV 0x0002 /* bcdDevice */
#define FUSB_STR_MANUFACTURER u"rig-iq project"
#define FUSB_STR_PRODUCT u"rig-iq"

/* Serial number string: the 96-bit chip UID as 24 hex digits, filled in at
 * run time by usb_cdc_init() (defined in usb_cdc.c). */
#define USB_SERIAL_CHARS 24
#define USB_SERIAL_DESC_LEN (2 + 2 * USB_SERIAL_CHARS)
extern uint8_t usb_serial_desc[USB_SERIAL_DESC_LEN];

/* This header is included by fsusb.c and usb_cdc.c; the tables below are not
 * referenced from usb_cdc.c. */
#define USB_CFG_UNUSED __attribute__((unused))

static const USB_CFG_UNUSED uint8_t device_descriptor[] = {
    18,         /* bLength */
    1,          /* bDescriptorType: device */
    0x10, 0x01, /* bcdUSB 1.10 */
    0x02,       /* bDeviceClass: CDC */
    0x00,       /* bDeviceSubClass */
    0x00,       /* bDeviceProtocol */
    64,         /* bMaxPacketSize0 */
    (uint8_t)(FUSB_USB_VID), (uint8_t)(FUSB_USB_VID >> 8),
    (uint8_t)(FUSB_USB_PID), (uint8_t)(FUSB_USB_PID >> 8),
    (uint8_t)(FUSB_USB_REV), (uint8_t)(FUSB_USB_REV >> 8),
    1, /* iManufacturer */
    2, /* iProduct */
    3, /* iSerialNumber */
    1, /* bNumConfigurations */
};

static const USB_CFG_UNUSED uint8_t config_descriptor[] = {
    /* Configuration */
    0x09, 0x02, 0x43, 0x00, /* wTotalLength = 67 */
    0x02,                   /* bNumInterfaces */
    0x01,                   /* bConfigurationValue */
    0x00,                   /* iConfiguration */
    0x80,                   /* bmAttributes: bus powered */
    0x32,                   /* bMaxPower: 100 mA */

    /* Interface 0: CDC communication class, ACM, 1 endpoint */
    0x09, 0x04, 0x00, 0x00, 0x01, 0x02, 0x02, 0x01, 0x00,
    /* Header functional descriptor, bcdCDC 1.10 */
    0x05, 0x24, 0x00, 0x10, 0x01,
    /* Call management: handled by the host, data interface 1 */
    0x05, 0x24, 0x01, 0x00, 0x01,
    /* ACM: supports Set_Line_Coding, Set_Control_Line_State, Get_Line_Coding */
    0x04, 0x24, 0x02, 0x02,
    /* Union: control interface 0, subordinate interface 1 */
    0x05, 0x24, 0x06, 0x00, 0x01,
    /* EP1 IN, interrupt, 64 bytes, interval 1 */
    0x07, 0x05, 0x81, 0x03, 0x40, 0x00, 0x01,

    /* Interface 1: CDC data class, 2 bulk endpoints */
    0x09, 0x04, 0x01, 0x00, 0x02, 0x0A, 0x00, 0x00, 0x00,
    /* EP2 OUT, bulk, 64 bytes */
    0x07, 0x05, 0x02, 0x02, 0x40, 0x00, 0x00,
    /* EP3 IN, bulk, 64 bytes */
    0x07, 0x05, 0x83, 0x02, 0x40, 0x00, 0x00,
};

_Static_assert(sizeof(config_descriptor) == 67, "wTotalLength in the configuration descriptor");
_Static_assert(USB_SERIAL_DESC_LEN < 255, "string descriptor length is one byte");

struct usb_string_descriptor_struct {
    uint8_t bLength;
    uint8_t bDescriptorType;
    uint16_t wString[];
};

static const USB_CFG_UNUSED struct usb_string_descriptor_struct language
    __attribute__((section(".rodata"))) = {4, 3, {0x0409}};
static const USB_CFG_UNUSED struct usb_string_descriptor_struct string1
    __attribute__((section(".rodata"))) = {sizeof(FUSB_STR_MANUFACTURER), 3, FUSB_STR_MANUFACTURER};
static const USB_CFG_UNUSED struct usb_string_descriptor_struct string2
    __attribute__((section(".rodata"))) = {sizeof(FUSB_STR_PRODUCT), 3, FUSB_STR_PRODUCT};

/* Request table searched by fsusb.c: (wIndex << 16 | wValue) -> descriptor. */
static const USB_CFG_UNUSED struct descriptor_list_struct {
    uint32_t lIndexValue;
    const uint8_t *addr;
    uint8_t length;
} descriptor_list[] = {
    {0x00000100, device_descriptor, sizeof(device_descriptor)},
    {0x00000200, config_descriptor, sizeof(config_descriptor)},
    {0x00000300, (const uint8_t *)&language, 4},
    {0x04090301, (const uint8_t *)&string1, sizeof(FUSB_STR_MANUFACTURER)},
    {0x04090302, (const uint8_t *)&string2, sizeof(FUSB_STR_PRODUCT)},
    {0x04090303, usb_serial_desc, USB_SERIAL_DESC_LEN},
};
#define DESCRIPTOR_LIST_ENTRIES (sizeof(descriptor_list) / sizeof(struct descriptor_list_struct))

#endif
