# Pre-registration: precomputed linear term (2026-10-21)

Change: the producer emits L = 5t - 4r as int16 for unflagged states, and L = -32768 (sentinel) for flagged
states (blk != 0). The consumer approves iff L >= 143. Equivalence: 40t - 32r - 1143 > 0 <=> 40t - 32r >= 1144
<=> 5t - 4r >= 143 (both sides divisible by 8), and the sentinel is below 143, so flagged states deny.

Test A (instruction count, load-independent): consumer inner loop, 512-bit, 1-bit mask output.
  PASS: at most 6 vector ALU/mask instructions per 32 decisions (loads/stores counted separately).
  FAIL: more than 6.
Test B (exactness): encode all 65,536 states, run the consumer, compare with the float spec. PASS: 0 mismatches.
Test C (timing, only when load average < 1.0 and no other benchmark job is running): consumer on precomputed L
  vs the stored-state packed kernel, same n, 4 threads, best of 7.
  PASS: consumer >= 1.5x stored-state kernel. FAIL otherwise.

Stated limit, in advance: this moves the arithmetic into the producer. It is a real gain only where the producer
already computes t and r (so emitting L costs it nothing extra). Test C measures the consumer alone and must be
reported as such, not as a whole-pipeline speedup.
