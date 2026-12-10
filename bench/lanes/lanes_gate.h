// Auto-picking gate: decides tool calls with either the 2 MB table or the lanes computed
// directly, whichever this machine runs faster, and proves first that both agree.
//
//   lanes_gate g;
//   if (lanes_gate_open(&g, "build/lanes.bin") != 0) { /* compiled lanes are broken: stop */ }
//   lanes_gate_decide(&g, states, tools, verdicts, n);   // batch: 0 approve, 1 deny, 2 escalate
//   uint8_t v = lanes_gate_one(&g, state, tool);          // one call
//   lanes_gate_close(&g);
//
// On open it (1) checks the compiled lanes in every 32-bit and block form against the
// 64-bit reference for all 262,144 states, (2) checks the table against them and drops the
// table if any state differs (a stale or corrupted table never decides), then (3) times
// both paths on this machine, for batches and for single calls, and keeps the faster.
// LANES_GATE=table or LANES_GATE=compute in the environment skips the timing.
// Arbitration is arbitrate.h in both paths, so the unused code 11 denies either way;
// a tool id with no mask escalates; state bits above bit 17 are ignored.
#ifndef CORETEX_LANES_GATE_H
#define CORETEX_LANES_GATE_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#ifdef _OPENMP
#include <omp.h>
#endif
#include "lanes_math.h"
#include "tools.h"
#include "arbitrate.h"

#define LANES_STATES (1u << 18)

typedef enum { LANES_TABLE = 0, LANES_COMPUTE = 1 } lanes_path;

typedef struct {
    uint64_t *T;                       // NULL when the table is missing or disagrees
    lanes_path batch, single;          // path used for batches and for one call at a time
    double table_batch, compute_batch; // calls/s measured on this machine (0 = not timed)
    double table_single, compute_single;
    size_t table_bad;                  // states where the table disagreed with the lanes
    int timed;                         // 1 if the choice came from timing here
    char why[240];
} lanes_gate;

static inline const char *lanes_path_name(lanes_path p) { return p == LANES_TABLE ? "table" : "compute"; }

static inline uint64_t lanes_tool_mask(uint16_t tool) { return tool < NTOOLS ? TOOL_MASK[tool] : 0; }

