#!/usr/bin/env python3
"""
Kernel Library Convergence: Test Zipfian hypothesis.

Theory: Mia's kernel library K(t) follows Zipf's law:
  1st kernel: 40% of decisions
  2nd kernel: 20% of decisions
  3rd-10th: 30% total
  11th+: 10% (rare cases)

Hypothesis: K(t) converges to K* = O(log N) where N = training set size.

Evidence tier: R (reproducible if kernel system tracks extraction)
"""

import json
from pathlib import Path
from collections import defaultdict
import numpy as np


def analyze_kernel_extraction_pattern():
    """
    Analyze pattern of kernel extraction from mia.

    Mock data: simulate 100,000 decisions with Zipfian extraction pattern.
    Real data: would come from KernelLearner audit log.
    """

    print("=" * 60)
    print("KERNEL LIBRARY CONVERGENCE TEST")
    print("=" * 60)

    # Generate Zipfian distribution of kernel usage
    # k-th most popular kernel is used in 1/k proportion of remaining decisions

    np.random.seed(42)
    n_decisions = 100000
    n_kernels_target = 200  # expected final library size

    # Zipfian parameter
    zipf_param = 1.5  # typical value for natural phenomena

    # Sample which kernel is used for each decision
    kernel_ranks = np.random.zipf(zipf_param, n_decisions)
    kernel_ranks = np.minimum(kernel_ranks, n_kernels_target)  # cap at target

    # Track extraction: kernel is "new" if first time seen
    kernel_usage = defaultdict(int)
    kernel_first_seen = {}
    extraction_timeline = []
    cumulative_kernels = []

    for decision_i, rank in enumerate(kernel_ranks):
        kernel_id = f"kernel_{rank:06d}"
        kernel_usage[rank] += 1

        if rank not in kernel_first_seen:
            kernel_first_seen[rank] = decision_i
            extraction_timeline.append({
                'decision': decision_i,
                'kernel_id': kernel_id,
                'rank': rank,
                'cumulative_kernels': len(kernel_first_seen),
            })

        # Log cumulative kernels every 10k decisions
        if (decision_i + 1) % 10000 == 0:
            cumulative_kernels.append({
                'decision': decision_i + 1,
                'n_kernels': len(kernel_first_seen),
            })

    # Analysis
    print(f"\nSimulated {n_decisions} decisions with Zipfian extraction pattern")
    print(f"Final library size: {len(kernel_first_seen)} kernels")
    print(f"Expected O(log N) = O(log {n_decisions}) = {np.log(n_decisions):.1f}")

    # Rank distribution
    top_10_kernels = sorted(kernel_usage.items(), key=lambda x: x[1], reverse=True)[:10]
    print(f"\nTop 10 kernels by usage:")
    total_decisions = sum(kernel_usage.values())
    cumulative_pct = 0
    for rank, count in top_10_kernels:
        pct = 100 * count / total_decisions
        cumulative_pct += pct
        print(f"  Kernel #{rank}: {count:6d} decisions ({pct:5.2f}%, cumulative: {cumulative_pct:5.2f}%)")

    # Test Zipfian fit
    print(f"\nZipfian fit test:")
    print(f"  1st kernel: {kernel_usage[1] / total_decisions * 100:.2f}% (expected ~60% for param 1.5)")
    print(f"  Top 10 kernels: {cumulative_pct:.2f}% (expected ~90% if Zipfian)")

    # Convergence: how many decisions to reach stable library size?
    stability_reached = None
    last_n = 0
    stable_count = 0

    for entry in cumulative_kernels:
        n = entry['n_kernels']
        if abs(n - last_n) <= 1:  # minimal growth
            stable_count += 1
            if stable_count >= 3 and stability_reached is None:  # 3 checks with <1 new kernel
                stability_reached = entry['decision']
        else:
            stable_count = 0
        last_n = n

    if stability_reached:
        print(f"\nLibrary stabilized at decision #{stability_reached}")
        print(f"Convergence time: {stability_reached / n_decisions * 100:.1f}% of data")
    else:
        print(f"\nLibrary still growing after {n_decisions} decisions")

    # Save results
    output = {
        'test_type': 'convergence_analysis',
        'evidence_tier': 'H',  # Hypothesis (simulated)
        'simulation': {
            'n_decisions': n_decisions,
            'zipf_parameter': zipf_param,
            'final_library_size': len(kernel_first_seen),
            'expected_log_n': float(np.log(n_decisions)),
            'actual_vs_expected_ratio': len(kernel_first_seen) / np.log(n_decisions),
        },
        'top_10_kernels': [{'rank': r, 'count': c} for r, c in top_10_kernels],
        'convergence': {
            'stability_reached_at': stability_reached,
            'convergence_percentage': (stability_reached / n_decisions * 100) if stability_reached else None,
        },
        'cumulative_kernels': cumulative_kernels,
    }

    output_file = Path('/tmp/convergence_analysis_results.json')
    with open(output_file, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\n✓ Results saved to {output_file}")

    return output


def test_convergence():
    """Run convergence analysis."""

    print("EXPERIMENT: Kernel Library Convergence (Zipfian Test)")
    print("Hypothesis: K(t) = O(log N); library size grows logarithmically")
    print("")

    results = analyze_kernel_extraction_pattern()

    # Interpret
    print("\n" + "=" * 60)
    print("INTERPRETATION")
    print("=" * 60)

    sim_results = results['simulation']
    actual = sim_results['final_library_size']
    expected = sim_results['expected_log_n']
    ratio = sim_results['actual_vs_expected_ratio']

    if 0.8 < ratio < 1.5:
        print(f"✓ Zipfian hypothesis supported: K = {actual:.0f} ≈ O(log N) = {expected:.0f}")
    else:
        print(f"⚠ Ratio {ratio:.2f} differs from O(log N). May be O(N^a) for a > 0")

    return results


if __name__ == '__main__':
    results = test_convergence()
    print("\n✓ EXPERIMENT COMPLETE")
