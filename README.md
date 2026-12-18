# 40 目标 SSVEP 少校准解码

**每个目标校准两次，用 0.50 秒的脑电做 40 分类有多准？** 我们在 Wang Benchmark 和标准 BETA 上保留所有 40 类，每人用 80 条个人校准记录。在相同电极、来源被试划分和测试试次上，仓库封存模型的平均准确率比本次适配的 DSTCNet 高 **20.60 至 21.58 个百分点**。

[下载 v1.1.0 复算包](https://github.com/yuw36719-png/SSVEP-40-Low-Calibration/releases/tag/v1.1.0) · [训练设置与统计方法](comparison/README.md) · [配对统计表](comparison/results/paired.csv) · [数据与许可](DATA.md)

## 同位置三导和九导对照

Wang 共 35 人，BETA 共 70 人。每块覆盖全部 40 个目标。两种方法使用完全相同的两块校准组合和剩余测试区组。表中 ITR 单位为 bits/min，先按被试计算再取平均。列名标出单次选择的**总时间**，在 0.50 秒判别窗外分别加 0、0.50 或 0.55 秒。

| 数据集 | 通道 | 方法 | 准确率 | ITR · 0.50 s | ITR · 1.00 s | ITR · 1.05 s |
|---|---:|---|---:|---:|---:|---:|
| Wang | 3 | 封存模型 | **73.71%** | 385.28 | **192.64** | 183.47 |
| Wang | 3 | DSTCNet | 52.17% | 229.31 | 114.65 | 109.19 |
| Wang | 9 | 封存模型 | **88.16%** | 512.23 | **256.12** | 243.92 |
| Wang | 9 | DSTCNet | 67.15% | 332.88 | 166.44 | 158.52 |
| BETA | 3 | 封存模型 | **65.31%** | 322.88 | **161.44** | 153.75 |
| BETA | 3 | DSTCNet | 44.71% | 182.04 | 91.02 | 86.68 |
| BETA | 9 | 封存模型 | **78.29%** | 423.51 | **211.76** | 201.67 |
| BETA | 9 | DSTCNet | 56.71% | 259.02 | 129.51 | 123.34 |

![相同三导和九导的两块校准结果。左图为平均准确率，右图为逐人差值均值与配对 95% 区间](figures/dstcnet.svg)

### 逐人差值

下表用封存模型减去 DSTCNet，按被试配对重采样 30,000 次。差值从未舍入的数值计算。四组中每位被试的准确率都提高了。同一人参与了三导和九导两次比较，参与者共 105 人。

| 条件 | 准确率差及 95% 区间（百分点） | 1.00 s ITR 差（bits/min） | 胜 / 平 / 负 |
|---|---:|---:|---:|
| Wang · 3 导 | +21.54 [19.04, 24.08] | +77.98 | 35 / 0 / 0 |
| Wang · 9 导 | +21.00 [18.24, 23.79] | +89.67 | 35 / 0 / 0 |
| BETA · 3 导 | +20.60 [18.75, 22.54] | +70.42 | 70 / 0 / 0 |
| BETA · 9 导 | +21.58 [19.27, 24.01] | +82.25 | 70 / 0 / 0 |

这些区间可以用公开的匿名预测重算。初次训练分析使用不同的被试顺序和随机数生成器，[原区间](comparison/training_run_paired.csv)也随包保留。两次分析的平均差值一致。

[完整主表及两种 ITR 汇总](comparison/results/summary.csv) · [逐人明细](comparison/results/participants.csv) · [每人两种方法的对错计数](comparison/results/paired_trials.csv) · [分折结果](comparison/results/by_fold.csv)

## DSTCNet 十一导参考组

这组只提供额外电极条件下的参考。我们采用作者在两份 eldBETA 脚本中列出的 11 个电极，在本项目的 Wang 和标准 BETA 上训练。原论文 40 目标主实验的 11 导位置尚未核实，未将此组纳入上面的同电极比较。

| 数据集 | 准确率 | ITR · 0.50 s | ITR · 1.00 s | ITR · 1.05 s |
|---|---:|---:|---:|---:|
| Wang | 67.87% | 337.87 | 168.93 | 160.89 |
| BETA | 57.42% | 263.63 | 131.82 | 125.54 |

[十一导参考表](comparison/results/reference_11.csv) · [电极位置与作者代码出处](comparison/README.md)

## 如何复现表格和图形

从逐试次预测开始，使用 Python 3.10 或更高版本的标准库。无需 GPU、原始 EEG 或模型权重。下载压缩包的读者可直接在解压后的仓库根目录运行第三行。

```sh
git clone --branch v1.1.0 --depth 1 https://github.com/yuw36719-png/SSVEP-40-Low-Calibration.git
cd SSVEP-40-Low-Calibration
python reproduce.py --check
```

脚本校验输入文件、逐行核对试次身份，重建原有实验和本次对照。终端应显示以下两行，分别说明匹配数量和校验结果。

```text
DSTCNet | 235,200 paired decisions | 117,600 11-channel reference decisions
All tables and figures match.
```

| 操作 | 在仓库根目录执行 |
|---|---|
| 只核对 DSTCNet 对照 | `python reproduce.py --comparison-only --check` |
| 重新生成所有结果表和图形，覆盖对应输出 | `python reproduce.py --write` |
| 运行测试 | `python -m unittest discover -s tests -v` |

若系统使用 `python3` 命令，请相应替换 `python`。公开包复现到预测级，包含最终预测和统计代码。网络重训、预处理和分数融合所需的原始信号、权重及训练工程未随包发布。

## 这次比较能说明什么？

- 结果反映统一数据预算下两套方法的回顾性离线表现。DSTCNet 使用[作者网络](https://github.com/xlgitygity/DSTCNet/tree/1011b2e1c38793af862ffb7a69e56bad57e90aa4/DSTCNet)，按本项目的五折和两块校准规则重训。本文所列 DSTCNet 数字均来自本次实验，不能用来替代 [Xu 等人原论文](https://doi.org/10.1016/j.bspc.2026.111115)的报告值。
- 两种方法在每折使用相同的来源被试，每折排除目标人所在的整折。封存模型有过历史开发、选导和集成，双方的调参成本和模型容量不同。剔除 Wang 早期参与选导的 7 人后，[余下 28 人](comparison/results/wang_excluding_fold0.csv)的三导、九导平均差为 20.06 和 20.04 个百分点。该分析仍使用历史队列。
- 同一物理试次可以对应多个校准组合。区间按人计算，不把重复判决视为独立试次。三种名义 ITR 均没有另行计入视觉延迟、计算延迟、纠错和初始校准耗时。在线速率仍需实测。

## 封存模型的一块、两块和三块校准

下表保留 [v1.0.0](https://github.com/yuw36719-png/SSVEP-40-Low-Calibration/releases/tag/v1.0.0) 的校准量实验。DSTCNet 本次只跑两块校准。

| 数据集 | 通道 | 1 块 · 40 条 | 2 块 · 80 条 | 3 块 · 120 条 |
|---|---:|---:|---:|---:|
| Wang | 3 | 70.65% | **73.71%** | 74.82% |
| Wang | 9 | 85.80% | **88.16%** | 88.95% |
| BETA | 3 | 62.30% | **65.31%** | 66.58% |
| BETA | 9 | 75.35% | **78.29%** | 79.29% |

![封存模型在两套数据上的校准量与准确率](figures/calibration.svg)

[原实验设计和 ITR 公式](docs/protocol.md) · [两块主表](results/two_blocks.csv) · [原逐人统计](results/participants.csv) · [12 组完整结果](results/summary.csv) · [每增加一块的变化](results/paired_changes.csv) · [两块 ITR 图](figures/two_blocks.svg)

## 数据来源与许可

原始数据见[清华大学脑机接口研究组下载页](https://bci.med.tsinghua.edu.cn/download.html)，对应 [Wang Benchmark](https://doi.org/10.1109/TNSRE.2016.2627556) 和 [BETA](https://doi.org/10.3389/fnins.2020.00627)。请在引用时注明仓库版本、模型、数据集、校准量、电极、计时和汇总方式。

[Apache-2.0](LICENSE) 仅适用于本仓库新写的 Python 复算、制图和测试代码。预测、报告及图表的使用范围见 [DATA.md](DATA.md)。本仓库未分发上游 DSTCNet 代码或权重。
