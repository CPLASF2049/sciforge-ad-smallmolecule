#!/usr/bin/env python3
r"""Offline, inference-only independent verification of AD_Project science artifacts.

Run from the repository root (PowerShell), using the EXISTING dependency directory:
  $env:PYTHONPATH = (Join-Path (Get-Location) 'deps')
  & 'C:\Python314\python.exe' -B AD_Project/tools/verify_science.py --write-supplements

No historical project script is imported or executed. No network, fit, training,
cloud, credential, or signature API is used. Only the explicitly named v2 CSV,
requirements lock and recheck JSON can be written. Exit 0 means the computation
was reproduced, NOT full scientific acceptance; inspect scientific_acceptance.
Exit 1 means a computational mismatch/error, and exit 2 an invalid CLI/output.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import importlib.metadata as metadata
import io
import json
import math
import platform
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np
import pandas as pd
import rdkit
import scipy
import scipy.sparse as sp
import sklearn
import xgboost as xgb
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import (AllChem, Descriptors, Lipinski, QED, RDConfig,
                        rdFingerprintGenerator, rdMolDescriptors)
from rdkit.Chem.FilterCatalog import FilterCatalog, FilterCatalogParams
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.metrics import (average_precision_score, balanced_accuracy_score,
                             brier_score_loss, confusion_matrix, f1_score,
                             matthews_corrcoef, mean_absolute_error, r2_score,
                             roc_auc_score)

sys.path.append(str(Path(RDConfig.RDContribDir) / 'SA_Score'))
import sascorer

RDLogger.DisableLog('rdApp.*')
MORGAN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
RULES = [
    ('methyl_to_ethyl', '[CH3:1]>>[CH2:1]C'), ('F_to_Cl', '[F:1]>>[Cl:1]'),
    ('Cl_to_F', '[Cl:1]>>[F:1]'), ('OH_to_NH2', '[OH:1]>>[NH2:1]'),
    ('OMe_to_OEt', '[O:1][CH3]>>[O:1][CH2]C'), ('arH_to_Me', '[cH:1]>>[c:1](C)'),
    ('arH_to_F', '[cH:1]>>[c:1](F)'), ('arH_to_OMe', '[cH:1]>>[c:1](OC)'),
    ('NH2_to_NHMe', '[NH2:1]>>[NH:1]C'),
    ('acid_to_ester', '[CX3:1](=O)[OH]>>[CX3:1](=O)OC'),
    ('nitrile_to_amide', '[C:1]#N>>[C:1](=O)N'),
    ('ketone_to_oxime', '[C:1](=O)>>[C:1](=NO)'),
]
PGP_URL = 'https://tdcommons.ai/single_pred_tasks/adme/#pgp-p-glycoprotein-inhibition-broccatelli-et-al'
SUPPLEMENTS = ('04_generation/top20_audited_v2.csv',
               '06_report/requirements-science-lock.txt')
DOCS = ('05_review/scientific_acceptance_v2.md',
        '01_literature/evidence_corrections_v2.md')
# Explicit share-package policy: this historical provisioning helper may contain
# defaults and is never imported or used for any scientific calculation here.
OMITTABLE_NONSCIENCE_HISTORY = {
    'tools/keycloak_accounts.py': 'Credential provisioning helper excluded from share package; not used by science verification.'
}
CHECKS: list[dict] = []


def check(name, condition, detail=None):
    CHECKS.append({'check': name, 'pass': bool(condition), 'detail': detail})


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def canonical(mol, stereo=True):
    return Chem.MolToSmiles(mol, canonical=True, isomericSmiles=stereo)


def scaffold(mol):
    return MurckoScaffold.MurckoScaffoldSmiles(mol=mol, includeChirality=False)


def describe(mol):
    return [Descriptors.MolWt(mol), Descriptors.MolLogP(mol), rdMolDescriptors.CalcTPSA(mol),
            Lipinski.NumHDonors(mol), Lipinski.NumHAcceptors(mol), Lipinski.NumRotatableBonds(mol),
            mol.GetRingInfo().NumRings(), rdMolDescriptors.CalcNumAromaticRings(mol),
            rdMolDescriptors.CalcFractionCSP3(mol), QED.qed(mol)]


def features(mols):
    # Match the actual model inputs, including sparse-zero/missing semantics.
    fp = np.asarray([MORGAN.GetFingerprintAsNumPy(m) for m in mols], dtype=np.float32)
    desc = np.asarray([describe(m) for m in mols], dtype=np.float32)
    return sp.hstack([sp.csr_matrix(fp), sp.csr_matrix(desc)], format='csr')


def reconstruct_split(smiles, scaffolds):
    groups = {}
    for i, (smi, scaf) in enumerate(zip(smiles, scaffolds)):
        groups.setdefault(scaf or 'ACYCLIC::' + smi, []).append(i)
    keys = list(groups)
    np.random.default_rng(42).shuffle(keys)
    parts = {'train': [], 'val': [], 'test': []}
    for key in keys:
        part = 'test' if len(parts['test']) < .2 * len(smiles) else (
            'val' if len(parts['val']) < .1 * len(smiles) else 'train')
        parts[part].extend(groups[key])
    labels = np.full(len(smiles), 'train', dtype=object)
    for part, rows in parts.items():
        labels[rows] = part
    return parts, labels, [s or 'ACYCLIC::' + m for s, m in zip(scaffolds, smiles)]


def overlap(values, labels, ignore_empty=False):
    sets = {part: {v for v, p in zip(values, labels) if p == part and (v or not ignore_empty)}
            for part in ('train', 'val', 'test')}
    return {a + '_' + b: len(sets[a] & sets[b])
            for a, b in (('train', 'val'), ('train', 'test'), ('val', 'test'))}


def leakage(X, labels):
    # Fingerprint every FULL 2058-value float32 row, then confirm equality elementwise.
    dense = X.toarray()
    buckets = defaultdict(list)
    for i, row in enumerate(dense):
        buckets[hashlib.sha256(row.tobytes()).digest()].append(i)
    evidence = []
    for ids in buckets.values():
        if len({labels[i] for i in ids}) > 1:
            assert all(np.array_equal(dense[ids[0]], dense[i]) for i in ids)
            evidence.append({'zero_based_valid_row_indices': ids,
                             'splits': [str(labels[i]) for i in ids],
                             'all_2058_float32_values_equal': True})
    leaked = {}
    for part in ('val', 'test'):
        leaked[part] = sorted(i for g in evidence if 'train' in g['splits']
                              for i, p in zip(g['zero_based_valid_row_indices'], g['splits']) if p == part)
    return {'train_equivalent_test_rows': leaked['test'],
            'train_equivalent_validation_rows': leaked['val'],
            'train_equivalent_test_count': len(leaked['test']),
            'train_equivalent_validation_count': len(leaked['val']),
            'cross_split_equal_feature_groups': evidence,
            'method': 'SHA256 of full dense float32 input followed by exact np.array_equal; zero-based valid CSV data rows'}


def evaluate(y, p, task):
    if task == 'regression':
        return {'n': len(y), 'rmse': float(math.sqrt(np.mean((p-y)**2))),
                'mae': float(mean_absolute_error(y, p)), 'r2': float(r2_score(y, p))}
    pred = (p >= .5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    prevalence = float(np.mean(y))
    return {'n': len(y), 'positives': int(np.sum(y)),
            'auc': float(roc_auc_score(y, p)), 'pr_auc': float(average_precision_score(y, p)),
            'pr_auc_definition': 'average precision (not trapezoidal PR integration)',
            'f1': float(f1_score(y, pred, zero_division=0)), 'mcc': float(matthews_corrcoef(y, pred)),
            'brier': float(brier_score_loss(y, p)),
            'balanced_accuracy': float(balanced_accuracy_score(y, pred)),
            'confusion_matrix_tn_fp_fn_tp': [int(v) for v in (tn, fp, fn, tp)],
            'specificity': float(tn/(tn+fp)), 'sensitivity': float(tp/(tp+fn)),
            'positive_prevalence_and_random_AP_baseline': prevalence,
            'all_positive_f1_baseline': 2*prevalence/(1+prevalence),
            'constant_prevalence_brier_baseline': prevalence*(1-prevalence)}


def infer(model, X, info):
    return model.predict(xgb.DMatrix(X), iteration_range=(0, info['metrics']['best_iteration']+1))


def metric_recheck(name, info, X, y, parts, task, model):
    te = parts['test']
    p = infer(model, X[te], info)
    actual = evaluate(y[te], p, task)
    keys = ('n', 'rmse', 'mae', 'r2') if task == 'regression' else (
        'n', 'positives', 'auc', 'pr_auc', 'f1', 'mcc', 'brier')
    deltas = {k: actual[k] - info['metrics'][k] for k in keys}
    check(name + '.saved_test_metrics', max(abs(v) for v in deltas.values()) <= 1e-7, deltas)
    check(name + '.split_sizes', all(len(parts[p]) == info['metrics'][p+'_size'] for p in parts))
    return {'independent_test_metrics': actual, 'recorded_metric_deltas': deltas}


def integrity(root, allowed_omissions=()):
    rows = []
    for line in (root/'checksums.sha256').read_text(encoding='utf-8').splitlines():
        expected, rel = line.split(None, 1)
        rel = rel.lstrip('*')
        path = (root/rel).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Unsafe historical checksum path: ' + rel)
        actual = sha(path) if path.is_file() else None
        omitted = actual is None and rel in allowed_omissions
        rows.append({'file': rel, 'expected_sha256': expected, 'actual_sha256': actual,
                     'match': expected == actual, 'authorized_omission': omitted,
                     'status': 'authorized_omission_not_verified' if omitted else (
                         'verified' if expected == actual else 'missing_or_hash_mismatch'),
                     'omission_reason': OMITTABLE_NONSCIENCE_HISTORY.get(rel) if omitted else None})
    return rows


def select_seeds(df):
    df = df[(df.label == 1) & (df.median_pchembl >= 7)].copy()
    df['mol'] = df.smiles.map(Chem.MolFromSmiles)
    df['mw'] = df.mol.map(Descriptors.MolWt)
    df['qed'] = df.mol.map(QED.qed)
    df = df[(df.mw >= 300) & (df.mw <= 500) & (df.qed >= .5)].sort_values('qed', ascending=False)
    selected, fps = [], []
    for row in df.to_dict('records'):
        fp = MORGAN.GetFingerprint(row['mol'])
        if not fps or max(DataStructs.BulkTanimotoSimilarity(fp, fps)) < .45:
            selected.append(row)
            fps.append(fp)
        if len(selected) == 12:
            break
    max_sim = max(DataStructs.TanimotoSimilarity(a, b) for i, a in enumerate(fps) for b in fps[:i])
    return selected, max_sim


def regenerate(seed_groups, pains):
    compiled = [(name, AllChem.ReactionFromSmarts(smarts)) for name, smarts in RULES]
    rows = []
    for target, seeds in seed_groups.items():
        seen = set()
        for seed in seeds:
            for name, reaction in compiled:
                for products in reaction.RunReactants((seed['mol'],))[:4]:
                    product = products[0]
                    try:
                        Chem.SanitizeMol(product)
                        mol = Chem.MolFromSmiles(canonical(product))
                        if mol is None:
                            continue
                        smi = canonical(mol)
                    except Exception:
                        continue
                    if smi in seen:
                        continue
                    seen.add(smi)
                    if pains.HasMatch(mol) or not 250 <= Descriptors.MolWt(mol) <= 560 or not -1 <= Descriptors.MolLogP(mol) <= 5:
                        continue
                    rows.append({'target_context': target, 'seed_id': seed['molecule_chembl_id'],
                                 'seed_smiles': seed['smiles'], 'seed_scaffold': seed['scaffold'],
                                 'generation_rule': name, 'smiles': smi})
    return pd.DataFrame(rows).drop_duplicates('smiles').reset_index(drop=True)


def original_filters(c):
    return {'activity': c.activity_score >= .5, 'mw': c.mw.between(280,550),
            'logp': c.logp.between(-.5,4.5), 'qed': c.qed >= .45, 'sa': c.sa <= 4.5,
            'bbb': c.pred_bbb_martins >= .30, 'cyp3a4': c.pred_cyp3a4_veith <= .80,
            'hia': c.pred_hia_hou >= .50, 'pgp_inhibition': c.pred_pgp_broccatelli <= .80,
            'bioavailability': c.pred_bioavailability_ma >= .30,
            'solubility': c.pred_solubility_aqsoldb >= -5.5,
            'logd': c.pred_lipophilicity_astrazeneca.between(0,5)}


def composite(c):
    return (.55*c.activity_score + .15*c.pred_bbb_martins + .10*(1-c.pred_herg)
            + .08*(.5*c.pred_hia_hou + .5*c.pred_bioavailability_ma)
            + .07*(1-c.pred_pgp_broccatelli) + .05*c.qed)


def top_selection(c):
    passed = c[c.passes_filters].sort_values(
        ['composite_score','activity_score','pred_bbb_martins','pred_herg'], ascending=[False,False,False,True])
    picked, counts = [], Counter()
    for row in passed.to_dict('records'):
        key = row['scaffold'] or row['smiles']
        if counts[key] < 2:
            picked.append(row)
            counts[key] += 1
        if len(picked) == 20:
            break
    return picked


def environment():
    names = {'numpy':'numpy','pandas':'pandas','scipy':'scipy','scikit-learn':'sklearn',
             'xgboost':'xgboost','rdkit':'rdkit','joblib':'joblib','threadpoolctl':'threadpoolctl',
             'narwhals':'narwhals','python-dateutil':'dateutil','six':'six'}
    imported = {name:importlib.import_module(module) for name,module in names.items()}
    versions = {name:str(module.__version__) for name,module in imported.items()}
    distributions = defaultdict(list)
    for dist in metadata.distributions():
        name = dist.metadata['Name'].lower().replace('_','-')
        if name in names:
            distributions[name].append({'version':dist.version,'metadata_path':str(dist._path)})
    return {'python': platform.python_version(), 'python_full': sys.version,
            'executable': sys.executable, 'platform': platform.platform(),
            'machine': platform.machine(), 'packages': versions,
            'version_pin_basis':'Actual imported module __version__; all distribution metadata recorded separately because stale duplicate dist-info exists',
            'distribution_metadata':dict(distributions),
            'duplicate_distribution_metadata':{n:rows for n,rows in distributions.items() if len(rows)>1},
            'module_locations': {names[name]:module.__file__ for name,module in imported.items()},
            'rdkit_sa_score_auxiliary_hashes': {p.name: sha(p) for p in (
                Path(sascorer.__file__), Path(sascorer.__file__).parent/'fpscores.pkl.gz')}}


def lock_text(env):
    lines = ['# Observed science recheck environment; no installation/download performed.',
             '# Python=='+env['python']+'; '+env['machine']+'; '+env['platform'],
             '# Generated by tools/verify_science.py --write-supplements.',
             '# Pins use actual imported module versions, not first matching dist-info metadata.',
             '# Full metadata paths and SA_Score data hashes are in recheck_science.json.',
             '# Exact observed versions, not an original training-time or wheel-hash lock.',
             '# RDKit SA_Score and its fpscores.pkl.gz are supplied by this RDKit distribution.']
    lines.extend('# Duplicate metadata '+name+': '+', '.join(r['version'] for r in rows)
                 +'; loaded module '+env['packages'][name]
                 for name,rows in sorted(env['duplicate_distribution_metadata'].items()))
    return '\n'.join(lines + [name+'=='+version for name,version in sorted(env['packages'].items())])+'\n'


def annotation_rows(top_strings, modeling, split_tables):
    active_index = defaultdict(list)
    for target, df in modeling.items():
        for row in df[df.label == 1].to_dict('records'):
            mol = Chem.MolFromSmiles(row['smiles'])
            active_index[canonical(mol, False)].append((target, row, mol))
    additions = []
    for row in top_strings:
        mol = Chem.MolFromSmiles(row['smiles'])
        iso = canonical(mol)
        matches = active_index[canonical(mol, False)]
        exact = [r['molecule_chembl_id'] for _, r, m in matches if canonical(m) == iso]
        unspecified = [r['molecule_chembl_id'] for _, r, m in matches
                       if any(tag == '?' for _,tag in Chem.FindMolChiralCenters(m, includeUnassigned=True))]
        seed_split = split_tables[row['target_context'].lower()].set_index('molecule_chembl_id').loc[row['seed_id'], 'split']
        centers = Chem.FindMolChiralCenters(mol, includeUnassigned=True)
        unassigned = any(tag == '?' for _,tag in centers)
        flags = ['Pgp=inhibition','exploratory_ranking',
                 'posthoc_hERG_soft_penalty','no_experimental_validation','probability_calibration_not_established',
                 'ADMET_feature_leakage_present','RDKit_analog_enumeration']
        if float(row['pred_herg']) > .6:
            flags.append('hERG_ge_0.60_original_hard_standard_failed')
        if unspecified:
            flags += ['known_structure_stereochemistry_unspecified','novelty_not_established']
        if unassigned:
            flags.append('candidate_stereochemistry_unspecified')
        additions.append({'audit_version': 'v2', 'pgp_endpoint': 'inhibition',
                          'ranking_interpretation': 'exploratory_ranking',
                          'original_rank_preserved': 'true', 'original_hERG_hard_threshold': '<=0.60',
                          'hERG_ge_0_60': str(float(row['pred_herg']) >= .6).lower(),
                          'passes_original_hERG_hard_standard': str(float(row['pred_herg']) <= .6).lower(),
                          'scientific_acceptance': 'requires_revision',
                          'molecule_sha256_canonical_isomeric_smiles': hashlib.sha256(iso.encode('utf-8')).hexdigest(),
                          'seed_dataset_split': str(seed_split),
                          'candidate_chiral_centers': json.dumps(centers, ensure_ascii=False, separators=(',',':')),
                          'candidate_has_unassigned_chirality': str(unassigned).lower(),
                          'exact_isomeric_known_active_ids': '|'.join(exact),
                          'nonisomeric_known_active_ids': '|'.join(r['molecule_chembl_id'] for _,r,_ in matches),
                          'known_match_has_unspecified_chirality': str(bool(unspecified)).lower(),
                          'known_unspecified_chirality_ids': '|'.join(unspecified),
                          'molecular_novelty_status': 'not_established' if matches else 'not_established_by_local_match_screen',
                          'audit_flags': '|'.join(flags)})
    return additions


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, help='New JSON filename under 06_report; never a historical/audit path')
    parser.add_argument('--write-supplements', action='store_true', help='Write only audited v2 top20 and observed dependency lock')
    parser.add_argument('--allow-omitted-history', action='append', default=[],
                        choices=tuple(OMITTABLE_NONSCIENCE_HISTORY),
                        help='Explicitly allow an absent non-science helper in a share package; logged as omitted/unverified, never hash-matched')
    args = parser.parse_args()
    root = args.project.resolve()
    output = (args.output if args.output and args.output.is_absolute() else root/(args.output or '06_report/recheck_science.json')).resolve()
    initial = integrity(root, args.allow_omitted_history)
    protected = {r['file']: r['actual_sha256'] for r in initial if not r['authorized_omission']}
    for rel in ('checksums.sha256','manifest_root.md','06_report/science_audit.md','06_report/science_audit.json'):
        protected[rel] = sha(root/rel)
    if output.parent != (root/'06_report').resolve() or output.suffix != '.json' or not output.name.startswith('recheck_science') or output.relative_to(root).as_posix() in protected:
        parser.error('--output must be a nonhistorical JSON filename directly under 06_report')
    started = time.monotonic()
    env = environment()
    report = {'schema_version': 2, 'recheck_time_utc': datetime.now(timezone.utc).isoformat(),
              'scope': 'Offline independent saved-model inference, label/split/feature leakage/generation/rank/hash verification; no fit, downloads, cloud, credentials or human signatures.',
              'environment': env, 'script_sha256': sha(Path(__file__)),
              'input_audit_sha256': protected['06_report/science_audit.json'],
              'tolerances': {'metrics_abs': 1e-7, 'candidate_descriptors_abs': 1e-10,
                             'csv_prediction_roundtrip': 'exact float32 equality', 'score_abs': 2e-7},
              'historical_integrity_before': initial,
              'explicit_non_science_omission_options': args.allow_omitted_history,
              'targets': {}, 'admet': {}}
    try:
        check('historical_checksum_entries', len(initial) == 78 and all(r['match'] or r['authorized_omission'] for r in initial),
              {'verified':sum(r['match'] for r in initial),
               'authorized_but_unverified_omissions':[r['file'] for r in initial if r['authorized_omission']],
               'all_78_historical_hashes_verified':all(r['match'] for r in initial)})
        metrics = load_json(root/'03_models/metrics.json')
        model_hashlist = {line.split()[1]:line.split()[0] for line in (root/'03_models/model_hashes.txt').read_text().splitlines()}
        models, model_results = {}, []
        for category in ('targets','admet'):
            for name,info in metrics[category].items():
                path = root/'03_models'/info['model_file']
                actual = sha(path)
                model = xgb.Booster(params={'nthread':4})
                model.load_model(str(path))
                models[name] = model
                ok = actual == info['model_sha256'] == model_hashlist[info['model_file']]
                best_ok = int(model.attr('best_iteration')) == info['metrics']['best_iteration']
                check(name+'.model_hash_features_iteration', ok and best_ok and model.num_features() == 2058)
                model_results.append({'name':name,'file':info['model_file'],'sha256':actual,
                                      'hashes_match':ok,'load_ok':True,'features':model.num_features(),
                                      'best_iteration':model.attr('best_iteration'),'trees':model.num_boosted_rounds()})
        report['models'] = model_results
        modeling, splits = {}, {}
        for target in ('bace1','gsk3b'):
            print('Rechecking target',target,flush=True)
            raw = pd.read_csv(root/f'02_data/chembl_activity_{target}.csv')
            data = pd.read_csv(root/f'02_data/chembl_modeling_{target}.csv').fillna({'scaffold':''})
            modeling[target] = data
            usable = raw.dropna(subset=['pchembl_value','canonical_smiles'])
            usable = usable[usable.pchembl_value.between(3,11)]
            grouped = usable.groupby('molecule_chembl_id',sort=False)
            med = grouped.pchembl_value.median().reindex(data.molecule_chembl_id).to_numpy()
            label = np.where(med >= 6,1,np.where(med <= 5,0,-1))
            mols = [Chem.MolFromSmiles(s) for s in data.smiles]
            check(target+'.raw_medians_and_labels',np.allclose(med,data.median_pchembl,atol=1e-12,rtol=0) and np.array_equal(label,data.label))
            check(target+'.raw_group_coverage',list(grouped.groups) == data.molecule_chembl_id.tolist())
            check(target+'.canonical_and_scaffold',all(canonical(m)==s and scaffold(m)==sc for m,s,sc in zip(mols,data.smiles,data.scaffold)))
            eligible = data[data.label.isin([0,1])].reset_index(drop=True)
            saved = pd.read_csv(root/f'02_data/split_{target}.csv').fillna({'scaffold':''})
            splits[target] = saved
            parts,labels,groups = reconstruct_split(eligible.smiles.tolist(),eligible.scaffold.tolist())
            check(target+'.persisted_split_all_rows',saved[eligible.columns.intersection(saved.columns)].equals(eligible[eligible.columns.intersection(saved.columns)]) and labels.tolist()==saved.split.tolist())
            mols = [Chem.MolFromSmiles(s) for s in eligible.smiles]
            X = features(mols)
            result = metric_recheck(target,metrics['targets'][target],X,eligible.label.to_numpy(),parts,'classification',models[target])
            result.update({'raw_records':len(raw),'raw_ic50_pchembl_ge6':int(((raw.standard_type=='IC50') & (raw.pchembl_value>=6)).sum()),
                           'raw_pchembl_outside_3_11':int((~raw.pchembl_value.between(3,11)).sum()),
                           'modeling_rows_including_gray':len(data),'label_counts':{str(k):int(v) for k,v in Counter(label).items()},
                           'molecules_with_active_and_inactive_raw_assays':int(sum(g.pchembl_value.min()<=5 and g.pchembl_value.max()>=6 for _,g in grouped)),
                           'split_counts':{k:len(v) for k,v in parts.items()},'group_overlap':overlap(groups,labels),
                           'nonempty_scaffold_overlap':overlap(eligible.scaffold,labels,True),
                           'literal_scaffold_overlap_including_empty':overlap(eligible.scaffold,labels),
                           'canonical_structure_overlap':overlap([canonical(m) for m in mols],labels),
                           'feature_leakage':leakage(X,labels)})
            report['targets'][target] = result
        for name,info in metrics['admet'].items():
            print('Rechecking ADMET',name,flush=True)
            raw = pd.read_csv(root/f'02_data/tdc_{name}.csv',sep='\t')
            parsed = [Chem.MolFromSmiles(s) for s in raw.Drug.astype(str)]
            keep = [i for i,m in enumerate(parsed) if m is not None]
            data = raw.iloc[keep].reset_index(drop=True)
            mols = [parsed[i] for i in keep]
            scafs = [scaffold(m) for m in mols]
            parts,labels,groups = reconstruct_split(data.Drug.astype(str).tolist(),scafs)
            X = features(mols)
            y = data.Y.to_numpy(dtype=float)
            if info['task']=='classification':
                check(name+'.binary_labels',set(y).issubset({0.,1.}))
                y = y.astype(int)
            result = metric_recheck(name,info,X,y,parts,info['task'],models[name])
            result.update({'raw_rows':len(raw),'valid_rows':len(data),'invalid_rows':len(raw)-len(data),
                           'split_counts':{k:len(v) for k,v in parts.items()},
                           'reconstructed_split_sha256_of_json_labels':hashlib.sha256(json.dumps(labels.tolist(),separators=(',',':')).encode()).hexdigest(),
                           'split_row_assignments':labels.tolist(),
                           'source_row_indices_zero_based':keep,
                           'group_overlap':overlap(groups,labels),'nonempty_scaffold_overlap':overlap(scafs,labels,True),
                           'literal_scaffold_overlap_including_empty':overlap(scafs,labels),
                           'canonical_structure_overlap':overlap([canonical(m) for m in mols],labels),
                           'nonisomeric_structure_overlap':overlap([canonical(m,False) for m in mols],labels),
                           'feature_leakage':leakage(X,labels)})
            leaked = set(result['feature_leakage']['train_equivalent_test_rows'])
            if leaked:
                te = [i for i in parts['test'] if i not in leaked]
                result['fixed_model_exclusion_sensitivity'] = evaluate(y[te],infer(models[name],X[te],info),info['task'])
                result['sensitivity_limit'] = 'Same saved model; no retraining or early-stopping repair; not a clean benchmark.'
            report['admet'][name] = result
        # Manifest tables are verified from their own persisted entries, not audit results.
        manifest_rows = []
        for rel in ('01_literature/manifest_task1.md','02_data/manifest_task2_data.md',
                    '03_models/manifest_task2_models.md','04_generation/manifest_task3.md','manifest_root.md'):
            for line in (root/rel).read_text(encoding='utf-8').splitlines():
                if not line.startswith('|') or not re.search(r'[0-9a-f]{64}',line):
                    continue
                cells = [s.strip().strip('`') for s in line.strip('|').split('|')]
                hash_cell = next((c for c in cells if re.fullmatch(r'[0-9a-f]{64}',c)),None)
                file_cell = cells[0]
                path = root/file_cell
                if not path.is_file():
                    path = (root/rel).parent/file_cell
                if not path.resolve().is_relative_to(root):
                    raise ValueError('Unsafe manifest path')
                matched = path.is_file() and sha(path)==hash_cell
                byte_cells = [int(c) for c in cells[1:] if c.isdecimal()]
                bytes_ok = path.stat().st_size == byte_cells[0] if byte_cells and path.is_file() else None
                manifest_rows.append({'manifest':rel,'file':file_cell,'hash_match':matched,'byte_count_match':bytes_ok})
        report['manifest_tables'] = manifest_rows
        check('manifest_tables',len(manifest_rows)==46 and all(r['hash_match'] and r['byte_count_match'] is not False for r in manifest_rows))
        params = FilterCatalogParams()
        params.AddCatalog(FilterCatalogParams.FilterCatalogs.PAINS)
        pains = FilterCatalog(params)
        seeds,seed_details = {},{}
        for target,data in modeling.items():
            selected,max_sim = select_seeds(data)
            seeds[target.upper()] = selected
            assignment = splits[target].set_index('molecule_chembl_id').split.to_dict()
            seed_details[target] = {'count':len(selected),'ids':[r['molecule_chembl_id'] for r in selected],
                                    'splits':[assignment[r['molecule_chembl_id']] for r in selected],
                                    'max_pairwise_tanimoto':max_sim,'selection':'QED descending greedy diversity, not MaxMin'}
            check(target+'.seed_diversity',len(selected)==12 and max_sim<.45)
        c = regenerate(seeds,pains)
        generated = pd.read_csv(root/'04_generation/generated_candidates.csv').fillna({'seed_scaffold':''})
        check('generation.all_columns_and_order',c.equals(generated))
        scored = pd.read_csv(root/'04_generation/scored_candidates.csv').fillna({'seed_scaffold':'','scaffold':''})
        check('generation.scored_candidate_order',c.smiles.tolist()==scored.smiles.tolist())
        mols = [Chem.MolFromSmiles(s) for s in c.smiles]
        X = features(mols)
        prediction_details = {}
        for category in ('targets','admet'):
            for name,info in metrics[category].items():
                col = 'pred_'+name.lower()
                predicted = infer(models[name],X,info)
                c[col] = predicted
                exact = np.array_equal(predicted,scored[col].to_numpy(dtype=np.float32))
                check(col+'.all_candidate_float32_predictions',exact)
                prediction_details[col] = {'float32_exact':exact,'max_csv_decimal_abs_difference':float(np.max(np.abs(predicted-scored[col].to_numpy())))}
        c['primary_target'] = np.where(c.pred_bace1>=c.pred_gsk3b,'BACE1','GSK3B')
        c['activity_score'] = c[['pred_bace1','pred_gsk3b']].max(axis=1)
        for name,fn in (('qed',QED.qed),('sa',sascorer.calculateScore),('mw',Descriptors.MolWt),('logp',Descriptors.MolLogP),('scaffold',scaffold)):
            c[name] = [fn(m) for m in mols]
            if name!='scaffold':
                check(name+'.candidate_descriptors',np.allclose(c[name],scored[name],atol=1e-10,rtol=0))
            else:
                check('candidate_scaffolds',c[name].tolist()==scored[name].tolist())
        masks = original_filters(c)
        c['passes_filters'] = np.logical_and.reduce(list(masks.values()))
        c['composite_score'] = composite(c)
        check('generation.filter_mask',np.array_equal(c.passes_filters,scored.passes_filters))
        check('generation.composite_score',np.allclose(c.composite_score,scored.composite_score,atol=2e-7,rtol=0))
        top_path = root/'04_generation/top20.csv'
        with top_path.open(encoding='utf-8',newline='') as stream:
            reader = csv.DictReader(stream)
            original_columns = list(reader.fieldnames)
            top_strings = list(reader)
        top = pd.read_csv(top_path)
        picked = top_selection(c)
        check('top20.original_rank_order', [r['smiles'] for r in picked]==top.smiles.tolist() and top['rank'].tolist()==list(range(1,21)))
        # Check every persisted top20 cell against its scored source row (original float32 text may differ).
        score_map = scored.set_index('smiles', drop=False)
        top_deltas = {}
        for col in scored.columns:
            expected = score_map.loc[top.smiles,col].to_numpy()
            if pd.api.types.is_numeric_dtype(scored[col]) and not pd.api.types.is_bool_dtype(scored[col]):
                delta = float(np.max(np.abs(top[col].to_numpy()-expected)))
                top_deltas[col] = delta
                check('top20.source.'+col,delta<=3e-7)
            else:
                check('top20.source.'+col,top[col].fillna('').tolist()==list(expected))
        manifest = {t:{'file':metrics['targets'][t]['model_file'],'sha256':sha(root/'03_models'/metrics['targets'][t]['model_file'])} for t in ('bace1','gsk3b')}
        manifest['admet'] = {n:{'sha256':sha(root/'03_models'/i['model_file'])} for n,i in metrics['admet'].items()}
        bundle = hashlib.sha256(json.dumps(manifest,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        generation_metadata = load_json(root/'04_generation/generation_metadata.json')
        check('top20.bundle_hash',all(top.scoring_bundle_sha256==bundle) and generation_metadata['scoring_bundle_sha256']==bundle)
        for target in ('bace1','gsk3b'):
            check('top20.'+target+'_hash',all(top['model_'+target+'_sha256']==manifest[target]['sha256']))
        annotations = annotation_rows(top_strings,modeling,splits)
        buffer = io.StringIO(newline='')
        writer = csv.DictWriter(buffer,fieldnames=original_columns+list(annotations[0]),lineterminator='\n')
        writer.writeheader()
        for original,extra in zip(top_strings,annotations):
            writer.writerow({**original,**extra})
        expected_csv = buffer.getvalue()
        expected_lock = lock_text(env)
        if args.write_supplements:
            (root/SUPPLEMENTS[0]).write_text(expected_csv,encoding='utf-8',newline='')
            (root/SUPPLEMENTS[1]).write_text(expected_lock,encoding='utf-8',newline='')
        check('v2.annotated_top20_expected_content',(root/SUPPLEMENTS[0]).is_file() and (root/SUPPLEMENTS[0]).read_text(encoding='utf-8')==expected_csv)
        if (root/SUPPLEMENTS[0]).is_file():
            with (root/SUPPLEMENTS[0]).open(encoding='utf-8',newline='') as stream:
                annotated_reader = csv.DictReader(stream)
                annotated_columns = list(annotated_reader.fieldnames)
                annotated = list(annotated_reader)
            check('v2.original_columns_prefix_and_string_cells_preserved',annotated_columns[:len(original_columns)]==original_columns and len(annotated)==len(top_strings) and all(all(a[k]==b[k] for k in original_columns) for a,b in zip(annotated,top_strings)))
        check('v2.environment_lock',(root/SUPPLEMENTS[1]).is_file() and (root/SUPPLEMENTS[1]).read_text(encoding='utf-8')==expected_lock)
        report['generation'] = {'generated_rows':len(c),'passes_current_historical_filters':int(c.passes_filters.sum()),
                                'seeds':seed_details,'predictions':prediction_details,'top20_source_numeric_max_deltas':top_deltas,
                                'bundle_sha256':bundle,'top20_rows':len(top),'top20_unique_canonical':len({canonical(Chem.MolFromSmiles(s)) for s in top.smiles}),
                                'top20_scaffolds':len(set(top.scaffold)),'top20_max_per_scaffold':max(Counter(top.scaffold).values()),
                                'top20_PAINS_hits':sum(pains.HasMatch(Chem.MolFromSmiles(s)) for s in top.smiles),
                                'hERG_all_candidates_range':[float(c.pred_herg.min()),float(c.pred_herg.max())],
                                'hERG_top20_range':[float(top.pred_herg.min()),float(top.pred_herg.max())],
                                'candidate_count_hERG_le_0_60':int((c.pred_herg<=.60).sum()),
                                'top20_count_passing_original_hERG_hard_standard':int((top.pred_herg<=.60).sum()),
                                'bioavailability_filter_excluded_count':int((~masks['bioavailability']).sum()),
                                'annotations':annotations}
        audit = load_json(root/'06_report/science_audit.json')
        official = audit['literature']['official_tool_recheck']
        # Reuse official evidence recorded by the prior audit; do not claim a new fetch/search.
        report['evidence_basis'] = {'origin':'Existing science_audit.json official evidence; no network re-fetch in this run',
                                    'audit_official_records':official['records'],
                                    'complete_recovered_abstracts':official['complete_recovered_abstracts'],
                                    'rolling_five_year_window_fixed_as_of':'2021-11-13 through 2026-11-13',
                                    'unambiguously_outside_window':['33006491','33831349'],
                                    'date_policy':'First electronic publication where fully recorded; otherwise print date; incomplete boundary dates remain pending',
                                    '34323388_boundary_status':'print 2021-Dec inside; first-electronic eligibility not established by saved official evidence',
                                    'pgp':{'endpoint':'inhibition','source_url':PGP_URL,'historical_label':metrics['admet']['Pgp_Broccatelli']['label']}}
        for name,result in report['admet'].items():
            previous = audit.get('feature_leakage_independent_validation',{}).get(name,{})
            if previous:
                check(name+'.leakage_rows_reproduce_audit',result['feature_leakage']['train_equivalent_test_rows']==previous['train_exact_feature_leaked_test_rows'] and result['feature_leakage']['train_equivalent_validation_rows']==previous['train_exact_feature_leaked_validation_rows'])
        check('top20.rank10_known_stereochemistry_flag',annotations[9]['known_unspecified_chirality_ids']=='CHEMBL2012006')
        for rel in DOCS:
            check('supplement.exists.'+rel,(root/rel).is_file())
        evidence_path = root/'01_literature/evidence_corrections_v2.md'
        if evidence_path.is_file():
            evidence_text = evidence_path.read_text(encoding='utf-8')
            check('literature.two_official_abstracts_transcribed_exactly',all(r['abstract'] in evidence_text for r in official['complete_recovered_abstracts']))
            check('literature.all_selected_pmids_documented',all(r['pmid'] in evidence_text for r in official['records']))
        check('historical_checksum_list_matches_prior_audit',sha(root/'checksums.sha256')==audit['hashes']['checksums_sha256'])
        report['scientific_acceptance'] = {
            'overall':'requires_revision',
            'Pgp_substrate_requirement':'not_met; saved endpoint is inhibition',
            'original_hERG_hard_standard':'not_met_by_all_20; no candidate <=0.60',
            'ADMET_no_feature_leakage_claim':'not_met; measured cross-split feature identity',
            'rolling_five_year_and_complete_abstract_claim':'not_met; explicit exclusions and corrected transcripts supplied',
            'candidate_activity_safety_and_novelty':'not_established; rank10 known structure has unspecified chirality',
            'public_generation_baseline_permission':'allowed by original user as clarified in this task',
            'actual_generation':'RDKit single-step reaction SMARTS analog enumeration',
            'MolMIM_unavailability':'historical self-report only; no actual model invocation/failure evidence',
            'ChemVAE_JT_VAE_priority_candidates':'not empirically tested',
            'CV_and_training_execution':'historical only; not retrained here',
            'two_human_AB_acceptance':'not_established; no human signatures created',
            'cloud_state':'outside scope; not accessed'}
    except Exception as exc:
        report['error'] = {'type':type(exc).__name__,'message':str(exc)}
        check('execution_completed',False,report['error'])
    finally:
        final = integrity(root, args.allow_omitted_history)
        changes = [rel for rel,before in protected.items() if not (root/rel).is_file() or sha(root/rel)!=before]
        check('historical_files_unchanged',not changes,changes)
        check('verifier_source_unchanged_during_run',sha(Path(__file__))==report['script_sha256'])
        report['historical_integrity_after'] = {'passed':sum(r['match'] for r in final),'total':len(final),
                                               'authorized_but_unverified_omissions':[r for r in final if r['authorized_omission']],
                                               'all_78_historical_hashes_verified':all(r['match'] for r in final),
                                               'changed_protected_files':changes,
                                               'checksums_sha256':sha(root/'checksums.sha256'),
                                               'root_manifest_sha256':sha(root/'manifest_root.md'),
                                               'audit_markdown_sha256':sha(root/'06_report/science_audit.md'),
                                               'audit_json_sha256':sha(root/'06_report/science_audit.json')}
        report['deliverable_hashes'] = {rel:sha(root/rel) for rel in (*SUPPLEMENTS,*DOCS) if (root/rel).is_file()}
        report['checks'] = CHECKS
        report['computational_reproduction'] = {'pass':all(c['pass'] for c in CHECKS),
                                               'checks_passed':sum(c['pass'] for c in CHECKS),'checks_total':len(CHECKS),
                                               'does_not_imply_scientific_acceptance':True}
        report['runtime_seconds'] = round(time.monotonic()-started,3)
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'output':str(output),'computational_reproduction':report['computational_reproduction'],
                      'scientific_acceptance':report.get('scientific_acceptance',{}).get('overall','execution_failed'),
                      'runtime_seconds':report['runtime_seconds']},ensure_ascii=False),flush=True)
    return 0 if report['computational_reproduction']['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
