#!/usr/bin/env bash
# Reproduce the transport ladder. Run from anywhere: bash /home/user/CORETEX/demo/transport/run_all.sh
# Output: results/results.jsonl (raw per-rep times + correctness counts), results/mutant.jsonl,
#         results/summary.txt (ladder table, ratios, per-request overhead fits).
set -euo pipefail
D=/home/user/CORETEX/demo/transport
cd "$D"
mkdir -p bin results
HTTP_PORT=${HTTP_PORT:-18080}
TCP_PY_PORT=${TCP_PY_PORT:-18081}
TCP_C_PORT=${TCP_C_PORT:-18082}

gcc -O3 -march=native -DNDEBUG -o bin/inproc inproc.c
gcc -O3 -march=native -DNDEBUG -DCONST=-1135 -o bin/inproc_mutant inproc.c   # negative control (must be detected)
gcc -O3 -march=native -DNDEBUG -o bin/tcp_c_server tcp_server.c

: > results/results.jsonl
./bin/inproc >> results/results.jsonl                 # (a)
python3 py_paths.py >> results/results.jsonl         # (b) + negative controls
./bin/inproc_mutant > results/mutant.jsonl

# (c)+(d) HTTP server, keep-alive client
python3 http_server.py "$HTTP_PORT" & HPID=$!
trap 'kill $HPID 2>/dev/null || true' EXIT
python3 http_client.py "$HTTP_PORT" >> results/results.jsonl
kill $HPID 2>/dev/null || true; wait $HPID 2>/dev/null || true

# (e) raw TCP binary, Python server
python3 tcp_py_server.py "$TCP_PY_PORT" & P1=$!
python3 tcp_client.py "$TCP_PY_PORT" tcp_binary_py >> results/results.jsonl
wait $P1 2>/dev/null || true

# (e') raw TCP binary, C server (transport ceiling with the same client)
./bin/tcp_c_server "$TCP_C_PORT" & P2=$!
python3 tcp_client.py "$TCP_C_PORT" tcp_binary_c >> results/results.jsonl
wait $P2 2>/dev/null || true

python3 summarize.py results/results.jsonl results/mutant.jsonl | tee results/summary.txt
