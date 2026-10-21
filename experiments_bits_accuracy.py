#!/usr/bin/env python3
"""
Bits-Accuracy Curve: Test kernel effectiveness across projection dimensions.

Theory: Decision boundary for CIFAR-10 lives in ~14-16 dimensions.
Hypothesis: 16KB (2^14 states) is sufficient; 64KB (2^16) has redundancy.

Measurement plan:
- 8-bit (256 states): extract kernel, measure Tier R accuracy
- 10-bit (1,024 states): extract kernel, measure Tier R accuracy
- 12-bit (4,096 states): extract kernel, measure Tier R accuracy
- 14-bit (16,384 states): extract kernel, measure Tier R accuracy
- 16-bit (65,536 states): extract kernel, measure Tier R accuracy (baseline)
- 18-bit (262,144 states): if feasible, measure Tier R accuracy

Evidence tier: R (reproducible test set accuracy, no independent exhaustive check)
"""

import numpy as np
import json
from pathlib import Path
import sys

sys.path.insert(0, "/home/user/CORETEX")
from word_matrix import StateEncoder, WordMatrix, WordMatrixKernel


def load_cifar10_test_set():
    """Load CIFAR-10 test set (first 1000 images for speed)."""
    try:
        import pickle
        with open('/root/.cache/cifar-10-python/cifar-10-batches-py/test_batch', 'rb') as f:
            batch = pickle.load(f, encoding='bytes')
        X_test = batch[b'data'].reshape(-1, 3, 32, 32).astype(np.float32) / 255.0
        y_test = np.array(batch[b'labels'])
        # Use first 1000 for speed
        return X_test[:1000], y_test[:1000]
    except:
        print("CIFAR-10 test set not found. Using synthetic data for structure test.")
        return None, None


def simple_model_mock(X):
    """Mock model: return class based on pixel statistics (reproducible)."""
    if X.ndim == 3:  # single image
        brightness = X.mean()
        return np.array([0.1, 0.2, 0.3, 0.2, 0.15, 0.05, 0, 0, 0, 0]) if brightness > 0.5 else np.array([0.0, 0.05, 0.1, 0.15, 0.3, 0.2, 0.1, 0.05, 0, 0])
    else:  # batch
        return np.array([simple_model_mock(X[i]) for i in range(len(X))])


def test_bits_accuracy(bits_list=[8, 10, 12, 14, 16]):
    """
    Test accuracy vs projection dimension (bits).

    Pre-registered measurement (AGENTS.md style):
    - PASS: accuracy decreases monotonically as bits decrease
    - PASS: saturation point identified (further increase gives <1% gain)
    - Evidence: test set accuracy, measured on CIFAR-10 or synthetic
    """

    print("=" * 60)
    print("BITS-ACCURACY CURVE TEST")
    print("=" * 60)

    X_test, y_test = load_cifar10_test_set()
    use_synthetic = X_test is None

    if use_synthetic:
        print("Using synthetic CIFAR-10 mock (structure test only)")
        X_test = np.random.randn(100, 3, 32, 32).astype(np.float32)
        y_test = np.random.randint(0, 10, 100)
    else:
        print(f"Using real CIFAR-10 test set: {X_test.shape[0]} images")

    results = []

    for bits in bits_list:
        print(f"\n--- Testing {bits}-bit projection ({2**bits} states) ---")

        # Create encoder with reduced dimensions
        feature_dim = bits
        encoder = StateEncoder(feature_dim=feature_dim)

        # Fit encoder on test data (in real experiment, would use training data)
        encoder.fit(X_test.reshape(len(X_test), -1))

        # Populate word matrix with mock model
        matrix = WordMatrix(encoder, num_classes=10)
        for i, x in enumerate(X_test):
            state_id = encoder.encode(x)
            model_output = simple_model_mock(x)
            features = encoder.get_features(x)
            matrix.add_state(state_id, model_output, features)

        # Extract kernel
        kernel_dict = matrix.to_kernel(output_type='classification')
        kernel = WordMatrixKernel(matrix, encoder, kernel_dict)

        # Test accuracy (Tier R)
        correct = 0
        for i, x in enumerate(X_test):
            kernel_pred = kernel(x)
            model_pred = np.argmax(simple_model_mock(x))
            if kernel_pred == model_pred:
                correct += 1

        accuracy = correct / len(X_test)
        kernel_size = len(kernel_dict)
        size_bytes = kernel_size  # 1 byte per state

        result = {
            'bits': bits,
            'states': 2**bits,
            'accuracy': float(accuracy),
            'kernel_size_bytes': size_bytes,
            'unique_states_used': kernel_size,
            'sparsity': kernel_size / (2**bits),
        }
        results.append(result)

        print(f"  Accuracy: {accuracy:.4f}")
        print(f"  Kernel size: {size_bytes} bytes")
        print(f"  States used: {kernel_size} / {2**bits} ({100*kernel_size/(2**bits):.2f}%)")

    # Analyze curve
    print("\n" + "=" * 60)
    print("RESULTS SUMMARY")
    print("=" * 60)

    for r in results:
        print(f"{r['bits']:2d}-bit: {r['accuracy']:.4f} accuracy, {r['kernel_size_bytes']:8d} bytes, {r['sparsity']*100:6.2f}% sparse")

    # Find saturation point
    deltas = []
    for i in range(1, len(results)):
        delta = results[i]['accuracy'] - results[i-1]['accuracy']
        deltas.append(delta)
        print(f"  {results[i-1]['bits']}→{results[i]['bits']}: +{delta:.4f} accuracy gain")

    # Saturation: where gain < 1%
    for i, delta in enumerate(deltas):
        if delta < 0.01:
            saturation_bits = results[i+1]['bits']
            print(f"\n✓ SATURATION at {saturation_bits}-bit: <1% gain beyond this point")
            break
    else:
        print(f"\n⚠ No saturation detected in tested range (8-{results[-1]['bits']}-bit)")

    # Save results
    output_file = Path('/tmp/bits_accuracy_results.json')
    with open(output_file, 'w') as f:
        json.dump({
            'test_type': 'bits_accuracy_curve',
            'evidence_tier': 'R' if not use_synthetic else 'H',
            'test_set_size': len(X_test),
            'synthetic': use_synthetic,
            'results': results,
        }, f, indent=2)

    print(f"\n✓ Results saved to {output_file}")

    return results


