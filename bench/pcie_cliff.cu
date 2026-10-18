// pcie_cliff.cu — the rung of the ladder nobody measured.
//
// The ladder so far: register ~0, L1 12.9 ns, L2 78 ns, DRAM 193 ns.
// Every one of those is a boundary inside the device. This measures the boundary AROUND it:
// host <-> device. If the ratio holds, the next rung should be ~10-100x DRAM.
//
// This is the hardware version of the "transport tax" the transcripts describe. They blamed
// HTTP. HTTP is only the most expensive instance of the same thing: a boundary crossing.
//
// Measures:
//   1. pinned (cudaHostAlloc) H2D and D2H bandwidth vs transfer size
//   2. pageable H2D bandwidth vs size, for the pinned/pageable ratio
//   3. round-trip cost for a single tiny transfer: the floor on any host-in-the-loop design

#include <cstdio>
#include <cstdlib>
#include <cuda_runtime.h>

#define CK(x) do{ cudaError_t e=(x); if(e!=cudaSuccess){ \
  printf("CUDA error %s at line %d\n", cudaGetErrorString(e), __LINE__); exit(1);} }while(0)

__global__ void touch(char *p, size_t n){ if(threadIdx.x==0 && blockIdx.x==0) p[0] = p[n-1]; }

static double now_ms(void){
    struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e3 + t.tv_nsec/1e6;
}

int main()
{
    cudaDeviceProp p; CK(cudaGetDeviceProperties(&p,0));
    printf("device: %s  SMs=%d  L2=%.2f MiB  mem=%.2f GiB\n",
           p.name, p.multiProcessorCount, p.l2CacheSize/1048576.0, p.totalGlobalMem/1073741824.0);
    int bus=0, link=0;
    cudaDeviceGetAttribute(&bus, cudaDevAttrPciBusId, 0);
    cudaDeviceGetAttribute(&link, cudaDevAttrPciDomainId, 0);
    printf("PCIe: bus %02x domain %04x\n\n", bus, link);

    size_t sizes[] = {4, 64, 4096, 65536, 1u<<20, 16u<<20, 256u<<20};
    const char* nm[] = {"4 B","64 B","4 KiB","64 KiB","1 MiB","16 MiB","256 MiB"};
    int n = 7;

    char *h_pin=nullptr, *h_pg=nullptr, *d=nullptr;
    size_t maxb = sizes[n-1];
    CK(cudaHostAlloc((void**)&h_pin, maxb, cudaHostAllocDefault));
    h_pg = (char*)malloc(maxb);
    CK(cudaMalloc((void**)&d, maxb));
    memset(h_pin,1,maxb); memset(h_pg,1,maxb); CK(cudaMemset(d,0,maxb));

    printf("%-8s %14s %14s %12s %14s\n","size","pinned H2D","pinned D2H","pgbl H2D","round-trip");
    printf("%-8s %14s %14s %12s %14s\n","","GB/s","GB/s","GB/s","us (4B x2)");

    for(int i=0;i<n;i++){
        size_t b = sizes[i];
        int reps = (int)((256u<<20)/b); if(reps<20) reps=20; if(reps>20000) reps=20000;

        // warm
        for(int r=0;r<3;r++){ CK(cudaMemcpy(d,h_pin,b,cudaMemcpyHostToDevice)); }

        double t0=now_ms();
        for(int r=0;r<reps;r++) CK(cudaMemcpy(d,h_pin,b,cudaMemcpyHostToDevice));
        CK(cudaDeviceSynchronize());
        double h2d = (double)b*reps/((now_ms()-t0)/1e3)/1e9;

        t0=now_ms();
        for(int r=0;r<reps;r++) CK(cudaMemcpy(h_pin,d,b,cudaMemcpyDeviceToHost));
        CK(cudaDeviceSynchronize());
        double d2h = (double)b*reps/((now_ms()-t0)/1e3)/1e9;

        t0=now_ms();
        for(int r=0;r<reps;r++) CK(cudaMemcpy(d,h_pg,b,cudaMemcpyHostToDevice));
        CK(cudaDeviceSynchronize());
        double pg = (double)b*reps/((now_ms()-t0)/1e3)/1e9;

        // round-trip floor: one 4-byte H2D, launch, one 4-byte D2H
        double best=1e18;
        for(int r=0;r<200;r++){
            double a=now_ms();
            CK(cudaMemcpy(d,h_pin,4,cudaMemcpyHostToDevice));
            touch<<<1,32>>>(d,4);
            CK(cudaMemcpy(h_pin,d,4,cudaMemcpyDeviceToHost));
            CK(cudaDeviceSynchronize());
            double e=(now_ms()-a)*1e3; if(e<best) best=e;
        }

        printf("%-8s %11.2f GB/s %11.2f GB/s %9.2f GB/s %11.2f us\n", nm[i], h2d, d2h, pg, best);
    }
    return 0;
}
