# Pre-registration: whole-pipeline test of the precomputed term (2026-10-21)

Question: is the precomputed-L design faster end to end, counting the producer's work, not just the consumer's?

Pipelines (same n, same 4 threads, same random t, r, blk source, best of 7, run only when load average < 1.0):
  P0 (baseline): producer writes the 16-bit state; consumer = dec_packed (state in, byte out).
  P1 (precomputed): producer writes L = 5t - 4r (or -32768 if flagged); consumer = dec_precomp (L in, 1-bit out).
  P2 (fused): one pass generates t, r, blk in registers and emits the 1-bit mask directly; nothing stored between.
Time = producer + consumer for P0 and P1; the single pass for P2.

PASS (P1): P1 total time <= 0.8 x P0 total time, and 0 disagreements against P0 on every row.
PASS (P2): P2 time <= 0.5 x P0 total time, and 0 disagreements.
FAIL otherwise. Each is reported separately; a failure is logged as a failure.

Limit, stated in advance: P2 measures the case where the decision sits inside the producer. It is not
comparable to the stored-state decisions/s figures in NUMBERS.md and must be labeled as fused.
