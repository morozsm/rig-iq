# Rig IQ firmware
#
#   make test    run host unit tests of the hardware-independent control logic
#   make fw      cross-build build/rigiq.{elf,bin,map} for the CH32X035F7P6
#   make flash   program build/rigiq.bin with wchisp (MCU in the ROM bootloader)
#
#   make fw USB_VDD=auto|3v3|5v   how the USB PHY is told the supply voltage (default auto)
#
# Target MCU: WCH CH32X035F7P6 (RISC-V QingKe V4C, TSSOP-20). Runtime support
# (startup, vector table, register headers) comes from ch32fun.
#
# Why not ch32fun.mk: it compiles everything with one flag set and writes its
# outputs next to the sources. We want -Wall -Wextra on our own sources only,
# outputs in build/, and a plain `test` target, so the few rules it provides
# (linker script generation, compile, link, objcopy) are reproduced here.

# SAN="-fsanitize=address,undefined" make test   runs the same tests under sanitizers
SAN ?=

test:
	@mkdir -p build
	cc -std=c99 -Wall -Wextra -Werror $(SAN) -Isrc -o build/test_logic test/test_logic.c src/rigiq_logic.c
	./build/test_logic
	cc -std=c99 -Wall -Wextra -Werror $(SAN) -Isrc -o build/test_cmd test/test_cmd.c src/rigiq_cmd.c src/rigiq_logic.c
	./build/test_cmd

# ---- Firmware build -------------------------------------------------------

CH32FUN ?= ../third_party/ch32fun
PREFIX  ?= riscv64-unknown-elf
WCHISP  ?= wchisp
# Libc headers (only stdio.h/stdint.h declarations are used by ch32fun; nothing is linked).
LIBC_INC ?= /usr/lib/picolibc/riscv64-unknown-elf/include

USB_VDD ?= 3v3  # rig-iq runs the MCU from the 3.3 V LDO (U20)
FW_USB_VDD_MODE = $(if $(filter 3v3,$(USB_VDD)),1,$(if $(filter 5v,$(USB_VDD)),2,0))

CC      = $(PREFIX)-gcc
OBJCOPY = $(PREFIX)-objcopy
SIZE    = $(PREFIX)-size

FW_MCU      = CH32X035
FW_PACKAGE  = CH32X035F7P6
FW_ARCH     = -march=rv32imac_zicsr -mabi=ilp32

# Flags shared by ch32fun and our sources. CH32X03x/MCU_PACKAGE select the
# register header and the linker script memory map (62K flash, 20K RAM).
FW_COMMON = $(FW_ARCH) -DCH32X03x=1 -D$(FW_MCU) -DMCU_PACKAGE=1 \
            -Os -g -flto -ffunction-sections -fdata-sections -fmessage-length=0 \
            -msmall-data-limit=8 -fno-tree-loop-distribute-patterns \
            -static-libgcc -nostdlib \
            -DRIGIQ_USB_VDD_MODE=$(FW_USB_VDD_MODE) \
            -Isrc -I$(LIBC_INC) -I$(CH32FUN)/ch32fun -I$(CH32FUN)/extralibs
FW_WARN   = -Wall -Wextra

FW_OUT  = build/fw
FW_LD   = $(FW_OUT)/link.ld

FW_OBJS = $(FW_OUT)/ch32fun.o $(FW_OUT)/fsusb.o $(FW_OUT)/main.o $(FW_OUT)/hal.o \
          $(FW_OUT)/usb_cdc.o $(FW_OUT)/rigiq_cmd.o $(FW_OUT)/rigiq_logic.o
FW_HDRS = src/hal.h src/rigiq_logic.h src/rigiq_cmd.h src/usb_cdc.h src/usb_config.h src/funconfig.h

fw: build/rigiq.bin
	$(SIZE) build/rigiq.elf

# Linker script: ch32fun.ld run through the C preprocessor (TARGET_MCU_LD=4 is X03x).
$(FW_LD): $(CH32FUN)/ch32fun/ch32fun.ld
	@mkdir -p $(FW_OUT)
	$(CC) -E -P -x c -DTARGET_MCU=$(FW_MCU) -DMCU_PACKAGE=1 -DTARGET_MCU_LD=4 \
	    -DTARGET_MCU_MEMORY_SPLIT=0 $< > $@

# ch32fun itself: no -Wextra, it is third-party code.
$(FW_OUT)/ch32fun.o: $(CH32FUN)/ch32fun/ch32fun.c
	@mkdir -p $(FW_OUT)
	$(CC) $(FW_COMMON) -c -o $@ $<

# ch32fun's USB FS device library (third-party, no -Wextra). It takes its
# descriptors and options from src/usb_config.h.
$(FW_OUT)/fsusb.o: $(CH32FUN)/extralibs/fsusb.c $(FW_HDRS)
	@mkdir -p $(FW_OUT)
	$(CC) $(FW_COMMON) -c -o $@ $<

# Our own sources: -Wall -Wextra.
$(FW_OUT)/%.o: src/%.c $(FW_HDRS)
	@mkdir -p $(FW_OUT)
	$(CC) $(FW_COMMON) $(FW_WARN) -c -o $@ $<

build/rigiq.elf: $(FW_OBJS) $(FW_LD)
	$(CC) $(FW_COMMON) -o $@ $(FW_OBJS) -T $(FW_LD) -Wl,--gc-sections \
	    -Wl,--print-memory-usage -Wl,-Map=build/rigiq.map -lgcc

build/rigiq.map: build/rigiq.elf

build/rigiq.bin: build/rigiq.elf
	$(OBJCOPY) -O binary $< $@

flash: build/rigiq.bin
	$(WCHISP) flash build/rigiq.bin

clean:
	rm -rf build

.PHONY: test fw flash clean
