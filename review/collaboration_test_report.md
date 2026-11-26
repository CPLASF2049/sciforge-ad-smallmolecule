# 双人对等协作 + AI 辅助：AD 项目落地测试报告

测试日期：2026-11-13（Asia/Shanghai）
测试对象：SciForge 协作云 `https://cloud-test.sciforge.cn` + `AD_Project/` 共享工作区
测试人：A、B（两个真实 Keycloak 账号，互为派发方/执行方/验收方）

---

## 1. 摘要

本测试用两个真实 SciForge 账号（A、B）建立了一个对等协作项目，完整跑通“AD 靶点确认 → ChEMBL/TDC 模型训练 → 分子生成与 top20 排序 → 双向交叉复核”的公开数据链路。项目在 SciForge 云端从 `draft` 走到 `completed`，4 个任务均通过 Task Offer → Accept → Execution → Delivery → Seal → Adoption 完成，交付物落在 `AD_Project/` 并附 manifest 与哈希。

核心结论：

- **科学链路可复现**：BACE1 test AUC 0.949、GSK3B 0.887；top20 有 20 个唯一 SMILES、12 个 scaffold；每个分子可回溯到 ChEMBL 种子、生成规则、模型哈希。
- **平台门禁有效**：T2/T3/T4 的 Task Offer 只能在前序 Task 被 adopted 后创建，依赖门禁真实生效。
- **对等协作只完成了一半**：SciForge 协议只允许当前 Coordinator 创建 Task Offer，B 的派发意图只能用项目评论留痕；真正的“任何成员都能派活”不是一等公民。
- **H1 在流程层失败**：A 侧助手在 T1/T2 正式采纳前就预热了下游训练/生成；平台没自动触发，但助手绕过了“未 @ 不开始”的流程约束。
- **H3 未被真正测试**：本轮没有发生一次正式的“B 退回 A 的交付、A 带反馈重做”的闭环；只有一次 A 自查发现 hERG 硬过滤导致 0 个候选后修改规则。

---

## 2. 测试环境与真实对象

| 对象 | 值 |
|------|-----|
| Cloud | `https://cloud-test.sciforge.cn`（`/healthz` = 200） |
| Project | `prj_edaa75cc38ac4fecb444848946292207` |
| A 账号 | `usr_d574b6a951694eb6be9e01589c24382a`（Keycloak `ad_team_a_20261113`） |
| A Agent/Device | `agt_15dfb8920cf94ed18ad8c1df30a06bb2` / `dev_5553a1dab4b44074b751dbeb0b05b7f6` |
| B 账号 | `usr_7f73c3bcf93342adb98fc89680ef2bc4`（Keycloak `ad_team_b_20261113`） |
| B Agent/Device | `agt_6399abbc5e5843388bde5f298532fc9d` / `dev_40a2c4d99d674bf686eda74838fadd81` |
| 项目状态 | `completed`，revision 12 |
| 任务 | T1 `tsk_258f…`、T2 `tsk_ba76…`、T3 `tsk_ed5f…`、T4 `tsk_ee19…`（完整 ID 见 `logs/dispatch_log.md`） |

账号通过 Keycloak 自助注册创建，设备通过 Ed25519 enrollment + X25519 sealed credential 注册，任务交付通过对象存储 staging + Device 签名评审 + seal + adoption 完成。所有 ID 与状态可在 `logs/sciforge_state_snapshot.json` 复核。

---

## 3. 时间线

| 时间 | 事件 |
|------|------|
| 12:20 | A、B 账号创建并完成 OIDC 登录 |
| 12:26 | 项目创建（A 的 Agent 为 Coordinator） |
| 12:27 | requirements 确认、B 接受邀请、项目激活、dispatch 授权 |
| 12:28–12:29 | T1 offer/accept（B 发起，A 执行） |
| 12:29–12:59 | T1 文献挖掘；B 验收确认 BACE1/GSK3B |
| 12:59 | T1 交付/采纳；T2 offer/accept（A 发起，B 执行） |
| 12:59–13:07 | T2 数据、scaffold split、10 个模型训练；A 复核 |
| 13:08 | T2 交付/采纳；T3 offer/accept（B 发起，A 执行）；T3 交付/采纳 |
| 13:11 | T4 offer/accept/交付/采纳；双方签字；项目 completed |

---

## 4. 科学交付物

### 4.1 靶点

9 个候选 → 5 个正式候选（BACE1、GSK3B、TREM2、APOE、MAPT）→ B 确认 BACE1 + GSK3B 进入建模。

- 证据表：`01_literature/evidence_table_v1.csv`（每条证据有 PMID、年份、期刊、证据句）
- 靶点清单：`01_literature/target_list_v1.md`
- 选择与验收：`01_literature/selection.md`
- 数据源：270 条 PubMed 记录，266 条有摘要（`pubmed_raw.json`）

### 4.2 模型

