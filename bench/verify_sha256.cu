// SHA-256 compression, 8 named working scalars + 16 named schedule words.
// Same technique as the keccak win: no addressable array => no local memory.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>
#define ROR(x,n) (((x) >> (n)) | ((x) << (32-(n))))
#define S0(x) (ROR(x,7)^ROR(x,18)^((x)>>3))
#define S1(x) (ROR(x,17)^ROR(x,19)^((x)>>10))
#define s0(x) (ROR(x,2)^ROR(x,13)^ROR(x,22))
#define s1(x) (ROR(x,6)^ROR(x,11)^ROR(x,25))
__constant__ uint32_t KC[64]={0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
__device__ __forceinline__ void sha256_block(uint32_t &h0,uint32_t &h1,uint32_t &h2,uint32_t &h3,
  uint32_t &h4,uint32_t &h5,uint32_t &h6,uint32_t &h7,
  uint32_t &w0,uint32_t &w1,uint32_t &w2,uint32_t &w3,uint32_t &w4,uint32_t &w5,uint32_t &w6,uint32_t &w7,
  uint32_t &w8,uint32_t &w9,uint32_t &w10,uint32_t &w11,uint32_t &w12,uint32_t &w13,uint32_t &w14,uint32_t &w15){
  uint32_t a=h0,b=h1,c=h2,d=h3,e=h4,f=h5,g=h6,h=h7,t1,t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[0] + w0;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[1] + w1;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[2] + w2;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[3] + w3;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[4] + w4;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[5] + w5;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[6] + w6;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[7] + w7;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[8] + w8;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[9] + w9;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[10] + w10;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[11] + w11;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[12] + w12;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[13] + w13;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[14] + w14;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[15] + w15;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w0 = w0 + S0(w1) + S1(w14) + w9;   // sigma on w0
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[16] + w0;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w1 = w1 + S0(w2) + S1(w15) + w10;   // sigma on w1
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[17] + w1;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w2 = w2 + S0(w3) + S1(w0) + w11;   // sigma on w2
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[18] + w2;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w3 = w3 + S0(w4) + S1(w1) + w12;   // sigma on w3
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[19] + w3;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w4 = w4 + S0(w5) + S1(w2) + w13;   // sigma on w4
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[20] + w4;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w5 = w5 + S0(w6) + S1(w3) + w14;   // sigma on w5
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[21] + w5;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w6 = w6 + S0(w7) + S1(w4) + w15;   // sigma on w6
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[22] + w6;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w7 = w7 + S0(w8) + S1(w5) + w0;   // sigma on w7
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[23] + w7;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w8 = w8 + S0(w9) + S1(w6) + w1;   // sigma on w8
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[24] + w8;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w9 = w9 + S0(w10) + S1(w7) + w2;   // sigma on w9
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[25] + w9;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w10 = w10 + S0(w11) + S1(w8) + w3;   // sigma on w10
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[26] + w10;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w11 = w11 + S0(w12) + S1(w9) + w4;   // sigma on w11
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[27] + w11;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w12 = w12 + S0(w13) + S1(w10) + w5;   // sigma on w12
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[28] + w12;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w13 = w13 + S0(w14) + S1(w11) + w6;   // sigma on w13
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[29] + w13;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w14 = w14 + S0(w15) + S1(w12) + w7;   // sigma on w14
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[30] + w14;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w15 = w15 + S0(w0) + S1(w13) + w8;   // sigma on w15
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[31] + w15;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w0 = w0 + S0(w1) + S1(w14) + w9;   // sigma on w0
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[32] + w0;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w1 = w1 + S0(w2) + S1(w15) + w10;   // sigma on w1
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[33] + w1;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w2 = w2 + S0(w3) + S1(w0) + w11;   // sigma on w2
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[34] + w2;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w3 = w3 + S0(w4) + S1(w1) + w12;   // sigma on w3
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[35] + w3;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w4 = w4 + S0(w5) + S1(w2) + w13;   // sigma on w4
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[36] + w4;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w5 = w5 + S0(w6) + S1(w3) + w14;   // sigma on w5
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[37] + w5;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w6 = w6 + S0(w7) + S1(w4) + w15;   // sigma on w6
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[38] + w6;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w7 = w7 + S0(w8) + S1(w5) + w0;   // sigma on w7
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[39] + w7;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w8 = w8 + S0(w9) + S1(w6) + w1;   // sigma on w8
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[40] + w8;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w9 = w9 + S0(w10) + S1(w7) + w2;   // sigma on w9
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[41] + w9;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w10 = w10 + S0(w11) + S1(w8) + w3;   // sigma on w10
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[42] + w10;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w11 = w11 + S0(w12) + S1(w9) + w4;   // sigma on w11
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[43] + w11;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w12 = w12 + S0(w13) + S1(w10) + w5;   // sigma on w12
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[44] + w12;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w13 = w13 + S0(w14) + S1(w11) + w6;   // sigma on w13
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[45] + w13;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w14 = w14 + S0(w15) + S1(w12) + w7;   // sigma on w14
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[46] + w14;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w15 = w15 + S0(w0) + S1(w13) + w8;   // sigma on w15
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[47] + w15;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w0 = w0 + S0(w1) + S1(w14) + w9;   // sigma on w0
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[48] + w0;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w1 = w1 + S0(w2) + S1(w15) + w10;   // sigma on w1
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[49] + w1;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w2 = w2 + S0(w3) + S1(w0) + w11;   // sigma on w2
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[50] + w2;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w3 = w3 + S0(w4) + S1(w1) + w12;   // sigma on w3
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[51] + w3;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w4 = w4 + S0(w5) + S1(w2) + w13;   // sigma on w4
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[52] + w4;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w5 = w5 + S0(w6) + S1(w3) + w14;   // sigma on w5
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[53] + w5;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w6 = w6 + S0(w7) + S1(w4) + w15;   // sigma on w6
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[54] + w6;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w7 = w7 + S0(w8) + S1(w5) + w0;   // sigma on w7
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[55] + w7;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w8 = w8 + S0(w9) + S1(w6) + w1;   // sigma on w8
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[56] + w8;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w9 = w9 + S0(w10) + S1(w7) + w2;   // sigma on w9
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[57] + w9;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w10 = w10 + S0(w11) + S1(w8) + w3;   // sigma on w10
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[58] + w10;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w11 = w11 + S0(w12) + S1(w9) + w4;   // sigma on w11
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[59] + w11;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w12 = w12 + S0(w13) + S1(w10) + w5;   // sigma on w12
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[60] + w12;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w13 = w13 + S0(w14) + S1(w11) + w6;   // sigma on w13
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[61] + w13;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w14 = w14 + S0(w15) + S1(w12) + w7;   // sigma on w14
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[62] + w14;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  w15 = w15 + S0(w0) + S1(w13) + w8;   // sigma on w15
  t1 = h + s1(e) + (((f^g)&e)^g) + KC[63] + w15;
  t2 = s0(a) + ((a&b)^(a&c)^(b&c));
  h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
  h0+=a;h1+=b;h2+=c;h3+=d;h4+=e;h5+=f;h6+=g;h7+=h; }
__global__ void one(const unsigned long long *m, unsigned int *out){
  uint32_t h0=0x6a09e667,h1=0xbb67ae85,h2=0x3c6ef372,h3=0xa54ff53a,
           h4=0x510e527f,h5=0x9b05688c,h6=0x1f83d9ab,h7=0x5be0cd19;
  uint32_t w0,w1,w2,w3,w4,w5,w6,w7,w8,w9,w10,w11,w12,w13,w14,w15;
  #define BS(x) (__byte_perm((x),0,0x0123))
  w0=BS((uint32_t)m[0]); w1=BS((uint32_t)(m[0]>>32));
  w2=BS((uint32_t)m[1]); w3=BS((uint32_t)(m[1]>>32));
  w4=BS((uint32_t)m[2]); w5=BS((uint32_t)(m[2]>>32));
  w6=BS((uint32_t)m[3]); w7=BS((uint32_t)(m[3]>>32));
  w8=0x80000000; w9=0;w10=0;w11=0;w12=0;w13=0;w14=0;w15=0x00000100;
  sha256_block(h0,h1,h2,h3,h4,h5,h6,h7,w0,w1,w2,w3,w4,w5,w6,w7,w8,w9,w10,w11,w12,w13,w14,w15);
  out[0]=h0;out[1]=h1;out[2]=h2;out[3]=h3;out[4]=h4;out[5]=h5;out[6]=h6;out[7]=h7;
}
int main(){
  unsigned long long hm[4],*dm; unsigned int *do_,ho[8];
  for(int i=0;i<4;i++){hm[i]=0;for(int b=0;b<8;b++)hm[i]|=(unsigned long long)((i*8+b)&0xFF)<<(8*b);}
  cudaMalloc(&dm,32); cudaMalloc(&do_,32);
  cudaMemcpy(dm,hm,32,cudaMemcpyHostToDevice);
  one<<<1,1>>>(dm,do_); cudaDeviceSynchronize();
  cudaMemcpy(ho,do_,32,cudaMemcpyDeviceToHost);
  printf("digest: "); for(int i=0;i<8;i++) printf("%08x",ho[i]); printf("\n"); return 0;
}
