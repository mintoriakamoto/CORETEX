"""Unit tests for the grid interlock on synthetic data (no dataset download needed)."""
import numpy as np
import pytest

from grid import interlock as il

N_FEATURES = 6


@pytest.fixture(scope="module")
def trained():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(2000, N_FEATURES))
    y = ((x[:, 0] + 0.5 * x[:, 3]) > 0.2).astype(np.int32)
    quant = il.Quantizer.fit(x)
    x_int = quant.transform(x)
    forest = il.train_int_forest(x_int, y, 2, n_trees=8, max_depth=6, seed=0)
    kernel = il.CompiledKernel(il.render_c(forest, N_FEATURES), N_FEATURES, 2)
    return x, y, quant, x_int, forest, kernel


def test_labels_cover_all_scenarios():
    scenarios = np.array([1, 13, 41, 7, 15, 21, 35])
    assert il.labels_for(scenarios, "binary").tolist() == [0, 0, 0, 1, 1, 1, 1]
    assert il.labels_for(scenarios, "triple").tolist() == [1, 1, 0, 2, 2, 2, 2]


def test_quantizer_range_and_flags():
    quant = il.Quantizer.fit(np.array([[0.0, 10.0], [4.0, 20.0]]))
    assert quant.transform(np.array([[0.0, 10.0], [4.0, 20.0]])).tolist() == [
        [0, 0], [il.QUANT_MAX, il.QUANT_MAX]]
    rows = np.array([[2.0, 15.0], [5.0, 15.0], [np.nan, 15.0]])
    assert quant.in_range(rows).tolist() == [True, False, False]


def test_kernel_equals_spec(trained):
    _, _, _, x_int, forest, kernel = trained
    fuzz = np.random.default_rng(2).integers(0, il.QUANT_MAX + 1, (5000, N_FEATURES))
    assert il.count_mismatches(kernel, forest, x_int) == 0
    assert il.count_mismatches(kernel, forest, fuzz) == 0


def test_kernel_verdict_matches_argmax(trained):
    _, _, _, x_int, forest, kernel = trained
    verdict, votes = kernel.decide(x_int)
    expected, _ = il.decide_from_votes(il.spec_votes(forest, x_int))
    assert (verdict == expected).all() and (votes.sum(axis=1) == 8).all()


def test_learns_the_rule(trained):
    _, y, _, x_int, forest, _ = trained
    verdict, _ = il.decide_from_votes(il.spec_votes(forest, x_int))
    assert (verdict == y).mean() > 0.9


def test_gate_refuses_before_verification(trained):
    x, _, quant, _, _, kernel = trained
    with pytest.raises(il.VerificationError):
        il.Gate(kernel, quant, min_margin=0).serve(x[:5])


def test_must_fail_corrupt_kernel_is_refused(trained):
    x, _, quant, x_int, forest, _ = trained
    broken = forest.threshold.copy()
    broken[forest.roots[0]] = -1
    corrupt = il.IntForest(forest.feature, broken, forest.left, forest.right,
                           forest.leaf_class, forest.roots, forest.n_classes)
    gate = il.Gate(il.CompiledKernel(il.render_c(corrupt, N_FEATURES), N_FEATURES, 2),
                   quant, min_margin=0)
    assert gate.verify(forest, x_int) > 0
    with pytest.raises(il.VerificationError):
        gate.serve(x[:5])


def test_gate_escalates_out_of_range(trained):
    x, _, quant, x_int, forest, kernel = trained
    gate = il.Gate(kernel, quant, min_margin=0)
    assert gate.verify(forest, x_int) == 0
    rows = np.vstack([x[:3], x[:1] * 0 + 1e6])
    _, served = gate.serve(rows)
    assert served.tolist() == [True, True, True, False]


def test_kernel_rejects_wrong_width(trained):
    *_, kernel = trained
    with pytest.raises(ValueError):
        kernel.decide(np.zeros((3, N_FEATURES + 1), dtype=np.int16))


def test_gate_signed_log_records_served_rows(trained):
    """Gate.enable_log wires DecisionLog; every served row is hash-chained and signed."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import (
        Encoding, PrivateFormat, NoEncryption, PublicFormat,
    )
    x, _, quant, x_int, forest, kernel = trained
    gate = il.Gate(kernel, quant, min_margin=0)
    assert gate.verify(forest, x_int) == 0

    priv = Ed25519PrivateKey.generate()
    priv_bytes = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    gate.enable_log(priv_bytes)

    _, served = gate.serve(x[:10])
    n_served = int(served.sum())
    assert n_served > 0, "expected some rows to be served"

    log = gate.log
    assert log is not None
    assert len(log) == 10  # all rows appended, served or not
    assert log.verify_chain() is True, "hash chain must be intact after serving"
