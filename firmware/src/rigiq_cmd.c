#include "rigiq_cmd.h"

/* ---- Runtime control state ---- */

uint16_t rigiq_default_hang_ms(bool cw_hang)
{
    return (uint16_t)(cw_hang ? RIGIQ_HANG_SHORT_MS : RIGIQ_HANG_LONG_MS);
}

void rigiq_ctl_init(rigiq_ctl_t *c, uint16_t default_hang_ms)
{
    c->swtx = false;
    c->swtx_tick = 0;
    c->hang_ms = default_hang_ms;
}

bool rigiq_ctl_swtx_active(rigiq_ctl_t *c, uint16_t now)
{
    if (c->swtx && (uint16_t)(now - c->swtx_tick) >= RIGIQ_MS_TO_TICKS(RIGIQ_SWTX_TIMEOUT_MS)) {
        c->swtx = false; /* host stopped refreshing: fall back to hardware TX only */
    }
    return c->swtx;
}

/* ---- Tiny bounded string writer (no libc) ---- */

typedef struct {
    char *p;
    size_t cap;
    size_t len;
    bool ovf;
} wbuf_t;

static void w_char(wbuf_t *w, char c)
{
    if (w->len < w->cap) {
        w->p[w->len] = c;
    } else {
        w->ovf = true;
    }
    w->len++;
}

static void w_str(wbuf_t *w, const char *s)
{
    while (*s) {
        w_char(w, *s++);
    }
}

static void w_u(wbuf_t *w, uint32_t v)
{
    char tmp[10];
    unsigned n = 0;

    do {
        tmp[n++] = (char)('0' + v % 10u);
        v /= 10u;
    } while (v);
    while (n) {
        w_char(w, tmp[--n]);
    }
}

/* Finish: NUL-terminate when there is room, return the length (0 on overflow,
 * including when the terminator would not fit). */
static size_t w_done(wbuf_t *w)
{
    if (w->ovf || w->len >= w->cap) {
        if (w->cap) {
            w->p[0] = '\0';
        }
        return 0u;
    }
    w->p[w->len] = '\0';
    return w->len;
}

/* ---- Status ---- */

static const char *sel_name(rigiq_sel_t s)
{
    switch (s) {
    case RIGIQ_SEL_TAP:
        return "TAP";
    case RIGIQ_SEL_RXANT:
        return "RXANT";
    case RIGIQ_SEL_NONE:
    default:
        return "NONE";
    }
}

size_t rigiq_format_status(char *buf, size_t cap, const rigiq_status_t *st)
{
    wbuf_t w = {buf, cap, 0, false};

    w_str(&w, "ST tx=");
    w_u(&w, st->tx ? 1u : 0u);
    w_str(&w, " swtx=");
    w_u(&w, st->swtx ? 1u : 0u);
    w_str(&w, " sel=");
    w_str(&w, sel_name(st->sel));
    w_str(&w, " hang=");
    w_u(&w, st->hang_ms);
    w_str(&w, " fwd=");
    w_u(&w, st->fwd);
    w_str(&w, RIGIQ_EOL);
    return w_done(&w);
}

/* ---- Unsolicited status policy ---- */

void rigiq_report_init(rigiq_report_t *r)
{
    r->valid = false;
    r->last_tick = 0;
    r->last.tx = false;
    r->last.swtx = false;
    r->last.sel = RIGIQ_SEL_NONE;
    r->last.hang_ms = 0;
    r->last.fwd = 0;
}

bool rigiq_report_due(const rigiq_report_t *r, const rigiq_status_t *cur, uint16_t now)
{
    if (!r->valid) {
        return true;
    }
    if (cur->tx != r->last.tx || cur->swtx != r->last.swtx || cur->sel != r->last.sel ||
        cur->hang_ms != r->last.hang_ms) {
        return true; /* fwd alone is deliberately not a state change */
    }
    return (uint16_t)(now - r->last_tick) >= RIGIQ_MS_TO_TICKS(RIGIQ_STATUS_PERIOD_MS);
}

void rigiq_report_sent(rigiq_report_t *r, const rigiq_status_t *cur, uint16_t now)
{
    r->last = *cur;
    r->last_tick = now;
    r->valid = true;
}

/* ---- ADC averaging ---- */

void rigiq_avg_init(rigiq_avg_t *a)
{
    for (unsigned i = 0; i < RIGIQ_AVG_N; i++) {
        a->buf[i] = 0;
    }
    a->idx = 0;
    a->count = 0;
    a->sum = 0;
}

void rigiq_avg_push(rigiq_avg_t *a, uint16_t raw)
{
    if (raw > 4095u) {
        raw = 4095u;
    }
    if (a->count == RIGIQ_AVG_N) {
        a->sum -= a->buf[a->idx];
    } else {
        a->count++;
    }
    a->buf[a->idx] = raw;
    a->sum += raw;
    a->idx = (uint8_t)((a->idx + 1u) % RIGIQ_AVG_N);
}

uint16_t rigiq_avg_get(const rigiq_avg_t *a)
{
    if (a->count == 0) {
        return 0;
    }
    return (uint16_t)((a->sum + a->count / 2u) / a->count);
}

