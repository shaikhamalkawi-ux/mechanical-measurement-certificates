# Thermal indication stability and nominal expansion (V101; R4/R5)

Attribution: Bartels, J.-H. (2022), *Raw Data for Evaluation of Measurement Uncertainty in Structural Health Monitoring Systems Under Temperature Influence*, v1.0, https://doi.org/10.5281/zenodo.7178305. The archived version-specific provider metadata records CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); direct live provider access was unavailable during this synchronization. Obtain the original six CSV files from that version. Related documentation: https://doi.org/10.1201/9781003323020-80; https://doi.org/10.1002/bate.202200102.

The archived R4 pipeline checks nine source carriers (six laser CSVs plus three FBG carriers identified by the ledger, from https://doi.org/10.5281/zenodo.19915814). It does not admit FBG calibration values, and no FBG data or member inventory is distributed here. The supplied tables are author-generated summaries of the CC BY laser data, including fixed revisit windows, indication differences and nominal-correction sensitivity; no raw traces are distributed. The 0.5 nominal coefficient and doubled-coefficient stress scenario are not calibrated reference uncertainty. The windows and tolerance panels are dependent and retrospective.

Copy `acquisition_ledger.json` into an input directory containing the exact nine source files if running R4; the public identity ledger supplies names and hashes. R5 requires only the six laser files and the two locked R4 input tables supplied in `archived/`.

```sh
python -m pip install -r requirements.txt
python audit_r4.py --inputs /path/to/inputs --output run_r4
python audit_r5.py --inputs /path/to/laser_csvs --output run_r5
```

R4's public output omits the private locator column. R5 verifies the two public CSV hashes and six original file identities instead of a private ZIP hash; its QA input metadata therefore differs from the old JSON. Scientific numerical logic is unchanged. Compare the numerical output tables to the archived outputs. Historical replay receipts are not fresh raw-data execution claims. This synchronization syntax-checks input-dependent scripts but does not rerun provider-data analyses.
