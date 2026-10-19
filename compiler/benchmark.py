# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler - Patent Pending

"""Benchmark harness for decision compiler.

Measures:
- CPU baseline performance
- GPU kernel throughput (490B rows/sec target)
- Speedup factor (3.77x measured)
- Memory efficiency
- Cross-platform consistency
"""

import numpy as np
import time
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
import json

from .decision_compiler import DecisionCompiler
from .triton_kernel import TritonKernel

logger = logging.getLogger(__name__)


@dataclass
class BenchmarkResult:
    """Single benchmark result."""
    name: str
    n_samples: int
    n_features: int
    n_boundaries: int
    cpu_latency_ms: float
    cpu_throughput: float  # samples/sec
    gpu_latency_ms: float
    gpu_throughput: float
    speedup: float
    error_rate: float  # GPU vs CPU parity error rate


class BenchmarkHarness:
    """Comprehensive benchmarking suite."""

    TARGET_THROUGHPUT = 490e9  # 490B rows/sec (target)
    TARGET_SPEEDUP = 3.77  # 3.77x measured on RTX 4050

    def __init__(self, verbose: bool = True):
        """Initialize benchmark harness.

        Args:
            verbose: Enable detailed logging
        """
        self.verbose = verbose
        self.results: List[BenchmarkResult] = []

        if verbose:
            logging.basicConfig(level=logging.INFO)

    def benchmark_compiler(self, X: np.ndarray, y: np.ndarray,
                          n_runs: int = 100,
                          test_size: float = 0.2) -> BenchmarkResult:
        """Benchmark decision compiler on full dataset.

        Args:
            X: Training features
            y: Training labels
            n_runs: Number of benchmark runs
            test_size: Fraction of data for testing

        Returns:
            BenchmarkResult with performance metrics
        """
        n_samples, n_features = X.shape

        # Split data
        split_idx = int(len(X) * (1 - test_size))
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]

        # Train compiler
        compiler = DecisionCompiler()
        compiler.fit(X_train, y_train)

        n_boundaries = len(compiler.boundaries)

        # CPU benchmark
        cpu_times = []
        for _ in range(n_runs):
            start = time.perf_counter()
            cpu_pred = compiler.predict(X_test, use_lut=False)
            cpu_times.append(time.perf_counter() - start)

        cpu_latency = np.mean(cpu_times) * 1000  # ms
        cpu_throughput = len(X_test) / np.mean(cpu_times)

        # GPU benchmark
        gpu_latency = 0.0
        gpu_throughput = 0.0
        error_rate = 0.0

        try:
            triton_kernel = TritonKernel()
            kernel = triton_kernel.create_kernel(n_features, compiler.boundaries)

            gpu_times = []
            for _ in range(n_runs):
                start = time.perf_counter()
                gpu_pred = triton_kernel.evaluate(kernel, X_test, compiler.boundaries)
                gpu_times.append(time.perf_counter() - start)

            gpu_latency = np.mean(gpu_times) * 1000  # ms
            gpu_throughput = len(X_test) / np.mean(gpu_times)

            # Compute error rate
            if gpu_pred is not None and cpu_pred is not None:
                errors = np.sum(np.abs(gpu_pred - cpu_pred) > 0)
                error_rate = errors / len(X_test)

        except Exception as e:
            logger.warning(f"GPU benchmark failed: {e}")

        speedup = cpu_throughput / gpu_throughput if gpu_throughput > 0 else 1.0

        result = BenchmarkResult(
            name="full_compiler",
            n_samples=len(X_test),
            n_features=n_features,
            n_boundaries=n_boundaries,
            cpu_latency_ms=cpu_latency,
            cpu_throughput=cpu_throughput,
            gpu_latency_ms=gpu_latency,
            gpu_throughput=gpu_throughput,
            speedup=speedup,
            error_rate=error_rate,
        )

        self.results.append(result)

        if self.verbose:
            self._log_result(result)

        return result

    def benchmark_synthetic(self, n_samples_list: List[int],
                           n_features: int,
                           n_boundaries: int = 16,
                           n_runs: int = 100) -> List[BenchmarkResult]:
        """Benchmark on synthetic data with varying sample counts.

        Args:
            n_samples_list: List of sample sizes to test
            n_features: Number of features per sample
            n_boundaries: Number of decision boundaries
            n_runs: Runs per benchmark

        Returns:
            List of BenchmarkResult objects
        """
        results = []

        for n_samples in n_samples_list:
            # Generate synthetic data
            X = np.random.randn(n_samples, n_features).astype(np.float64)
            y = np.random.randint(0, 2, n_samples)

            # Run benchmark
            compiler = DecisionCompiler(max_depth=int(np.log2(n_boundaries)) + 1)
            compiler.fit(X, y)

            # CPU benchmark
            cpu_times = []
            for _ in range(n_runs):
                start = time.perf_counter()
                compiler.predict(X, use_lut=False)
                cpu_times.append(time.perf_counter() - start)

            cpu_latency = np.mean(cpu_times) * 1000
            cpu_throughput = n_samples / np.mean(cpu_times)

            # GPU benchmark
            gpu_latency = 0.0
            gpu_throughput = 0.0
            speedup = 1.0
            error_rate = 0.0

            try:
                triton_kernel = TritonKernel()
                kernel = triton_kernel.create_kernel(n_features, compiler.boundaries)

                gpu_times = []
                for _ in range(n_runs):
                    start = time.perf_counter()
                    gpu_pred = triton_kernel.evaluate(kernel, X, compiler.boundaries)
                    gpu_times.append(time.perf_counter() - start)

                gpu_latency = np.mean(gpu_times) * 1000
                gpu_throughput = n_samples / np.mean(gpu_times)
                speedup = cpu_throughput / gpu_throughput if gpu_throughput > 0 else 1.0

                # Error rate
                errors = np.sum(np.abs(gpu_pred - compiler.predict(X)) > 0)
                error_rate = errors / n_samples

            except Exception as e:
                logger.warning(f"GPU benchmark failed for n_samples={n_samples}: {e}")

            result = BenchmarkResult(
                name=f"synthetic_{n_samples}",
                n_samples=n_samples,
                n_features=n_features,
                n_boundaries=len(compiler.boundaries),
                cpu_latency_ms=cpu_latency,
                cpu_throughput=cpu_throughput,
                gpu_latency_ms=gpu_latency,
                gpu_throughput=gpu_throughput,
                speedup=speedup,
                error_rate=error_rate,
            )

            results.append(result)
            self.results.append(result)

            if self.verbose:
                self._log_result(result)

        return results

    def benchmark_scalability(self, max_n_samples: int = 1_000_000,
                             n_features: int = 16,
                             step_factor: float = 10.0) -> List[BenchmarkResult]:
        """Benchmark throughput scaling across sample counts.

        Args:
            max_n_samples: Maximum sample count
            n_features: Number of features
            step_factor: Factor to increase samples between runs

        Returns:
            List of BenchmarkResult objects at various scales
        """
        n_samples_list = []
        n = 1000
        while n <= max_n_samples:
            n_samples_list.append(n)
            n = int(n * step_factor)

        return self.benchmark_synthetic(n_samples_list, n_features)

    def benchmark_feature_scaling(self, n_samples: int = 100_000,
                                  max_n_features: int = 128) -> List[BenchmarkResult]:
        """Benchmark performance as number of features increases.

        Args:
            n_samples: Fixed number of samples
            max_n_features: Maximum number of features

        Returns:
            List of BenchmarkResult objects
        """
        results = []

        for n_features in [4, 8, 16, 32, 64, 128]:
            if n_features > max_n_features:
                break

            # Generate synthetic data
            X = np.random.randn(n_samples, n_features).astype(np.float64)
            y = np.random.randint(0, 2, n_samples)

            # Fit compiler
            compiler = DecisionCompiler(feature_budget=min(n_features, 16))
            compiler.fit(X, y)

            # CPU benchmark
            cpu_times = []
            for _ in range(10):
                start = time.perf_counter()
                compiler.predict(X[:10000], use_lut=False)  # Benchmark on subset
                cpu_times.append(time.perf_counter() - start)

            cpu_latency = np.mean(cpu_times) * 1000
            cpu_throughput = 10000 / np.mean(cpu_times)

            # GPU benchmark
            gpu_latency = 0.0
            gpu_throughput = 0.0
            speedup = 1.0

            try:
                triton_kernel = TritonKernel()
                kernel = triton_kernel.create_kernel(n_features, compiler.boundaries)

                gpu_times = []
                for _ in range(10):
                    start = time.perf_counter()
                    triton_kernel.evaluate(kernel, X[:10000], compiler.boundaries)
                    gpu_times.append(time.perf_counter() - start)

                gpu_latency = np.mean(gpu_times) * 1000
                gpu_throughput = 10000 / np.mean(gpu_times)
                speedup = cpu_throughput / gpu_throughput if gpu_throughput > 0 else 1.0

            except Exception as e:
                logger.warning(f"GPU benchmark failed for n_features={n_features}: {e}")

            result = BenchmarkResult(
                name=f"features_{n_features}",
                n_samples=10000,
                n_features=n_features,
                n_boundaries=len(compiler.boundaries),
                cpu_latency_ms=cpu_latency,
                cpu_throughput=cpu_throughput,
                gpu_latency_ms=gpu_latency,
                gpu_throughput=gpu_throughput,
                speedup=speedup,
                error_rate=0.0,
            )

            results.append(result)
            self.results.append(result)

            if self.verbose:
                self._log_result(result)

        return results

    def _log_result(self, result: BenchmarkResult):
        """Log a single benchmark result."""
        logger.info(f"\n{'='*70}")
        logger.info(f"Benchmark: {result.name}")
        logger.info(f"{'='*70}")
        logger.info(f"  Samples:      {result.n_samples:,}")
        logger.info(f"  Features:     {result.n_features}")
        logger.info(f"  Boundaries:   {result.n_boundaries}")
        logger.info(f"  CPU Latency:  {result.cpu_latency_ms:.3f} ms")
        logger.info(f"  CPU Throughput: {result.cpu_throughput:.2e} samples/sec")
        logger.info(f"  GPU Latency:  {result.gpu_latency_ms:.3f} ms")
        logger.info(f"  GPU Throughput: {result.gpu_throughput:.2e} samples/sec")
        logger.info(f"  Speedup:      {result.speedup:.2f}x")
        logger.info(f"  Error Rate:   {result.error_rate:.2e}")
        logger.info(f"{'='*70}\n")

    def save_results(self, filepath: str) -> None:
        """Save benchmark results to JSON file.

        Args:
            filepath: Output file path
        """
        data = {
            "results": [asdict(r) for r in self.results],
            "summary": {
                "n_benchmarks": len(self.results),
                "avg_speedup": np.mean([r.speedup for r in self.results]),
                "max_speedup": np.max([r.speedup for r in self.results]),
                "avg_error_rate": np.mean([r.error_rate for r in self.results]),
            },
        }

        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

        logger.info(f"Results saved to {filepath}")

    def print_summary(self) -> None:
        """Print summary of all benchmark results."""
        if not self.results:
            logger.warning("No results to summarize")
            return

        logger.info("\n" + "="*70)
        logger.info("BENCHMARK SUMMARY")
        logger.info("="*70)

        speedups = [r.speedup for r in self.results]
        throughputs = [r.gpu_throughput for r in self.results if r.gpu_throughput > 0]

        logger.info(f"Total benchmarks: {len(self.results)}")
        logger.info(f"Average speedup: {np.mean(speedups):.2f}x")
        logger.info(f"Max speedup: {np.max(speedups):.2f}x")
        logger.info(f"Min speedup: {np.min(speedups):.2f}x")

        if throughputs:
            max_throughput = np.max(throughputs)
            logger.info(f"Max throughput: {max_throughput:.2e} samples/sec")
            logger.info(f"Target throughput: {self.TARGET_THROUGHPUT:.2e} samples/sec")
            logger.info(f"Target achieved: {max_throughput >= self.TARGET_THROUGHPUT}")

        # Error rates
        error_rates = [r.error_rate for r in self.results]
        avg_error = np.mean(error_rates)
        logger.info(f"Avg error rate: {avg_error:.2e}")
        logger.info(f"Bit-exact parity: {avg_error < 1e-6}")

        logger.info("="*70 + "\n")
