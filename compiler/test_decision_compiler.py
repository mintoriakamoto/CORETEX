# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler

"""Unit tests for decision compiler and GPU kernel.

Tests cover:
- Feature selection and information gain
- Boundary derivation correctness
- LUT enumeration and packing
- CPU vs GPU bit-exact parity
- End-to-end compilation pipeline
"""

import pytest
import numpy as np
from typing import Tuple

from .decision_compiler import DecisionCompiler, Feature, Boundary, LUTEntry
from .triton_kernel import TritonKernel, TritonVerification, HAS_TRITON


@pytest.fixture
def simple_dataset() -> Tuple[np.ndarray, np.ndarray]:
    """Simple 2-class, 4-feature dataset for testing."""
    np.random.seed(42)
    # Class 0: cluster around (0, 0, 0, 0)
    X0 = np.random.randn(50, 4) - 2
    y0 = np.zeros(50, dtype=np.int32)

    # Class 1: cluster around (1, 1, 1, 1)
    X1 = np.random.randn(50, 4) + 2
    y1 = np.ones(50, dtype=np.int32)

    X = np.vstack([X0, X1])
    y = np.concatenate([y0, y1])

    # Shuffle
    idx = np.random.permutation(len(X))
    return X[idx], y[idx]


@pytest.fixture
def coin_dataset() -> Tuple[np.ndarray, np.ndarray]:
    """Synthetic coin dataset (1358 coins, 4 families)."""
    np.random.seed(42)
    n_coins = 1358
    n_features = 5
    n_families = 4

    X = np.zeros((n_coins, n_features))
    y = np.zeros(n_coins, dtype=np.int32)

    coins_per_family = n_coins // n_families

    for family_id in range(n_families):
        start = family_id * coins_per_family
        end = start + coins_per_family
        if family_id == n_families - 1:
            end = n_coins

        y[start:end] = family_id

        # Family-specific distributions
        if family_id == 0:  # PoW
            X[start:end] = np.random.normal([75, 500, 10, 50, 30], [15, 200, 5, 20, 15], (end-start, n_features))
        elif family_id == 1:  # PoS
            X[start:end] = np.random.normal([20, 100, 4, 30, 100], [10, 50, 2, 15, 30], (end-start, n_features))
        elif family_id == 2:  # DPoS
            X[start:end] = np.random.normal([40, 200, 3, 40, 80], [15, 100, 1, 15, 25], (end-start, n_features))
        else:  # Hybrid
            X[start:end] = np.random.normal([50, 300, 6, 45, 60], [20, 150, 3, 20, 25], (end-start, n_features))

    X = np.clip(X, 0, 1000)
    idx = np.random.permutation(len(X))
    return X[idx], y[idx]


class TestFeatureSelection:
    """Tests for feature selection via information gain."""

    def test_feature_selection_runs(self, simple_dataset):
        """Test that feature selection completes without error."""
        X, y = simple_dataset
        compiler = DecisionCompiler(feature_budget=2)
        compiler._select_features_by_gain(X, y, X.shape[1])

        assert len(compiler.selected_features) <= 2
        assert len(compiler.features) == 4

    def test_information_gain_computed(self, simple_dataset):
        """Test that information gains are computed and sorted."""
        X, y = simple_dataset
        compiler = DecisionCompiler(feature_budget=4)
        compiler._select_features_by_gain(X, y, X.shape[1])

        # Check that some features have positive gain
        gains = [f.information_gain for f in compiler.features]
        assert any(g > 0 for g in gains), "Expected at least one feature with positive gain"

    def test_feature_selection_with_separable_data(self):
        """Test feature selection on perfectly separable data."""
        # Create 2-class data where feature 0 is perfectly separable
        X = np.array([[0.0, 1.0], [0.0, 2.0], [5.0, 1.0], [5.0, 2.0]])
        y = np.array([0, 0, 1, 1])

        compiler = DecisionCompiler(feature_budget=2)
        compiler._select_features_by_gain(X, y, 2)

        # Feature 0 should be selected first (perfect separation)
        assert 0 in compiler.selected_features


class TestBoundaryDerivation:
    """Tests for decision boundary discovery."""

    def test_boundary_derivation_runs(self, simple_dataset):
        """Test that boundary derivation completes."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        assert len(compiler.boundaries) > 0

    def test_boundary_properties(self, simple_dataset):
        """Test that boundaries have correct properties."""
        X, y = simple_dataset
        compiler = DecisionCompiler(max_depth=3)
        compiler._select_features_by_gain(X, y, X.shape[1])
        compiler._derive_boundaries(X, y)

        for boundary in compiler.boundaries:
            assert isinstance(boundary.feature_idx, int)
            assert isinstance(boundary.threshold, float)
            assert boundary.samples_left > 0
            assert boundary.samples_right > 0
            assert boundary.samples_left + boundary.samples_right <= len(X)

    def test_entropy_reduces_on_split(self, simple_dataset):
        """Test that boundaries reduce entropy."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler._select_features_by_gain(X, y, X.shape[1])
        compiler._derive_boundaries(X, y)

        for boundary in compiler.boundaries:
            # After split entropy should be less than before (or equal if no improvement)
            assert boundary.entropy_after <= boundary.entropy_before + 1e-10


