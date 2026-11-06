/* Host unit tests for rigiq_cmd.c (protocol parser, software TX, status policy,
 * ADC averaging): cc -I../src test_cmd.c ../src/rigiq_cmd.c ../src/rigiq_logic.c */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "rigiq_cmd.h"
#include "rigiq_logic.h"

static int failures;

#define CHECK(cond)                                                \
    do {                                                           \
        if (!(cond)) {                                             \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            failures++;                                            \
        }                                                          \
    } while (0)

#define CHECK_STR(got, want)                                                        \
    do {                                                                            \
        if (strcmp((got), (want)) != 0) {                                           \
            printf("FAIL %s:%d: got \"%s\" want \"%s\"\n", __FILE__, __LINE__, (got), (want)); \
            failures++;                                                             \
        }                                                                           \
    } while (0)

/* ---- test harness around the parser ---- */

typedef struct {
    rigiq_cmd_t p;
    rigiq_ctl_t ctl;
    bool want_status;
    char out[512]; /* all replies concatenated */
} dev_t_;

static void dev_init(dev_t_ *d)
{
    rigiq_cmd_init(&d->p);
    rigiq_ctl_init(&d->ctl, 200);
    d->want_status = false;
    d->out[0] = '\0';
}

/* Feed a string (bytes as given, including any terminators). */
static void dev_send_at(dev_t_ *d, const char *s, size_t n, uint16_t now)
{
    for (size_t i = 0; i < n; i++) {
        char reply[RIGIQ_REPLY_MAX];
        size_t len = rigiq_cmd_feed(&d->p, &d->ctl, (uint8_t)s[i], now, reply, sizeof reply,
                                    &d->want_status);
        CHECK(len < sizeof reply);
        if (len) {
            size_t base = strlen(d->out);
            CHECK(base + len < sizeof d->out);
            memcpy(d->out + base, reply, len);
            d->out[base + len] = '\0';
        }
    }
}

static void dev_send(dev_t_ *d, const char *s)
{
    dev_send_at(d, s, strlen(s), 0);
}

/* Send a command line, return everything it produced; resets the capture. */
static const char *dev_cmd(dev_t_ *d, const char *line)
{
    d->out[0] = '\0';
    dev_send(d, line);
    dev_send(d, "\n");
    return d->out;
}

/* ---- status formatting ---- */

static void test_format_status(void)
{
    char buf[RIGIQ_REPLY_MAX];
    rigiq_status_t s = {false, false, RIGIQ_SEL_NONE, 200, 0};

    CHECK(rigiq_format_status(buf, sizeof buf, &s) == strlen(buf));
    CHECK_STR(buf, "ST tx=0 swtx=0 sel=NONE hang=200 fwd=0\n");

    s = (rigiq_status_t){true, true, RIGIQ_SEL_TAP, 30, 1234};
    rigiq_format_status(buf, sizeof buf, &s);
    CHECK_STR(buf, "ST tx=1 swtx=1 sel=TAP hang=30 fwd=1234\n");

    s = (rigiq_status_t){false, true, RIGIQ_SEL_RXANT, 2000, 4095};
    rigiq_format_status(buf, sizeof buf, &s);
    CHECK_STR(buf, "ST tx=0 swtx=1 sel=RXANT hang=2000 fwd=4095\n");

    /* The longest possible line fits RIGIQ_REPLY_MAX with room to spare. */
    CHECK(strlen(buf) < RIGIQ_REPLY_MAX);

    /* Too small a buffer is reported, never overrun. */
    char small[10];
    memset(small, 'x', sizeof small);
    CHECK(rigiq_format_status(small, 10, &s) == 0);
}

/* ---- parser: basic commands ---- */

static void test_ver(void)
{
    dev_t_ d;
    dev_init(&d);
    const char *r = dev_cmd(&d, "VER");

    CHECK(strncmp(r, "OK rig-iq fw " RIGIQ_FW_VERSION " ", strlen("OK rig-iq fw " RIGIQ_FW_VERSION " ")) == 0);
    CHECK(strstr(r, RIGIQ_FW_DATE) != NULL);
    CHECK(r[strlen(r) - 1] == '\n');
    CHECK(strchr(r, '\n') == r + strlen(r) - 1); /* exactly one line */
    CHECK(!d.want_status);
}

