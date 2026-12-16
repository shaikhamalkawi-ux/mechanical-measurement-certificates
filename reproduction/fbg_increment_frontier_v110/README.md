# Ghassan Malkawi — Increment-constrained integral and cap-frontier reproducibility

Scoped companion to **Sharp Bounds for Sampled Motion and Force–Displacement Integrals with Missing Data and Bounded Errors**, Section 3.9 and Appendix AW. This is an additional reproducibility route, not a new application version, new validation study, or journal publication. The previous V108 resources and original calculator remain intact.

## Obtain inputs from the original provider

Violakis, G.; Vardakis, N.; Polygerinos, P. (2026). *Datasets during force and indentation module calibration, Extracted peak values from spectral data on Shapes and Circles targets, angled data table*. Zenodo v1, DOI [10.5281/zenodo.19915814](https://doi.org/10.5281/zenodo.19915814), 30 April 2026. The preserved provider metadata identifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cite the original authors and source. The public files here contain author-written computation and derived diagnostics (masking, stipulated slope caps, exact-decimal rational reanalysis and numerical oracle checks); no raw provider recordings, original provider software, or source workbook is redistributed. The original table is not altered. No separate software license is granted by this posting; provider rights and existing repository conditions remain applicable.

From the provider record, download `Force_calibration_perpendicular.zip` to a separate local directory. The exact member used is `Load_Values.ods` (24 static nominal rows). `SOURCE.json` specifies the provider MD5, exact SHA-256, and file names. The separate indentation ZIP and angle XLSX are optional inputs for the structure/admission check only. No force/indentation pairing is asserted. Large additional spectra mentioned by the provider are not required by this replay. Do not substitute a different archive or repack it.

## Replay

Use Python 3.13.5 and the pinned requirements. From this directory, with the original ZIP stored outside the repository:

```sh
python -m pip install -r requirements.txt
python parent_v109/audit.py /path/Force_calibration_perpendicular.zip replay109
python frontier.py /path/Force_calibration_perpendicular.zip replay110
python frontier.py /path/Force_calibration_perpendicular.zip replay_stored --stored-decimals
python parent_v109/plot.py replay109 Increment_Premise.pdf
python plot_frontier.py /path/Force_calibration_perpendicular.zip replay110/frontier.csv FBG_Cap_Frontier.pdf
python verify_replay.py replay109 replay110 replay_stored
# Optional: separately obtained original indentation archive and angle table
python admission.py /path/Indentation_calibration_perpendicular.zip /path/Force_Angle_DataTable.xlsx admission_replay.json
```

The verification script compares CSV outputs byte for byte in the locked environment; QA fields are compared with a numerical tolerance for solver-dependent discrepancies. Figures can be generated from the results; PDF byte equality is not required. The original expected outputs are included under `parent_v109/results`, `results` and `stored_decimal_sensitivity`. See `SOURCE.json`, `PROTOCOL.md` and `REPLAY_RECEIPT.json`. The two reference thresholds involving hidden values are evaluation-only, never inputs to the operational visible-bound function.

## Boundaries

V109: 3,598 force-coordinate LP calls. V110 nominal-decimal analysis: 465 LP calls, 135 hidden-value mutations, strict inequalities 23/27 and 14/27 (12 both). Stored-decimal sensitivity is separate (541 calls; 24/27 and 16/27 due to representation residue); it is not the reporting convention. These are 27 overlapping masks on one table, not independent experiments, new holdout data, metrological calibration, future coverage or validated physical energy. All underlying P1–P6 results and previous resources remain unchanged. No EPFL, ETH, Skrede/NTNU or other held materials are distributed here. No permanent DOI for this companion has been minted.
