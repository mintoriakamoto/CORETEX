# Pre-registration: exact-decision router (2026-10-21)

Claim under test: a router that serves bounded 16-bit decisions from a compiled table (exact by exhaustion)
and sends everything else to a fallback model returns exactly the reference answer on every bounded input,
never answers an out-of-domain input from the table, and detects a corrupted table.

PASS requires all of:
 1. compiled answers == reference on all 65,536 states (0 mismatches);
 2. inputs outside the 16-bit domain go to the fallback, never to the table (0 table hits);
 3. a deliberately corrupted table is REJECTED at load (must-fail check fires);
 4. fallback exceptions propagate (not swallowed into a default answer).
FAIL on any. Not a claim about general intelligence; a claim about routing and exactness only.