static void test_get(void)
{
    dev_t_ d;
    dev_init(&d);
    const char *r = dev_cmd(&d, "GET");

    CHECK_STR(r, "");        /* the status line itself is produced by the caller */
    CHECK(d.want_status);
}

static void test_case_and_whitespace(void)
{
    dev_t_ d;
    dev_init(&d);

    CHECK_STR(dev_cmd(&d, "tx 1"), "OK TX 1\n");
    CHECK_STR(dev_cmd(&d, "Tx 0"), "OK TX 0\n");
    CHECK_STR(dev_cmd(&d, "  TX \t 1  "), "OK TX 1\n");
    CHECK_STR(dev_cmd(&d, "hAnG 55"), "OK HANG 55\n");
    CHECK_STR(dev_cmd(&d, "hang"), "OK HANG 55\n");
    CHECK(strncmp(dev_cmd(&d, "vEr"), "OK rig-iq fw ", 13) == 0);
    d.want_status = false;
    dev_cmd(&d, "gEt");
    CHECK(d.want_status);
}

static void test_line_endings(void)
{
    dev_t_ d;
    dev_init(&d);

    /* CR (what a terminal sends for Enter), LF, CRLF; blank lines are silent. */
    d.out[0] = '\0';
    dev_send(&d, "TX 1\r");
    CHECK_STR(d.out, "OK TX 1\n");
    d.out[0] = '\0';
    dev_send(&d, "TX 0\r\n");
    CHECK_STR(d.out, "OK TX 0\n");
    d.out[0] = '\0';
    dev_send(&d, "\n\r\n\n   \n");
    CHECK_STR(d.out, "");
    /* Two commands in one chunk. */
    d.out[0] = '\0';
    dev_send(&d, "HANG\nTX 1\n");
    CHECK_STR(d.out, "OK HANG 200\nOK TX 1\n");
    /* A command split over several chunks. */
    d.out[0] = '\0';
    dev_send(&d, "HA");
    dev_send(&d, "NG 1");
    dev_send(&d, "00");
    CHECK_STR(d.out, "");
    dev_send(&d, "\n");
    CHECK_STR(d.out, "OK HANG 100\n");
}

static void test_unknown_and_args(void)
{
    dev_t_ d;
    dev_init(&d);

    CHECK_STR(dev_cmd(&d, "FOO"), "ERR unknown\n");
    CHECK_STR(dev_cmd(&d, "TXX 1"), "ERR unknown\n");
    CHECK_STR(dev_cmd(&d, "T"), "ERR unknown\n");
    CHECK_STR(dev_cmd(&d, "ST tx=0"), "ERR unknown\n");
    CHECK_STR(dev_cmd(&d, "OK"), "ERR unknown\n");
    CHECK_STR(dev_cmd(&d, "\x01\x02\xff"), "ERR unknown\n");

    CHECK_STR(dev_cmd(&d, "TX"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "TX 2"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "TX 01"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "TX on"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "TX 1 1"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "TX -1"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "VER 1"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "GET now"), "ERR arg\n");
    CHECK(!d.want_status);
    CHECK_STR(dev_cmd(&d, "HANG abc"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "HANG 12x"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "HANG -5"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "HANG +50"), "ERR arg\n");
    CHECK_STR(dev_cmd(&d, "HANG 50 60"), "ERR arg\n");
    CHECK(!d.ctl.swtx);
    CHECK(d.ctl.hang_ms == 200); /* nothing above changed the state */
}

