# V90 / Appendix AO — interval integral replay

**Partial public replay preparation.** Original numerical scripts and aggregate QA are available; the three frozen input ledgers `frozen_source_ledger.csv`, `frozen_ca_cycles.csv`, and `v82_truth.csv` and two detailed output ledgers are withheld pending verification of the separate dataset license. The commands below require the three frozen inputs from an authorized copy of the original audit in addition to the raw source. Do not claim this public folder alone reproduces V90. Obtain the original `DATA.zip` from the Paronesso–Lignos EPFL data deposit (https://doi.org/10.5281/zenodo.4544314); verify SHA-256 `019ad4435ddb868b60d9a7ee5353767dad8a47f64522cc47753e5748521b05e6`. No measurement files are redistributed. Preserve ZIP paths and bytes.

```sh
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 python run.py /path/to/DATA.zip new_replay
python verify_exact.py /path/to/DATA.zip new_replay new_exact.csv
```

Compare generated summaries and QA with the authorized frozen results; the public `results/` contains aggregate QA only. The archived reference integrals are derived from the original dataset, not independently calibrated truth. The prior V90 implementation uses binary64 with selected exact rational checks. Browser implementation uses exact input-decimal rational arithmetic instead. No new raw-source replay in preparing this staging package.
