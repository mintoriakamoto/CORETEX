// Replicates qsa_decode_attn LANE_CELL score path: HPT=3 heads x 32 partials, butterfly reduce.
// A = array a[3][32] (current), B = 96 named scalars, C = 3 passes x 32 scalars (k8 reloaded).
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>
__device__ __forceinline__ void load8(const float* k, int l, float* o){
#pragma unroll
  for(int j=0;j<8;j++) o[j]=k[l*8+j]; }
__device__ __forceinline__ float dot8(const float* q, const float* k){
  return k[0]*q[0]+k[1]*q[1]+k[2]*q[2]+k[3]*q[3]+k[4]*q[4]+k[5]*q[5]+k[6]*q[6]+k[7]*q[7]; }
__device__ float scoreA(const float* q, const float* k){
  float a[3][32]; float k8[8];
#pragma unroll
  for(int l=0;l<32;l++){ load8(k,l,k8);
#pragma unroll
    for(int j=0;j<3;j++) a[j][l]=dot8(q+j*256+l*8,k8); }
  float out=0;
#pragma unroll
  for(int j=0;j<3;j++){
#pragma unroll
    for(int o=16;o>0;o>>=1)
#pragma unroll
      for(int l=0;l<o;l++) a[j][l]=a[j][l]+a[j][l+o];
    out+=a[j][0]; }
  return out; }
