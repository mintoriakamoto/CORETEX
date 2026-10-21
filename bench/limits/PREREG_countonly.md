# Pre-registration: fused count-only kernel (2026-10-21)

Finding from PREREG_scaling: fused kernel scales worse at 4 threads (eff 0.767), suspected cause = per-decision
1-bit output writes contending on the bus. Test: a fused kernel that writes NOTHING per decision - it popcounts
the approval mask per 32-decision block and accumulates into a per-thread register, combining at the end.
Only one number per thread is ever written.

Method: new P3 in pipeline2.c. Correctness: P3's total approval count must equal a CPU recount over the same
src() sequence (exact, independent). Timing at 1,2,4 threads, n=2^28, best of 7, idle machine.
Metric: 4-thread per-thread efficiency.

PASS: P3 4-thread efficiency >= 0.90 (near-linear - removing output writes breaks the contention).
FAIL: < 0.90 (the contention was not the output writes; the wall is elsewhere).
Reported either way. A failure localizes the wall to register-generation or issue width, not memory.
