# 公开文件、字段与使用范围

[首页](README.md) · [算法](docs/method.md) · [划分、选参与统计](docs/protocol.md)

## 预测文件

CSV 均有标题行，使用 UTF-8、逗号和 LF 换行。`.gz` 文件解压后直接读取。每行在同一试次键下横向排列各模型的最终预测。区组、目标标签和预测均从 1 起算。目标号遵循数据集自身的类别顺序。

| 文件 | 数据行数 | 一行对应什么 |
|---|---:|---|
| [two.csv.gz](data/two.csv.gz) | 372,960 | 两块单窗的一条查询。三导、九导共 248,640 行，十一导 124,320 行。 |
| [benchmark.csv.gz](data/benchmark.csv.gz) | 42,000 | Wang 五窗的一条查询在一个时间偏移下的判决，包含第 5、6 块。 |
| [folds.csv](data/folds.csv) | 105 | Wang、BETA 的公开代号与外层折号 0–4。FBCCA-DW 逐人留一。 |
| [selected.csv](data/selected.csv) | 177 | DSTCNet 调优策略的实际选择。两块按外层折或留一人记录 72 行，五窗按人记录 105 行。 |

### 试次键和预测

- `dataset` 为 `wang`、`beta`、`fbdw`。`participant` 沿用历史公开代号 W001–W035、B001–B070、D001–D014。跨数据集的数字部分没有对应关系。
- `channels` 为 3、9 或 11。`calibration_blocks` 用加号连接升序区组号。`query_block` 是测试块。五窗另有 `window` 列，0–4 表示相对首窗的整秒偏移。`target` 是真实类别。每组键按目标 1–40 展开，训练和测试块不重合。
- `ours` 对应 O，五窗另有 `ours_matched` 对应 M。十一导这两列留空。`dst_original` 对应 D，`dst_tuned` 对应 T。模型代号附加导数，例如 `O9`、`T11`。
- `selected.csv` 中 `protocol` 为 `two` 或 `bench`。`unit` 表示外层折或匿名受试者。`source_epoch` 是预训练检查点，`mode`、`lr`、`decay`、`epochs` 是微调模式、初始学习率、耦合权重衰减和微调轮数。

### 复算输出

| 文件 | 每行与字段 |
|---|---|
| [participants.csv](results/participants.csv) | 4,004 行。按协议、数据集、模型和人统计正确数 `correct`、判决数 `decisions`、百分比准确率 `accuracy` 及三种 ITR。 |
| [scores.csv](results/scores.csv) | 108 行。`n` 是人数，正确数和判决数为队列合计，准确率为逐人均值，`sd` 为按人计算的样本标准差。`itr500/1000/1050` 是逐人 ITR 均值，`frommean500/1000/1050` 由平均准确率换算，单位均为 bit/min。 |
| [contrasts.csv](results/contrasts.csv) | 132 行。`cohort` 为队列，`contrast` 左减右。`delta_pp`、`lo_pp`、`hi_pp` 为准确率差及 95% 区间，单位为百分点。`wins/ties/losses` 为胜平负人数。`itr1000_delta/lo/hi` 为总耗时 1 秒时的 ITR 差与区间。`signP` 为双侧精确符号检验，`holm_family` 是族内校正后 p 值，空白表示未做校正。 |
| [两块图](figures/two.svg) · [五窗图](figures/benchmark.svg) | 由相同的汇总数据生成，图中数值为按人平均的百分比准确率。 |

`two` 包括所有两块组合，`two_firstpair` 是校准块 1+2 的子集。`bench_all5` 汇总五个时间偏移，`bench_w0` 至 `bench_w4` 各取一个偏移。不要将重叠的统计口径相加。复算读取原始整数计数，CSV 浮点数保留 12 位有效数字。

## 授权与隐私

根目录的 [Apache License 2.0](LICENSE) 仅适用于本项目带有相应 SPDX 标记的新增代码，包括 [reproduce.py](reproduce.py)、[study.py](study.py)、[plots.py](plots.py) 和[测试](tests/test_replay.py)。

逐试次预测、逐人结果、训练设置、汇总表、图形和说明文档作为研究复核材料公开，允许下载并在本地核对所报告的统计结果。本发布没有另行授予上述研究材料的再分发或商业使用许可。原始数据和上游实现的使用条件由各自发布者规定。

公开包不含原始 EEG、原始编号、身份映射、逐人训练种子、训练日志或模型权重。随机代号降低关联风险，仍可能与其他公开资料交叉关联。请勿尝试识别参与者。

## 数据和基线来源

引用结果时请注明仓库版本、评测协议及对应数据来源。三套数据的发布入口见[清华大学脑机接口研究组](https://bci.med.tsinghua.edu.cn/download.html)。

- Wang 等，[A Benchmark Dataset for SSVEP-Based Brain–Computer Interfaces](https://doi.org/10.1109/TNSRE.2016.2627556)
- Liu 等，[BETA: A Large Benchmark Database Toward SSVEP-BCI Application](https://doi.org/10.3389/fnins.2020.00627)
- Chen 等，[A novel training-free recognition method for SSVEP-based BCIs using dynamic window strategy](https://doi.org/10.1088/1741-2552/ab914e)
- [DSTCNet 论文](https://doi.org/10.1016/j.bspc.2026.111115) · [本次参照的作者代码版本](https://github.com/xlgitygity/DSTCNet/tree/1011b2e1c38793af862ffb7a69e56bad57e90aa4)
