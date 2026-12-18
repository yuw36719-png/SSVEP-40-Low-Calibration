# 文件、字段和使用范围

## 授权范围

仓库根目录的 [Apache License 2.0](LICENSE) 仅覆盖带有相应 SPDX 标记的 [复算脚本](reproduce.py)、[制图脚本](plots.py)、[共享统计函数](study.py)、[对照复算代码](comparison/replay.py)、[FBCCA-DW 复算代码](comparison/fbdw.py)、[对照制图代码](comparison/figure.py)和[测试代码](tests/)。

逐试次预测、逐人统计、汇总表、图形和说明文档作为本次研究的复核材料公开，不随代码授予 Apache-2.0 许可。公开包允许下载并在本地核对所报告的统计结果。本发布没有另行授予研究材料的再分发或商业使用许可。原始 EEG、数据集说明和上游模型权重均不在包中。原始数据的使用条件由各自发布者规定。

引用结果时请注明本仓库版本及对应数据来源。三个原始数据集可从[清华大学脑机接口研究组](https://bci.med.tsinghua.edu.cn/download.html)获取。

- Wang et al. [A Benchmark Dataset for SSVEP-Based Brain–Computer Interfaces](https://doi.org/10.1109/TNSRE.2016.2627556)
- Liu et al. [BETA: A Large Benchmark Database Toward SSVEP-BCI Application](https://doi.org/10.3389/fnins.2020.00627)
- Chen et al. [A novel training-free recognition method for SSVEP-based BCIs using dynamic window strategy](https://doi.org/10.1088/1741-2552/ab914e)

## v1.2.0 增加的 FBCCA-DW 数据

[三导和九导预测](comparison/fbdw.csv.gz)为 gzip 压缩 CSV，13,440 行配对判决。前六列与下表的试次键相同，`dataset` 为 `fbdw`，`participant` 为随机代号 D001 至 D014，两个预测列分别为 `ours`、`dstcnet`。[十一导预测](comparison/fbdw_11.csv.gz)沿用单模型七列结构，6,720 条，仅含 DSTCNet。三种导数共用相同被试代号。每人 4 块，所有两块组合升序排列，再按剩余块和目标号排列。顺序测试只读 `1+2` 的行。

本队列逐人留一。汇总表中的 `fold` 是公开代号的数字部分减 1，保留留一关系，未公开原始折号。原始被试编号、映射、逐人种子、训练日志、脑电和权重均不随包发布。重编号降低关联风险，无法排除与其他公开资料交叉识别的可能。请勿尝试识别参与者。研究材料与新增代码的使用范围沿用本页约定。

## v1.1.0 增加的 DSTCNet 对照

[对照实验目录](comparison/README.md)沿用本文的授权边界。代码授权仅覆盖本仓库新写的带 SPDX 标记的 Python 代码。上游网络实现、数据和权重不在包中。引用对照请同时注明 [DSTCNet 原论文](https://doi.org/10.1016/j.bspc.2026.111115) 与本仓库采用的统一评估设置。

[新增预测](comparison/dstcnet.csv.gz)采用下表的 7 个字段。它只包含两块校准，通道数可取 3、9、11。封存模型文件中的 3、9 导分别与其逐行对齐，11 导只作为附加参考。被试代号与 v1.0.0 一致。[折号表](comparison/folds.csv)中的 fold 取 0 至 4，记录目标人所属折。相邻的数据集、代号和折号信息只用于核验条件和分组。对照统计输出见[结果索引](comparison/README.md)。

## 封存模型的预测记录

[data/predictions.csv.gz](data/predictions.csv.gz) 是带标题行的 gzip 压缩 CSV。每一行表示一个模型在一个校准集合下对一条物理试次的判决。所有区组号和目标号从 1 开始。目标号遵循各数据集自身的原始类别顺序。

| 字段 | 定义 |
|---|---|
| `dataset` | `wang` 或 `beta` |
| `participant` | 本次发布重新随机编号的被试代号，W001–W035 或 B001–B070 |
| `channels` | 封存模型的记录通道数，3 或 9 |
| `calibration_blocks` | 按升序用加号连接的完整校准区组，如 `1+3` |
| `query_block` | 测试区组，必须在校准集合之外 |
| `target` | 原始目标号，1–40 |
| `prediction` | 融合后的预测目标号，1–40 |

被试代号在同一队列的两套模型和三个校准预算间保持一致，以便做配对分析。未附原始编号映射、个人资料、时间戳或脑电波形。重编号用于减少可识别信息，不能保证与其他公开预测交叉比对时完全无法关联。请勿尝试识别参与者。

公开记录按队列、重编号、通道数、校准块数、校准组合字典序、测试块和目标号排列。文件只含最终类别。前六个字段共同确定一条判决。若要定位原始物理试次，键为被试所属队列、被试代号、测试区组和目标号。

## 封存模型的输出文件

| 文件 | 行数 | 内容 |
|---|---:|---|
| [participants.csv](results/participants.csv) | 630 | 每人、每套模型、每档预算的正确数、总判决数、准确率、每次选择信息量和三种 ITR |
| [two_blocks.csv](results/two_blocks.csv) | 4 | 两块校准主结果 |
| [summary.csv](results/summary.csv) | 12 | 两队列、两套模型及三档预算的完整统计 |
| [paired_changes.csv](results/paired_changes.csv) | 8 | 第二块和第三块对每组的增量，含提高、持平和下降的人数 |

`blocks` 为校准区组数，`calibration_trials` 为每人的校准试次数。`decisions` 统计区组轮换下的全部判决。`accuracy_pct` 为百分数，`accuracy_change_pp` 为百分点差。带 `sd_` 前缀的列是被试间样本标准差。ITR 的单位为 bits/min，字段名末尾的毫秒数表示一次选择的总时间。`mean_itr_` 和 `itr_from_mean_acc_` 的含义见[计时与汇总](docs/protocol.md)。表内保留六位小数，统计使用未舍入的分子和分母。

[主结果图](figures/two_blocks.svg) 展示两块校准的三种名义 ITR，[校准曲线](figures/calibration.svg) 展示准确率随预算的变化。仓库文件的 SHA-256 摘要见 [SHA256SUMS](SHA256SUMS)。
