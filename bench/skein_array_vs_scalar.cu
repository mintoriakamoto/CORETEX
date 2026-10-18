// Threefish-512: 72 rounds = 18 groups x 4, 19 subkey injections. Array vs scalar.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>
#define ROTL(x,n) (((x)<<(n))|((x)>>(64-(n))))
__constant__ uint64_t RC[8][8]={{46,36,19,37,33,27,14,42},{39,30,34,24,13,50,10,17},{25,29,39,43,8,35,18,50},{34,18,29,10,40,33,22,15},{30,39,13,32,45,24,34,29},{19,31,33,30,26,44,11,40},{37,25,44,9,29,30,23,27},{41,44,29,33,26,30,39,25}};
__constant__ int PC[8]={2,1,4,7,6,5,0,3};
__constant__ uint64_t C240=0x1BD11BDAA9FC1A22ULL;
__device__ void tf_array(uint64_t d[8],const uint64_t k[9],const uint64_t t[3]){
  for(int s=0;s<18;s++){
    for(int r=0;r<4;r++){ int j=(s*4+r)&7;
      d[0]+=d[1]; d[1]=ROTL(d[1],RC[j][0])^d[0]; d[2]+=d[3]; d[3]=ROTL(d[3],RC[j][1])^d[2];
      d[4]+=d[5]; d[5]=ROTL(d[5],RC[j][2])^d[4]; d[6]+=d[7]; d[7]=ROTL(d[7],RC[j][3])^d[6];
      uint64_t n0=d[PC[0]],n1=d[PC[1]],n2=d[PC[2]],n3=d[PC[3]],n4=d[PC[4]],n5=d[PC[5]],n6=d[PC[6]],n7=d[PC[7]];
      d[0]=n0;d[1]=n1;d[2]=n2;d[3]=n3;d[4]=n4;d[5]=n5;d[6]=n6;d[7]=n7; }
    int q=s+1;
    d[0]+=k[q%9]; d[1]+=k[(q+1)%9]+t[q%3]; d[2]+=k[(q+2)%9]+t[(q+1)%3]; d[3]+=k[(q+3)%9]+(uint64_t)q;
    d[4]+=k[(q+4)%9]; d[5]+=k[(q+5)%9]+t[q%3]; d[6]+=k[(q+6)%9]+t[(q+1)%3]; d[7]+=k[(q+7)%9]+(uint64_t)q; }
}
__device__ void tf_scalar(uint64_t &d0,uint64_t &d1,uint64_t &d2,uint64_t &d3,uint64_t &d4,uint64_t &d5,uint64_t &d6,uint64_t &d7,
  const uint64_t k[9],const uint64_t t[3]){
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[1]; d1+=k[2]+t[1]; d2+=k[3]+t[2]; d3+=k[4]+1ULL;
  d4+=k[5]; d5+=k[6]+t[1]; d6+=k[7]+t[2]; d7+=k[8]+1ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[2]; d1+=k[3]+t[2]; d2+=k[4]+t[0]; d3+=k[5]+2ULL;
  d4+=k[6]; d5+=k[7]+t[2]; d6+=k[8]+t[0]; d7+=k[0]+2ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[3]; d1+=k[4]+t[0]; d2+=k[5]+t[1]; d3+=k[6]+3ULL;
  d4+=k[7]; d5+=k[8]+t[0]; d6+=k[0]+t[1]; d7+=k[1]+3ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[4]; d1+=k[5]+t[1]; d2+=k[6]+t[2]; d3+=k[7]+4ULL;
  d4+=k[8]; d5+=k[0]+t[1]; d6+=k[1]+t[2]; d7+=k[2]+4ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[5]; d1+=k[6]+t[2]; d2+=k[7]+t[0]; d3+=k[8]+5ULL;
  d4+=k[0]; d5+=k[1]+t[2]; d6+=k[2]+t[0]; d7+=k[3]+5ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[6]; d1+=k[7]+t[0]; d2+=k[8]+t[1]; d3+=k[0]+6ULL;
  d4+=k[1]; d5+=k[2]+t[0]; d6+=k[3]+t[1]; d7+=k[4]+6ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[7]; d1+=k[8]+t[1]; d2+=k[0]+t[2]; d3+=k[1]+7ULL;
  d4+=k[2]; d5+=k[3]+t[1]; d6+=k[4]+t[2]; d7+=k[5]+7ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[8]; d1+=k[0]+t[2]; d2+=k[1]+t[0]; d3+=k[2]+8ULL;
  d4+=k[3]; d5+=k[4]+t[2]; d6+=k[5]+t[0]; d7+=k[6]+8ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[0]; d1+=k[1]+t[0]; d2+=k[2]+t[1]; d3+=k[3]+9ULL;
  d4+=k[4]; d5+=k[5]+t[0]; d6+=k[6]+t[1]; d7+=k[7]+9ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[1]; d1+=k[2]+t[1]; d2+=k[3]+t[2]; d3+=k[4]+10ULL;
  d4+=k[5]; d5+=k[6]+t[1]; d6+=k[7]+t[2]; d7+=k[8]+10ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[2]; d1+=k[3]+t[2]; d2+=k[4]+t[0]; d3+=k[5]+11ULL;
  d4+=k[6]; d5+=k[7]+t[2]; d6+=k[8]+t[0]; d7+=k[0]+11ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[3]; d1+=k[4]+t[0]; d2+=k[5]+t[1]; d3+=k[6]+12ULL;
  d4+=k[7]; d5+=k[8]+t[0]; d6+=k[0]+t[1]; d7+=k[1]+12ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[4]; d1+=k[5]+t[1]; d2+=k[6]+t[2]; d3+=k[7]+13ULL;
  d4+=k[8]; d5+=k[0]+t[1]; d6+=k[1]+t[2]; d7+=k[2]+13ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[5]; d1+=k[6]+t[2]; d2+=k[7]+t[0]; d3+=k[8]+14ULL;
  d4+=k[0]; d5+=k[1]+t[2]; d6+=k[2]+t[0]; d7+=k[3]+14ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[6]; d1+=k[7]+t[0]; d2+=k[8]+t[1]; d3+=k[0]+15ULL;
  d4+=k[1]; d5+=k[2]+t[0]; d6+=k[3]+t[1]; d7+=k[4]+15ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[7]; d1+=k[8]+t[1]; d2+=k[0]+t[2]; d3+=k[1]+16ULL;
  d4+=k[2]; d5+=k[3]+t[1]; d6+=k[4]+t[2]; d7+=k[5]+16ULL;
  d0+=d1; d1=ROTL(d1,46)^d0; d2+=d3; d3=ROTL(d3,36)^d2;
  d4+=d5; d5=ROTL(d5,19)^d4; d6+=d7; d7=ROTL(d7,37)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,39)^d0; d2+=d3; d3=ROTL(d3,30)^d2;
  d4+=d5; d5=ROTL(d5,34)^d4; d6+=d7; d7=ROTL(d7,24)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,25)^d0; d2+=d3; d3=ROTL(d3,29)^d2;
  d4+=d5; d5=ROTL(d5,39)^d4; d6+=d7; d7=ROTL(d7,43)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,34)^d0; d2+=d3; d3=ROTL(d3,18)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,10)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[8]; d1+=k[0]+t[2]; d2+=k[1]+t[0]; d3+=k[2]+17ULL;
  d4+=k[3]; d5+=k[4]+t[2]; d6+=k[5]+t[0]; d7+=k[6]+17ULL;
  d0+=d1; d1=ROTL(d1,30)^d0; d2+=d3; d3=ROTL(d3,39)^d2;
  d4+=d5; d5=ROTL(d5,13)^d4; d6+=d7; d7=ROTL(d7,32)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,19)^d0; d2+=d3; d3=ROTL(d3,31)^d2;
  d4+=d5; d5=ROTL(d5,33)^d4; d6+=d7; d7=ROTL(d7,30)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,37)^d0; d2+=d3; d3=ROTL(d3,25)^d2;
  d4+=d5; d5=ROTL(d5,44)^d4; d6+=d7; d7=ROTL(d7,9)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=d1; d1=ROTL(d1,41)^d0; d2+=d3; d3=ROTL(d3,44)^d2;
  d4+=d5; d5=ROTL(d5,29)^d4; d6+=d7; d7=ROTL(d7,33)^d6;
  { uint64_t a=d0,b=d1,c=d2,e=d3,f=d4,g=d5,h=d6,i=d7; d0=c;d1=b;d2=f;d3=i;d4=h;d5=g;d6=a;d7=e; }
  d0+=k[0]; d1+=k[1]+t[0]; d2+=k[2]+t[1]; d3+=k[3]+18ULL;
  d4+=k[4]; d5+=k[5]+t[0]; d6+=k[6]+t[1]; d7+=k[7]+18ULL;
}
__global__ void kA(uint64_t*out,int reps){ uint64_t d[8]={1,2,3,4,5,6,7,8}; uint64_t k[9],t[3];
  for(int i=0;i<8;i++)k[i]=(uint64_t)i; k[8]=C240; t[0]=0;t[1]=0;t[2]=0;
  for(int r=0;r<reps;r++){ d[0]^=(uint64_t)r; tf_array(d,k,t); } out[0]=d[0]^d[7]; }
