# LUT network (demo/lutnet)

`python3 demo/lutnet/lutnet.py` (CPU, torch CPU build). Results in results.json.

- Data: sklearn digits, 64 binary pixels, 70/30 stratified split, n_test=540, one seed.
- Model: LUT layers 64→512→256→100 (10 classes × 10 bits), K=4 inputs per neuron, 16-entry truth tables learned with a soft (probabilistic) lookup during training.
- Compiled: tables hardened to bits, inference is gathers only.
- Result: soft (training) accuracy 94.3%, compiled hard accuracy 93.5%, 64-unit MLP 93.5%. Tables 1,736 bytes; MLP 4,810 float parameters (about 19 KB as float32).
- Exactness: 60 sampled rows, scalar Python evaluation vs vectorized gather, 0 mismatches.
- Throughput numbers are a numpy reference only, not optimized, and are not a speed claim. The MLP uses BLAS.
- `lut_layer_triton.py` is untested: no GPU here. It must be checked against `hard_forward` on the same bits before any speed claim.
- Single dataset, single seed, easy task. Not evidence yet for harder tasks.

## Seeds (lutnet_seeds.py <seed>)

| seed | compiled LUT | MLP-64 | soft training | scalar vs vector mismatches |
|---|---|---|---|---|
| 0 | 93.52% | 93.52% | 94.26% | 0 |
| 1 | 94.44% | 92.78% | 94.63% | 0 |
| 2 | 91.30% | 91.67% | 93.15% | 0 |
| mean ± sd | 93.09 ± 1.61 | 92.66 ± 0.93 | 94.01 ± 0.77 | 0 |

The LUT-vs-MLP difference is smaller than the seed-to-seed spread. Three seeds on one dataset cannot separate the two models.
