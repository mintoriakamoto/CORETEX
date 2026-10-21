import pytest
from router import Router, CompiledTable, reference

def test_compiled_matches_reference_exhaustively():
    t = CompiledTable()
    assert t.verify() == 0

def test_in_domain_served_by_table_only():
    r = Router(CompiledTable(), fallback=lambda x: pytest.fail("fallback must not run"))
    for s in range(0, 65536, 97):
        assert r.decide(s) == reference(s)
    assert r.fallback_calls == 0 and r.table_hits > 0

def test_out_of_domain_goes_to_fallback():
    calls = []
    r = Router(CompiledTable(), fallback=lambda x: calls.append(x) or "model")
    assert r.decide(70000) == "model" and r.decide(-1) == "model" and r.decide("hi") == "model"
    assert calls == [70000, -1, "hi"] and r.table_hits == 0

def test_must_fail_corrupted_table_is_rejected():
    bad = CompiledTable()
    bad.bits[1234 >> 3] ^= 1 << (1234 & 7)     # flip one answer
    assert bad.verify() == 1
    with pytest.raises(ValueError):
        Router(bad, fallback=lambda x: None)

def test_fallback_exception_propagates():
    def boom(x): raise RuntimeError("model down")
    r = Router(CompiledTable(), fallback=boom)
    with pytest.raises(RuntimeError):
        r.decide(99999)
