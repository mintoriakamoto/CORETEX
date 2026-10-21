# Result: ARX-style lane round (2026-10-21), per PREREG_arx.md

Round: x+=K; x=rotl16(x,7)^y; y+=x; out=x^y (add, rotate, xor, add: all lane ops).
Exact: vector round == scalar reference on all 65,536 x values, 0 mismatches (3 runs, same result).
Must-fail: a one-off constant (K+1) mismatches on 43,692 of 65,536 values, so the check can fail.
Timed ratio vs byte copy, 4 threads, n=2^28, best of 5: 1.128x, 1.082x, 1.221x -> COPY-CLASS (<1.3), all runs.
Prediction (copy class): HIT on all three runs.

Scope: one CPU, one compiler, one 16-bit round. Not a cryptographic claim. It shows the lane criterion holds for
an ARX-type operation mix. Crypto strength is not assessed here.
