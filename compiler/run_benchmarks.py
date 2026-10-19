# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler - Patent Pending

#!/usr/bin/env python3
"""Main benchmark runner for decision compiler.

Usage:
    python3 run_benchmarks.py [--output results.json] [--coin-classifier]
"""

import argparse
import logging
import json
from pathlib import Path
from datetime import datetime

from .coin_classifier_demo import run_coin_classifier_benchmark
from .benchmark import BenchmarkHarness
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main benchmark runner."""
    parser = argparse.ArgumentParser(
        description="Decision compiler benchmark suite"
    )
    parser.add_argument(
        '--output',
        type=str,
        default='benchmark_results.json',
        help='Output results file'
    )
    parser.add_argument(
        '--coin-classifier',
        action='store_true',
        help='Run coin classifier demo'
    )
    parser.add_argument(
        '--quick',
        action='store_true',
        help='Run quick benchmarks (fewer runs, smaller datasets)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Verbose output'
    )

    args = parser.parse_args()

    results = {}

    try:
        if args.coin_classifier:
            logger.info("="*70)
            logger.info("COIN CLASSIFIER DEMO (1,358 coins)")
            logger.info("="*70)
            results['coin_classifier'] = run_coin_classifier_benchmark()
        else:
            logger.info("="*70)
            logger.info("DECISION COMPILER BENCHMARKS")
            logger.info("="*70)

            # Run synthetic benchmarks
            harness = BenchmarkHarness(verbose=args.verbose)

            # Generate test data
            n_runs = 10 if args.quick else 100
            logger.info(f"Running with {n_runs} iterations per benchmark\n")

            # Benchmark 1: Synthetic scaling
            X = np.random.randn(10000, 16).astype(np.float64)
            y = np.random.randint(0, 2, 10000)

            result = harness.benchmark_compiler(X, y, n_runs=n_runs)

            # Benchmark 2: Throughput scaling
            if not args.quick:
                harness.benchmark_synthetic(
                    n_samples_list=[1000, 10000, 100000],
                    n_features=16,
                    n_runs=n_runs // 2
                )

            # Benchmark 3: Feature scaling
            if not args.quick:
                harness.benchmark_feature_scaling(
                    n_samples=50000,
                    max_n_features=128
                )

            harness.print_summary()

            # Convert results to JSON-serializable format
            results['benchmarks'] = []
            for r in harness.results:
                results['benchmarks'].append({
                    'name': r.name,
                    'n_samples': r.n_samples,
                    'n_features': r.n_features,
                    'n_boundaries': r.n_boundaries,
                    'cpu_latency_ms': float(r.cpu_latency_ms),
                    'cpu_throughput': float(r.cpu_throughput),
                    'gpu_latency_ms': float(r.gpu_latency_ms),
                    'gpu_throughput': float(r.gpu_throughput),
                    'speedup': float(r.speedup),
                    'error_rate': float(r.error_rate),
                })

            if harness.results:
                speedups = [r.speedup for r in harness.results]
                results['summary'] = {
                    'avg_speedup': float(np.mean(speedups)),
                    'max_speedup': float(np.max(speedups)),
                    'target_speedup': float(harness.TARGET_SPEEDUP),
                    'n_benchmarks': len(harness.results),
                }

    except Exception as e:
        logger.error(f"Benchmark failed: {e}", exc_info=True)
        results['error'] = str(e)

    # Add metadata
    results['metadata'] = {
        'timestamp': datetime.now().isoformat(),
        'runner': 'decision_compiler.run_benchmarks',
    }

    # Save results
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)

    logger.info(f"\nResults saved to {output_path}")

    # Print key metrics
    if 'summary' in results:
        logger.info(f"Average speedup: {results['summary']['avg_speedup']:.2f}x")
        logger.info(f"Target speedup: {results['summary']['target_speedup']:.2f}x")


if __name__ == '__main__':
    main()
