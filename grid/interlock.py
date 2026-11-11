"""Compiled grid-attack interlock: integer forest spec, C kernel generation, and gate.

Pipeline: float PMU/relay features -> 12-bit integers (ranges fit on training data)
-> hard-vote forest of integer-threshold trees (the spec) -> generated C kernel.
The gate serves a kernel verdict only for in-range inputs with a sufficient vote
margin, and refuses to serve at all if the kernel disagrees with the spec.
"""
from __future__ import annotations

import ctypes
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier

from grid.signed_log import DecisionLog

QUANT_BITS = 12
QUANT_MAX = (1 << QUANT_BITS) - 1

NATURAL_SCENARIOS = frozenset({1, 2, 3, 4, 5, 6, 13, 14})
NORMAL_SCENARIO = 41
ATTACK_FAMILIES: dict[str, frozenset[int]] = {
    "data_injection_7_12": frozenset(range(7, 13)),
    "remote_trip_injection_15_20": frozenset(range(15, 21)),
    "relay_setting_change_21_30": frozenset(range(21, 31)),
    "attack_scenarios_35_40": frozenset(range(35, 41)),
}
CLASS_NAMES = {"binary": ["not_attack", "attack"], "triple": ["normal", "natural", "attack"]}


class VerificationError(RuntimeError):
    """The compiled kernel disagrees with its spec; the gate refuses to serve."""


# ---------------------------------------------------------------- data

def load_dataset(data_dir: Path) -> pd.DataFrame:
    """Load data1..15.csv with a `file` column; non-finite values become NaN."""
    frames = []
    for i in range(1, 16):
        frames.append(pd.read_csv(data_dir / f"data{i}.csv").assign(file=i))
    data = pd.concat(frames, ignore_index=True)
    data = data.replace([np.inf, -np.inf], np.nan)
    data["scenario"] = data.pop("marker").astype(int)
    return data


def feature_columns(data: pd.DataFrame) -> list[str]:
    return [c for c in data.columns if c not in ("file", "scenario")]


def labels_for(scenarios: np.ndarray, scheme: str) -> np.ndarray:
    """Map scenario numbers to class ids for the 'binary' or 'triple' scheme."""
    is_natural = np.isin(scenarios, list(NATURAL_SCENARIOS))
    is_normal = scenarios == NORMAL_SCENARIO
    is_attack = ~(is_natural | is_normal)
    if scheme == "binary":
        return is_attack.astype(np.int32)
    if scheme == "triple":
        return np.where(is_normal, 0, np.where(is_natural, 1, 2)).astype(np.int32)
    raise ValueError(f"unknown label scheme: {scheme}")


# ---------------------------------------------------------------- quantizer

@dataclass(frozen=True)
class Quantizer:
    """Linear map of each feature's training range [lo, hi] onto 0..QUANT_MAX."""
    lo: np.ndarray
    hi: np.ndarray

    @classmethod
    def fit(cls, features: np.ndarray) -> "Quantizer":
        lo = np.nanmin(features, axis=0)
        hi = np.nanmax(features, axis=0)
        lo = np.where(np.isfinite(lo), lo, 0.0)
        hi = np.where(np.isfinite(hi) & (hi > lo), hi, lo + 1.0)
        return cls(lo=lo, hi=hi)

    def in_range(self, features: np.ndarray) -> np.ndarray:
        """True per row when every feature is finite and inside the training range."""
        finite = np.isfinite(features).all(axis=1)
        inside = ((features >= self.lo) & (features <= self.hi)).all(axis=1)
        return finite & inside

    def transform(self, features: np.ndarray) -> np.ndarray:
        clean = np.where(np.isfinite(features), features, self.lo)
        scaled = (clean - self.lo) / (self.hi - self.lo) * QUANT_MAX
        return np.clip(np.rint(scaled), 0, QUANT_MAX).astype(np.int32)


# ---------------------------------------------------------------- integer forest spec

@dataclass(frozen=True)
class IntForest:
    """Flattened hard-vote forest. Internal node: go left iff x[feature] <= threshold."""
    feature: np.ndarray      # int32, -1 at leaves
    threshold: np.ndarray    # int32
    left: np.ndarray         # int32 absolute node index
    right: np.ndarray        # int32
    leaf_class: np.ndarray   # int32 at leaves, -1 elsewhere
    roots: np.ndarray        # int32 root index per tree
    n_classes: int


def train_int_forest(x_int: np.ndarray, y: np.ndarray, n_classes: int, *,
                     n_trees: int, max_depth: int, seed: int) -> IntForest:
    """Bagged trees on integer features, flattened into integer arrays."""
    rng = np.random.default_rng(seed)
    parts = {k: [] for k in ("feature", "threshold", "left", "right", "leaf_class")}
    roots, offset = [], 0
    for _ in range(n_trees):
        sample = rng.integers(0, len(y), len(y))
        tree = DecisionTreeClassifier(max_depth=max_depth, max_features="sqrt",
                                      random_state=int(rng.integers(1 << 31)))
        tree.fit(x_int[sample], y[sample])
        _append_tree(tree, n_classes, offset, parts)
        roots.append(offset)
        offset += tree.tree_.node_count
    arrays = {k: np.concatenate(v).astype(np.int32) for k, v in parts.items()}
    return IntForest(roots=np.array(roots, dtype=np.int32), n_classes=n_classes, **arrays)


