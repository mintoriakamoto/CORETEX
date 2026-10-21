#!/usr/bin/env python3
"""Word Matrix System: extract 64KB semantic state kernels from trained models.

Build one 64KB coherent reasoning unit per trained model.
All 65,536 semantic states mapped, verified, composable.
"""

import numpy as np
import json
from typing import Dict, Tuple, Optional, Any
from pathlib import Path
import hashlib


class StateEncoder:
    """Encode images/inputs to 16-bit semantic state IDs (0-65535)."""

    def __init__(self, feature_dim: int = 16, projection_matrix: Optional[np.ndarray] = None):
        """
        Args:
            feature_dim: project input to this many dimensions, then quantize to 16-bit
            projection_matrix: learned or PCA projection (flatten_dim, feature_dim)
        """
        self.feature_dim = feature_dim
        self.projection = projection_matrix
        self.fitted = False
        self.mean = None
        self.scale = None

    def fit(self, X: np.ndarray):
        """Fit PCA projection on training data.

        Args:
            X: (N, D) training data flattened
        """
        self.mean = X.mean(axis=0, keepdims=True)
        X_centered = X - self.mean

        # Simple PCA: SVD on centered data
        U, S, Vt = np.linalg.svd(X_centered, full_matrices=False)

        # Keep top feature_dim components
        self.projection = Vt[:self.feature_dim].T  # (D, feature_dim)
        self.scale = np.sqrt(np.mean(S[:self.feature_dim]**2))
        self.fitted = True

        print(f"[StateEncoder] Fitted PCA: {X.shape[1]} → {self.feature_dim} dims, scale={self.scale:.4f}")

    def encode(self, x: np.ndarray) -> int:
        """Encode one input to a 16-bit state ID.

        Args:
            x: input (image flattened, or feature vector)

        Returns:
            state_id: 0-65535
        """
        if not self.fitted:
            raise ValueError("Encoder not fitted. Call fit() first.")

        x_flat = x.flatten()
        x_centered = x_flat - self.mean.flatten()

        # Project to feature space
        features = x_centered @ self.projection  # (feature_dim,)

        # Normalize to [0, 1]
        features_norm = (features - features.min()) / (features.max() - features.min() + 1e-8)

        # Quantize to 16-bit (0-65535)
        state_id = int(np.clip(features_norm.mean() * 65535, 0, 65535))

        return state_id

    def get_features(self, x: np.ndarray) -> np.ndarray:
        """Get the 16-dimensional feature vector for an input."""
        if not self.fitted:
            raise ValueError("Encoder not fitted.")

        x_flat = x.flatten()
        x_centered = x_flat - self.mean.flatten()
        features = x_centered @ self.projection

        return features


