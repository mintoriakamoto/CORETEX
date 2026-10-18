#include <cstdio>
__global__ void k(int*n){n[0]=42;}
int main(){int*h;cudaMalloc(&h,4);k<<<1,1>>>(h);int v;cudaMemcpy(&v,h,4,cudaMemcpyDeviceToHost);
printf("compiled+ran: %d\n",v);return 0;}
