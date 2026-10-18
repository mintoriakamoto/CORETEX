// One decision per round trip, five transports, same machine: what does each boundary cost?
// Build: gcc -O2 -pthread ipc_ladder.c -o ipc_ladder      Run: ./ipc_ladder
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sched.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define LO (-2000)
#define HI 2000
__attribute__((noinline)) static uint8_t decide(uint8_t t, uint8_t r) {
    int z = -1143 + 40 * (int)t - 32 * (int)r;
    return z >= HI ? 0 : (z <= LO ? 1 : 2);
}
static double now(void) { struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); return ts.tv_sec + ts.tv_nsec * 1e-9; }
static void pin(int cpu) { cpu_set_t s; CPU_ZERO(&s); CPU_SET(cpu, &s); sched_setaffinity(0, sizeof s, &s); }

static void read_full(int fd, void *p, size_t n) { char *c = p; while (n) { ssize_t k = read(fd, c, n); if (k <= 0) exit(1); c += k; n -= (size_t)k; } }
static void write_full(int fd, const void *p, size_t n) { const char *c = p; while (n) { ssize_t k = write(fd, c, n); if (k <= 0) exit(1); c += k; n -= (size_t)k; } }

static void serve_bin(int fd, long n) {
    pin(1);
    for (long i = 0; i < n; i++) { uint8_t q[4]; read_full(fd, q, 4); uint64_t a = decide(q[0], q[1]); write_full(fd, &a, 8); }
    _exit(0);
}

static int read_http(int fd, char *buf, size_t cap) {
    size_t got = 0;
    for (;;) {
        ssize_t k = read(fd, buf + got, cap - 1 - got);
        if (k <= 0) return -1;
        got += (size_t)k; buf[got] = 0;
        char *h = strstr(buf, "\r\n\r\n");
        if (h) {
            char *cl = strcasestr(buf, "Content-Length:");
            size_t body = cl ? (size_t)atoi(cl + 15) : 0;
            size_t need = (size_t)(h + 4 - buf) + body;
            while (got < need) { k = read(fd, buf + got, cap - 1 - got); if (k <= 0) return -1; got += (size_t)k; }
            buf[got] = 0;
            return (int)(h + 4 - buf);
        }
    }
}

static void serve_http(int fd, long n) {
    pin(1);
    char buf[4096], out[256], body[64];
    for (long i = 0; i < n; i++) {
        int off = read_http(fd, buf, sizeof buf);
        if (off < 0) _exit(1);
        int t = 0, r = 0;
        char *pt = strstr(buf + off, "\"t\":"), *pr = strstr(buf + off, "\"r\":");
        if (pt) t = atoi(pt + 4);
        if (pr) r = atoi(pr + 4);
        int bl = snprintf(body, sizeof body, "{\"verdict\":%d}", decide((uint8_t)t, (uint8_t)r));
        int ol = snprintf(out, sizeof out, "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n%s", bl, body);
        write_full(fd, out, (size_t)ol);
    }
    _exit(0);
}

static int tcp_pair(int *cli, pid_t *pid, int http, long n) {
    int ls = socket(AF_INET, SOCK_STREAM, 0), one = 1;
    setsockopt(ls, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    struct sockaddr_in a = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK), .sin_port = 0};
    bind(ls, (void *)&a, sizeof a); listen(ls, 1);
    socklen_t al = sizeof a; getsockname(ls, (void *)&a, &al);
    *pid = fork();
    if (*pid == 0) {
        int c = accept(ls, NULL, NULL);
        setsockopt(c, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one);
        if (http) serve_http(c, n); else serve_bin(c, n);
    }
    *cli = socket(AF_INET, SOCK_STREAM, 0);
    setsockopt(*cli, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one);
    if (connect(*cli, (void *)&a, sizeof a)) return -1;
    close(ls);
    return 0;
}

