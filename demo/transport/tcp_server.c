/* (e') Raw TCP binary server in C, same wire format as tcp_py_server.py.
 * Wire: client sends uint32 n (little-endian), then n uint16 little-endian states.
 * Server replies ceil(n/8) bytes: bit k of byte j = decision of state 8j+k (LSB-first).
 * n == 0 closes the connection. One client connection per process.
 * Build: gcc -O3 -march=native -DNDEBUG -o bin/tcp_c_server tcp_server.c
 * Run:   ./bin/tcp_c_server 18082
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>

static inline int dec(uint16_t s) {
    int t = s & 127, r = (s >> 7) & 127, blk = s >> 14;
    int Z = -1143 + 40 * t - 32 * r;
    return (Z > 0) & (blk == 0);
}

static int rd_exact(int fd, void *buf, size_t n) {
    size_t got = 0;
    while (got < n) {
        ssize_t k = recv(fd, (char *)buf + got, n - got, 0);
        if (k <= 0) return -1;
        got += (size_t)k;
    }
    return 0;
}

static int wr_exact(int fd, const void *buf, size_t n) {
    size_t sent = 0;
    while (sent < n) {
        ssize_t k = send(fd, (const char *)buf + sent, n - sent, 0);
        if (k <= 0) return -1;
        sent += (size_t)k;
    }
    return 0;
}

int main(int argc, char **argv) {
    int port = argc > 1 ? atoi(argv[1]) : 18082;
    int ls = socket(AF_INET, SOCK_STREAM, 0);
    int one = 1;
    setsockopt(ls, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    struct sockaddr_in a;
    memset(&a, 0, sizeof a);
    a.sin_family = AF_INET;
    a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    a.sin_port = htons((uint16_t)port);
    if (bind(ls, (struct sockaddr *)&a, sizeof a) || listen(ls, 1)) { perror("bind/listen"); return 1; }
    int fd = accept(ls, NULL, NULL);
    if (fd < 0) { perror("accept"); return 1; }
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one);

    size_t cap = 0;
    uint16_t *in = NULL;
    uint8_t *out = NULL;
    for (;;) {
        uint8_t hdr[4];
        if (rd_exact(fd, hdr, 4)) break;
        uint32_t n = (uint32_t)hdr[0] | ((uint32_t)hdr[1] << 8) | ((uint32_t)hdr[2] << 16) | ((uint32_t)hdr[3] << 24);
        if (n == 0) break;
        if (n > cap) {
            free(in); free(out);
            cap = n;
            in = malloc((size_t)n * 2);
            out = malloc((size_t)n / 8 + 1);
        }
        if (rd_exact(fd, in, (size_t)n * 2)) break;
        size_t nb = ((size_t)n + 7) / 8;
        memset(out, 0, nb);
        for (size_t i = 0; i < n; i++) out[i >> 3] |= (uint8_t)(dec(in[i]) << (i & 7));
        if (wr_exact(fd, out, nb)) break;
    }
    close(fd);
    close(ls);
    return 0;
}
