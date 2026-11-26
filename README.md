# sciforge-ad-smallmolecule

Case repository for **Appendix E / Case 5** of the SciForge 2.0 report:
*Alzheimer's disease small-molecule collaboration, from target evidence to
candidate ranking*.

Two AI research roles ran under separate SciForge cloud accounts operated by one
person. Role A screened PubMed literature, generated candidate analogues and
recomputed model metrics; Role B built the activity and ADMET models and
reviewed the candidates. This repository holds the artefacts needed to recompute
the reported numbers: the audited candidate table, the trained models, the
scaffold splits, the review records and the verification scripts.

## Layout

| Path | Contents |
|---|---|
| `data/` | generated and scored candidate tables, original `top20.csv`, audited `top20_audited_v2.csv`, generation metadata, model metrics |
| `models/` | XGBoost models for BACE1, GSK3B and the eight TDC ADMET endpoints, plus model hashes |
| `splits/` | Murcko-scaffold splits for both activity models and the split record |
| `review/` | scientific acceptance review, independent science audit, machine recheck, feature-duplicate recheck, collaboration test report, dependency lock |
| `scripts/` | verification and figure scripts |
| `docs/` | provenance and reproduction notes |

## Reproducing the reported numbers

The verification script re-implements the model inputs (Morgan radius 2 with 2048
bits, plus ten RDKit descriptors), rebuilds the scaffold groups, loads the saved
XGBoost models and recomputes the test metrics and candidate scores. It performs
no training, downloading or cloud calls.

```powershell
$env:PYTHONPATH = "<path to the science dependencies used for the run>"
python -B scripts/verify_science.py
```

`scripts/check_feature_duplicates.py` rebuilds the exact feature vectors for the
cross-split rows reported in `review/feature_duplicate_recheck.json` and
classifies each pair as a stereoisomer pair, a constitutional-isomer fingerprint
collision, or an unrelated pair.

`scripts/build_case_figure.py` and `scripts/build_case_figure_en.py` redraw the
hand-off diagram (Chinese and English versions) with Pillow;
`scripts/crop_figures.py` produces the cropped screenshots used in the appendix
and writes the crop boxes to `crop_record.json`.

## Data provenance and licences

Activity data come from ChEMBL; ADMET endpoints and their licences are those of
the Therapeutics Data Commons (TDC). Raw third-party CSVs are not redistributed
here, because they are re-downloadable and carry their own terms. The derived
tables in `data/` and `splits/` are provided so the reported splits and scores
can be checked without re-downloading. Where a raw file is needed, its name and
source are recorded in `splits/manifest_task2_data.md` and
`models/manifest_task2_models.md`.

## What this repository does not claim

The candidate list is a computational ranking. Predicted activity, selectivity
and hERG blockade are model outputs, not measurements, and no compound was
synthesised or assayed. The review record documents a cross-split input overlap
in three ADMET endpoints and one activity model; those rankings are flagged as
lower confidence in the report, and no retraining was performed in this round.

## Licence

Apache-2.0, matching the SciForge client. See `LICENSE`.
