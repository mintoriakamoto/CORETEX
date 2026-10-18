#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>
#define ROTL64(x,y) (((x) << (y)) | ((x) >> (64-(y))))
__device__ __forceinline__ void keccakf_scalar(
    uint64_t &a0,uint64_t &a1,uint64_t &a2,uint64_t &a3,uint64_t &a4,
    uint64_t &a5,uint64_t &a6,uint64_t &a7,uint64_t &a8,uint64_t &a9,
    uint64_t &a10,uint64_t &a11,uint64_t &a12,uint64_t &a13,uint64_t &a14,
    uint64_t &a15,uint64_t &a16,uint64_t &a17,uint64_t &a18,uint64_t &a19,
    uint64_t &a20,uint64_t &a21,uint64_t &a22,uint64_t &a23,uint64_t &a24) {
  uint64_t c0,c1,c2,c3,c4,d0,d1,d2,d3,d4,t; (void)t;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x0000000000000001ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x0000000000008082ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x800000000000808aULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000080008000ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x000000000000808bULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x0000000080000001ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000080008081ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000000008009ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x000000000000008aULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x0000000000000088ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x0000000080008009ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x000000008000000aULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x000000008000808bULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x800000000000008bULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000000008089ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000000008003ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000000008002ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000000000080ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x000000000000800aULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x800000008000000aULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000080008081ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000000008080ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x0000000080000001ULL;
  c0=a0^a5^a10^a15^a20;
  c1=a1^a6^a11^a16^a21;
  c2=a2^a7^a12^a17^a22;
  c3=a3^a8^a13^a18^a23;
  c4=a4^a9^a14^a19^a24;
  d0=c4^ROTL64(c1,1);
  d1=c0^ROTL64(c2,1);
  d2=c1^ROTL64(c3,1);
  d3=c2^ROTL64(c4,1);
  d4=c3^ROTL64(c0,1);
  a0^=d0;
  a1^=d1;
  a2^=d2;
  a3^=d3;
  a4^=d4;
  a5^=d0;
  a6^=d1;
  a7^=d2;
  a8^=d3;
  a9^=d4;
  a10^=d0;
  a11^=d1;
  a12^=d2;
  a13^=d3;
  a14^=d4;
  a15^=d0;
  a16^=d1;
  a17^=d2;
  a18^=d3;
  a19^=d4;
  a20^=d0;
  a21^=d1;
  a22^=d2;
  a23^=d3;
  a24^=d4;
  t=a1;
  {uint64_t cur=a10;a10=ROTL64(t,1);t=cur;}
  {uint64_t cur=a7;a7=ROTL64(t,3);t=cur;}
  {uint64_t cur=a11;a11=ROTL64(t,6);t=cur;}
  {uint64_t cur=a17;a17=ROTL64(t,10);t=cur;}
  {uint64_t cur=a18;a18=ROTL64(t,15);t=cur;}
  {uint64_t cur=a3;a3=ROTL64(t,21);t=cur;}
  {uint64_t cur=a5;a5=ROTL64(t,28);t=cur;}
  {uint64_t cur=a16;a16=ROTL64(t,36);t=cur;}
  {uint64_t cur=a8;a8=ROTL64(t,45);t=cur;}
  {uint64_t cur=a21;a21=ROTL64(t,55);t=cur;}
  {uint64_t cur=a24;a24=ROTL64(t,2);t=cur;}
  {uint64_t cur=a4;a4=ROTL64(t,14);t=cur;}
  {uint64_t cur=a15;a15=ROTL64(t,27);t=cur;}
  {uint64_t cur=a23;a23=ROTL64(t,41);t=cur;}
  {uint64_t cur=a19;a19=ROTL64(t,56);t=cur;}
  {uint64_t cur=a13;a13=ROTL64(t,8);t=cur;}
  {uint64_t cur=a12;a12=ROTL64(t,25);t=cur;}
  {uint64_t cur=a2;a2=ROTL64(t,43);t=cur;}
  {uint64_t cur=a20;a20=ROTL64(t,62);t=cur;}
  {uint64_t cur=a14;a14=ROTL64(t,18);t=cur;}
  {uint64_t cur=a22;a22=ROTL64(t,39);t=cur;}
  {uint64_t cur=a9;a9=ROTL64(t,61);t=cur;}
  {uint64_t cur=a6;a6=ROTL64(t,20);t=cur;}
  {uint64_t cur=a1;a1=ROTL64(t,44);t=cur;}
  {uint64_t v0=a0,v1=a1,v2=a2,v3=a3,v4=a4;
   a0=v0^((~v1)&v2); a1=v1^((~v2)&v3); a2=v2^((~v3)&v4);
   a3=v3^((~v4)&v0); a4=v4^((~v0)&v1);}
  {uint64_t v0=a5,v1=a6,v2=a7,v3=a8,v4=a9;
   a5=v0^((~v1)&v2); a6=v1^((~v2)&v3); a7=v2^((~v3)&v4);
   a8=v3^((~v4)&v0); a9=v4^((~v0)&v1);}
  {uint64_t v0=a10,v1=a11,v2=a12,v3=a13,v4=a14;
   a10=v0^((~v1)&v2); a11=v1^((~v2)&v3); a12=v2^((~v3)&v4);
   a13=v3^((~v4)&v0); a14=v4^((~v0)&v1);}
  {uint64_t v0=a15,v1=a16,v2=a17,v3=a18,v4=a19;
   a15=v0^((~v1)&v2); a16=v1^((~v2)&v3); a17=v2^((~v3)&v4);
   a18=v3^((~v4)&v0); a19=v4^((~v0)&v1);}
  {uint64_t v0=a20,v1=a21,v2=a22,v3=a23,v4=a24;
   a20=v0^((~v1)&v2); a21=v1^((~v2)&v3); a22=v2^((~v3)&v4);
   a23=v3^((~v4)&v0); a24=v4^((~v0)&v1);}
  a0^=0x8000000080008008ULL;
}

