# Valve gain premise and paired control (V106)

Attribution: Fellipe Marques, *Diaphragm control valve model estimation - algorithms and experimental data*, Mendeley Data V1 (2019) https://doi.org/10.17632/y7jkjt9jjf.1 and V4 (2020) https://doi.org/10.17632/y7jkjt9jjf.4; related article https://doi.org/10.1016/j.conengprac.2020.104629. V4's provider page lists CC BY 4.0; V1's archived provider evidence recorded CC BY 4.0, but the V1 page could not be opened again in this session. No original provider files, provider software, detailed decision ledgers or private cross-project carriers are redistributed. The included aggregate summaries are the study's own derived comparisons, not the underlying data. Obtain originals from providers and confirm version-specific terms.

The unchanged source scripts pin exact V1 ZIP and optional V4 RAR hashes. They compare two stipulated positive gains using exact stored LVDT coordinates. For the masked Teflon conjunction, 13 of 72 cases are sensitive to the selected gain, of which 12 were already sensitive in their paired complete records and one was newly sensitive. Graphite does not exhibit this gain sensitivity at these thresholds. The alternative Teflon gain originates from an inactive source-code comment; it is not a verified calibration. No physical stiction diagnosis, actual error bound, force or work claim follows.

```sh
python -m pip install -r requirements.txt
python run_audit.py --source /path/to/Experimental_Data.zip --rar /path/to/experimental_data.rar --out run/results
python check_gain_transitions.py --source /path/to/Experimental_Data.zip --evidence run --out run/paired
```

`--rar` is optional for the V1 panel, but is needed for the historical V1/V4 numerical lineage comparison; the original implementation uses the system libarchive library when RAR is supplied. Exact source hashes and member guards remain in the code. Compare the generated aggregate tables to `archived/`; the private row-level audit can be regenerated from lawfully acquired originals. The archived QA receipts are from the previous run; no fresh raw replay is claimed.
