// keccak_chain.cu — does register residency compose across a chain of serial permutations?
//
// This is the X11 question. X11 is eleven serial permutations chained: blake, bmw, groestl, jh,
// keccak, skein, luffa, cubehash, shavite, simd, echo. Register residency already measured 14.20x
// on keccak, which is ONE of the eleven. So is X11 worth 11 x 14.20 = 156x, or 14.20x, or the
// worst component?
//
// notes/WINS_DONT_COMPOSE.md says wins do not compose (105x product, 6.16x measured). This tests
// whether that holds for a chain of identical serial stages, where each stage has the same spill.
//
// Variant A: state as uint64_t s[25]        -> addressable, spills to local memory
// Variant B: state as 25 named scalars      -> stays in registers
// Chain depth D: hash D times, feeding the digest forward.
//
// If the gain is flat in D, the compiler reuses one spill slot and the gain is per-stage, which
// composes. If the gain shrinks with D, spill slots multiply and the win does not compound.

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cuda_runtime.h>

#define CK(x) do{ cudaError_t e=(x); if(e!=cudaSuccess){ \
  printf("CUDA error %s line %d\n", cudaGetErrorString(e), __LINE__); exit(1);} }while(0)

__device__ __constant__ uint64_t RC[24] = {
0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL,
0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000000aULL,
0x000000008000808bULL,0x800000000000008bULL,0x8000000000008089ULL,0x8000000000008003ULL,
0x8000000000008002ULL,0x8000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
0x8000000080008081ULL,0x8000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL};

__device__ __constant__ int RHO[25] = {
 0, 1,62,28,27,
36,44, 6,55,20,
 3,10,43,25,39,
41,45,15,21, 8,
18, 2,61,56,14};
// RHO[x + 5*y]

#define ROTL64(x,n) ((n)==0 ? (x) : (((x)<<(n)) | ((x)>>(64-(n)))))

/* ---------- variant A: array state ---------- */
__device__ void keccakA(uint64_t out[4], const uint64_t in[4])
{
    uint64_t s[25];
    #pragma unroll
    for(int i=0;i<25;i++) s[i]=0;
    #pragma unroll
    for(int i=0;i<4;i++) s[i]=in[i];

    #pragma unroll 1
    for(int r=0;r<24;r++){
        uint64_t C[5], D[5], B[25];
        #pragma unroll
        for(int x=0;x<5;x++) C[x]=s[x]^s[x+5]^s[x+10]^s[x+15]^s[x+20];
        #pragma unroll
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^ROTL64(C[(x+1)%5],1);
        #pragma unroll
        for(int i=0;i<25;i++) s[i]^=D[i%5];
        // rho + pi:  B[y + 5*((2x+3y)%5)] = rotl(A[x + 5y], RHO[x+5y])
        #pragma unroll
        for(int y=0;y<5;y++)
            #pragma unroll
            for(int x=0;x<5;x++){
                int nx=y, ny=(2*x+3*y)%5;
                B[nx + 5*ny] = ROTL64(s[x + 5*y], RHO[x+5*y]);
            }
        // chi
        #pragma unroll
        for(int y=0;y<5;y++)
            #pragma unroll
            for(int x=0;x<5;x++)
                s[x+5*y] = B[x+5*y] ^ ((~B[(x+1)%5 + 5*y]) & B[(x+2)%5 + 5*y]);
        s[0]^=RC[r];
    }
    #pragma unroll
    for(int i=0;i<4;i++) out[i]=s[i];
}

