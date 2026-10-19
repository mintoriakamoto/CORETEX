// GPU ceiling test for the integer decision kernel: DRAM-bound vs ALU-bound (fused).
// Build: nvcc -O3 -arch=native bench/gpu_ballot_ceiling.cu -o gbc && ./gbc
//
// A) DRAM : read u16 states, warp __ballot_sync packs 32 decisions -> one u32 (1 bit/decision out)
// B) FUSED: states generated in registers (stands in for a producer kernel); nothing read or written
//           except one atomic per block. This is the ALU ceiling.
//
// Guard against the void "41,717 Gops/s" class of error: the generator seed is a runtime argument,
// and B's total approval count is checked against a CPU recount on the same generator.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <vector>

__host__ __device__ __forceinline__ bool dec(uint32_t s) {
    uint32_t t = s & 127u, r = (s >> 7) & 127u;
    return (s < 16384u) & ((int)(5 * t) - (int)(4 * r) >= 143);   // == (-1143 + 40t - 32r > 0) && blk == 0
}
__host__ __device__ __forceinline__ uint32_t gen(uint64_t i, uint32_t seed) {
    return (uint32_t)((i * 40503ull) ^ seed) & 0xFFFFu;
}

__global__ void k_dram(const uint16_t* __restrict__ in, uint32_t* __restrict__ out, size_t n) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x, stride = (size_t)gridDim.x * blockDim.x;
    for (; i < n; i += stride) {
        uint32_t m = __ballot_sync(0xffffffffu, dec(in[i]));
        if ((threadIdx.x & 31) == 0) out[i >> 5] = m;
    }
}

__global__ void k_fused(size_t n, uint32_t seed, unsigned long long* total) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x, stride = (size_t)gridDim.x * blockDim.x;
    uint32_t c = 0;
    for (; i < n; i += stride) c += __popc(__ballot_sync(0xffffffffu, dec(gen(i, seed)))) * ((threadIdx.x & 31) == 0);
    __shared__ unsigned long long s;
    if (threadIdx.x == 0) s = 0;
    __syncthreads();
    atomicAdd(&s, (unsigned long long)c);
    __syncthreads();
    if (threadIdx.x == 0) atomicAdd(total, s);
}

#define CK(x) do { cudaError_t e = (x); if (e) { printf("%s\n", cudaGetErrorString(e)); return 1; } } while (0)

int main(int argc, char** argv) {
    uint32_t seed = argc > 1 ? atoi(argv[1]) : 12345;
    cudaDeviceProp p; CK(cudaGetDeviceProperties(&p, 0));
    int blocks = p.multiProcessorCount * 32, threads = 256;
    printf("%s  SMs=%d\n", p.name, p.multiProcessorCount);

    // exhaustive correctness on device-identical function (host build of dec)
    int mism = 0;
    for (uint32_t s = 0; s < 65536; s++) {
        int t = s & 127, r = (s >> 7) & 127;
        mism += dec(s) != ((s >> 14 == 0) && (-0.9 + 4.0 * (t / 127.0) - 3.2 * (r / 127.0) > 0.0));
    }
    printf("exhaustive: %d / 65536\n", mism);

    cudaEvent_t a, b; cudaEventCreate(&a); cudaEventCreate(&b); float ms, best;

    // A) DRAM
    size_t n = 1ull << 30;
    std::vector<uint16_t> h(n); uint64_t x = 88172645463325252ull;
    for (auto& v : h) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; v = (uint16_t)x; }
    uint16_t* din; uint32_t* dout; CK(cudaMalloc(&din, n * 2)); CK(cudaMalloc(&dout, n / 8));
    CK(cudaMemcpy(din, h.data(), n * 2, cudaMemcpyHostToDevice));
    best = 1e9;
    for (int k = 0; k < 10; k++) {
        cudaEventRecord(a); k_dram<<<blocks, threads>>>(din, dout, n); cudaEventRecord(b);
        cudaEventSynchronize(b); cudaEventElapsedTime(&ms, a, b); if (ms < best) best = ms;
    }
    std::vector<uint32_t> o(n / 32); CK(cudaMemcpy(o.data(), dout, n / 8, cudaMemcpyDeviceToHost));
    size_t bad = 0; for (size_t i = 0; i < n; i++) bad += ((o[i >> 5] >> (i & 31)) & 1) != dec(h[i]);
    printf("A DRAM  ballot 1-bit : %8.2fe9 dec/s  %7.1f GB/s  mismatches %zu\n",
           n / (best * 1e-3) / 1e9, 2.125 * n / (best * 1e-3) / 1e9, bad);

    // B) FUSED
    size_t nf = 1ull << 36; unsigned long long* dt; CK(cudaMalloc(&dt, 8)); unsigned long long got = 0;
    best = 1e9;
    for (int k = 0; k < 5; k++) {
        CK(cudaMemset(dt, 0, 8));
        cudaEventRecord(a); k_fused<<<blocks, threads>>>(nf, seed, dt); cudaEventRecord(b);
        cudaEventSynchronize(b); cudaEventElapsedTime(&ms, a, b); if (ms < best) best = ms;
    }
    CK(cudaMemcpy(&got, dt, 8, cudaMemcpyDeviceToHost));
    // gen() is periodic in i with period 65536 (40503 odd): exact CPU recount without 2^36 work
    unsigned long long per = 0; for (uint64_t i = 0; i < 65536; i++) per += dec(gen(i, seed));
    unsigned long long want = per * (nf / 65536);
    printf("B FUSED ALU ceiling  : %8.2fe9 dec/s  count %s (%llu vs %llu)\n",
           nf / (best * 1e-3) / 1e9, got == want ? "MATCH" : "MISMATCH", got, want);
    return 0;
}
