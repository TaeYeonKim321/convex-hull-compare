"""results/results.csv 로 그래프(figures/*.png)와 요약표(results/summary.md)를 만든다.

사용법: python plot_results.py [results/results.csv]
필요: matplotlib (그래프용. 알고리즘 코드는 표준 라이브러리만 씀)
"""
import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402

ALGOS = ["gift_wrapping", "monotone_chain", "quickhull"]
LABEL = {"gift_wrapping": "Gift Wrapping", "monotone_chain": "Monotone Chain", "quickhull": "QuickHull"}
COLOR = {"gift_wrapping": "#1f77b4", "monotone_chain": "#ff7f0e", "quickhull": "#2ca02c"}
MARK = {"gift_wrapping": "o", "monotone_chain": "s", "quickhull": "^"}
DISTS = ["A", "B-1", "B-2", "C-1", "C-2"]
METRICS = ("time_s", "ccw", "cmp", "depth", "peak_bytes", "h")
FIG = Path("figures")


def load(path):
    agg = defaultdict(lambda: defaultdict(list))  # (dist, algo, n) -> metric -> values
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            key = (r["dist"], r["algo"], int(r["n"]))
            for m in METRICS:
                if r[m] != "":
                    agg[key][m].append(float(r[m]))
    return agg


def series(agg, dist, algo, metric):
    ns = sorted(n for (d, a, n) in agg if d == dist and a == algo and agg[(d, a, n)][metric])
    return (ns, [statistics.mean(agg[(dist, algo, n)][metric]) for n in ns],
            [statistics.pstdev(agg[(dist, algo, n)][metric]) for n in ns])


def gw_c1_trend(agg):
    """C-1 Gift Wrapping 시간을 time = a * N^2 로 맞춰 N = 100,000 을 추정 (중간 발표 8쪽 계획)."""
    ns, ts, _ = series(agg, "C-1", "gift_wrapping", "time_s")
    if not ns:
        return None
    a = statistics.mean(t / (n * n) for n, t in zip(ns, ts))
    return a


def grid_plot(agg, metric, ylabel, fname, transform=None, logy=True, trend=False):
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    axes = axes.ravel()
    for ax, dist in zip(axes, DISTS):
        for algo in ALGOS:
            ns, ys, sds = series(agg, dist, algo, metric)
            if not ns:
                continue
            if transform:
                ys = [transform(y, n) for y, n in zip(ys, ns)]
                sds = [transform(s, n) for s, n in zip(sds, ns)]
            ax.errorbar(ns, ys, yerr=sds, marker=MARK[algo], color=COLOR[algo], label=LABEL[algo],
                        capsize=2, ms=4)
        if trend and dist == "C-1":
            a = gw_c1_trend(agg)
            if a:
                xs = [1_000, 10_000, 100_000]
                ax.plot(xs, [a * x * x for x in xs], ":", color=COLOR["gift_wrapping"],
                        label="GW trend a*N^2")
                ax.annotate(f"est. {a * 1e10:,.0f} s", (100_000, a * 1e10), fontsize=8,
                            ha="right", va="bottom")
        ax.set_title(dist)
        ax.set_xscale("log")
        if logy:
            ax.set_yscale("log")
        ax.set_xlabel("N")
        if dist == "C-2":
            ax.set_xticks([20, 50, 100, 200], ["20", "50", "100", "200"])
            ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.grid(True, which="both", alpha=0.3)
    axes[0].set_ylabel(ylabel)
    axes[3].set_ylabel(ylabel)
    handles, labels = [], []
    for ax in axes[:5]:
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in labels:
                handles.append(h)
                labels.append(l)
    axes[5].axis("off")
    axes[5].legend(handles, labels, loc="center", fontsize=11)
    fig.tight_layout()
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / fname, dpi=150)
    plt.close(fig)