/* ---------- variant B: 25 named scalars ---------- */
__device__ void keccakB(uint64_t out[4], const uint64_t in[4])
{
    uint64_t a00=0,a01=0,a02=0,a03=0,a04=0,
             a10=0,a11=0,a12=0,a13=0,a14=0,
             a20=0,a21=0,a22=0,a23=0,a24=0,
             a30=0,a31=0,a32=0,a33=0,a34=0,
             a40=0,a41=0,a42=0,a43=0,a44=0;
    a00=in[0]; a01=in[1]; a02=in[2]; a03=in[3];

    #pragma unroll 1
    for(int r=0;r<24;r++){
        uint64_t c0,c1,c2,c3,c4,d0,d1,d2,d3,d4;
        uint64_t b00,b01,b02,b03,b04,b10,b11,b12,b13,b14,
                 b20,b21,b22,b23,b24,b30,b31,b32,b33,b34,
                 b40,b41,b42,b43,b44;

        c0=a00^a10^a20^a30^a40;  c1=a01^a11^a21^a31^a41;
        c2=a02^a12^a22^a32^a42;  c3=a03^a13^a23^a33^a43;
        c4=a04^a14^a24^a34^a44;
        d0=c4^ROTL64(c1,1); d1=c0^ROTL64(c2,1); d2=c1^ROTL64(c3,1);
        d3=c2^ROTL64(c4,1); d4=c3^ROTL64(c0,1);
        a00^=d0; a01^=d1; a02^=d2; a03^=d3; a04^=d4;
        a10^=d0; a11^=d1; a12^=d2; a13^=d3; a14^=d4;
        a20^=d0; a21^=d1; a22^=d2; a23^=d3; a24^=d4;
        a30^=d0; a31^=d1; a32^=d2; a33^=d3; a34^=d4;
        a40^=d0; a41^=d1; a42^=d2; a43^=d3; a44^=d4;

        // rho + pi: B[y][(2x+3y)%5] = rotl(A[x][y], r[x][y]);  aYX=A[x][y], bYX=B[x][y]
        b00=ROTL64(a00,0); b20=ROTL64(a01,1); b40=ROTL64(a02,62); b10=ROTL64(a03,28); b30=ROTL64(a04,27);
        b31=ROTL64(a10,36); b01=ROTL64(a11,44); b21=ROTL64(a12,6); b41=ROTL64(a13,55); b11=ROTL64(a14,20);
        b12=ROTL64(a20,3); b32=ROTL64(a21,10); b02=ROTL64(a22,43); b22=ROTL64(a23,25); b42=ROTL64(a24,39);
        b43=ROTL64(a30,41); b13=ROTL64(a31,45); b33=ROTL64(a32,15); b03=ROTL64(a33,21); b23=ROTL64(a34,8);
        b24=ROTL64(a40,18); b44=ROTL64(a41,2); b14=ROTL64(a42,61); b34=ROTL64(a43,56); b04=ROTL64(a44,14);
        // chi: A[x][y] = B[x][y] ^ (~B[x+1][y] & B[x+2][y])
        a00=b00^((~b01)&b02); a01=b01^((~b02)&b03); a02=b02^((~b03)&b04); a03=b03^((~b04)&b00); a04=b04^((~b00)&b01);
        a10=b10^((~b11)&b12); a11=b11^((~b12)&b13); a12=b12^((~b13)&b14); a13=b13^((~b14)&b10); a14=b14^((~b10)&b11);
        a20=b20^((~b21)&b22); a21=b21^((~b22)&b23); a22=b22^((~b23)&b24); a23=b23^((~b24)&b20); a24=b24^((~b20)&b21);
        a30=b30^((~b31)&b32); a31=b31^((~b32)&b33); a32=b32^((~b33)&b34); a33=b33^((~b34)&b30); a34=b34^((~b30)&b31);
        a40=b40^((~b41)&b42); a41=b41^((~b42)&b43); a42=b42^((~b43)&b44); a43=b43^((~b44)&b40); a44=b44^((~b40)&b41);
        a00^=RC[r];
    }
    out[0]=a00; out[1]=a01; out[2]=a02; out[3]=a03;
}


/* ---------- variant C: pointer parameter (how real hash code is written) ---------- */
__device__ __forceinline__ void keccakC(uint64_t s[25])
{
    uint64_t bc[5], t;
    #pragma unroll 1
    for(int r=0;r<24;r++){
        #pragma unroll
        for(int i=0;i<5;i++) bc[i]=s[i]^s[i+5]^s[i+10]^s[i+15]^s[i+20];
        #pragma unroll
        for(int i=0;i<5;i++){
            t = bc[(i+4)%5] ^ ROTL64(bc[(i+1)%5],1);
            #pragma unroll
            for(int j=0;j<25;j+=5) s[j+i]^=t;
        }
        uint64_t B[25];
        #pragma unroll
        for(int y=0;y<5;y++)
            #pragma unroll
            for(int x=0;x<5;x++)
                B[y + 5*((2*x+3*y)%5)] = ROTL64(s[x+5*y], RHO[x+5*y]);
        #pragma unroll
        for(int y=0;y<5;y++)
            #pragma unroll
            for(int x=0;x<5;x++)
                s[x+5*y] = B[x+5*y] ^ ((~B[(x+1)%5 + 5*y]) & B[(x+2)%5 + 5*y]);
        s[0]^=RC[r];
    }
}

