# Result: exact-decision router (2026-10-21), per PREREG.md

pytest: 5 passed.
1. Compiled table == reference on all 65,536 states: PASS (verify() = 0).
2. In-domain inputs served only from the table (fallback never called): PASS.
3. Out-of-domain (70000, -1, "hi") routed to fallback, 0 table hits: PASS.
4. Must-fail: one flipped answer is detected (verify() = 1) and the Router refuses to serve: PASS.
5. Fallback exception propagates, not replaced by a default: PASS.

Scope: this is a router and exactness gate for one bounded decision. It is not a general AI, and the test suite
does not measure intelligence. The fallback here is a stub passed in by the caller.
