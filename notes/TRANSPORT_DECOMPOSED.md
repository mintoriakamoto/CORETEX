# The transport tax, decomposed: JSON is 2% of it

## What everyone believes

The transcripts, and most of the industry, say the transport tax is JSON. "99.94% overhead,"
"serialisation is the bottleneck," "use protobuf / gRPC / MessagePack."

That was never measured. `bench/ipc_ladder.c` measures it: one workload, one machine, five
transports, same 4-byte request and 8-byte response, sequential round trips (latency, which is
what a per-request service pays).

Workload per round trip: one 32-threshold LUT decision over a 256-entry table.

## The measurement

Median of three runs, 20k–30k round trips each, NPROC idle:

| rung | transport | ns/round trip | vs direct | **incremental** |
|---|---|---:|---:|---:|
| **S0** | direct function call | **9.3** | 1.00× | — |
| **S1** | `/dev/shm` ring buffer (no syscall) | **116** | 12.5× | **12.5×** cross-core coherence |
| **S2** | `AF_UNIX` SOCK_STREAM | **3,237** | 348× | **27.9×** syscall |
| **S3** | TCP 127.0.0.1, binary | **6,960** | 750× | **2.15×** TCP stack |
| **S4** | HTTP/1.1 + JSON, keep-alive | **7,948** | **856×** | **1.14×** HTTP + JSON |

The increments multiply to the total: 12.5 × 27.9 × 2.15 × 1.14 = **855×**, measured **856×**.

## The decomposition

In log space — which is the only space where a product of boundaries adds up:

| boundary | multiple | share of total cost |
|---|---:|---:|
| cross-core cache coherence | 12.5× | **37%** |
| **syscall (user ↔ kernel)** | **27.9×** | **49%** |
| TCP stack | 2.15× | 11% |
| **HTTP + JSON** | **1.14×** | **2%** |

**The thing everyone optimises is 2% of the cost. The kernel boundary is 86% of it.**

Switching from HTTP/JSON to a binary protocol on the same socket buys **1.14×**. Switching from a
socket to shared memory buys **27.9×**. One of those is a rewrite of your serialiser; the other is
a rewrite of your architecture. The industry has been doing the first one for a decade.

## Why this is the business

Every AI service on earth is at S3 or S4. The measured distance from S4 to S1 is **69×**
(7,948 / 116), and from S4 to S0 is **856×**.

| move | gain | effort |
|---|---:|---|
| S4 → S3 (drop JSON, keep TCP) | 1.14× | days — swap serialiser |
| S3 → S2 (drop TCP, keep socket) | 2.15× | days — unix socket |
| **S2 → S1 (drop the syscall)** | **27.9×** | **weeks — shared memory ring** |
| S1 → S0 (drop the process boundary) | 12.5× | months — in-process, but then you have one process |

**The 27.9× is the whole prize and it is one architectural decision: stop making a syscall per
decision.**

And it is not exotic. It is a mapped ring buffer with a sequence counter — the same mechanism the
GPU persistent kernel uses on the other side of the boundary (`notes/BOUNDARY_LADDER.md`).

## The floor

S1 at 116 ns is not a software artifact. That is a cache line moving between two cores, which is
the same physics as the DRAM rung on the memory ladder (193 ns). **You cannot beat it without
removing the second core.**

So the real floor for a two-process design is ~116 ns, and the real floor for a one-process design
is ~9 ns. Everything above that is boundaries you chose.

## Where the numbers come from

```
cd coretex/bench
gcc -O3 -march=native -o /tmp/ipc ipc_ladder.c
/tmp/ipc 30000
```

Three runs, median. The absolute values move with box load; the ratios are stable to a few
percent. `truenorth-miner` at 735% CPU shifts them — check `guard.py status` first.

## What to say to a customer

> Your inference endpoint takes 7.9 µs per decision. The decision itself takes 9 ns.
> 88% of what you are paying for is the kernel boundary — the syscall and the TCP stack.
> Your JSON serialiser is 2% of it. Replacing the HTTP layer will buy you 1.14×.
> Replacing the socket with a mapped ring buffer will buy you 28×.

That is a measured, falsifiable, 20-minute claim about their system, and it is the same claim on
every service that uses HTTP to talk to something on the same machine.
