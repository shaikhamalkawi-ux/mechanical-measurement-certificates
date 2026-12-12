# Measurement Bounds Explorer

Companion to **Sharp Bounds for Sampled Motion and Force–Displacement Integrals with Missing Data and Bounded Errors** (V108, EP6 author-review candidate; the browser edition 1.1.0 and its earlier V96 companion materials remain unchanged).

**Public companion v1.1.0.** This repository is public. The standalone HTML can be downloaded and run locally; GitHub Pages is configured to publish from `main` / `docs`; the deployed URL must pass a live access check. This is a scoped computational companion to the author-review manuscript, not a published article or a claim of complete raw-source replication. No manuscript or original measurement files are included.

## Use the calculator

**[Open the updated HTML application](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/).** No installation or account. Choose a task, try an example, edit/import the data, calculate and export. The new interface includes a small editable table (up to 50 rows), coverage and uncertainty sensitivity, exact extremal work paths, sign/zero attainability, affine identifiability illustrations, CSV witness/summary reports and print/PDF. Read [v1.1 release notes and executed tests](docs/APP_V1_1.md). The previous [v1.0 standalone edition](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/v1.0.0.html) is preserved byte-for-byte for the existing manuscript citation.

Download [index.html](index.html) using GitHub's download control and open it in a modern browser. The [GitHub Pages calculator](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/) serves the same standalone HTML from `docs/index.html` after successful deployment.  The self-contained page requires no installation, account, external libraries or data transfer. Select an example or supply CSV data. Export an exact JSON report for review.

- Motion bounds: exact retained values, independent intervals, or increment-bounded bias with independent residual intervals. Computes sharp individual lower bounds for range R, total variation T and excursion E. Conjunctions use individual minima. Disjunctions requiring joint feasibility use an exact rational pairwise LP for at most 12 retained samples; larger ambiguous requests remain unresolved. Bias allowance is constant per native sample step in the browser input interface.
- Work interval: exact conditional open/closed sampled integral over explicit independent displacement-force boxes. Provide all native indices, including bounds for missing values.
- Identifiability: one complete exact channel, retained endpoints in both channels, and unrestricted missing interior values in the other channel. The coefficient test establishes whether the signed sampled integral is unique.

The six CSV examples are synthetic. The simple closed friction-loop example has exact signed sampled work interval [-6,-2] N mm with feasible midpoint -4 N mm. The default drift example gives R*=3, T*=4, E*=0, and establishes R≥3.5 OR T≥4.5 despite the individual lower bounds being below both thresholds. Switching OR to AND correctly rejects universality. This is not evidence of actual calibrated drift, physical energy dissipation or operational safety.

## Source code and replay

`core.js` (unchanged exact engine), `diagnostics.js`, `enhance.js`, `ui.js`, and `ui.html.in` are the browser source. `index.html` is the assembled standalone page. Run `python build.py` to rebuild both the root and Pages copies. `reproduction/` provides five scoped code routes (V90, V91, S32, V96D, V96E; V90 is a partial replay preparation pending EPFL data-rights confirmation) with selected original numerical scripts, source registers and derived evidence. The replay READMEs give commands and requirements. Original provider measurements must be acquired separately; no original raw traces, apparatus photos, private Drive locators, author-review manuscript or restricted author correspondence are redistributed. The public stage is not a claim that all historical experiments can be reproduced from this package alone. `reference/PROVENANCE.json` identifies selected original members and their hashes. The staged source registers omit private locator fields; their content and corresponding public-stage manifests are separate from the locked original evidence.

## Verification

```sh
node tests/test_core.js
node tests/test_diagnostics.js
python -m pip install numpy scipy playwright
python tests/test_independent_lp.py
python tests/test_browser.py
python tests/test_browser_v11.py
python verify_manifest.py
```

Browser QA uses Chromium (install it or configure the executable path); in the original test environment direct file/localhost navigation was blocked, so the HTML content was rendered directly in Chromium. UI interaction, CSV imports, JSON downloads and mobile layout passed. The tested page made no external HTTP requests. Numerical oracle checks use synthetic data, not independent experimental validation. The exact browser LP has a finite pivot cap and issues no positive conclusion when certification fails. `results/` records the executed tests. The prior Python archives were not all rerun as part of this packaging exercise.

## Deployment

The independent public repository now contains the application and reviewed public materials. Pages build logs confirmed the configured source is `main` / `/docs`. The identical HTML is now stored at both `index.html` and `docs/index.html`; `docs/.nojekyll` prevents Jekyll processing. Keep Settings → Pages → Deploy from a branch → main → /docs. A successful deployment alone is not proof of live availability. Verify the resulting live page and examples while signed out; pin the exact repository commit or release in the article. Do not publish private evidence or the complete author-review ZIP. A permanent DOI is not yet minted.

## Rights and scope

Provider links and access instructions: `docs/DATA_SOURCES.md`. Obtain all datasets from their providers and respect their terms. The project lead requested public posting of the companion. Public visibility is not a blanket software license or a declaration of all-author approval. The Fantetti et al. source dataset is CC BY 4.0; derived tables retain that source attribution. EPFL data-specific frozen input and detailed output ledgers are withheld pending verification of the dataset's separate license, while the original V90 source code and aggregate QA remain available. See [release scope](reference/PUBLIC_RELEASE_SCOPE.md). `docs/MANUSCRIPT_LINKS_AND_SUPPLEMENT_PLAN.md` gives the conditional manuscript wording and migration plan.

## December 2026 — V108 research companion synchronization

The calculator and original five reproduction routes are preserved. Five additional public routes provide finite mathematical checks (P2–P6), the restored retained-force witness, the V101 thermal-indication audit, the V103 recorded-grid audit, and the V105/V106 valve-gain paired diagnostic. Read the [V108 research companion index](docs/RESEARCH_COMPANION_V108.md), [source-member provenance](reference/v108_public_sync/PROVENANCE.json), and [verification receipt](reference/v108_public_sync/QA.json). No author-review manuscript, raw provider measurements, private locators, or held detailed EPFL/ETH/Skrede evidence are included. Raw-data reproduction requires the exact provider inputs. EP6 is editorial only; no scientific results or browser algorithm changed.
