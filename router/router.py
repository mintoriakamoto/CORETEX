# Copyright (c) 2026 Jonathan Cook. Exact-decision router: compiled table for bounded 16-bit states, fallback otherwise.
import hashlib

def reference(state: int) -> bool:
    """Float-spec-equivalent integer rule on a 16-bit state (flags must be zero)."""
    t, r, blk = state & 127, (state >> 7) & 127, state >> 14
    return blk == 0 and (5 * t - 4 * r) >= 143

class CompiledTable:
    """All 65,536 answers, built once and verified against the reference before use."""
    def __init__(self, rule=reference):
        self.bits = bytearray(65536 // 8)
        for s in range(65536):
            if rule(s):
                self.bits[s >> 3] |= 1 << (s & 7)
        self.digest = hashlib.sha256(bytes(self.bits)).hexdigest()
    def lookup(self, s: int) -> bool:
        return bool(self.bits[s >> 3] >> (s & 7) & 1)
    def verify(self, rule=reference) -> int:
        """Number of mismatches vs the reference; 0 means exact."""
        return sum(self.lookup(s) != rule(s) for s in range(65536))

class Router:
    def __init__(self, table: CompiledTable, fallback):
        self.table, self.fallback = table, fallback
        self.table_hits = 0
        self.fallback_calls = 0
        if table.verify() != 0:
            raise ValueError("compiled table failed exact verification; refusing to serve")
    def decide(self, x):
        if isinstance(x, int) and 0 <= x < 65536:
            self.table_hits += 1
            return self.table.lookup(x)
        self.fallback_calls += 1
        return self.fallback(x)   # exceptions propagate; never replaced with a default
