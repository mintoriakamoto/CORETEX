# Who to contact, and the only pitch that survives scrutiny

The contact list in the transcript is roughly right. The pitch in it is not — it repeats five
numbers I measured as wrong on this hardware. Sending that version to Imperial College or
Fractile gets a polite reply and a closed door.

Send this version instead. Every number in it is in `results/what_i_did.csv` with a source file.

---

## The one-paragraph pitch

> I measured where threshold-decision kernels actually spend their time, on a single RTX 4050
> and an i5-13420H, with an idle-GPU guard on every run. Three findings, all reproducible:
>
> **1. There are two residency cliffs, not one.** A lookup-table decision kernel beats a
> 32-compare kernel by 3.79× when the table fits L1 (2 KiB) and by 3.18× at 64 KiB — then
> collapses to 1.05× at 256 KiB and 0.95× at 512 KiB. Separately, the input working set must
> stay under L2 (24 MiB): 3.77× at 18 MiB, 0.997× at 36 MiB. Both cliffs are in one program;
> crossing either one silently changes what the program *is*.
>
> **2. Register residency transfers to permutation hashes only, and the gain is a property of
> the incumbent, not the technique.** Rewriting keccak's state from `uint64_t s[25]` to 25 named
> scalars removes a 200-byte local-memory spill and gives 14.2× (761.40 MH/s, 0 B stack,
> digest-verified). The same rewrite on SHA-256 gives 1.033× — SHA-256 has no spill to remove.
> On BLAKE3, 4.93×.
>
> **3. Below ~57,000 operations the CPU beats the GPU.** Same 32 KiB table, same gathers, both
> L1-resident: CPU wins by 19× at N=1,000, GPU wins by 31× at N=4M. The crossover is set by
> the 2.8 µs launch, not by compute.
>
> The honest deliverable is a classifier, not an optimisation: given a workload, it says
> which of five regimes you are in and whether the ceiling is 15× or 1.01×. Five of seven
> branches say stop.

---

## What is NOT in the pitch, and why

| transcript claim | measured | file |
|---|---|---|
| SMEM ~19,000 GB/s | **2.09 TB/s** conflict-free, 1.25 TB/s random | `notes/SMEM_VS_L1.md` |
| put the LUT in SMEM, bypass DRAM | random 64 KiB LUT in SMEM is **5× SLOWER** than L1 (bank conflicts) | `notes/SMEM_VS_L1.md` |
| 1.25 trillion rows/s | needs **2,504 GB/s** of a 1,332 GB/s bus — impossible | `notes/AUDIT3.md` |
| 108.2 quadrillion decisions/day | same number restated per day (unit laundering) | `notes/AUDIT3.md` |
| i7-4910MQ 21.29e9 dec/s | **no source file anywhere**; only 0.97e9 is sourced | `notes/AUDIT.md` |
| 262,144-cell LUT is the answer | data-starved: 0.38 samples/cell, **8 points worse** than logistic regression | `notes/ACCURACY_WALL.md` |
| every lever composes | product ~105× vs measured **6.16×** — a 17× composition gap | `notes/WINS_DONT_COMPOSE.md` |
| shrink the working set to win | on a fixed 256 KiB table every lever is **1.01×**; the cliffs were different programs | `notes/IRREDUCIBLE.md` |

Anyone at Imperial, Fractile, Positron or a chip company will check the first number they see.
The 19 TB/s SMEM figure alone marks the sender as someone who has not run `deviceQuery`.

---

## Who to actually contact, in order

**1. The Triton team (OpenAI) — `@TritonLanguage`, github.com/triton-lang.**
The (1024,4,3) → (8192,1,1) grid finding is a real Triton issue: atomic count scales with grid,
so block size *is* the atomic budget. That is a bug report / feature request, not a paper.
File it with the reproducer. It is the cheapest way to be taken seriously.

**2. `ggerganov` / llama.cpp — github.com/ggerganov/llama.cpp.**
The phi-2 decode measurement (85.73 tok/s, 153 GB/s = 80% of a 4050's ~192 GB/s peak, 1.26×
headroom) is a useful datapoint for the CUDA backend's memory efficiency. Post it in a
performance issue with the exact command line.

**3. Fractile / Positron AI / Etched — engineering, not founders.**
Find an engineer on LinkedIn who works on memory hierarchy, not the CEO. Send the classifier
and one cliff measurement. They already know FLOPS are not the bottleneck; what they do not
have is a published two-cliff law with numbers.

**4. Imperial College / any systems group with an FPGA or HBM rig.**
The honest ask is not "look at my breakthrough" — it is "I have a two-cliff law measured on one
consumer card; I need it replicated on HBM hardware to know if the cliff positions are
architectural or specific to GA107." That is a collaboration request, and it is answerable.

**5. Hacker News / r/LocalLLaMA — last, not first.**
Post the README, not the manifesto. Title it "The Memory Ladder: where threshold-decision
kernels actually spend their time." Include the corrections section. The corrections section is
the credential — it is the only part that proves the author checked their own numbers.

---

## The email

Subject: two residency cliffs measured on one GPU — replication request

> I run a small measurement project on memory hierarchy for decision kernels. Single RTX 4050
> (20 SM, 24 MiB L2, 5.64 GiB) and an i5-13420H, idle-guarded, 30 CUDA benchmarks, 36 notes,
> every figure in a CSV with its source file.
>
> The result I would like replicated: a table-gather decision kernel beats a 32-compare kernel
> by 3.79× at a 2 KiB table, 3.18× at 64 KiB, then 1.05× at 256 KiB and 0.95× at 512 KiB. A
> separate cliff sits at L2 for the input stream (3.77× at 18 MiB, 0.997× at 36 MiB). Both are
> in one program, so crossing either silently changes the function being measured — which is
> how I got five different numbers for "the same LUT" before I understood it.
>
> What I cannot do here is test whether the cliff positions are architectural or specific to
> GA107, because I have one card. If you have an HBM part and 20 minutes, the benchmark is
> `bench/coretex_table_vs_work.py` and it prints the ratio directly.
>
> Repo: <url>. The corrections section of the README lists five numbers I got wrong and what
> replaced them.

That is a request someone can say yes to. "Look at my 1.25 trillion rows/s" is not.

---

## The thing to fix before sending anything

`README.md` line 1 currently claims the project is a measurement report. Confirm that the five
void benchmarks stay labelled void. The clean-rerun numbers (85.73 tok/s, 1.404 µs launch,
79.81× fusion) replaced the contaminated ones and both are preserved in `notes/CLEAN_RERUN.md`.
Leaving the contaminated numbers in without the label is the one mistake that would undo
everything above.
