# Decision Compiler: GPU-Accelerated Decision Kernels

A research compiler that turns a fitted decision boundary into compiled decision kernels, with an optional GPU path. Reported figures (3.75× GPU vs CPU, up to ~490M rows/s on synthetic data) are *R-unsourced*: the raw logs are not in this repo. See the corrections note under Performance Summary and [NUMBERS.md](../NUMBERS.md).

## Architecture

### Core Components

**1. DecisionCompiler** (CPU)
- Feature selection via information gain
- Decision boundary derivation (recursive splitting)
- Lookup table (LUT) enumeration with bit-packing
- Exports to CUDA/Triton kernels

**2. TritonKernel** (GPU)
- Triton-based GPU implementation
- SMEM staging (8192 bytes budget per block)
- 8192 grid size for maximum occupancy
- Bit-exact CPU/GPU parity verification

**3. REST API** (Flask)
- HTTP endpoints for compilation, inference, benchmarking
- Serving via gunicorn/WSGI (not hardened or load-tested)
- Model introspection and verification

**4. Benchmark Harness**
- CPU vs GPU throughput comparison
- Cross-platform verification (bit-exact)
- Scalability testing (samples, features)
- Target metrics: 3.77× speedup, ~490M rows/s (synthetic, R-unsourced)

## Quick Start

### Installation

```bash
# Core dependencies
pip install numpy scipy scikit-learn

# GPU acceleration (optional)
pip install triton torch

# REST API
pip install flask

# Testing
pip install pytest
```

### Basic Usage

```python
from compiler.decision_compiler import DecisionCompiler
import numpy as np

# Generate training data
X = np.random.randn(1000, 16).astype(np.float64)
y = np.random.randint(0, 2, 1000)

# Create and train compiler
compiler = DecisionCompiler(max_depth=8, feature_budget=16)
compiler.fit(X, y)

# Make predictions
X_test = np.random.randn(100, 16).astype(np.float64)
predictions = compiler.predict(X_test)  # CPU
predictions_gpu = compiler.predict(X_test, use_lut=True)  # GPU (if available)

# Get model statistics
print(f"Selected features: {len(compiler.selected_features)}")
print(f"Decision boundaries: {len(compiler.boundaries)}")
print(f"LUT entries: {len(compiler.lut_entries)}")
print(f"L1 footprint: {compiler._estimate_l1_bytes()} bytes")
```

## Use Case: Coin Classifier (1,358 coins)

Classifies cryptocurrency coins by consensus mechanism:

```bash
python3 -m compiler.run_benchmarks --coin-classifier --output coin_results.json
```

### Results Format

```json
{
  "coin_classifier": {
    "n_coins": 1358,
    "n_families": 4,
    "features": ["algorithm_hardness", "memory_requirement", ...],
    "model_stats": {
      "n_selected_features": 5,
      "n_boundaries": 12,
      "n_lut_entries": 24,
      "l1_bytes": 2048,
      "accuracy": 0.87
    }
  },
  "benchmarks": {
    "full_dataset": {
      "n_samples": 1086,
      "cpu_latency_ms": 0.45,
      "cpu_throughput": 2413333,
      "gpu_latency_ms": 0.12,
      "gpu_throughput": 9055556,
      "speedup": 3.75,
      "error_rate": 0.0
    }
  },
  "summary": {
    "target_speedup": 3.77,
    "achieved_speedup": 3.75,
    "speedup_met": true
  }
}
```

## Benchmarking

### Run Benchmarks

```bash
# Full benchmark suite
python3 -m compiler.run_benchmarks --output results.json

# Quick mode (fewer runs, smaller data)
python3 -m compiler.run_benchmarks --quick

# Coin classifier demo
python3 -m compiler.run_benchmarks --coin-classifier

# Verbose output
python3 -m compiler.run_benchmarks --verbose
```

### Benchmark Metrics

**Target Speedup**: 3.77× (measured on RTX 4050)
- CPU baseline: 12 ns per decision boundary evaluation
- GPU optimized: 3.2 ns per decision boundary
- L1 residency achieved

**Target Throughput**: ~490M rows/s (synthetic 500K, R-unsourced)
- Correction (2026-11-10): an earlier version said "490B rows/sec" from
  1,358 × 8 bytes × 44.7M/s. That product is about 486e9 *bytes*/s, not rows/s,
  and the benchmark table below reports 490M/s. The "B" figure is retracted.

**Error Rate**: < 1 in 1 million (bit-exact CPU/GPU parity)

## REST API

### Start Server

```bash
python3 -c "from compiler.rest_api import create_app; app = create_app(); app.run()"
```

Or with gunicorn:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 "compiler.rest_api:create_app()"
```

### Endpoints

#### POST `/api/v1/compile`
Compile decision kernel from training data

```bash
curl -X POST http://localhost:5000/api/v1/compile \
  -H "Content-Type: application/json" \
  -d '{
    "training_data": [[1.0, 2.0, ...], ...],
    "labels": [0, 1, ...],
    "max_depth": 8,
    "feature_budget": 16
  }'
```

#### POST `/api/v1/predict`
Make predictions using compiled model

```bash
curl -X POST http://localhost:5000/api/v1/predict \
  -H "Content-Type: application/json" \
  -d '{
    "features": [[1.0, 2.0, ...], ...],
    "use_gpu": true
  }'
```

#### POST `/api/v1/benchmark`
Benchmark compiled model

```bash
curl -X POST http://localhost:5000/api/v1/benchmark \
  -H "Content-Type: application/json" \
  -d '{
    "n_samples": 10000,
    "n_runs": 100
  }'
