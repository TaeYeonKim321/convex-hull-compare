"""실험 실행 (중간 발표 7·8쪽 설계).

분포 x 크기 x 시드 x 알고리즘마다 아래를 **각각 별도 실행**으로 재서 CSV 로 저장한다.
  1) 시간: 카운터 없는 ccw, 래퍼 없는 sort. time.perf_counter, 측정 중 gc 끔.
           N ≤ 10,000 은 3번 실행 중 최솟값, 그보다 크면 1번.
  2) 횟수: CCW 호출 수, 정렬 비교 수(__lt__ 래퍼), QuickHull 최대 재귀 깊이.
  3) 메모리: tracemalloc 최대값(peak).
세 알고리즘의 결과가 하나라도 다르면 즉시 멈춘다.

C-1 의 Gift Wrapping 은 O(N^2) 이라 N = 10,000 까지만 재고(10,000 은 시드 3개),
N = 100,000 은 추세선으로 추정한다 (plot_results.py).

사용법
  python run_experiments.py            # 전체 (약 15~25분)
  python run_experiments.py --quick    # 빠른 확인 (약 10분, 대부분 C-1 Gift Wrapping N = 10,000)
"""
import argparse
import csv
import gc
import platform
import sys
import time
import tracemalloc
from pathlib import Path

from hull import ALGORITHMS, Counter
from hull.generators import DISTRIBUTIONS

FULL = {"sizes": [1_000, 10_000, 100_000], "sizes_C2": [20, 50, 100, 200], "seeds": list(range(10))}
QUICK = {"sizes": [1_000, 10_000], "sizes_C2": [20, 100], "seeds": [0, 1]}


def gw_plan(dist, n, seed):
    """C-1 Gift Wrapping 측정 범위: N ≤ 1,000 은 전 시드, 10,000 은 시드 0~2, 그 이상은 측정 안 함."""
    if dist != "C-1":
        return True
    if n <= 1_000:
        return True
    if n <= 10_000:
        return seed < 3
    return False


def canon(h):
    i = h.index(min(h))
    return tuple(h[i:] + h[:i])


def time_it(algo, pts, repeat):
    best = float("inf")
    hull = None
    for _ in range(repeat):
        gc.collect()
        gc.disable()
        t0 = time.perf_counter()
        hull = algo(pts)
        t1 = time.perf_counter()
        gc.enable()
        best = min(best, t1 - t0)
    return hull, best


def mem_peak(algo, pts):
    gc.collect()
    tracemalloc.start()
    algo(pts)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    cfg = QUICK if args.quick else FULL
    out = Path("results") / ("results_quick.csv" if args.quick else "results.csv")
    out.parent.mkdir(exist_ok=True)

    env = f"Python {platform.python_version()} / {platform.platform()} / {platform.processor() or platform.machine()}"
    print(env, flush=True)
    (out.parent / ("env_quick.txt" if args.quick else "env.txt")).write_text(env + "\n", encoding="utf-8")

    fields = ["dist", "n", "seed", "algo", "h", "time_s", "ccw", "cmp", "depth", "peak_bytes"]
    t_start = time.time()
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for dist, gen in DISTRIBUTIONS.items():
            sizes = cfg["sizes_C2"] if dist == "C-2" else cfg["sizes"]
            for n in sizes:
                for seed in cfg["seeds"]:
                    pts = gen(n, seed)
                    ref = None
                    for name in ("monotone_chain", "quickhull", "gift_wrapping"):
                        if name == "gift_wrapping" and not gw_plan(dist, n, seed):
                            continue
                        algo = ALGORITHMS[name]
                        slow = name == "gift_wrapping" and dist == "C-1" and n > 1_000
                        repeat = 1 if (n > 10_000 or slow) else 3
                        hull, t = time_it(algo, pts, repeat)
                        c = Counter()
                        algo(pts, c)
                        # tracemalloc 은 실행을 몇 배 느리게 하므로, C-1 Gift Wrapping 의 큰 N 은 시드 0 에서만 잰다
                        peak = "" if (slow and seed > 0) else mem_peak(algo, pts)
                        cur = canon(hull)
                        if ref is None:
                            ref = cur
                        elif cur != ref:
                            sys.exit(f"결과 불일치: {dist} n={n} seed={seed} {name}")
                        w.writerow({"dist": dist, "n": n, "seed": seed, "algo": name, "h": len(cur),
                                    "time_s": f"{t:.6f}", "ccw": c.ccw, "cmp": c.cmp,
                                    "depth": c.depth, "peak_bytes": peak})
                    f.flush()
                print(f"[{time.time() - t_start:7.1f}s] {dist} n={n:,} 완료 (h={len(ref)})", flush=True)
    print(f"저장: {out}")


if __name__ == "__main__":
    main()
