// Full SHA3-256 over a 32-byte input: absorb + pad + permute + squeeze.
// This is the honest per-hash cost for keccak-family coins (KarlsenHashV2, Sha3x).
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

#define ROTL64(x,y) (((x) << (y)) | ((x) >> (64-(y))))

__constant__ uint64_t RC[24] = {
  0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
  0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL,
  0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000000aULL,
  0x000000008000808bULL,0x800000000000008bULL,0x8000000000008089ULL,0x8000000000008003ULL,
  0x8000000000008002ULL,0x8000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
  0x8000000080008081ULL,0x8000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
};
__constant__ int PI[24]  = {10,7,11,17,18,3,5,16,8,21,24,4,15,23,19,13,12,2,20,14,22,9,6,1};
__constant__ int RHO[24] = {1,3,6,10,15,21,28,36,45,55,2,14,27,41,56,8,25,43,62,18,39,61,20,44};

__device__ __forceinline__ void keccakf(uint64_t s[25]) {
  uint64_t bc[5], t;
  #pragma unroll 1
  for (int r = 0; r < 24; r++) {
    #pragma unroll
    for (int i = 0; i < 5; i++) bc[i] = s[i] ^ s[i+5] ^ s[i+10] ^ s[i+15] ^ s[i+20];
    #pragma unroll
    for (int i = 0; i < 5; i++) {
      t = bc[(i+4)%5] ^ ROTL64(bc[(i+1)%5], 1);
      #pragma unroll
      for (int j = 0; j < 25; j += 5) s[j+i] ^= t;
    }
    t = s[1];
    #pragma unroll
    for (int i = 0; i < 24; i++) {
      int j = PI[i]; bc[0] = s[j]; s[j] = ROTL64(t, RHO[i]); t = bc[0];
    }
    #pragma unroll
    for (int j = 0; j < 25; j += 5) {
      #pragma unroll
      for (int i = 0; i < 5; i++) bc[i] = s[j+i];
      #pragma unroll
      for (int i = 0; i < 5; i++) s[j+i] = bc[i] ^ ((~bc[(i+1)%5]) & bc[(i+2)%5]);
    }
    s[0] ^= RC[r];
  }
}

// sha3-256 of a 32-byte message. 136-byte rate => message + pad fits one block.
__global__ void sha3_bench(unsigned long long *out, int reps) {
  uint64_t s[25], h0;
  uint32_t n = blockIdx.x * blockDim.x + threadIdx.x;
  uint64_t base = (uint64_t)n * 0x9E3779B97F4A7C15ULL;
  uint64_t acc = 0;
  for (int k = 0; k < reps; k++) {
    // explicit lane init: keeps the whole state in registers
    s[0] = base + (uint64_t)k;
    s[1] = base ^ 0x1111111111111111ULL;
    s[2] = base ^ 0x2222222222222222ULL;
    s[3] = base ^ 0x3333333333333333ULL;
    s[4] = 0x06ULL;                       // SHA3 domain pad
    s[5]  = 0; s[6]  = 0; s[7]  = 0; s[8]  = 0; s[9]  = 0;
    s[10] = 0; s[11] = 0; s[12] = 0; s[13] = 0; s[14] = 0; s[15] = 0;
    s[16] = 0x8000000000000000ULL;        // final bit
    s[17] = 0; s[18] = 0; s[19] = 0; s[20] = 0;
    s[21] = 0; s[22] = 0; s[23] = 0; s[24] = 0;
    keccakf(s);
    acc ^= s[0];                          // independent hashes, no serial chain
  }
  if (acc == 0xdeadbeefdeadbeefULL) out[n & 1023] = acc;
}

int main() {
  cudaDeviceProp p; cudaGetDeviceProperties(&p, 0);
  int block = 256, grid = 2048, reps = 64;
  unsigned long long *out; cudaMalloc(&out, 1024*sizeof(unsigned long long));
  sha3_bench<<<grid, block>>>(out, 1); cudaDeviceSynchronize();
  cudaEvent_t a, b; cudaEventCreate(&a); cudaEventCreate(&b);
  cudaEventRecord(a);
  for (int it = 0; it < 5; it++) sha3_bench<<<grid, block>>>(out, reps);
  cudaEventRecord(b); cudaEventSynchronize(b);
  float ms; cudaEventElapsedTime(&ms, a, b);
  double hashes = (double)grid * block * reps * 5, sec = ms / 1000.0;
  printf("sha3-256 (32B input): %.2f MH/s   [%.2f ms]\n", hashes / sec / 1e6, ms);
  return 0;
}
