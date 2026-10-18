// zerocopy_cliff.cu — is there a rung between DRAM (193 ns) and PCIe memcpy (8,180 ns)?
//
// pcie_cliff.cu measured the boundary at 8.2 us round-trip: 42x a DRAM access, with nothing
// between 193 ns and 8,180 ns in the memcpy design. This asks whether the DESIGN costs 8.2 us
// or the HARDWARE does.
//
//   A. cudaMemcpy H2D + launch + cudaMemcpy D2H    (the default)
//   B. zero-copy: kernel touches mapped pinned host memory, still a launch
//   C. persistent kernel polling a mapped flag      (no memcpy, no launch)
//
// Every wait is bounded and every line is flushed, so a deadlock reports instead of hanging.

#include <cstdio>
#include <cstdlib>
#include <cuda_runtime.h>

#define CK(x) do{ cudaError_t e=(x); if(e!=cudaSuccess){ \
  printf("CUDA error %s at line %d\n", cudaGetErrorString(e), __LINE__); fflush(stdout); exit(1);} }while(0)

static double now_us(void){
    struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e6 + t.tv_nsec/1e3;
}

__global__ void zc_kernel(volatile int *val)
{
    if(threadIdx.x==0 && blockIdx.x==0) *val = *val + 1;
}

// spins on a mapped seq counter, bounded, answers into a mapped ack.
// Plain `volatile` is NOT enough for host-mapped memory on this part: the read is cached in L2
// and the device never sees the host write (measured: 100/100 timeouts). Force the read past
// L2 with ld.global.cv and the store out with st.global.wt.
__device__ __forceinline__ int ldcv(const int *p){
    int v; asm volatile("ld.global.cv.u32 %0, [%1];" : "=r"(v) : "l"(p) : "memory"); return v;
}
__device__ __forceinline__ void stwt(int *p, int v){
    asm volatile("st.global.wt.u32 [%0], %1;" :: "l"(p), "r"(v) : "memory");
}

__global__ void persist_kernel(int *seq, int *ack, int *val, int maxiter)
{
    if(threadIdx.x==0 && blockIdx.x==0){
        int last = ldcv(seq);
        for(int i=0;i<maxiter;i++){
            int s = ldcv(seq);
            if(s != last){ last = s; stwt(val, ldcv(val)+1); stwt(ack, s); }
        }
    }
}

int main()
{
    int *h_seq,*h_ack,*h_val,*d_seq,*d_ack,*d_val;
    CK(cudaHostAlloc((void**)&h_seq,4096,cudaHostAllocMapped));
    CK(cudaHostAlloc((void**)&h_ack,4096,cudaHostAllocMapped));
    CK(cudaHostAlloc((void**)&h_val,4096,cudaHostAllocMapped));
    *h_seq=0; *h_ack=-1; *h_val=0;
    CK(cudaHostGetDevicePointer((void**)&d_seq,h_seq,0));
    CK(cudaHostGetDevicePointer((void**)&d_ack,h_ack,0));
    CK(cudaHostGetDevicePointer((void**)&d_val,h_val,0));

    int *d_buf; CK(cudaMalloc((void**)&d_buf,4096));

    // ---- A
    double bestA=1e18;
    for(int r=0;r<300;r++){
        double a=now_us();
        CK(cudaMemcpy(d_buf,h_val,4,cudaMemcpyHostToDevice));
        zc_kernel<<<1,32>>>(d_val);
        CK(cudaMemcpy(h_val,d_val,4,cudaMemcpyDeviceToHost));
        CK(cudaDeviceSynchronize());
        double e=now_us()-a; if(e<bestA) bestA=e;
    }
    printf("A  memcpy + launch + memcpy : %8.2f us\n", bestA); fflush(stdout);

    // ---- B
    double bestB=1e18;
    for(int r=0;r<300;r++){
        double a=now_us();
        zc_kernel<<<1,32>>>(d_val);
        CK(cudaDeviceSynchronize());
        double e=now_us()-a; if(e<bestB) bestB=e;
    }
    printf("B  zero-copy + launch       : %8.2f us\n", bestB); fflush(stdout);

    // ---- C: bounded host wait so a missed update reports rather than hangs
    double bestC=1e18; int timeouts=0;
    persist_kernel<<<1,32>>>(d_seq,d_ack,d_val,2000000);
    for(volatile int w=0; w<2000000; w++){}
    int s=0;
    for(int r=0;r<100;r++){
        s++;
        double a=now_us();
        *h_seq = s;
        // host must read the ack VOLATILE, or the compiler hoists the load out of the loop
        // and the host spins on a stale cache line forever (bug #16)
        volatile int *hv = h_ack;
        long spins=0; const long LIMIT=50000000L;
        while(*hv != s && spins++ < LIMIT){}
        double e=now_us()-a;
        if(spins>=LIMIT){ timeouts++; }
        else if(e<bestC) bestC=e;
    }
    printf("C  persistent + mapped flag : %8.2f us   (timeouts %d/100)\n", bestC, timeouts);
    fflush(stdout);
    CK(cudaDeviceSynchronize());

    printf("\n=== one 4-byte round trip, the complete ladder ===\n");
    printf("  register              ~0        ns\n");
    printf("  L1                    12.9      ns\n");
    printf("  L2                    78        ns\n");
    printf("  DRAM                  193       ns\n");
    if(bestC<1e17) printf("  C persistent      %8.0f ns   %6.0fx DRAM\n", bestC*1000, bestC*1000/193.0);
    printf("  B zero-copy       %8.0f ns   %6.0fx DRAM\n", bestB*1000, bestB*1000/193.0);
    printf("  A memcpy          %8.0f ns   %6.0fx DRAM\n", bestA*1000, bestA*1000/193.0);
    printf("  HTTP JSON          1560000 ns   %6.0fx DRAM\n", 1560000.0/193.0);
    return 0;
}
