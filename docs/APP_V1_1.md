# Measurement Bounds Explorer — browser edition 1.1.0

**2026-12-06.** Presentation and diagnostic extension of the public companion to *Sharp Mathematical Bounds for Incomplete and Uncertain Mechanical Measurements*, V96 Focused. No manuscript result, research threshold, physical uncertainty assumption or exact certificate-engine calculation was changed. `core.js` is byte-identical to the preceding public release, SHA-256 `e46fc3c8d0c97fad39d0094b93fab6f1526ee144984286beecfb8cccd67c53f3`.

## Start here

Open the [calculator](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/) or download the self-contained `index.html` and open it locally. The initial drift example is loaded and calculated. Select one of three tabs, try an example, edit the CSV (or edit as a table for at most 50 rows), and calculate. Optional details remain collapsed. All computations and input files remain in the browser. No external script, API, Python runtime or server is needed.

### New results and usability

- Motion bounds: coverage, native sample count, longest missing run, cumulative drift allowance, comparison with nominal retained metrics, exact signed threshold margins, directional bounds U/D and optional six-scenario budget sensitivity. These ratios and budgets are **not** estimates of recovery accuracy or physical uncertainty.
- Signed sampled work: a separate backtracking implementation recovers attaining corner paths for the lower and upper integral, verifies both values against the original exact endpoint routine, reports sign and zero attainability, and evaluates a feasible midpoint-box path. Interactive plots show the two extremal paths, the declared boxes, and the cumulative work along these paths. These are witnesses of the **final** integral, not pointwise envelopes. New simple closed-loop example: 5 native rows, force/displacement boxes, exact interval [-6,-2] N mm, feasible midpoint -4 N mm. Not a measured experiment or dissipated-energy estimate.
- Identifiability: explicit affine constant and missing-value coefficients, and a zero-versus-one mathematical completion illustrating a zero or nonzero work change. No imputed values are described as measured values.
- All modes: summary CSV and exact JSON, print/PDF through the browser, work witness CSV, local file import, small table editor and mobile layout. Editing the input invalidates the old result and clears its displayed figures/exports. The report is calculated from the applied CSV, not unapplied table edits.

## Verification (executed locally)

- Existing core: 192 assertions, including 160 corner-enumeration comparisons; PASS.
- Original independent HiGHS oracle: 1,305 individual metric comparisons and 1,044 joint OR comparisons, zero unresolved in that finite suite; PASS.
- Additional exact diagnostics: 200 corner-enumerated work instances, 400 attained endpoint paths, 200 midpoint checks, 250 budget sweeps (1,250 metric-level invariance/monotonicity checks), 250 coverage checks, 400 affine demonstrations; PASS.
- Chromium: 17 original checks and 33 new checks, including table edits, CSV/JSON export, plot visibility, mobile layout, stale-state invalidation and print view; no uncaught page error or external HTTP request. Tested by direct rendering of the HTML content; not a test of independent public hosting. The original file import test uses Playwright's input-value assertion rather than a CSP-blocked eval string; the application's strict network CSP is unchanged.

```sh
python build.py
node tests/test_core.js
node tests/test_diagnostics.js
python tests/test_independent_lp.py
python tests/test_browser.py
python tests/test_browser_v11.py
python verify_manifest.py
```

The independent LP/browser tests need the environment stated in the repository README. Python is for building and scientific reproduction, not using the HTML application.

## Version and scope

Original v1.0.0 source: commit `20d7d1726d8bc0c9400a8f8e502db74de00ff698`, original HTML SHA-256 `304a1c04fd144ec07db94fae0eb58377189947f917b2fd1da6b75a0d710b76ef`. It remains available in Git history and as `docs/v1.0.0.html`. The stable live URL presents v1.1.0. The previous manuscript pin remains valid; do not reinterpret the UI extension as a new mathematical theorem or validation. Exact ambiguous OR solver still has a 12-retained-sample limit and a finite pivot cap; larger unresolved cases require the Python research route. No all-author license approval, new source acquisition, DOI, instrument calibration, physical field validation or new engineering authorization is claimed. Rights and scope of the previous public source/derived materials are unchanged.
