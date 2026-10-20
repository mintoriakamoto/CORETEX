# REPRODUCED: independent re-run of the "formal" experiment

Verdict: **holds_with_caveats.** The exhaustive 65,536-state check reproduces byte-for-byte and its mutant battery is sound. The claim is narrower than "the fleet kernel is verified": the checker verifies a Python transcription of the formula in NUMBERS.md section 1, and the repo's C repro agrees with it.

## What was re-run (clean copy, outside the repo)

| check | command / source | result |
|---|---|---|
| Checker from a fresh copy | `python3 -I formal_check.py` on a copy of `demo/formal/formal_check.py` | exit 0, ~2.6 s, two runs identical |
| Output vs saved log | `diff` against `demo/formal/proof_log.txt` | byte-identical |
| PASS/FAIL count | grep of output | 33 PASS lines, 15 FAIL lines (all FAIL lines are inside the mutant battery, by design) |
| C repro, clean build | `gcc -O2 -fopenmp bench/dec_int_repro.c` (gcc 13.3.0) | `exhaustive: 0 / 65536 mismatches, 6175 approvals, min\|Z\| = 1`, exit 0 |
| C mutant battery | sed-mutated copies of `bench/dec_int_repro.c` in the scratchpad | see below |

C mutant battery, using the process exit status (`return mism != 0`, `bench/dec_int_repro.c` line 46):

| mutant | mismatches vs float ref | exit |
|---|---|---|
| threshold -1143 -> -1103 | 125 | 1 (caught) |
| threshold -1143 -> -1183 | 124 | 1 (caught) |
| drop blk test | 18525 | 1 (caught) |
| r slope -32 -> -31 | 186 | 1 (caught) |
| Z > 0 -> Z >= 0 (equivalent) | 0 | 0 (correctly not caught) |

The checker can fail, and it fails on exactly the states the proof log lists. For example, M1 gives 125 mismatches in the C copy, versus 125 failing P1b states in `proof_log.txt`.

## Attacks that did not break it

- **Dead-code elimination:** `mism` feeds the return status and the mutant results change, so the exhaustive loop is live.
- **Unit traps:** the exhaustive count is over states (2^16 = 65,536), not rows or decisions. Approval counts are reported as 6175 of 65,536 states (all blk), and 6175 of 16,384 blk=0 states. Neither is converted to a rate in the formal log.
- **Equivalence claim:** Z is odd for every state (40t and 32r are even, 1143 is odd). Z ≡ 1 (mod 8), so Z = 0 never occurs. The Z>=0 mutant being equivalent is therefore correct.
- **Reduced form:** 40t - 32r > 1143 is equivalent to 5t - 4r >= 143, since 8 divides the coefficients and 1143/8 = 142.875. P5 checks this exhaustively.
- **P7 robustness algebra:** z/(1+x+y) = Z/(10(127+t+r)) on blk=0 states. The minimum 1/3770 is at (t=127, r=123), where Z = 1. Checked in `formal_check.py` lines 240-254.

## Caveats the experiment already states, which I confirm

1. **Not the fleet binary.** The checker enumerates `dec()` in `formal_check.py` (lines 64-68), a Python reimplementation. `bench/dec_int_repro.c` is the closest C code in the repo, and it matches on all 65,536 states. The fleet kernel is not in this repo (NUMBERS.md line 24), so "0 / 65,536 on every card and CPU in the fleet" (NUMBERS.md line 22) is **not verified here**. It is a hypothesis.
2. **Flag semantics are a stand-in.** `blk != 0 -> deny` in both the Python and the C copy. P4 only shows that this stand-in denies flagged states.
3. **Float spec is itself a model.** P1c (`formal_check.py` lines 123-139) and `bench/dec_int_repro.c` line 17 both use double precision. The P1c minimum |z_float| of 7.874e-4 is 1/1270 to about 13 digits, so the sign agreement is not a precision accident.
4. **P7 is about the float spec, not the integer kernel.** It shows the float decision survives eps < 2.65e-4 coefficient perturbation. It says nothing about the integer kernel's margin beyond that.

## Issue found: C throughput not reproduced (out of scope for the formal claim, flagged anyway)

- NUMBERS.md line 40 claims 9.37e9 decisions/s on this container. A clean `gcc -O2 -fopenmp` build of `bench/dec_int_repro.c` gave 2.05-2.14e9 decisions/s at n = 2e8 (best of 5, 4 OpenMP threads). Both builds were without `-march=native`. The gap is about 4.4x, and the 9.37e9 figure's build flags are not recorded in NUMBERS.md. The formal experiment itself produces no throughput numbers, so this does not affect its verdict, but NUMBERS.md line 40 is **unverified** by this run.
- `demo/` is untracked (`git status` shows `?? demo/`). `demo/formal/` has no commit history, so the provenance of `formal_check.py` and `proof_log.txt` is only the working tree.

## Files

- Re-run inputs: scratchpad copies only, under `/tmp/claude-0/-home-user-CORETEX/ccdbd933-a2c6-5e0e-809b-b681031fabb1/scratchpad/clean_formal/`
- No repo file was edited except this REPRODUCED.md.
