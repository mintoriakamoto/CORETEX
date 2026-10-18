// Memory transaction quantum: random vs dense gather, typed vector loads, no atomics.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>

template<int E> struct Ld;
template<> struct Ld<1>{  __device__ static uint64_t go(const uint8_t*p){ return *p; } };
template<> struct Ld<2>{  __device__ static uint64_t go(const uint8_t*p){ return *(const uint16_t*)p; } };
template<> struct Ld<4>{  __device__ static uint64_t go(const uint8_t*p){ return *(const uint32_t*)p; } };
template<> struct Ld<8>{  __device__ static uint64_t go(const uint8_t*p){ return *(const uint64_t*)p; } };
template<> struct Ld<16>{ __device__ static uint64_t go(const uint8_t*p){ uint4 v=*(const uint4*)p; return v.x^v.y^v.z^v.w; } };
template<> struct Ld<32>{ __device__ static uint64_t go(const uint8_t*p){ uint4 a=*(const uint4*)p,b=*(const uint4*)(p+16);
                           return a.x^a.y^a.z^a.w^b.x^b.y^b.z^b.w; } };
template<> struct Ld<64>{ __device__ static uint64_t go(const uint8_t*p){ uint64_t s=0;
                           for(int i=0;i<4;i++){ uint4 v=*(const uint4*)(p+i*16); s^=v.x^v.y^v.z^v.w; } return s; } };

template<int E>
__global__ void gather(const uint8_t* __restrict__ buf, const uint32_t* __restrict__ idx,
                       uint64_t* __restrict__ out, int n){
  int i=blockIdx.x*blockDim.x+threadIdx.x;
  if(i>=n) return;
  out[i] = Ld<E>::go(buf + (size_t)idx[i]*E);
}
int main(){
  const size_t BUF=8u<<20; const int N=1<<22;
  uint8_t* dbuf; uint32_t* didx; uint64_t* dout;
  cudaMalloc(&dbuf,BUF); cudaMalloc(&didx,(size_t)N*4); cudaMalloc(&dout,(size_t)N*8);
  cudaMemset(dbuf,0x5a,BUF);
  uint32_t* hidx=(uint32_t*)malloc((size_t)N*4);
  int widths[]={1,2,4,8,16,32,64};
  printf("buffer 8 MiB (L2 = 24 MiB), %d gathers\n\n",N);
  printf("%-7s %12s %12s %10s %10s\n","elem B","random GB/s","dense GB/s","rand/peak","implied Q");
  for(int w=0;w<7;w++){
    int E=widths[w]; int maxi=BUF/E;
    srand(7); for(int i=0;i<N;i++) hidx[i]=(uint32_t)(rand()%maxi);
    cudaMemcpy(didx,hidx,(size_t)N*4,cudaMemcpyHostToDevice);
    cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B); float ms;
    #define RUN(K) gather<K><<<(N+255)/256,256>>>(dbuf,didx,dout,N)
    #define TIME(K) do{ RUN(K); cudaDeviceSynchronize(); \
      cudaEventRecord(A); for(int r=0;r<3;r++) RUN(K); cudaEventRecord(B); \
      cudaEventSynchronize(B); cudaEventElapsedTime(&ms,A,B);}while(0)
    double gb_rand=0,gb_dense=0;
    #define DO(E2) if(E==E2){ TIME(E2); gb_rand=(double)N*E2*3/(ms/1000.0)/1e9; \
      for(int i=0;i<N;i++) hidx[i]=(uint32_t)(i%maxi); \
      cudaMemcpy(didx,hidx,(size_t)N*4,cudaMemcpyHostToDevice); \
      TIME(E2); gb_dense=(double)N*E2*3/(ms/1000.0)/1e9; }
    DO(1) DO(2) DO(4) DO(8) DO(16) DO(32) DO(64)
    double Q = gb_rand>0.01 ? E*gb_dense/gb_rand : 0;
    printf("%-7d %12.1f %12.1f %10.3f %8.0f B\n",E,gb_rand,gb_dense,gb_rand/gb_dense,Q);
  }
  return 0;
}