/* ---------- kernels: chain depth as a template ---------- */
template<int D, int VAR>
__global__ void chain_kernel(uint64_t *out, size_t n, uint64_t seed)
{
    size_t i=(size_t)blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=n) return;
    uint64_t v[4];
    v[0]=seed+i; v[1]=seed^0x9e3779b97f4a7c15ULL; v[2]=i*0x2545F4914F6CDD1DULL; v[3]=~i;
    #pragma unroll
    for(int k=0;k<D;k++){
        uint64_t t[4];
        if(VAR==0) keccakA(t,v);
        else if(VAR==1) keccakB(t,v);
        else { uint64_t s[25]; for(int q=0;q<25;q++) s[q]=0; s[0]=v[0]; s[1]=v[1]; s[2]=v[2]; s[3]=v[3];
               keccakC(s); t[0]=s[0]; t[1]=s[1]; t[2]=s[2]; t[3]=s[3]; }
        v[0]=t[0]; v[1]=t[1]; v[2]=t[2]; v[3]=t[3];
    }
    out[i*4+0]=v[0]; out[i*4+1]=v[1]; out[i*4+2]=v[2]; out[i*4+3]=v[3];
}

static double now_ms(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e3+t.tv_nsec/1e6; }

template<int D,int VAR>
double run(uint64_t *d, size_t n, int blocks, int threads, uint64_t *h)
{
    double best=1e18;
    for(int r=0;r<5;r++){
        CK(cudaMemset(d,0,n*32));
        CK(cudaDeviceSynchronize());
        double a=now_ms();
        chain_kernel<D,VAR><<<blocks,threads>>>(d,n,0x1234567);
        CK(cudaDeviceSynchronize());
        double e=now_ms()-a; if(e<best) best=e;
    }
    CK(cudaMemcpy(h,d,n*32,cudaMemcpyDeviceToHost));
    return best;
}

int main()
{
    size_t n = 1u<<20;
    int blocks=20*32, threads=256;
    uint64_t *d, *h; CK(cudaMalloc((void**)&d,n*32)); CK(cudaMallocHost((void**)&h,n*32));

    // correctness gate: both variants must agree, or one of them is wrong and no timing matters
    {
        uint64_t *d2; CK(cudaMalloc((void**)&d2,n*32));
        uint64_t *ha=(uint64_t*)malloc(n*32), *hb=(uint64_t*)malloc(n*32);
        chain_kernel<1,0><<<blocks,threads>>>(d,n,0x1234567); CK(cudaDeviceSynchronize());
        CK(cudaMemcpy(ha,d,n*32,cudaMemcpyDeviceToHost));
        chain_kernel<1,1><<<blocks,threads>>>(d2,n,0x1234567); CK(cudaDeviceSynchronize());
        CK(cudaMemcpy(hb,d2,n*32,cudaMemcpyDeviceToHost));
        uint64_t *hc=(uint64_t*)malloc(n*32);
        chain_kernel<1,2><<<blocks,threads>>>(d2,n,0x1234567); CK(cudaDeviceSynchronize());
        CK(cudaMemcpy(hc,d2,n*32,cudaMemcpyDeviceToHost));
        int bad=0, badc=0;
        for(size_t i=0;i<n*4;i++){ if(ha[i]!=hb[i]) bad++; if(ha[i]!=hc[i]) badc++; }
        printf("correctness: A vs B = %d bad, A vs C = %d bad  %s\n", bad, badc, (bad||badc)?"FAIL":"OK");
        printf("  A[0]=%016llx  B[0]=%016llx\n",(unsigned long long)ha[0],(unsigned long long)hb[0]);
        if(bad||badc){ printf("variants disagree - aborting\n"); return 1; }
        free(ha); free(hb); free(hc); cudaFree(d2);
    }
    printf("n=%zu  grid=%dx%d\n\n", n, blocks, threads);
    printf("%6s %14s %14s %10s %12s\n","depth","A array MH/s","B scalar MH/s","gain","A spill B");
    fflush(stdout);

    double g1=0;
    for(int D=1; D<=8; D*=2){
        double a,b;
        switch(D){
        case 1: a=run<1,0>(d,n,blocks,threads,h); b=run<1,1>(d,n,blocks,threads,h); break;
        case 2: a=run<2,0>(d,n,blocks,threads,h); b=run<2,1>(d,n,blocks,threads,h); break;
        case 4: a=run<4,0>(d,n,blocks,threads,h); b=run<4,1>(d,n,blocks,threads,h); break;
        default:a=run<8,0>(d,n,blocks,threads,h); b=run<8,1>(d,n,blocks,threads,h); break;
        }
        double ha = n/(a/1e3)/1e6, hb = n/(b/1e3)/1e6;
        if(D==1) g1 = hb/ha;
        printf("%6d %14.2f %14.2f %9.2fx %12s\n", D, ha, hb, hb/ha, ""); fflush(stdout);
    }
    printf("\nIf the gain is flat, the compiler reuses one spill slot -> residency composes.\n");
    printf("If it decays, spill slots multiply -> X11 is not 11x the keccak win.\n");
    return 0;
}