static void test_hang_range(void)
{
    dev_t_ d;
    dev_init(&d);

    CHECK_STR(dev_cmd(&d, "HANG 10"), "OK HANG 10\n");
    CHECK(d.ctl.hang_ms == 10);
    CHECK_STR(dev_cmd(&d, "HANG 2000"), "OK HANG 2000\n");
    CHECK(d.ctl.hang_ms == 2000);
    CHECK_STR(dev_cmd(&d, "HANG 9"), "ERR range\n");
    CHECK_STR(dev_cmd(&d, "HANG 0"), "ERR range\n");
    CHECK_STR(dev_cmd(&d, "HANG 2001"), "ERR range\n");
    CHECK_STR(dev_cmd(&d, "HANG 99999"), "ERR range\n");
    CHECK_STR(dev_cmd(&d, "HANG 123456789012345678901234567890"), "ERR range\n");
    CHECK(d.ctl.hang_ms == 2000); /* rejected values leave it alone */
    CHECK_STR(dev_cmd(&d, "HANG 0100"), "OK HANG 100\n");
    CHECK_STR(dev_cmd(&d, "HANG"), "OK HANG 100\n");
}

static void test_default_hang(void)
{
    CHECK(rigiq_default_hang_ms(false) == 200);
    CHECK(rigiq_default_hang_ms(true) == 30);
}

/* ---- parser: over-long lines and lost data ---- */

static void test_long_lines(void)
{
    dev_t_ d;
    dev_init(&d);
    char line[400];

    /* Exactly the longest accepted line (47 chars) is parsed normally. */
    memset(line, ' ', sizeof line);
    memcpy(line, "TX 1", 4);
    line[RIGIQ_CMD_LINE_MAX - 1] = '\0';
    CHECK_STR(dev_cmd(&d, line), "OK TX 1\n");

    /* One char more is discarded, with a single error reply. */
    d.ctl.swtx = false;
    memset(line, ' ', sizeof line);
    memcpy(line, "TX 1", 4);
    line[RIGIQ_CMD_LINE_MAX] = '\0';
    CHECK_STR(dev_cmd(&d, line), "ERR long\n");
    CHECK(!d.ctl.swtx); /* the command inside was NOT executed */

    /* A very long garbage line, then the parser recovers on the next line. */
    memset(line, 'A', sizeof line - 1);
    line[sizeof line - 1] = '\0';
    CHECK_STR(dev_cmd(&d, line), "ERR long\n");
    CHECK_STR(dev_cmd(&d, "TX 1"), "OK TX 1\n");

    /* A long line that starts with a valid command is still not executed. */
    d.ctl.swtx = false;
    memset(line, 'x', sizeof line - 1);
    memcpy(line, "TX 1 ", 5);
    line[sizeof line - 1] = '\0';
    CHECK_STR(dev_cmd(&d, line), "ERR long\n");
    CHECK(!d.ctl.swtx);

    /* Endless data without a terminator never overruns the buffer. */
    d.out[0] = '\0';
    for (int i = 0; i < 100000; i++) {
        dev_send(&d, "z");
    }
    CHECK_STR(d.out, "");
    CHECK_STR(dev_cmd(&d, ""), "ERR long\n");
    CHECK_STR(dev_cmd(&d, "GET"), "");
    CHECK(d.want_status);
}

static void test_nul_means_lost_data(void)
{
    dev_t_ d;
    dev_init(&d);

    /* "TX 1" with a gap in the middle: must not become a different command. */
    d.out[0] = '\0';
    dev_send_at(&d, "HANG 1", 6, 0);
    dev_send_at(&d, "\0", 1, 0);
    dev_send_at(&d, "00\n", 3, 0);
    CHECK_STR(d.out, "ERR long\n");
    CHECK(d.ctl.hang_ms == 200);

    /* Next line is fine again. */
    CHECK_STR(dev_cmd(&d, "HANG 100"), "OK HANG 100\n");

    /* Gap right at a line boundary: the following (complete) line is lost with
     * an error, the one after it works. */
    d.out[0] = '\0';
    dev_send_at(&d, "\0TX 1\n", 6, 0);
    CHECK_STR(d.out, "ERR long\n");
    CHECK(!d.ctl.swtx);
    CHECK_STR(dev_cmd(&d, "TX 1"), "OK TX 1\n");
}

/* ---- software TX: expiry with simulated ticks ---- */

#define TO_TICKS RIGIQ_MS_TO_TICKS(RIGIQ_SWTX_TIMEOUT_MS) /* 2048 */

