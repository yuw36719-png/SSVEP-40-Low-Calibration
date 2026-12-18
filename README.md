# 40 目标 SSVEP 少校准解码

**每个目标只校准两次，用 0.50 秒脑电区分 40 个目标，封存模型与 DSTCNet 的表现如何？** 在 Wang、BETA 和 FBCCA-DW 上，封存模型在同位置三导和九导的六组比较中都取得了更高的平均准确率。新增的 FBCCA-DW 外部评测中，三导平均提高 **24.88 个百分点**，九导提高 **33.56 个百分点**。

[下载 v1.2.0 复算包](https://github.com/yuw36719-png/SSVEP-40-Low-Calibration/releases/tag/v1.2.0) · [训练设置与统计方法](comparison/README.md) · [FBCCA-DW 数据处理](docs/fbdw.md) · [数据与许可](DATA.md)

## 三套数据的三导、九导和十一导结果

每人用两个完整区组校准，共 80 条，剩余区组测试。主分析遍历所有两块组合。三导和九导按相同电极位置配对，十一导仅列 DSTCNet 参考结果。各组在同一数据集内使用相同的来源被试、个人校准和查询试次。Wang 和标准 BETA 沿用历史五折，FBCCA-DW 按被试逐人留一，两种模型都在新队列内重新训练。结果均为本项目的离线评测。

| 数据集 | 导数 | 方法 | 准确率 | 纯解码 ITR | ITR（+0.50 s） | ITR（+0.55 s） |
|---|---:|---|---:|---:|---:|---:|
| Wang · 35 人 | 3 | 封存模型 | **73.71%** | 385.28 | **192.64** | 183.47 |
| Wang | 3 | DSTCNet | 52.17% | 229.31 | 114.65 | 109.19 |
| Wang | 9 | 封存模型 | **88.16%** | 512.23 | **256.12** | 243.92 |
| Wang | 9 | DSTCNet | 67.15% | 332.88 | 166.44 | 158.52 |
| Wang | 11 | DSTCNet（参考） | 67.87% | 337.87 | 168.93 | 160.89 |
| BETA · 70 人 | 3 | 封存模型 | **65.31%** | 322.88 | **161.44** | 153.75 |
| BETA | 3 | DSTCNet | 44.71% | 182.04 | 91.02 | 86.68 |
| BETA | 9 | 封存模型 | **78.29%** | 423.51 | **211.76** | 201.67 |
| BETA | 9 | DSTCNet | 56.71% | 259.02 | 129.51 | 123.34 |
| BETA | 11 | DSTCNet（参考） | 57.42% | 263.63 | 131.82 | 125.54 |
| FBCCA-DW · 14 人 | 3 | 封存模型 | **58.17%** | 272.30 | **136.15** | 129.67 |
| FBCCA-DW | 3 | DSTCNet | 33.29% | 115.79 | 57.89 | 55.14 |
| FBCCA-DW | 9 | 封存模型 | **71.86%** | 368.92 | **184.46** | 175.67 |
| FBCCA-DW | 9 | DSTCNet | 38.30% | 141.30 | 70.65 | 67.29 |
| FBCCA-DW | 11 | DSTCNet（参考） | 39.82% | 148.37 | 74.18 | 70.65 |

[十一导参考组](comparison/results/reference_11.csv)采用[作者 eldBETA 代码列出的电极](comparison/README.md)，原论文 40 目标主实验的十一导位置仍待核实。下图和配对统计只比较同位置的三导和九导。

ITR 单位为 bits/min，先逐人计算再等权平均。三列的单次选择总时间依次为 0.50、1.00、1.05 秒。[汇总表](comparison/results/summary.csv)还给出用队列平均准确率换算的 ITR 和被试间标准差。名义计时不另加视觉延迟、计算、纠错或初始校准时间，在线速率仍需实测。

![三套数据上的三导和九导准确率，以及封存模型相对 DSTCNet 的平均准确率差和配对 95% 区间](figures/dstcnet.svg)

### 同一被试的差值

下表用封存模型减去 DSTCNet。差值从未舍入的计数计算，置信区间在每套数据内按被试配对重采样 30,000 次。一个人在同一导数下只贡献一个差值，重复使用的物理试次不单独作为统计样本。

| 条件 | 准确率差及 95% 区间（百分点） | 总计 1.00 s 的 ITR 差（bits/min） | 胜 / 平 / 负 |
|---|---:|---:|---:|
| Wang · 3 导 | +21.54 [19.04, 24.08] | +77.98 | 35 / 0 / 0 |
| Wang · 9 导 | +21.00 [18.24, 23.79] | +89.67 | 35 / 0 / 0 |
| BETA · 3 导 | +20.60 [18.75, 22.54] | +70.42 | 70 / 0 / 0 |
| BETA · 9 导 | +21.58 [19.27, 24.01] | +82.25 | 70 / 0 / 0 |
| FBCCA-DW · 3 导 | +24.88 [20.31, 29.43] | +78.25 | 14 / 0 / 0 |
| FBCCA-DW · 9 导 | +33.56 [29.18, 37.63] | +113.81 | 14 / 0 / 0 |

[配对统计及校正后的检验](comparison/results/paired.csv) · [逐人结果](comparison/results/participants.csv) · [对错交叉计数](comparison/results/paired_trials.csv) · [FBCCA-DW 精确符号翻转检验](comparison/results/fbdw_sign_flip.csv)

表中区间可由公开的随机重编号记录复算。重编号改变了抽样顺序，区间端点与[原始统计汇总](comparison/fbdw_training_paired.csv)略有差异，平均值、胜负数和精确检验一致。

## FBCCA-DW 顺序测试

**只用第 1、2 块校准，第 3、4 块测试。** 每人每个配置只测试 80 条，避免用较晚的记录校准较早的查询。这是主分析六种组合中的一种，不增加独立样本。

| 导数 | 方法 | 准确率 | 纯解码 ITR | ITR（+0.50 s） | ITR（+0.55 s） |
|---:|---|---:|---:|---:|---:|
| 3 | 封存模型 | **56.79%** | 269.44 | **134.72** | 128.31 |
| 3 | DSTCNet | 32.68% | 115.21 | 57.60 | 54.86 |
| 9 | 封存模型 | **69.46%** | 358.35 | **179.17** | 170.64 |
| 9 | DSTCNet | 39.73% | 152.27 | 76.14 | 72.51 |
| 11 | DSTCNet（参考） | 39.46% | 150.26 | 75.13 | 71.55 |

封存模型在三导上平均领先 24.11 个百分点（14 胜），在九导上平均领先 29.73 个百分点（13 胜 1 负）。十一导的 1,120 次顺序测试判决已包含在完整轮换的 6,720 次判决中。

[顺序测试主表](comparison/results/chronological.csv) · [十一导参考](comparison/results/chronological_11.csv) · [逐人明细](comparison/results/chronological_participants.csv) · [配对区间](comparison/results/chronological_paired.csv)

<details>
<summary>展开查看 14 人的顺序测试图</summary>

![同一行对应同一匿名被试。三导 14 人领先，九导 13 人领先、1 人落后](figures/fbdw_ordered.svg)

</details>

## 如何复算

仅需 Python 3.10 或更高版本的标准库。下载并解压 [v1.2.0](https://github.com/yuw36719-png/SSVEP-40-Low-Calibration/releases/tag/v1.2.0) 后，在含 `reproduce.py` 的目录运行最后一行。也可以从 Git 获取指定版本。

```sh
git clone --branch v1.2.0 --depth 1 https://github.com/yuw36719-png/SSVEP-40-Low-Calibration.git
cd SSVEP-40-Low-Calibration
python reproduce.py --check
```

复算器校验输入摘要和逐试次身份，再从预测重建统计表和图形。完整输出中应出现以下两行。

```text
DSTCNet | 248,640 paired decisions | 124,320 11-channel reference decisions
All tables and figures match.
```

| 操作 | 在仓库根目录执行 |
|---|---|
| 只核对三个数据集的 DSTCNet 对照与顺序测试 | `python reproduce.py --comparison-only --check` |
| 重建并覆盖结果表和图形 | `python reproduce.py --write` |
| 运行测试 | `python -m unittest discover -s tests -v` |

如系统使用 `python3`，请替换命令中的 `python`。这是**预测级复算**。无需 GPU、网络、原始 EEG 或模型权重。仓库提供训练设置，未提供从脑电重训所需的完整工程，也无法仅凭最终预测独立审计训练隔离。

## 如何理解比较

- Wang 和 BETA 有历史开发和分析记录。剔除 Wang 曾用于选导的 7 人后，[剩余 28 人](comparison/results/wang_excluding_fold0.csv)的三导、九导平均差分别为 20.06、20.04 个百分点。
- 未在既有项目记录或 DSTCNet 公开材料中发现此前使用 FBCCA-DW 的证据。新队列共 14 人，来源训练使用另外 13 人。原始矩阵缺少电极名，行号按博睿康 64 导表推定。触发码、通道核验和个人 CNN 确定性重算见[实验说明](docs/fbdw.md)。
- 两种方法共享数据预算和划分，集成规模、模型容量和调参历史不同。DSTCNet 数值来自本项目对[作者网络](https://github.com/xlgitygity/DSTCNet/tree/1011b2e1c38793af862ffb7a69e56bad57e90aa4/DSTCNet)的适配，原始成绩见 [Xu 等人的论文](https://doi.org/10.1016/j.bspc.2026.111115)。当前比较使用固定种子，无法据此判断跨随机种子的稳定性。

## 封存模型的校准量对照

仅 Wang 和 BETA 保留 [v1.0.0](https://github.com/yuw36719-png/SSVEP-40-Low-Calibration/releases/tag/v1.0.0) 的 1、2、3 块实验。FBCCA-DW 和全部 DSTCNet 对照只评测两块校准。

| 数据集 | 导数 | 1 块 · 40 条 | 2 块 · 80 条 | 3 块 · 120 条 |
|---|---:|---:|---:|---:|
| Wang | 3 | 70.65% | **73.71%** | 74.82% |
| Wang | 9 | 85.80% | **88.16%** | 88.95% |
| BETA | 3 | 62.30% | **65.31%** | 66.58% |
| BETA | 9 | 75.35% | **78.29%** | 79.29% |

![封存模型在两套历史数据上的校准量与准确率](figures/calibration.svg)

[原实验设计和 ITR 公式](docs/protocol.md) · [两块主表](results/two_blocks.csv) · [原逐人统计](results/participants.csv) · [12 组完整结果](results/summary.csv) · [每增加一块的变化](results/paired_changes.csv) · [两块 ITR 图](figures/two_blocks.svg)

## 数据来源与许可

原始数据可从[清华大学脑机接口研究组](https://bci.med.tsinghua.edu.cn/download.html)获取，分别见 [Wang Benchmark](https://doi.org/10.1109/TNSRE.2016.2627556)、[BETA](https://doi.org/10.3389/fnins.2020.00627) 和 [FBCCA-DW](https://doi.org/10.1088/1741-2552/ab914e)。引用时请注明版本、模型、数据集、校准量、电极、计时与汇总方式。

[Apache-2.0](LICENSE) 仅适用于本仓库新写的 Python 复算、制图和测试代码。预测、报告和图表的使用范围见 [DATA.md](DATA.md)。本仓库未分发上游网络实现、原始脑电或权重。
