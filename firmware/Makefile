# Rig IQ v1 firmware — ATtiny202
#
#   make            build build/rig_iq.hex
#   make test       run host unit tests of the control logic
#   make flash      program flash over UPDI (serial adapter, pymcuprog)
#   make fuses      WDT locked on (16 ms), BOD 2.6 V enabled
#
# Toolchain: avr-gcc >= 12 knows attiny202 natively. Older avr-gcc needs the
# Microchip ATtiny DFP:  make DFP=/path/to/Microchip.ATtiny_DFP

MCU    ?= attiny202
PORT   ?= /dev/tty.usbserial-0001
CC_AVR ?= avr-gcc
OBJCOPY?= avr-objcopy
DFP    ?=

ifneq ($(DFP),)
DFP_FLAGS := -B $(DFP)/gcc/dev/$(MCU) -isystem $(DFP)/include
endif

CFLAGS := -mmcu=$(MCU) $(DFP_FLAGS) -Os -flto -std=c99 -Wall -Wextra -Werror
SRC    := src/main.c src/rigiq_logic.c

# Fuse bytes (offsets 0 and 1 of the fuse page):
#   WDTCFG = 0x02  watchdog always on, 16 ms period (cannot be disabled by code)
#   BODCFG = 0x44  BOD enabled in active mode, level 2.6 V
FUSE_WDTCFG := 0x02
FUSE_BODCFG := 0x44

all: build/rig_iq.hex

build/rig_iq.elf: $(SRC) src/rigiq_logic.h
	@mkdir -p build
	$(CC_AVR) $(CFLAGS) -o $@ $(SRC)
	avr-size $@

build/rig_iq.hex: build/rig_iq.elf
	$(OBJCOPY) -O ihex -R .eeprom $< $@

test:
	@mkdir -p build
	cc -std=c99 -Wall -Wextra -Werror -Isrc -o build/test_logic test/test_logic.c src/rigiq_logic.c
	./build/test_logic

flash: build/rig_iq.hex
	pymcuprog write -t uart -u $(PORT) -d $(MCU) -f $< --erase --verify

fuses:
	pymcuprog write -t uart -u $(PORT) -d $(MCU) -m fuses -o 0 -l $(FUSE_WDTCFG) $(FUSE_BODCFG)

clean:
	rm -rf build

.PHONY: all test flash fuses clean
