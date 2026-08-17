"""Create the Markdown report and SVG figures for the experiment."""
from __future__ import annotations

import argparse
from pathlib import Path

from .charts import forest_effects, sensitivity_panel, write_charts
from .simulation import ExperimentConfig, Variant, ablations, aggregate
from .statistics import paired_comparison, sensitivity_conditions


def f(v: float) -> str: return f"{v:.1%}"
def cell(s: dict[str, tuple[float, float]], key: str) -> str: return f"{f(s[key][0])} ± {f(s[key][1])}"


def report(config: ExperimentConfig, matrix: dict, ablated: dict, comparison: dict, effects: list, sensitivity: list) -> str:
    key = matrix["explicit/governed/durable"]
    baseline = matrix["explicit/append/durable"]
    compact = "\n".join(f"| {name} | {cell(matrix[name], 'accuracy')} | {cell(matrix[name], 'stale_rate')} | {cell(matrix[name], 'contamination_rate')} | {matrix[name]['retrieval_work'][0]:.0f} |"
                         for name in ("explicit/governed/durable", "explicit/append/durable", "explicit/governed/context", "implicit/governed/durable"))
    full = "\n".join(f"| {name} | {cell(s, 'accuracy')} | {cell(s, 'stale_rate')} | {cell(s, 'contamination_rate')} | {s['storage'][0]:.1f} | {s['retrieval_work'][0]:.0f} |"
                     for name, s in matrix.items())
    return f"""# LLM 记忆管理分类法：合成因子实验

## 摘要

本研究以完全离线、确定性合成模拟检验记忆分类法的表示、更新动力学与持久性三轴，是否能预测机制层面的准确性、陈旧、污染及资源取舍。32 个共同随机种子上的主比较显示：`explicit/governed/durable` 的准确率为 **{cell(key, 'accuracy')}**，而预声明的追加式耐久基线为 **{cell(baseline, 'accuracy')}**。这是关于此合成协议的统计证据，不是对真实 LLM 架构的验证。

## 实验流程与主要图形

![实验流程](experimental_workflow.svg)

*图 1。共同种子、受控工作负载、因子机制和统一推断流程。*

![策略质量](quality_bars.svg)

*图 2。主要比较；误差线为基于 32 个种子的近似 95% CI。*

![准确率与检索成本](accuracy_retrieval_tradeoff.svg)

*图 3。完整 2×3×2 矩阵的准确率—检索工作权衡；横轴为对数尺度。*

![保留率曲线](retention_by_horizon.svg)

*图 4。不同查询 horizon 的保留率。*

![消融](governance_ablations.svg)

*图 5。移除 scope、验证或 supersession 的局部消融。*

![因子热图](factorial_heatmap.svg)

*图 6。完整因子矩阵的准确率（每格为跨种子均值）。*

## 1. 论文主张—实验映射

| 论文中的分类维度 | 可操作化机制 | 可证伪预测 | 报告证据 |
|---|---|---|---|
| 表示 | key-only vs key+scope+provenance | 显式表示减少 scope 混淆 | 图 5、图 6 与 no-scope 消融 |
| 更新动力学 | fixed / append / governed | 验证与 supersession 改变陈旧/污染面 | 图 2、图 5 与消融 |
| 持久性 | session-bound context vs durable store | durable 改变长时保留与成本 | 图 3、图 4、表 2 |

## 2. 研究问题与可检验假设

- **RQ1（表示）**：显式 scope/provenance 是否减少同名事实混淆？H1：explicit 高于 implicit，且 provenance coverage 更高。
- **RQ2（更新）**：验证和 supersession 是否降低污染/陈旧？H2：governed 低于 append 的污染率。
- **RQ3（持久性）**：耐久层是否提高跨会话/长时保留？H3：durable 高于 context，但资源足迹可能更大。

主要指标预先指定为**答案准确率**；次要指标为陈旧回答率、污染率、horizon 保留、更新收敛代理、存储足迹、检索工作与 provenance coverage。

## 3. 概念模型、因素、控制与协议

采用 2（implicit key-only / explicit key+scope+metadata）×3（fixed / append / governed）×2（bounded context / durable）设计。每个变体在完全相同的 32 个种子工作负载上运行。`fixed` 仅采纳首次观察，`append` 读取最后写入，`governed` 仅接收可信且验证过的观察、并 supersede 先前有效版本。弱组合被保留作为机制对照，而不是生产建议。

配置：`seeds={len(config.seeds)}`（{config.seeds[0]}–{config.seeds[-1]}）、sequence length={config.sequence_length}、facts={config.facts}、scopes={config.scopes}、sessions={config.sessions}、capacity={config.memory_capacity}、update frequency={f(config.update_frequency)}、contradiction rate={f(config.contradiction_rate)}、untrusted-noise rate={f(config.untrusted_noise_rate)}、scope ambiguity={f(config.scope_ambiguity)}、query interval={config.query_every}。每个 workload block 包含权威更新、延迟矛盾、普通噪声、scope 竞争、跨 session 查询与不同 horizon 探针；生成器保存每个查询的真值。

## 4. 参数表、实现与统计分析

| 参数 | 值 | 控制目的 |
|---|---:|---|
| 共同随机种子 | {len(config.seeds)} | 变体间配对、降低 Monte-Carlo 噪声 |
| 序列 / facts / scopes | {config.sequence_length} / {config.facts} / {config.scopes} | 干扰与表示歧义 |
| sessions / capacity | {config.sessions} / {config.memory_capacity} | 持久性与窗口压力 |
| update / contradiction / noise | {f(config.update_frequency)} / {f(config.contradiction_rate)} / {f(config.untrusted_noise_rate)} | 在线更新与污染控制 |
| bootstrap draws | 2,000 | 非参数区间估计 |

实现上，`simulation.py` 按 seed 生成带真值的 observation/query blocks；每个变体仅改变写入、表示、清空和读取规则。`statistics.py` 在相同 seed 上重放工作负载并对差异重采样；`charts.py` 将结果写为自包含 SVG。

## 5. 指标与操作化定义

令 $Q$ 为查询集合，$a_q$ 为系统答案，$y_q$ 为生成器真值：Accuracy = $|Q|^{{-1}}Σ 1[a_q=y_q]$；Stale = $|Q|^{{-1}}Σ 1[a_q∈V,a_q≠y_q]$；Contamination = $|Q|^{{-1}}Σ 1[a_q$ 为不可信噪声$]$。Retention 在 horizon bins 上重复 Accuracy；footprint 为保留记录数；retrieval work 为每次扫描记录数或索引读取次数的总和；provenance coverage 为带显式元数据的已接受记录比例。检索工作是确定性代理，非真实 latency。

报告给出跨种子均值±样本标准差。主比较使用共同种子配对差异和 2,000 次确定性非参数 bootstrap 百分位 95% CI。

**主比较（governed durable − append durable）：** Δ accuracy = **{f(comparison['mean_difference'])}**，95% bootstrap CI [{f(comparison['ci_low'])}, {f(comparison['ci_high'])}]，n={int(comparison['n'])} paired seeds。

## 6. 主结果与完整因子结果

| 机制 | 准确率 | 陈旧率 | 污染率 | 检索工作 |
|---|---:|---:|---:|---:|
{compact}

图 6 给出剩余八个格子，构成完整 2×3×2 结果矩阵；所有格子的数值均直接由同一运行生成。基线（explicit/append/durable）保留长期信息但暴露污染与线性扫描成本；受治理耐久层在本协议下同时位于准确率和检索效率前沿。

**表 2。完整因子结果（均值±样本标准差）。**

| 机制 | 准确率 | 陈旧率 | 污染率 | 存储 | 检索工作 |
|---|---:|---:|---:|---:|---:|
{full}

## 7. 交互与效应量分析

表示×持久性出现明显交互：durable 仅在 explicit 表示下充分发挥作用（否则 scope 折叠导致错误合并）。更新×持久性亦非可加：append durable 提升相对 context 的召回，却因延迟矛盾而提高污染；governed durable 同时利用耐久性与验证。下图以共同 seed 的效应量而不是独立样本比较为准。

![配对效应森林图](paired_effects_forest.svg)

*图 7。受治理耐久机制相对主要对照的配对准确率差异与 95% Bootstrap CI。*

## 8. 消融分析

消融图显示：删除 scope 会损害表示区分；删除验证会暴露噪声污染；删除 supersession 在此生成过程中主要提高审计/读取成本，因为仍会拒绝未验证观察。该结构使消融结论保持机制级、局部解释。

| 消融 | 准确率 | 污染率 | 解释 |
|---|---:|---:|---|
| no scope | {cell(ablated['implicit/governed/durable'], 'accuracy')} | {cell(ablated['implicit/governed/durable'], 'contamination_rate')} | 表示碰撞 |
| no verification | {cell(ablated['explicit/governed_no_verification/durable'], 'accuracy')} | {cell(ablated['explicit/governed_no_verification/durable'], 'contamination_rate')} | 不可信写入被提升 |
| no supersession | {cell(ablated['explicit/governed_no_supersession/durable'], 'accuracy')} | {cell(ablated['explicit/governed_no_supersession/durable'], 'contamination_rate')} | 正确性稳定但读取/审计冗余 |

## 9. 稳健性、敏感性与效率

![压力敏感性](sensitivity_panel.svg)

*图 8。预定义低/中/高压力 block；同时改变噪声、矛盾率与容量，模拟联合压力而非单因素因果分解。*

| 压力条件 | Governed durable accuracy | Append durable accuracy | 设置 |
|---|---:|---:|---|
""" + "\n".join(f"| {n} | {f(g)} | {f(a)} | {d} |" for n,g,a,d in sensitivity) + f"""

效率上，主结果中 governed durable 的检索工作为 {key['retrieval_work'][0]:.0f}，append durable 为 {baseline['retrieval_work'][0]:.0f}；这是索引式有效状态与追加扫描的结构性差异。存储足迹仍随可接受观察累积，说明本项目没有模拟压缩、TTL 或真实索引维护成本。

## 10. 负面发现与失败案例

fixed durable 不受噪声污染，却无法吸收真更新；implicit governed 即使拒绝噪声，仍因 scope 折叠而表现不佳；governed context 在容量/会话边界处丢失已验证知识。保留曲线并非严格单调：工作负载中的更新年龄和查询采样会造成分桶组成差异，这也是将其视为机制诊断而非自然规律的原因。

## 11. 威胁与外部效度

内部效度受限于合成真值、阈值和固定规则；bootstrap 仅量化种子变化而非现实世界不确定性。构念效度受限于使用记录扫描作为成本代理。外部效度尤其有限：本项目不模拟 LLM 的语言理解、提示、向量检索、模型更新、真实工具调用或真实 token/延迟成本。因此它不能证明真实 LLM 架构性能，也不能验证论文的全部因果主张。

## 12. 走向真实 LLM 基准与可复现性附录

真实实验可替换为长上下文问答、时间变化知识和多轮任务数据集；目标模型可覆盖不同上下文窗口与闭源/开源模型。应固定 prompt、检索器、token 预算、工具版本、延迟/费用采集及人工/自动事实性标注，并以任务级配对设计、置信区间和预注册失效准则评估。本项目未运行任何此类模型或数据集。

仅需 Python 3.10+ 标准库。运行 `PYTHONPATH=src python3 -m unittest discover -s tests -v` 后，再执行 `PYTHONPATH=src python3 -m memory_benchmark.runner --report outputs/report.md`。所有参数在 `ExperimentConfig` 中；SVG、报告和统计结果均由固定种子重建。
"""


