# The complete ladder: cost is the product of the boundaries crossed

> **Status: rule, not law.** Everything below is measured on one RTX 4050 + i5-13420H. "Law"
> here means "behaviour measured on this box". Three reasons it does not qualify as a law are in
> `notes/PREDICTIVE_LAW.md`; the price-list correction is in `notes/RATIO_TRAP.md`.

## The rung that was missing

`THE_LADDER.md` stops at DRAM: register ~0, L1 12.9 ns, L2 78 ns, DRAM 193 ns. Every one of those
is a boundary *inside* the device. The boundary *around* the device was never measured, and it
turns out to be the largest one that is still fixable.

`bench/pcie_cliff.cu` measured it as **8.2–9.4 µs** for a 4-byte round trip — **42× a DRAM
access**, with nothing in between. Bandwidth is 6.1 GB/s pinned H2D, 6.7 GB/s D2H, 5.4 GB/s
pageable.

`bench/zerocopy_cliff.cu` then asked whether that 42× is hardware or design. Three designs, same
4 bytes, same card, three runs each:

| design | measured | vs DRAM | vs best |
|---|---:|---:|---:|
| **A** `cudaMemcpy` H2D + launch + `cudaMemcpy` D2H | **9.5 µs** | 49.2× | 5.5× slower |
| **B** zero-copy: kernel touches mapped host memory, still a launch | **5.1 µs** | 26.4× | 3.0× slower |
| **C** persistent kernel polling a mapped flag | **1.7 µs** | 8.8× | **1.00×** |

**Same silicon. A 5.5× spread, entirely from design.**

## The complete ladder

| rung | latency | × DRAM | crossing |
|---|---:|---:|---|
| register | ~0 | 0.00 | none |
| L1 | 12.9 ns | 0.067 | on-die |
| L2 | 78 ns | 0.40 | on-die |
| DRAM | 193 ns | 1.0 | on-package |
| **C** persistent + mapped flag | **1.70 µs** | **8.8** | device ↔ host |
| **B** zero-copy + launch | 5.10 µs | 26.4 | device ↔ host |
| **A** memcpy round trip | 9.50 µs | 49.2 | device ↔ host |
| HTTP JSON | 1.56 ms | **8,083** | ~10 stacked |

Every rung above DRAM is *the same physical boundary*. The price is set by how many times you
cross it and what else you do on the way.

## The law

```
cost  ≈  product of the boundaries crossed
```

**Count boundaries, not bytes.** A 4-byte decision that stays in DRAM costs 193 ns. The same
4 bytes crossing the device boundary once, done properly, costs 1.7 µs — 8.8×. Done the default
way, 9.5 µs — 49×. Done over HTTP, 1.56 ms — **8,083×, or 870× the proper crossing.**

The "transport tax" in the transcripts is not one thing and it is not HTTP. HTTP is what you get
when you cross ten boundaries in a row: syscall in, socket write, TCP stack, wire, TCP read,
socket read, JSON parse, dispatch, JSON serialise, syscall out. **Roughly 2× each, and 2¹⁰ ≈
1,000 — which is the measured 870×.** The ladder explains the number the transcripts could only
observe.

## Why this is the biggest fixable rung

| rung | can you change it? |
|---|---|
| L1 / L2 / DRAM latency | no — silicon |
| boundary exists | no — the data is on the host |
| **how you cross it** | **yes — 5.5× available** |

The on-die rungs are fixed. The device boundary is the largest rung you can actually move, and
the fix is not faster hardware — it is **a persistent kernel and system-scope volatile loads.**

## The two bugs this cost

**Bug #16 — host-side volatile hoisting.** `while(*h_ack != s){}` where `h_ack` is a plain
`int*`: the compiler hoists the load out of the loop because nothing in the loop writes it, so
the host spins on a stale cache line forever. Measured as **100/100 timeouts**. Fix: read through
a `volatile int*`. This is the host-side mirror of the device-side problem below.

**Bug #17 — device-side L2 caching of host memory.** Plain `volatile` on the device is not
enough for mapped host memory on this part: the read is cached in L2 and the device never sees
the host write. Measured as **100/100 timeouts before the fix**. Fix: `ld.global.cv` to force the
read past L2, `st.global.wt` to force the store out.

Both bugs present identically — as a hang — and both are invisible in the source. **A persistent
kernel that appears to work but polls a cached line is worse than one that hangs**, because it
returns stale answers silently.

## The design rule

> **If the host is in the loop, keep one kernel resident and feed it through mapped memory with
> `ld.global.cv` / `st.global.wt` on both sides. 1.7 µs, not 9.5 µs.**
>
> **If the host is not in the loop, do not let the data leave the device at all.** The cheapest
> crossing is 8.8× a DRAM access; there is no rung below it.

## Reproduce

```
cd coretex/bench
nvcc -O3 -arch=sm_89 -o /tmp/pc pcie_cliff.cu   && /tmp/pc
nvcc -O3 -arch=sm_89 -o /tmp/zc zerocopy_cliff.cu && /tmp/zc
```

Run `python3 guard.py status` first. A miner at 735% CPU was live during the first attempt at the
CPU measurements in this session and shifted the ratio from 17.18× to 13.48×.
