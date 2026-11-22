"""Hypothesis property-based tests for the grid interlock pipeline."""
import numpy as np
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st
from hypothesis.extra.numpy import arrays, array_shapes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat,
)

from grid import interlock as il
from grid.signed_log import DecisionLog

# ------------------------------------------------------------------ shared model (module-level)

_N_FEATURES = 5
_RNG = np.random.default_rng(99)
_X_TRAIN = _RNG.normal(size=(1000, _N_FEATURES))
_Y_TRAIN = (_X_TRAIN[:, 0] > 0).astype(np.int32)
_QUANT = il.Quantizer.fit(_X_TRAIN)
_X_INT = _QUANT.transform(_X_TRAIN)
_FOREST = il.train_int_forest(_X_INT, _Y_TRAIN, 2, n_trees=6, max_depth=4, seed=7)
_KERNEL = il.CompiledKernel(il.render_c(_FOREST, _N_FEATURES), _N_FEATURES, 2)


# ------------------------------------------------------------------ property 1
# For any valid integer array, kernel verdict == spec verdict (0 mismatches invariant)

@given(
    n_rows=st.integers(min_value=1, max_value=50),
    data=st.data(),
)
@settings(max_examples=50, deadline=5000)
def test_kernel_verdict_equals_spec_for_any_int_array(n_rows, data):
    x_int = data.draw(
        arrays(
            dtype=np.int32,
            shape=(n_rows, _N_FEATURES),
            elements=st.integers(0, il.QUANT_MAX),
        )
    )
    mismatches = il.count_mismatches(_KERNEL, _FOREST, x_int)
    assert mismatches == 0, (
        f"kernel/spec mismatch on shape {x_int.shape}: {mismatches} rows differ"
    )


# ------------------------------------------------------------------ property 2
# For features outside training range, gate marks them not served

@given(
    scale=st.floats(min_value=5.0, max_value=1e4, allow_nan=False, allow_infinity=False),
    n_rows=st.integers(min_value=1, max_value=20),
)
@settings(max_examples=40, deadline=5000)
def test_out_of_range_features_not_served(scale, n_rows):
    # Build rows that are well outside the training range by scaling large
    rng = np.random.default_rng(int(scale * 100) % (2**31))
    x_oor = rng.normal(size=(n_rows, _N_FEATURES)) * scale
    # Confirm they are actually out of range
    in_range = _QUANT.in_range(x_oor)
    # With a large scale most rows will be out of range; skip if none are OOR
    assume(not in_range.all())

    gate = il.Gate(_KERNEL, _QUANT, min_margin=0, verified=True)
    _, served = gate.serve(x_oor)

    # Every out-of-range row must NOT be served
    oor_mask = ~in_range
    assert not served[oor_mask].any(), (
        "gate served a row that is outside the training distribution"
    )


# ------------------------------------------------------------------ property 3
# For any log entries, verify_chain() returns True

@given(
    entries=st.lists(
        st.tuples(
            st.integers(min_value=0, max_value=1),    # verdict
            st.integers(min_value=0, max_value=100),  # margin
            st.booleans(),                             # served
            st.integers(min_value=0, max_value=999),  # row_index
        ),
        min_size=0,
        max_size=20,
    )
)
@settings(max_examples=50, deadline=5000)
def test_log_verify_chain_always_true(entries):
    priv = Ed25519PrivateKey.generate()
    priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())

    log = DecisionLog(priv_bytes)
    for verdict, margin, served, row_index in entries:
        log.append(verdict=verdict, margin=margin, served=served, row_index=row_index)

    assert log.verify_chain() is True, (
        "verify_chain() returned False on a freshly built log — chain is broken"
    )
