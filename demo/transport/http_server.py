"""(c) and (d) localhost HTTP+JSON server.

POST /v1/decide        body {"state": int}            -> {"approve": bool}   (one decision per request)
POST /v1/decide/batch  body {"states": [int, ...]}    -> {"approve": [bool, ...]}  (batch, numpy inside)

Run: python3 http_server.py PORT
"""
import sys
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import numpy as np
from common import decide_one, decide_np


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"          # keep-alive
    disable_nagle_algorithm = True          # avoid 40 ms delayed-ACK stalls on small writes

    def log_message(self, *args):
        pass

    def _reply(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(n)
        if self.path == "/v1/decide":
            s = json.loads(body)["state"]
            self._reply({"approve": bool(decide_one(s))})
        elif self.path == "/v1/decide/batch":
            states = json.loads(body)["states"]
            arr = np.asarray(states, dtype=np.uint16)
            self._reply({"approve": decide_np(arr).tolist()})
        else:
            self.send_error(404)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18080
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