def bar_100k(agg):
    """N = 100,000 (C-2 는 200)에서 분포별 시간 막대."""
    fig, ax = plt.subplots(figsize=(9, 3.8))
    width = 0.27
    a = gw_c1_trend(agg)
    for i, algo in enumerate(ALGOS):
        xs, ys = [], []
        for j, dist in enumerate(DISTS):
            n = 200 if dist == "C-2" else 100_000
            v = agg.get((dist, algo, n), {}).get("time_s")
            if v:
                y = statistics.mean(v)
            elif dist == "C-1" and algo == "gift_wrapping" and a:
                # 측정값이 아니라 a*N^2 추정값: 빗금 친 빈 막대로 구분한다
                y = a * n * n
                x = j + (i - 1) * width
                ax.bar([x], [y], width, facecolor="white", edgecolor=COLOR[algo], hatch="///",
                       label=f"{LABEL[algo]} (estimate, a*N^2)")
                ax.text(x, y, f"est. ~{y:,.0f} s", ha="center", va="bottom", fontsize=7)
                continue
            else:
                continue
            xs.append(j + (i - 1) * width)
            ys.append(y)
        ax.bar(xs, ys, width, label=LABEL[algo], color=COLOR[algo])
    ax.set_xticks(range(len(DISTS)), [d if d != "C-2" else "C-2 (N=200)" for d in DISTS])
    ax.set_yscale("log")
    ax.set_ylabel("time (s), N = 100,000")
    ax.set_ylim(top=ax.get_ylim()[1] * 3)
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "time_100k_bar.png", dpi=150)
    plt.close(fig)


def summary_table(agg, out):
    lines = ["| 분포 | N | h | 알고리즘 | 시간 ms (평균±표준편차) | CCW | CCW/N | 정렬 비교 | QH 깊이 | 메모리 KB |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    a = gw_c1_trend(agg)
    for dist in DISTS:
        for n in sorted({n for (d, _, n) in agg if d == dist}):
            for algo in ALGOS:
                v = agg.get((dist, algo, n))
                if not v:
                    est = f"추정 약 {a * n * n:,.0f} s (aN²)" if (dist == "C-1" and a) else "측정 안 함"
                    lines.append(f"| {dist} | {n:,} | | {LABEL[algo]} | {est} | | | | | |")
                    continue
                t = [x * 1000 for x in v["time_s"]]
                ccw = statistics.mean(v["ccw"])
                mem = f"{statistics.mean(v['peak_bytes']) / 1024:,.0f}" if v["peak_bytes"] else ""
                lines.append(
                    f"| {dist} | {n:,} | {statistics.mean(v['h']):,.1f} | {LABEL[algo]} | "
                    f"{statistics.mean(t):,.2f} ± {statistics.pstdev(t):,.2f} | {ccw:,.0f} | {ccw / n:,.2f} | "
                    f"{statistics.mean(v['cmp']):,.0f} | {statistics.mean(v['depth']):,.1f} | {mem} |")
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "results/results.csv"
    plt.rcParams["axes.unicode_minus"] = False
    agg = load(path)
    grid_plot(agg, "time_s", "time (s)", "time.png", trend=True)
    grid_plot(agg, "ccw", "CCW calls", "ccw.png")
    grid_plot(agg, "ccw", "CCW / N", "ccw_per_n.png", transform=lambda y, n: y / n)
    grid_plot(agg, "peak_bytes", "peak memory (bytes)", "memory.png")
    grid_plot(agg, "h", "hull size H", "hull_size.png")
    grid_plot(agg, "time_s", "time / (N log2 N)  [ns]", "time_per_nlogn.png",
              transform=lambda y, n: y / (n * math.log2(n)) * 1e9, logy=False)
    bar_100k(agg)
    # QuickHull 재귀 깊이
    fig, ax = plt.subplots(figsize=(6, 3.6))
    for dist in DISTS:
        ns, ds, _ = series(agg, dist, "quickhull", "depth")
        if ns:
            ax.plot(ns, ds, "o-", label=dist)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("N")
    ax.set_ylabel("max recursion depth")
    ax.set_title("QuickHull recursion depth")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "qh_depth.png", dpi=150)
    plt.close(fig)
    summary_table(agg, "results/summary.md")
    print("figures/*.png, results/summary.md 저장")


if __name__ == "__main__":
    main()
