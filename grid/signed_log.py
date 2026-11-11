"""
Hash-chained Ed25519 signed decision log for the CORETEX grid interlock system.

Each entry is SHA-256 chained to the previous entry and signed with Ed25519.
No private keys are stored in this file; key generation is external.
"""

import hashlib
import json
import struct
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    PrivateFormat,
    NoEncryption,
)
from cryptography.exceptions import InvalidSignature


# Sentinel prev_hash for the first entry (genesis).
GENESIS_PREV_HASH = "0" * 64


def _canonical_bytes(prev_hash: str, timestamp: str, verdict: int, margin: int, served: bool) -> bytes:
    """Return a deterministic byte representation of the fields that make up entry_hash."""
    prev_hash_bytes = bytes.fromhex(prev_hash)          # 32 bytes
    ts_encoded     = timestamp.encode("utf-8")
    ts_len         = struct.pack(">H", len(ts_encoded)) # 2-byte big-endian length prefix
    verdict_bytes  = struct.pack(">q", verdict)         # signed 64-bit big-endian
    margin_bytes   = struct.pack(">q", margin)          # signed 64-bit big-endian
    served_byte    = b"\x01" if served else b"\x00"
    return prev_hash_bytes + ts_len + ts_encoded + verdict_bytes + margin_bytes + served_byte


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class DecisionLog:
    """
    Append-only hash-chained Ed25519 signed log of grid interlock decisions.

    Usage
    -----
    priv = Ed25519PrivateKey.generate()
    log  = DecisionLog(priv.private_bytes(Raw, Raw, NoEncryption))
    log.append(verdict=1, margin=42, served=True, row_index=0)
    assert log.verify_chain()
    log.export_jsonl("/tmp/decisions.jsonl")
    """

    def __init__(self, private_key_bytes: bytes) -> None:
        self._private_key: Ed25519PrivateKey = Ed25519PrivateKey.from_private_bytes(private_key_bytes)
        self._entries: list[dict] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def append(self, verdict: int, margin: int, served: bool, row_index: int) -> dict:
        """Create a signed log entry and append it to the chain."""
        timestamp = datetime.now(timezone.utc).isoformat()
        prev_hash = self._entries[-1]["entry_hash"] if self._entries else GENESIS_PREV_HASH

        raw      = _canonical_bytes(prev_hash, timestamp, verdict, margin, served)
        entry_hash = _sha256_hex(raw)

        sig_bytes = self._private_key.sign(bytes.fromhex(entry_hash))
        signature = sig_bytes.hex()

        entry = {
            "timestamp":  timestamp,
            "row_index":  row_index,
            "verdict":    verdict,
            "margin":     margin,
            "served":     served,
            "prev_hash":  prev_hash,
            "entry_hash": entry_hash,
            "signature":  signature,
        }
        self._entries.append(entry)
        return entry

    def verify_chain(self) -> bool:
        """
        Verify the full chain:
        - prev_hash linkage is correct
        - entry_hash matches the canonical bytes
        - Ed25519 signature is valid
        Returns True if intact, False on any violation.
        """
        pub_key = self._private_key.public_key()
        expected_prev = GENESIS_PREV_HASH

        for entry in self._entries:
            if entry["prev_hash"] != expected_prev:
                return False

            raw = _canonical_bytes(
                entry["prev_hash"],
                entry["timestamp"],
                entry["verdict"],
                entry["margin"],
                entry["served"],
            )
            if _sha256_hex(raw) != entry["entry_hash"]:
                return False

            try:
                pub_key.verify(bytes.fromhex(entry["signature"]), bytes.fromhex(entry["entry_hash"]))
            except InvalidSignature:
                return False

            expected_prev = entry["entry_hash"]

        return True

    def export_jsonl(self, path: str) -> None:
        """Write all entries as JSONL (one JSON object per line)."""
        with open(path, "w") as fh:
            for entry in self._entries:
                fh.write(json.dumps(entry) + "\n")

    @staticmethod
    def load_and_verify(path: str, public_key_bytes: bytes) -> bool:
        """
        Load a JSONL file and verify chain integrity + signatures against
        the supplied Ed25519 public key (raw 32-byte format).
        Returns True if every entry is intact.
        """
        pub_key = Ed25519PublicKey.from_public_bytes(public_key_bytes)
        entries = []
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))

        expected_prev = GENESIS_PREV_HASH
        for entry in entries:
            if entry["prev_hash"] != expected_prev:
                return False

            raw = _canonical_bytes(
                entry["prev_hash"],
                entry["timestamp"],
                entry["verdict"],
                entry["margin"],
                entry["served"],
            )
            if _sha256_hex(raw) != entry["entry_hash"]:
                return False

            try:
                pub_key.verify(bytes.fromhex(entry["signature"]), bytes.fromhex(entry["entry_hash"]))
            except InvalidSignature:
                return False

            expected_prev = entry["entry_hash"]

        return True

    # ------------------------------------------------------------------
    # Convenience
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries)
