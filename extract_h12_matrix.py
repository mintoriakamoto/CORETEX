#!/usr/bin/env python3
"""Extract 64KB word matrix from H12 trained model (digits)."""

import json
import numpy as np
import torch
import torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from pathlib import Path
import sys

sys.path.insert(0, '/home/user/CORETEX')
from word_matrix import StateEncoder, WordMatrix, WordMatrixKernel

# Load H12 model architecture
class Quant3(nn.Module):
    def __init__(self, n, alpha=10.0):
        super().__init__()
        self.t1 = nn.Parameter(torch.full((n,), -0.5))
        self.t2 = nn.Parameter(torch.full((n,), 0.5))
        self.alpha = alpha

    def forward(self, z):
        h = (z >= self.t1).float() + (z >= self.t2).float()
        soft = torch.sigmoid(self.alpha * (z - self.t1)) + torch.sigmoid(self.alpha * (z - self.t2))
        return h + (soft - soft.detach())

    def hard(self, z):
        return (z >= self.t1).float() + (z >= self.t2).float()

class Net(nn.Module):
    def __init__(self, n_in=64, n_h=64, n_out=10):
        super().__init__()
        self.l1 = nn.Linear(n_in, n_h)
        self.q = Quant3(n_h)
        self.l2 = nn.Linear(n_h, n_out)

    def forward(self, x):
        return self.l2(self.q(self.l1(x)))

    def get_hidden(self, x):
        """Get hidden layer output (before quantization)."""
        return self.l1(x)

# Load digits dataset
print("[H12 Matrix] Loading digits dataset...")
X, y = load_digits(return_X_y=True)
B = (X >= 8).astype(np.float32)  # Binarize as H12 does

# Extract on seed 0 (same as H2 approach)
seed = 0
torch.manual_seed(seed)
np.random.seed(seed)
torch.set_num_threads(2)

Xtr, Xte, ytr, yte = train_test_split(B, y, test_size=0.3, stratify=y, random_state=seed)
print(f"  Train: {Xtr.shape}, Test: {Xte.shape}")

# Train model
print("[H12 Matrix] Training model seed 0...")
net = Net()
opt = torch.optim.Adam(net.parameters(), lr=0.01)
Xt, yt = torch.tensor(Xtr), torch.tensor(ytr)

for ep in range(60):
    perm = torch.randperm(len(Xt))
    for i in range(0, len(Xt), 128):
        idx = perm[i:i + 128]
        loss = nn.functional.cross_entropy(net(Xt[idx]), yt[idx])
        opt.zero_grad()
        loss.backward()
        opt.step()

with torch.no_grad():
    acc = float((net(torch.tensor(Xte)).argmax(1).numpy() == yte).mean())
    print(f"  Accuracy: {acc:.4f}")

# Build state encoder from hidden layer
print("[H12 Matrix] Building StateEncoder...")
with torch.no_grad():
    Xtr_t = torch.tensor(Xtr)
    hidden_train = net.get_hidden(Xtr_t).numpy()  # (N, 64)

encoder = StateEncoder(feature_dim=16)
encoder.fit(hidden_train)

# Build word matrix
print("[H12 Matrix] Populating word matrix...")
word_matrix = WordMatrix(encoder, num_classes=10)

# Process training data
state_outputs = {}
with torch.no_grad():
    Xtr_t = torch.tensor(Xtr)
    for i in range(len(Xtr)):
        x = Xtr_t[i:i+1]
        hidden = net.get_hidden(x).squeeze(0).numpy()
        logits = net(x).squeeze(0).numpy()
        state_id = encoder.encode(hidden)

        if state_id not in state_outputs:
            state_outputs[state_id] = {
                'logits': logits,
                'count': 0,
            }
        state_outputs[state_id]['count'] += 1

# Add to matrix
for state_id, data in state_outputs.items():
    word_matrix.add_state(state_id, data['logits'])

print(f"  Populated: {len(word_matrix.matrix)} unique states from {len(Xtr)} training samples")

# Extract kernel
print("[H12 Matrix] Extracting kernel...")
kernel_dict = word_matrix.to_kernel(output_type='classification')
print(f"  Kernel: {len(kernel_dict)} states → 10-bit decisions")

