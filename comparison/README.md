# DSTCNet 对照的复算和训练设置

[三队列主表](../README.md) · [复算程序](replay.py) · [FBCCA-DW 实验记录](../docs/fbdw.md) · [数据字段与许可](../DATA.md)

## 从预测复算

在仓库根目录使用 Python 3.10 或更高版本，无需安装外部包。第一条命令检查对照结果，第二条命令会覆盖对照表和图形。

```sh
python reproduce.py --comparison-only --check
python reproduce.py --comparison-only --write
```

| 输入 | 复算时的作用 |
|---|---|
| [Wang、BETA 的封存模型预测](../data/predictions.csv.gz) | 从 576,800 条中取两块校准的 235,200 条 |
| [Wang、BETA 的 DSTCNet 预测](dstcnet.csv.gz) | 三导、九导、十一导各 117,600 条 |
| [Wang、BETA 折号表](folds.csv) | 各自五折，沿用 v1.0.0 的随机代号 |
| [FBCCA-DW 双模型预测](fbdw.csv.gz) | 三导和九导各 6,720 条，每行带两个预测 |
| [FBCCA-DW 十一导参考预测](fbdw_11.csv.gz) | 6,720 条，仅 DSTCNet |

先校验输入文件 SHA-256，再按队列、被试代号、导数、校准组合、查询块和目标号遍历合法键。两套历史数据的预测逐行配对。FBCCA-DW [读取器](fbdw.py)校验同行的两个模型输出，另行校验十一导参考流。遇到缺失、重复、错序、校准测试重合或标签越界即停止。三套数据合计 248,640 次配对判决，另有 124,320 次十一导参考判决。顺序测试是其中一个子集。

## 数据划分与电极

| 数据集 | 人数 | 来源 / 目标（每折） | 物理块 | 校准组合数 | 每个组合的测试条数 | 每人每模型每导数判决数 |
|---|---:|---:|---:|---:|---:|---:|
| Wang Benchmark | 35 | 28 / 7 | 6 | 15 | 160 | 2,400 |
| 标准 BETA | 70 | 56 / 14 | 4 | 6 | 80 | 480 |
| FBCCA-DW | 14 | 13 / 1 | 4 | 6 | 80 | 480 |

每块取全部 40 个目标各一次。穷举两个校准块，其余块作查询。一个物理试次在 Wang 中作查询 10 次，在 BETA 和 FBCCA-DW 中作查询 3 次。每种导数下使用 21,840 条不同物理试次。250 Hz 下只取 125 点实测信号，Wang 和 FBCCA-DW 采用 [140, 640) ms，BETA 采用 [128, 628) ms。

| 条件 | 电极输入顺序 |
|---|---|
| 同位置三导 | POz、PO6、Oz |
| 同位置九导 | POz、Pz、PO3、PO5、PO4、PO6、O1、Oz、O2 |
| 十一导参考 | Oz、O1、O2、POz、PO3、PO4、PO5、PO6、PO7、PO8、Pz |

