# 任务2 模型 Manifest

- 任务：任务2（A 派发，B 执行，A 复核）
- 执行人：B；AI 助手：小研；判断：B
- 算法：XGBoost（`hist`），二分类 `binary:logistic` / 回归 `reg:squarederror`
- 特征：Morgan fingerprint（radius 2, 2048 bits）+ 10 个 RDKit 描述符
- 随机种子：42
- 早停：验证集 40 轮；保存 `best_iteration`
- 训练/验证/测试：见 `02_data/scaffold_split_record.json`
- 模型格式：XGBoost JSON（可加载、跨平台）
- 脚本：`AD_Project/tools/task2_train.py`
- 复现：`python AD_Project/tools/task2_train.py`

## 模型文件与指标

| 文件 | SHA-256 | 指标 |
|------|---------|------|
| model_bace1.json | c4ff4da77f92a74360829912d1b0bce2956f624ee4e8b3fd90760b41da7b5a91 | test AUC 0.9494 / PR-AUC 0.9943 / CV AUC 0.9304±0.0153 |
| model_gsk3b.json | 5a5abca910baca16e5316f42113fb23f589aa64d00e38802c800f5010d6ec50b | test AUC 0.8874 / PR-AUC 0.9832 / CV AUC 0.8970±0.0474 |
| admet_bbb_martins.json | c85f699d6acddf4ba833ccd5db1ccd2d11d3c358637a9b8c6e2675dc76c5a46c | BBB_Martins: {"n": 477, "positives": 353, "auc": 0.8683861829480032, "pr_auc": 0.9467129215869765, "f1": 0.8945260347129506, "mcc": 0.5339414966108761, "brier": 0.11853638291358948, "best_iteration": 183, "train_size": 1308, "val_size": 254, "test_size": 477} |
| admet_cyp3a4_veith.json | 6eff4d2f13de37052c4c457b18a19459180e7428e4ce510beba0441646c55579 | CYP3A4_Veith: {"n": 2466, "positives": 1092, "auc": 0.9017193989901414, "pr_auc": 0.876938273043576, "f1": 0.775992438563327, "mcc": 0.608936576904755, "brier": 0.1271245926618576, "best_iteration": 499, "train_size": 8629, "val_size": 1233, "test_size": 2466} |
| admet_herg.json | 4d35cf301e9f03adb4e88e53bc5820ca4d982d6e9f6241d02583cd672b5dd519 | hERG: {"n": 131, "positives": 86, "auc": 0.8509043927648579, "pr_auc": 0.9225671640772694, "f1": 0.8316831683168316, "mcc": 0.39615305372207926, "brier": 0.17366313934326172, "best_iteration": 10, "train_size": 455, "val_size": 69, "test_size": 131} |
| admet_hia_hou.json | ef46f508c539f4bf076197967c55294a0672891baa12f2ef91a6c7698accd85b | HIA_Hou: {"n": 136, "positives": 115, "auc": 0.906832298136646, "pr_auc": 0.9767590663771127, "f1": 0.9539748953974896, "mcc": 0.6562364470257959, "brier": 0.06711913645267487, "best_iteration": 77, "train_size": 384, "val_size": 58, "test_size": 136} |
| admet_pgp_broccatelli.json | 7dc0f3e05dcffb4e67aa5f58c1f726425e41d9a5b85469b6eb625cc680a4e24e | Pgp_Broccatelli: {"n": 244, "positives": 140, "auc": 0.9283653846153846, "pr_auc": 0.9504150146555788, "f1": 0.8745519713261649, "mcc": 0.7071176420997428, "brier": 0.10247012972831726, "best_iteration": 139, "train_size": 825, "val_size": 150, "test_size": 244} |
| admet_bioavailability_ma.json | 7d4d4118e63884342fc8e877e3d23396fcb3fef6c6e087af6a5c57a90d79c798 | Bioavailability_Ma: {"n": 128, "positives": 100, "auc": 0.6157142857142857, "pr_auc": 0.8334430265645844, "f1": 0.8771929824561403, "mcc": 0.0, "brier": 0.1647500991821289, "best_iteration": 6, "train_size": 448, "val_size": 64, "test_size": 128} |
| admet_lipophilicity_astrazeneca.json | 5a831f48404346edaf40dc82aec4569d9d56bd92e4a25350ec73a9d97dfc1ec1 | Lipophilicity_AstraZeneca: {"n": 840, "rmse": 0.722089478757835, "mae": 0.5544123343642264, "r2": 0.637977220666559, "best_iteration": 289, "train_size": 2940, "val_size": 420, "test_size": 840} |
| admet_solubility_aqsoldb.json | 95ebd2128c02d68fd82aa91704c30873913c33dbb7bb3d516e07496a83bafcea | Solubility_AqSolDB: {"n": 1997, "rmse": 1.2379719250176353, "mae": 0.8628792880285381, "r2": 0.7319110513859102, "best_iteration": 234, "train_size": 6984, "val_size": 999, "test_size": 1997} |

## 关键限制

- GSK3B 测试集阳性比例 89.4%，PR-AUC 高是类别不平衡所致；AUC 与 MCC 更能反映区分度。
- hERG 端点仅 655 条，绝对概率校准不足；下游只作软惩罚。
- 模型仅用于候选排序，不构成实验活性/安全性结论。
