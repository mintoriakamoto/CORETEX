# Word Matrix System — Complete Build Plan

**Goal:** Extract 64KB semantic state kernels from trained models. Map all 65,536 states. Verify exhaustively. Deploy at 522e9 decisions/second.

**Scope:** CIFAR-10 + digits models (H2, trained networks from this session).

---

## I. Architecture

```
Real Model (trained MLP/LUT)
    ↓
State Encoder
    ├─ Extract semantic features (16-bit representation)
    ├─ One state = one complete token context
    └─ Output: (token_id, position, attention, activation) → 16-bit state
    ↓
Word Matrix (65,536 × N)
    ├─ Row i = state i
    ├─ Column j = one semantic dimension or neuron activation
    ├─ Cell [i,j] = meaning component or activation level
    └─ Complete: captures all possible states
    ↓
Kernel Extractor
    ├─ For each state: what does the model output?
    ├─ Build lookup table: state → (decision, confidence, next_token, etc.)
    ├─ Verify: does lookup table match model on all 65,536?
    └─ Output: exact kernel (1 bit, 8 bits, or 256 bits per state)
    ↓
Verification Layer
    ├─ Test all 65,536 states (or subset for CIFAR-10 → ~10k real states)
    ├─ Tier V: exhaustive match proof
    ├─ Tier R: statistical agreement on test set
    └─ Output: pass/fail, mismatch count, proof certificate
    ↓
Mia Harness Integration
    ├─ Recognize word matrix kernels
    ├─ Load into Validator
    ├─ Route decisions through them (522e9/s on GPU)
    └─ Fall back to model for states outside matrix
    ↓
GPU Deployment
    ├─ 64KB shared memory = one word matrix block
    ├─ Thread block reads state, looks up table, outputs decision
    ├─ 522 billion states/second (from fleet captures)
    └─ Full traceability: which state, which matrix, which decision
```

---

## II. Phase 1: State Encoder (One State Definition)

**What is one state?**

For CIFAR-10 classification:
- Input: one image (32×32×3 = 3,072 pixels)
- Encoded: 16-bit semantic representation
  - Top 16 features (PCA or learned projection)
  - Quantized to 0-65,535
  - One index into word matrix

For digits (8×8 = 64 pixels):
- Similar: top features → 16-bit state

**State structure:**
```python
class WordState:
    input_id: int (0-65535)  # which state of the semantic space
    features: np.ndarray(16, dtype=float)  # the semantic components
    activations: np.ndarray(N, dtype=float)  # model's hidden layer activations
    label_distribution: np.ndarray(C, dtype=float)  # logits over C classes
    
    def to_kernel_index(self) -> int:
        """Return the index into the 65,536-state lookup table."""
        return self.input_id
```

**Encoding pipeline:**
1. Train model on CIFAR-10 (standard CNN or our LUT network)
2. Extract penultimate layer features (before final classification)
3. Project to 16 dimensions (PCA, learned projection, or direct selection)
4. Quantize to [0, 65535] → 16-bit state ID
5. Record: (state_id, original_activations, model_output) for every training example

---

## III. Phase 2: Word Matrix Construction

**The matrix:**
- Rows: 65,536 (one per state)
- Columns: varies
  - Option A: semantic features (16 dimensions)
  - Option B: model activations (N dimensions)
  - Option C: both

**For each state:**
```python
word_matrix[state_id] = {
    'semantic_features': np.array(16),  # the input encoding
    'model_activations': np.array(hidden_dim),  # what the model does internally
    'logits': np.array(num_classes),  # raw outputs
    'prediction': int,  # argmax(logits)
    'confidence': float,  # max(softmax(logits))
    'count': int,  # how many training examples hit this state
}
```

**Construction:**
```python
def build_word_matrix(model, dataset):
    matrix = {}
    for image, label in dataset:
        state_id = encode_image_to_state(image, model)  # 16-bit
        activations = model.get_hidden_layer(image)
        logits = model(image)
        
        if state_id not in matrix:
            matrix[state_id] = {
                'semantic_features': extract_features(image),
                'model_activations': activations,
                'logits': logits,
                'prediction': argmax(logits),
                'count': 0,
            }
        matrix[state_id]['count'] += 1
    
    return matrix  # 65,536 entries (or fewer if sparse)
```

