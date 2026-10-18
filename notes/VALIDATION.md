# Validation: 99.98% accuracy with garbage coefficients

The check the five transcripts never ran. `bench/validate_model.py`, CPU only.

```
case                    state                              tripwire   acc     verdict
well-specified data     fitted=True  converged=True       max|w|=  7.32  0.8274  ok
quasi-separable data    fitted=True  converged=False      max|w|=191.11  0.9998  DIVERGED
```

**The quasi-separable case scores 0.9998 — 99.98% accuracy — with coefficients that are
garbage.** Exactly what `engine/model.py` documents:

> *"Quasi-separable data sends IRLS weights to ±180 and keeps climbing; the loop never reaches
> tol, so `fitted` is True and the coefficients are garbage that still scores high accuracy
> (0.9417 on xander's holdout)."*

Measured here: **±191 and 0.9998.** The documentation was right, and now it is demonstrated.

---

## Why this is the most important check in the project

Every number in the transcripts is a throughput number. Throughput cannot be wrong — you
either processed the rows or you did not.

**Accuracy can be catastrophically wrong while looking perfect.** This run is the proof: 99.98%
on a model whose coefficients have diverged to ±191.

So the validation order is not negotiable:

1. `fitted` — was `Model.fit()` ever called on real outcomes?
2. `converged` — did IRLS reach tolerance, or did it run out of iterations while climbing?
3. `max_abs_weight` — above ~10, the fit diverged and accuracy is noise
4. **only then** look at accuracy
5. **and** compare against a trivial baseline (4-parameter logistic regression)

`fitted=True` is not enough. `converged=False` with `max|w|=191` reports `fitted=True`.

---

## The three-state table

| state | meaning |
|---|---|
| `fitted=False` | coefficients are hand-chosen guesses — the default `Model()` |
| `fitted=True, converged=True, max|w|<10` | **trustworthy** |
| `fitted=True, converged=False, max|w|>10` | **diverged — accuracy is meaningless** |

The third state is the dangerous one, because it looks like the second.

---

## What to run before publishing anything

```
cd /home/nitro/coretex && python3 bench/validate_model.py
```

Two seconds, no GPU, no contention. It either shows `max|w|` under 10 — in which case the
accuracy claim means something — or it shows the divergence, in which case the claim has to be
withdrawn until the data is fixed.

**This is the one gate that should have come before every benchmark in the project.**