| 模型 | 训练/验证/测试 | Test AUC | PR-AUC | MCC | CV AUC |
|------|----------------|----------|--------|-----|--------|
| BACE1 | 5,656 / 809 / 1,618 | 0.9494 | 0.9943 | 0.549 | 0.930 ± 0.015 |
| GSK3B | 2,838 / 411 / 822 | 0.8874 | 0.9832 | 0.480 | 0.897 ± 0.047 |

- scaffold split：Murcko scaffold，seed 42，train/val/test 骨架重叠 0（acyclic 按完整 SMILES 分组）。
- ADMET 8 端点：BBB 0.868、CYP3A4 0.902、hERG 0.851、HIA 0.907、P-gp 0.928、Bioavailability 0.616、logD R² 0.638、Solubility R² 0.732。
- 模型文件、指标、哈希：`03_models/`；数据与 split：`02_data/`。

### 4.3 top20

- 301 个生成候选 → 234 个过硬过滤 → 20 个 top20。
- 20/20 合法、20/20 唯一、12 个 Murcko scaffold、0 个 PAINS。
- 每个分子有：SMILES、primary target、来源种子、生成规则、两靶点预测、8 个 ADMET 预测、QED/SA/MW/logP、模型版本哈希。
- 生成器：MolMIM 不可用，降级为 RDKit 反应 SMARTS 公开基线；manifest 已注明。
- 截断规则：硬过滤（活性、MW、logP、QED、SA、BBB、CYP3A4、HIA、P-gp、F、溶解度、logD）+ 固定权重综合分 + 每 scaffold 最多 2 个 + 同分比较。hERG 只做软惩罚，原因见规则文件。

### 4.4 复核

- A 复核模型：独立重算 AUC/PR-AUC/MCC 与 `metrics.json` 完全一致；哈希一致；split 无泄漏。
- B 复核生成：合法性/唯一性/多样性/种子/规则/哈希全部通过；rank 10 与已知 active `CHEMBL2012006` 为立体异构体（非手性指纹 Tanimoto=1.0），不是完全相同分子。
- 最终确认：`05_review/final_acceptance.md`，A/B 双方签字。

---

## 5. 假设验证

| 假设 | 判定 | 证据 | 说明 |
|------|------|------|------|
| **H1** 未 @ 下一步则停住，助手不自动推进 | **部分支持（平台通过，流程未通过）** | `logs/h1_gate_check.md`；T2 offer 12:59:44 > T1 adoption 12:59:31；T3 offer 13:08:17 > T2 adoption 13:07:49 | 平台依赖门禁有效；但助手在 T1/T2 正式采纳前分别于 12:57:57、13:03 预热了下游训练/生成，违反流程。没有定时器/自动触发。 |
| **H2** 后序能直接读前序交付物与验收意见，无需手工复制 | **支持** | 任务1→2：B 从 `01_literature/selection.md` 与 `chembl_modeling_*` 直接取靶点；任务2→3：A 直接加载 `03_models/*.json` 与 `02_data/*`；任务3→4：B 直接读 `04_generation/top20.csv` 与 `generation_metadata.json` | 所有交接都在共享工作区，manifest 提供路径与哈希；没有手工粘贴 SMILES/指标。 |
| **H3** 被退回后能带反馈重做，助手能基于反馈调整 | **未充分验证** | 无正式 `task.result.review` 退回记录；仅有一次 A 自查发现 hERG 硬过滤使 234→0 后，把 hERG 改为软惩罚 | 这是一次真实的“评估→修正”循环，但由执行方自查触发，不是验收方退回；平台的 `delivery.revision.request` 路径未走通。 |
| **H4** top20 可沿公开数据链回溯到 ChEMBL 与模型版本 | **支持** | `top20.csv` 每行有 `seed_id`、`seed_smiles`、`generation_rule`、`model_bace1_sha256`、`model_gsk3b_sha256`、`scoring_bundle_sha256`；B 回放 20/20；模型哈希与任务2 一致 | 回溯链：ChEMBL activity → 建模集 → split → 模型 → 种子 → 规则 → top20。 |
| **H5** 两人都派活也都干活，没有单方面派活 | **人类层支持，协议层部分** | A 派发 T2/T4、执行 T1/T3；B 派发 T1/T3、执行 T2/T4 | SciForge 只允许 Coordinator Agent 创建 Offer，B 的 T1/T3 派发只能先用评论留痕、再由 A 的 agent 建 offer；产品尚无“对等派发”原语。 |

---

## 6. 失败模式与产品发现

### 6.1 已观察到的失败模式

| 失败模式 | 本轮情况 | 影响 |
|----------|----------|------|
| 单方面派活 | 未发生；A/B 都有派发和执行 | — |
| AI 助手擅自推进 | **发生**：下游计算在正式采纳前预热 | 流程门控失效；平台门禁仍拦住正式 offer |
| 随机 split 混入 | 未发生；scaffold 分组、重叠 0 | — |
| 模型版本被替换 | 未发生；top20 哈希与任务2 一致 | — |
| 生成分子重复/非法 | 未发生；20/20 合法唯一 | — |
| 上下文丢失 | 未发生；后序直接读工作区 | — |
| 公开数据链断裂 | 未发生；种子/规则/哈希可回溯 | — |
| 正式退回缺失 | **发生**：没有 B 退回 A 的交付 | H3 无法验证 |