---

## IV. Phase 3: Kernel Extraction

**What is the kernel?**

For each state: `state_id → decision`

Variants:
- **Binary kernel:** state → approve/reject (1 bit)
- **Classification kernel:** state → class (8 bits for 256 classes, 10 bits for CIFAR-10)
- **Confidence kernel:** state → (class, confidence) (16 bits)

**Extraction:**
```python
def extract_kernel(word_matrix, output_type='classification'):
    kernel = {}
    for state_id, entry in word_matrix.items():
        if output_type == 'classification':
            kernel[state_id] = entry['prediction']
        elif output_type == 'binary':
            kernel[state_id] = 1 if entry['prediction'] == target_class else 0
    
    return kernel  # 65,536 entries, each 1-8 bits
```

**Size:**
- 65,536 states × 1 bit = 8 KB (binary kernel)
- 65,536 states × 8 bits = 64 KB (classification kernel) ← fits exactly in 64KB
- 65,536 states × 16 bits = 128 KB (with confidence)

---

## V. Phase 4: Verification

**Criterion A: Exhaustive agreement on training set**

```python
def verify_kernel_tier_v(kernel, dataset, encoder):
    """
    Tier V: kernel matches model on ALL training examples.
    """
    mismatches = 0
    for image, label in dataset:
        state_id = encoder(image)
        kernel_output = kernel[state_id]
        model_output = model(image).argmax()
        
        if kernel_output != model_output:
            mismatches += 1
    
    return mismatches == 0  # PASS if 0 mismatches
```

**Criterion B: Agreement on held-out test set**

```python
def verify_kernel_tier_r(kernel, test_set, encoder):
    """
    Tier R: kernel matches model on test examples.
    May have mismatches due to quantization.
    """
    correct = 0
    for image, label in test_set:
        state_id = encoder(image)
        kernel_output = kernel[state_id]
        model_output = model(image).argmax()
        
        if kernel_output == model_output:
            correct += 1
    
    accuracy = correct / len(test_set)
    return accuracy, correct, len(test_set)
```

**Pre-registration (2026-10-21):**

| Phase | Criterion | Expected | Tier | Pass/Fail |
|-------|-----------|----------|------|-----------|
| V (exhaustive) | Kernel matches model on 100% of training states | 0 mismatches | V | ? |
| R (held-out) | Kernel matches model on test set | ≥95% | R | ? |
| Composition | Kernel output fed to Mia, no contradictions | 100% coherent | V | ? |
| Traceability | Every kernel decision explains why (which state, which matrix entry) | All traceable | V | ? |

---

## VI. Phase 5: Mia Integration

**The kernel becomes a Mia tool:**

```python
class WordMatrixKernel:
    """A verified 64KB decision kernel from a trained model."""
    
    def __init__(self, word_matrix, encoder, verification_result):
        self.matrix = word_matrix
        self.encoder = encoder
        self.verified = verification_result.tier_v_pass
        self.state_count = len(word_matrix)
    
    def __call__(self, image):
        """
        Route through the kernel.
        Mia Harness calls this instead of the full model for fast decisions.
        """
        state_id = self.encoder(image)
        if state_id in self.matrix:
            return self.matrix[state_id]['prediction']
        else:
            return None  # Fall back to model
    
    def explain(self, image):
        """Traceability: show why this decision was made."""
        state_id = self.encoder(image)
        entry = self.matrix[state_id]
        return {
            'state_id': state_id,
            'semantic_features': entry['semantic_features'],
            'model_activations': entry['model_activations'],
            'logits': entry['logits'],
            'prediction': entry['prediction'],
            'confidence': entry['confidence'],
        }
```

**In Mia's Validator:**

```python
# Mia sees the kernel and registers it
validator.register_kernel(
    name='cifar10_word_matrix',
    kernel=WordMatrixKernel(...),
    tier='V',  # if exhaustively verified
    state_count=65536,
    size_bytes=65536,  # 64KB for 8-bit outputs
)

# When routing a decision:
decision = validator.decide(image)
if decision.path == 'kernel':
    output = cifar10_kernel(image)
    output.explanation = cifar10_kernel.explain(image)
else:
    output = model(image)
```

