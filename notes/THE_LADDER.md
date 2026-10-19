# The ladder — one law, measured

> **Status: rule, not law.** Everything below is measured on one RTX 4050 + i5-13420H. "Law"
> here means "behaviour measured on this box". Three reasons it does not qualify as a law are in
> `notes/PREDICTIVE_LAW.md`; the price-list correction is in `notes/RATIO_TRAP.md`.

Every optimisation found in this project was the same move: **data closer to the ALU.**
That is not a slogan. The hierarchy has a measured price per level, and the gain from any
optimisation is predictable from it before you write the code.

---

## The measurement

Single-cycle pointer chase (Sattolo permutation, one cycle of length n, 200,000 dependent
loads). RTX 4050, sm_89, boost 3,105 MHz. `bench/latency_ladder.cu`.

| working set | cycles/step | **ns/step** | level |
|---:|---:|---:|---|
| 4 KiB | 40.1 | **12.9** | L1 |
| 64 KiB | 42.0 | **13.5** | L1 |
| 256 KiB | 214.9 | **69.2** | L2 |
| 2 MiB | 240.5 | **77.5** | L2 |
| 8 MiB | 242.1 | **78.0** | L2 |
| 32 MiB | 377.7 | **121.6** | DRAM |
| 128 MiB | 554.7 | **178.6** | DRAM |
| 512 MiB | 600.3 | **193.3** | DRAM |

**The two cliffs are visible in the raw latency**, not inferred from speedup ratios:

- **13.5 → 69.2 ns** crossing 64 KiB. That is the **L1 boundary**, and it is why the LUT
  table must fit in 64 KiB.
- **78.0 → 121.6 ns** crossing 8–32 MiB. That is the **L2 boundary**, and it is why the
  input working set must stay near 18 MiB.

---

## The result that closes the loop

| quantity | value |
|---|---:|
| DRAM latency / L1 latency (measured here) | **14.3x** |
| keccak speedup from array → named scalars (measured earlier) | **14.2x** |

**These are the same number.**

The keccak win was not a compiler trick. Local memory is DRAM-backed; the 200-byte state
array lived there; named scalars live in registers. Moving the state up one level of the
hierarchy bought exactly the measured price of that level — 14.3x predicted, 14.2x
observed, **within 1%.**

That is the falsifiable claim: **a kernel whose state sits in local memory can gain up to
the DRAM/L1 ratio by moving it to registers — about 14x on this GPU.** It is a
prediction, not a coincidence.

---

## The full ladder, socket to register

Decision throughput, all measured, `NUMBERS.md`:

| path | ns per decision | ratio to register |
|---|---:|---:|
| one HTTP request, unbatched | 1,560,000 | 780,000,000x |
| HTTP JSON, batched | 1,020 | 510,000x |
| HTTP binary body | 3.9 | 1,950x |
| across PCIe | 1.18 | 590x |
| in-process, register-resident | **0.002** | 1x |

**Socket to register spans ~500,000x when batched.** That single ratio is larger than
every kernel optimisation in this project combined, and it is pure data placement —
no arithmetic changes at all.

---

## Why arithmetic never wins

Two independent measurements say the same thing:

1. **Copy kernel vs decision kernel: 1.00–1.02x.** Doing the comparison costs nothing;
   moving the bytes costs everything.
2. **DRAM regime: a row costs 0.204 ms whether it does 1 ALU op or 64.** The arithmetic
   is free once you have already paid to fetch the data.

Therefore the only lever is *where the data is*. And the lever is quantised — it pays the
price of a level, not more.

---

## The rules that follow

1. **Move the state to registers** if it is an array the compiler can address. Worth up to
   ~14x. (keccak: 14.2x observed.)
2. **Keep the table inside 64 KiB** or the lookup pays L2 instead of L1. (3.18x at 64 KiB,
   1.05x at 256 KiB.)
3. **Keep the working set inside ~18 MiB** or the input pays DRAM instead of L2.
   (3.79x inside, 1.01x outside.)
4. **Batch before you optimise.** 500,000x sits above the kernel and dwarfs it.
5. **Do not optimise the arithmetic.** It is already free. (1.00x.)

---

## What this predicts, and how to falsify it

| prediction | test |
|---|---|
| Any kernel with local-memory state gains up to ~14x | port it to named scalars, measure |
| A table above 64 KiB loses the win | already confirmed: 3.18x → 1.05x |
| A working set above ~24 MiB loses the win | already confirmed: 3.79x → 1.01x |
| Reducing arithmetic changes nothing | already confirmed: 1.00x |
| **X11 will gain most on its spilling components** | port all 11, measure each |

The last one is the open test. X11 chains eleven permutations; each one either spills or
does not. The ladder says the spilling ones gain ~14x and the clean ones gain ~1x, and it
says which is which before compiling — by looking at the stack frame in `-Xptxas -v`.

---

## The one line

The machine's memory hierarchy is **12.9 ns at L1, 78 ns at L2, 193 ns at DRAM**, and a
socket round-trip is **1,020 ns**. Every optimisation in this project was a move up that
ladder, the gains are quantised by level, and the keccak result matches the predicted
DRAM/L1 ratio to within 1%.
