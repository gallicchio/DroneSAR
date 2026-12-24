/* The search loop of gen/router.py's Grid._route, in C: the same steps in the same order, with the same doubles, so that it finds the same path.
   gen/router.py compiles it on first use and falls back to its own loop where there is no compiler. Not for negotiated congestion or a guide.
   python3 gen/router.py --same   compares the two on random boards. */
#include <stdlib.h>

typedef struct { double f, g; int st, d; } Q;
typedef struct { Q *a; long n, cap; } Heap;

static int less(const Q *x, const Q *y) {               /* Python's order of the tuples (f, g, state, direction) */
    if (x->f != y->f) return x->f < y->f;
    if (x->g != y->g) return x->g < y->g;
    if (x->st != y->st) return x->st < y->st;
    return x->d < y->d;
}
static int push(Heap *h, double f, double g, int st, int d) {
    if (h->n == h->cap) {
        Q *b = realloc(h->a, (h->cap *= 2) * sizeof(Q));
        if (!b) return 0;
        h->a = b;
    }
    Q q = {f, g, st, d};
    long i = h->n++;
    while (i > 0) {
        long p = (i - 1) / 2;
        if (!less(&q, &h->a[p])) break;
        h->a[i] = h->a[p]; i = p;
    }
    h->a[i] = q;
    return 1;
}
static Q pop(Heap *h) {
    Q top = h->a[0], q = h->a[--h->n];
    long i = 0;
    for (;;) {
        long c = 2 * i + 1;
        if (c >= h->n) break;
        if (c + 1 < h->n && less(&h->a[c + 1], &h->a[c])) c++;
        if (!less(&h->a[c], &q)) break;
        h->a[i] = h->a[c]; i = c;
    }
    h->a[i] = q;
    return top;
}

typedef struct { int n; const int *i, *j; double slack, hw; } Goal;
static double hh(const Goal *G, int i, int j) {
    double m = 1e18;
    for (int k = 0; k < G->n; k++) {
        double a = abs(G->i[k] - i), b = abs(G->j[k] - j);
        double v = a > b ? a + 0.414 * b : b + 0.414 * a;
        if (v < m) m = v;
    }
    m -= G->slack;
    return m > 0 ? m * 0.98 * G->hw : 0.0;
}

/* returns the state found, -1 walled in, -2 out of budget, -3 out of memory */
int astar(int NL, int nx, int n, const int *box, const unsigned short **grid, const unsigned short **vg, const unsigned char **keep,
          const unsigned char **near_, const unsigned short **zone, const unsigned char *novia, int nuse, const int *use, double *best, int *stamp,
          int *par, int gen, const unsigned char *goal, int ng, const int *gi, const int *gj, double slack, double hw, int ns, const int *starts,
          const double *cost, double turn, double nearf, double via_cost, int allow_via, int apart, int land, int own, int max_pop, int region,
          int *seen, int *nseen, int *npops)
{
    static const int DI[8] = {1, -1, 0, 0, 1, 1, -1, -1}, DJ[8] = {0, 0, 1, -1, 1, -1, 1, -1}, ND[8] = {0, 0, 1, 1, 2, 3, 3, 2};
    static const double C[8] = {1.0, 1.0, 1.0, 1.0, 1.414, 1.414, 1.414, 1.414};
    Goal G = {ng, gi, gj, slack, hw};
    Heap pq = {malloc(65536 * sizeof(Q)), 0, 65536};
    int pops = 0, found = -1;
    if (!pq.a) return -3;
    *nseen = 0;
    for (int s = 0; s < ns; s++) {
        int st = starts[s], k = st % n;
        best[st] = 0.0; stamp[st] = gen; par[st] = -1;
        push(&pq, hh(&G, k % nx, k / nx), 0.0, st, -1);
    }
    while (pq.n) {
        Q q = pop(&pq);
        int st = q.st, d = q.d;
        double gc = q.g;
        if (best[st] < gc - 1e-9) continue;
        pops++;
        if (pops < region) seen[(*nseen)++] = st;
        if (pops > max_pop) { found = -2; break; }
        if (goal[st]) { found = st; break; }
        int L = st / n, k = st - L * n, i = k % nx, j = k / nx, base = L * n;
        const unsigned short *gl = grid[L], *zl = zone[L];
        const unsigned char *kl = keep[L], *al = near_[L];
        for (int m = 0; m < 8; m++) {
            int ii = i + DI[m], jj = j + DJ[m];
            if (ii < box[0] || jj < box[1] || ii > box[2] || jj > box[3]) continue;
            int kk = k + DJ[m] * nx + DI[m], s2 = base + kk;
            double cc;
            if (kl[kk] || ((gl[kk] || (zl[kk] && zl[kk] != own)) && !goal[s2])) continue;
            if (DI[m] && DJ[m]) {
                int a = k + DI[m], b = k + DJ[m] * nx;
                if (gl[a] || gl[b] || kl[a] || kl[b]) continue;
                cc = C[m] * cost[3 * L + 2];
            } else cc = DI[m] ? cost[3 * L] : cost[3 * L + 1];
            if (d >= 0 && d != ND[m]) cc += turn;
            if (al[kk]) cc *= nearf;
            double g2 = gc + cc;
            if (stamp[s2] != gen || g2 < best[s2]) {
                best[s2] = g2; stamp[s2] = gen; par[s2] = st;
                if (!push(&pq, g2 + hh(&G, ii, jj), g2, s2, ND[m])) { found = -3; goto out; }
            }
        }
        int ok = allow_via && !novia[k];
        for (int l = 0; ok && l < NL; l++) if (vg[l][k]) ok = 0;
        for (int c = st, s = 0; ok && s < apart; s++) {
            int p = par[c];
            if (p < 0) break;
            if (p / n != c / n) ok = 0;
            c = p;
        }
        if (ok) for (int u = 0; u < nuse; u++) {
            int l = use[u], s2 = l * n + k;
            if (l == L) continue;
            if (land && (keep[l][k] || ((grid[l][k] || (zone[l][k] && zone[l][k] != own)) && !goal[s2]))) continue;
            double g2 = gc + via_cost;
            if (stamp[s2] != gen || g2 < best[s2]) {
                best[s2] = g2; stamp[s2] = gen; par[s2] = st;
                if (!push(&pq, g2 + hh(&G, i, j), g2, s2, -1)) { found = -3; goto out; }
            }
        }
    }
out:
    free(pq.a);
    *npops = pops;
    return found;
}
