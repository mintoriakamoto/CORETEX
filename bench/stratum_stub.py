
"""stratum_stub.py — minimal stratum v1 server so a miner will hash with no pool.

All writes go through ONE buffered file object per connection; mixing raw
socket.sendall() with makefile() writes interleaves bytes mid-JSON and the miner
drops the connection. A per-connection thread pushes a fresh job every 2 s.
"""
import socket, json, threading, time, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 3333
TTL  = float(sys.argv[2]) if len(sys.argv) > 2 else 120


def notify(jobid):
    return {"id": None, "method": "mining.notify", "params": [
        str(jobid), "00" * 16, "00" * 8, "00" * 8, [],
        "00000001", "1d00ffff", format(int(time.time()) & 0xffffffff, "08x"), True]}


def handle(conn, addr):
    f = conn.makefile("rwb")
    stop = threading.Event()

    def pump():
        n = 0
        while not stop.is_set():
            time.sleep(2)
            n += 1
            try:
                f.write((json.dumps(notify(n)) + "\n").encode()); f.flush()
            except Exception:
                break

    try:
        while True:
            line = f.readline()
            if not line:
                break
            try:
                msg = json.loads(line)
            except Exception:
                continue
            mid, method = msg.get("id"), msg.get("method")
            if method == "mining.subscribe":
                r = {"id": mid, "result": [[["mining.set_difficulty", "1"],
                                            ["mining.notify", "1"]], "deadbeef", 4], "error": None}
            else:
                r = {"id": mid, "result": True, "error": None}
            f.write((json.dumps(r) + "\n").encode()); f.flush()
            if method == "mining.authorize":
                f.write((json.dumps({"id": None, "method": "mining.set_difficulty",
                                     "params": [1]}) + "\n").encode()); f.flush()
                f.write((json.dumps(notify(0)) + "\n").encode()); f.flush()
                threading.Thread(target=pump, daemon=True).start()
    except Exception:
        pass
    finally:
        stop.set()
        try: conn.close()
        except Exception: pass


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", PORT)); srv.listen(8); srv.settimeout(1.0)
    print(f"stub on {PORT} ttl={TTL}", flush=True)
    end = time.time() + TTL
    while time.time() < end:
        try:
            c, a = srv.accept()
            threading.Thread(target=handle, args=(c, a), daemon=True).start()
        except socket.timeout:
            continue
        except Exception:
            break
    srv.close()


if __name__ == "__main__":
    main()
