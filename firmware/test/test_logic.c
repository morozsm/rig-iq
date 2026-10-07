/* Host unit tests for rigiq_logic.c: cc -I../src test_logic.c ../src/rigiq_logic.c */
#include <stdio.h>
#include <stdlib.h>

#include "rigiq_logic.h"

static int failures;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (!(cond)) {                                                 \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
            failures++;                                                \
        }                                                              \
    } while (0)

static void test_cfg_decode(void)
{
    /* Ideal codes and +/-5 % resistor-tolerance corners (1 % parts fitted). */
    rigiq_cfg_t c;

    c = rigiq_decode_cfg(1023);
    CHECK(c.input == RIGIQ_SEL_TAP && c.hang_ticks == RIGIQ_MS_TO_TICKS(200));
    c = rigiq_decode_cfg(512);
    CHECK(c.input == RIGIQ_SEL_TAP && c.hang_ticks == RIGIQ_MS_TO_TICKS(30));
    c = rigiq_decode_cfg(682);
    CHECK(c.input == RIGIQ_SEL_RXANT && c.hang_ticks == RIGIQ_MS_TO_TICKS(200));
    c = rigiq_decode_cfg(409);
    CHECK(c.input == RIGIQ_SEL_RXANT && c.hang_ticks == RIGIQ_MS_TO_TICKS(30));

    /* JP1 only, R45 +5 %, R46 -5 %: 1023*9.5/20 = 486 -> CW/TAP */
    c = rigiq_decode_cfg(486);
    CHECK(c.input == RIGIQ_SEL_TAP && c.hang_ticks == RIGIQ_MS_TO_TICKS(30));
    /* JP1 only, R45 -5 %, R46 +5 %: 1023*10.5/20 = 537 -> CW/TAP */
    c = rigiq_decode_cfg(537);
    CHECK(c.input == RIGIQ_SEL_TAP && c.hang_ticks == RIGIQ_MS_TO_TICKS(30));
    /* JP2 only, R45 +5 %, R47 -5 %: 1023*19/29.5 = 659 -> RXANT */
    c = rigiq_decode_cfg(659);
    CHECK(c.input == RIGIQ_SEL_RXANT && c.hang_ticks == RIGIQ_MS_TO_TICKS(200));
    /* Both, R45 -5 %, (R46||R47) +5 %: 1023*7/16.5 = 434 -> RXANT/CW */
    c = rigiq_decode_cfg(434);
    CHECK(c.input == RIGIQ_SEL_RXANT && c.hang_ticks == RIGIQ_MS_TO_TICKS(30));
}

static void test_boot_waits_hang(void)
{
    rigiq_state_t s;
    rigiq_init(&s, rigiq_decode_cfg(1023), 100);
    uint16_t hang = s.cfg.hang_ticks;

    CHECK(rigiq_step(&s, false, 100) == RIGIQ_SEL_NONE);
    CHECK(rigiq_step(&s, false, (uint16_t)(100 + hang - 1)) == RIGIQ_SEL_NONE);
    CHECK(rigiq_step(&s, false, (uint16_t)(100 + hang)) == RIGIQ_SEL_TAP);
}

static void test_tx_isolates_and_hang_counts_from_end(void)
{
    rigiq_state_t s;
    rigiq_init(&s, rigiq_decode_cfg(409), 0); /* RXANT, 30 ms */
    uint16_t hang = s.cfg.hang_ticks;

    CHECK(rigiq_step(&s, false, 1000) == RIGIQ_SEL_RXANT);
    /* Long TX: isolated throughout. */
    uint16_t last = 0;
    for (uint16_t t = 2000; t < 9000; t += 7) {
        CHECK(rigiq_step(&s, true, t) == RIGIQ_SEL_NONE);
        last = t;
    }
    /* Hang counted from the last TX sample. */
    CHECK(rigiq_step(&s, false, (uint16_t)(last + hang - 1)) == RIGIQ_SEL_NONE);
    CHECK(rigiq_step(&s, false, (uint16_t)(last + hang)) == RIGIQ_SEL_RXANT);
}

static void test_no_glitch_on_tick_wrap(void)
{
    rigiq_state_t s;
    rigiq_init(&s, rigiq_decode_cfg(1023), 0);
    uint16_t t = 0;

    CHECK(rigiq_step(&s, false, 300) == RIGIQ_SEL_TAP);
    /* Three full wraps of the 16-bit tick with no TX: must stay connected. */
    for (uint32_t i = 300; i < 3u * 65536u; i += 13) {
        t = (uint16_t)i;
        if (rigiq_step(&s, false, t) != RIGIQ_SEL_TAP) {
            CHECK(0 && "disconnected during quiet RX");
            break;
        }
    }
}

static void test_tx_across_wrap(void)
{
    rigiq_state_t s;
    rigiq_init(&s, rigiq_decode_cfg(1023), 0);
    uint16_t hang = s.cfg.hang_ticks;

    CHECK(rigiq_step(&s, true, 65530) == RIGIQ_SEL_NONE);
    CHECK(rigiq_step(&s, false, (uint16_t)(65530 + hang - 1)) == RIGIQ_SEL_NONE);
    CHECK(rigiq_step(&s, false, (uint16_t)(65530 + hang)) == RIGIQ_SEL_TAP);
}

int main(void)
{
    test_cfg_decode();
    test_boot_waits_hang();
    test_tx_isolates_and_hang_counts_from_end();
    test_no_glitch_on_tick_wrap();
    test_tx_across_wrap();

    if (failures) {
        printf("%d check(s) failed\n", failures);
        return EXIT_FAILURE;
    }
    printf("all tests passed\n");
    return EXIT_SUCCESS;
}
