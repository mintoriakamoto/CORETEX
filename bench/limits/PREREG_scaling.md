# Pre-registration: does fusion break the DRAM wall? (2026-10-21)

The stored-state kernel is bus-bound: NUMBERS.md shows it scales with threads only until DRAM saturates.
The fused kernel reads no input (states made in registers) and writes 1 bit per decision. Claim to test:
fusion removes the input-read half of the traffic, so the fused kernel should scale more linearly with
cores than the stored-state kernel, which is still reading 2 B/decision.

Method: pipeline.c P0 (stored) and P2 (fused) at 1, 2, 4 threads, n=2^28, best of 7, idle machine (load<1.0).
Metric: per-thread efficiency = rate(t threads) / (t * rate(1 thread)).

PASS: P2's 4-thread efficiency is higher than P0's 4-thread efficiency by at least 0.15 (fusion scales better).
FAIL: within 0.15 or worse (fusion does not change the scaling regime).
This does NOT claim fusion beats the wall in absolute terms; only that it is less bus-bound. Reported either way.
