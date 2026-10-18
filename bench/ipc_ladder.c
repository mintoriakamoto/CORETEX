// ipc_ladder.c — the software boundary ladder, for a real decision workload.
//
// pcie_cliff.cu measured the hardware boundary (device<->host). This measures the boundary that
// AI infrastructure actually pays for: process<->process. Same workload, same machine, five
// transports. This is the decomposition behind the "transport tax" the transcripts observe but
// never break down.
//
//   S0  direct function call        (no boundary)
//   S1  /dev/shm ring buffer        (shared memory, no syscall)
//   S2  AF_UNIX SOCK_STREAM         (kernel, no network stack)
//   S3  TCP 127.0.0.1               (full network stack, no wire)
//   S4  HTTP/1.1 + JSON over TCP    (what every AI service does)
//
// Workload per round trip: 4-byte request in, one 32-threshold LUT decision, 8-byte response out.
// Single client, single server, sequential round trips — this measures LATENCY, which is what a
// per-request AI service pays. Throughput at batch is a different number and is measured elsewhere.

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <unistd.h>
#include <time.h>
#include <errno.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <fcntl.h>

static int32_t LUT[256];
static void init_lut(void){
    uint32_t s=0x9e3779b9u;
    for(int i=0;i<256;i++){ s^=s<<13; s^=s>>17; s^=s<<5; LUT[i]=(int32_t)(s%32); }
}
// the decision: 32 threshold comparisons against a 256-entry table -> 0..31 band
static inline uint64_t decide(uint32_t x){
    int32_t t = LUT[x & 255];
    uint64_t r = 0;
    for(int k=0;k<32;k++) r |= (uint64_t)((x>>(k&31)) > (uint32_t)t) << k;
    return r;
}

static double now_us(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e6 + t.tv_nsec/1e3; }

/* ---------------- S1: /dev/shm ring ---------------- */
struct shm_hdr { volatile uint32_t req; volatile uint32_t ack; volatile uint32_t x; volatile uint64_t y; };

/* ---------------- helpers ---------------- */
static void serve_unix(int fd){
    uint32_t x; uint64_t y;
    for(;;){
        ssize_t n=read(fd,&x,4); if(n<=0) break;
        y=decide(x);
        if(write(fd,&y,8)!=8) break;
    }
}
static void serve_tcp(int fd){
    int one=1; setsockopt(fd,IPPROTO_TCP,TCP_NODELAY,&one,sizeof one);
    uint32_t x; uint64_t y;
    for(;;){
        ssize_t n=read(fd,&x,4); if(n<=0) break;
        y=decide(x);
        if(write(fd,&y,8)!=8) break;
    }
}
static void serve_http(int fd){
    int one=1; setsockopt(fd,IPPROTO_TCP,TCP_NODELAY,&one,sizeof one);
    static char buf[8192];
    for(;;){
        // read one request (headers + body) until \r\n\r\n
        size_t got=0; int hdr_end=-1;
        while(got<sizeof buf-1){
            ssize_t n=read(fd,buf+got,sizeof buf-1-got); if(n<=0) return;
            got+=n; buf[got]=0;
            char *p=strstr(buf,"\r\n\r\n");
            if(p){ hdr_end=(int)(p-buf)+4; break; }
        }
        if(hdr_end<0) return;
        // find content-length, read body if needed
        uint32_t x=0;
        char *cl=strcasestr(buf,"content-length:");
        int need=0; if(cl) need=atoi(cl+15);
        size_t have=got-hdr_end;
        while((int)have<need){
            ssize_t n=read(fd,buf+got,sizeof buf-1-got); if(n<=0) return;
            got+=n; have+=n;
        }
        // body is JSON: {"x":12345}
        char *b=buf+hdr_end; if(have) b[have]=0;
        char *xs=strstr(b,"\"x\":"); if(xs) x=(uint32_t)strtoul(xs+4,NULL,10);
        uint64_t y=decide(x);
        char out[256];
        int len=snprintf(out,sizeof out,
            "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n{\"y\":%llu}",
            (int)snprintf(NULL,0,"{\"y\":%llu}",(unsigned long long)y), (unsigned long long)y);
        if(write(fd,out,len)!=len) return;
    }
}

