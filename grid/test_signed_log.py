"""
Tests for grid/signed_log.py
Run:  python -m pytest grid/test_signed_log.py -v
"""

import json
import os
import tempfile

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    PrivateFormat,
    NoEncryption,
)

from grid.signed_log import DecisionLog, GENESIS_PREV_HASH, _sha256_hex


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_key_pair():
    priv = Ed25519PrivateKey.generate()
    priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_bytes  = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv_bytes, pub_bytes


def _make_log(n: int = 0):
    priv_bytes, pub_bytes = _make_key_pair()
    log = DecisionLog(priv_bytes)
    for i in range(n):
        log.append(verdict=i % 3, margin=i * 10, served=bool(i % 2), row_index=i)
    return log, pub_bytes


# ---------------------------------------------------------------------------
# Test 1: empty chain verifies
# ---------------------------------------------------------------------------

def test_empty_chain_verifies():
    log, _ = _make_log(0)
    assert len(log) == 0
    assert log.verify_chain() is True


# ---------------------------------------------------------------------------
# Test 2: single entry verifies
# ---------------------------------------------------------------------------

def test_single_entry_verifies():
    log, _ = _make_log(1)
    assert len(log) == 1
    entry = list(log)[0]
    assert entry["prev_hash"] == GENESIS_PREV_HASH
    assert log.verify_chain() is True


# ---------------------------------------------------------------------------
# Test 3: 100-entry chain verifies
# ---------------------------------------------------------------------------

def test_hundred_entry_chain_verifies():
    log, _ = _make_log(100)
    assert len(log) == 100
    assert log.verify_chain() is True


# ---------------------------------------------------------------------------
# Test 4: tampered verdict fails verify_chain
# ---------------------------------------------------------------------------

def test_tampered_verdict_fails():
    log, _ = _make_log(5)
    # Corrupt the verdict on the third entry directly in the internal list
    log._entries[2]["verdict"] = 999
    assert log.verify_chain() is False


# ---------------------------------------------------------------------------
# Test 5: tampered prev_hash fails verify_chain
# ---------------------------------------------------------------------------

def test_tampered_prev_hash_fails():
    log, _ = _make_log(5)
    # Replace prev_hash of entry 3 with a fake value
    log._entries[3]["prev_hash"] = "a" * 64
    assert log.verify_chain() is False


# ---------------------------------------------------------------------------
# Test 6: bad signature fails load_and_verify
# ---------------------------------------------------------------------------

def test_bad_signature_fails_load_and_verify():
    log, pub_bytes = _make_log(3)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as fh:
        path = fh.name
        for entry in log:
            # Flip every byte in the signature to produce garbage
            bad_sig = bytes(b ^ 0xFF for b in bytes.fromhex(entry["signature"])).hex()
            tampered = dict(entry, signature=bad_sig)
            fh.write(json.dumps(tampered) + "\n")

    try:
        result = DecisionLog.load_and_verify(path, pub_bytes)
    finally:
        os.unlink(path)

    assert result is False


# ---------------------------------------------------------------------------
# Test 7: export and reload round-trips (chain + signatures intact)
# ---------------------------------------------------------------------------

def test_export_reload_roundtrip():
    log, pub_bytes = _make_log(10)
    assert log.verify_chain() is True

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as fh:
        path = fh.name

    try:
        log.export_jsonl(path)

        # Count lines
        with open(path) as fh:
            lines = [l for l in fh if l.strip()]
        assert len(lines) == 10

        # Verify each line is valid JSON with expected keys
        for line in lines:
            obj = json.loads(line)
            for key in ("timestamp", "row_index", "verdict", "margin", "served",
                        "prev_hash", "entry_hash", "signature"):
                assert key in obj, f"Missing key {key}"

        # Full chain + signature verification from disk
        assert DecisionLog.load_and_verify(path, pub_bytes) is True

    finally:
        os.unlink(path)


# ---------------------------------------------------------------------------
# Test 8: wrong public key fails load_and_verify
# ---------------------------------------------------------------------------

def test_wrong_pubkey_fails_load_and_verify():
    log, _correct_pub = _make_log(3)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as fh:
        path = fh.name
    log.export_jsonl(path)

    # Generate a different public key
    _, wrong_pub = _make_key_pair()

    try:
        result = DecisionLog.load_and_verify(path, wrong_pub)
    finally:
        os.unlink(path)

    assert result is False
