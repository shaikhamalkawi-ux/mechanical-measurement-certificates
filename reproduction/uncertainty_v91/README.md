# V91 / Appendix AO — independent interval replay

Obtain the 40 original PoliTO MAT files from Fantetti et al., https://doi.org/10.17632/gy587m7gx7.1. Exact source basenames, relative provider paths and hashes are in source_register.csv. The private Drive locator column has been removed and the staging pre-execution manifest regenerated; numerical scripts and scientific values are unchanged.

```sh
python -m pip install -r requirements.txt
python replay.py /path/to/mat_files new_replay
```

Compare output to the retained derived decisions and summaries. Conditional error radii are not calibrated physical uncertainty.