__device__ float scoreB(const float* q, const float* k){
  float b0_0=0; float b0_8=0; float b0_16=0; float b0_24=0;
  float b1_0=0; float b1_8=0; float b1_16=0; float b1_24=0;
  float b2_0=0; float b2_8=0; float b2_16=0; float b2_24=0;
  float b0_1=0; float b0_2=0; float b0_3=0; float b0_4=0; float b0_5=0; float b0_6=0; float b0_7=0;
  float b0_9=0; float b0_10=0; float b0_11=0; float b0_12=0; float b0_13=0; float b0_14=0; float b0_15=0;
  float b0_17=0; float b0_18=0; float b0_19=0; float b0_20=0; float b0_21=0; float b0_22=0; float b0_23=0;
  float b0_25=0; float b0_26=0; float b0_27=0; float b0_28=0; float b0_29=0; float b0_30=0; float b0_31=0;
  float b1_1=0; float b1_2=0; float b1_3=0; float b1_4=0; float b1_5=0; float b1_6=0; float b1_7=0;
  float b1_9=0; float b1_10=0; float b1_11=0; float b1_12=0; float b1_13=0; float b1_14=0; float b1_15=0;
  float b1_17=0; float b1_18=0; float b1_19=0; float b1_20=0; float b1_21=0; float b1_22=0; float b1_23=0;
  float b1_25=0; float b1_26=0; float b1_27=0; float b1_28=0; float b1_29=0; float b1_30=0; float b1_31=0;
  float b2_1=0; float b2_2=0; float b2_3=0; float b2_4=0; float b2_5=0; float b2_6=0; float b2_7=0;
  float b2_9=0; float b2_10=0; float b2_11=0; float b2_12=0; float b2_13=0; float b2_14=0; float b2_15=0;
  float b2_17=0; float b2_18=0; float b2_19=0; float b2_20=0; float b2_21=0; float b2_22=0; float b2_23=0;
  float b2_25=0; float b2_26=0; float b2_27=0; float b2_28=0; float b2_29=0; float b2_30=0; float b2_31=0;
  float k8[8];
#pragma unroll
  for(int l=0;l<32;l++){ load8(k,l,k8);
#pragma unroll
    for(int j=0;j<3;j++){ float d=dot8(q+j*256+l*8,k8);
      if(j==0){ if(l==0) b0_0=d; if(l==1) b0_1=d; if(l==2) b0_2=d; if(l==3) b0_3=d; if(l==4) b0_4=d; if(l==5) b0_5=d; if(l==6) b0_6=d; if(l==7) b0_7=d; if(l==8) b0_8=d; if(l==9) b0_9=d; if(l==10) b0_10=d; if(l==11) b0_11=d; if(l==12) b0_12=d; if(l==13) b0_13=d; if(l==14) b0_14=d; if(l==15) b0_15=d; if(l==16) b0_16=d; if(l==17) b0_17=d; if(l==18) b0_18=d; if(l==19) b0_19=d; if(l==20) b0_20=d; if(l==21) b0_21=d; if(l==22) b0_22=d; if(l==23) b0_23=d; if(l==24) b0_24=d; if(l==25) b0_25=d; if(l==26) b0_26=d; if(l==27) b0_27=d; if(l==28) b0_28=d; if(l==29) b0_29=d; if(l==30) b0_30=d; if(l==31) b0_31=d; }
      if(j==1){ if(l==0) b1_0=d; if(l==1) b1_1=d; if(l==2) b1_2=d; if(l==3) b1_3=d; if(l==4) b1_4=d; if(l==5) b1_5=d; if(l==6) b1_6=d; if(l==7) b1_7=d; if(l==8) b1_8=d; if(l==9) b1_9=d; if(l==10) b1_10=d; if(l==11) b1_11=d; if(l==12) b1_12=d; if(l==13) b1_13=d; if(l==14) b1_14=d; if(l==15) b1_15=d; if(l==16) b1_16=d; if(l==17) b1_17=d; if(l==18) b1_18=d; if(l==19) b1_19=d; if(l==20) b1_20=d; if(l==21) b1_21=d; if(l==22) b1_22=d; if(l==23) b1_23=d; if(l==24) b1_24=d; if(l==25) b1_25=d; if(l==26) b1_26=d; if(l==27) b1_27=d; if(l==28) b1_28=d; if(l==29) b1_29=d; if(l==30) b1_30=d; if(l==31) b1_31=d; }
      if(j==2){ if(l==0) b2_0=d; if(l==1) b2_1=d; if(l==2) b2_2=d; if(l==3) b2_3=d; if(l==4) b2_4=d; if(l==5) b2_5=d; if(l==6) b2_6=d; if(l==7) b2_7=d; if(l==8) b2_8=d; if(l==9) b2_9=d; if(l==10) b2_10=d; if(l==11) b2_11=d; if(l==12) b2_12=d; if(l==13) b2_13=d; if(l==14) b2_14=d; if(l==15) b2_15=d; if(l==16) b2_16=d; if(l==17) b2_17=d; if(l==18) b2_18=d; if(l==19) b2_19=d; if(l==20) b2_20=d; if(l==21) b2_21=d; if(l==22) b2_22=d; if(l==23) b2_23=d; if(l==24) b2_24=d; if(l==25) b2_25=d; if(l==26) b2_26=d; if(l==27) b2_27=d; if(l==28) b2_28=d; if(l==29) b2_29=d; if(l==30) b2_30=d; if(l==31) b2_31=d; }
    } }
  float out=0;
  b0_0 = b0_0 + b0_16;
  b0_1 = b0_1 + b0_17;
  b0_2 = b0_2 + b0_18;
  b0_3 = b0_3 + b0_19;
  b0_4 = b0_4 + b0_20;
  b0_5 = b0_5 + b0_21;
  b0_6 = b0_6 + b0_22;
  b0_7 = b0_7 + b0_23;
  b0_8 = b0_8 + b0_24;
  b0_9 = b0_9 + b0_25;
  b0_10 = b0_10 + b0_26;
  b0_11 = b0_11 + b0_27;
  b0_12 = b0_12 + b0_28;
  b0_13 = b0_13 + b0_29;
  b0_14 = b0_14 + b0_30;
  b0_15 = b0_15 + b0_31;
  b0_0 = b0_0 + b0_8;
  b0_1 = b0_1 + b0_9;
  b0_2 = b0_2 + b0_10;
  b0_3 = b0_3 + b0_11;
  b0_4 = b0_4 + b0_12;
  b0_5 = b0_5 + b0_13;
  b0_6 = b0_6 + b0_14;
  b0_7 = b0_7 + b0_15;
  b0_0 = b0_0 + b0_4;
  b0_1 = b0_1 + b0_5;
  b0_2 = b0_2 + b0_6;
  b0_3 = b0_3 + b0_7;
  b0_0 = b0_0 + b0_2;
  b0_1 = b0_1 + b0_3;
  b0_0 = b0_0 + b0_1;
  out += b0_0;
  b1_0 = b1_0 + b1_16;
  b1_1 = b1_1 + b1_17;
  b1_2 = b1_2 + b1_18;
  b1_3 = b1_3 + b1_19;
  b1_4 = b1_4 + b1_20;
  b1_5 = b1_5 + b1_21;
  b1_6 = b1_6 + b1_22;
  b1_7 = b1_7 + b1_23;
  b1_8 = b1_8 + b1_24;
  b1_9 = b1_9 + b1_25;
  b1_10 = b1_10 + b1_26;
  b1_11 = b1_11 + b1_27;
  b1_12 = b1_12 + b1_28;
  b1_13 = b1_13 + b1_29;
  b1_14 = b1_14 + b1_30;
  b1_15 = b1_15 + b1_31;
  b1_0 = b1_0 + b1_8;
  b1_1 = b1_1 + b1_9;
  b1_2 = b1_2 + b1_10;
  b1_3 = b1_3 + b1_11;
  b1_4 = b1_4 + b1_12;
  b1_5 = b1_5 + b1_13;
  b1_6 = b1_6 + b1_14;
  b1_7 = b1_7 + b1_15;
  b1_0 = b1_0 + b1_4;
  b1_1 = b1_1 + b1_5;
  b1_2 = b1_2 + b1_6;
  b1_3 = b1_3 + b1_7;
  b1_0 = b1_0 + b1_2;
  b1_1 = b1_1 + b1_3;
  b1_0 = b1_0 + b1_1;
  out += b1_0;
  b2_0 = b2_0 + b2_16;
  b2_1 = b2_1 + b2_17;
  b2_2 = b2_2 + b2_18;
  b2_3 = b2_3 + b2_19;
  b2_4 = b2_4 + b2_20;
  b2_5 = b2_5 + b2_21;
  b2_6 = b2_6 + b2_22;
  b2_7 = b2_7 + b2_23;
  b2_8 = b2_8 + b2_24;
  b2_9 = b2_9 + b2_25;
  b2_10 = b2_10 + b2_26;
  b2_11 = b2_11 + b2_27;
  b2_12 = b2_12 + b2_28;
  b2_13 = b2_13 + b2_29;
  b2_14 = b2_14 + b2_30;
  b2_15 = b2_15 + b2_31;
  b2_0 = b2_0 + b2_8;
  b2_1 = b2_1 + b2_9;
  b2_2 = b2_2 + b2_10;
  b2_3 = b2_3 + b2_11;
  b2_4 = b2_4 + b2_12;
  b2_5 = b2_5 + b2_13;
  b2_6 = b2_6 + b2_14;
  b2_7 = b2_7 + b2_15;
  b2_0 = b2_0 + b2_4;
  b2_1 = b2_1 + b2_5;
  b2_2 = b2_2 + b2_6;
  b2_3 = b2_3 + b2_7;
  b2_0 = b2_0 + b2_2;
  b2_1 = b2_1 + b2_3;
  b2_0 = b2_0 + b2_1;
  out += b2_0;
  return out; }