static void test_swtx_expiry(void)
{
    rigiq_ctl_t c;
    rigiq_ctl_init(&c, 200);

    CHECK(TO_TICKS == 2048);
    CHECK(!rigiq_ctl_swtx_active(&c, 0));

    /* TX 1 at tick 5000. */
    dev_t_ d;
    dev_init(&d);
    dev_send_at(&d, "TX 1\n", 5, 5000);
    CHECK(d.ctl.swtx);

    CHECK(rigiq_ctl_swtx_active(&d.ctl, 5000));
    CHECK(rigiq_ctl_swtx_active(&d.ctl, 5000 + 1000));
    CHECK(rigiq_ctl_swtx_active(&d.ctl, 5000 + TO_TICKS - 1)); /* 1 tick before 2 s */
    CHECK(!rigiq_ctl_swtx_active(&d.ctl, 5000 + TO_TICKS));    /* expired */
    CHECK(!d.ctl.swtx);
    CHECK(!rigiq_ctl_swtx_active(&d.ctl, 5000 + TO_TICKS + 1)); /* and it stays off */
    CHECK(!rigiq_ctl_swtx_active(&d.ctl, 5000 + 3 * TO_TICKS));
}

static void test_swtx_refresh_extends(void)
{
    dev_t_ d;
    dev_init(&d);
    uint16_t t = 100;

    dev_send_at(&d, "TX 1\n", 5, t);
    /* The host refreshes every 900 ticks (< 1 s): stays asserted for 30 s. */
    for (int i = 0; i < 33; i++) {
        t = (uint16_t)(t + 900);
        CHECK(rigiq_ctl_swtx_active(&d.ctl, t));
        dev_send_at(&d, "TX 1\n", 5, t);
    }
    /* Last refresh at t; it must expire exactly 2048 ticks later, not earlier. */
    CHECK(rigiq_ctl_swtx_active(&d.ctl, (uint16_t)(t + TO_TICKS - 1)));
    CHECK(!rigiq_ctl_swtx_active(&d.ctl, (uint16_t)(t + TO_TICKS)));
}

static void test_swtx_tick_wrap(void)
{
    dev_t_ d;
    dev_init(&d);

    /* TX 1 just before the 16-bit tick wraps. */
    dev_send_at(&d, "TX 1\n", 5, 65000);
    CHECK(rigiq_ctl_swtx_active(&d.ctl, 65535));
    CHECK(rigiq_ctl_swtx_active(&d.ctl, 10));
    CHECK(rigiq_ctl_swtx_active(&d.ctl, (uint16_t)(65000 + TO_TICKS - 1)));
    CHECK(!rigiq_ctl_swtx_active(&d.ctl, (uint16_t)(65000 + TO_TICKS)));
}

static void test_swtx_explicit_off(void)
{
    dev_t_ d;
    dev_init(&d);

    dev_send_at(&d, "TX 1\n", 5, 100);
    CHECK(rigiq_ctl_swtx_active(&d.ctl, 200));
    dev_send_at(&d, "TX 0\n", 5, 300);
    CHECK(!rigiq_ctl_swtx_active(&d.ctl, 301));
    /* An old timestamp must not resurrect it. */
    CHECK(!rigiq_ctl_swtx_active(&d.ctl, 400));
}

/* ---- software TX through the control logic, as main() combines them ---- */

/* One control pass exactly as in main(): sw TX OR hardware TX into rigiq_step(). */
static rigiq_sel_t control_pass(rigiq_state_t *st, rigiq_ctl_t *ctl, bool hw_tx, uint16_t now)
{
    bool sw = rigiq_ctl_swtx_active(ctl, now);
    return rigiq_step(st, hw_tx || sw, now);
}

