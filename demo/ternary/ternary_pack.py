# Copyright (c) 2026 Jonathan Cook. Ternary weight packing: 5 trits per byte via base-3 LUT.
import numpy as np, time, json
# trit value t in {0,1,2} means weight {-1,0,+1}
def unpack_table():
    tab = np.zeros((243, 5), dtype=np.int8)
    for code in range(243):
        c = code
        for j in range(5):
            tab[code, j] = c % 3 - 1
            c //= 3
    return tab
TAB = unpack_table()
def pack(w):                      # w: (n,) int8 in {-1,0,1}, n multiple of 5
    t = (w.reshape(-1, 5) + 1).astype(np.int64)
    code = t[:, 0] + 3 * t[:, 1] + 9 * t[:, 2] + 27 * t[:, 3] + 81 * t[:, 4]
    return code.astype(np.uint8)
def unpack(codes):                # LUT decode: one table lookup per byte
    return TAB[codes].reshape(-1)

rng = np.random.default_rng(0)
n = 5 * 10**6
w = rng.integers(-1, 2, size=n, dtype=np.int8)
packed = pack(w)
roundtrip_ok = np.array_equal(unpack(packed), w)
exhaustive_ok = all(np.array_equal(unpack(pack(np.array(TAB[c], dtype=np.int8))), TAB[c]) for c in range(243))
bits_per_weight = packed.size * 8 / n
ternary_entropy = np.log2(3)
best = 1e9
for _ in range(5):
    t0 = time.perf_counter(); unpack(packed); best = min(best, time.perf_counter()-t0)
res = dict(weights=n, bytes=int(packed.size), bits_per_weight=round(bits_per_weight, 4),
           information_bound_bits=round(float(ternary_entropy), 4), roundtrip_random=bool(roundtrip_ok),
           exhaustive_all_243_codes=bool(exhaustive_ok),
           lut_decode_weights_per_s_numpy=round(n / best))
print(json.dumps(res, indent=1))
json.dump(res, open("/home/user/CORETEX/demo/ternary/results.json", "w"), indent=1)
