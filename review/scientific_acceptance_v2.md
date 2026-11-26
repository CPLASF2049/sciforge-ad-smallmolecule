# AD_Project 科学修订验收补充 v2

日期：2026-11-13（Asia/Shanghai）。本文件是 AI 执行的追加科学复核说明，依据[独立科学审计](<../06_report/science_audit.md>)、[审计机器证据](<../06_report/science_audit.json>)和新增[独立重查结果](<../06_report/recheck_science.json>)；没有代表 A/B 真人作出签字或科学批准。[历史最终确认](<final_acceptance.md>)作为历史记录原样保留。

**验收结论：本地计算链可复现；用户完整科学验收仍需返修（`requires_revision`）。** 保存的模型、测试推理、反应枚举、原始 top20 排序和完整性能够核验，不足以证明候选活性、安全性、临床疗效、新颖性或两位真人独立审查已经通过。本补充的交付目标是把可复现结果和科学缺口如实固定。

## 本轮交付与保护范围

| 新增交付 | 用途 |
|---|---|
| [本科学验收补充](<scientific_acceptance_v2.md>) | 给出可采用的计算结论、返修条件及验收边界 |
| [top20_audited_v2.csv](<../04_generation/top20_audited_v2.csv>) | 保留原 top20 全部列、顺序和原字符串数值，仅追加语义、hERG、手性、谱系与验收 flags |
| [文献证据勘误](<../01_literature/evidence_corrections_v2.md>) | 明确滚动五年、PMID 结果归属、研究人口及两篇完整摘要转录 |
| [独立验证脚本](<../tools/verify_science.py>) | 从现有本地快照与保存模型独立复算，无需运行原训练/生成脚本 |
| [机器复核结果](<../06_report/recheck_science.json>) | 保存逐项判定、指标、泄漏行、ADMET 重构 split、原始文件前后哈希及新交付哈希 |
| [科学依赖版本锁](<../06_report/requirements-science-lock.txt>) | 固定本次实际使用的 Python/科学包版本；纯文本，未使用 Office 环境 |

原[78 项历史哈希清单](<../checksums.sha256>)的覆盖文件、清单自身、[根 manifest](<../manifest_root.md>)及两份既有审计报告均受重查脚本的前后哈希保护。本轮只新增上述补充，不重写历史排名、模型、数据、声明或签字；不会把新文件追加进历史清单而改变其历史含义。新文件哈希在重查 JSON 中单独记录，JSON 自身不纳入其自身哈希，以免循环依赖。

## 可复现的计算结果及解释边界

独立脚本重新实现 Morgan radius 2、2048 bits（默认不含手性）加 10 项 RDKit 描述符，采用 float32 稀疏矩阵；用 seed 42 和历史规则重建 scaffold 分组及无环例外，加载保存的 XGBoost 模型，推理至 `best_iteration+1`。它不导入或执行原训练、数据拉取、云端或生成脚本。

| 计算项 | 可核验结果 | 科学解释边界 |
|---|---|---|
| 历史完整性 | 78/78 文件与原清单一致；根 manifest、清单和审计文件未变 | 哈希证明本地自洽，不能补齐上游 release、完整原始响应或训练执行证明 |
| 模型 | 两个活性、八个 ADMET 模型可加载，模型文件、记录与版本哈希相符 | CV 各折模型未保存；本轮没有重训、调参或复核完整训练过程 |
| 标签 | BACE1：active 7304、inactive 779、灰区 1929；GSK3B：active 3697、inactive **374**、灰区 **1384** | 原日志把 GSK3B 灰区误作阴性；修订说明纠正，历史日志不覆盖 |
| 活性划分 | 保存的 BACE1/GSK3B split 可逐行复现；split_group 与非空 Murcko scaffold 无交叉 | 无环分子以完整 SMILES 各自分组；字面空 scaffold 在 train/test 同现，不能写成所有 scaffold 均无交叉 |
| 测试推理 | BACE1/GSK3B 记录指标可复现；ADMET 误差在 10⁻⁷ 数值容限内 | 保存模型推理自洽不等于独立外部验证或概率校准 |
| 生成 | 每靶点 12 个种子、301 个 RDKit 单步类似物，字段和顺序可重放 | QED 降序贪心多样性选择，不能精确称为 MaxMin；17/20 top20 来自训练种子、3/20 来自验证种子，不是独立从头生成评测 |
| 原规则打分与 top20 | 10 列预测转回 float32 后相等；234 个通过历史当前过滤；原 top20 顺序及模型 bundle 可复现 | 保留历史探索规则，不改变排名模型、权重或候选顺序，不把原 `passes_filters=True` 当科学验收通过 |
| 结构检查 | 20 个可解析且规范异构 SMILES 唯一；12 个 scaffold、每个最多 2 个；PAINS 0 | 这些结构筛查不能证明合成可行、安全、新颖或真实活性 |

