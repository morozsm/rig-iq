# Rig IQ firmware
#
#   make test    run host unit tests of the hardware-independent control logic
#
# Target MCU: WCH CH32X035F7P6 (RISC-V, USB FS). The CH32X035 HAL, USB CDC
# interface and power meter are not written yet; see README.md.

test:
	@mkdir -p build
	cc -std=c99 -Wall -Wextra -Werror -Isrc -o build/test_logic test/test_logic.c src/rigiq_logic.c
	./build/test_logic

clean:
	rm -rf build

.PHONY: test clean
