// Bits-per-field IS the design variable. Index needs 10 bits (1024 entries).
// u32=32b, u16=16b, packed=10b, u8=8b. Same table, same work.
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cuda_runtime.h>
const int N=1<<22, TBL=1024, MASK=3, IBITS=10;

__global__ void k32(const uint16_t* __restrict__ t,const uint32_t* __restrict__ in,uint8_t* __restrict__ o,int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n)return; uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){int j=i+k; if(j<n) b|=(uint8_t)(((t[in[j]]>>8)&MASK)<<(k*2));}
  o[q]=b; }
__global__ void k16(const uint16_t* __restrict__ t,const uint16_t* __restrict__ in,uint8_t* __restrict__ o,int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n)return; uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){int j=i+k; if(j<n) b|=(uint8_t)(((t[in[j]]>>8)&MASK)<<(k*2));}
  o[q]=b; }
// packed 10-bit: 3 indices per uint32 (30 bits used, 2 wasted)
__global__ void k10(const uint16_t* __restrict__ t,const uint32_t* __restrict__ in,uint8_t* __restrict__ o,int n){
  int q=blockIdx.x*blockDim.x+threadIdx.x; int i=q*4; if(i>=n)return; uint8_t b=0;
  #pragma unroll
  for(int k=0;k<4;k++){
    int j=i+k; if(j>=n) break;
    int word=j/3, slot=j%3;
    uint32_t idx=(in[word]>>(slot*IBITS))&((1u<<IBITS)-1);
    b|=(uint8_t)(((t[idx]>>8)&MASK)<<(k*2));
  }
  o[q]=b; }
int main(){
  uint16_t* ht=(uint16_t*)malloc(TBL*2); for(int i=0;i<TBL;i++) ht[i]=(uint16_t)(i*37);
  uint32_t* h32=(uint32_t*)malloc((size_t)N*4);
  uint16_t* h16=(uint16_t*)malloc((size_t)N*2);
  uint32_t* h10=(uint32_t*)malloc((size_t)((N+2)/3)*4);
  srand(5);
  for(int i=0;i<N;i++){ uint32_t v=(uint32_t)(rand()%TBL); h32[i]=v; h16[i]=(uint16_t)v; }
  for(int w=0;w<(N+2)/3;w++){ uint32_t wd=0;
    for(int s=0;s<3;s++){ int i=w*3+s; if(i<N) wd|=((uint32_t)(rand()%TBL))<<(s*IBITS); }
    h10[w]=wd; }
  uint16_t*dt; uint32_t*d32; uint16_t*d16; uint32_t*d10; uint8_t*dout;
  cudaMalloc(&dt,TBL*2); cudaMalloc(&d32,(size_t)N*4); cudaMalloc(&d16,(size_t)N*2);
  cudaMalloc(&d10,(size_t)((N+2)/3)*4); cudaMalloc(&dout,N);
  cudaMemcpy(dt,ht,TBL*2,cudaMemcpyHostToDevice);
  cudaMemcpy(d32,h32,(size_t)N*4,cudaMemcpyHostToDevice);
  cudaMemcpy(d16,h16,(size_t)N*2,cudaMemcpyHostToDevice);
  cudaMemcpy(d10,h10,(size_t)((N+2)/3)*4,cudaMemcpyHostToDevice);
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B); float ms;
  int blk=256,g=(N/4+blk-1)/blk; double base=0;
  // WARM ALL variants (clock ramp + caches) before timing any
  for(int w=0;w<3;w++){ k32<<<g,blk>>>(dt,d32,dout,N); k16<<<g,blk>>>(dt,d16,dout,N); k10<<<g,blk>>>(dt,d10,dout,N); }
  cudaDeviceSynchronize();
  const char* nm[3]={"u32  32 b/idx (4.00 B/dec)","u16  16 b/idx (2.00 B/dec)","pack 10 b/idx (1.25 B/dec)"};
  for(int v=0;v<3;v++){
    cudaEventRecord(A);
    for(int it=0;it<5;it++){
      if(v==0)k32<<<g,blk>>>(dt,d32,dout,N);
      else if(v==1)k16<<<g,blk>>>(dt,d16,dout,N);
      else k10<<<g,blk>>>(dt,d10,dout,N);
    }
    cudaEventRecord(B); cudaEventSynchronize(B); cudaEventElapsedTime(&ms,A,B);
    double r=(double)N*5/(ms/1000.0)/1e9; if(v==0)base=r;
    printf("%s : %8.2f Gdec/s (%5.2fx)\n",nm[v],r,r/base);
  }
  return 0;
}
