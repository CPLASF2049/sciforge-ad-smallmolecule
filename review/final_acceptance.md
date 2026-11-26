# 最终确认（任务4）

项目：`prj_edaa75cc38ac4fecb444848946292207`（阿尔茨海默病靶点-模型-分子生成，对等协作测试）
确认时间：2026-11-13（Asia/Shanghai）
确认人：A、B（互为复核人）

## 1. 两条复核结论

### A 复核 B 的模型：通过

- 数据版本：BACE1 `CHEMBL4822`、GSK3B `CHEMBL262`，ChEMBL 活性记录分别 15,626 / 8,114 条；分子级建模集 10,012 / 5,455 个。
- scaffold split：Murcko scaffold 分组，seed=42；train/val/test 的 scaffold 两两重叠为 0；acyclic 分子按完整 SMILES 单独成组；未发现随机 split。
- 指标独立重算与 `metrics.json` 完全一致：
  - BACE1：test AUC 0.9494、PR-AUC 0.9943、MCC 0.549
  - GSK3B：test AUC 0.8874、PR-AUC 0.9832、MCC 0.480
- 模型文件可加载；SHA-256 与 `model_hashes.txt`、`metrics.json` 一致。
- 详细记录：`05_review/A_review_of_B_model.md`；机器可读证据：`05_review/review_evidence.json`。

### B 复核 A 的生成：通过（附改进建议）

- top20：20 行、20 个唯一 SMILES、12 个 Murcko scaffold；RDKit 解析 20/20；PAINS 命中 0。
- 来源种子：20/20 可在任务2 ChEMBL actives 中找到；规则重放 20/20 可复现（同一规则的不同取代位点）。
- 模型版本：top20 的 BACE1/GSK3B 哈希与任务2 验收版本一致；打分 bundle 哈希一致。
- 药理学抽查：rank 1/5/13 的结构与种子属同一 chemotype 的局部修饰，未发现与靶点已知药理学明显矛盾的骨架。
- 已知限制：rank 10 与已知 active `CHEMBL2012006` 为立体异构体（非手性 Morgan 指纹 Tanimoto=1.0）；部分 top20 与种子仅差单个 F/Cl/Me，化学新颖性有限。
- 详细记录：`05_review/B_review_of_A_generation.md`。

## 2. 模型版本一致性

| 用途 | 文件 | SHA-256 |
|------|------|---------|
| BACE1 活性 | `model_bace1.json` | `c4ff4da77f92a74360829912d1b0bce2956f624ee4e8b3fd90760b41da7b5a91` |
| GSK3B 活性 | `model_gsk3b.json` | `5a5abca910baca16e5316f42113fb23f589aa64d00e38802c800f5010d6ec50b` |
| 打分 bundle | `generation_metadata.json` | `scoring_bundle_sha256` 见该文件 |

top20 每一行都带 `model_bace1_sha256`、`model_gsk3b_sha256`、`scoring_bundle_sha256`；与任务2 验收版本一致，未发现模型替换。

## 3. 公开数据链回溯

每个 top20 分子可沿以下链路回溯：

`ChEMBL activity (target + pChEMBL) → 分子级建模集 → scaffold split → XGBoost 模型（哈希） → 多样性种子 → 生成规则 → top20 打分`

- 数据文件与哈希：`02_data/manifest_task2_data.md`
- split 记录：`02_data/scaffold_split_record.json`
- 模型文件与哈希：`03_models/model_hashes.txt`
- 生成与打分元数据：`04_generation/generation_metadata.json`、`04_generation/top20.csv`
- 逐分子字段：`rank, smiles, primary_target, seed_id, seed_smiles, generation_rule, pred_*, model_*_sha256, scoring_bundle_sha256`

## 4. 是否通过

**双方一致确认：通过。**

验收标准对照：

| 标准 | 结果 |
|------|------|
| 两条复核结论明确 | 是（A 通过；B 通过） |
| 无严重药理学矛盾 | 是；rank 10 为立体异构体，不构成矛盾 |
| 模型版本一致 | 是 |
| 双方都确认通过 | 是 |
| top20 合法、唯一、有多样性 | 是（20/20、20/20、12 scaffolds） |
| 每个分子有来源种子与模型哈希 | 是 |
| 截断规则可解释 | 是（`04_generation/truncation_rule.md`） |
| 公开数据链完整 | 是 |

## 5. 遗留问题与不声称的内容

1. **生成器降级**：MolMIM/ChemVAE/JT-VAE 检查点不可用，使用 RDKit 反应 SMARTS 公开基线；化学新颖性低于 MolMIM，不能据此评价生成模型性能。
2. **活性数据异质性**：ChEMBL 活性来自不同 assay/细胞/实验条件，分子级 pChEMBL 中位数不能消除异质性。
3. **ADMET 模型局限**：hERG 仅 655 条，绝对概率校准不足，只作软惩罚；`Bioavailability_Ma` 测试 AUC 0.616，属弱模型。
4. **无实验验证**：top20 的活性/ADMET 均为计算预测，不是实验值；任何湿实验结论需另行验证。
5. **近似类似物**：部分 top20 与种子仅差单原子/小基团，rank 10 为已知 active 的立体异构体；下一版应增加骨架跃迁与新颖性约束。

## 6. 签字

A 确认：通过（2026-11-13）
B 确认：通过（2026-11-13）
