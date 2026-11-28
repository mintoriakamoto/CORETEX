# Evaluation Methodology — DNP3 Intrusion Detector

*Version 1.0 — 2026-11-28*

---

## 1. Dataset

**Zenodo 7348493**: "DNP3 Intrusion Detection Dataset"
Authors: Radoglou-Grammatikis et al.
License: Creative Commons Attribution 4.0 (CC-BY 4.0)
URL: https://zenodo.org/record/7348493

The dataset contains pre-extracted, flow-level features from DNP3 (Distributed Network Protocol 3)
network traffic. Nine traffic classes are present: one benign class (NORMAL) and eight attack classes
(COLD_RESTART, DISABLE_UNSOLICITED, DNP3_ENUMERATE, DNP3_INFO, INIT_DATA, REPLAY, STOP_APP, WARM_RESTART).
The dataset ships as pre-balanced, pre-split CSV files for training and testing; the evaluation below
uses both the pre-split methodology (single-split run) and a merged 5-fold cross-validation.

**Label encoding:** NORMAL → 0 (benign), all 8 attack classes → 1 (attack). Binary classification.

---

## 2. Features Used

The following metadata and identifier columns are dropped before modelling:

```
Unnamed: 0.1, Unnamed: 0, flow ID, source IP, destination IP,
source port, destination port, protocol, date,
frameSrc, frameDst, firstPacketDIR, Label
```

All remaining columns (90 features after dropping) are used. No feature selection was performed
at any stage of the pipeline. Object-typed columns are encoded as integer category codes.
Infinite values are replaced with NaN; NaN values are filled with the per-column median computed
on the training split only (to avoid leakage).

**Explicit statement: No feature selection or hyperparameter tuning was performed after observing
test set labels.**

---

## 3. Single-Split Evaluation (dnp3_detector.py)

The dataset ships with separate training and testing CSV files
(`Custom_DNP3_Parser_Training_Balanced.csv` and `Custom_DNP3_Parser_Testing_Balanced.csv`).
These files are used as-is — there is no additional row-shuffle or re-split.

| Split  | Rows  | Attack fraction |
|--------|-------|-----------------|
| Train  | 4,194 | 0.889           |
| Test   | 1,800 | 0.889           |

The quantizer (bin boundaries) is fit on the training rows only. The compiled kernel is evaluated
on the test rows.

**Pipeline:** `Quantizer.fit(X_train)` → `IntForest(n_trees=32, max_depth=6, seed=0)` →
`render_c` → `CompiledKernel` → `Gate(min_margin=2, verified=(mismatches==0))`

**Results (single split):**

| Metric | Value |
|---|---|
| Majority baseline accuracy | 88.89% |
| Spec (float) accuracy | 99.11% |
| Compiled accuracy | 99.11% |
| Beats baseline by | +10.22 pp |
| Kernel mismatches on train | 0 |
| Gate served | 1,793 / 1,800 (99.6%) |
| Gate accuracy on served | 99.11% |

---

## 4. Per-Class Compiled Accuracy (Single Split)

Source: `grid/dnp3_results.json` → `per_class_compiled_acc`

| Class | n (test) | Compiled accuracy |
|---|---|---|
| COLD_RESTART | 200 | 100.00% |
| DISABLE_UNSOLICITED | 200 | 100.00% |
| DNP3_ENUMERATE | 200 | 100.00% |
| DNP3_INFO | 200 | 100.00% |
| INIT_DATA | 200 | 98.00% |
| NORMAL | 200 | 95.50% |
| REPLAY | 200 | 100.00% |
| STOP_APP | 200 | 98.50% |
| WARM_RESTART | 200 | 100.00% |

The two classes with below-100% accuracy are NORMAL (the benign class, 4.5% false-positive rate)
and INIT_DATA (2% miss rate).

---

## 5. 5-Fold Cross-Validation (dnp3_cv.py)

To assess robustness beyond the pre-defined train/test split, the full dataset (train + test CSVs
concatenated, 5,994 rows) is split using `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`.

For each fold:
- The quantizer is fit on that fold's training rows only.
- The same pipeline is run: `IntForest(n_trees=32, max_depth=6, seed=0)` → `CompiledKernel`.
- Compiled accuracy and majority-baseline accuracy are recorded for the fold's test rows.
- Kernel mismatches are counted on the fold's training rows.

**Results:**

| Fold | Train rows | Test rows | Compiled acc | Majority acc | Delta | Mismatches |
|---|---|---|---|---|---|---|
| 1 | 4,795 | 1,199 | 99.00% | 88.91% | +10.09 pp | 0 |
| 2 | 4,795 | 1,199 | 99.08% | 88.91% | +10.18 pp | 0 |
| 3 | 4,796 | 1,198 | 99.17% | 88.91% | +10.26 pp | 0 |
| 4 | 4,796 | 1,198 | 99.08% | 88.82% | +10.26 pp | 0 |
| 5 | 4,796 | 1,198 | 99.25% | 88.90% | +10.35 pp | 0 |

**Summary:**

```
5-FOLD CV: compiled 0.9912 ± 0.0009 vs majority 0.8889 ± 0.0004
```

All five folds yield 0 kernel mismatches (spec = compiled on training data, every fold).
Results are consistent across folds (std 0.09 pp), indicating the single-split result is not
a lucky split artifact.

Source: `grid/dnp3_cv_results.json`

---

## 6. Limitations

1. **Flow-level pre-extracted features, not raw pcap.** The dataset ships as CSV feature vectors
   extracted from DNP3 flows. The detector operates on these features, not on raw packet capture.
   Accuracy figures do not translate directly to a deployment that must perform its own feature
   extraction from raw traffic.

2. **Balanced dataset.** The CSVs are pre-balanced (200 test rows per class). Attack frequency
   in real DNP3 traffic is likely far lower than 88.9%; the false-positive rate against benign
   traffic (here: 4.5% on the NORMAL class) would dominate operational precision.

3. **Single lab-generated dataset.** The attacks were generated in a controlled testbed. Accuracy
   on attacks from a different toolset or environment is unknown.

4. **Binary label.** All 8 attack types are collapsed to a single "attack" label. The per-class
   results show the forest can implicitly separate attack classes from benign, but the model is
   not trained as a multi-class classifier.

5. **Static hyperparameters.** n_trees=32, max_depth=6, seed=0 were selected before observing
   test labels and held fixed for both the single-split and CV runs. No tuning was performed.
