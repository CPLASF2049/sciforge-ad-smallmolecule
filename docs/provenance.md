# Provenance and reproduction notes

## Where the numbers come from

| Reported item | Source file | Notes |
|---|---|---|
| BACE1 / GSK3B test metrics | `data/metrics.json` | ROC-AUC 0.949372 and 0.887403, computed on scaffold-held-out test sets |
| Activity model artefacts | `models/model_bace1.json`, `models/model_gsk3b.json` | hashes in `models/model_hashes.txt` |
| Eight ADMET endpoints | `models/admet_*.json`, `data/metrics.json` | TDC endpoints, per-endpoint test $n$ and metrics |
| 301 analogues, 20 candidates, 12 scaffolds | `data/generated_candidates.csv`, `data/scored_candidates.csv`, `data/top20.csv` | RDKit single-step transformations from known active seeds |
| Audited candidate table | `data/top20_audited_v2.csv` | original ranking preserved, explanatory fields appended, no re-ranking |
| Cross-split identical inputs | `review/recheck_science.json`, `review/feature_duplicate_recheck.json` | per-endpoint row indices and pair classification |
| Frozen-model sensitivity | `review/recheck_science.json` | `fixed_model_exclusion_sensitivity` per endpoint |

## What the verification script does

`scripts/verify_science.py` reads the local snapshot, reconstructs the model
inputs, rebuilds the scaffold groups with the recorded seed, loads the saved
models and recomputes the test metrics and candidate predictions. It does not
call the ChEMBL or TDC services, does not train, and refuses to write outside the
paths it owns.

It needs the science dependency set used for the original run (RDKit, NumPy,
SciPy, scikit-learn metadata, XGBoost). `review/requirements-science-lock.txt`
records the versions observed during the audit. The script writes a recheck JSON
and, with `--write-supplements`, the audited candidate table.

## Known gaps

- Raw ChEMBL and TDC CSVs are not redistributed; the derived splits and scores
  are.
- Model files are the trained artefacts, not training logs; CV fold models were
  not retained.
- The candidate table carries model scores only. No experimental validation was
  performed in this round.
- Cross-split input overlap is reported and quantified, not repaired. Rankings
  that depend on the affected endpoints are flagged as lower confidence.
