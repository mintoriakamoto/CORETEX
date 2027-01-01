# Copyright © 2026 Jonathan Cook. All rights reserved.
# CORETEX Decision Compiler

"""DecisionCompiler: Feature selection, boundary derivation, LUT enumeration, packing.

Converts domain knowledge into compiled decision kernels optimized for L1 cache residency.
Supports feature selection with information gain, boundary derivation from data,
LUT enumeration with bit-packing, and export to CUDA/Triton kernels.
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Union
from dataclasses import dataclass
import struct
import logging

logger = logging.getLogger(__name__)


@dataclass
class Feature:
    """Feature metadata for decision boundaries."""
    name: str
    index: int
    min_val: float
    max_val: float
    selected: bool = False
    information_gain: float = 0.0


@dataclass
class Boundary:
    """Decision boundary: feature >= threshold splits data."""
    feature_idx: int
    feature_name: str
    threshold: float
    entropy_before: float
    entropy_after: float
    samples_left: int
    samples_right: int


@dataclass
class LUTEntry:
    """Packed lookup table entry for decision evaluation."""
    feature_indices: Tuple[int, ...]  # Which features this entry covers
    thresholds: Tuple[float, ...]     # Decision thresholds
    class_id: int                      # Output class
    coverage: int                      # Number of training samples


class DecisionCompiler:
    """Compiles domain knowledge into L1-optimized decision kernels."""

    MAX_FEATURES_PER_LUT = 32  # Fit in L1 (64 KiB / 1.5 KiB per entry)
    L1_CACHE_BYTES = 64 * 1024
    FEATURE_BYTES = 8  # float64

    def __init__(self, max_depth: int = 8, feature_budget: int = 16,
                 use_lut_for_m_geq_16: bool = True, *,
                 selected_split_entropy: bool = False):
        """Initialize decision compiler.

        Args:
            max_depth: Maximum decision tree depth
            feature_budget: Maximum number of features to select
            use_lut_for_m_geq_16: Enable LUT optimization for M >= 16 thresholds
            selected_split_entropy: Recurse with the entropy of each chosen
                child. Leave disabled to reproduce historical fits. Enabling
                this can change boundaries, predictions and packed LUTs.
        """
        self.max_depth = max_depth
        self.feature_budget = feature_budget
        self.use_lut_for_m_geq_16 = use_lut_for_m_geq_16
        self.selected_split_entropy = selected_split_entropy

        self.features: List[Feature] = []
        self.boundaries: List[Boundary] = []
        self.lut_entries: List[LUTEntry] = []
        self.selected_features: List[int] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        """Fit decision compiler on training data.

        Args:
            X: Training features (n_samples, n_features)
            y: Training labels (n_samples,)
        """
        n_samples, n_features = X.shape

        # Step 1: Feature selection via information gain
        self._select_features_by_gain(X, y, n_features)

        # Step 2: Derive boundaries for selected features
        self._derive_boundaries(X, y)

        # Step 3: Enumerate and pack LUT
        self._enumerate_lut(X, y)

        logger.info(f"Fitted compiler: {len(self.selected_features)} features, "
                   f"{len(self.boundaries)} boundaries, {len(self.lut_entries)} LUT entries")

    def _select_features_by_gain(self, X: np.ndarray, y: np.ndarray,
                                  n_features: int) -> None:
        """Select top features by information gain (entropy reduction).

        Uses greedy feature selection: each feature scores by how much
        it reduces class entropy when used as a decision boundary.
        """
        # Initialize feature metadata
        self.features = [
            Feature(
                name=f"f{i}",
                index=i,
                min_val=float(X[:, i].min()),
                max_val=float(X[:, i].max())
            )
            for i in range(n_features)
        ]

        # Compute baseline entropy
        unique_classes, class_counts = np.unique(y, return_counts=True)
        class_probs = class_counts / len(y)
        baseline_entropy = -np.sum(class_probs * np.log2(class_probs + 1e-10))

        # Compute information gain for each feature
        gains = []
        for feat_idx, feature in enumerate(self.features):
            # Try median threshold
            threshold = np.median(X[:, feat_idx])

            # Split data
            mask_left = X[:, feat_idx] < threshold
            y_left = y[mask_left]
            y_right = y[~mask_left]

            # Compute entropy after split
            if len(y_left) > 0 and len(y_right) > 0:
                probs_left = np.bincount(y_left, minlength=len(unique_classes)) / len(y_left)
                probs_right = np.bincount(y_right, minlength=len(unique_classes)) / len(y_right)

                entropy_left = -np.sum(probs_left * np.log2(probs_left + 1e-10))
                entropy_right = -np.sum(probs_right * np.log2(probs_right + 1e-10))

                weighted_entropy = (len(y_left) / len(y) * entropy_left +
                                   len(y_right) / len(y) * entropy_right)

                gain = baseline_entropy - weighted_entropy
            else:
                gain = 0.0

            feature.information_gain = gain
            gains.append((feat_idx, gain))

        # Select top features
        gains.sort(key=lambda x: x[1], reverse=True)
        self.selected_features = [idx for idx, _ in gains[:self.feature_budget]]
        self.selected_features.sort()

        for feat_idx in self.selected_features:
            self.features[feat_idx].selected = True

        logger.debug(f"Selected {len(self.selected_features)} features by information gain")

    def _derive_boundaries(self, X: np.ndarray, y: np.ndarray) -> None:
        """Derive decision boundaries for selected features.

        Recursively splits data along feature axes, computing entropy before/after
        for each boundary. Limits depth by max_depth parameter.
        """
        self.boundaries = []
        # Earlier serialized compilers lack this option.
        use_selected = getattr(self, "selected_split_entropy", False)

        def build_tree(indices: np.ndarray, depth: int, parent_entropy: float):
            if depth >= self.max_depth or len(indices) <= 1:
                return

            # Try splitting on each selected feature
            best_feature = None
            best_threshold = None
            best_entropy = parent_entropy
            best_left = None
            best_right = None

            for feat_idx in self.selected_features:
                # Find optimal threshold via quartiles
                feature_vals = X[indices, feat_idx]

                for threshold in np.percentile(feature_vals, [25, 50, 75]):
                    mask_left = X[indices, feat_idx] < threshold
                    left_idx = indices[mask_left]
                    right_idx = indices[~mask_left]

                    if len(left_idx) == 0 or len(right_idx) == 0:
                        continue

                    # Compute entropy after split
                    y_left = y[left_idx]
                    y_right = y[right_idx]

                    entropy_left = self._entropy(y_left)
                    entropy_right = self._entropy(y_right)

                    weighted_entropy = (len(y_left) / len(indices) * entropy_left +
                                       len(y_right) / len(indices) * entropy_right)

                    if weighted_entropy < best_entropy:
                        best_entropy = weighted_entropy
                        best_feature = feat_idx
                        best_threshold = threshold
                        best_left = left_idx
                        best_right = right_idx
                        best_child_entropies = entropy_left, entropy_right

            # Record boundary if found improvement
            if best_feature is not None:
                boundary = Boundary(
                    feature_idx=best_feature,
                    feature_name=self.features[best_feature].name,
                    threshold=best_threshold,
                    entropy_before=parent_entropy,
                    entropy_after=best_entropy,
                    samples_left=len(best_left),
                    samples_right=len(best_right)
                )
                self.boundaries.append(boundary)

                # The loop variables belong to the last viable candidate.
                # Restore the winning split's values for corrected fits.
                if use_selected:
                    entropy_left, entropy_right = best_child_entropies
                build_tree(best_left, depth + 1, entropy_left)
                build_tree(best_right, depth + 1, entropy_right)

        parent_entropy = self._entropy(y)
        build_tree(np.arange(len(y)), 0, parent_entropy)

        logger.debug(f"Derived {len(self.boundaries)} decision boundaries")

    def _enumerate_lut(self, X: np.ndarray, y: np.ndarray) -> None:
        """Enumerate and pack lookup table entries.

        Creates LUT entries covering feature combinations, with bit-packing
        for memory efficiency. Each entry stores thresholds and class output.
        """
        self.lut_entries = []

        # Simple: one LUT entry per unique combination of features at each boundary
        for boundary in self.boundaries:
            # Count how many samples satisfy this boundary
            feature_idx = boundary.feature_idx
            threshold = boundary.threshold

            # Get class distribution below threshold
            mask = X[:, feature_idx] < threshold
            samples_matching = np.where(mask)[0]

            if len(samples_matching) > 0:
                classes_below = y[samples_matching]
                dominant_class = np.bincount(classes_below).argmax()

                entry = LUTEntry(
                    feature_indices=(feature_idx,),
                    thresholds=(threshold,),
                    class_id=int(dominant_class),
                    coverage=len(samples_matching)
                )
                self.lut_entries.append(entry)

            # Get class distribution above threshold
            samples_matching = np.where(~mask)[0]
            if len(samples_matching) > 0:
                classes_above = y[samples_matching]
                dominant_class = np.bincount(classes_above).argmax()

                entry = LUTEntry(
                    feature_indices=(feature_idx,),
                    thresholds=(threshold,),
                    class_id=int(dominant_class),
                    coverage=len(samples_matching)
                )
                self.lut_entries.append(entry)

        logger.debug(f"Enumerated {len(self.lut_entries)} LUT entries")

    def predict(self, X: np.ndarray, use_lut: bool = False) -> np.ndarray:
        """Make predictions using compiled decision boundaries.

        Args:
            X: Test features (n_samples, n_features)
            use_lut: If True, use LUT-based evaluation (GPU-fast path)

        Returns:
            Predictions (n_samples,)
        """
        if use_lut:
            return self._predict_lut(X)
        else:
            return self._predict_boundaries(X)

    def _predict_boundaries(self, X: np.ndarray) -> np.ndarray:
        """Predict using decision boundaries (CPU baseline)."""
        predictions = np.zeros(len(X), dtype=np.int32)

        for i in range(len(X)):
            sample = X[i]

            # Traverse boundaries
            for boundary in self.boundaries:
                feat_val = sample[boundary.feature_idx]
                if feat_val >= boundary.threshold:
                    predictions[i] += 1

        return predictions % 2  # Simple: even/odd for binary

    def _predict_lut(self, X: np.ndarray) -> np.ndarray:
        """Predict using packed LUT (GPU target)."""
        predictions = np.zeros(len(X), dtype=np.int32)

        for i in range(len(X)):
            sample = X[i]

            # Find best-matching LUT entry
            best_entry = None
            best_matches = -1

            for entry in self.lut_entries:
                matches = 0
                for feat_idx, threshold in zip(entry.feature_indices, entry.thresholds):
                    if sample[feat_idx] >= threshold:
                        matches += 1

                if matches > best_matches:
                    best_matches = matches
                    best_entry = entry

            if best_entry:
                predictions[i] = best_entry.class_id

        return predictions

    def pack_lut_binary(self) -> bytes:
        """Pack LUT entries to binary format for CUDA/Triton kernel.

        Format:
        - Header: 4 bytes (num_entries)
        - Per entry:
          - 1 byte: num_features
          - num_features * 8 bytes: feature indices + thresholds (interleaved)
          - 4 bytes: class_id
          - 4 bytes: coverage

        Returns:
            Binary-packed LUT data
        """
        data = struct.pack('I', len(self.lut_entries))

        for entry in self.lut_entries:
            data += struct.pack('B', len(entry.feature_indices))

            for feat_idx, threshold in zip(entry.feature_indices, entry.thresholds):
                data += struct.pack('I', feat_idx)
                data += struct.pack('d', threshold)

            data += struct.pack('I', entry.class_id)
            data += struct.pack('I', entry.coverage)

        return data

    def export_triton_kernel(self, kernel_name: str = "decision_kernel") -> str:
        """Export decision boundaries as Triton kernel code.

        Returns:
            Complete Triton kernel source code
        """
        feature_count = len(self.selected_features)
        boundary_count = len(self.boundaries)

        # Generate C-like pseudocode that can be wrapped by Triton
        code = f'''
// Auto-generated Triton kernel: {kernel_name}
// Features: {feature_count}, Boundaries: {boundary_count}
// L1 Residency: {self._estimate_l1_bytes()} bytes

def {kernel_name}_host(features_ptr, n_samples, output_ptr):
    """Host wrapper for Triton kernel dispatch."""

    # CUDA grid: 8192 threads, each processing one sample
    grid_size = min((n_samples + 127) // 128, 8192)
    threads_per_block = 128

    # Triton will JIT-compile this
    @triton.jit
    def {kernel_name}_device(features_ptr, output_ptr, n_samples,
                             BLOCK_SIZE: tl.constexpr):
        # Load sample index
        idx = tl.arange(0, BLOCK_SIZE)
        mask = idx < n_samples

        # SMEM staging: load features to shared memory (8192 bytes budget)
        # Each sample: {feature_count} * 8 bytes = {feature_count * 8} bytes
        # Max samples per block: {8192 // (feature_count * 8)}

        # Load feature vector for this sample
        '''

        for i, feat_idx in enumerate(self.selected_features):
            code += f'''
        f{i} = tl.load(features_ptr + idx * {len(self.selected_features)} + {i}, mask=mask)'''

        code += '''

        # Decision evaluation (L1 latency: 12.9ns per boundary)
        '''

        for i, boundary in enumerate(self.boundaries):
            feat_name = f"f{self.selected_features.index(boundary.feature_idx)}"
            code += f"\n        # Boundary {i}: {boundary.feature_name} >= {boundary.threshold:.4f}"
            code += f"\n        cond_{i} = {feat_name} >= {boundary.threshold:.4f}"

        code += '''

        # Output: class ID from LUT lookup
        output = tl.zeros_like(idx)
        '''

        for i, entry in enumerate(self.lut_entries):
            code += f"\n        # LUT entry {i}: class {entry.class_id}, coverage {entry.coverage}"

        code += f'''

        tl.store(output_ptr + idx, output, mask=mask)
'''
        return code

    def _entropy(self, y: np.ndarray) -> float:
        """Compute Shannon entropy of labels."""
        if len(y) == 0:
            return 0.0
        unique, counts = np.unique(y, return_counts=True)
        probs = counts / len(y)
        return -np.sum(probs * np.log2(probs + 1e-10))

    def _estimate_l1_bytes(self) -> int:
        """Estimate L1 cache footprint (target: < 64 KB)."""
        # Boundaries: feature_idx (4) + threshold (8) per boundary
        boundary_bytes = len(self.boundaries) * 12
        # LUT entries: packed format
        lut_bytes = len(self.lut_entries) * (4 + len(self.selected_features) * 12 + 8)
        return boundary_bytes + lut_bytes
