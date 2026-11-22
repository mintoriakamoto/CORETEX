"""Additional tests to cover uncovered paths in interlock.py and signed_log.py."""
import os
import tempfile

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat, PublicFormat,
)

from grid import interlock as il
from grid.signed_log import DecisionLog

N_FEATURES = 4


# ------------------------------------------------------------------ fixtures

@pytest.fixture(scope="module")
def trained_small():
    rng = np.random.default_rng(42)
    x = rng.normal(size=(800, N_FEATURES))
    y = (x[:, 0] > 0).astype(np.int32)
    quant = il.Quantizer.fit(x)
    x_int = quant.transform(x)
    forest = il.train_int_forest(x_int, y, 2, n_trees=4, max_depth=4, seed=0)
    kernel = il.CompiledKernel(il.render_c(forest, N_FEATURES), N_FEATURES, 2)
    return x, y, quant, x_int, forest, kernel


# ------------------------------------------------------------------ interlock.py error paths

def test_labels_for_unknown_scheme_raises():
    with pytest.raises(ValueError, match="unknown label scheme"):
        il.labels_for(np.array([1, 7]), "quadruple")


def test_kernel_wrong_ndim_raises(trained_small):
    *_, kernel = trained_small
    with pytest.raises(ValueError):
        kernel.decide(np.zeros((3,), dtype=np.int32))  # 1-D, not 2-D


def test_kernel_wrong_feature_count_raises(trained_small):
    *_, kernel = trained_small
    with pytest.raises(ValueError):
        kernel.decide(np.zeros((5, N_FEATURES + 2), dtype=np.int32))


# ------------------------------------------------------------------ Quantizer edge cases

def test_quantizer_all_same_values():
    """All rows have the same value: lo==hi, so hi is bumped to lo+1."""
    x = np.full((5, 3), 7.0)
    quant = il.Quantizer.fit(x)
    result = quant.transform(x)
    # Expect quantized to 0 (clean value = lo = 7.0, (7-7)/(8-7)*QUANT_MAX = 0)
    assert result.shape == (5, 3)
    assert (result == 0).all()


def test_quantizer_single_row():
    x = np.array([[1.0, 2.0, 3.0]])
    quant = il.Quantizer.fit(x)
    result = quant.transform(x)
    assert result.shape == (1, 3)
    assert (result == 0).all()  # single row: lo==hi, transform gives 0


def test_quantizer_nan_input_in_range():
    quant = il.Quantizer.fit(np.array([[0.0, 10.0], [5.0, 20.0]]))
    rows = np.array([[np.nan, 15.0]])
    # NaN should not be in range
    assert quant.in_range(rows).tolist() == [False]


def test_quantizer_transform_nan_clamps_to_lo():
    quant = il.Quantizer.fit(np.array([[0.0, 10.0], [4.0, 20.0]]))
    rows = np.array([[np.nan, 15.0]])
    result = quant.transform(rows)
    # NaN in col0 becomes lo[0]=0 → transforms to 0; col1=15 is in [10,20]
    assert result.shape == (1, 2)
    assert result[0, 0] == 0


# ------------------------------------------------------------------ Gate.serve min_margin filter

def test_gate_serve_min_margin_withholds_low_confidence(trained_small):
    """With a large min_margin, low-confidence rows are withheld."""
    x, _, quant, x_int, forest, kernel = trained_small
    gate_strict = il.Gate(kernel, quant, min_margin=999, verified=True)
    verdict, served = gate_strict.serve(x)
    # With margin threshold 999, almost no rows should be served
    assert served.sum() < len(x)


def test_gate_serve_min_margin_zero_serves_all_in_range(trained_small):
    """With min_margin=0, all in-range rows are served."""
    x, _, quant, x_int, forest, kernel = trained_small
    gate = il.Gate(kernel, quant, min_margin=0, verified=True)
    verdict, served = gate.serve(x)
    # All rows that are in range should be served
    in_range = quant.in_range(x)
    assert (served == in_range).all()


# ------------------------------------------------------------------ DecisionLog export/reload roundtrip

def test_decision_log_export_and_load_verify():
    priv = Ed25519PrivateKey.generate()
    priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_bytes = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)

    log = DecisionLog(priv_bytes)
    for i in range(5):
        log.append(verdict=i % 2, margin=i * 3, served=bool(i % 2), row_index=i)

    assert log.verify_chain() is True

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as fh:
        path = fh.name

    try:
        log.export_jsonl(path)
        result = DecisionLog.load_and_verify(path, pub_bytes)
        assert result is True
    finally:
        os.unlink(path)


def test_decision_log_load_detects_tampered_entry():
    priv = Ed25519PrivateKey.generate()
    priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_bytes = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)

    log = DecisionLog(priv_bytes)
    log.append(verdict=1, margin=5, served=True, row_index=0)
    log.append(verdict=0, margin=2, served=False, row_index=1)

    import json

    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as fh:
        path = fh.name
        for entry in log._entries:
            tampered = dict(entry)
            tampered["verdict"] = 1 - tampered["verdict"]  # flip verdict
            fh.write(json.dumps(tampered) + "\n")

    try:
        result = DecisionLog.load_and_verify(path, pub_bytes)
        assert result is False
    finally:
        os.unlink(path)


# ------------------------------------------------------------------ dnp3_detector load_csv (synthetic)

def test_dnp3_load_csv_synthetic(tmp_path):
    """Exercise load_csv without the real dataset using a synthetic CSV."""
    import pandas as pd
    from grid.dnp3_detector import load_csv, _DROP_COLS

    # Build a minimal CSV with required columns
    csv_path = tmp_path / "test.csv"
    n = 20
    df = pd.DataFrame({
        "Label": ["NORMAL"] * 10 + ["REPLAY"] * 10,
        "feat_a": np.random.default_rng(0).uniform(0, 1, n),
        "feat_b": np.random.default_rng(1).uniform(0, 1, n),
        "source IP": ["1.2.3.4"] * n,
        "destination IP": ["5.6.7.8"] * n,
        "source port": [80] * n,
        "destination port": [443] * n,
        "protocol": ["TCP"] * n,
        "date": ["2023-01-01"] * n,
        "frameSrc": ["aa"] * n,
        "frameDst": ["bb"] * n,
        "firstPacketDIR": [0] * n,
        "flow ID": list(range(n)),
    })
    df.to_csv(csv_path, index=False)

    X, y, feat_names = load_csv(csv_path)
    assert X.shape[0] == n
    assert y.shape[0] == n
    assert "Label" not in feat_names
    assert set(y).issubset({0, 1})
    # First 10 rows: NORMAL → 0; last 10: attack → 1
    assert y[:10].sum() == 0
    assert y[10:].sum() == 10
