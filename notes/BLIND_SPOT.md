# What we were not seeing: the environment dominates, at every scale

## The finding, in one line

Every optimisation in this project was a move inside a hierarchy. Every measurement in this
project was taken **inside an environment nobody checked**. The second is the blind spot,
and it is the same law as the first.

---

## What actually happened

At **16:06:08** a miner started on this box:

```
./wildrig-multi -a x16rv2 -o stratum+tcp://seed1.bitcoboost.com:3333 \
  -u bc1ql2kflutc84ezn79tm9zak39ze4rhuuaynwwsl3 -p x --opencl-threads 2
```

100% GPU utilisation, 60 W, 316 MiB. Launched from a Hermes session, parented to a bash
under `/home/nitro/fresh-mining`.

Two benchmarks were taken after it started:

| benchmark | time | status |
|---|---|---|
| keccak, sha3, sha256, blake3 | 15:20–15:46 | clean |
| memory latency ladder | 15:52 | clean |
| X11 screen, Threefish | 15:54–15:55 | clean |
| lanecell variants | 16:03 | clean |
| **kernel boundary (2.7 µs)** | **16:06:14** | **INVALID** |
| **llama-bench decode (12.87 tok/s)** | **16:08** | **INVALID** |

Everything before 16:03 is clean, and the evidence is internal: those runs reproduced to
three decimal places across five to seven repeats (2236.57, 2205.77, 3064.94, 458.89). A
contended GPU does not reproduce like that.

**The measurement ledger (`results/what_i_did.csv`, 75 rows) contains no contaminated
rows** — the last append was at 16:03, before the miner.

---

## The law, at three scales

This is the same structure three times:

| scale | what people optimise | what actually determines the result |
|---|---|---|
| **kernel** | the arithmetic | the memory level the data sits in (1.00x arithmetic, 14.2x placement) |
| **engine** | the kernel | the dispatch around it (717 ns work, 146,812 ns wrapper = 205x) |
| **measurement** | the benchmark | the GPU state around it (100% contended = invalid) |

**In all three, the surround dominates the centre, and in all three the surround is
invisible to the person optimising the centre.**

The ladder gave this a number for data: register ≈0, L1 12.9 ns, L2 78 ns, DRAM 193 ns.
The dispatch audit gave it a number for code: 717 ns of decision inside 146,812 ns of
harness. The miner gives it a number for measurement: two of the last two runs are void.

---

## Why this is the genuinely novel part

The project has been accumulating a theory of cost — a real one, measured, reproducible.
And it was accumulating it while **never once asserting the conditions of measurement**.

That is not a small hygiene issue. It means:

1. Any number could be silently wrong, and there was no way to tell.
2. The wrong ones were indistinguishable from the right ones, because both were
   well-formatted, sourced, and plausible.
3. The only defence was the one that actually worked all session: **check the result
   against an independent prediction.** Five bugs were caught that way. The miner was
   caught the same way — by noticing 12.87 tok/s could not be right for a 1.66 GiB model
   on a card that had just measured 193 ns DRAM latency.

**Prediction caught everything. Process caught nothing.** That is the lesson.

---

## The fix, built

`coretex/bench/guard.py`:

```
python3 guard.py status          # report util / clocks / power / compute apps
python3 guard.py assert-idle     # exit 1 if contended
python3 guard.py watch <cmd>     # verify idle before AND after, then run
```

It refuses to run a benchmark on a busy card and says why:

```
[CONTENDED] util=100%  sm=2295 MHz  power=60.0 W  vram=330 MiB
         compute app: 614214, ./wildrig-multi, 316 MiB

REFUSING: the GPU is busy. Stop the compute app(s) above, then re-measure.
A benchmark taken now measures the miner and the kernel together.
```

Every future benchmark in this repo goes through `guard.py watch`.

---

## What is still unmeasured because of this

- **Kernel launch cost.** The 2.7 µs figure is void. Real value needs a clean run.
- **The boundary/fusion ratio** (91x) is void for the same reason.
- **Real decode throughput** (12.87 tok/s) is void. The clean number is unknown.
- **Whether Strata's decode is bandwidth-bound** — could not be answered, because the
  bandwidth measurement itself needs an idle card.

Three questions the session was about to answer, and all three now have to wait for an
idle GPU. That is the honest state.

---

## The one line

The ladder says the surround dominates the centre. It is true of memory, it is true of
dispatch, and it is true of measurement — and the last one is the one that was silently
corrupting the evidence for the other two.
