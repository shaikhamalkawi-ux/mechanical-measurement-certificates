# Measurement Bounds Explorer

[**Ghassan Malkawi — Mechanical Measurement Certificates**](docs/Ghassan_Malkawi.md)


**Version 1.2.0 — guided standalone HTML, synchronized with V108 / EP6.**

[Ghassan Malkawi — open the calculator online](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/) or download [index.html](index.html) and open it directly in a modern browser. No installation, account, external libraries or server required. The Pages URL serves the same HTML after deployment.

## Start here

1. Select an engineering question. The built-in synthetic example loads automatically.
2. Edit inputs, paste Excel cells, or download [the seven-sheet Excel example workbook](examples/Measurement_Examples_v1_2.xlsx) and import it directly.
3. Calculate and export an exact JSON report, CSV summary, or print/save PDF.

Seven tasks cover P1–P6 motion and integral certificates, the restored V65 force witness, V103 common-grid diagnostics, V105/V106 gain sensitivity and V101 indication stability. All 20 monotone three-atom requests are included. Provider-specific diagnostics are user-input equation demonstrations, not complete original-data replays.

[Full v1.2 instructions and limitations](docs/APP_V1_2.md) · [Executed QA (original v1.2.0 HTML)](results/APP_V12_QA.json) · [V108 research companion index](docs/RESEARCH_COMPANION_V108.md).

## Rebuild and verify

`python build.py` regenerates the identical root, Pages and named-alias HTML copies using the standard library and frozen input assets. The exact rational core is unchanged. With Playwright and Chromium installed, run `python tests/test_app_v12.py`. Use `python verify_manifest.py` to check file hashes. Prior version tests should be run at their historical commits. All seven Excel worksheet imports matched the built-in calculator outputs. The QA receipt documents offline Chromium content loading and its direct-file-navigation limitation.

## Earlier editions

The advanced [v1.1.0 application](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/v1.1.0.html) is archived byte-for-byte, alongside [v1.0.0](https://shaikhamalkawi-ux.github.io/mechanical-measurement-certificates/v1.0.0.html). The older source, tests and [previous README](docs/README_V1_1.md) are retained.

## Research companion and scope

The companion supports **Sharp Bounds for Sampled Motion and Force–Displacement Integrals with Missing Data and Bounded Errors**, an author-review manuscript, not a published article. The V108 / EP6 scientific baseline is unchanged. Consult the [research companion index](docs/RESEARCH_COMPANION_V108.md), [data sources](docs/DATA_SOURCES.md), [source provenance](reference/v108_public_sync/PROVENANCE.json), and [public release scope](reference/PUBLIC_RELEASE_SCOPE.md) for original provider access and limitations.

All demonstrations use synthetic or user-supplied inputs. No private manuscript, original provider records, held ledgers or author correspondence are distributed. Public visibility is not a blanket software license or evidence of calibration, operational safety, or general mathematical priority. Complete provider-specific reproduction requires the original authorized inputs. No permanent DOI is claimed.

## Application title update — 13 December 2026

The application header and browser tab display the full manuscript title, **Sharp Bounds for Sampled Motion and Force–Displacement Integrals with Missing Data and Bounded Errors**, with no personal name displayed inside the interface. The application version and embedded calculation scripts, data examples and workbook are unchanged. The named URL remains a compatibility alias. The original executed QA receipt is retained at its historical hash; this update is verified by exact source comparison, not a fresh numerical or live Pages test. See [title-update verification](results/APP_TITLE_UPDATE_QA.json).

## FBG increment-constrained integral and cap-frontier replay — 16 December 2026

[**Ghassan Malkawi — Appendix AW reproducibility companion (V109/V110)**](reproduction/fbg_increment_frontier_v110/README.md). This scoped public route provides the computation, protocol, exact source identifiers, derived ledgers and executed replay receipt for the static FBG calibration-table analysis. Obtain original inputs from the provider separately. The calculator and earlier V108 resources are unchanged; no physical calibration, full all-source replay or new software license is claimed.