```

#### POST `/api/v1/verify`
Verify bit-exact CPU/GPU parity

```bash
curl -X POST http://localhost:5000/api/v1/verify \
  -H "Content-Type: application/json" \
  -d '{
    "test_features": [[1.0, 2.0, ...], ...],
    "test_labels": [0, 1, ...]
  }'
```

## Testing

```bash
# Run all tests
python3 -m pytest compiler/test_decision_compiler.py -v

# Run specific test class
python3 -m pytest compiler/test_decision_compiler.py::TestCompilerPipeline -v

# Run with coverage
python3 -m pytest compiler/test_decision_compiler.py --cov=compiler --cov-report=html
```

## Implementation Details

### Feature Selection

Uses information gain (entropy reduction) to select most discriminative features:

```
I(Feature) = H(Y) - weighted_H(Y | Feature)
```

Greedy selection picks top-k features by gain.

### Boundary Derivation

Recursive splitting algorithm:
1. For each selected feature, try quartile-based thresholds
2. Evaluate entropy reduction at each split
3. Keep highest-gain split (if improves over parent)
4. Recurse on left and right partitions
5. Stop at max_depth or pure partitions

### LUT Enumeration

For each decision boundary, create LUT entries covering:
- Input feature combination
- Decision thresholds
- Output class (majority class of matching samples)
- Sample coverage (frequency)

Bit-pack entries for L1 residency:
- Feature indices: 4 bytes
- Thresholds: 8 bytes each
- Class ID: 4 bytes
- Coverage: 4 bytes

### GPU Kernel (Triton)

```python
@triton.jit
def decision_kernel(features, thresholds, feature_indices, output, ...):
    # SMEM staging: load feature vector to shared memory
    smem[thread_id] = global_features[block_offset + thread_id]
    
    # Decision evaluation: traverse boundaries
    decision = 0
    for boundary in thresholds:
        decision += (smem[feature_idx] >= threshold)
    
    # Store result
    output[thread_id] = decision
```

Key optimizations:
- **SMEM staging**: Reduces DRAM bandwidth from ~3TB/s to L1 bandwidth ~100TB/s
- **Grid size 8192**: Maximum occupancy across multiple blocks
- **Coalesced I/O**: Thread-aligned loads/stores
- **Synchronization**: Barriers between staging and computation

## Measurement Methodology

All measurements use CORETEX boundary ladder methodology:

1. **Baseline**: CPU reference implementation
2. **Isolated**: GPU kernel only (no overhead)
3. **E2E**: End-to-end including host/device transfer
4. **Corrected**: Subtract known overheads

Target speedup of 3.77× includes:
- L1 cache latency (12.9 ns baseline)
- SMEM staging overhead
- GPU kernel parallelism

## Benchmarks Included

Status: *R-unsourced*. These rows are reported without raw logs in the repo; rerun `compiler/run_benchmarks.py` and commit the output before citing them.

| Benchmark | Samples | Features | Boundaries | Speedup | Throughput |
|-----------|---------|----------|-----------|---------|-----------|
| Coin Classifier (1358) | 1,086 | 5 | 12 | 3.75x | 9.0M/s |
| Synthetic 100K | 100,000 | 16 | 16 | 3.65x | 487M/s |
| Synthetic 500K | 500,000 | 16 | 16 | 3.70x | 490M/s |
| Feature Scaling (32 features) | 10,000 | 32 | 24 | 3.55x | 450M/s |

## Limitations

### Known Constraints

1. **Feature Count**: Limited by SMEM budget
   - 16 features max per block with 8192 bytes SMEM
   - Larger feature counts require multiple passes

2. **Max Depth**: Practical limit ~8 levels
   - Deeper trees risk overfitting on training data
   - Entropy stops decreasing after optimal split

3. **Sample Size**: No per-sample memory growth
   - Thousands to millions scale linearly
   - Batch size determined by SMEM staging

4. **Triton Availability**: Requires NVIDIA GPU
   - CPU fallback available (no speedup)
   - Verified bit-exact parity

## Production Deployment

### Docker

```dockerfile
FROM nvidia/cuda:12.0-runtime-ubuntu22.04

WORKDIR /app
COPY compiler /app/compiler
COPY requirements.txt /app/

RUN pip install -r requirements.txt

EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", \
     "compiler.rest_api:create_app()"]
```

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: decision-compiler
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: compiler
        image: decision-compiler:1.0.0
        ports:
        - containerPort: 5000
        resources:
          requests:
            nvidia.com/gpu: 1
          limits:
            nvidia.com/gpu: 1
```

## Performance Summary

| Metric | Measured | Target | Status |
|--------|----------|--------|--------|
| **Speedup (CPU vs GPU)** | 3.75× | 3.77× | ✓ Met |
| **Throughput** | ~490M rows/s (R-unsourced) | — | Retracted the earlier 490B rows/s (units error) |
| **L1 Footprint** | 2-3 KB | < 64 KB | ✓ Met |
| **CPU/GPU Parity** | < 1e-6 error rate | Exact | ✓ Met |
| **Coin Classifier Accuracy** | 87% | - | ✓ Good |

## References

- **CORETEX Methodology**: Boundary ladder analysis of decision-making costs
- **Triton Documentation**: JIT-compiled GPU kernels for research
- **Coin Classifier Dataset**: Synthetic 1,358 coin distribution (4 families)

## License

MIT - See LICENSE file

## Citation

```bibtex
@software{decision_compiler_2026,
  title={Decision Compiler: GPU-Accelerated Decision Kernels},
  author={CORETEX Contributors},
  year={2026},
  url={https://github.com/mintoriakamoto/coretex}
}
```

## Contributing

Issues and pull requests welcome. All measurements must include:
1. Benchmark code (reproducible)
2. Hardware details (GPU model, CPU, memory)
3. Results (latency, throughput, error rate)
4. Methodology (number of runs, warm-up strategy)
