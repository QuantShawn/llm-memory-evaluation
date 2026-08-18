# LLM 记忆管理分类法：离线种子化因子实验

本项目仅使用 Python 标准库，无需 API 或模型凭证，可复现实验结果。项目将论文 [*Memory for Large Language Models*](https://arxiv.org/abs/2607.25380) 中的三条轴——**表示、更新动力学、持久性**——转化为一个受控、预声明的合成因子实验：这些轴能否解释并预测不同记忆机制在准确性、陈旧、污染、保留和资源取舍上的表现？默认运行 32 个共同随机种子，并以配对 Bootstrap 区间报告主要比较。

实验不评测 LLM 性能，也不模拟语言理解、embedding 或真实检索延迟；实验将记忆管理分类法置于机制级压力测试中。

## 运行

需要 Python 3.10+。

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m memory_benchmark.runner --report outputs/report.md
```

默认使用 32 个固定随机种子。可用 `--seeds 3` 快速预览；同样的种子和配置会产生完全相同的工作负载与结果。

## 因子设计

完整矩阵为 2 × 3 × 2 = 12 个组合：

| 轴 | 取值 | 含义 |
|---|---|---|
| 表示 | `implicit` / `explicit` | 前者只按 key 存取，故意丢失 scope 与元数据；后者保存 key、scope、来源、验证状态和时间。 |
| 更新动力学 | `fixed` / `append` / `governed` | 固定快照只采纳第一次观察；追加式保留所有观察并读取最后值；治理式只接收可信、已验证观察并显式 supersede 旧版本。 |
| 持久性 | `context` / `durable` | 容量受限且会话清空的上下文，与跨会话耐久记录。 |

部分组合（例如 implicit + governed）有意作为弱机制对照，而非推荐架构。这种设计有助于隔离每一轴的影响；现实实现中三轴可能相关，不能将矩阵视为完全独立的架构因果估计。

## 合成工作负载与指标

每个试验维护带 scope 的演化事实世界，生成权威更新、矛盾传闻和普通不可信噪声，并跨多个 session 发起查询。配置项在 `src/memory_benchmark/simulation.py` 的 `ExperimentConfig` 中：序列长度、干扰压力（由长度/容量比体现）、更新频率、矛盾率、噪声率、scope 歧义、session 数、记忆容量和查询间隔。

主要指标预先指定为答案准确率；次要指标包括陈旧回答率、污染率、更新收敛代理、按 horizon 分桶的保留衰减、存储足迹、累计检索工作量和 provenance coverage。报告给出多种子均值±样本标准差，并对预先指定的主比较给出共同种子配对差异与 2,000 次确定性 Bootstrap 百分位区间。

运行 benchmark 时，`src/memory_benchmark/charts.py` 会使用 Python 标准库生成自包含 SVG，并写入 `outputs/`；不依赖浏览器、字体包或第三方绘图库。图形采用白底、色盲安全调色板、浅网格和一致字号；报告中的图注使用中文。

## 目录

```text
src/memory_benchmark/simulation.py  配置、工作负载、策略和评估
src/memory_benchmark/runner.py      聚合与 Markdown 报告
src/memory_benchmark/statistics.py  Bootstrap 与共同种子配对比较
tests/test_simulation.py            可复现性、消融、指标边界测试
outputs/report.md                   生成的实验报告
outputs/*.svg                       可复现的图表资产
outputs/paired_effects_forest.svg   共同种子配对效应与 Bootstrap 区间
outputs/sensitivity_panel.svg       低/中/高工作负载压力敏感性
```

## 解读边界

报告测试的是分类法在合成机制层面对取舍的解释/预测是否一致，不证明真实模型架构优劣。真实 LLM 实验还应测量模型输出、自然语言歧义、工具调用、检索质量、真实 token/延迟/费用、领域数据与统计显著性。
