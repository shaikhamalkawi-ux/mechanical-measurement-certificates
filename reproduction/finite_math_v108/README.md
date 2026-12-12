# Finite mathematical verification (V108 and EP3)

Synthetic-only public extraction from the retained scientific audit. No provider measurements or private ledgers are needed. These tests complement, and do not replace, the formal proofs. They do not establish global priority, physical calibration or independent human peer review.

- P2: 1,660 exact perturbations of an unrestricted missing coordinate in the one-complete-channel trapezoidal integral.
- P3: 9,330 finite interval sequences and 111,110 integer completions, including common attainment; EP3 checks a separate 11,110-case panel with 168,420 completions. The panels may overlap and must not be added as independent experiments.
- P4: 256 exact open/closed corner checks and an additional EP3 600 Fraction comparisons.
- P5: 640 LP-or-singleton checks across 160 synthetic cases. SciPy's numerical LP oracle uses tolerance 1e-8; this is not a rational certificate.
- P6: all 20 monotone Boolean functions on one positive threshold atom per R,T,E; constants need no LP. At most five LP subproblems in the declared clause construction (before pruning), not a linear LP runtime bound.

The browser's existing joint-disjunction solver remains limited to its documented input scope. These finite logical checks are not a general new monitoring solver.

Run from this directory (Python 3.13, NumPy and SciPy versions in requirements.txt):

```sh
python -m pip install -r requirements.txt
python verify_p3_p6.py --out run
python verify_p2_p4_p5.py --out run
python verify_ep3_math.py --out run
```

Compare the generated JSON and CSV with `archived/`. The V108 private archive verification and EPFL peak-ledger reaggregation are deliberately excluded. `PROVENANCE.json` at the public synchronization root records source-member digests and adaptations.
