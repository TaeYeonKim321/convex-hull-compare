"""보충 분석 (채점 피드백 반영, 2026-12-10) → results/extra_summary.md

1) 시드별 짝지은 시간 비교: 같은 입력(같은 시드)에서 잰 두 방식의 시간 비율을 시드마다 구해
   기하평균, 최소~최대, "분자 쪽이 더 빠른 시드 수"를 보인다. 분포마다 다른 입력끼리의 잡음이 빠진다.
   본 실험(results.csv)과 보충 실험(extra_time.csv, N = 100,000 5회 반복 최솟값) 둘 다.
2) 알고리즘 본체 메모리 (extra_memory.csv): 입력 복사를 뺀 tracemalloc 최대값 평균.
3) C-1 의 H < N 예측: 이웃 두 간격의 합 g 가 sqrt(8c/R) 보다 좁으면 가운데 점이 튀어나온 높이
   R g²/8 이 반올림 오차 c(≈0.5)보다 작아져 껍질에서 빠질 수 있다. θ 가 균등 난수라 간격은
   평균 2π/N 의 지수분포를 따르고, 두 간격의 합은 Gamma(2) 이므로
   P(빠질 수 있음) = 1 - e^{-x}(1 + x),  x = sqrt(8c/R) / (2π/N).
사용법: python analyze_extra.py
"""
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

LABEL = {"gift_wrapping": "Gift Wrapping", "monotone_chain": "Monotone Chain", "quickhull": "QuickHull"}
DISTS = ["A", "B-1", "B-2", "C-1", "C-2"]


def load_times(path, col):
    t = defaultdict(dict)  # (dist, n, seed) -> algo -> s
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            t[(r["dist"], int(r["n"]), int(r["seed"]))][r["algo"]] = float(r[col])
    return t


def paired_rows(t, num, den):
    by = defaultdict(list)
    for (d, n, s), v in t.items():
        if num in v and den in v:
            by[(d, n)].append(v[num] / v[den])
    rows = []
    for d in DISTS:
        for n in sorted(k[1] for k in by if k[0] == d):
            rs = by[(d, n)]
            g = math.exp(statistics.mean(math.log(x) for x in rs))
            rows.append(f"| {d} | {n:,} | {g:.2f} | {min(rs):.2f} ~ {max(rs):.2f} | {sum(x < 1 for x in rs)} / {len(rs)} |")
    return rows


def paired_table(t, num, den, title):
    head = [f"### {title}", "",
            f"| 분포 | N | {LABEL[num]} / {LABEL[den]} (기하평균) | 시드별 최소 ~ 최대 | {LABEL[num]} 가 더 빠른 시드 |",
            "|---|---|---|---|---|"]
    return head + paired_rows(t, num, den) + [""]


def memory_table(path):
    m = defaultdict(list)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            m[(r["dist"], int(r["n"]), r["algo"])].append(int(r["core_peak_bytes"]))
    lines = ["| 분포 | N | Gift Wrapping KB | Monotone Chain KB | QuickHull KB |", "|---|---|---|---|---|"]
    for d in DISTS:
        for n in sorted({k[1] for k in m if k[0] == d}):
            cells = []
            for a in LABEL:
                v = m.get((d, n, a))
                cells.append(f"{statistics.mean(v) / 1024:,.1f}" if v else "")
            lines.append(f"| {d} | {n:,} | " + " | ".join(cells) + " |")
    return lines


def c1_prediction(results_csv, R=10**9, c=0.5):
    h = defaultdict(list)
    with open(results_csv, newline="") as f:
        for r in csv.DictReader(f):
            if r["dist"] == "C-1" and r["algo"] == "monotone_chain":
                h[int(r["n"])].append(int(r["h"]))
    lines = ["| N | x = √(8c/R) / (2π/N) | 예측: 빠질 수 있는 점 비율 | 실제 빠진 비율 (1 − H/N) |", "|---|---|---|---|"]
    for n in sorted(h):
        x = math.sqrt(8 * c / R) / (2 * math.pi / n)
        p = 1 - math.exp(-x) * (1 + x)
        lost = 1 - statistics.mean(h[n]) / n
        lines.append(f"| {n:,} | {x:.3f} | {p * 100:.3f}% | {lost * 100:.3f}% |")
    return lines


def main():
    out = ["# 보충 분석 (2026-12-10)", ""]
    main_t = load_times("results/results.csv", "time_s")
    out += ["## 1. 시드별 짝지은 시간 비교 (본 실험 results.csv)", "",
            "N ≤ 10,000 은 3회 중 최솟값, N = 100,000 은 1회 측정. 비율 < 1 이면 분자 쪽이 빠르다.", ""]
    out += paired_table(main_t, "quickhull", "monotone_chain", "QuickHull / Monotone Chain")
    out += paired_table(main_t, "gift_wrapping", "monotone_chain", "Gift Wrapping / Monotone Chain")
    if Path("results/extra_time.csv").exists():
        ex = load_times("results/extra_time.csv", "time_s_min")
        env = Path("results/env_extra.txt").read_text(encoding="utf-8").strip()
        out += ["## 2. N = 100,000 반복 측정 (extra_time.csv, 5회 중 최솟값)", "",
                f"환경: {env}. 본 실험과 다른 시점·머신이라 절대 시간은 직접 비교하지 않고 비율만 본다.", ""]
        out += paired_table(ex, "quickhull", "monotone_chain", "QuickHull / Monotone Chain")
        out += paired_table(ex, "gift_wrapping", "monotone_chain", "Gift Wrapping / Monotone Chain")
    if Path("results/extra_memory.csv").exists():
        out += ["## 3. 알고리즘 본체 메모리 (입력 복사 제외, 시드 0~2 평균)", ""] + memory_table("results/extra_memory.csv") + [""]
    out += ["## 4. C-1 에서 H < N 인 이유: 간격 분포로 본 예측", "",
            "R = 10⁹, 반올림 오차 c = 0.5 로 계산한 근사다. 조건을 만족해도 반올림 방향에 따라 남는 점이 있어, x 가 1 에 가까운 N = 100,000 에서는 예측이 실제보다 크다.", ""]
    out += c1_prediction("results/results.csv") + [""]
    Path("results/extra_summary.md").write_text("\n".join(out), encoding="utf-8")
    print("저장: results/extra_summary.md")


if __name__ == "__main__":
    main()
