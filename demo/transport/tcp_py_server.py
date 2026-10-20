"""(e) Raw TCP binary server, Python + numpy. Same wire format as tcp_server.c.

Wire: client sends uint32 n (little-endian) then n uint16 (little-endian) states.
Reply: ceil(n/8) bytes, bit k of byte j = decision of state 8j+k (LSB-first).
n == 0 closes. One client per process.

Run: python3 tcp_py_server.py PORT
"""
import socket
import struct
import sys
import numpy as np
from common import decide_np


def recv_into_exact(conn, mv, n):
    got = 0
    while got < n:
        k = conn.recv_into(mv[got:n])
        if k == 0:
            raise EOFError
        got += k


def main(port):
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(1)
    conn, _ = srv.accept()
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    hdr = bytearray(4)
    hmv = memoryview(hdr)
    buf = bytearray(0)
    bmv = memoryview(buf)
    while True:
        recv_into_exact(conn, hmv, 4)
        n = struct.unpack("<I", hdr)[0]
        if n == 0:
            break
        if len(buf) != 2 * n:
            buf = bytearray(2 * n)
            bmv = memoryview(buf)
        recv_into_exact(conn, bmv, 2 * n)
        states = np.frombuffer(buf, dtype="<u2")
        out = decide_np(states)
        conn.sendall(np.packbits(out, bitorder="little").tobytes())
    conn.close()
    srv.close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 18081)
