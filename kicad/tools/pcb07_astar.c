/* A* kernel of pcb07_route.py (same costs and rules as described there), built on demand with cc. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

#define NL 3

typedef struct { double f, g; int s; } Node;

static Node *heap;
static int hlen, hcap;
static double *best;
static int *parent, *seen;
static int cap_states, gen;

static int less(const Node *a, const Node *b)
{
    if (a->f != b->f) return a->f < b->f;
    if (a->g != b->g) return a->g < b->g;
    return a->s < b->s;
}

static void push(double f, double g, int s)
{
    if (hlen == hcap) {
        hcap = hcap ? hcap * 2 : 1 << 16;
        heap = realloc(heap, (size_t)hcap * sizeof *heap);
        if (!heap) abort();
    }
    Node x = {f, g, s};
    int i = hlen++;
    while (i > 0 && less(&x, &heap[(i - 1) / 2])) {
        heap[i] = heap[(i - 1) / 2];
        i = (i - 1) / 2;
    }
    heap[i] = x;
}

static Node pop(void)
{
    Node top = heap[0], x = heap[--hlen];
    int i = 0;
    for (;;) {
        int c = 2 * i + 1;
        if (c >= hlen) break;
        if (c + 1 < hlen && less(&heap[c + 1], &heap[c])) c++;
        if (!less(&heap[c], &x)) break;
        heap[i] = heap[c];
        i = c;
    }
    heap[i] = x;
    return top;
}

/* returns the path length written to out (source first), 0 if there is no path, -1 if out is too small */
int astar(int nx, int n,
          int32_t *const *ft, int16_t *const *dt, int32_t *const *fv, int16_t *const *dv,
          const float *hist, uint8_t *const *deny, int nid,
          const int *src, int nsrc, const uint8_t *targets, const uint8_t *via_goal,
          const int *box, double weight, const double *layer_cost, double penalty, int limit,
          int *out, int outcap)
{
    const int states = n * NL;
    if (states > cap_states) {
        free(best); free(parent); free(seen);
        best = malloc((size_t)states * sizeof *best);
        parent = malloc((size_t)states * sizeof *parent);
        seen = calloc((size_t)states, sizeof *seen);
        if (!best || !parent || !seen) abort();
        cap_states = states;
        gen = 0;
    }
    gen++;
    hlen = 0;
    const int dstep[8] = {1, -1, nx, -nx, nx + 1, nx - 1, -nx + 1, -nx - 1};
    const double dcost[8] = {1.0, 1.0, 1.0, 1.0, 1.414, 1.414, 1.414, 1.414};

#define H(c) (box ? weight * hdist((c) % nx, (c) / nx, box) : 0.0)
#define GET(s) (seen[s] == gen ? best[s] : 1e18)
#define SET(s, g, p) do { seen[s] = gen; best[s] = (g); parent[s] = (p); } while (0)
    extern double hdist(int x, int y, const int *box);

    for (int i = 0; i < nsrc; i++) {
        int s = src[i];
        SET(s, 0.0, -1);
        push(H(s % n), 0.0, s);
    }
    int count = 0;
    while (hlen) {
        Node nd = pop();
        const int s = nd.s;
        const double g = nd.g;
        if (g > GET(s)) continue;
        const int l = s / n, c = s % n;

        /* may a via stand here, and at what extra cost */
        int via_ok = 1, busy = 0;
        for (int k = 0; k < NL; k++) {
            if (fv[k][c] != 0 && fv[k][c] != nid) via_ok = 0;
            if (dv[k][c]) busy = 1;
        }
        if (busy && penalty < 0) via_ok = 0;

        int hit = targets && targets[s];
        if (!hit && via_goal && via_ok && !busy && via_goal[c]) hit = 1;
        if (hit) {
            int len = 1;
            for (int t = s; parent[t] >= 0; t = parent[t]) len++;
            if (len > outcap) return -1;
            int t = s;
            for (int i = len - 1; i >= 0; i--) { out[i] = t; t = parent[t]; }
            return len;
        }
        if (++count > limit) return 0;
        const int x = c % nx;
        for (int k = 0; k < 8; k++) {
            const int d = dstep[k];
            const int c2 = c + d;
            if (c2 < 0 || c2 >= n || abs((c2 % nx) - x) > 1) continue;
            const int o = ft[l][c2];
            if (o != 0 && o != nid) continue;
            if (deny[l] && deny[l][c2]) continue;
            double cost = dcost[k];
            if (dt[l][c2]) {
                if (penalty < 0) continue;
                cost += penalty;
            }
            cost += hist[c2];                       /* negotiated congestion */
            const int s2 = c2 + l * n;
            double g2 = g + cost * layer_cost[l];
            if (parent[s] >= 0 && s - parent[s] != d) g2 += 0.2;     /* fewer corners */
            if (g2 < GET(s2)) {
                SET(s2, g2, s);
                push(g2 + H(c2), g2, s2);
            }
        }
        if (via_ok) {
            const double vc = (busy ? penalty * 3 : 0.0) + 3 * hist[c];
            for (int l2 = 0; l2 < NL; l2++) {
                if (l2 == l || (deny[l2] && deny[l2][c])) continue;
                const int s2 = c + l2 * n;
                const int o = ft[l2][c];
                if ((o == 0 || o == nid) && (penalty >= 0 || !dt[l2][c])) {
                    const double g2 = g + 14.0 + vc;
                    if (g2 < GET(s2)) {
                        SET(s2, g2, s);
                        push(g2 + H(c), g2, s2);
                    }
                }
            }
        }
    }
    return 0;
}

/* octile distance from (x, y) to the bounding box {x0, x1, y0, y1} of the targets */
double hdist(int x, int y, const int *box)
{
    int dx = box[0] - x > x - box[1] ? box[0] - x : x - box[1];
    int dy = box[2] - y > y - box[3] ? box[2] - y : y - box[3];
    if (dx < 0) dx = 0;
    if (dy < 0) dy = 0;
    return (dx > dy ? dx : dy) + 0.414 * (dx > dy ? dy : dx);
}
