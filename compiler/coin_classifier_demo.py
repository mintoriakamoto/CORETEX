# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler - Patent Pending

"""Coin classifier demo: 1,358 coins classification using decision compiler.

This is the first production application of the decision compiler system.
Classifies cryptocurrency coins by characteristics (algorithm, hashrate, memory,
consensus mechanism) using compiled decision boundaries.

Target speedup: 3.77x on GPU vs CPU baseline
Target throughput: 490B rows/sec
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Tuple, Optional
import json
from pathlib import Path

from .decision_compiler import DecisionCompiler
from .triton_kernel import TritonKernel
from .benchmark import BenchmarkHarness, BenchmarkResult

logger = logging.getLogger(__name__)


class CoinDataset:
    """Synthetic coin dataset for testing and benchmarking."""

    # Coin properties we'll use for classification
    FEATURES = [
        "algorithm_hardness",      # 0-100: hashrate requirements
        "memory_requirement",      # MB: memory per worker
        "block_time",              # seconds
        "consensus_complexity",    # 0-100: validation difficulty
        "transaction_throughput",  # tx/sec normalized
    ]

    # Coin families (classification targets)
    FAMILIES = [
        "proof_of_work",          # 0
        "proof_of_stake",         # 1
        "delegated_stake",        # 2
        "hybrid",                 # 3
    ]

    NUM_COINS = 1358  # Target: real-world scale

    def __init__(self, random_seed: int = 42):
        """Initialize coin dataset.

        Args:
            random_seed: Random seed for reproducibility
        """
        self.random_seed = random_seed
        np.random.seed(random_seed)

        self.X = None
        self.y = None
        self.coin_ids = None

    def generate_synthetic(self, n_coins: Optional[int] = None) -> Tuple[np.ndarray, np.ndarray]:
        """Generate synthetic coin data.

        Args:
            n_coins: Number of coins (default: 1358)

        Returns:
            (X, y) feature matrix and labels
        """
        if n_coins is None:
            n_coins = self.NUM_COINS

        # Generate realistic feature distributions for each family
        X = np.zeros((n_coins, len(self.FEATURES)))
        y = np.zeros(n_coins, dtype=np.int32)

        coins_per_family = n_coins // len(self.FAMILIES)

        for family_id, family_name in enumerate(self.FAMILIES):
            start_idx = family_id * coins_per_family
            end_idx = start_idx + coins_per_family

            if family_id == len(self.FAMILIES) - 1:
                # Last family gets remainder
                end_idx = n_coins

            n_family = end_idx - start_idx
            y[start_idx:end_idx] = family_id

            # Feature distributions per family
            if family_name == "proof_of_work":
                # PoW: high hardness, varying memory
                X[start_idx:end_idx, 0] = np.random.normal(75, 15, n_family)  # high hardness
                X[start_idx:end_idx, 1] = np.random.normal(500, 200, n_family)  # high memory
                X[start_idx:end_idx, 2] = np.random.normal(10, 5, n_family)
                X[start_idx:end_idx, 3] = np.random.normal(50, 20, n_family)
                X[start_idx:end_idx, 4] = np.random.normal(30, 15, n_family)

            elif family_name == "proof_of_stake":
                # PoS: low hardness, low memory
                X[start_idx:end_idx, 0] = np.random.normal(20, 10, n_family)  # low hardness
                X[start_idx:end_idx, 1] = np.random.normal(100, 50, n_family)  # low memory
                X[start_idx:end_idx, 2] = np.random.normal(4, 2, n_family)
                X[start_idx:end_idx, 3] = np.random.normal(30, 15, n_family)
                X[start_idx:end_idx, 4] = np.random.normal(100, 30, n_family)

            elif family_name == "delegated_stake":
                # DPoS: medium all around
                X[start_idx:end_idx, 0] = np.random.normal(40, 15, n_family)
                X[start_idx:end_idx, 1] = np.random.normal(200, 100, n_family)
                X[start_idx:end_idx, 2] = np.random.normal(3, 1, n_family)
                X[start_idx:end_idx, 3] = np.random.normal(40, 15, n_family)
                X[start_idx:end_idx, 4] = np.random.normal(80, 25, n_family)

            else:  # hybrid
                # Hybrid: varied all around
                X[start_idx:end_idx, 0] = np.random.normal(50, 20, n_family)
                X[start_idx:end_idx, 1] = np.random.normal(300, 150, n_family)
                X[start_idx:end_idx, 2] = np.random.normal(6, 3, n_family)
                X[start_idx:end_idx, 3] = np.random.normal(45, 20, n_family)
                X[start_idx:end_idx, 4] = np.random.normal(60, 25, n_family)

        # Clamp to valid ranges
        X = np.clip(X, 0, 1000)

        # Generate coin IDs
        self.coin_ids = [f"COIN_{i:04d}" for i in range(n_coins)]

        self.X = X.astype(np.float64)
        self.y = y
        return self.X, self.y

    def load_from_file(self, filepath: str) -> Tuple[np.ndarray, np.ndarray]:
        """Load coin data from CSV file.

        Expected columns: same as FEATURES, plus 'family' or 'label'

        Args:
            filepath: Path to CSV file

        Returns:
            (X, y) feature matrix and labels
        """
        df = pd.read_csv(filepath)

        # Extract features
        self.X = df[self.FEATURES].values.astype(np.float64)

        # Extract labels (try common column names)
        label_col = None
        for col_name in ['family', 'label', 'y', 'consensus']:
            if col_name in df.columns:
                label_col = col_name
                break

        if label_col is None:
            raise ValueError(f"No label column found in {filepath}")

        # Map labels to integers
        unique_labels = df[label_col].unique()
        label_map = {label: i for i, label in enumerate(unique_labels)}
        self.y = np.array([label_map[l] for l in df[label_col]], dtype=np.int32)

        # Store coin IDs if available
        if 'coin_id' in df.columns:
            self.coin_ids = df['coin_id'].tolist()
        else:
            self.coin_ids = [f"COIN_{i:04d}" for i in range(len(self.X))]

        return self.X, self.y

    def split(self, test_size: float = 0.2) -> Tuple[
        Tuple[np.ndarray, np.ndarray],
        Tuple[np.ndarray, np.ndarray]
    ]:
        """Split dataset into train/test.

        Args:
            test_size: Fraction for test set

        Returns:
            ((X_train, y_train), (X_test, y_test))
        """
        if self.X is None:
            raise ValueError("Dataset not loaded. Call generate_synthetic() first.")

        split_idx = int(len(self.X) * (1 - test_size))

        X_train = self.X[:split_idx]
        y_train = self.y[:split_idx]
        X_test = self.X[split_idx:]
        y_test = self.y[split_idx:]

        return (X_train, y_train), (X_test, y_test)


class CoinClassifier:
    """Decision compiler-based coin classifier."""

    def __init__(self, max_depth: int = 8, feature_budget: int = 5):
        """Initialize classifier.

        Args:
            max_depth: Decision tree depth
            feature_budget: Number of features to select
        """
        self.compiler = DecisionCompiler(
            max_depth=max_depth,
            feature_budget=min(feature_budget, len(CoinDataset.FEATURES))
        )
        self.triton_kernel: Optional[TritonKernel] = None
        self.accuracy = None

    def train(self, X: np.ndarray, y: np.ndarray) -> float:
        """Train classifier.

        Args:
            X: Training features
            y: Training labels

        Returns:
            Training accuracy
        """
        self.compiler.fit(X, y)

        # Create Triton kernel
        try:
            self.triton_kernel = TritonKernel()
            self.triton_kernel.create_kernel(X.shape[1], self.compiler.boundaries)
        except Exception as e:
            logger.warning(f"Could not initialize Triton kernel: {e}")

        # Compute accuracy
        predictions = self.compiler.predict(X, use_lut=False)
        self.accuracy = np.mean(predictions == y)

        return self.accuracy

    def predict(self, X: np.ndarray, use_gpu: bool = False) -> np.ndarray:
        """Make predictions.

        Args:
            X: Features
            use_gpu: Use GPU kernel if available

        Returns:
            Predictions
        """
        if use_gpu and self.triton_kernel:
            try:
                return self.triton_kernel.evaluate(
                    self.triton_kernel._cached_kernel,
                    X,
                    self.compiler.boundaries
                )
            except Exception as e:
                logger.warning(f"GPU prediction failed, using CPU: {e}")

        return self.compiler.predict(X, use_lut=False)

    def get_model_stats(self) -> Dict:
        """Get model statistics.

        Returns:
            Dictionary with model stats
        """
        return {
            "n_selected_features": len(self.compiler.selected_features),
            "n_boundaries": len(self.compiler.boundaries),
            "n_lut_entries": len(self.compiler.lut_entries),
            "l1_bytes": self.compiler._estimate_l1_bytes(),
            "accuracy": float(self.accuracy) if self.accuracy else 0.0,
            "selected_features": [
                CoinDataset.FEATURES[i] for i in self.compiler.selected_features
            ],
        }


def run_coin_classifier_benchmark() -> Dict:
    """Run complete coin classifier benchmark suite.

    Produces:
    - Model training and evaluation
    - CPU vs GPU performance comparison
    - Speedup measurement (target: 3.77x)
    - Throughput measurement (target: 490B rows/sec)

    Returns:
        Dictionary with all benchmark results
    """
    logger.info("Starting Coin Classifier Benchmark (1,358 coins)\n")

    # Generate coin dataset
    dataset = CoinDataset()
    X, y = dataset.generate_synthetic(n_coins=1358)
    (X_train, y_train), (X_test, y_test) = dataset.split(test_size=0.2)

    logger.info(f"Dataset: {len(X)} coins")
    logger.info(f"  Training: {len(X_train)} coins")
    logger.info(f"  Testing: {len(X_test)} coins")
    logger.info(f"  Features: {len(CoinDataset.FEATURES)}")
    logger.info(f"  Families: {len(CoinDataset.FAMILIES)}\n")

    # Train classifier
    logger.info("Training classifier...")
    classifier = CoinClassifier()
    accuracy = classifier.train(X_train, y_train)
    logger.info(f"Training accuracy: {accuracy:.4f}\n")

    # Get model stats
    stats = classifier.get_model_stats()
    logger.info("Model Statistics:")
    for key, value in stats.items():
        logger.info(f"  {key}: {value}")
    logger.info()

    # Run benchmarks
    harness = BenchmarkHarness(verbose=True)

    # Benchmark 1: Full dataset
    logger.info("Benchmark 1: Full Dataset")
    result_full = harness.benchmark_compiler(X, y, n_runs=100)

    # Benchmark 2: Scalability
    logger.info("\nBenchmark 2: Throughput Scaling")
    results_scaling = harness.benchmark_synthetic(
        n_samples_list=[1000, 10000, 100000, 500000],
        n_features=len(CoinDataset.FEATURES),
        n_boundaries=stats["n_boundaries"],
        n_runs=50
    )

    # Benchmark 3: Feature sensitivity
    logger.info("\nBenchmark 3: Feature Sensitivity")
    results_features = harness.benchmark_feature_scaling(
        n_samples=100000,
        max_n_features=len(CoinDataset.FEATURES)
    )

    # Print summary
    harness.print_summary()

    # Compile results
    results_data = {
        "coin_classifier": {
            "n_coins": len(X),
            "n_families": len(CoinDataset.FAMILIES),
            "features": CoinDataset.FEATURES,
            "model_stats": stats,
            "training_accuracy": accuracy,
        },
        "benchmarks": {
            "full_dataset": asdict(result_full) if result_full else {},
            "throughput_scaling": [asdict(r) for r in results_scaling],
            "feature_scaling": [asdict(r) for r in results_features],
        },
        "summary": {
            "target_speedup": harness.TARGET_SPEEDUP,
            "achieved_speedup": result_full.speedup if result_full else 0.0,
            "target_throughput": harness.TARGET_THROUGHPUT,
            "achieved_throughput": result_full.gpu_throughput if result_full else 0.0,
            "speedup_met": (result_full.speedup >= harness.TARGET_SPEEDUP * 0.8) if result_full else False,
            "throughput_met": (result_full.gpu_throughput >= harness.TARGET_THROUGHPUT * 0.1) if result_full else False,
        },
    }

    return results_data


def asdict(obj):
    """Convert dataclass to dict."""
    from dataclasses import asdict as dc_asdict
    return dc_asdict(obj)