__device__ float scoreC(const float* q, const float* k){
  float out=0;
  for(int j=0;j<3;j++){
    float c[32]; float k8[8];
#pragma unroll
    for(int l=0;l<32;l++){ load8(k,l,k8); c[l]=dot8(q+j*256+l*8,k8); }
#pragma unroll
    for(int o=16;o>0;o>>=1)
#pragma unroll
      for(int l=0;l<o;l++) c[l]=c[l]+c[l+o];
    out+=c[0]; }
  return out; }
__global__ void kA(float*o,const float*q,const float*k,int r){float s=0;for(int i=0;i<r;i++)s+=scoreA(q,k+(i&7));o[0]=s;}
__global__ void kB(float*o,const float*q,const float*k,int r){float s=0;for(int i=0;i<r;i++)s+=scoreB(q,k+(i&7));o[0]=s;}
__global__ void kC(float*o,const float*q,const float*k,int r){float s=0;for(int i=0;i<r;i++)s+=scoreC(q,k+(i&7));o[0]=s;}
__global__ void kD(float*o,const float*q,const float*k,int r){float s=0;for(int i=0;i<r;i++)s+=scoreA(q,k+(i&7));o[0]=s;}

int main(){
  float *q,*k,*d; q=(float*)malloc(3*256*4); k=(float*)malloc(264*4); for(int i=256;i<264;i++) k[i]=0.5f;
  for(int i=0;i<3*256;i++) q[i]=(float)((i*37)%101)/101.0f;
  for(int i=0;i<256;i++)   k[i]=(float)((i*53)%97)/97.0f;
  float *dq,*dk,*do_; cudaMalloc(&dq,3*256*4); cudaMalloc(&dk,264*4); cudaMalloc(&do_,4);
  cudaMemcpy(dq,q,3*256*4,cudaMemcpyHostToDevice); cudaMemcpy(dk,k,264*4,cudaMemcpyHostToDevice);
  float ra,rb,rc; int grid=1024,blk=128,reps=200;
  kA<<<1,1>>>(do_,dq,dk,1); cudaDeviceSynchronize(); cudaMemcpy(&ra,do_,4,cudaMemcpyDeviceToHost);
  kB<<<1,1>>>(do_,dq,dk,1); cudaDeviceSynchronize(); cudaMemcpy(&rb,do_,4,cudaMemcpyDeviceToHost);
  kC<<<1,1>>>(do_,dq,dk,1); cudaDeviceSynchronize(); cudaMemcpy(&rc,do_,4,cudaMemcpyDeviceToHost);
  printf("agreement A vs B: %s (%.9g vs %.9g)\n", ra==rb?"BIT-EXACT":"DIFFER", ra, rb);
  printf("agreement A vs C: %s\n", ra==rc?"BIT-EXACT":"DIFFER");
  cudaEvent_t A,B; cudaEventCreate(&A);cudaEventCreate(&B); double r[3];
  for(int v=0;v<3;v++){
    cudaEventRecord(A);
    for(int it=0;it<5;it++){ if(v==0) kA<<<grid,blk>>>(do_,dq,dk,reps);
      else if(v==1) kB<<<grid,blk>>>(do_,dq,dk,reps); else kC<<<grid,blk>>>(do_,dq,dk,reps); }
    cudaEventRecord(B); cudaEventSynchronize(B); float ms; cudaEventElapsedTime(&ms,A,B);
    double n=(double)grid*blk*reps*5; r[v]=n/(ms/1000.0)/1e6;
    printf("%s: %.2f Mscore/s [%.2f ms]\n", v==0?"A array   ":v==1?"B 96 scalar":"C 3-pass  ", r[v], ms);
  }
  printf("B vs A: %.2fx   C vs A: %.2fx\n", r[1]/r[0], r[2]/r[0]);
  return 0;
}