def _append_tree(tree: DecisionTreeClassifier, n_classes: int, offset: int,
                 parts: dict[str, list]) -> None:
    t = tree.tree_
    is_leaf = t.children_left == -1
    # sklearn thresholds on integer data are half-integers; x <= k + 0.5 iff x <= k.
    parts["feature"].append(np.where(is_leaf, -1, t.feature))
    parts["threshold"].append(np.where(is_leaf, 0, np.floor(t.threshold)))
    parts["left"].append(np.where(is_leaf, -1, t.children_left + offset))
    parts["right"].append(np.where(is_leaf, -1, t.children_right + offset))
    local_classes = tree.classes_[np.argmax(t.value[:, 0, :], axis=1)]
    parts["leaf_class"].append(np.where(is_leaf, local_classes, -1))
    assert n_classes >= len(tree.classes_)


def spec_votes(forest: IntForest, x_int: np.ndarray) -> np.ndarray:
    """Reference evaluation: per-row vote counts, shape (rows, n_classes)."""
    rows = np.arange(len(x_int))
    votes = np.zeros((len(x_int), forest.n_classes), dtype=np.int32)
    for root in forest.roots:
        node = np.full(len(x_int), root, dtype=np.int32)
        while True:
            internal = forest.feature[node] >= 0
            if not internal.any():
                break
            feat = forest.feature[node]
            go_left = x_int[rows, np.maximum(feat, 0)] <= forest.threshold[node]
            step = np.where(go_left, forest.left[node], forest.right[node])
            node = np.where(internal, step, node)
        np.add.at(votes, (rows, forest.leaf_class[node]), 1)
    return votes