static void test_swtx_isolates_and_hang_follows(void)
{
    rigiq_state_t st;
    rigiq_ctl_t ctl;
    rigiq_init(&st, rigiq_make_cfg(false, false), 0); /* TAP, 200 ms */
    rigiq_ctl_init(&ctl, 200);
    uint16_t hang = st.cfg.hang_ticks;

    /* Quiet receive: connected. */
    CHECK(control_pass(&st, &ctl, false, 1000) == RIGIQ_SEL_TAP);

    /* Host says TX 1 at tick 2000 (no hardware TX at all). */
    ctl.swtx = true;
    ctl.swtx_tick = 2000;
    uint16_t last = 2000;
    for (uint16_t t = 2000; t < 2000 + TO_TICKS; t++) {
        CHECK(control_pass(&st, &ctl, false, t) == RIGIQ_SEL_NONE);
        last = t;
    }
    CHECK(last == 2000 + TO_TICKS - 1);

    /* Expired without refresh: the normal hang applies from the last tick of
     * assertion, then the SDR is reconnected. */
    uint16_t t_exp = 2000 + TO_TICKS;
    CHECK(!rigiq_ctl_swtx_active(&ctl, t_exp));
    CHECK(control_pass(&st, &ctl, false, t_exp) == RIGIQ_SEL_NONE);
    CHECK(control_pass(&st, &ctl, false, (uint16_t)(last + hang - 1)) == RIGIQ_SEL_NONE);
    CHECK(control_pass(&st, &ctl, false, (uint16_t)(last + hang)) == RIGIQ_SEL_TAP);
}

static void test_swtx_release_applies_hang(void)
{
    rigiq_state_t st;
    rigiq_ctl_t ctl;
    rigiq_init(&st, rigiq_make_cfg(true, true), 0); /* RXANT, 30 ms */
    rigiq_ctl_init(&ctl, 30);
    uint16_t hang = st.cfg.hang_ticks;

    CHECK(control_pass(&st, &ctl, false, 500) == RIGIQ_SEL_RXANT);
    ctl.swtx = true;
    ctl.swtx_tick = 600;
    /* The real loop passes every tick or faster; model one pass per tick. */
    for (uint16_t t = 600; t < 700; t++) {
        CHECK(control_pass(&st, &ctl, false, t) == RIGIQ_SEL_NONE);
    }
    ctl.swtx = false; /* TX 0 arrives at tick 700; last assertion was tick 699 */
    CHECK(control_pass(&st, &ctl, false, 700) == RIGIQ_SEL_NONE);
    CHECK(control_pass(&st, &ctl, false, (uint16_t)(699 + hang - 1)) == RIGIQ_SEL_NONE);
    CHECK(control_pass(&st, &ctl, false, (uint16_t)(699 + hang)) == RIGIQ_SEL_RXANT);
}

static void test_hardware_tx_always_wins(void)
{
    rigiq_state_t st;
    rigiq_ctl_t ctl;
    rigiq_init(&st, rigiq_make_cfg(false, false), 0);
    rigiq_ctl_init(&ctl, 200);

    /* Software TX never asserted, expired or explicitly released: hardware TX
     * still isolates in every case. */
    CHECK(control_pass(&st, &ctl, false, 1000) == RIGIQ_SEL_TAP);
    CHECK(control_pass(&st, &ctl, true, 1001) == RIGIQ_SEL_NONE);

    ctl.swtx = true;
    ctl.swtx_tick = 2000;
    CHECK(control_pass(&st, &ctl, true, 2000) == RIGIQ_SEL_NONE); /* both */
    CHECK(control_pass(&st, &ctl, true, (uint16_t)(2000 + TO_TICKS + 5)) == RIGIQ_SEL_NONE); /* sw expired */
    ctl.swtx = false;
    CHECK(control_pass(&st, &ctl, true, 6000) == RIGIQ_SEL_NONE); /* sw released */

    /* While either source says TX, whatever the sequence, the result is
     * NONE; never TAP/RXANT. Exhaustive over a short pattern. */
    rigiq_init(&st, rigiq_make_cfg(false, true), 0);
    rigiq_ctl_init(&ctl, 200);
    CHECK(control_pass(&st, &ctl, false, 500) == RIGIQ_SEL_RXANT);
    for (unsigned pat = 0; pat < 256; pat++) {
        bool hw = pat & 1u, sw = (pat >> 1) & 1u;
        ctl.swtx = sw;
        ctl.swtx_tick = (uint16_t)(pat * 7u);
        rigiq_sel_t r = control_pass(&st, &ctl, hw, (uint16_t)(pat * 7u));
        if (hw || sw) {
            CHECK(r == RIGIQ_SEL_NONE);
        }
    }
}

