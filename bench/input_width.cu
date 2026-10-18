// The unoptimised stream: INPUT width. Same table (2 KiB, L1), same work, only the
// index stream width changes. 4 B/dec is 32 bits to address a 10-bit table.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>
const int N = 1<<22;
const int TBL = 1024;          // 2 KiB, L1-resident
const int MASK = 3;

__global__ void in32(const uint16_t* __restrict__ t, const uint32_t* __restrict__ in,
                     uint8_t* __restrict__ out, int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n) return;
  uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){ int j=i+k; if(j<n) b|=(uint8_t)(((t[in[j]&(TBL-1)]>>8)&MASK)<<(k*2)); }
  out[q]=b;
}
__global__ void in16(const uint16_t* __restrict__ t, const uint16_t* __restrict__ in,
                     uint8_t* __restrict__ out, int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n) return;
  uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){ int j=i+k; if(j<n) b|=(uint8_t)(((t[in[j]&(TBL-1)]>>8)&MASK)<<(k*2)); }
  out[q]=b;
}
__global__ void in8(const uint16_t* __restrict__ t, const uint8_t* __restrict__ in,
                    uint8_t* __restrict__ out, int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n) return;
  uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){ int j=i+k; if(j<n) b|=(uint8_t)(((t[in[j]&(TBL-1)]>>8)&MASK)<<(k*2)); }
  out[q]=b;
}
int main(){
  uint16_t* ht=(uint16_t*)malloc(TBL*2);
  for(int i=0;i<TBL;i++) ht[i]=(uint16_t)(i*37);
  uint32_t* h32=(uint32_t*)malloc((size_t)N*4);
  uint16_t* h16=(uint16_t*)malloc((size_t)N*2);
  uint8_t*  h8 =(uint8_t*)malloc((size_t)N);
  srand(5);
  for(int i=0;i<N;i++){ uint32_t v=(uint32_t)(rand()%TBL); h32[i]=v; h16[i]=(uint16_t)v; h8[i]=(uint8_t)v; }
  uint16_t* dt; uint32_t* d32; uint16_t* d16; uint8_t* d8; uint8_t* dout;
  cudaMalloc(&dt,TBL*2); cudaMalloc(&d32,(size_t)N*4); cudaMalloc(&d16,(size_t)N*2);
  cudaMalloc(&d8,(size_t)N); cudaMalloc(&dout,N);
  cudaMemcpy(dt,ht,TBL*2,cudaMemcpyHostToDevice);
  cudaMemcpy(d32,h32,(size_t)N*4,cudaMemcpyHostToDevice);
  cudaMemcpy(d16,h16,(size_t)N*2,cudaMemcpyHostToDevice);
  cudaMemcpy(d8,h8,(size_t)N,cudaMemcpyHostToDevice);
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B); float ms;
  int blk=256, gQ=(N/4+blk-1)/blk;
  // WARM ALL variants before timing any
  for(int w=0;w<3;w++){ in32<<<gQ,blk>>>(dt,d32,dout,N); in16<<<gQ,blk>>>(dt,d16,dout,N); in8<<<gQ,blk>>>(dt,d8,dout,N); }
  cudaDeviceSynchronize();
  double base=0;
  const char* nm[3]={"input u32 (4.00 B/dec, 32-bit index)","input u16 (2.00 B/dec)              ","input u8  (1.00 B/dec)              "};
  for(int v=0;v<3;v++){
    cudaEventRecord(A);
    for(int it=0;it<5;it++){
      if(v==0) in32<<<gQ,blk>>>(dt,d32,dout,N);
      else if(v==1) in16<<<gQ,blk>>>(dt,d16,dout,N);
      else in8<<<gQ,blk>>>(dt,d8,dout,N);
    }
    cudaEventRecord(B); cudaEventSynchronize(B); cudaEventElapsedTime(&ms,A,B);
    double r=(double)N*5/(ms/1000.0)/1e9; if(v==0) base=r;
    double bprow = (v==0?4.0:v==1?2.0:1.0) + 0.25;
    printf("%s : %8.2f Gdec/s (%5.2fx)  %.2f B/dec total\n", nm[v], r, r/base, bprow);
  }
  return 0;
}
