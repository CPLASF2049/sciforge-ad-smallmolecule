# AD_Project 独立科学审计

审计日期：2026-11-13，Asia/Shanghai。机器证据：[science_audit.json](<E:/desktop/SciForge_client-main/AD_Project/06_report/science_audit.json>)。这是 AI 执行的独立计算审计，不是 A/B 真人签字或湿实验验收。

**结论：现有模型、数据和候选确实存在，主要计算结果可从保存的数据与模型独立复现；历史“科学全部通过”不能原样采纳。** 发现 6 项高影响、7 项中等影响、1 项低影响问题。关键问题是 P-gp 端点语义错误、两项 ADMET 的同特征跨集合泄漏、hERG 截断事后调整却声称预先固定、文献五年范围与摘要完整性不符合陈述，以及模拟签字不能证明两位真人独立审查。

本次只创建或更新这两份审计报告。没有修改原数据、模型、脚本、manifest、历史报告或确认签名；未访问凭据，未操作云端，未下载研究数据集，未训练任何模型。公开文献及 TDC 官方说明通过只读网页工具核查。原有 78 项历史校验和在本次计算前后均保持一致，根 manifest 也未变。

## 1. 本次确实做了什么

环境使用既有 `deps`：Python 3.14.7、RDKit 2026.09.2、XGBoost 3.4.1、scikit-learn 1.9.1、NumPy 2.5.3、SciPy 1.18.1、pandas 3.1.0。没有运行会覆盖产物的原训练、生成或复核脚本；在内存中独立实现特征、split、反应枚举和排序。

| 检验 | 本次结果 | 解释边界 |
|---|---|---|
| 根 SHA-256 清单 | 78/78 一致 | 证明现存文件与历史清单自洽，不单独证明原始下载来源真实 |
| manifest 表内哈希/字节数 | 46/46 哈希、36/36 字节数一致 | 包括文献、数据、模型、生成和根 manifest |
| 模型加载、模型哈希 | 10/10 加载成功，均与指标和哈希清单相同 | 两个活性模型、八个 ADMET 模型 |
| ChEMBL 分子中位数、标签、scaffold | 两靶点全部重算一致 | 直接从本地原始 CSV 重算，不依赖历史复核结论 |
| 活性模型 scaffold split | seed 42 重构与保存 CSV 逐行一致 | 非空 Murcko、split_group、规范结构跨集合重叠均为 0；无环例外见下文 |
| 保存模型的测试指标 | 两靶点逐项完全一致；ADMET 最大差异 1.49×10⁻⁸ | 只复算推理；没有重训或复核 CV 各折模型 |
| 种子与生成 | 24 个种子、301 候选全部字段及顺序一致 | 独立枚举；每靶点种子间 Tanimoto 最大值为 0.3803、0.4426，均 <0.45 |
| 候选预测、硬过滤、top20 | 10 列预测转回 float32 后逐项相等；234 过筛；top20 顺序一致 | CSV 紧凑浮点文本造成的十进制误差最大 2.38×10⁻⁷，不是分数造假 |
| top20 结构、种子、反应 | 20/20 可解析、20 规范 SMILES 唯一、20/20 种子及反应重放成立 | 12 个 Murcko scaffold，每个最多 2 个，PAINS 命中 0；不代表活性或安全性验证 |
| 打分 bundle、逐行模型版本 | 全部一致 | bundle SHA-256 `2bd1e525e99a7dc8d1a8aba8f1398f621827b8f9cf04c08e5c22f7cb93cf0265` |
| 文献及端点 | 11 个入选 PMID 的官方内容与 TDC P-gp 定义已核查 | 未重新进行全部检索，也未补写原缓存 |

根清单：[checksums.sha256](<E:/desktop/SciForge_client-main/AD_Project/checksums.sha256>)。本次逐条检查、模型属性、原始计数、混淆矩阵、泄漏行号、候选谱系、分子哈希及官方核查记录均在 [science_audit.json](<E:/desktop/SciForge_client-main/AD_Project/06_report/science_audit.json>)。

## 2. 指标可复现，但应按不平衡数据解释

