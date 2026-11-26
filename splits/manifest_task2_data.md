# 任务2 数据 Manifest

- 任务：任务2（A 派发，B 执行，A 复核）
- 执行人：B；AI 助手：小研（拉数、训练、调参）；判断：B
- 时间：2026-11-13（Asia/Shanghai）
- ChEMBL API：`https://www.ebi.ac.uk/chembl/api/data`
- 靶点：BACE1 = `CHEMBL4822`；GSK3B = `CHEMBL262`
- 活性类型：IC50、Ki、Kd、EC50；只保留有 `pchembl_value` 的记录
- 分子级聚合：同一 molecule_chembl_id 取 pChEMBL 中位数；active ≥ 6；inactive ≤ 5；5–6 之间的灰区不参与训练
- 数据规模：15626 条 BACE1 活性记录 / 8114 条 GSK3B 活性记录
- 建模分子：BACE1 8083 个，GSK3B 4071 个
- scaffold split：Murcko scaffold 分组，seed=42，test≈20%、val≈10%；同一 scaffold 不出现在两个 split
- scaffold 重叠检查：{"bace1": {"train_test": 0, "train_val": 0, "val_test": 0}, "gsk3b": {"train_test": 0, "train_val": 0, "val_test": 0}}
- TDC 端点：BBB_Martins, CYP3A4_Veith, hERG, HIA_Hou, Pgp_Broccatelli, Bioavailability_Ma, Lipophilicity_AstraZeneca, Solubility_AqSolDB
- 随机种子：42（split 与 XGBoost 共用）
- 脚本：`AD_Project/tools/task2_data.py`、`task2_prepare.py`、`task2_train.py`
- 复现：`python AD_Project/tools/task2_data.py && python AD_Project/tools/task2_prepare.py && python AD_Project/tools/task2_train.py`

## 文件哈希

| 文件 | 字节 | SHA-256 |
|------|------|---------|
| chembl_activity_bace1.csv | 2186094 | beabfb654f24f01b2b756dee31ca7de26174daad030168da94151e520a2c1922 |
| chembl_modeling_bace1.csv | 1427692 | 59556436e159538e49ec5a1d4b9d55a8138e5459f7affe31398a5b8a21bde0b7 |
| split_bace1.csv | 1455405 | 7c218632949a9cd72b070e6b41e9f77f83d9d41c4bfc6671543eb191f6c8ecf3 |
| chembl_activity_gsk3b.csv | 1006380 | 6c926d64c0dc6c8d373d5a394fca9f74ba17de141a39e249dd98e1278cadc52c |
| chembl_modeling_gsk3b.csv | 685040 | 01aab2edc481e21b43e11177a250c1f5588667cd3f61ad5e236fa63ac5ae00b4 |
| split_gsk3b.csv | 661654 | dffdad27938c1e385179a5d301208255be4474853ed9afff00826961a46eb8b9 |
| tdc_BBB_Martins.csv | 137899 | eb32676c7bf6e2bcd98b7625186bbb2ba4e4644c1d1468dfa18b6be665bd5e98 |
| tdc_CYP3A4_Veith.csv | 746183 | 4c85a4cea9ffadd36fdd188f96b866d1d8db5d333a6d423172cf4363a585565a |
| tdc_hERG.csv | 50174 | dfce97b6a89b710d20c93cf211f005fbee0d8445a60ca7df584cac430798a379 |
| tdc_HIA_Hou.csv | 40140 | 9040c5985fd366acf736bca1587902af28450976410fe99db82027e5d9c713b4 |
| tdc_Pgp_Broccatelli.csv | 125532 | 4fddc785a4f7109a92c60781fad9070a3917309cac5a78ac8e37bba17c54c9c0 |
| tdc_Bioavailability_Ma.csv | 43656 | 43d5b270657a819a48615e7976081b9215456ce4e5cad91a0a36d9fb5bd78508 |
| tdc_Lipophilicity_AstraZeneca.csv | 297882 | 14add1edb356e62f78256ff964c0cbba03c007be3ff48d6d4c18679f307f1d4c |
| tdc_Solubility_AqSolDB.csv | 852658 | 0b593f7b55abbe477ba4284aefd7b5450551f4ed21ac4aed80a097931141c9a4 |

## 降级/限制

- 本机 Python 3.14 无 xgboost cp314 wheel，安装的是官方 `xgboost-3.4.1-py3-none-win_amd64`（Python 无关的原生 wheel），仍是 XGBoost，不是替代算法。
- TDC `Bioavailability_Ma` 样本仅 640，测试 AUC 0.616，已如实记录，不用它单独做硬结论。
- ChEMBL 活性数据存在测定类型/assay 异质性；分子级中位数是常用折中，不等同于统一实验协议。
