// Break-even: how many dependent ALU ops must one L1 gather replace to pay for itself?
// Same total work per row, so the only variable is ops-vs-gather.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>

__constant__ uint64_t TBL[256];

// ALU path: K dependent xor/rotate ops on the row value.
template<int K>
__global__ void alu_kernel(const uint64_t *in, uint64_t *out, int n) {
  int i = blockIdx.x * blockDim.x + threadIdx.x;
  if (i >= n) return;
  uint64_t x = in[i];
  #pragma unroll
  for (int k = 0; k < K; k++) {
    x ^= (x << 13) | (x >> 51);
    x += 0x9E3779B97F4A7C15ULL + k;
  }
  out[i] = x;
}

// LUT path: one gather replaces the whole chain (approximation of the same shape).
__global__ void lut_kernel(const uint64_t *in, uint64_t *out, int n) {
  int i = blockIdx.x * blockDim.x + threadIdx.x;
  if (i >= n) return;
  out[i] = TBL[(in[i] >> 56) & 0xFF];
}

template<int K> float bench_alu(const uint64_t *in, uint64_t *out, int n) {
  cudaEvent_t a,b; cudaEventCreate(&a); cudaEventCreate(&b);
  alu_kernel<K><<<(n+255)/256,256>>>(in,out,n); cudaDeviceSynchronize();
  cudaEventRecord(a);
  for (int it=0; it<20; it++) alu_kernel<K><<<(n+255)/256,256>>>(in,out,n);
  cudaEventRecord(b); cudaEventSynchronize(b);
  float ms; cudaEventElapsedTime(&ms,a,b); return ms/20.0f;
}

int main() {
  const int n = 1 << 19;                       // 4 MiB in + 4 MiB out = 8 MiB (L2-resident)
  uint64_t *d_in, *d_out, *h_tbl = new uint64_t[256];
  for (int i=0;i<256;i++) h_tbl[i] = (uint64_t)i * 0x9E3779B97F4A7C15ULL;
  cudaMemcpyToSymbol(TBL, h_tbl, sizeof(h_tbl));
  cudaMalloc(&d_in, n*8); cudaMalloc(&d_out, n*8);
  cudaMemset(d_in, 0x5A, n*8);

  cudaEvent_t a,b; cudaEventCreate(&a); cudaEventCreate(&b);
  lut_kernel<<<(n+255)/256,256>>>(d_in,d_out,n); cudaDeviceSynchronize();
  cudaEventRecord(a);
  for (int it=0; it<20; it++) lut_kernel<<<(n+255)/256,256>>>(d_in,d_out,n);
  cudaEventRecord(b); cudaEventSynchronize(b);
  float lut_ms; cudaEventElapsedTime(&lut_ms,a,b); lut_ms/=20.0f;

  printf("rows=%d  gather-only: %.3f ms  (%.1f GB/s)\n\n", n, lut_ms, n*16.0/(lut_ms/1000.0)/1e9);
  printf("%6s %10s %10s %10s\n","K ops","alu ms","vs gather","winner");
  for (int K : {1,2,4,8,16,32,64}) {
    float ms;
    switch(K){
      case 1: ms=bench_alu<1>(d_in,d_out,n); break;
      case 2: ms=bench_alu<2>(d_in,d_out,n); break;
      case 4: ms=bench_alu<4>(d_in,d_out,n); break;
      case 8: ms=bench_alu<8>(d_in,d_out,n); break;
      case 16: ms=bench_alu<16>(d_in,d_out,n); break;
      case 32: ms=bench_alu<32>(d_in,d_out,n); break;
      default: ms=bench_alu<64>(d_in,d_out,n); break;
    }
    printf("%6d %10.3f %9.2fx %10s\n", K, ms, lut_ms/ms, ms<lut_ms?"ALU":"LUT");
  }
  return 0;
}
