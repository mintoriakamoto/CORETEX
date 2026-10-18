// hetero_split.cu — time to complete a FIXED total amount of work, as a function of how much
// of it you give the CPU.
//
// hetero_bw.cu had a reporting bug: the concurrent phase processed TWO buffers (one on the GPU,
// one on the CPU) but divided by ONE buffer's bytes, understating combined bandwidth 2x. The
// honest question is not "what bandwidth do I get" but "how long does a fixed job take".
//
// Fixed job: W bytes streamed. Strategy f gives fraction f to the CPU, (1-f) to the GPU, both
// started at once, wall time = max of the two.
//
// If the buses are independent, the optimum is f = Rc/(Rc+Rg) and the speedup over GPU-alone is
// 1 + Rc/Rg. If they contend, the optimum moves and the speedup shrinks.

#include <cstdio>
#include <cstdlib>
#include <cuda_runtime.h>
#include <omp.h>

#define CK(x) do{ cudaError_t e=(x); if(e!=cudaSuccess){ \
  printf("CUDA error %s at line %d\n", cudaGetErrorString(e), __LINE__); exit(1);} }while(0)

static double now_ms(void){
    struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e3 + t.tv_nsec/1e6;
}

__global__ void stream_gpu(const float4 * __restrict__ p, size_t n4, float *out)
{
    size_t i=(size_t)blockIdx.x*blockDim.x+threadIdx.x, stride=(size_t)gridDim.x*blockDim.x;
    float4 a=make_float4(0,0,0,0);
    for(; i<n4; i+=stride){ float4 v=__ldg(&p[i]); a.x+=v.x; a.y+=v.y; a.z+=v.z; a.w+=v.w; }
    if(a.x==-1e30f) out[0]=a.x+a.y+a.z+a.w;
}
static double cpu_stream(const float *p, size_t n, int T)
{
    double acc=0;
    #pragma omp parallel for reduction(+:acc) num_threads(T) schedule(static)
    for(size_t i=0;i<n;i++) acc+=p[i];
    return acc;
}

int main(int argc,char**argv)
{
    size_t W = (argc>1)?(size_t)atol(argv[1]):(512u<<20);   // TOTAL bytes to process
    int reps = (argc>2)?atoi(argv[2]):7;
    int T = omp_get_max_threads();

    // two buffers, each big enough to hold the whole job if one unit takes all of it
    float *h=nullptr, *d=nullptr, *dout=nullptr;
    CK(cudaHostAlloc((void**)&h, W, cudaHostAllocDefault));
    CK(cudaMalloc((void**)&d, W));
    CK(cudaMalloc((void**)&dout,64));
    for(size_t i=0;i<W/sizeof(float);i++) h[i]=1.0f;
    CK(cudaMemcpy(d,h,W,cudaMemcpyHostToDevice));

    int blocks=20*8, threads=256;
    printf("total job %.0f MiB   CPU threads=%d   grid=%dx%d\n\n", W/1048576.0, T, blocks, threads);
    printf("%8s %12s %12s %12s %10s\n","CPU share","wall ms","effective","GB/s","vs GPU only"); fflush(stdout);

    // warm
    cpu_stream(h, W/sizeof(float), T);
    stream_gpu<<<blocks,threads>>>((float4*)d, W/sizeof(float4), dout); CK(cudaDeviceSynchronize());

    double f[]   = {0.0, 0.05, 0.10, 0.15, 0.25, 0.35, 0.50, 0.75, 1.0};
    int nf = 9;
    double base = 0;

    for(int k=0;k<nf;k++){
        size_t cpu_bytes = (size_t)(W*f[k]);
        size_t gpu_bytes = W - cpu_bytes;
        cpu_bytes &= ~63ull; gpu_bytes &= ~63ull;
        size_t cn = cpu_bytes/sizeof(float);
        size_t gn4 = gpu_bytes/sizeof(float4);

        double best=1e18;
        for(int r=0;r<reps;r++){
            CK(cudaDeviceSynchronize());
            double a=now_ms();
            if(gn4) stream_gpu<<<blocks,threads>>>((float4*)d, gn4, dout);
            if(cn)  { volatile double s=cpu_stream(h, cn, T); (void)s; }
            CK(cudaDeviceSynchronize());
            double e=now_ms()-a; if(e<best) best=e;
        }
        double gbs = (W/1e9)/(best/1e3);
        if(k==0) base=best;
        printf("%7.0f%% %12.3f %10.0f MiB %10.2f %9.2fx\n",
               f[k]*100, best, W/1048576.0, gbs, base/best); fflush(stdout);
    }
    printf("\nGPU-only is the reference. A split only pays if the row is faster than the 0%% row.\n");
    return 0;
}
