# Rig IQ firmware
#
#   make test    run host unit tests of the hardware-independent control logic
#   make fw      cross-build build/rigiq.{elf,bin,map} for the CH32X035F7P6
#   make flash   program build/rigiq.bin with wchisp (MCU in the ROM bootloader)
#
# Target MCU: WCH CH32X035F7P6 (RISC-V QingKe V4C, TSSOP-20). Runtime support
# (startup, vector table, register headers) comes from ch32fun.
#
# Why not ch32fun.mk: it compiles everything with one flag set and writes its
# outputs next to the sources. We want -Wall -Wextra on our own sources only,
# outputs in build/, and a plain `test` target, so the few rules it provides
# (linker script generation, compile, link, objcopy) are reproduced here.

test:
	@mkdir -p build
	cc -std=c99 -Wall -Wextra -Werror -Isrc -o build/test_logic test/test_logic.c src/rigiq_logic.c
	./build/test_logic

# ---- Firmware build -------------------------------------------------------

CH32FUN ?= ../third_party/ch32fun
PREFIX  ?= riscv64-unknown-elf
WCHISP  ?= wchisp
# Libc headers (only stdio.h/stdint.h declarations are used by ch32fun; nothing is linked).
LIBC_INC ?= /usr/lib/picolibc/riscv64-unknown-elf/include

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
            -Isrc -I$(LIBC_INC) -I$(CH32FUN)/ch32fun -I$(CH32FUN)/extralibs
FW_WARN   = -Wall -Wextra

FW_OUT  = build/fw
FW_LD   = $(FW_OUT)/link.ld

FW_OBJS = $(FW_OUT)/ch32fun.o $(FW_OUT)/main.o $(FW_OUT)/hal.o $(FW_OUT)/rigiq_logic.o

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

$(FW_OUT)/main.o: src/main.c src/hal.h src/rigiq_logic.h src/funconfig.h
	@mkdir -p $(FW_OUT)
	$(CC) $(FW_COMMON) $(FW_WARN) -c -o $@ $<

$(FW_OUT)/hal.o: src/hal.c src/hal.h src/rigiq_logic.h src/funconfig.h
	@mkdir -p $(FW_OUT)
	$(CC) $(FW_COMMON) $(FW_WARN) -c -o $@ $<

$(FW_OUT)/rigiq_logic.o: src/rigiq_logic.c src/rigiq_logic.h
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