static void test_runtime_hang_changes_reconnect_time(void)
{
    rigiq_state_t st;
    rigiq_ctl_t ctl;
    dev_t_ d;

    rigiq_init(&st, rigiq_make_cfg(false, false), 0); /* TAP, 200 ms default */
    dev_init(&d);
    ctl = d.ctl;

    CHECK(control_pass(&st, &ctl, false, 1000) == RIGIQ_SEL_TAP);

    /* HANG 50 as main() applies it. */
    dev_cmd(&d, "HANG 50");
    CHECK(d.ctl.hang_ms == 50);
    st.cfg.hang_ticks = RIGIQ_MS_TO_TICKS(d.ctl.hang_ms);
    CHECK(st.cfg.hang_ticks == 52); /* 50 ms at 1024 Hz, rounded up */

    CHECK(control_pass(&st, &d.ctl, true, 2000) == RIGIQ_SEL_NONE);
    CHECK(control_pass(&st, &d.ctl, false, 2000 + 51) == RIGIQ_SEL_NONE);
    CHECK(control_pass(&st, &d.ctl, false, 2000 + 52) == RIGIQ_SEL_TAP);

    /* Extremes map to the tick counts the 16-bit logic can hold. */
    CHECK(RIGIQ_MS_TO_TICKS(RIGIQ_HANG_MIN_MS) == 11);
    CHECK(RIGIQ_MS_TO_TICKS(RIGIQ_HANG_MAX_MS) == 2048);
}

/* ---- unsolicited status policy ---- */

static void test_report_policy(void)
{
    rigiq_report_t r;
    rigiq_status_t s = {false, false, RIGIQ_SEL_TAP, 200, 100};
    const uint16_t second = RIGIQ_MS_TO_TICKS(RIGIQ_STATUS_PERIOD_MS);

    CHECK(second == 1024);
    rigiq_report_init(&r);
    CHECK(rigiq_report_due(&r, &s, 0)); /* nothing sent yet */
    rigiq_report_sent(&r, &s, 0);

    CHECK(!rigiq_report_due(&r, &s, 1));
    CHECK(!rigiq_report_due(&r, &s, second - 1));
    CHECK(rigiq_report_due(&r, &s, second)); /* once per second */
    rigiq_report_sent(&r, &s, second);
    CHECK(!rigiq_report_due(&r, &s, second + 10));

    /* fwd alone is not a state change, however big the swing. */
    rigiq_status_t f = s;
    f.fwd = 4000;
    CHECK(!rigiq_report_due(&r, &f, second + 10));

    /* Each state field triggers immediately. */
    rigiq_status_t c;
    c = s; c.tx = true;
    CHECK(rigiq_report_due(&r, &c, second + 10));
    c = s; c.swtx = true;
    CHECK(rigiq_report_due(&r, &c, second + 10));
    c = s; c.sel = RIGIQ_SEL_NONE;
    CHECK(rigiq_report_due(&r, &c, second + 10));
    c = s; c.hang_ms = 30;
    CHECK(rigiq_report_due(&r, &c, second + 10));

    /* Due-checks do not modify the record; only "sent" does. */
    CHECK(rigiq_report_due(&r, &c, second + 11));
    rigiq_report_sent(&r, &c, second + 11);
    CHECK(!rigiq_report_due(&r, &c, second + 12));
    /* The period restarts from the line that was sent (also for GET). */
    CHECK(!rigiq_report_due(&r, &c, (uint16_t)(second + 11 + second - 1)));
    CHECK(rigiq_report_due(&r, &c, (uint16_t)(second + 11 + second)));

    /* Across the tick wrap. */
    rigiq_report_sent(&r, &c, 65000);
    CHECK(!rigiq_report_due(&r, &c, (uint16_t)(65000 + second - 1)));
    CHECK(rigiq_report_due(&r, &c, (uint16_t)(65000 + second)));

    /* A host that (re)connects gets a line at once. */
    rigiq_report_init(&r);
    CHECK(rigiq_report_due(&r, &c, 12345));
}