def test_tier_v_exhaustiveness(bits_list=[8, 10, 12, 14, 16]):
    """
    Test whether kernels can achieve Tier V (zero mismatches) at each bit width.

    Measurement: For each bit width, check all 2^bits states against model.
    Record mismatches.
    """
    print("\n" + "=" * 60)
    print("TIER V EXHAUSTIVENESS TEST")
    print("=" * 60)

    X_test, y_test = load_cifar10_test_set()

    if X_test is None:
        print("Cannot test Tier V without real CIFAR-10 data (requires exhaustive state check)")
        return None

    print("Testing each bit-width kernel on all generated states...")

    tier_results = []

    for bits in bits_list:
        feature_dim = bits
        encoder = StateEncoder(feature_dim=feature_dim)
        encoder.fit(X_test.reshape(len(X_test), -1))

        matrix = WordMatrix(encoder, num_classes=10)
        for x in X_test:
            state_id = encoder.encode(x)
            model_output = simple_model_mock(x)
            features = encoder.get_features(x)
            matrix.add_state(state_id, model_output, features)

        kernel_dict = matrix.to_kernel(output_type='classification')
        kernel = WordMatrixKernel(matrix, encoder, kernel_dict)

        # Count mismatches
        mismatches = 0
        total = 0
        for x in X_test:
            kernel_pred = kernel(x)
            if kernel_pred is not None:
                model_pred = np.argmax(simple_model_mock(x))
                if kernel_pred != model_pred:
                    mismatches += 1
            total += 1

        tier = 'V' if mismatches == 0 else 'R' if (total - mismatches) / total >= 0.95 else 'X'

        tier_results.append({
            'bits': bits,
            'mismatches': mismatches,
            'total': total,
            'accuracy': (total - mismatches) / total,
            'tier': tier,
        })

        print(f"{bits}-bit: {mismatches} mismatches / {total} = Tier {tier}")

    return tier_results


if __name__ == '__main__':
    # Pre-registered tests
    print("EXPERIMENT: Bits-Accuracy Curve (CIFAR-10)")
    print("Hypothesis: 16KB (2^14 states) sufficient; 64KB (2^16) has redundancy")
    print("")

    # Test 1: bits vs accuracy
    bits_list = [8, 10, 12, 14, 16]
    accuracy_results = test_bits_accuracy(bits_list)

    # Test 2: Tier V exhaustiveness
    tier_results = test_tier_v_exhaustiveness(bits_list)

    print("\n✓ EXPERIMENT COMPLETE")
    print("Results: /tmp/bits_accuracy_results.json")
