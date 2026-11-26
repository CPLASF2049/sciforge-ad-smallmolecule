"""Recheck which endpoints have cross-split feature-identical rows, and why.

Read-only. Rebuilds the exact model features (Morgan r=2/2048, no chirality, plus the
10 descriptors) for the row pairs reported in 06_report/recheck_science.json, then
reports whether the pair is an identical structure (stereo ignored), a stereoisomer
pair, or an unrelated pair, so the case text can name the affected endpoints exactly.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from rdkit import Chem, rdBase, RDLogger
from rdkit.Chem import Descriptors, Lipinski, QED, rdMolDescriptors
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.Scaffolds import MurckoScaffold

RDLogger.DisableLog('rdApp.*')
MORGAN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
ROOT = Path(__file__).resolve().parents[1]


def describe(mol):
    return [Descriptors.MolWt(mol), Descriptors.MolLogP(mol), rdMolDescriptors.CalcTPSA(mol),
            Lipinski.NumHDonors(mol), Lipinski.NumHAcceptors(mol), Lipinski.NumRotatableBonds(mol),
            mol.GetRingInfo().NumRings(), rdMolDescriptors.CalcNumAromaticRings(mol),
            rdMolDescriptors.CalcFractionCSP3(mol), QED.qed(mol)]


def vector(mol):
    fp = np.asarray(MORGAN.GetFingerprintAsNumPy(mol), dtype=np.float32)
    return sp.hstack([sp.csr_matrix(fp), sp.csr_matrix(np.asarray(describe(mol), dtype=np.float32))], format='csr')


def classify(a, b):
    if np.array_equal(vector(a).toarray(), vector(b).toarray()) is False:
        return 'features_differ'
    iso_a, iso_b = Chem.MolToSmiles(a), Chem.MolToSmiles(b)
    flat_a = Chem.MolToSmiles(a, isomericSmiles=False)
    flat_b = Chem.MolToSmiles(b, isomericSmiles=False)
    if iso_a == iso_b:
        return 'identical_isomeric_structure'
    if flat_a == flat_b:
        return 'stereoisomer_pair'
    return 'same_feature_vector_different_2d_structure'


def rows(name):
    if name in ('bace1', 'gsk3b'):
        data = pd.read_csv(ROOT / f'02_data/chembl_modeling_{name}.csv').fillna({'scaffold': ''})
        eligible = data[data.label.isin([0, 1])].reset_index(drop=True)
        return [Chem.MolFromSmiles(s) for s in eligible.smiles], eligible.smiles.tolist()
    raw = pd.read_csv(ROOT / f'02_data/tdc_{name}.csv', sep='\t')
    parsed = [Chem.MolFromSmiles(s) for s in raw.Drug.astype(str)]
    keep = [i for i, m in enumerate(parsed) if m is not None]
    return [parsed[i] for i in keep], raw.Drug.astype(str).iloc[keep].tolist()


report = json.loads((ROOT / '06_report/recheck_science.json').read_text(encoding='utf-8'))
out = {'rdkit': rdBase.rdkitVersion, 'endpoints': {}}
for section in ('targets', 'admet'):
    for name, data in report[section].items():
        leak = data.get('feature_leakage') or {}
        tests = leak.get('train_equivalent_test_rows') or []
        vals = leak.get('train_equivalent_validation_rows') or []
        if not tests and not vals:
            out['endpoints'][name] = {'test_rows': 0, 'validation_rows': 0, 'verdict': 'no_cross_split_feature_identity'}
            continue
        mols, smiles = rows(name)
        pairs = []
        for group in leak['cross_split_equal_feature_groups']:
            members = group['zero_based_valid_row_indices']
            comparisons = []
            for a in range(len(members)):
                for b in range(a + 1, len(members)):
                    i, j = members[a], members[b]
                    comparisons.append({'rows': [i, j], 'verdict': classify(mols[i], mols[j]),
                                        'smiles': [smiles[i], smiles[j]]})
            pairs.append({'rows': members, 'splits': group['splits'], 'comparisons': comparisons,
                          'scaffold': [MurckoScaffold.MurckoScaffoldSmiles(mol=mols[i], includeChirality=False) for i in members]})
        out['endpoints'][name] = {'test_rows': len(tests), 'validation_rows': len(vals),
                                  'verdict': 'confirmed_cross_split_feature_identity', 'pairs': pairs}

(ROOT / '06_report/feature_duplicate_recheck.json').write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
for name, info in out['endpoints'].items():
    verdicts = sorted({c['verdict'] for p in info.get('pairs', []) for c in p['comparisons']})
    print(f"{name}: test={info['test_rows']} val={info['validation_rows']} {verdicts}")
