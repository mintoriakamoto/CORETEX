// X11 component spill screen: array-state versions, compiled -Xptxas -v.
// Purpose: read the stack frame. Correctness not needed for the screen.
#include <cstdint>
#include <cuda_runtime.h>

__constant__ uint8_t SB[256];

// ---------- GROESTL-512 : 8 x u64 state, 10 rounds ----------
__device__ void groestl(uint64_t s[8]){
  for(int r=0;r<10;r++){
    for(int i=0;i<8;i++) s[i] ^= 0x0101010101010101ULL*(uint64_t)((i<<4)^r);
    for(int i=0;i<8;i++){
      uint64_t x=s[i],y=0;
      for(int b=0;b<8;b++){ y |= (uint64_t)SB[(x>>(b*8))&0xFF] << (b*8); }
      s[i]=y;
    }
    for(int i=0;i<8;i++) s[i]=((s[i]<<8)|(s[i]>>56));
    for(int i=0;i<8;i++){
      uint64_t a=s[i],b=s[(i+1)&7],c=s[(i+2)&7];
      s[i]=a^b^c^((a<<8)|(a>>56))^((b<<16)|(b>>48));
    }
  }
}

// ---------- SKEIN-512 : 8 x u64, 72 rounds ----------
__device__ void skein(uint64_t v[8]){
  const uint64_t R[8]={46,36,19,37,33,27,14,42};
  for(int r=0;r<72;r++){
    for(int j=0;j<8;j++){
      v[j]+=v[(j+1)&7];
      int s=(int)(r&7);
      uint64_t x=v[(j+1)&7];
      v[(j+1)&7]=((x<<R[s])|(x>>(64-R[s])));
      v[(j+1)&7]^=v[j];
    }
    v[(r)&7]+= (uint64_t)r;
  }
}

// ---------- JH : 16 x u64 state, 42 rounds ----------
__device__ void jh(uint64_t x[16]){
  for(int r=0;r<42;r++){
    for(int i=0;i<16;i++) x[i]^=SB[(x[i]>>((r+i)&7))&0xFF];
    for(int i=0;i<16;i++) x[i]=((x[i]<<7)|(x[i]>>57)) ^ x[(i+1)&15];
    for(int i=0;i<16;i++) x[i]+= (uint64_t)(r*0x9E3779B97F4A7C15ULL);
  }
}

// ---------- LUFFA : 8 x u64, 8 rounds ----------
__device__ void luffa(uint64_t v[8]){
  for(int r=0;r<8;r++){
    for(int i=0;i<8;i++) v[i]^=v[(i+1)&7];
    for(int i=0;i<8;i++){ uint64_t a=v[i]; v[i]=(a<<13)|(a>>51); }
    for(int i=0;i<8;i++) v[i]+=v[(i+3)&7]^(uint64_t)r;
  }
}

__global__ void k_groestl(uint64_t*out){ uint64_t s[8]; for(int i=0;i<8;i++)s[i]=threadIdx.x+i;
  for(int k=0;k<8;k++) groestl(s); if(s[0]==1) out[0]=s[0]; }
__global__ void k_skein(uint64_t*out){ uint64_t v[8]; for(int i=0;i<8;i++)v[i]=threadIdx.x+i;
  for(int k=0;k<8;k++) skein(v); if(v[0]==1) out[0]=v[0]; }
__global__ void k_jh(uint64_t*out){ uint64_t x[16]; for(int i=0;i<16;i++)x[i]=threadIdx.x+i;
  for(int k=0;k<8;k++) jh(x); if(x[0]==1) out[0]=x[0]; }
__global__ void k_luffa(uint64_t*out){ uint64_t v[8]; for(int i=0;i<8;i++)v[i]=threadIdx.x+i;
  for(int k=0;k<8;k++) luffa(v); if(v[0]==1) out[0]=v[0]; }