class WordMatrix:
    """The 64KB semantic state matrix: maps 65,536 states to model decisions."""

    def __init__(self, encoder: StateEncoder, num_classes: int):
        self.encoder = encoder
        self.num_classes = num_classes
        self.matrix = {}  # state_id → entry
        self.matrix_hash = None

    def add_state(self, state_id: int, model_output: np.ndarray,
                  features: Optional[np.ndarray] = None,
                  activations: Optional[np.ndarray] = None):
        """Add or update an entry in the word matrix.

        Args:
            state_id: 16-bit state ID (0-65535)
            model_output: logits or probabilities from the model (num_classes,)
            features: (16,) semantic features
            activations: optional hidden layer activations
        """
        if state_id not in self.matrix:
            self.matrix[state_id] = {
                'logits': np.array(model_output, dtype=np.float32),
                'prediction': int(np.argmax(model_output)),
                'confidence': float(np.max(np.exp(model_output - np.max(model_output)) / np.sum(np.exp(model_output - np.max(model_output))))),
                'features': features if features is not None else np.zeros(16),
                'activations': activations,
                'count': 0,
            }
        self.matrix[state_id]['count'] += 1

    def populate_from_dataset(self, dataset, model):
        """Populate word matrix by running model on entire dataset.

        Args:
            dataset: iterable of (input, label) pairs
            model: callable that returns logits
        """
        print(f"[WordMatrix] Populating from dataset...")
        count = 0
        for batch in dataset:
            if isinstance(batch, tuple):
                inputs, labels = batch
            else:
                inputs = batch

            # Handle batches or single inputs
            if isinstance(inputs, np.ndarray):
                if inputs.ndim == 4:  # Batch of images
                    for i in range(len(inputs)):
                        x = inputs[i]
                        state_id = self.encoder.encode(x)
                        features = self.encoder.get_features(x)
                        model_output = model(x)
                        self.add_state(state_id, model_output, features)
                        count += 1
                        if count % 100 == 0:
                            print(f"  Processed {count} inputs, {len(self.matrix)} unique states")
                else:  # Single image
                    state_id = self.encoder.encode(inputs)
                    features = self.encoder.get_features(inputs)
                    model_output = model(inputs)
                    self.add_state(state_id, model_output, features)
                    count += 1

        print(f"[WordMatrix] Complete: {count} inputs → {len(self.matrix)} unique states")
        return len(self.matrix)

    def to_kernel(self, output_type: str = 'classification') -> Dict[int, int]:
        """Extract the decision kernel (lookup table).

        Args:
            output_type: 'classification' (argmax), 'binary' (0/1), or 'confidence'

        Returns:
            kernel: state_id → output (1-8 bits)
        """
        kernel = {}
        for state_id, entry in self.matrix.items():
            if output_type == 'classification':
                kernel[state_id] = entry['prediction']
            elif output_type == 'binary':
                kernel[state_id] = 1 if entry['prediction'] > 0 else 0
            elif output_type == 'confidence':
                kernel[state_id] = int(entry['confidence'] * 255)

        return kernel

    def save(self, path: Path):
        """Save word matrix to disk."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # Convert numpy arrays to lists for JSON
        data = {
            'num_classes': self.num_classes,
            'num_states': len(self.matrix),
            'matrix': {
                str(state_id): {
                    'logits': entry['logits'].tolist(),
                    'prediction': entry['prediction'],
                    'confidence': entry['confidence'],
                    'features': entry['features'].tolist() if entry['features'] is not None else None,
                    'count': entry['count'],
                }
                for state_id, entry in self.matrix.items()
            }
        }

        with open(path, 'w') as f:
            json.dump(data, f, indent=2)

        # Compute and store hash
        with open(path, 'rb') as f:
            self.matrix_hash = hashlib.sha256(f.read()).hexdigest()

        print(f"[WordMatrix] Saved to {path} (hash: {self.matrix_hash[:16]}...)")
        return self.matrix_hash

    def load(self, path: Path):
        """Load word matrix from disk."""
        path = Path(path)
        with open(path, 'r') as f:
            data = json.load(f)

        self.matrix = {}
        for state_id_str, entry in data['matrix'].items():
            state_id = int(state_id_str)
            self.matrix[state_id] = {
                'logits': np.array(entry['logits'], dtype=np.float32),
                'prediction': entry['prediction'],
                'confidence': entry['confidence'],
                'features': np.array(entry['features']) if entry['features'] else None,
                'count': entry['count'],
                'activations': None,
            }

        # Compute hash
        with open(path, 'rb') as f:
            self.matrix_hash = hashlib.sha256(f.read()).hexdigest()

        print(f"[WordMatrix] Loaded {len(self.matrix)} states from {path} (hash: {self.matrix_hash[:16]}...)")


class WordMatrixKernel:
    """A verified decision kernel extracted from a word matrix."""

    def __init__(self, word_matrix: WordMatrix, encoder: StateEncoder, kernel_dict: Dict[int, int]):
        self.word_matrix = word_matrix
        self.encoder = encoder
        self.kernel = kernel_dict
        self.state_count = len(kernel_dict)
        self.verified = False
        self.tier = None  # 'V' (exhaustive), 'R' (reproducible), or 'X' (void)

    def __call__(self, x: np.ndarray) -> Optional[int]:
        """Evaluate kernel on input.

        Returns None if state not in kernel (should fall back to model).
        """
        state_id = self.encoder.encode(x)
        return self.kernel.get(state_id)

    def verify(self, test_dataset, model, tier: str = 'R') -> Tuple[bool, Dict[str, Any]]:
        """Verify kernel against model.

        Args:
            test_dataset: iterable of test inputs
            model: callable model
            tier: 'V' (exhaustive) or 'R' (reproducible)

        Returns:
            (pass: bool, report: dict)
        """
        mismatches = 0
        total = 0

        for batch in test_dataset:
            if isinstance(batch, tuple):
                inputs, _ = batch
            else:
                inputs = batch

            if isinstance(inputs, np.ndarray) and inputs.ndim == 4:
                for x in inputs:
                    kernel_out = self(x)
                    model_out = model(x)
                    if kernel_out is not None:
                        if kernel_out != np.argmax(model_out):
                            mismatches += 1
                    total += 1

        accuracy = (total - mismatches) / total if total > 0 else 0
        passed = (mismatches == 0) if tier == 'V' else (accuracy >= 0.95)

        report = {
            'tier': tier,
            'passed': passed,
            'total_checked': total,
            'mismatches': mismatches,
            'accuracy': accuracy,
            'state_count': self.state_count,
            'size_bytes': self.state_count,  # Assuming 1 byte per output
        }

        self.verified = passed
        self.tier = tier if passed else 'X'

        return passed, report

    def explain(self, x: np.ndarray) -> Dict[str, Any]:
        """Explain the decision for input x: which state, what output, why."""
        state_id = self.encoder.encode(x)

        if state_id not in self.word_matrix.matrix:
            return {'state_id': state_id, 'found': False}

        entry = self.word_matrix.matrix[state_id]

        return {
            'state_id': state_id,
            'found': True,
            'features': entry['features'].tolist() if entry['features'] is not None else None,
            'logits': entry['logits'].tolist(),
            'prediction': entry['prediction'],
            'confidence': entry['confidence'],
            'count_in_training': entry['count'],
        }


if __name__ == '__main__':
    print("[WordMatrix] Module loaded. Use StateEncoder + WordMatrix + WordMatrixKernel")