def decide_from_votes(votes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Verdict = argmax votes (ties -> lowest class id); margin = top minus runner-up."""
    verdict = np.argmax(votes, axis=1).astype(np.int32)
    ordered = np.sort(votes, axis=1)
    margin = ordered[:, -1] - ordered[:, -2]
    return verdict, margin.astype(np.int32)


# ---------------------------------------------------------------- C kernel

C_TEMPLATE = r"""
#include <stdint.h>
#include <time.h>
#define N_NODES {n_nodes}
#define N_TREES {n_trees}
#define N_CLASSES {n_classes}
#define N_FEATURES {n_features}
static const int16_t FEAT[N_NODES] = {{{feature}}};
static const int16_t THR[N_NODES] = {{{threshold}}};
static const int32_t LEFT[N_NODES] = {{{left}}};
static const int32_t RIGHT[N_NODES] = {{{right}}};
static const int8_t LEAF[N_NODES] = {{{leaf}}};
static const int32_t ROOT[N_TREES] = {{{roots}}};

/* One decision. x: N_FEATURES 12-bit integers. Writes votes; returns verdict. */
static inline int decide_one(const int16_t *x, int32_t *votes) {{
    for (int c = 0; c < N_CLASSES; c++) votes[c] = 0;
    for (int t = 0; t < N_TREES; t++) {{
        int32_t n = ROOT[t];
        while (FEAT[n] >= 0) n = (x[FEAT[n]] <= THR[n]) ? LEFT[n] : RIGHT[n];
        votes[LEAF[n]]++;
    }}
    int best = 0;
    for (int c = 1; c < N_CLASSES; c++) if (votes[c] > votes[best]) best = c;
    return best;
}}

void decide_batch(const int16_t *x, int64_t rows, int32_t *verdict, int32_t *votes) {{
    for (int64_t i = 0; i < rows; i++)
        verdict[i] = decide_one(x + i * N_FEATURES, votes + i * N_CLASSES);
}}

/* Times each decision individually; writes nanoseconds per row into ns_out. */
void time_each(const int16_t *x, int64_t rows, int64_t *ns_out, int32_t *sink) {{
    int32_t votes[N_CLASSES];
    struct timespec a, b;
    for (int64_t i = 0; i < rows; i++) {{
        clock_gettime(CLOCK_MONOTONIC, &a);
        *sink += decide_one(x + i * N_FEATURES, votes);
        clock_gettime(CLOCK_MONOTONIC, &b);
        ns_out[i] = (b.tv_sec - a.tv_sec) * 1000000000LL + (b.tv_nsec - a.tv_nsec);
    }}
}}

/* Empty-body timer overhead, same loop shape. */
void time_overhead(int64_t rows, int64_t *ns_out) {{
    struct timespec a, b;
    for (int64_t i = 0; i < rows; i++) {{
        clock_gettime(CLOCK_MONOTONIC, &a);
        clock_gettime(CLOCK_MONOTONIC, &b);
        ns_out[i] = (b.tv_sec - a.tv_sec) * 1000000000LL + (b.tv_nsec - a.tv_nsec);
    }}
}}
"""


def render_c(forest: IntForest, n_features: int) -> str:
    def join(values: np.ndarray) -> str:
        return ",".join(str(int(v)) for v in values)
    return C_TEMPLATE.format(
        n_nodes=len(forest.feature), n_trees=len(forest.roots),
        n_classes=forest.n_classes, n_features=n_features,
        feature=join(forest.feature), threshold=join(forest.threshold),
        left=join(forest.left), right=join(forest.right),
        leaf=join(np.maximum(forest.leaf_class, 0)), roots=join(forest.roots))


class CompiledKernel:
    """Builds the generated C into a shared library and calls it via ctypes."""

    def __init__(self, source: str, n_features: int, n_classes: int,
                 build_dir: Path | None = None) -> None:
        self.n_features, self.n_classes = n_features, n_classes
        out = Path(build_dir or tempfile.mkdtemp(prefix="grid_kernel_"))
        out.mkdir(parents=True, exist_ok=True)
        c_path, so_path = out / "grid_kernel.c", out / "grid_kernel.so"
        c_path.write_text(source)
        subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC",
                        str(c_path), "-o", str(so_path)], check=True)
        self.c_path = c_path
        self._lib = ctypes.CDLL(str(so_path))

    def _as_input(self, x_int: np.ndarray) -> np.ndarray:
        x = np.ascontiguousarray(x_int, dtype=np.int16)
        if x.ndim != 2 or x.shape[1] != self.n_features:
            raise ValueError(f"expected (rows, {self.n_features}) input, got {x.shape}")
        return x

    def decide(self, x_int: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        x = self._as_input(x_int)
        verdict = np.zeros(len(x), dtype=np.int32)
        votes = np.zeros((len(x), self.n_classes), dtype=np.int32)
        self._lib.decide_batch(_ptr(x), ctypes.c_int64(len(x)), _ptr(verdict), _ptr(votes))
        return verdict, votes

    def time_each_ns(self, x_int: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        x = self._as_input(x_int)
        ns = np.zeros(len(x), dtype=np.int64)
        overhead = np.zeros(len(x), dtype=np.int64)
        sink = np.zeros(1, dtype=np.int32)
        self._lib.time_overhead(ctypes.c_int64(len(x)), _ptr(overhead))
        self._lib.time_each(_ptr(x), ctypes.c_int64(len(x)), _ptr(ns), _ptr(sink))
        return ns, overhead


def _ptr(array: np.ndarray) -> ctypes.c_void_p:
    return ctypes.c_void_p(array.ctypes.data)


# ---------------------------------------------------------------- gate

def count_mismatches(kernel: CompiledKernel, forest: IntForest, x_int: np.ndarray) -> int:
    """Rows where the kernel's votes differ from the spec's votes."""
    _, kernel_votes = kernel.decide(x_int)
    return int((kernel_votes != spec_votes(forest, x_int)).any(axis=1).sum())


@dataclass
class Gate:
    """Serves kernel verdicts only after verification, only for in-domain, confident rows.

    Every decision served is appended to a hash-chained Ed25519-signed log so decisions
    are auditable after the fact.  Pass ``private_key_bytes`` to enable logging; omit it
    (or pass None) to run without a log (useful in tests and benchmarks).
    """
    kernel: CompiledKernel
    quantizer: Quantizer
    min_margin: int
    verified: bool = False

    def __post_init__(self) -> None:
        self._log: DecisionLog | None = None

    def enable_log(self, private_key_bytes: bytes) -> None:
        """Attach a signed decision log.  Call before the first serve()."""
        self._log = DecisionLog(private_key_bytes)

    def verify(self, forest: IntForest, x_int: np.ndarray) -> int:
        mismatches = count_mismatches(self.kernel, forest, x_int)
        self.verified = mismatches == 0
        return mismatches

    def serve(self, features: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Returns (verdict, served_mask). Unserved rows must go to the fallback.

        Each served row is appended to the signed log (if one is attached).
        """
        if not self.verified:
            raise VerificationError("kernel not verified against spec; refusing to serve")
        verdict, votes = self.kernel.decide(self.quantizer.transform(features))
        _, margin = decide_from_votes(votes)
        served = self.quantizer.in_range(features) & (margin >= self.min_margin)

        if self._log is not None:
            for i, (v, m, s) in enumerate(
                zip(verdict.tolist(), margin.tolist(), served.tolist())
            ):
                self._log.append(verdict=int(v), margin=int(m), served=bool(s), row_index=i)

        return verdict, served

    @property
    def log(self) -> DecisionLog | None:
        """The attached decision log, or None if logging is disabled."""
        return self._log
