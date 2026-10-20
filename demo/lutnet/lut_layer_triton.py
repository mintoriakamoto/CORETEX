# Copyright (c) 2026 Jonathan Cook. UNTESTED: written without a GPU in the authoring environment.
# One LUT layer as a Triton gather kernel. bits_in: (B, n_in) uint8; conn: (n_out, K) int32;
# table: (n_out, 2**K) uint8; bits_out: (B, n_out) uint8. Verify against lutnet.hard_forward before use.
import triton
import triton.language as tl

@triton.jit
def _lut_layer(bits_in, conn, table, bits_out, B, n_in, n_out,
               K: tl.constexpr, BLOCK_B: tl.constexpr, BLOCK_O: tl.constexpr):
    pid_b = tl.program_id(0)
    pid_o = tl.program_id(1)
    rb = pid_b * BLOCK_B + tl.arange(0, BLOCK_B)
    ro = pid_o * BLOCK_O + tl.arange(0, BLOCK_O)
    mb = rb < B
    mo = ro < n_out
    idx = tl.zeros((BLOCK_B, BLOCK_O), dtype=tl.int32)
    for k in tl.static_range(K):
        src = tl.load(conn + ro * K + k, mask=mo, other=0)            # (BLOCK_O,)
        bit = tl.load(bits_in + rb[:, None] * n_in + src[None, :],
                      mask=mb[:, None] & mo[None, :], other=0).to(tl.int32)
        idx = idx | (bit << k)
    out = tl.load(table + ro[None, :] * (1 << K) + idx,
                  mask=mb[:, None] & mo[None, :], other=0)
    tl.store(bits_out + rb[:, None] * n_out + ro[None, :], out,
             mask=mb[:, None] & mo[None, :])
