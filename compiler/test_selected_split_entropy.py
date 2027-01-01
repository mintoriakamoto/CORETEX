"""Recheck child entropy on the published two-feature decision export."""
from pathlib import Path
import unittest

import numpy as np

from .decision_compiler import DecisionCompiler


class SelectedSplitEntropyTest(unittest.TestCase):
    def test_children_use_their_own_labels(self):
        path = Path(__file__).resolve().parents[1] / "demo/accuracy/rule_k2_bc.txt"
        with path.open(encoding="ascii") as stream:
            stream.readline()
            count = int(stream.readline())
            examples = np.loadtxt(stream, dtype=np.int64, max_rows=count)
        x, y = examples[:, :2], examples[:, 2]
        compiler = DecisionCompiler(max_depth=2, selected_split_entropy=True)
        compiler.fit(x, y)
        root, left, right = compiler.boundaries
        below = x[:, root.feature_idx] < root.threshold
        for child, labels in ((left, y[below]), (right, y[~below])):
            self.assertEqual(child.samples_left + child.samples_right, len(labels))
            rates = np.bincount(labels) / len(labels)
            self.assertAlmostEqual(child.entropy_before, -sum(rates * np.log2(rates + 1e-10)))
