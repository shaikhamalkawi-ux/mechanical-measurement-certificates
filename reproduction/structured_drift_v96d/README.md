# structured_drift_v96d — Appendix AQ replay

Obtain the 40 original provider MAT files from https://doi.org/10.17632/gy587m7gx7.1. Use source_register.csv for original basenames, provider paths and SHA-256 digests. No raw traces are included.

```sh
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 python run.py /path/to/mat_files new_replay
```

The retained `results/` contains selected historical summary and QA tables, not a new data run. Generate the full output ledgers with `run.py`; if `verify_records.py` is present, run `python verify_records.py new_replay` after generation. Numerical kernels are copied unchanged. The register is redacted solely to omit private access locations. Derived certificates containing exact retained raw observations are excluded from the stage. The original research-only archive remains intact. The perturbation model is hypothetical; no validated physical drift budget is inferred.
