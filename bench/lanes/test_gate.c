// Proves the auto-picking gate gives the same verdict whichever path it picks.
// Build and run (after build_lanes.py):
//   gcc -O2 -fopenmp -I build -I . test_gate.c -o build/test_gate && build/test_gate build/lanes.bin
#include <stdio.h>
#include <stdlib.h>
#include "lanes_gate.h"

static int fails = 0;
static void ok(int cond, const char *what) { printf("%s %s\n", cond ? "ok  " : "FAIL", what); fails += !cond; }

// Every state x every tool (plus one unknown tool id) through all four ways of deciding,
// checked against arbitrate() on the 64-bit reference. Returns how many verdicts differ.
static size_t all_paths_agree(const lanes_gate *g, int with_table) {
    const size_t ntool = NTOOLS + 1, n = (size_t)LANES_STATES * ntool;
    uint32_t *st = malloc(n * 4); uint16_t *tl = malloc(n * 2);
    uint8_t *ref = malloc(n), *a = malloc(n), *b = malloc(n);
    for (size_t i = 0; i < n; i++) {
        st[i] = (uint32_t)(i / ntool) | (uint32_t)(i % 7) << 18;   // high bits must be ignored
        tl[i] = (uint16_t)(i % ntool);                                // tool NTOOLS is unknown
        ref[i] = arbitrate(word_arith(st[i] & (LANES_STATES - 1)), lanes_tool_mask(tl[i]));
    }
    size_t bad = 0;
    lanes_gate_decide_with(g, LANES_COMPUTE, st, tl, a, n);
    for (size_t i = 0; i < n; i++) bad += a[i] != ref[i];
    for (size_t i = 0; i < n; i += 3) bad += lanes_gate_one_with(g, LANES_COMPUTE, st[i], tl[i]) != ref[i];
    if (with_table) {
        lanes_gate_decide_with(g, LANES_TABLE, st, tl, b, n);
        for (size_t i = 0; i < n; i++) bad += b[i] != ref[i];
        for (size_t i = 0; i < n; i += 3) bad += lanes_gate_one_with(g, LANES_TABLE, st[i], tl[i]) != ref[i];
    }
    lanes_gate_decide(g, st, tl, a, n);                               // whatever it picked
    for (size_t i = 0; i < n; i++) bad += a[i] != ref[i];
    size_t unknown_not_escalated = 0;
    for (size_t i = NTOOLS; i < n; i += ntool) unknown_not_escalated += a[i] != 2;
    free(st); free(tl); free(ref); free(a); free(b);
    return bad + unknown_not_escalated;
}

int main(int argc, char **argv) {
    const char *path = argc > 1 ? argv[1] : "build/lanes.bin";
    char bad_path[] = "build/test_gate_corrupt.bin";
    lanes_gate g;

    unsetenv("LANES_GATE");
    ok(lanes_gate_open(&g, path) == 0, "gate opens on the real table");
    ok(g.T && g.table_bad == 0, "table matches the compiled lanes on all 262,144 states");
    ok(g.timed, "auto mode timed both paths on this machine");
    lanes_gate_print(&g, stdout);
    size_t d = all_paths_agree(&g, 1);
    printf("     %zu states x %d tool ids, 5 ways each\n", (size_t)LANES_STATES, NTOOLS + 1);
    ok(d == 0, "table, compute, single and batch all give identical verdicts");
    lanes_gate_close(&g);

    setenv("LANES_GATE", "compute", 1);
    ok(lanes_gate_open(&g, path) == 0 && g.batch == LANES_COMPUTE && g.single == LANES_COMPUTE && !g.timed,
       "LANES_GATE=compute forces compute");
    lanes_gate_close(&g);
    setenv("LANES_GATE", "table", 1);
    ok(lanes_gate_open(&g, path) == 0 && g.batch == LANES_TABLE && g.single == LANES_TABLE && !g.timed,
       "LANES_GATE=table forces table");
    lanes_gate_close(&g);
    unsetenv("LANES_GATE");

    // A table with one corrupted state (code 11 in lane 0) must never be used.
    FILE *f = fopen(path, "rb"); uint64_t *T = malloc(8u * LANES_STATES);
    size_t got = fread(T, 8, LANES_STATES, f); fclose(f);
    T[12345] |= 3;
    f = fopen(bad_path, "wb"); fwrite(T, 8, got, f); fclose(f); free(T);
    ok(lanes_gate_open(&g, bad_path) == 0, "gate still opens with a corrupted table");
    ok(!g.T && g.table_bad == 1 && g.batch == LANES_COMPUTE && g.single == LANES_COMPUTE,
       "corrupted table is caught (1 state) and dropped; every call is computed");
    printf("     why: %s\n", g.why);
    ok(all_paths_agree(&g, 0) == 0, "verdicts with the table dropped still match the reference");
    lanes_gate_close(&g);
    remove(bad_path);

    ok(lanes_gate_open(&g, "build/no_such_table.bin") == 0 && !g.T && g.batch == LANES_COMPUTE,
       "missing table falls back to compute");
    lanes_gate_close(&g);

    printf(fails ? "\n%d check(s) FAILED\n" : "\nall checks passed\n", fails);
    return fails != 0;
}
