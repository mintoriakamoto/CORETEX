# The technique transfers — three algorithms, measured

The keccak win was not a one-off. Declaring the working state as **named scalars instead
of an addressable array** keeps it in registers, and it works on every compression
function tested. The size of the win depends entirely on how much headroom the incumbent
miner leaves.

All three verified before the rate was believed. All three: **0 bytes stack frame.**

| algorithm | kernel | registers | verified against | rate | lolMiner | gain |
|---|---|---:|---|---:|---:|---:|
| keccak-f1600 (SHA3-256) | `sha3_scalar.cu` | 111 | `hashlib.sha3_256`, 2 vectors | **761.40 MH/s** | 256.58 | **2.97x** |
| SHA-256 block | `sha256_scalar.cu` | 40 | `hashlib.sha256` | **2236.57 MH/s** | 2165.91 (GRAM) | **1.033x** |
| BLAKE3 compress | `blake3_scalar.cu` | 72 | official empty-input vector | **3064.94 MH/s** | 621.72 (Alephium) | **4.93x** |

---

## What the spread means

The gain is **not** a property of the technique. It is a property of the incumbent.

- **SHA-256: 1.033x.** lolMiner's SHA256-GRAM is already within 3% of the compression
  ceiling. There is nothing left to take. This is the *most* informative result of the
  three, because it proves the method is not magic — when the baseline is already
  optimal, the method returns ~1.0x.
- **keccak: 2.97x.** lolMiner sits at 40% of the permutation ceiling.
- **BLAKE3: 4.93x.** lolMiner's Alephium path is furthest from the compression ceiling.

A single-block compression is not the same as a full algorithm hash. Alephium and
KarlsenHash may do more work per hash than one compression. The 4.93x is a
**compression-level** comparison and must be stated as such — it is an upper bound on
what the kernel change can buy, not a measured miner hashrate.

---

## The three bugs I hit, all caught before shipping

Every one of these produced a plausible-looking number and a wrong digest.

1. **keccak:** rho/pi chain run backward. Reported 643.82 MH/s; produced garbage.
2. **SHA-256:** operator precedence. `h + s1(e) + ((f^g)&e)^g + K` parses as
   `(A) ^ (B)` because `+` binds tighter than `^`. The Ch term needed its own parens.
   Reported 2179.59 MH/s; wrong digest.
3. **BLAKE3:** verification print order. The kernel was correct; I printed the u32 as
   `%08x` when the output is a little-endian byte string. `b94913af` vs `af1349b9` — a
   byte reversal, not a math error.

**A rate means nothing until the digest matches.** That is now three for three.

---

## Where the remaining headroom is, per algorithm

| algorithm | family | hot loop | technique applies? | measured |
|---|---|---|---|---|
| keccak (SHA3x, KarlsenHashV2) | permutation | 24 rounds, 25 lanes | yes | **2.97x** |
| SHA-256 (GRAM, Radiant) | permutation | 64 rounds, 8 vars | yes | **1.033x** — exhausted |
| BLAKE3 (Alephium, Decred) | permutation | 7 rounds, 16 vars | yes | **4.93x** |
| BLAKE2b (ZelHash) | permutation | 12 rounds, 16 vars | yes — **untested** | — |
| scrypt (NexaPow) | memory-hard | 2 MiB scratchpad | **no** — memory, not registers | — |
| Ethash / KawPow / ProgPow | DAG | ~64 DAG reads/nonce | **no** — DRAM regime | — |
| Cuckoo family | graph | cycle search | **no** — not hashing | — |
| Equihash (BeamHashIII) | solver | sort-bound | **no** | — |

**Four of the eight families cannot use this technique at all.** That is the honest
boundary: it is a register-residency win for permutation hashes, and nothing else.

---

## Reproduce

```
cd coretex/bench
NVCC=/usr/local/cuda-12.6/bin/nvcc
$NVCC -O3 -arch=sm_89 -Xptxas -v -c sha256_scalar.cu -o /tmp/s.o   # 0 B stack, 40 regs
$NVCC -O3 -arch=sm_89 -o /tmp/v256 verify_sha256.cu && /tmp/v256    # digest match
$NVCC -O3 -arch=sm_89 -o /tmp/s256 sha256_scalar.cu && /tmp/s256    # ~2236 MH/s

$NVCC -O3 -arch=sm_89 -Xptxas -v -c blake3_scalar.cu -o /tmp/b.o   # 0 B stack, 72 regs
$NVCC -O3 -arch=sm_89 -o /tmp/vb3 verify_blake3.cu && /tmp/vb3      # af1349b9...
$NVCC -O3 -arch=sm_89 -o /tmp/b3 blake3_scalar.cu && /tmp/b3        # ~3065 MH/s
```
