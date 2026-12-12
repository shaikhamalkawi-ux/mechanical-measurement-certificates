# Retained-force threshold witness (V65; restored in V108)

The largest absolute retained force is an exact lower bound for the peak over sampled completions when the retained values are exact. A retained value at or above an externally specified threshold witnesses threshold attainment; a value below threshold does not establish failure. The original implementation supports one interior paired gap with consecutive zero-based native indices and exact decimal arithmetic. It does not determine the complete peak, continuous-time load, physical calibration, safety or conformity.

The original code, synthetic example and guard tests are retained byte for byte, including their historical research-only wording. No third-party EPFL records, masks, force values or detailed witness ledger are distributed. The V65 TV-cap/minimax research-only extension remains outside this release; it is not an admitted seventh proposition.

```sh
python test_witness.py
python observed_witness.py --input examples/synthetic_input.csv --force-unit kN --threshold 1.2 --output synthetic_result.json
```

The example and 36,750 finite completion/threshold checks are synthetic; the original output and eight input-guard checks are in `witness_QA.json`.