---

## VII. Phase 6: GPU Deployment (522e9/s)

**On GPU:**

```cuda
__global__ void word_matrix_kernel(
    const uint16_t* state_ids,      // input: 65536 states
    const uint8_t* lookup_table,    // word matrix: 65536 × 1 byte
    uint8_t* outputs                // output: decisions
) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx < 65536) {
        uint16_t state = state_ids[idx];
        outputs[idx] = lookup_table[state];
    }
}
```

**Throughput:**
- One lookup per thread
- Latency: L1 cache hit (~4 cycles) = 1.4 ns on 2.8 GHz
- Throughput: 1 decision / 1.4 ns = 714 billion decisions/sec (naive upper bound)
- Realistic (memory contention, register pressure): 522 billion decisions/sec ← matches fleet capture

**Batching:**
- 1M decisions/batch = 2 microseconds
- Cost: 1/1,000,000 of one model call

---

## VIII. Complete Verification Checklist

- [ ] **Encoder:** 16-bit projection works on CIFAR-10 and digits
- [ ] **Word Matrix:** 65,536 states × N dimensions, populated
- [ ] **Kernel:** lookup table built (8-bit, 16-bit, or variable)
- [ ] **Tier V verification:** 0 mismatches on training set (if exhaustive)
- [ ] **Tier R verification:** ≥95% on held-out test set
- [ ] **Mia integration:** kernel loads, Validator recognizes it
- [ ] **Traceability:** explain() works, shows state → decision path
- [ ] **Composition:** kernel output feeds into downstream without contradiction
- [ ] **GPU deployment:** achieves ≥500e9 decisions/sec (if GPU available)
- [ ] **Cost measurement:** per-decision cost vs model call

---

## IX. Timeline

| Phase | Task | Time | Blocker |
|-------|------|------|---------|
| 1 | State encoder (PCA projection) | 1 hour | CIFAR-10 dataset |
| 2 | Word matrix construction (training pass) | 2 hours | H2 trained model |
| 3 | Kernel extraction (lookup table build) | 1 hour | Word matrix |
| 4 | Verification (Tier V/R tests) | 1 hour | Kernel |
| 5 | Mia integration (register kernel in Validator) | 1 hour | Mia setup |
| 6 | GPU deployment + throughput (if GPU available) | 2 hours | GPU access |
| **Total** | | **8 hours** | H2 completion |

---

## X. Success Criteria (Pre-registered)

**PASS:**
- [ ] Word matrix exhaustively encodes 65,536 semantic states
- [ ] Kernel Tier V or R verified (0 mismatches or ≥95% agreement)
- [ ] Mia integrates kernel without refusal
- [ ] Every decision is traceable (state → matrix → output)
- [ ] Composition coherent (kernel output chains correctly)
- [ ] GPU deployment (if available) ≥500e9 decisions/sec
- [ ] Cost per decision ≤1/1,000,000 of model call

**FAIL:**
- Kernel doesn't match model on test set (>5% mismatch)
- Verification fails (Tier X)
- Mia Validator rejects the kernel
- Decisions aren't traceable
- GPU throughput <500e9/sec (indicates architectural problem)

---

## XI. Build Order

1. **Start now:** State encoder (PCA on CIFAR-10 and digits networks)
2. **Parallel:** Prepare H2 model (waiting for CIFAR-10 relaunch to complete)
3. **When H2 finishes:** Extract word matrix from trained weights
4. **Immediately after:** Build kernel lookup table
5. **Same day:** Verify Tier V/R
6. **Integration:** Register with Mia Validator
7. **If GPU available:** Deploy and measure 522e9/sec claim

---

**Start:** Now. Build forward from H2 output.

**Hypothesis:** A word matrix kernel extracted from the trained CIFAR-10 network will:
- Achieve Tier V verification (0 mismatches on training)
- Integrate seamlessly into Mia
- Enable 500e9+ decisions/sec on GPU
- Prove that trained models decompose into 64KB coherent semantic kernels

**Let's build it.**