| 测试指标 | BACE1 | GSK3B |
|---|---:|---:|
| 测试样本/阳性/阴性 | 1618 / 1467 / 151 | 822 / 735 / 87 |
| 阳性比例、随机排序 AP 基线 | 90.6675% / 0.906675 | 89.4161% / 0.894161 |
| ROC-AUC | 0.949372 | 0.887403 |
| 历史所称 PR-AUC，实际为 average precision | 0.994316 | 0.983228 |
| MCC | 0.548975 | 0.480117 |
| F1 / 全部判阳性的 F1 | 0.964202 / 0.951053 | 0.957544 / 0.944123 |
| TN / FP / FN / TP | 70 / 81 / 26 / 1441 | 24 / 63 / 2 / 733 |
| 特异度 / 灵敏度 | 46.3576% / 98.2277% | 27.5862% / 99.7279% |
| balanced accuracy | 0.722926 | 0.636570 |
| Brier / 测试阳性率常数预测基线 | 0.046944 / 0.084616 | 0.064157 / 0.094637 |

这些 AUC/MCC 支持模型有区分能力；高 AP/F1 本身不足以证明候选预测准确。特别是 GSK3B 在默认 0.5 阈值下，87 个阴性中 63 个仍被判阳性。历史提供了 CV 数字，但未保存各折模型，本次未重训，因此 CV 仍是历史结果。没有外部验证、置信区间或正式概率校准分析；“小样本所以概率校准不足”是限制判断，不能当成已测出的校准结论。

六个分类 ADMET 模型的 AUC 依次为 BBB 0.868386、CYP3A4 0.901719、hERG 0.850904、HIA 0.906832、P-gp 0.928365、Bioavailability 0.615714；logD RMSE 0.722089、R² 0.637977；溶解度 RMSE 1.237972、R² 0.731911。这些值均已独立复算。其效度还受以下问题限制。

## 3. 需要纠正的具体问题

### S01，高：P-gp 抑制被标成底物