活性建模使用分子级 pChEMBL 中位数：≥6 为阳性、≤5 为阴性、5–6 为灰区。原始记录还包括 IC50/Ki/Kd/EC50；14 条 BACE1 原记录落在 [3,11] 之外被排除；66 个 BACE1 和 26 个 GSK3B 分子存在原测定同时跨越阴/阳阈值。中位数聚合可复现，但不能消除 assay 异质性、功能效应方向与冲突。若原需求字面只拉 pChEMBL≥6，现有负类与灰区构造属于需明确接受的补充建模设计。

| 测试集解释 | BACE1 | GSK3B |
|---|---:|---:|
| n / 阳性 / 阴性 | 1618 / 1467 / 151 | 822 / 735 / 87 |
| ROC-AUC | 0.949372 | 0.887403 |
| 历史 `PR-AUC`，实际 average precision | 0.994316 | 0.983228 |
| 随机排序 AP 基线（阳性率） | 0.906675 | 0.894161 |
| MCC | 0.548975 | 0.480117 |
| 特异度 / 灵敏度 | 46.36% / 98.23% | 27.59% / 99.73% |
| F1 / 全判阳性 F1 基线 | 0.964202 / 0.951053 | 0.957544 / 0.944123 |

高 AP/F1 必须结合高度不平衡的基线解释。没有候选实验、独立外部集合、置信区间或正式概率校准评估；不能把 hERG 预测值称作实测阻断率，也不能把“未做校准”误写成已经实测证明“校准不足”。

## 必须保留的返修项