static double lanes_now(void) {
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static inline uint8_t lanes_gate_one_with(const lanes_gate *g, lanes_path p, uint32_t s, uint16_t tool) {
    uint64_t w = p == LANES_TABLE ? g->T[s & (LANES_STATES - 1)] : word_k(s, NLANES);
    return arbitrate(w, lanes_tool_mask(tool));
}

static void lanes_gate_decide_with(const lanes_gate *g, lanes_path p, const uint32_t *st, const uint16_t *tool,
                                   uint8_t *out, size_t n) {
    if (p == LANES_TABLE) {
        const uint64_t *T = g->T;
#pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; i++) out[i] = arbitrate(T[st[i] & (LANES_STATES - 1)], lanes_tool_mask(tool[i]));
    } else {
        size_t nb = (n + BLK - 1) / BLK;
#pragma omp parallel for schedule(static)
        for (size_t j = 0; j < nb; j++) {
            uint64_t w[BLK];
            size_t i0 = j * BLK;
            int cnt = (int)(n - i0 < BLK ? n - i0 : BLK);
            block_words(st + i0, cnt, NLANES, w);
            for (int i = 0; i < cnt; i++) out[i0 + i] = arbitrate(w[i], lanes_tool_mask(tool[i0 + i]));
        }
    }
}

static inline uint8_t lanes_gate_one(const lanes_gate *g, uint32_t s, uint16_t tool) {
    return lanes_gate_one_with(g, g->single, s, tool);
}

static inline void lanes_gate_decide(const lanes_gate *g, const uint32_t *st, const uint16_t *tool, uint8_t *out, size_t n) {
    lanes_gate_decide_with(g, g->batch, st, tool, out, n);
}

static void lanes_gate_time(lanes_gate *g) {
    const size_t n = (size_t)1 << 21, n1 = (size_t)1 << 18;
    uint32_t *st = malloc(n * sizeof *st);
    uint16_t *tl = malloc(n * sizeof *tl);
    uint8_t *out = malloc(n);
    if (!st || !tl || !out) { free(st); free(tl); free(out); return; }
    uint64_t x = 0x243F6A8885A308D3ull;
    for (size_t i = 0; i < n; i++) {
        x += 0x9E3779B97F4A7C15ull; uint64_t z = x;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; z ^= z >> 31;
        st[i] = (uint32_t)(z & (LANES_STATES - 1)); tl[i] = (uint16_t)((z >> 32) % NTOOLS);
    }
    double *batch[2] = {&g->table_batch, &g->compute_batch}, *single[2] = {&g->table_single, &g->compute_single};
    for (int p = 0; p < 2; p++) {
        if (p == LANES_TABLE && !g->T) continue;
        double best = 1e30, best1 = 1e30;
        for (int rep = 0; rep <= 3; rep++) {               // rep 0 warms caches and threads
            double t0 = lanes_now();
            lanes_gate_decide_with(g, (lanes_path)p, st, tl, out, n);
            double a = lanes_now() - t0;
            volatile uint32_t sink = 0;
            t0 = lanes_now();
            for (size_t i = 0; i < n1; i++) sink += lanes_gate_one_with(g, (lanes_path)p, st[i], tl[i]);
            double b = lanes_now() - t0;
            (void)sink;
            if (rep) { if (a < best) best = a; if (b < best1) best1 = b; }
        }
        *batch[p] = n / best; *single[p] = n1 / best1;
    }
    free(st); free(tl); free(out);
    g->timed = 1;
    if (g->T) {
        g->batch = g->table_batch >= g->compute_batch ? LANES_TABLE : LANES_COMPUTE;
        g->single = g->table_single >= g->compute_single ? LANES_TABLE : LANES_COMPUTE;
    }
}

// Returns 0 when the gate is ready (with or without the table), -1 when the compiled lanes
// themselves disagree with the 64-bit reference, in which case nothing should be decided.
static int lanes_gate_open(lanes_gate *g, const char *table_path) {
    memset(g, 0, sizeof *g);
    g->batch = g->single = LANES_COMPUTE;
    init32();

    size_t bad = 0;
    uint32_t idx[BLK]; uint64_t w[BLK];
    for (uint32_t s0 = 0; s0 < LANES_STATES; s0 += BLK) {
        for (int i = 0; i < BLK; i++) idx[i] = s0 + i;
        block_words(idx, BLK, NLANES, w);
        for (int i = 0; i < BLK; i++) {
            uint64_t ref = word_arith(s0 + i);
            bad += (w[i] != ref) + (word_k(s0 + i, NLANES) != ref);
        }
    }
    if (bad) {
        snprintf(g->why, sizeof g->why, "compiled lanes disagree with the 64-bit reference on %zu checks; rebuild lanes.h", bad);
        return -1;
    }

    FILE *f = table_path ? fopen(table_path, "rb") : NULL;
    if (f) {
        g->T = aligned_alloc(64, sizeof(uint64_t) * LANES_STATES);
        if (!g->T || fread(g->T, 8, LANES_STATES, f) != LANES_STATES) { free(g->T); g->T = NULL; }
        fclose(f);
    }
    if (!g->T) {
        snprintf(g->why, sizeof g->why, "table %s could not be read, so every call is computed", table_path ? table_path : "(none)");
    } else {
        for (uint32_t s = 0; s < LANES_STATES; s++) g->table_bad += g->T[s] != word_arith(s);
        if (g->table_bad) {
            snprintf(g->why, sizeof g->why, "table %s disagrees with the compiled lanes on %zu states (stale or corrupted), so it is not used",
                     table_path, g->table_bad);
            free(g->T); g->T = NULL;
        }
    }

    const char *force = getenv("LANES_GATE");
    if (force && !strcmp(force, "compute")) {
        g->batch = g->single = LANES_COMPUTE;
        if (!g->why[0]) snprintf(g->why, sizeof g->why, "LANES_GATE=compute set, so timing was skipped");
    } else if (force && !strcmp(force, "table") && g->T) {
        g->batch = g->single = LANES_TABLE;
        snprintf(g->why, sizeof g->why, "LANES_GATE=table set, so timing was skipped");
    } else {
        lanes_gate_time(g);
        if (g->T) snprintf(g->why, sizeof g->why, "timed both paths on this machine; both agree on all 262,144 states");
    }
    return 0;
}

static void lanes_gate_close(lanes_gate *g) { free(g->T); g->T = NULL; }

static void lanes_gate_print(const lanes_gate *g, FILE *o) {
    int threads = 1;
#ifdef _OPENMP
    threads = omp_get_max_threads();
#endif
    long l2 = -1, l3 = -1;
#ifdef _SC_LEVEL2_CACHE_SIZE
    l2 = sysconf(_SC_LEVEL2_CACHE_SIZE); l3 = sysconf(_SC_LEVEL3_CACHE_SIZE);
#endif
    fprintf(o, "auto-pick on this machine (%d threads, L2 %ld KiB, L3 %ld KiB):\n", threads, l2 > 0 ? l2 >> 10 : -1, l3 > 0 ? l3 >> 10 : -1);
    if (g->timed)
        fprintf(o, "  batches      -> %-7s (table %.3e, compute %.3e calls/s)\n  single calls -> %-7s (table %.3e, compute %.3e calls/s)\n",
                lanes_path_name(g->batch), g->table_batch, g->compute_batch,
                lanes_path_name(g->single), g->table_single, g->compute_single);
    else
        fprintf(o, "  batches -> %s, single calls -> %s\n", lanes_path_name(g->batch), lanes_path_name(g->single));
    fprintf(o, "  why: %s\n", g->why);
}
#endif