__global__ void kS(uint64_t*out,int reps){ uint64_t d0=1,d1=2,d2=3,d3=4,d4=5,d5=6,d6=7,d7=8; uint64_t k[9],t[3];
  for(int i=0;i<8;i++)k[i]=(uint64_t)i; k[8]=C240; t[0]=0;t[1]=0;t[2]=0;
  for(int r=0;r<reps;r++){ d0^=(uint64_t)r; tf_scalar(d0,d1,d2,d3,d4,d5,d6,d7,k,t); } out[0]=d0^d7; }
int main(){ uint64_t*da,*db,*ha,*hb; cudaMalloc(&da,8);cudaMalloc(&db,8);
  ha=(uint64_t*)malloc(8); hb=(uint64_t*)malloc(8);
  kA<<<1,1>>>(da,3); kS<<<1,1>>>(db,3); cudaDeviceSynchronize();
  cudaMemcpy(ha,da,8,cudaMemcpyDeviceToHost); cudaMemcpy(hb,db,8,cudaMemcpyDeviceToHost);
  printf("agreement: %s  %.16llx vs %.16llx\n", ha[0]==hb[0]?"BIT-EXACT":"MISMATCH",(unsigned long long)ha[0],(unsigned long long)hb[0]);
  int blk=256,grid=2048,reps=20; cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B);
  double r[2];
  for(int v=0;v<2;v++){ cudaEventRecord(A);
    for(int it=0;it<5;it++){ if(v==0) kA<<<grid,blk>>>(da,reps); else kS<<<grid,blk>>>(db,reps); }
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    double hh=(double)grid*blk*reps*5; r[v]=hh/(ms/1000.0)/1e6;
    printf("%s: %.2f MH/s [%.2f ms]\n", v==0?"array ":"scalar", r[v], ms); }
  printf("speedup: %.2fx\n", r[1]/r[0]); return 0; }
