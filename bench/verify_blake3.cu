// BLAKE3 compression: 16 named state words, 7 rounds, fully unrolled.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>
#define ROR(x,n) (((x) >> (n)) | ((x) << (32-(n))))
#define G(a,b,c,d,x,y) \
  a=a+b+x; d=ROR(d^a,16); c=c+d; b=ROR(b^c,12); \
  a=a+b+y; d=ROR(d^a,8);  c=c+d; b=ROR(b^c,7);
__device__ __forceinline__ void b3(uint32_t &v0,uint32_t &v1,uint32_t &v2,uint32_t &v3,
 uint32_t &v4,uint32_t &v5,uint32_t &v6,uint32_t &v7,uint32_t &v8,uint32_t &v9,
 uint32_t &v10,uint32_t &v11,uint32_t &v12,uint32_t &v13,uint32_t &v14,uint32_t &v15,
 const uint32_t *m){
  // round 0
  G(v0,v4,v8,v12, m[0], m[1]);
  G(v1,v5,v9,v13, m[2], m[3]);
  G(v2,v6,v10,v14, m[4], m[5]);
  G(v3,v7,v11,v15, m[6], m[7]);
  G(v0,v5,v10,v15, m[8], m[9]);
  G(v1,v6,v11,v12, m[10], m[11]);
  G(v2,v7,v8,v13, m[12], m[13]);
  G(v3,v4,v9,v14, m[14], m[15]);
  // round 1
  G(v0,v4,v8,v12, m[2], m[6]);
  G(v1,v5,v9,v13, m[3], m[10]);
  G(v2,v6,v10,v14, m[7], m[0]);
  G(v3,v7,v11,v15, m[4], m[13]);
  G(v0,v5,v10,v15, m[1], m[11]);
  G(v1,v6,v11,v12, m[12], m[5]);
  G(v2,v7,v8,v13, m[9], m[14]);
  G(v3,v4,v9,v14, m[15], m[8]);
  // round 2
  G(v0,v4,v8,v12, m[3], m[4]);
  G(v1,v5,v9,v13, m[10], m[12]);
  G(v2,v6,v10,v14, m[13], m[2]);
  G(v3,v7,v11,v15, m[7], m[14]);
  G(v0,v5,v10,v15, m[6], m[5]);
  G(v1,v6,v11,v12, m[9], m[0]);
  G(v2,v7,v8,v13, m[11], m[15]);
  G(v3,v4,v9,v14, m[8], m[1]);
  // round 3
  G(v0,v4,v8,v12, m[10], m[7]);
  G(v1,v5,v9,v13, m[12], m[9]);
  G(v2,v6,v10,v14, m[14], m[3]);
  G(v3,v7,v11,v15, m[13], m[15]);
  G(v0,v5,v10,v15, m[4], m[0]);
  G(v1,v6,v11,v12, m[11], m[2]);
  G(v2,v7,v8,v13, m[5], m[8]);
  G(v3,v4,v9,v14, m[1], m[6]);
  // round 4
  G(v0,v4,v8,v12, m[12], m[13]);
  G(v1,v5,v9,v13, m[9], m[11]);
  G(v2,v6,v10,v14, m[15], m[10]);
  G(v3,v7,v11,v15, m[14], m[8]);
  G(v0,v5,v10,v15, m[7], m[2]);
  G(v1,v6,v11,v12, m[5], m[3]);
  G(v2,v7,v8,v13, m[0], m[1]);
  G(v3,v4,v9,v14, m[6], m[4]);
  // round 5
  G(v0,v4,v8,v12, m[9], m[14]);
  G(v1,v5,v9,v13, m[11], m[5]);
  G(v2,v6,v10,v14, m[8], m[12]);
  G(v3,v7,v11,v15, m[15], m[1]);
  G(v0,v5,v10,v15, m[13], m[3]);
  G(v1,v6,v11,v12, m[0], m[10]);
  G(v2,v7,v8,v13, m[2], m[6]);
  G(v3,v4,v9,v14, m[4], m[7]);
  // round 6
  G(v0,v4,v8,v12, m[11], m[15]);
  G(v1,v5,v9,v13, m[5], m[0]);
  G(v2,v6,v10,v14, m[1], m[9]);
  G(v3,v7,v11,v15, m[8], m[6]);
  G(v0,v5,v10,v15, m[14], m[10]);
  G(v1,v6,v11,v12, m[2], m[12]);
  G(v2,v7,v8,v13, m[3], m[4]);
  G(v3,v4,v9,v14, m[7], m[13]);
}

__global__ void one(uint32_t *out){
  uint32_t v0=0x6a09e667u;
  uint32_t v1=0xbb67ae85u;
  uint32_t v2=0x3c6ef372u;
  uint32_t v3=0xa54ff53au;
  uint32_t v4=0x510e527fu;
  uint32_t v5=0x9b05688cu;
  uint32_t v6=0x1f83d9abu;
  uint32_t v7=0x5be0cd19u;
  uint32_t v8=0x6a09e667u;
  uint32_t v9=0xbb67ae85u;
  uint32_t v10=0x3c6ef372u;
  uint32_t v11=0xa54ff53au;
  uint32_t v12=0,v13=0,v14=0,v15=11;
  uint32_t m[16]; for(int i=0;i<16;i++) m[i]=0;
  b3(v0,v1,v2,v3,v4,v5,v6,v7,v8,v9,v10,v11,v12,v13,v14,v15,m);
  out[0]=v0^v8; out[1]=v1^v9; out[2]=v2^v10; out[3]=v3^v11;
  out[4]=v4^v12; out[5]=v5^v13; out[6]=v6^v14; out[7]=v7^v15;
}
int main(){uint32_t *d,*h; h=(uint32_t*)malloc(32); cudaMalloc(&d,32);
  one<<<1,1>>>(d); cudaDeviceSynchronize(); cudaMemcpy(h,d,32,cudaMemcpyDeviceToHost);
  printf("digest: "); for(int i=0;i<8;i++) for(int b=0;b<4;b++) printf("%02x",(unsigned)((h[i]>>(8*b))&0xFF)); printf("\n"); return 0;}
