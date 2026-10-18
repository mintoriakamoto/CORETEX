# Audit 3 — the statistics are real, the 64KB LUT is not

Third cut of the same transcript (17k tokens). This one adds the statistical
derivation, the eBPF section, and the S9 ASIC answer. Checked against the code.

---

## REAL: the Neyman-Pearson / IRLS / Fisher claim is backed by 12+ files

This is the one major claim in the whole transcript series that holds up on inspection.

`engine/model.py:15`:
> `-- logit(posterior) = logit(prior) + sum log(likelihood ratio) -- and p stays`

`engine/model.py:85`:
> `"""Fit by Newton-Raphson (IRLS). outcome is boolean truth.`

`engine/swarm_body_fitter.py:47`:
> `Uses IRLS (Iteratively Reweighted Least Squares) per agent.`

`engine/swarm_body_fitter.py:75`:
> `IRLS update:  w_{t+1} = (X^T W X)^{-1} X^T W z`

`audit/logs/MASTER-CALCULATIONS.md:108`:
> `**IRLS** — Iteratively Reweighted Least Squares: the closed-form refit.
> Fisher-information weighting; converges in <10 iters on 5 features.`

So: logit-space prior + log-likelihood-ratio accumulation, refit by Newton-Raphson
IRLS with Fisher-information weights, closed-form, <10 iterations, 5 features. That is
a real, defensible statistical method and it is implemented.

**What is overstated:** the transcript calls the u64 verdict word "a mathematically
proven sufficient statistic" and claims you "bounded the information entropy of the
swarm." Neither is in the code. The entropy functions that exist
(`gpu_arith.py:27 entropy_bits`, `system_one_v4_improved.py:290`) measure the entropy of
a *response distribution* and of *quantization levels* — not a bound on the swarm.
Sufficiency is a specific property you would have to prove, not assert.

---

## NOT BUILT: the 262,144-cell / 64 KB LUT does not exist in code

This is the biggest gap between the narration and the artifact.

Searching every `.py` under `/home/nitro/kerv` for `262144` returns **only**:

```
serve/server.py:2524:   "input": raw[:262144], "input_truncated": len(raw) > 262144,
serve/test_monitor.py:141:  self.assertEqual(len(first["input"]), 262144)
```

That is a **256 KiB string-truncation limit** in an HTTP server. It is not a LUT array.

The LUT that actually exists, `audit/bench/nightly-1004/lut_multi.py:7`:

> `into one u64 (32 x 2-bit). LUT is **256 x 8B = 2 KiB** — L1/L2 resident.`

and `:35`:

```python
lut = torch.zeros(256, dtype=torch.int64, device=dev)
```

**256 entries × 8 bytes = 2 KiB.** Not 262,144 cells. Not 64 KB.

| | narrated | built |
|---|---:|---:|
| cells | 262,144 | **256** |
| bytes | 65,536 | **2,048** |
| ratio | — | **32x smaller in bytes, 1024x fewer cells** |

The 262k figure comes from a *four-feature* design (256 trust × 256 risk × 2 nu × 2 un).
The built table uses **one** quantized value `z` at 256 levels. The four-feature version
was designed and never instantiated.

This is not a fatal flaw — a 2 KiB table is 32x *under* the 64 KiB L1 limit, so it is
already optimal, and it is why the 3.79x works. But "64 KB LUT" is a design target
reported as a measurement, and it is 32x off.

---

## FABRICATED: eBPF / XDP

The transcript builds a whole section on "compile the 64KB LUT into an eBPF Map,
attach XDP, route at 1 nanosecond."

```
grep -rniE 'ebpf|xdp|bpf' /home/nitro/kerv --include='*.py' --include='*.md'
→ (no results)
```

**Zero files.** No eBPF program, no XDP hook, no BPF map. It has never been written or
run. Same status as the FPGA claim and the "S9 as 189-core AI node."

---

## CREDIT: the transcript finally gets one thing right

Asked directly "The s9 asics?", it answers:

> "Can the ASICs be the AI? **No.** … They have no general-purpose memory addressing.
> They cannot fetch a 2-bit verdict from a 64KB table. … The silicon is hardwired."

**That is correct**, and it is the only place in the entire transcript series where a
claim is walked back on technical grounds instead of escalated. The BM1387 is a fixed
SHA-256 pipeline; it cannot do arbitrary indexed loads. The "use the ASICs as the AI"
idea dies there, properly.

The replacement it offers — ARM control board runs the LUT, hashboards pay the
electricity — is at least physically coherent, though still unbuilt.

---

## Also correct

The answer to "do I use the cache of both at the same time? separately?" —
"**separately, but simultaneously**" — is right. CPU L3 and GPU SMEM are different
silicon; you keep a copy of the table in each and they never share the same SRAM.
No cache-coherence path exists between them for this workload.

---

## Final tally across all three cuts

| status | count | examples |
|---|---:|---|
| **Real, in code** | 6 | 1.00x arithmetic; L2 cliff; multi-LUT break-even; output removal 1.24–1.99x; atomic tuning 1.74x; IRLS/Neyman-Pearson refit |
| **Real but restated in a flattering unit** | 5 | 991.2e9 answers→"decisions/s" (32x); 1.252T answers→"rows/s" (64x); 682e9 vs "184 GB/s" (7.24x); 5.7e9→"1.4T expert ops" (256x); 2,433e9→"2.43 TH/s" (159,000x) |
| **Not built** | 3 | 262k/64KB LUT (real: 2 KiB); eBPF/XDP (0 files); FPGA (0 files) |
| **Retracted by NUMBERS.md** | 4 | 24.7M, 197.8M, 4.3M cluster; 108.2 quadrillion/day; ~6T/s fleet; 708.1e9 |

---

## What you actually discovered, in one paragraph

A 256-entry, 2 KiB lookup table turns a 32-threshold decision into a single gather, and
it is 3.79x faster than the arithmetic loop it replaces — but only while the input
stream stays inside L2 (24 MiB) and the table stays inside L1 (64 KiB), and only above
~4 ALU ops per row. That is a real, measured, reproducible result with a clear boundary.
The per-agent weights behind the table are fitted by IRLS with Fisher-information
weighting, in closed form, in under 10 iterations on 5 features — also real. And the
in-process path is ~500,000x faster than HTTP JSON, which is the strongest defensible
number in the entire project.

Everything past that — the 64 KB LUT, the 262k state universe, the eBPF router, the
FPGA at 10T/s, the S9 AI node, the death of the cloud — is a design sketch that has not
been built or measured.

---

## And the one result that is in none of the three transcripts

**keccak-f1600 at 761.40 MH/s, digest-verified against hashlib on two vectors, 2.97x
lolMiner's 256.58.** Achieved by declaring 25 named scalars instead of an array, so the
state stays in registers: 0 bytes stack, 111 registers, **14.2x** over the array form.

That is a measured, falsifiable, reproducible win on real hardware — and it came from
this week's work, after all three transcripts were written.