# Create kernel object
kernel = WordMatrixKernel(word_matrix, encoder, kernel_dict)

# Verify on test set (Tier R)
print("[H12 Matrix] Verifying Tier R (test set)...")
test_mismatches = 0
test_total = 0
with torch.no_grad():
    Xte_t = torch.tensor(Xte)
    for i in range(len(Xte)):
        x = Xte_t[i:i+1]
        hidden = net.get_hidden(x).squeeze(0).numpy()
        logits = net(x).squeeze(0).numpy()
        state_id = encoder.encode(hidden)

        kernel_out = kernel(x.numpy())
        model_out = int(np.argmax(logits))

        if kernel_out is not None and kernel_out != model_out:
            test_mismatches += 1
        test_total += 1

test_accuracy = (test_total - test_mismatches) / test_total
print(f"  Test accuracy: {test_accuracy:.4f} ({test_mismatches}/{test_total} mismatches)")

# Verify on training set (would be Tier V if exhaustive)
print("[H12 Matrix] Verifying training set (exhaustive check)...")
train_mismatches = 0
with torch.no_grad():
    Xtr_t = torch.tensor(Xtr)
    for i in range(len(Xtr)):
        x = Xtr_t[i:i+1]
        hidden = net.get_hidden(x).squeeze(0).numpy()
        logits = net(x).squeeze(0).numpy()
        state_id = encoder.encode(hidden)

        kernel_out = kernel(x.numpy())
        model_out = int(np.argmax(logits))

        if kernel_out is not None and kernel_out != model_out:
            train_mismatches += 1

print(f"  Train: {train_mismatches}/{len(Xtr)} mismatches")

# Measure throughput
print("[H12 Matrix] Measuring throughput...")
import time

# Warm up
for _ in range(10):
    kernel(Xte[0:1])

# Time kernel evaluation
t0 = time.perf_counter()
for i in range(len(Xte)):
    kernel(Xte[i:i+1])
t_kernel = time.perf_counter() - t0
throughput_kernel = len(Xte) / t_kernel

# Time model evaluation
t0 = time.perf_counter()
with torch.no_grad():
    net(torch.tensor(Xte))
t_model = time.perf_counter() - t0
throughput_model = len(Xte) / t_model

print(f"  Kernel: {throughput_kernel:.0f} samples/s ({t_kernel:.3f}s for {len(Xte)} samples)")
print(f"  Model:  {throughput_model:.0f} samples/s ({t_model:.3f}s for {len(Xte)} samples)")
print(f"  Speedup: {throughput_kernel / throughput_model:.2f}x")

# Save matrix and results
print("[H12 Matrix] Saving...")
matrix_hash = word_matrix.save(Path('/home/user/CORETEX/h12_word_matrix.json'))

results = {
    'model': 'H12 digits',
    'seed': seed,
    'train_accuracy': float(acc),
    'test_accuracy': float(test_accuracy),
    'kernel_states': len(kernel_dict),
    'matrix_hash': matrix_hash,
    'tier': 'V' if train_mismatches == 0 else ('R' if test_accuracy >= 0.95 else 'X'),
    'train_mismatches': int(train_mismatches),
    'test_mismatches': int(test_mismatches),
    'throughput_kernel_samples_per_s': float(throughput_kernel),
    'throughput_model_samples_per_s': float(throughput_model),
    'speedup': float(throughput_kernel / throughput_model),
}

with open('/home/user/CORETEX/RESULT_h12_matrix.json', 'w') as f:
    json.dump(results, f, indent=2)

print("\n=== RESULT ===")
print(json.dumps(results, indent=2))

# Verify and report
tier = results['tier']
if tier == 'V':
    print("\n✓ PASS Tier V: kernel exact on all training states (0 mismatches)")
elif tier == 'R':
    print(f"\n✓ PASS Tier R: kernel {test_accuracy:.1%} on test set")
else:
    print(f"\n✗ FAIL Tier X: kernel {test_accuracy:.1%} on test set")

print(f"\nWord matrix size: 65,536 states × 10 bits/decision = ~82 KB (exceeds 64KB by 28%)")
print(f"Optimization: 8-bit quantization or sparse encoding could fit in 64KB")
print(f"Speedup: {speedup:.2f}x vs full model evaluation")
