# Recorded-grid identifiability (V103)

Attribution: Hinze, C.; Zeh, L. (2022), *Identification data for plant and friction identification*, DaRUS V1, https://doi.org/10.18419/DARUS-3003, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). The official record was checked again during synchronization. The included tables are author-generated derived evidence (masked records, exact functional evaluations, premise checks and comparison summaries); original provider MAT files are not redistributed.

`source_grid_lock.csv` identifies the original 26 force-sweep records and source bytes/hashes. Download those exact files from the provider. The same stored timestamps, native order and common endpoint support are used; no physical synchronization or dense-force truth is assumed. In the archived run all 26 dense-grid integrals were non-identifiable despite high retention of motion metrics. All zero-width, noncontainment, premise, and width checks are retained, including the absence of narrow intervals. The windows are dependent, not 26 independent devices.

```sh
python -m pip install -r requirements.txt
python run_darus.py --source-dir /path/to/exact_provider_MAT_files --out run
```

`archived/` contains all six original generated outputs; `REPLAY_QA.json` contains the historical byte-comparison digests. The public protocol changes only administrative release wording and its digest in the script; it does not change source identity, masks, thresholds or calculations. No new raw-data replay is claimed for this release.