| 项目 | 本补充明确纠正或实测的事实 | 科学验收状态与后续要求 |
|---|---|---|
| P-gp 端点 | [TDC 官方](https://tdcommons.ai/single_pred_tasks/adme/#pgp-p-glycoprotein-inhibition-broccatelli-et-al)定义为 **inhibition**；原字段值不变，只修正解释 | 原“底物/外排”需求没有由此模型验证。若确需底物端点，需另行匹配端点和数据，不能把低抑制模型分数解释为低外排 |
| hERG 原硬标准 | 301 个候选预测约 0.61935–0.80692；**0 个≤0.60**；top20 约 0.61935–0.80557，**20/20 未达原标准** | 全部标为 `exploratory_ranking` 和原 hERG 硬标准失败；不存在已验证安全的 top20 |
| hERG 规则历史 | 历史报告记录发现硬过滤清空候选后改成软惩罚，与“预先声明、不是事后放宽”矛盾 | 探索性调整可据实保留；下一轮必须先冻结标准和变更理由，不能追溯性伪造预注册 |
| ADMET 泄漏 | CYP3A4：测试 2 条与训练完整 2058 维 float32 特征相同；溶解度：测试 23 条、验证 10 条 | “全链无泄漏”不成立；需在新版本划分前按模型可见结构/特征等价性分组，再另行训练评估。本轮只验证现有问题，没有修复划分或重训 |
| 固定模型敏感性 | 剔除泄漏测试行后 CYP3A4 AUC 约 0.901719→0.901577；溶解度 RMSE 约 1.237972→1.243186、R² 0.731911→0.729995 | 同一历史模型的事后敏感性分析，保留原早停结果，不能称作无泄漏新基准 |
| Bioavailability | 实际硬过滤 `>=0.30`；本轮排除 0/301；测试 AUC 0.615714、MCC 0，128 条测试全判阳性 | 原“非硬过滤”文字错误；本轮缺少实际筛选力，须按低证据强度解释 |
| 五年文献与摘要 | 固定 2021-11-13 至 2026-11-13；33006491/33831349 明确超窗；34323388 电子首发边界待核验；两篇摘要截断已准确转录 | 详见[文献修订](<../01_literature/evidence_corrections_v2.md>)。未完成全量重检、物种/研究人口重标或全部摘要修复，严格文献验收仍未通过 |
| PMID 结果归属 | 7C11 应归 37791598，33831349 是小鼠 APOE4 清除；TREM2 评论、健康志愿者和 MAPT 间接遗传证据不能升级为 AD 疗效或直接遗传研究 | 解释已纠正，仍需新版本完整筛查与可追溯证据表 |
| 手性与新颖性 | rank 10 忽略手性与 CHEMBL2012006 同结构；候选中心 R，已知记录中心 `?` | 未指定手性的记录可能包含该异构体，**不能说已证明两个不同立体异构体**；分子新颖性未确立。另对候选自身未指定手性的中心按行标记 |
| 来源与环境 | 本轮依赖已锁版本，重查保存 ADMET 重构逐行 split；原 ChEMBL release、activity_id、assay confidence 等不足 | 新锁是本次观察环境，不是历史训练 wheel 哈希锁；不能逆向补造历史来源或原训练证明 |
| 真人 A/B 验收 | 历史文件由单 agent 分角色模拟，脚本含模板确认 | 未确立两位真人独立审阅；本轮不代签。后续由本人阅读后作实际判断 |

## 生成方式与用户授权的准确表述

根据本次任务明确提供的原始用户要求，**MolMIM 不可用时允许公开生成基线**。因此使用公开 RDKit 基线的许可成立，无需再将这项许可限定为“只有本地代理约定”。实际完成的是 **12 条 reaction SMARTS 的单步类似物枚举**，每条只取前四组产物，并经过结构、PAINS、MW/logP 筛查；该计算可复现。

但 **“MolMIM 不可用”只有历史自述，没有实际 MolMIM 模型调用、可用性探测或失败响应证据**。本补充不能把历史理由升级为实测失败。**ChemVAE/JT-VAE 是优先考虑的公开生成候选，本项目没有实际测试或运行它们**；当前 RDKit 结果不证明这两个优先候选的模型能力，也不证明优先候选替代流程已经完整验证。本轮没有探测服务、访问凭据、下载检查点或重训任何模型。

可采用的对外表述为：“使用现有公开数据本地快照和已保存 XGBoost 模型，独立复现活性/ADMET 推理、RDKit 类似物枚举与原 top20。原用户允许公开生成基线；MolMIM 不可用仍仅历史自述，ChemVAE/JT-VAE 优先候选未实测。候选属于探索性排序，存在端点、划分、文献和安全标准缺口，尚无实验活性或安全性结论。”

## Audited top20 的读取约定

[audited top20](<../04_generation/top20_audited_v2.csv>)保留[原 top20](<../04_generation/top20.csv>)的 29 列作为前缀，所有原单元格按 CSV 字符串逐一保持，包括原 rank、预测值、`passes_filters`、综合分及模型哈希。仅追加以下解释字段；不重新优化或重排名。

| 新字段 | 解释 |
|---|---|
| `pgp_endpoint` / `ranking_interpretation` | 分别固定 `inhibition` / `exploratory_ranking` |
| `original_rank_preserved` / `scientific_acceptance` | 原排序保留；完整科学验收固定 `requires_revision` |
| `original_hERG_hard_threshold` / `hERG_ge_0_60` / `passes_original_hERG_hard_standard` | 标明 ≤0.60；本轮全部 ≥0.60 且全部未通过（实际均严格 >0.60） |
| `molecule_sha256_canonical_isomeric_smiles` | SHA256(规范异构 SMILES 的 UTF-8，无换行)，为结构表示哈希，不是化学新颖性证据 |
| `seed_dataset_split` | 来源种子的 train/val；不能当测试外独立候选性能验证 |
| `candidate_chiral_centers` / `candidate_has_unassigned_chirality` | RDKit 含未指定中心的逐分子检查 |
| `exact_isomeric_known_active_ids` / `nonisomeric_known_active_ids` | 对本地两个靶点已知 active 的异构/忽略手性匹配；空值不代表全球新颖 |
| `known_match_has_unspecified_chirality` / `known_unspecified_chirality_ids` | 指出匹配的已知结构手性未定；rank 10 标出 CHEMBL2012006 |
| `molecular_novelty_status` / `audit_flags` | 新颖性未确立；追加 Pgp、探索性、hERG、泄漏、未实验等限制 |

## 离线复现方法与返回码

在仓库根目录、使用当前已有 Python 3.14.7 和科学依赖目录运行：

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'deps')
& 'C:\Python314\python.exe' -B AD_Project/tools/verify_science.py --write-supplements
```

原工作区按默认严格模式检查全部 78 项历史哈希。若从排除了凭据置备辅助脚本的分享 ZIP 复核，应明确添加参数：

```powershell
& 'C:\Python314\python.exe' -B AD_Project/tools/verify_science.py --allow-omitted-history=tools/keycloak_accounts.py
```

该选项仅允许缺少这个不参与科学计算的历史辅助脚本；缺失仍记为 `authorized_omission_not_verified`、`match=false`，历史计数为 77/78 已验证加 1 项明确省略，`all_78_historical_hashes_verified=false`，绝不能写成完整 78/78。选项不放宽已存在文件的哈希不匹配，不放宽数据、模型、候选或其他科学产物。默认没有此许可时，缺失会使计算复核返回非零。科学复算可以继续，不表示包内完整历史文件均已校验。

上述命令仅写入本轮的 audited CSV（仅在传入 `--write-supplements` 时）、依赖锁（同前）和重查 JSON。若仅复核已经存在的新补充，去掉 `--write-supplements`；默认仍更新本轮重查 JSON，可用 `--output 06_report/recheck_science_local.json` 保存为另一份新复核记录。脚本拒绝写原历史文件、既有审计或报告目录外路径。Python 路径按实际安装位置替换；[依赖版本锁](<../06_report/requirements-science-lock.txt>)列出本次实际使用的科学包及传递依赖版本，本轮没有执行安装。

本地依赖目录同时残留 scikit-learn 1.9.0rc1 和 1.9.1 的 distribution metadata，首个元数据查询会返回旧版本；实际加载模块声明为 **1.9.1**。本轮锁按实际导入模块版本写入，重查 JSON 同时保留全部元数据路径、模块路径及 RDKit SA_Score 脚本/评分数据哈希，没有删除或改写依赖目录。该版本锁便于复现当前计算，但不能证明现有目录是完全洁净、由单套 wheel 构成的历史训练环境。

脚本返回码 **0 只表示计算复核项目通过**；科学总验收在 JSON 的 `scientific_acceptance.overall` 中固定为 `requires_revision`。返回码 1 表示计算不一致或执行错误，返回码 2 表示命令行/输出路径不合法。查看 `checks` 中每项结果、`computational_reproduction` 和 `historical_integrity_after`，不要仅凭进程退出码宣称科学全部通过。

脚本不执行 `fit`、CV、下载、官方网页重取、云调用、凭据访问或签字操作。它从本地原始数据重算中位数和标签，重构 split，逐元素确认完整特征跨集等价，复算保存模型测试指标与候选预测，并独立枚举和重放原 top20；从已有审计中引用的官方证据明确标注为复用证据，不能误作本轮新查来源。
