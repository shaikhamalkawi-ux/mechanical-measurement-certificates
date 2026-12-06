# S32 / Appendix AO — joint interval witnesses

Use Python 3.13.5 and requirements.txt. With 40 exact provider MAT files (register) and the sibling uncertainty_v91 outputs, run:

```sh
python replay.py /path/to/mat_files ../uncertainty_v91 new_replay
```

For the saved-ledger recount, first regenerate the full V90 results/graded.csv with its raw replay and supply a directory containing those results as the first argument. The original verifier is unchanged.

```sh
python verify_integration.py /path/to/v90_replay_root ../uncertainty_v91 new_replay integration_qa.json
```

The staged source register omits private Drive locators. Original byte-exact evidence remains separately preserved.