static void test_report_idle_one_per_second(void)
{
    /* Simulate 10 s of a 1 kHz control loop with a noisy ADC and no state
     * changes: exactly one line per second, never one per sample. */
    rigiq_report_t r;
    rigiq_status_t s = {false, false, RIGIQ_SEL_TAP, 200, 0};
    unsigned lines = 0;

    rigiq_report_init(&r);
    for (uint32_t t = 0; t < 10u * 1024u; t++) {
        s.fwd = (uint16_t)((t * 37u) % 4096u);
        if (rigiq_report_due(&r, &s, (uint16_t)t)) {
            rigiq_report_sent(&r, &s, (uint16_t)t);
            lines++;
        }
    }
    CHECK(lines == 10); /* t=0, 1024, ... 9216 */
}

/* ---- ADC averaging ---- */

static void test_avg(void)
{
    rigiq_avg_t a;

    rigiq_avg_init(&a);
    CHECK(rigiq_avg_get(&a) == 0);

    rigiq_avg_push(&a, 100);
    CHECK(rigiq_avg_get(&a) == 100);
    rigiq_avg_push(&a, 201);
    CHECK(rigiq_avg_get(&a) == 151); /* (301 + 1) / 2 rounded */

    /* Fill the window with a constant: the average is exactly that. */
    for (unsigned i = 0; i < RIGIQ_AVG_N; i++) {
        rigiq_avg_push(&a, 1000);
    }
    CHECK(rigiq_avg_get(&a) == 1000);

    /* Window slides: after N pushes of a new level, old ones are gone. */
    for (unsigned i = 0; i < RIGIQ_AVG_N / 2; i++) {
        rigiq_avg_push(&a, 2000);
    }
    CHECK(rigiq_avg_get(&a) == 1500);
    for (unsigned i = 0; i < RIGIQ_AVG_N / 2; i++) {
        rigiq_avg_push(&a, 2000);
    }
    CHECK(rigiq_avg_get(&a) == 2000);

    /* Full scale, and clamping of out-of-range raw values. */
    for (unsigned i = 0; i < RIGIQ_AVG_N; i++) {
        rigiq_avg_push(&a, 4095);
    }
    CHECK(rigiq_avg_get(&a) == 4095);
    for (unsigned i = 0; i < RIGIQ_AVG_N; i++) {
        rigiq_avg_push(&a, 0xFFFF);
    }
    CHECK(rigiq_avg_get(&a) == 4095);
    for (unsigned i = 0; i < RIGIQ_AVG_N; i++) {
        rigiq_avg_push(&a, 0);
    }
    CHECK(rigiq_avg_get(&a) == 0);

    /* Long run: sum bookkeeping stays exact (compare to a brute-force mean). */
    uint16_t hist[RIGIQ_AVG_N] = {0};
    for (uint32_t i = 0; i < 100000; i++) {
        uint16_t v = (uint16_t)((i * 2654435761u) >> 20) & 0x0FFFu;
        rigiq_avg_push(&a, v);
        hist[i % RIGIQ_AVG_N] = v;
    }
    uint32_t sum = 0;
    for (unsigned i = 0; i < RIGIQ_AVG_N; i++) {
        sum += hist[i];
    }
    CHECK(rigiq_avg_get(&a) == (uint16_t)((sum + RIGIQ_AVG_N / 2) / RIGIQ_AVG_N));
}

int main(void)
{
    test_format_status();
    test_ver();
    test_get();
    test_case_and_whitespace();
    test_line_endings();
    test_unknown_and_args();
    test_hang_range();
    test_default_hang();
    test_long_lines();
    test_nul_means_lost_data();
    test_swtx_expiry();
    test_swtx_refresh_extends();
    test_swtx_tick_wrap();
    test_swtx_explicit_off();
    test_swtx_isolates_and_hang_follows();
    test_swtx_release_applies_hang();
    test_hardware_tx_always_wins();
    test_runtime_hang_changes_reconnect_time();
    test_report_policy();
    test_report_idle_one_per_second();
    test_avg();

    if (failures) {
        printf("%d check(s) failed\n", failures);
        return EXIT_FAILURE;
    }
    printf("all command tests passed\n");
    return EXIT_SUCCESS;
}
