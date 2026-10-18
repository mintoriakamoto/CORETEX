# Two hardware levers nobody tested: constant memory and L2 persistence

Both are designed for exactly this problem. One is a trap, one is a real edge.

---

## A) `__constant__` memory for a 64 KiB LUT — **18.5× slower**

The size match is a trap: constant memory is exactly 64 KiB, which is exactly the LUT size.

| placement | Ggather/s | vs global |
|---|---:|---:|
| global + `__ldg` (L1) | **60.59** | 1.00× |
| `__constant__` | **3.27** | **0.054×** |

**Constant memory is a broadcast cache, not a random-access cache.** When 32 lanes in a warp
request 32 different addresses, the hardware serialises them into up to 32 transactions. A
random LUT is the worst possible access pattern for it.

It is fast for the opposite pattern — every thread reading the *same* constant (kernel
parameters, coefficients). Never for a table.

**18.5× slower than plain global loads, despite fitting perfectly.** Worth knowing before
anyone spends a day on it.

---

## B) L2 persistence — **1.23× from a stream attribute, zero kernel changes**

`cudaAccessPolicyWindow` lets you tell the hardware to keep a region resident in L2. Working set
32 MiB against a 24 MiB L2 — the regime where everything goes to DRAM.

| hitRatio | Ggather/s | vs none |
|---|---:|---:|
| none | 2.59 | 1.000× |
| 1.00 | 2.59 | **0.999×** |
| 0.75 | 2.86 | 1.102× |
| **0.50** | **3.20** | **1.233×** |
| 0.25 | 2.45 | 0.943× |

**`hitRatio = 1.0` gives literally nothing.** The API accepts it and the hardware does nothing,
because you cannot persist 32 MiB in 24 MiB — it thrashes. The gain appears only when hitRatio
is tuned below the window/size ratio.

**Best measured: 1.233× at hitRatio 0.50** — a 23% speedup on a working set 33% over L2, from a
`cudaStreamSetAttribute` call and no change to the kernel at all.

That is a **fifth cliff-crossing mechanism**: instead of moving data by changing code, you move
it by changing policy. It belongs in the price list next to the other four.

```
cudaDeviceSetLimit(cudaLimitPersistingL2CacheSize, 24<<20);
cudaStreamAttrValue av = {};
av.accessPolicyWindow.base_ptr = (void*)d_input;
av.accessPolicyWindow.num_bytes  = 32<<20;
av.accessPolicyWindow.hitRatio   = 0.50f;              // <-- the whole trick
av.accessPolicyWindow.hitProp    = cudaAccessPropertyPersisting;
av.accessPolicyWindow.missProp   = cudaAccessPropertyStreaming;
cudaStreamSetAttribute(0, cudaStreamAttributeAccessPolicyWindow, &av);
```

---

## Where these land in the price list

| lever | worth | mechanism |
|---|---:|---|
| state → registers | 14.98× | code |
| table → L1 | 6.05× | layout |
| intermediate → L2 | 5.7× | fusion |
| input → L2 | 2.48× | layout |
| **L2 persistence (tuned hitRatio)** | **1.23×** | **hardware policy** |
| constant memory for a LUT | **0.054×** | trap |

The persistence lever is small, but it is the only one in the list that costs **no code change**
and composes with the others — it changes where the data sits, not what the kernel does.

---

## Bug #14 — in my own guard

`guard.py` parsed `"No devices were found"` from `nvidia-smi` as a compute application and
refused to run on an idle card. Fixed by filtering status strings:

```python
junk = ("no devices", "no running processes", "not found")
real = [p for p in procs.splitlines() if p.strip() and not any(j in p.lower() for j in junk)]
```

A measurement tool that refuses to measure is as bad as one that measures the wrong thing.

---

## Reproduce

```
cd coretex/bench
nvcc -O3 -arch=sm_89 -o /tmp/cl2 const_and_l2persist.cu
python3 guard.py watch /tmp/cl2
```

---

## The one line

**`__constant__` is 18.5× slower than global for a random 64 KiB LUT — the size match is a trap.
But L2 persistence, tuned to hitRatio 0.5, is worth 1.23× on a working set just over L2, from a
stream attribute and no code change at all.**