def main() -> None:
    p=argparse.ArgumentParser(); p.add_argument("--report", default="outputs/report.md"); p.add_argument("--seeds", type=int, default=32)
    args=p.parse_args(); config=ExperimentConfig(seeds=ExperimentConfig().seeds[:args.seeds]); path=Path(args.report)
    matrix, ablated=aggregate(config), ablations(config)
    write_charts(path.parent, matrix, ablated)
    comparison=paired_comparison(config, Variant("explicit", "governed", "durable"), Variant("explicit", "append", "durable"))
    comparator=[("Explicit append durable", Variant("explicit", "append", "durable")), ("Explicit governed context", Variant("explicit", "governed", "context")), ("Implicit governed durable", Variant("implicit", "governed", "durable"))]
    effects=[(name, paired_comparison(config, Variant("explicit", "governed", "durable"), other)) for name,other in comparator]
    forest_effects(effects, path.parent / "paired_effects_forest.svg")
    sensitivity=[]
    for name, condition in sensitivity_conditions(config).items():
        vals=aggregate(condition, [Variant("explicit", "governed", "durable"), Variant("explicit", "append", "durable")])
        description="noise 10%, contradiction 10%, cap 30" if name=="Low pressure" else "noise 30%, contradiction 35%, cap 18" if name=="Medium pressure" else "noise 50%, contradiction 55%, cap 8"
        sensitivity.append((name, vals["explicit/governed/durable"]["accuracy"][0], vals["explicit/append/durable"]["accuracy"][0], description))
    sensitivity_panel([(n,g,a) for n,g,a,_ in sensitivity], path.parent / "sensitivity_panel.svg")
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(report(config, matrix, ablated, comparison, effects, sensitivity), encoding="utf-8")
    print(path.read_text(encoding="utf-8"))

if __name__ == "__main__": main()