__global__ void one_hash(const unsigned long long *m, unsigned long long *out) {
  uint64_t a0,a1,a2,a3,a4,a5,a6,a7,a8,a9,a10,a11,a12,a13,a14,a15,a16,a17,a18,a19,a20,a21,a22,a23,a24;
  a0=m[0]; a1=m[1]; a2=m[2]; a3=m[3];
  a4=0x06ULL; a5=0;a6=0;a7=0;a8=0;a9=0;a10=0;a11=0;a12=0;a13=0;a14=0;a15=0;
  a16=0x8000000000000000ULL; a17=0;a18=0;a19=0;a20=0;a21=0;a22=0;a23=0;a24=0;
  keccakf_scalar(a0,a1,a2,a3,a4,a5,a6,a7,a8,a9,a10,a11,a12,a13,a14,a15,a16,a17,a18,a19,a20,a21,a22,a23,a24);
  out[0]=a0; out[1]=a1; out[2]=a2; out[3]=a3;
}
int main(){
  unsigned long long h_m[4],*d_m,*d_o,h_o[4];
  for(int i=0;i<4;i++){ h_m[i]=0; for(int b=0;b<8;b++) h_m[i]|=(unsigned long long)0xFF<<(8*b); }
  cudaMalloc(&d_m,32); cudaMalloc(&d_o,32);
  cudaMemcpy(d_m,h_m,32,cudaMemcpyHostToDevice);
  one_hash<<<1,1>>>(d_m,d_o); cudaDeviceSynchronize();
  cudaMemcpy(h_o,d_o,32,cudaMemcpyDeviceToHost);
  printf("digest: ");
  for(int i=0;i<4;i++) for(int b=0;b<8;b++) printf("%02x",(unsigned)((h_o[i]>>(8*b))&0xFF));
  printf("\n"); return 0;
}