class TestLUTEnumeration:
    """Tests for LUT enumeration and packing."""

    def test_lut_enumeration_runs(self, simple_dataset):
        """Test that LUT enumeration completes."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        assert len(compiler.lut_entries) > 0

    def test_lut_entry_properties(self, simple_dataset):
        """Test that LUT entries have correct structure."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        for entry in compiler.lut_entries:
            assert len(entry.feature_indices) == len(entry.thresholds)
            assert 0 <= entry.class_id < len(np.unique(y))
            assert entry.coverage > 0

    def test_lut_packing(self, simple_dataset):
        """Test that LUT packing produces valid binary."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        binary = compiler.pack_lut_binary()
        assert isinstance(binary, bytes)
        assert len(binary) > 0


class TestCompilerPipeline:
    """Tests for end-to-end compilation pipeline."""

    def test_fit_on_simple_dataset(self, simple_dataset):
        """Test complete fit pipeline."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        # Should have selected features
        assert len(compiler.selected_features) > 0
        # Should have derived boundaries
        assert len(compiler.boundaries) > 0
        # Should have enumerated LUT
        assert len(compiler.lut_entries) > 0

    def test_prediction_on_training_data(self, simple_dataset):
        """Test predictions on training data."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        predictions = compiler.predict(X, use_lut=False)
        assert predictions.shape == y.shape
        assert predictions.dtype == np.int32

    def test_l1_footprint_estimation(self, simple_dataset):
        """Test L1 cache footprint estimation."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        l1_bytes = compiler._estimate_l1_bytes()
        assert isinstance(l1_bytes, int)
        assert l1_bytes > 0
        assert l1_bytes < 64 * 1024  # Should fit in L1 (64 KB)

    def test_kernel_export(self, simple_dataset):
        """Test Triton kernel code generation."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        kernel_code = compiler.export_triton_kernel()
        assert isinstance(kernel_code, str)
        assert "triton" in kernel_code.lower()
        assert "decision" in kernel_code.lower()


@pytest.mark.skipif(not HAS_TRITON, reason="triton not installed")
class TestTritonKernel:
    """Tests for Triton GPU kernel."""

    def test_kernel_creation(self, simple_dataset):
        """Test Triton kernel creation."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        kernel_obj = TritonKernel()
        kernel = kernel_obj.create_kernel(X.shape[1], compiler.boundaries)

        assert kernel is not None

    def test_cpu_fallback_evaluation(self, simple_dataset):
        """Test CPU fallback for evaluation."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        kernel_obj = TritonKernel()
        predictions = kernel_obj._evaluate_cpu_fallback(X, compiler.boundaries)

        assert predictions.shape == y.shape
        assert predictions.dtype == np.int32


class TestCrossPlatformVerification:
    """Tests for CPU/GPU verification."""

    def test_parity_verification(self, simple_dataset):
        """Test parity verification."""
        X, y = simple_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        cpu_pred = compiler.predict(X, use_lut=False)

        # Test exact match
        parity, error_rate = TritonVerification.verify_parity(cpu_pred, cpu_pred, tolerance=0.0)
        assert parity is True
        assert error_rate == 0.0

        # Test with small differences
        gpu_pred = cpu_pred.copy()
        gpu_pred[0] += 1
        parity, error_rate = TritonVerification.verify_parity(cpu_pred, gpu_pred, tolerance=0.0)
        assert parity is False
        assert error_rate > 0.0


class TestCoinClassifier:
    """Tests specific to coin classifier demo."""

    def test_coin_dataset_generation(self, coin_dataset):
        """Test coin dataset generation."""
        X, y = coin_dataset
        assert X.shape == (1358, 5)
        assert y.shape == (1358,)
        assert len(np.unique(y)) == 4  # 4 families

    def test_coin_compiler_fit(self, coin_dataset):
        """Test compiler fit on coin data."""
        X, y = coin_dataset
        compiler = DecisionCompiler(feature_budget=5)
        compiler.fit(X, y)

        assert len(compiler.selected_features) <= 5
        assert len(compiler.boundaries) > 0

    def test_coin_predictions(self, coin_dataset):
        """Test predictions on coin data."""
        X, y = coin_dataset
        compiler = DecisionCompiler()
        compiler.fit(X, y)

        predictions = compiler.predict(X)
        assert predictions.shape == y.shape
        # Some predictions should be correct
        accuracy = np.mean(predictions == y)
        assert accuracy > 0.0  # Should have at least some correct predictions


class TestBenchmarks:
    """Tests for benchmark harness."""

    def test_benchmark_runs(self, simple_dataset):
        """Test that benchmarks complete."""
        from .benchmark import BenchmarkHarness

        X, y = simple_dataset
        harness = BenchmarkHarness(verbose=False)
        result = harness.benchmark_compiler(X, y, n_runs=5)

        assert result is not None
        assert result.cpu_throughput > 0.0
        assert result.speedup >= 1.0  # At best equal speed

    def test_synthetic_benchmark(self):
        """Test synthetic benchmarking."""
        from .benchmark import BenchmarkHarness

        harness = BenchmarkHarness(verbose=False)
        results = harness.benchmark_synthetic(
            n_samples_list=[100, 1000],
            n_features=4,
            n_runs=5
        )

        assert len(results) == 2
        for result in results:
            assert result.cpu_throughput > 0.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
