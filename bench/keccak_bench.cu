// keccak-f1600 permutation throughput - the hot loop for KarlsenHashV2 and SHA3x.
// One thread = one permutation, state held in registers (no shared memory).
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

__device__ __forceinline__ void keccakf(uint64_t s[25]) {
  uint64_t bc[5], t;
  #pragma unroll 1
  for (int r = 0; r < 24; r++) {
    #pragma unroll
    for (int i = 0; i < 5; i++)
      bc[i] = s[i] ^ s[i+5] ^ s[i+10] ^ s[i+15] ^ s[i+20];
    #pragma unroll
    for (int i = 0; i < 5; i++) {
      t = bc[(i+4)%5] ^ ROTL64(bc[(i+1)%5], 1);
      #pragma unroll
      for (int j = 0; j < 25; j += 5) s[j+i] ^= t;
    }
    t = s[1];
    #pragma unroll
    for (int i = 0; i < 24; i++) {
      const int pi[24] = {10,7,11,17,18,3,5,16,8,21,24,4,15,23,19,13,12,2,20,14,22,9,6,1};
      const int rho[24] = {1,3,6,10,15,21,28,36,45,55,2,14,27,41,56,8,25,43,62,18,39,61,20,44};
      int j = pi[i];
      bc[0] = s[j];
      s[j] = ROTL64(t, rho[i]);
      t = bc[0];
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

__global__ void keccak_bench(unsigned long long *out, int reps) {
  uint64_t s[25];
  #pragma unroll
  for (int i = 0; i < 25; i++) s[i] = (uint64_t)(threadIdx.x + i + blockIdx.x);
  for (int k = 0; k < reps; k++) {
    keccakf(s);
    s[0] ^= (uint64_t)k;   // prevent the compiler hoisting the loop
  }
  if (s[0] == 0xdeadbeefdeadbeefULL) out[threadIdx.x] = s[1];
}

int main() {
  int dev = 0; cudaDeviceProp p; cudaGetDeviceProperties(&p, dev);
  int block = 256, grid = 2048, reps = 64;
  unsigned long long *out; cudaMalloc(&out, block * sizeof(unsigned long long));
  keccak_bench<<<grid, block>>>(out, 1);  // warm
  cudaDeviceSynchronize();

  cudaEvent_t a, b; cudaEventCreate(&a); cudaEventCreate(&b);
  cudaEventRecord(a);
  for (int it = 0; it < 5; it++) keccak_bench<<<grid, block>>>(out, reps);
  cudaEventRecord(b); cudaEventSynchronize(b);
  float ms; cudaEventElapsedTime(&ms, a, b);

  double perms = (double)grid * block * reps * 5;
  double sec = ms / 1000.0;
  printf("%s\n", p.name);
  printf("permutations: %.3e in %.2f ms\n", perms, ms);
  printf("keccak-f1600: %.2f Mperm/s\n", perms / sec / 1e6);
  return 0;
}
