// hetero_bw.cu — is using the CPU and GPU at the same time actually worth it?
//
// Everything in this repo so far measured one unit at a time. The unit crossover
// (notes/UNIT_CROSSOVER.md) says the CPU wins below ~57k ops and the GPU above. But that was a
// LATENCY comparison on one stream. This asks a different question:
//
//   for a BANDWIDTH-bound workload, do the CPU and the GPU add, or do they contend?
//
// They have separate memory: the 4050 is discrete with its own GDDR6, the CPU has DDR. If the
// buses are independent, concurrent execution should reach roughly the sum. If there is a shared
// bottleneck (PCIe, memory controller, power/thermal budget), it will not.
//
// This is the whole premise of heterogeneous compute, and it is usually asserted rather than
// measured. Three phases, same total bytes:
//   P1  CPU only,  streaming sum over host memory
//   P2  GPU only,  streaming sum over device memory
//   P3  both,      concurrently, each on its own buffer

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cuda_runtime.h>
#include <omp.h>

#define CK(x) do{ cudaError_t e=(x); if(e!=cudaSuccess){ \
  printf("CUDA error %s at line %d\n", cudaGetErrorString(e), __LINE__); exit(1);} }while(0)

static double now_ms(void){
    struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e3 + t.tv_nsec/1e6;
}

// grid-stride streaming read, float4, no reuse — pure bandwidth
__global__ void stream_gpu(const float4 * __restrict__ p, size_t n4, float *out)
{
    size_t i = (size_t)blockIdx.x*blockDim.x + threadIdx.x;
    size_t stride = (size_t)gridDim.x*blockDim.x;
    float4 acc = make_float4(0,0,0,0);
    for(; i<n4; i+=stride){
        float4 v = __ldg(&p[i]);
        acc.x += v.x; acc.y += v.y; acc.z += v.z; acc.w += v.w;
    }
    if(acc.x==-1e30f) out[0] = acc.x+acc.y+acc.z+acc.w;
}

static double cpu_stream(const float *p, size_t n, int T)
{
    double acc = 0;
    #pragma omp parallel for reduction(+:acc) num_threads(T) schedule(static)
    for(size_t i=0;i<n;i++) acc += p[i];
    return acc;
}

int main(int argc, char**argv)
{
    size_t bytes = (argc>1)?(size_t)atol(argv[1]):(256u<<20);
    int reps = (argc>2)?atoi(argv[2]):5;
    int mode = (argc>3)?atoi(argv[3]):0;   // 0=all, 1=gpu only, 2=cpu load only
    size_t n = bytes/sizeof(float);
    size_t n4 = bytes/sizeof(float4);
    int T = omp_get_max_threads();

    float *h=nullptr, *h2=nullptr, *d=nullptr, *dout=nullptr;
    CK(cudaHostAlloc((void**)&h,  bytes, cudaHostAllocDefault));
    h2 = (float*)aligned_alloc(64, bytes);
    CK(cudaMalloc((void**)&d, bytes));
    CK(cudaMalloc((void**)&dout, 64));
    for(size_t i=0;i<n;i++){ h[i]=1.0f; h2[i]=1.0f; }
    CK(cudaMemcpy(d,h,bytes,cudaMemcpyHostToDevice));

    int blocks = 20*8, threads=256;
    cudaDeviceProp prop; CK(cudaGetDeviceProperties(&prop,0));

    printf("buffer %.0f MiB   threads(CPU)=%d   grid=%d x %d\n\n", bytes/1048576.0, T, blocks, threads);
    printf("%-22s %12s %12s\n","phase","ms","GB/s"); fflush(stdout);

    // warm everything
    cpu_stream(h,n,T); cpu_stream(h2,n,T);
    stream_gpu<<<blocks,threads>>>((float4*)d,n4,dout); CK(cudaDeviceSynchronize());

    if(mode==2){   // pure CPU memory load, for contention testing
        double best=1e18;
        for(int r=0;r<reps;r++){ double a=now_ms(); volatile double s=cpu_stream(h,n,T); (void)s;
            double e=now_ms()-a; if(e<best) best=e; }
        printf("CPU load only: %.3f ms  %.2f GB/s\n", best, (bytes/1e9)/(best/1e3));
        return 0;
    }
    if(mode==1){   // GPU only, prints clocks so contention is visible
        double best=1e18;
        for(int r=0;r<reps;r++){ CK(cudaDeviceSynchronize()); double a=now_ms();
            stream_gpu<<<blocks,threads>>>((float4*)d,n4,dout); CK(cudaDeviceSynchronize());
            double e=now_ms()-a; if(e<best) best=e; }
        printf("GPU only: %.3f ms  %.2f GB/s\n", best, (bytes/1e9)/(best/1e3));
        return 0;
    }

    double bestC=1e18, bestG=1e18, bestB=1e18, bestS=1e18;

    for(int r=0;r<reps;r++){
        double a=now_ms(); volatile double s1=cpu_stream(h,n,T); (void)s1;
        double e=now_ms()-a; if(e<bestC) bestC=e;
    }
    for(int r=0;r<reps;r++){
        CK(cudaDeviceSynchronize());
        double a=now_ms();
        stream_gpu<<<blocks,threads>>>((float4*)d,n4,dout);
        CK(cudaDeviceSynchronize());
        double e=now_ms()-a; if(e<bestG) bestG=e;
    }
    // concurrent: GPU async, CPU runs while it is in flight
    for(int r=0;r<reps;r++){
        CK(cudaDeviceSynchronize());
        double a=now_ms();
        stream_gpu<<<blocks,threads>>>((float4*)d,n4,dout);
        volatile double s2=cpu_stream(h2,n,T); (void)s2;
        CK(cudaDeviceSynchronize());
        double e=now_ms()-a; if(e<bestB) bestB=e;
    }
    // serial reference: same two buffers, one after the other
    for(int r=0;r<reps;r++){
        CK(cudaDeviceSynchronize());
        double a=now_ms();
        stream_gpu<<<blocks,threads>>>((float4*)d,n4,dout);
        CK(cudaDeviceSynchronize());
        volatile double s3=cpu_stream(h2,n,T); (void)s3;
        double e=now_ms()-a; if(e<bestS) bestS=e;
    }

    double gb = bytes/1e9;
    printf("%-22s %12.3f %12.2f\n","P1 CPU only",     bestC, gb/(bestC/1e3));
    printf("%-22s %12.3f %12.2f\n","P2 GPU only",     bestG, gb/(bestG/1e3));
    printf("%-22s %12.3f %12.2f\n","P3 concurrent",   bestB, gb/(bestB/1e3));
    printf("%-22s %12.3f %12.2f\n","P4 serial (ref)", bestS, gb/(bestS/1e3));

    printf("\n=== is heterogeneous worth it? ===\n");
    double cpu_bw = gb/(bestC/1e3), gpu_bw = gb/(bestG/1e3), both_bw = gb/(bestB/1e3);
    printf("  CPU alone          %7.2f GB/s\n", cpu_bw);
    printf("  GPU alone          %7.2f GB/s\n", gpu_bw);
    printf("  sum if independent %7.2f GB/s\n", cpu_bw+gpu_bw);
    printf("  concurrent         %7.2f GB/s   -> %.2fx of GPU alone, %.0f%% of the sum\n",
           both_bw, both_bw/gpu_bw, 100.0*both_bw/(cpu_bw+gpu_bw));
    printf("  concurrent vs serial %.2fx\n", bestS/bestB);
    return 0;
}