int main(void) {
    pin(0);
    double res[5] = {0};
    const char *names[5] = {"S0 direct function call", "S1 shared-memory ring (2 procs)", "S2 AF_UNIX socket", "S3 TCP loopback, binary", "S4 HTTP/1.1 + JSON, keep-alive"};
    uint64_t sink = 0;

    { long n = 50000000; double best = 1e30;
      for (int rep = 0; rep < 3; rep++) { double t0 = now(); for (long i = 0; i < n; i++) sink += decide((uint8_t)i, (uint8_t)(i >> 8)); double d = (now() - t0) / n; if (d < best) best = d; }
      res[0] = best; }

    { long n = 2000000; double best = 1e30;
      for (int rep = 0; rep < 3; rep++) {
          _Atomic uint64_t *sh = mmap(NULL, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
          _Atomic uint64_t *req = sh, *resp = sh + 16;  // separate cache lines
          atomic_store(req, 0); atomic_store(resp, 0);
          pid_t p = fork();
          if (p == 0) {
              pin(1);
              for (long i = 1; i <= n; i++) {
                  uint64_t q; while (((q = atomic_load_explicit(req, memory_order_acquire)) >> 32) != (uint64_t)i) ;
                  atomic_store_explicit(resp, ((uint64_t)i << 32) | decide((uint8_t)q, (uint8_t)(q >> 8)), memory_order_release);
              }
              _exit(0);
          }
          double t0 = now();
          for (long i = 1; i <= n; i++) {
              atomic_store_explicit(req, ((uint64_t)i << 32) | (uint64_t)(i & 0xffff), memory_order_release);
              uint64_t a; while (((a = atomic_load_explicit(resp, memory_order_acquire)) >> 32) != (uint64_t)i) ;
              sink += a & 0xff;
          }
          double d = (now() - t0) / n; waitpid(p, NULL, 0); munmap(sh, 4096);
          if (d < best) best = d;
      }
      res[1] = best; }

    { long n = 200000; double best = 1e30;
      for (int rep = 0; rep < 3; rep++) {
          int sv[2]; socketpair(AF_UNIX, SOCK_STREAM, 0, sv);
          pid_t p = fork();
          if (p == 0) { close(sv[0]); serve_bin(sv[1], n); }
          close(sv[1]);
          double t0 = now();
          for (long i = 0; i < n; i++) { uint8_t q[4] = {(uint8_t)i, (uint8_t)(i >> 8)}; uint64_t a; write_full(sv[0], q, 4); read_full(sv[0], &a, 8); sink += a; }
          double d = (now() - t0) / n; close(sv[0]); waitpid(p, NULL, 0);
          if (d < best) best = d;
      }
      res[2] = best; }

    for (int http = 0; http <= 1; http++) {
        long n = 100000; double best = 1e30;
        for (int rep = 0; rep < 3; rep++) {
            int c; pid_t p;
            if (tcp_pair(&c, &p, http, n)) { fprintf(stderr, "tcp setup failed\n"); return 1; }
            char buf[4096];
            double t0 = now();
            for (long i = 0; i < n; i++) {
                if (!http) { uint8_t q[4] = {(uint8_t)i, (uint8_t)(i >> 8)}; uint64_t a; write_full(c, q, 4); read_full(c, &a, 8); sink += a; }
                else {
                    char body[64], req[256];
                    int bl = snprintf(body, sizeof body, "{\"t\":%d,\"r\":%d}", (int)(i & 255), (int)((i >> 8) & 255));
                    int rl = snprintf(req, sizeof req, "POST /v1/decide HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n%s", bl, body);
                    write_full(c, req, (size_t)rl);
                    int off = read_http(c, buf, sizeof buf);
                    if (off < 0) return 1;
                    sink += (uint64_t)atoi(strstr(buf + off, ":") + 1);
                }
            }
            double d = (now() - t0) / n; close(c); waitpid(p, NULL, 0);
            if (d < best) best = d;
        }
        res[3 + http] = best;
    }

    printf("%-34s %12s %10s %14s\n", "transport", "ns/round trip", "vs direct", "added ns (share)");
    double total = res[4] - res[0];
    for (int k = 0; k < 5; k++) {
        double add = k ? res[k] - res[k - 1] : 0;
        printf("%-34s %12.1f %9.1fx %8.0f (%4.1f%%)\n", names[k], res[k] * 1e9, res[k] / res[0], add * 1e9, k ? 100 * add / total : 0.0);
    }
    printf("sink=%llu\n", (unsigned long long)sink);
    return 0;
}