int main(int argc, char**argv)
{
    int N = (argc>1)?atoi(argv[1]):20000;
    init_lut();

    printf("%-34s %12s %10s %10s\n","transport","us/roundtrip","ns","vs direct");
    fflush(stdout);

    /* ---- S0 direct ---- */
    double best=1e18; uint64_t sink=0;
    for(int r=0;r<5;r++){
        double a=now_us();
        for(int i=0;i<N;i++) sink += decide((uint32_t)i);
        double e=(now_us()-a)/N; if(e<best) best=e;
    }
    double s0=best;
    printf("%-34s %12.4f %10.1f %10s\n","S0 direct function call",s0,s0*1000,"1.00x"); fflush(stdout);

    /* ---- S1 /dev/shm ---- */
    {
        const char *path="/dev/shm/ipc_ladder_test";
        int fd=open(path,O_CREAT|O_RDWR|O_TRUNC,0600);
        if(fd<0){ perror("shm open"); return 1; }
        if(ftruncate(fd,4096)){ perror("ftruncate"); return 1; }
        struct shm_hdr *h=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        if(h==MAP_FAILED){ perror("mmap"); return 1; }
        h->req=0; h->ack=0;
        pid_t pid=fork();
        if(pid==0){
            uint32_t last=0;
            for(;;){ while(h->req==last){} last=h->req; h->y=decide(h->x); h->ack=last; }
            _exit(0);
        }
        best=1e18;
        for(int r=0;r<5;r++){
            uint32_t n=0;
            double a=now_us();
            for(int i=0;i<N;i++){
                h->x=(uint32_t)i; n++; h->req=n;
                while(h->ack!=n){}
                sink+=h->y;
            }
            double e=(now_us()-a)/N; if(e<best) best=e;
        }
        double s1=best;
        printf("%-34s %12.4f %10.1f %10.1fx\n","S1 /dev/shm ring buffer",s1,s1*1000,s1/s0); fflush(stdout);
        kill(pid,SIGKILL); waitpid(pid,NULL,0); munmap(h,4096); close(fd); unlink(path);
    }

    /* ---- S2 AF_UNIX ---- */
    {
        const char *path="/tmp/ipc_ladder.sock"; unlink(path);
        int srv=socket(AF_UNIX,SOCK_STREAM,0);
        struct sockaddr_un sa={0}; sa.sun_family=AF_UNIX; strcpy(sa.sun_path,path);
        if(bind(srv,(void*)&sa,sizeof sa)){ perror("bind unix"); return 1; }
        listen(srv,1);
        pid_t pid=fork();
        if(pid==0){ int c=accept(srv,NULL,NULL); serve_unix(c); _exit(0); }
        int c=socket(AF_UNIX,SOCK_STREAM,0);
        if(connect(c,(void*)&sa,sizeof sa)){ perror("connect unix"); return 1; }
        best=1e18;
        for(int r=0;r<5;r++){
            double a=now_us();
            for(int i=0;i<N;i++){
                uint32_t x=(uint32_t)i; uint64_t y;
                if(write(c,&x,4)!=4) return 1;
                if(read(c,&y,8)!=8) return 1;
                sink+=y;
            }
            double e=(now_us()-a)/N; if(e<best) best=e;
        }
        double s2=best;
        printf("%-34s %12.4f %10.1f %10.1fx\n","S2 AF_UNIX SOCK_STREAM",s2,s2*1000,s2/s0); fflush(stdout);
        close(c); kill(pid,SIGKILL); waitpid(pid,NULL,0); close(srv); unlink(path);
    }

    /* ---- S3 TCP loopback ---- */
    int port=0;
    {
        int srv=socket(AF_INET,SOCK_STREAM,0);
        int one=1; setsockopt(srv,SOL_SOCKET,SO_REUSEADDR,&one,sizeof one);
        struct sockaddr_in sa={0}; sa.sin_family=AF_INET; sa.sin_addr.s_addr=htonl(INADDR_LOOPBACK); sa.sin_port=0;
        if(bind(srv,(void*)&sa,sizeof sa)){ perror("bind tcp"); return 1; }
        socklen_t sl=sizeof sa; getsockname(srv,(void*)&sa,&sl); port=ntohs(sa.sin_port);
        listen(srv,1);
        pid_t pid=fork();
        if(pid==0){ int c=accept(srv,NULL,NULL); serve_tcp(c); _exit(0); }
        int c=socket(AF_INET,SOCK_STREAM,0);
        setsockopt(c,IPPROTO_TCP,TCP_NODELAY,&one,sizeof one);
        if(connect(c,(void*)&sa,sizeof sa)){ perror("connect tcp"); return 1; }
        best=1e18;
        for(int r=0;r<5;r++){
            double a=now_us();
            for(int i=0;i<N;i++){
                uint32_t x=(uint32_t)i; uint64_t y;
                if(write(c,&x,4)!=4) return 1;
                if(read(c,&y,8)!=8) return 1;
                sink+=y;
            }
            double e=(now_us()-a)/N; if(e<best) best=e;
        }
        double s3=best;
        printf("%-34s %12.4f %10.1f %10.1fx\n","S3 TCP 127.0.0.1 (binary)",s3,s3*1000,s3/s0); fflush(stdout);
        close(c); kill(pid,SIGKILL); waitpid(pid,NULL,0); close(srv);
    }

    /* ---- S4 HTTP/1.1 + JSON over TCP ---- */
    {
        int srv=socket(AF_INET,SOCK_STREAM,0);
        int one=1; setsockopt(srv,SOL_SOCKET,SO_REUSEADDR,&one,sizeof one);
        struct sockaddr_in sa={0}; sa.sin_family=AF_INET; sa.sin_addr.s_addr=htonl(INADDR_LOOPBACK); sa.sin_port=0;
        if(bind(srv,(void*)&sa,sizeof sa)){ perror("bind http"); return 1; }
        socklen_t sl=sizeof sa; getsockname(srv,(void*)&sa,&sl); port=ntohs(sa.sin_port);
        listen(srv,1);
        pid_t pid=fork();
        if(pid==0){ int c=accept(srv,NULL,NULL); serve_http(c); _exit(0); }
        int c=socket(AF_INET,SOCK_STREAM,0);
        setsockopt(c,IPPROTO_TCP,TCP_NODELAY,&one,sizeof one);
        if(connect(c,(void*)&sa,sizeof sa)){ perror("connect http"); return 1; }
        int n4 = N/4; if(n4<500) n4=500;
        best=1e18;
        for(int r=0;r<5;r++){
            double a=now_us();
            for(int i=0;i<n4;i++){
                char body[64]; int bl=snprintf(body,sizeof body,"{\"x\":%d}",i);
                char req[512];
                int rl=snprintf(req,sizeof req,
                    "POST /decide HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
                    "Content-Length: %d\r\nConnection: keep-alive\r\n\r\n%s", bl, body);
                if(write(c,req,rl)!=rl) return 1;
                char resp[512]; ssize_t n=read(c,resp,sizeof resp-1);
                if(n<=0) return 1;
                resp[n]=0;
                char *p=strstr(resp,"\"y\":"); if(p) sink+=strtoull(p+4,NULL,10);
            }
            double e=(now_us()-a)/n4; if(e<best) best=e;
        }
        double s4=best;
        printf("%-34s %12.4f %10.1f %10.1fx\n","S4 HTTP/1.1 + JSON (keep-alive)",s4,s4*1000,s4/s0); fflush(stdout);
        close(c); kill(pid,SIGKILL); waitpid(pid,NULL,0); close(srv);
    }

    printf("\nsink=%llu\n",(unsigned long long)sink);
    return 0;
}
