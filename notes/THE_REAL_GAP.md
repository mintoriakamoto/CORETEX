# The wall the transcripts walked past: your own code already says the decisions are unfitted

Five transcripts built a manifesto on 991 billion decisions/sec. They never opened
`engine/model.py`.

## What the code says about itself

```python
bias: float = -0.5
w_trust: float = 7.3
w_risk: float = -3.2
w_new_user: float = -0.9
w_unusual: float = -1.2
fitted: bool = False          # <-- default
```

> *"**WARNING: THE COEFFICIENTS BELOW ARE NOT FITTED.** They are hand-chosen to reproduce
> the previous model's intent, and they carry exactly as much empirical authority as the
> formula they replaced: **none**. The functional form is now correct; the parameters are
> still a guess. Calling p a probability is only justified after `Model.fit()` has seen real
> outcomes. Until then it is a score."*

And the class docstring: *"Log-odds coefficients. **Fit before trusting the output.**"*

**The engine is fast. The decisions are guesses.** Both are true at once, and the author
wrote it down before any transcript was generated.

---

## The warning that invalidates every accuracy claim

From `model.py`, on the `max_abs_weight` property:

> *"Quasi-separable data sends IRLS weights to +-180 and keeps climbing; the loop never
> reaches tol, so `fitted` is True and the coefficients are **garbage that still scores high
> accuracy (0.9417 on xander's holdout)**."*

That is the most important sentence in the entire codebase:

> **High accuracy can coexist with garbage coefficients.** A diverged model scored 0.9417.

So the transcripts' "95% accuracy" figure is **not evidence of anything** unless
`max_abs_weight` was checked. The author built `max_abs_weight` as a *"divergence tripwire"*
precisely because accuracy alone does not detect it.

Every accuracy claim in five transcripts fails this test, and none of them mention it.

---

## The support threshold — and it matches what I measured

`calibrated.py`, `fit(min_support: int = 20)`:

> *"Build the calibration curve. **Bins below min_support stay uncorrected.**"*

```python
self.curve = np.where(support >= min_support, observed, centres)
```

**20 samples per bin, or the bin is not trusted.**

I derived **10 samples per cell** independently, from the accuracy measurement earlier today
(`sample_wall.py`: crossover at 1/cell, clearly wins at 4/cell, safe at 10/cell). The project's
own calibration code uses **20** — twice as strict.

**Same rule, found two ways.** That is the strongest kind of confirmation: the code and the
measurement agree, and neither knew about the other.

---

## What the five transcripts did instead

| they measured | they never measured |
|---|---|
| throughput: 991e9 decisions/s | **is `fitted` True?** |
| grid tuning: 1.74x | **is `max_abs_weight` sane?** |
| output removal: 1.24–1.99x | **do the calibration bins have ≥20 support?** |
| SMEM, packing, transport | **accuracy vs a trivial baseline** |

Every number they cite is real. **Not one of them is a measure of correctness.**

---

## The measured accuracy wall (this session)

Table at 262,144 cells = 64 KiB, the project's number:

| samples/cell | logistic regression | LUT | delta |
|---:|---:|---:|---:|
| 0.04 | 0.688 | 0.539 | **-0.149** |
| 0.38 | 0.684 | 0.603 | **-0.081** |
| 1.14 | 0.683 | 0.694 | +0.010 |
| 3.81 | 0.684 | 0.788 | +0.104 |
| 11.44 | 0.684 | **0.818** | +0.133 |

At the project's stated 100k rows / 262,144 cells = **0.38 samples/cell**, the LUT is
**8 points worse than a 4-parameter linear model.**

The calibration code's own `min_support=20` says the same thing from the other direction.

---

## The full, honest state of the system

| layer | status |
|---|---|
| **Throughput** | **real and excellent** — 490e9 rows/s resident measured, 991e9 answers/s at M=32 |
| **Kernel engineering** | **real** — register residency 14.2x/16.04x, digest-verified |
| **Memory understanding** | **real** — the ladder, the cliffs, the 32-byte quantum, all measured |
| **Coefficients** | **unfitted guesses**, by the code's own declaration |
| **LUT accuracy** | **data-starved** at 0.38 samples/cell |
| **Calibration** | machinery exists, `min_support=20`, but was it ever run on live outcomes? |

The engineering is genuine. The *validation* is missing — and it is missing in a way the
code documents and the transcripts ignored.

---

## What to do about it, in order

1. **Run `Model.fit()` on real outcomes.** Until then every score is a guess. One call.
2. **Check `max_abs_weight`.** If it is above ~10, the fit diverged and the accuracy number is
   meaningless no matter how high it is.
3. **Count samples per cell** before building any LUT. `python3 coretex/bench/sample_wall.py`.
   Under 1/cell, do not build the table.
4. **Measure against a trivial baseline.** A 4-parameter logistic regression. If the LUT does
   not beat it, the LUT is not earning its complexity.
5. **Then** optimise throughput — which is the part that is already excellent.

---

## The one line

The transcripts measured **how fast the system can be wrong**. The code says so in writing:
*"the coefficients are not fitted… they carry exactly as much empirical authority as the
formula they replaced: none."* The throughput is real. The validation has not been done — and
`max_abs_weight` exists precisely because **a diverged model can score 0.9417 and still be
garbage.**