/* ---- Line parser ---- */

void rigiq_cmd_init(rigiq_cmd_t *p)
{
    p->len = 0;
    p->overflow = false;
}

static char lower(char c)
{
    return (c >= 'A' && c <= 'Z') ? (char)(c + ('a' - 'A')) : c;
}

/* Case-insensitive compare of token t with the lower-case literal lit. */
static bool tok_is(const char *t, const char *lit)
{
    while (*lit) {
        if (lower(*t) != *lit) {
            return false;
        }
        t++;
        lit++;
    }
    return *t == '\0';
}

/* Plain decimal digits only. Saturates at 99999 so callers can range-check. */
static bool parse_dec(const char *s, uint32_t *v)
{
    uint32_t x = 0;

    if (*s == '\0') {
        return false;
    }
    for (; *s; s++) {
        if (*s < '0' || *s > '9') {
            return false;
        }
        if (x < 99999u) {
            x = x * 10u + (uint32_t)(*s - '0');
        }
    }
    *v = x > 99999u ? 99999u : x;
    return true;
}

static size_t reply_str(char *out, size_t cap, const char *a)
{
    wbuf_t w = {out, cap, 0, false};
    w_str(&w, a);
    w_str(&w, RIGIQ_EOL);
    return w_done(&w);
}

static size_t reply_hang(char *out, size_t cap, uint16_t ms)
{
    wbuf_t w = {out, cap, 0, false};
    w_str(&w, "OK HANG ");
    w_u(&w, ms);
    w_str(&w, RIGIQ_EOL);
    return w_done(&w);
}

/* Execute one complete, NUL-terminated line. Modifies line (tokenizes in place). */
static size_t execute(char *line, rigiq_ctl_t *ctl, uint16_t now, char *out, size_t cap,
                      bool *want_status)
{
    char *tok[3] = {0, 0, 0};
    unsigned ntok = 0;
    char *s = line;

    while (*s) {
        while (*s == ' ' || *s == '\t') {
            s++;
        }
        if (*s == '\0') {
            break;
        }
        if (ntok < 3) {
            tok[ntok] = s;
        }
        ntok++;
        while (*s && *s != ' ' && *s != '\t') {
            s++;
        }
        if (*s) {
            *s++ = '\0';
        }
    }
    if (ntok == 0) {
        return 0; /* blank line */
    }

    if (tok_is(tok[0], "ver")) {
        if (ntok != 1) {
            return reply_str(out, cap, "ERR arg");
        }
        wbuf_t w = {out, cap, 0, false};
        w_str(&w, "OK rig-iq fw " RIGIQ_FW_VERSION " " RIGIQ_FW_DATE RIGIQ_EOL);
        return w_done(&w);
    }
    if (tok_is(tok[0], "get")) {
        if (ntok != 1) {
            return reply_str(out, cap, "ERR arg");
        }
        *want_status = true;
        return 0;
    }
    if (tok_is(tok[0], "tx")) {
        if (ntok != 2) {
            return reply_str(out, cap, "ERR arg");
        }
        if (tok_is(tok[1], "1")) {
            ctl->swtx = true;
            ctl->swtx_tick = now;
            return reply_str(out, cap, "OK TX 1");
        }
        if (tok_is(tok[1], "0")) {
            ctl->swtx = false;
            return reply_str(out, cap, "OK TX 0");
        }
        return reply_str(out, cap, "ERR arg");
    }
    if (tok_is(tok[0], "hang")) {
        uint32_t v;

        if (ntok == 1) {
            return reply_hang(out, cap, ctl->hang_ms);
        }
        if (ntok != 2 || !parse_dec(tok[1], &v)) {
            return reply_str(out, cap, "ERR arg");
        }
        if (v < RIGIQ_HANG_MIN_MS || v > RIGIQ_HANG_MAX_MS) {
            return reply_str(out, cap, "ERR range");
        }
        ctl->hang_ms = (uint16_t)v;
        return reply_hang(out, cap, ctl->hang_ms);
    }
    return reply_str(out, cap, "ERR unknown");
}

size_t rigiq_cmd_feed(rigiq_cmd_t *p, rigiq_ctl_t *ctl, uint8_t ch, uint16_t now, char *out,
                      size_t cap, bool *want_status)
{
    if (ch == '\n' || ch == '\r') {
        size_t n = 0;

        if (p->overflow) {
            n = reply_str(out, cap, "ERR long");
        } else if (p->len != 0) {
            p->line[p->len] = '\0';
            n = execute(p->line, ctl, now, out, cap, want_status);
        }
        p->len = 0;
        p->overflow = false;
        return n;
    }
    if (ch == 0) {
        p->overflow = true; /* lost data in transport: do not trust this line */
        return 0;
    }
    if (p->overflow) {
        return 0;
    }
    if (p->len < RIGIQ_CMD_LINE_MAX - 1u) {
        p->line[p->len++] = (char)ch;
    } else {
        p->overflow = true;
    }
    return 0;
}