[TDC 官方定义](https://tdcommons.ai/single_pred_tasks/adme/#pgp-p-glycoprotein-inhibition-broccatelli-et-al)明确将 Pgp_Broccatelli 定义为 **P-glycoprotein inhibition**。然而 [训练脚本:212](<E:/desktop/SciForge_client-main/AD_Project/tools/task2_train.py#L212>)、[指标标签:233](<E:/desktop/SciForge_client-main/AD_Project/03_models/metrics.json#L233>)和[截断表:20](<E:/desktop/SciForge_client-main/AD_Project/04_generation/truncation_rule.md#L20>)解释为 P-gp substrate/底物。

数值本身可复现；含义应是抑制端点，不能解释成低外排、非底物或改善脑递送。本次未发现一个独立的 P-gp 底物模型。若实际需求是底物端点，这个需求仍有缺口。官方当前说明列 1212 条，本地有效数据为 1219 条，也说明应固定具体数据版本；数量差异本身不足以认定文件不真实。

### S02，高：无环例外导致 ADMET 相同特征跨集合

[split 实现:61](<E:/desktop/SciForge_client-main/AD_Project/tools/task2_train.py#L61>)把无环分子按完整 SMILES 各自分组。Morgan 指纹默认不含手性，所用十项描述符也不区分相应立体化学。本次逐元素比较了完整 2058 维 float32 特征，确认：

| 端点 | 与训练特征完全相同的测试记录 | 与训练特征完全相同的验证记录 | 固定模型剔除测试重复后的敏感性分析 |
|---|---:|---:|---|
| CYP3A4_Veith | 2 / 2466 | 0 | AUC 0.901719 → 0.901577，n=2464 |
| Solubility_AqSolDB | 23 / 1997 | 10 / 999 | RMSE 1.237972 → 1.243186；R² 0.731911 → 0.729995，n=1974 |

变化幅度较小，不能推断全部性能来自泄漏；但“全链无泄漏”不成立。溶解度验证集也有重复，因此上述剔除分析仍保留原早停模型，**不是重新训练得到的干净基准**。下一版应在划分前按标准化结构及模型所见等价性分组。本次没有改 split 或训练。

两个靶点的非空 Murcko 和规范结构未见跨集重叠。两者 train/test 都有空 scaffold 字符串，因此准确说法是“split_group 和非空 scaffold 无重叠，存在已声明的无环例外”，而非字面上所有 scaffold 都无重叠。

### S03，高：hERG 是看到结果后的规则调整

[截断规则:25](<E:/desktop/SciForge_client-main/AD_Project/04_generation/truncation_rule.md#L25>)及[生成脚本:286](<E:/desktop/SciForge_client-main/AD_Project/tools/task3_generate.py#L286>)写“预先声明”“不是看到结果后放宽”。但[历史测试报告:19](<E:/desktop/SciForge_client-main/AD_Project/06_report/collaboration_test_report.md#L19>)及其第 100 行明确记录：发现硬过滤清空候选后，才改为软惩罚。

本次实测 301 个候选的 hERG 预测范围为 0.61935–0.80692，≤0.60 的为 **0 个**；top20 为 0.61935–0.80557。这些是模型输出，不是测得的阻断率或安全性。事后调整可作为探索流程保留，但应据实版本化，不能作为预先固定安全标准的验证。综合分权重是否更早固定，没有独立预注册或冻结记录可证明；本审计不反向推断所有权重都被调过。

### S04，中：Bioavailability 实际是硬过滤

[历史模型复核:26](<E:/desktop/SciForge_client-main/AD_Project/05_review/A_review_of_B_model.md#L26>)声称“不作为硬过滤依据”，而[生成脚本:211](<E:/desktop/SciForge_client-main/AD_Project/tools/task3_generate.py#L211>)明确使用 `pred_bioavailability_ma >= 0.30`，截断表也如此写。

该模型测试 AUC 0.615714、MCC=0，128 个测试样本全部预测为阳性；其 F1 0.877193 正好是全部判阳性的基线。301 个候选预测为 0.59294–0.80830，因此本次硬过滤排除 0 个；删去此硬条件不会改变本次通过集合。应纠正历史文字并说明其本轮没有筛选力。

### S05，高：近五年与物种限定没有按陈述落实

按审计日计算，滚动五年应为 **2021-11-13 至 2026-11-13**。[检索脚本:49](<E:/desktop/SciForge_client-main/AD_Project/tools/task1_pubmed.py#L49>)实际设置 `mindate=2021,maxdate=2026`，起点更早且末尾写到整年；[清单:3](<E:/desktop/SciForge_client-main/AD_Project/01_literature/target_list_v1.md#L3>)又声明 Homo sapiens 限定，但查询没有相应过滤。

至少两条入选证据明确在滚动窗口之外：PMID **33006491**（纸本 2021-01，电子 2020-12-17）和 **33831349**（纸本 2021-05-19）。其他文章可能因在线/纸本日期选择产生边界差异，必须先固定日期口径。按 relevance 取每个预设靶点前 30 条属于有上限的定向筛查，并非系统综述；原始检索总命中数、完整排除记录没有保存。

### S06，高：XML 摘要不是完整缓存

[摘要脚本:28](<E:/desktop/SciForge_client-main/AD_Project/tools/task1_refresh_abstracts.py#L28>)用 `node.text`，会丢掉嵌入标签后的文本。官方内容与缓存比对确认：

- PMID **34323388**：保存摘要停在 “with the IC”；官方摘要后续报告 4 个亚微摩尔 GSK3β 抑制化合物及细胞毒性结果。
- PMID **33831349**：保存摘要停在 “apoE3”；官方 XML 此处包含 `<sup>flox/flox</sup>`，后续还有小鼠方法、tau 病理和神经退行结果。

因此“266 条有摘要”仅是非空计数，不能证明完整性。原历史缓存未修改；这两条经本次官方读取确认的完整文本和来源链接放在审计 JSON 的 `literature.official_tool_recheck.complete_recovered_abstracts`，不是凭空补全。普通 Python HTTPS 本次失败，已单独记录；网页工具官方读取成功，不能把失败的 Python 尝试描述为成功下载。

建议下一次获准修复时使用下面的解析方式，并写入独立版本，保留 XML 原文、URL、获取时间和响应哈希：

```python
# 对已保存且来源已核验的官方 XML 解析；本次没有覆盖历史缓存。
parts = ["".join(node.itertext()).strip()
         for node in article.findall(".//Abstract/AbstractText")]
complete_abstract = " ".join(text for text in parts if text)
```

### S07，中：靶点证据类型及 PMID 对应关系需要降格或改正

11 个所列 PMID 均能对应实际文章，主要药理叙述多有依据；问题集中在研究类型、直接性与结果归属。

| 证据 | 本次官方核查 | 对现有表述的影响 |
|---|---|---|
| BACE1 37309767、39422943、33006491 | 抑制剂/临床/专利综述；支持 APP 切割、临床工具和认知副作用限制 | 支持可成药性与治疗窗讨论，不能等同获证实的 AD 疗效；33006491 超窗 |
| GSK3B 38309553、34323388 | 通路综述及酶抑制化合物研究 | 通路和工具化合物支持成立；保存的第二条摘要有截断 |
| TREM2 36765163 | 短篇抗体评述，遗传风险是背景，主体是 ATV:TREM2 与小鼠 | 不宜标成一项直接人类遗传关联研究 |
| TREM2 39444037 | AL002 phase 1，64 位健康志愿者单次给药及猴实验 | 支持脑内结合/耐受性，不能推导 AD 患者疗效 |
| APOE 37791598 | Christchurch 启发的 7C11 抗体临床前研究 | 标签宜为临床前工具/机制研究；不是本研究新发现的人类遗传关联 |
| APOE 33831349 | 小鼠星形胶质细胞 APOE4 清除研究 | 支持清除结果，但 7C11 应归 37791598；本条还超窗、摘要截断 |
| MAPT 37902726 | BIIB080 phase 1b，46 位轻度 AD，CSF tau/pTau、探索性 tau PET | 支持生物标志物变化，未证明认知疗效 |
| MAPT 35609758 | 原发性 tauopathy 的遗传结构综述，主要 PSP/CBD、H1/H1c | 可作间接靶点依据，不能标成强直接 AD 遗传学证据 |

[原证据表](<E:/desktop/SciForge_client-main/AD_Project/01_literature/evidence_table_v1.csv>)中把 7C11 与 APOE4 清除放在同一个 PMID33831349 行，虽然另一个表内 PMID 含 7C11 研究，但逐行证据归属不准确。

### S08，中：指标解释、校准和独立性缺口

详细不平衡基线与混淆矩阵见第 2 节。模型输出被用作多项绝对概率阈值，但未见候选集分布外适用性、概率校准、外部验证或实验闭环。高 AP 不是造假证据，也不是安全性证据。本次重新确认了测试推理，并未重新训练 CV 或恢复完整的调参历史。

### S09，中：标签实际规则可复现，历史阴性计数错误

从原始数据重算与 [准备脚本:44](<E:/desktop/SciForge_client-main/AD_Project/tools/task2_prepare.py#L44>)一致：

| 靶点 | 建模全集 | active ≥6 | inactive ≤5 | 灰区 5–6 | 实际训练/验证/测试总计 |
|---|---:|---:|---:|---:|---:|
| BACE1 | 10012 | 7304 | 779 | 1929 | 8083 |
| GSK3B | 5455 | 3697 | 374 | 1384 | 4071 |

[科学日志:33](<E:/desktop/SciForge_client-main/AD_Project/logs/science_run_log.md#L33>)将 GSK3B 的 **1384 灰区误写为 inactive**，实际 inactive 为 **374**。另有 14 条 BACE1 原记录因 pChEMBL 不在 [3,11] 被排除，数据 manifest 没说明此范围。66 个 BACE1、26 个 GSK3B 分子的原始测定同时出现 ≤5 和 ≥6；取中位数可复现，但不能消除冲突与 assay 异质性。

实际收集了 IC50、Ki、Kd、EC50 的非空 pChEMBL，再构造阴性和灰区，并非只把 ≥6 的阳性记录用于二分类。若“只拉 pChEMBL≥6”是字面硬要求，当前做法需要明确说明为补充负类设计；纯阳性集本来不足以验证二分类性能。EC50 等类型的统一效应方向、assay 置信度及功能含义未充分保存。

### S10，中：哈希完好不等于来源和完整训练可复现

本地 BACE1/GSK3B 的 IC50 且 pChEMBL≥6 原记录数 **9387 / 2615** 已核实，原记录的 relation 全为 `=`、单位全为 nM、target ID 一致。但仍缺少：

- ChEMBL release、activity_id、assay confidence、organism、data_validity 等原始字段；其他三个未建模靶点的活性数量来自 [文献输出脚本](<E:/desktop/SciForge_client-main/AD_Project/tools/task1_write.py>)硬编码，没有保存相应拉数表，不能由本次本地证据验证。
- 依赖锁与 wheel 哈希；[安装脚本:68](<E:/desktop/SciForge_client-main/AD_Project/tools/bootstrap_deps.py#L68>)选择最新 wheel，而不是固定本轮版本。
- ADMET 的持久化 split 表；本次已按代码重构并复现测试指标，但原 manifest 没逐端点固定行级划分。
- PubMed 原 XML、完整日期、筛选历史和摘要完整性校验；原数据适配器历史上关闭 TLS 证书验证，削弱来源认证，不能仅凭 narrative 推断从未被篡改。

这些是可追溯性缺口，不是认定数据伪造的证据。现有物理文件和其推理结果自洽已得到本次独立支持；训练执行时间、完整训练过程和上游官方版本身份并未因此被重新证明。

### S11，中：生成基线的合规范围有限

实际生成器是 [RDKit 12 条反应 SMARTS](<E:/desktop/SciForge_client-main/AD_Project/tools/task3_generate.py#L39>)的单步类似物枚举，每条规则只取前 4 组反应产物，另有 PAINS/MW/logP 过滤。不是 MolMIM，也不是训练过的 ChemVAE/JT-VAE。

[本地项目约定:34](<E:/desktop/SciForge_client-main/AD_Project/00_project_brief.md#L34>)和[历史群聊:37](<E:/desktop/SciForge_client-main/AD_Project/logs/group_chat.md#L37>)明确允许 MolMIM 不可用时使用公开生成基线，因此按这两份本地措辞，RDKit 降级可接受。无法仅凭代理生成的本地约定替代未提供的原始人类要求；若原要求特指学习型生成基线，该项仍未实现。未发现 GPU、检查点或服务可用性探测/失败记录，“不可用”的理由目前仅是历史自述。

种子选择是 QED 降序后的贪心 Tanimoto 阈值筛选，元数据称“MaxMin”并不精确。24 个种子有 20 个来自训练集、4 个来自验证集；top20 中 17 行来自训练种子、3 行来自验证种子，没有测试种子。这可用于已知 active 的优化，不宜表述成独立的从头生成性能评估。与非来源已知 active 的最大相似度为 min 0.3294 / median 0.6525 / max 1.0，局部枚举的新颖性应受到限制。

### S12，高：模拟复核与模板签字不能当成真人科学验收

[README:59](<E:/desktop/SciForge_client-main/AD_Project/README.md#L59>)明确承认“单 agent 分角色模拟”。[任务1输出脚本:134](<E:/desktop/SciForge_client-main/AD_Project/tools/task1_write.py#L134>)及[复核脚本:73](<E:/desktop/SciForge_client-main/AD_Project/tools/task4_review.py#L73>)直接生成角色复核结论、判断与“确认通过”；一些判断还是固定文本而非据检查结果分支。这不能证明两位真人独立作出药理、安全性或优先级决定。

[历史最终确认](<E:/desktop/SciForge_client-main/AD_Project/05_review/final_acceptance.md>)保留原样。本审计不代签、不把历史模拟文字升级为真人证据，也没有复核云端事件。可确认的是计算链条大部分成立；科学安全性、临床效力和两位真人签署均未确立。

### S13，低：分子哈希及 scaffold 措辞

[top20 原字段](<E:/desktop/SciForge_client-main/AD_Project/04_generation/top20.csv#L1>)带模型哈希和 bundle 哈希，没有逐分子哈希列。若把 [项目目标:14](<E:/desktop/SciForge_client-main/AD_Project/00_project_brief.md#L14>)的“模型/分子有哈希”按字面验收，这是一个小缺口。本次审计 JSON 为每个 top20 补充独立计算的 `SHA256(canonical isomeric SMILES 的 UTF-8)`，原 CSV 未改。无环例外应按 S02 的限定描述。

### S14，中：rank 10 并非已证明不同的立体异构体

[历史最终确认:25](<E:/desktop/SciForge_client-main/AD_Project/05_review/final_acceptance.md#L25>)称 rank 10 与 CHEMBL2012006 是“立体异构体、非相同分子”。本次进一步检查 [已知记录:2002](<E:/desktop/SciForge_client-main/AD_Project/02_data/chembl_modeling_bace1.csv#L2002>)：已知记录的该中心是 **未指定手性**，rank 10 指定 **R**。RDKit `FindMolChiralCenters(includeUnassigned=True)` 分别返回 `(5, '?')` 和 `(5, 'R')`。

因此“规范异构 SMILES 不同、非手性结构相同”成立；“已证明是两个不同立体异构体”不成立。未指定或外消旋的已知记录可能涵盖这个候选异构体，不能凭 SMILES 字符不同断言分子新颖。top20 与保存 active 的完全相同异构 SMILES 为 0，忽略手性相同为 1；这两个计数不能替代身份和新颖性审查。

## 4. 原始历史结论与本次证据的界线

| 历史事项 | 本次状态 |
|---|---|
| 保存的模型和 top20 计算结果 | 已独立实测；可以复现 |
| 无条件“所有 scaffold/模型均无泄漏” | 不成立；目标非空 scaffold 通过，ADMET 存同特征跨集问题 |
| hERG 标准事前固定 | 被历史报告自身的事后调整记录反驳 |
| 近五年、人类限定、摘要完整 | 有明确不符合项 |
| P-gp 底物、避免外排 | 端点误标，未被该模型检验 |
| 模型 CV 分数、全套训练运行时间 | 仅为历史产物，本次没有重新运行 |
| MolMIM/GPU/检查点不可用 | 仅历史自述，本次未探测，也未访问凭据 |
| 云端 completed、adoption、双账号流程 | 未访问云端，本次不背书 |
| A/B 真人双签、药理安全性通过 | 未确立；模板文字和单 agent 模拟不能提供该证明 |

可以采用的准确表述是：**“使用本地公开数据快照和已保存 XGBoost 模型，独立复现了活性/ADMET 测试推理及 RDKit 类似物枚举、打分和 top20；端点标注、文献筛查、ADMET 划分和探索性规则存在明确缺口，候选尚无实验活性/安全性结论。”**

## 5. 建议的后续修订，不在本次改写历史产物

优先发布带版本的新科学说明，纠正 P-gp 为 inhibition、GSK3B 阴性为 374、Bioavailability 实际硬过滤及 hERG 事后调整；保留旧报告与原签字。再用完整 XML 提取建立独立文献缓存，明确五年日期口径、研究类型及证据人口；修正 7C11 的 PMID 归属和 rank 10 手性未指定问题。未来确需新训练时，先修正特征等价分组、冻结数据和依赖，保存全部 ADMET split，再做校准和外部验证。任何真人确认应由本人审阅后完成，不能由脚本补造。

## 6. 本次只读核查的官方来源

- [TDC：P-glycoprotein inhibition 定义及原研究链接](https://tdcommons.ai/single_pred_tasks/adme/#pgp-p-glycoprotein-inhibition-broccatelli-et-al)。
- [NCBI EFetch：TREM2、BACE1 超窗、APOE/GSK3B/APOE 记录与 XML](https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=36765163,33006491,33831349,34323388,37791598&retmode=xml)。
- [BACE1 37309767](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/37309767/unicode)、[39422943](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/39422943/unicode)。
- [GSK3B 38309553](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/38309553/unicode)、[34323388 完整摘要](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/34323388/unicode)。
- [AL002 39444037](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/39444037/unicode)。
- [7C11 37791598](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/37791598/unicode)、[APOE4 清除 33831349 完整摘要](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/33831349/unicode)。
- [BIIB080 37902726](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/37902726/unicode)、[原发 tauopathy 遗传综述 35609758](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pubmed.cgi/BioC_xml/35609758/unicode)。
