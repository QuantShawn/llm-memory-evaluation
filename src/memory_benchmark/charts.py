"""Dependency-free SVG figures for the factorial experiment report."""
from __future__ import annotations

from html import escape
from math import log10
from pathlib import Path


W, H = 1200, 640
# Okabe-Ito-inspired, colorblind-safe palette.
COLORS = ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#56B4E9", "#E69F00")


def _svg(body: str, title: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(title)}">
<style>text{{font-family:Arial,Helvetica,sans-serif;fill:#1f2937}} .t{{font-size:25px;font-weight:bold}} .s{{font-size:15px}} .a{{font-size:13px;fill:#475569}} .grid{{stroke:#e5e7eb;stroke-width:1}} .axis{{stroke:#6b7280;stroke-width:1.2}}</style>
<rect width="100%" height="100%" fill="white"/><text class="t" x="55" y="35">{escape(title)}</text>{body}</svg>'''


def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def quality_bars(data: dict[str, dict[str, tuple[float, float]]], path: Path) -> None:
    keys = ["explicit/governed/durable", "explicit/append/durable", "explicit/governed/context", "implicit/governed/durable"]
    metrics = [("accuracy", "Accuracy", COLORS[0]), ("stale_rate", "Stale", COLORS[1]), ("contamination_rate", "Contam.", COLORS[2])]
    left, top, bottom, width = 80, 75, 390, 760
    body = '<line class="axis" x1="80" y1="390" x2="840" y2="390"/>'
    for i in range(6):
        y = bottom - i * (bottom - top) / 5
        body += f'<line class="grid" x1="80" y1="{y:.0f}" x2="840" y2="{y:.0f}"/><text class="a" x="43" y="{y+4:.0f}">{i*20}%</text>'
    for i, key in enumerate(keys):
        x = left + 55 + i * 180
        for j, (metric, _, color) in enumerate(metrics):
            value = data[key][metric][0]
            height = (bottom - top) * value
            spread = data[key][metric][1] * 1.96 / (32 ** .5)
            cy = bottom-height; whisk = spread*(bottom-top)
            body += f'<rect x="{x+j*30}" y="{cy:.1f}" width="24" height="{height:.1f}" fill="{color}"/><line x1="{x+j*30+12}" y1="{cy-whisk:.1f}" x2="{x+j*30+12}" y2="{cy+whisk:.1f}" stroke="#374151"/><path d="M{x+j*30+7},{cy-whisk:.1f}h10M{x+j*30+7},{cy+whisk:.1f}h10" stroke="#374151"/><text class="a" x="{x+j*30}" y="{cy-8:.1f}">{value:.0%}</text>'
        body += f'<text class="a" text-anchor="middle" x="{x+30}" y="415">{["E/G/D","E/A/D","E/G/C","I/G/D"][i]}</text>'
    for i, (_, label, color) in enumerate(metrics):
        body += f'<rect x="{550+i*95}" y="50" width="12" height="12" fill="{color}"/><text class="s" x="568" y="61">{label}</text>'
    _write(path, _svg(body, "Quality by key strategy"))


def workflow(path: Path) -> None:
    nodes = [(70, 230, "Seeded workload", "truth + noise + updates"), (325, 230, "Factorial memory", "2 × 3 × 2 mechanisms"), (580, 230, "Common-seed evaluation", "queries + resource proxies"), (835, 230, "Inference", "means, CI, paired effects")]
    body = '<text class="s" x="70" y="100">Predeclared protocol: all variants receive identical seed-specific workloads.</text>'
    for i, (x, y, title, sub) in enumerate(nodes):
        body += f'<rect x="{x}" y="{y}" width="190" height="105" rx="5" fill="#f8fafc" stroke="#94a3b8"/><text class="s" text-anchor="middle" x="{x+95}" y="{y+43}">{title}</text><text class="a" text-anchor="middle" x="{x+95}" y="{y+68}">{sub}</text>'
        if i < len(nodes)-1: body += f'<path d="M{x+190},{y+52}h55" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>'
    body = '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8Z" fill="#475569"/></marker></defs>' + body
    _write(path, _svg(body, "Experimental workflow"))


def tradeoff_scatter(data: dict[str, dict[str, tuple[float, float]]], path: Path) -> None:
    left, right, top, bottom = 85, 845, 70, 400
    maxx = max(log10(s["retrieval_work"][0] + 1) for s in data.values())
    body = f'<line class="axis" x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}"/><line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{bottom}"/>'
    for i in range(6):
        y = bottom - i * (bottom - top) / 5
        body += f'<line class="grid" x1="{left}" y1="{y:.0f}" x2="{right}" y2="{y:.0f}"/><text class="a" x="42" y="{y+4:.0f}">{i*20}%</text>'
    body += '<text class="s" x="390" y="450">Retrieval work (log scale)</text><text class="s" x="18" y="230" transform="rotate(-90 18 230)">Accuracy</text>'
    for i, (name, s) in enumerate(data.items()):
        x = left + log10(s["retrieval_work"][0] + 1) / maxx * (right-left)
        y = bottom - s["accuracy"][0] * (bottom-top)
        label = name.replace("explicit", "E").replace("implicit", "I").replace("governed", "G").replace("append", "A").replace("fixed", "F").replace("context", "C").replace("durable", "D")
        body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{COLORS[i%len(COLORS)]}"/><text class="a" x="{x+8:.1f}" y="{y-7:.1f}">{label}</text>'
    _write(path, _svg(body, "Accuracy vs retrieval work"))


def retention_lines(data: dict[str, dict[str, tuple[float, float]]], path: Path) -> None:
    keys = ["explicit/governed/durable", "explicit/governed/context", "explicit/append/durable"]
    metrics = ["retention_0_5", "retention_6_20", "retention_21_plus"]
    labels = ["0-5", "6-20", "21+"]
    left, right, top, bottom = 90, 820, 75, 390
    body = f'<line class="axis" x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}"/><line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{bottom}"/>'
    for i in range(6):
        y = bottom - i*(bottom-top)/5
        body += f'<line class="grid" x1="{left}" y1="{y:.0f}" x2="{right}" y2="{y:.0f}"/><text class="a" x="48" y="{y+4:.0f}">{i*20}%</text>'
    xs = [180, 455, 730]
    for x, label in zip(xs, labels): body += f'<text class="s" text-anchor="middle" x="{x}" y="420">{label}</text>'
    for i, key in enumerate(keys):
        points = [(xs[j], bottom-data[key][metric][0]*(bottom-top)) for j, metric in enumerate(metrics)]
        body += f'<polyline fill="none" stroke="{COLORS[i]}" stroke-width="3" points="' + ' '.join(f'{x:.1f},{y:.1f}' for x,y in points) + '"/>'
        for x,y in points: body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{COLORS[i]}"/>'
        body += f'<text class="s" x="{565+i*0}" y="{55+i*16}" fill="{COLORS[i]}">{["E/G/D", "E/G/C", "E/A/D"][i]}</text>'
    _write(path, _svg(body, "Retention by query horizon"))


def ablation_bars(data: dict[str, dict[str, tuple[float, float]]], path: Path) -> None:
    names = [("Full", "explicit/governed/durable"), ("No scope", "implicit/governed/durable"), ("No verify", "explicit/governed_no_verification/durable"), ("No supersede", "explicit/governed_no_supersession/durable")]
    left, top, bottom = 95, 75, 390
    body = '<line class="axis" x1="95" y1="390" x2="840" y2="390"/>'
    for i in range(6):
        y=bottom-i*(bottom-top)/5; body += f'<line class="grid" x1="95" y1="{y:.0f}" x2="840" y2="{y:.0f}"/><text class="a" x="55" y="{y+4:.0f}">{i*20}%</text>'
    for i, (label, key) in enumerate(names):
        x=150+i*175
        for j,(metric,color) in enumerate((("accuracy",COLORS[0]),("contamination_rate",COLORS[2]))):
            v=data[key][metric][0]; h=v*(bottom-top)
            body += f'<rect x="{x+j*32}" y="{bottom-h:.1f}" width="26" height="{h:.1f}" fill="{color}"/>'
        body += f'<text class="a" text-anchor="middle" x="{x+28}" y="415">{label}</text>'
    body += f'<rect x="600" y="50" width="12" height="12" fill="{COLORS[0]}"/><text class="s" x="618" y="61">Accuracy</text><rect x="710" y="50" width="12" height="12" fill="{COLORS[2]}"/><text class="s" x="728" y="61">Contam.</text>'
    _write(path, _svg(body, "Governance ablations"))


def factorial_heatmap(data: dict[str, dict[str, tuple[float, float]]], path: Path) -> None:
    body = ''
    updates = ["fixed", "append", "governed"]
    for panel, persistence in enumerate(("context", "durable")):
        ox = 85 + panel*410
        body += f'<text class="s" x="{ox}" y="70">{persistence}</text>'
        for c, update in enumerate(updates): body += f'<text class="a" text-anchor="middle" x="{ox+110+c*90}" y="95">{update}</text>'
        for r, rep in enumerate(("implicit", "explicit")):
            body += f'<text class="a" x="{ox}" y="{145+r*135}">{rep}</text>'
            for c, update in enumerate(updates):
                v=data[f"{rep}/{update}/{persistence}"]["accuracy"][0]
                shade=int(245-v*150); fill=f"rgb({shade},{245-int(v*45)},{255-int(v*70)})"
                x,y=ox+65+c*90,110+r*135
                body += f'<rect x="{x}" y="{y}" width="82" height="105" rx="4" fill="{fill}" stroke="#cbd5e1"/><text class="s" text-anchor="middle" x="{x+41}" y="{y+55}">{v:.0%}</text>'
    _write(path, _svg(body, "Factorial grid: accuracy heatmap"))


def forest_effects(effects: list[tuple[str, dict[str, float]]], path: Path) -> None:
    left, right, top, bottom = 300, 1020, 90, 500
    lo=min(0, *(e[1]["ci_low"] for e in effects)); hi=max(.05, *(e[1]["ci_high"] for e in effects)); span=hi-lo
    x=lambda v:left+(v-lo)/span*(right-left)
    body=f'<line class="axis" x1="{x(0):.1f}" y1="{top}" x2="{x(0):.1f}" y2="{bottom}"/>'
    for i,(label,e) in enumerate(effects):
        y=150+i*105
        body += f'<text class="s" x="55" y="{y+5}">{label}</text><line x1="{x(e["ci_low"]):.1f}" y1="{y}" x2="{x(e["ci_high"]):.1f}" y2="{y}" stroke="{COLORS[0]}" stroke-width="4"/><circle cx="{x(e["mean_difference"]):.1f}" cy="{y}" r="7" fill="{COLORS[1]}"/><text class="a" x="{right+12}" y="{y+4}">{e["mean_difference"]:.1%} [{e["ci_low"]:.1%}, {e["ci_high"]:.1%}]</text>'
    for frac in (-.1,0,.1,.2,.3):
        if lo<=frac<=hi: body+=f'<text class="a" text-anchor="middle" x="{x(frac):.1f}" y="{bottom+25}">{frac:.0%}</text>'
    _write(path, _svg(body, "Paired accuracy effects (governed durable minus comparator)"))


def sensitivity_panel(rows: list[tuple[str, float, float]], path: Path) -> None:
    left,right,top,bottom=120,1050,85,440
    body=f'<line class="axis" x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}"/><line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{bottom}"/>'
    for i in range(6):
        y=bottom-i*(bottom-top)/5; body+=f'<line class="grid" x1="{left}" y1="{y:.0f}" x2="{right}" y2="{y:.0f}"/><text class="a" x="75" y="{y+4:.0f}">{i*20}%</text>'
    xs=[240,585,930]
    for i,(label,g,a) in enumerate(rows):
        for value,color,dx in ((g,COLORS[0],-14),(a,COLORS[1],14)):
            y=bottom-value*(bottom-top); body+=f'<circle cx="{xs[i]+dx}" cy="{y:.1f}" r="8" fill="{color}"/><text class="a" text-anchor="middle" x="{xs[i]+dx}" y="{y-12:.1f}">{value:.0%}</text>'
        body+=f'<text class="s" text-anchor="middle" x="{xs[i]}" y="{bottom+35}">{label}</text>'
    body+=f'<rect x="760" y="52" width="12" height="12" fill="{COLORS[0]}"/><text class="s" x="778" y="63">Governed durable</text><rect x="930" y="52" width="12" height="12" fill="{COLORS[1]}"/><text class="s" x="948" y="63">Append durable</text>'
    _write(path, _svg(body, "Sensitivity to workload pressure"))


def write_charts(output_dir: Path, matrix: dict[str, dict[str, tuple[float, float]]], ablated: dict[str, dict[str, tuple[float, float]]]) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    workflow(output_dir / "experimental_workflow.svg")
    specs = [("quality_bars.svg", quality_bars, matrix), ("accuracy_retrieval_tradeoff.svg", tradeoff_scatter, matrix),
             ("retention_by_horizon.svg", retention_lines, matrix), ("governance_ablations.svg", ablation_bars, ablated),
             ("factorial_heatmap.svg", factorial_heatmap, matrix)]
    paths=[]
    for name, function, data in specs:
        target=output_dir/name; function(data, target); paths.append(target)
    return [output_dir / "experimental_workflow.svg", *paths]