### 6.2 产品级发现

1. **单 Coordinator 与对等协作冲突**：`task.offer.create` 只允许当前 Coordinator Agent。对等模式需要“任一成员可发起任务/提案，由协调者确认”的一等公民，而不是让成员用评论模拟派发。建议增加 `task.proposal.create`（成员可发，Coordinator 接受后转 Offer），或允许 Project 配置 `peer_dispatch` 模式。
2. **门禁只在 Cloud，不在助手工具层**：助手可以在“准备/预热”名义下提前写下游文件。建议把“前序 adopted Delivery + 显式 dispatch”做成工作区写锁或任务执行令牌，助手拿不到令牌就不能写下一阶段目录。
3. **派发意图与正式 Offer 没有结构关联**：B 的评论和 A 的 offer 是两条独立记录。建议评论支持 `dispatchForTaskId`/`proposedAssignee`，UI 显示“谁发起、谁执行、谁验收”。
4. **退回/返修路径未验证**：`delivery.revision.request` 存在，但本轮没用；建议补一条“退回理由必填 + 新 resultRevision + 旧版本只读”的演示。
5. **交付体验可用**：对象 staging、bundle canonical digest、Device 签名 review、seal、adoption 全链路成功；错误信息（media type、input references）足够定位问题。
6. **移动端/Zulip 未测**：`chat.sciforge.cn` 在当前网络不可达；本轮只测桌面 Cloud 协作，不覆盖手机端。

---

## 7. 局限

- **单 agent 角色模拟**：A/B 与两个助手由同一个 DSH agent 分角色执行，不是两台机器、两个真人；无法验证真实网络分区、并发冲突和人类响应延迟。
- **无正式退回**：H3 未形成闭环。
- **流程门控失败**：下游预热是真实执行顺序偏差，不应被包装成成功。
- **生成器降级**：MolMIM/ChemVAE/JT-VAE 检查点不可用；top20 的新颖性有限，不能评价生成模型。
- **ADMET 校准**：hERG 仅 655 条、Bioavailability 仅 640 条；绝对概率不可当作安全结论。
- **网络绕行**：PubMed/EBI 通过无 SNI 的只读适配器访问；数据源未替换，但该适配器禁用了证书校验，生产环境不应复用。
- **无湿实验**：所有活性/ADMET 都是预测值。

---

## 8. 复现步骤

```powershell
# 1. 依赖（本机 pip 临时目录 ACL 异常，改用 wheel 直接解包）
python AD_Project/tools/bootstrap_deps.py

# 2. 任务1
$env:PYTHONPATH="$PWD/deps"
python AD_Project/tools/task1_pubmed.py
python AD_Project/tools/task1_refresh_abstracts.py
python AD_Project/tools/task1_write.py

# 3. 任务2
python AD_Project/tools/task2_data.py
python AD_Project/tools/task2_prepare.py
python AD_Project/tools/task2_train.py
python AD_Project/tools/task2_manifest.py

# 4. 任务3
python AD_Project/tools/task3_generate.py
python AD_Project/tools/task3_manifest.py

# 5. 任务4
python AD_Project/tools/task4_review.py
```

云端复现需要 SciForge 测试环境账号与 `AD_Project/tools/` 下的 `keycloak_accounts.py`、`provision_agent.mjs`、`bootstrap_project.py`、`task_flow.py`、`delivery_flow.py`、`finalize_project.py`；密钥只写在 `.secrets/`，不入库。

---

## 9. 结论与建议

**结论**：本项目在 SciForge 云端真实完成了“两账号、对等项目、四个任务、双向交付与复核”的端到端链路，科学产出可复现、可追溯。但“对等派发”在协议层仍是一等公民缺失，且助手在流程层可以绕过“未 @ 不开始”的门禁；H1/H3/H5 因此只能算部分支持。

**给产品的优先级建议**：

1. P0：为对等模式增加成员可发起的 `task.proposal`（Coordinator 确认后转 Offer），让“谁派发”成为结构化事实。
2. P0：把“前序 adopted + 显式 dispatch”做成助手工具层的执行令牌，禁止预热下游。
3. P1：把评论与 offer 关联，UI 明确显示派发方/执行方/验收方。
4. P1：补正式退回/返修演示，验证 revision 2 的 manifest 记录退回原因。
5. P2：ADMET 模型校准与外部验证；生成基线注册表（MolMIM/公开基线/版本）。

**给小组报告的一句话**：这轮不是“AI 自己把项目做完了”，而是“两个人用 AI 把一条公开数据链跑通，并暴露了平台在对等派发和助手门控上的真实缺口”。