十一导顺序来自作者的 [eldBETA setting 1](https://github.com/xlgitygity/DSTCNet/blob/1011b2e1c38793af862ffb7a69e56bad57e90aa4/DSTCNet/eldBETA_setting1.py#L28) 和 [setting 2](https://github.com/xlgitygity/DSTCNet/blob/1011b2e1c38793af862ffb7a69e56bad57e90aa4/DSTCNet/eldBETA_setting2.py#L29)。仅借用电极定义。未核实 [DSTCNet 原论文](https://doi.org/10.1016/j.bspc.2026.111115)中 40 目标主实验是否使用这套位置。十一导组只作参考。FBCCA-DW 的电极行号是按公开表推定的，触发解释和核查方法见[数据记录](../docs/fbdw.md)。

## 本次训练采用的设置

[作者网络和滤波器](https://github.com/xlgitygity/DSTCNet/blob/1011b2e1c38793af862ffb7a69e56bad57e90aa4/DSTCNet/Model.py)固定在提交 `1011b2e1c38793af862ffb7a69e56bad57e90aa4`。本次沿用网络结构，包括时序模块内的批归一化层复用，移除未调用的 thop 导入。滤波器组采用原实现的前三个子带，逐个窗口进行双向滤波。FBCCA-DW 对每个窗单独去直流，三套数据均不使用目标测试集估计归一化参数。

| 参数 | 来源预训练 | 个人微调 |
|---|---|---|
| 输入记录 | 同库来源被试的全部区组 | 目标人的两个完整区组 |
| 初始化 | 各折独立随机初始化 | 同一折的来源权重 |
| 训练轮数 | 固定 100 轮 | 固定 150 轮，更新全部参数 |
| 优化器 | Adam，学习率 0.001 | Adam，学习率 0.0005，权重衰减 0.05 |
| 批量 | 64，FBCCA-DW 另保留最后 32 条 | 每轮 64 条加 16 条 |
| 调度 | 余弦调度，T_max = 10 | 同左 |

每一轮的学习率按初始值乘以 `(1 + cos(π × epoch / 10)) / 2` 计算，epoch 从 0 开始，超过 10 轮后继续振荡。每个来源折和校准组合只训练一次，取最后一轮。来源随机种子为 1234 加训练时的折号。微调种子采用 90000 加原队列编号乘 100，再加从 0 起的组合序号。公开代号经过随机重排，不能用来还原原始编号或微调种子。

实际训练在 NVIDIA GB10 上完成，使用 PyTorch 2.11.0、CUDA 13.0、BF16 自动混合精度、FP32 权重和 CUDA Graphs，允许 TF32。测试时切换为评估模式，关闭自动混合精度。每次微调都恢复来源权重和归一化统计，并重置优化器状态。在 Wang 和 BETA 的每个通道条件抽取一人做过两种校准组合的交替重放，回到第一种组合时输出分数一致。Wang 和 BETA 共训练 30 个来源模型、2,835 个个人模型。FBCCA-DW 的三导、九导和十一导各训练 14 个来源模型、84 次个人微调。

### 与原作者公开脚本的具体区别

- [预训练脚本](https://github.com/xlgitygity/DSTCNet/blob/1011b2e1c38793af862ffb7a69e56bad57e90aa4/DSTCNet/UI_Bench_train.py#L28-L52)构建来源名单后，在文件路径中仍使用目标编号。本次明确按封存模型的来源名单读取文件，整折排除目标人，不用目标信号挑选预训练轮数。此处描述的是公开脚本的实现，不能据此判定原论文实际训练时的做法。
- [个体训练脚本](https://github.com/xlgitygity/DSTCNet/blob/1011b2e1c38793af862ffb7a69e56bad57e90aa4/DSTCNet/UD_Bench_train.py#L21-L67)设定了三个训练块、另一个验证块和多个滑窗。本次每条只截一个窗，严格使用两个块校准，测试块不参与模型选择。
- 封存模型沿用 v1.0.0 的[三导、九导融合方案](../docs/protocol.md)，每块分别注册，再平均两份类别分数。DSTCNet 在两块上联合微调。两种方法的数据预算、窗口和划分一致，网络容量、结构先验、集成规模和调参历史存在差异。
- 这些训练设置用于说明预测来源。当前发布从最终类别开始复算，不能单靠本包重训模型，或独立审计训练过程的所有隔离条件。FBCCA-DW 提供额外队列的离线评测，尚无在线系统验证。

## 统计方法

先在每个人内部汇总正确数和总判决数，分别计算准确率和[名义 ITR](../docs/protocol.md)，再按被试等权平均。汇总表也给出队列平均准确率换算的 ITR。两种路径都从整数计数开始。单次选择总时间为 500、1,000、1,050 ms。

配对差为封存模型减 DSTCNet。按匿名代号排序，用 Python 标准库 random.Random 的 choices 在每个队列内有放回地抽取同样多的人，共 30,000 轮。种子等于 20261217 加队列人数和导数。每轮用相同被试计算平均准确率差及平均 1 秒 ITR 差，取 2.5% 和 97.5% 的线性插值分位数。其余两列 ITR 的区间按时长等比换算。区间不含更换种子、重训和模型选择的变异。

[Wang 与 BETA 训练时汇总](training_run_paired.csv)原本使用 NumPy default_rng 抽样。[FBCCA-DW 训练时汇总](fbdw_training_paired.csv)使用 Python 标准库，原始被试顺序与公开代号顺序不同。匿名复算保留点估计，区间端点存在小幅抽样差异。README 和图形采用公开复算结果。

胜平负按每人准确率比较，剔除平局做双侧精确符号检验。`sign_holm` 保留两批比较各自的 Holm 校正，历史队列四项一批，FBCCA-DW 两项一批。`sign_holm_six` 另对六项统一校正。FBCCA-DW 还按原实验设置对两项全组合差值做精确符号翻转检验。被试间共享来源模型或训练数据，统计解释需考虑这种相关性。Wang 排除第 0 折的补充结果只改变汇总名单，未重训。

## 输出索引

| 文件 | 含义 |
|---|---|
| [summary.csv](results/summary.csv) | 主表 12 行，两种 ITR 汇总及样本标准差 |
| [reference_11.csv](results/reference_11.csv) | 三套数据的十一导参考 |
| [participants.csv](results/participants.csv) | 595 行，含三导、九导和十一导 |
| [paired_trials.csv](results/paired_trials.csv) | 每个被试、导数的两方法对错交叉计数 |
| [paired.csv](results/paired.csv) | 六组点估计、配对区间、胜平负及符号检验 |
| [by_fold.csv](results/by_fold.csv) | 各目标折平均准确率差和 1 秒 ITR 差 |
| [fbdw_sign_flip.csv](results/fbdw_sign_flip.csv) | FBCCA-DW 两组精确符号翻转检验 |
| [chronological.csv](results/chronological.csv) · [逐人](results/chronological_participants.csv) · [配对](results/chronological_paired.csv) | FBCCA-DW 只用第 1、2 块校准的三导和九导结果 |
| [chronological_11.csv](results/chronological_11.csv) · [逐人](results/chronological_11_participants.csv) | FBCCA-DW 十一导的相同顺序测试 |
| [wang_excluding_fold0.csv](results/wang_excluding_fold0.csv) | Wang 排除早期开发被试后 28 人的补充统计 |
| [主比较图](../figures/dstcnet.svg) · [顺序测试图](../figures/fbdw_ordered.svg) | 由匿名预测重建的 SVG |
