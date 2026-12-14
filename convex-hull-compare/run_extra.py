"""보충 실험 (채점 피드백 반영, 2026-12-10). 본 실험(run_experiments.py)과 따로 돈다.

1) 메모리: 중복 제거(list(set(points)))를 측정 밖으로 빼고, 알고리즘 본체(hull.CORES)의
   tracemalloc 최대값만 잰다. 본 실험의 메모리는 입력 복사가 최대값을 정해 세 방식이 같게 나왔다(5.5절).
   시드 0~2. C-1 Gift Wrapping 은 N = 1,000 전 시드, 10,000 은 시드 0 만.
2) 시간 반복: N = 100,000 에서 같은 입력(시드 0~9)마다 세 방식을 R번(기본 5) 돌려 최솟값을 쓴다.
   한 반복 안에서 알고리즘 순서를 섞어, 순서에 따른 캐시·잡음 편향을 줄인다.
   C-1 Gift Wrapping 은 재지 않는다 (본 실험과 같음).

결과: results/extra_memory.csv, results/extra_time.csv, results/env_extra.txt
사용법: python run_extra.py [--repeat 5]
"""
import argparse
import csv
import gc
import platform
import random
import time
import tracemalloc
from pathlib import Path

from hull import ALGORITHMS, CORES
from hull.generators import DISTRIBUTIONS

MEM_SIZES = {"A": [1_000, 10_000, 100_000], "B-1": [1_000, 10_000, 100_000],
             "B-2": [1_000, 10_000, 100_000], "C-1": [1_000, 10_000, 100_000], "C-2": [20, 50, 100, 200]}
NAMES = ("gift_wrapping", "monotone_chain", "quickhull")


def core_peak(name, pts):
    dedup = list(set(pts))  # 측정 밖에서 만든다
    gc.collect()
    tracemalloc.start()
    CORES[name](dedup)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def memory_part(out):
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dist", "n", "seed", "algo", "core_peak_bytes"])
        w.writeheader()
        for dist, sizes in MEM_SIZES.items():
            for n in sizes:
                for seed in range(3):
                    pts = DISTRIBUTIONS[dist](n, seed)
                    for name in NAMES:
                        if name == "gift_wrapping" and dist == "C-1" and (n > 10_000 or (n == 10_000 and seed > 0)):
                            continue
                        w.writerow({"dist": dist, "n": n, "seed": seed, "algo": name,
                                    "core_peak_bytes": core_peak(name, pts)})
                f.flush()
                print(f"  메모리 {dist} n={n:,} 완료", flush=True)


def time_part(out, repeat):
    rng = random.Random(0)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dist", "n", "seed", "algo", "time_s_min", "time_s_median"])
        w.writeheader()
        for dist in ("A", "B-1", "B-2", "C-1"):
            n = 100_000
            for seed in range(10):
                pts = DISTRIBUTIONS[dist](n, seed)
                names = [a for a in NAMES if not (a == "gift_wrapping" and dist == "C-1")]
                ts = {a: [] for a in names}
                for _ in range(repeat):
                    rng.shuffle(names)
                    for a in names:
                        gc.collect()
                        gc.disable()
                        t0 = time.perf_counter()
                        ALGORITHMS[a](pts)
                        t1 = time.perf_counter()
                        gc.enable()
                        ts[a].append(t1 - t0)
                for a, v in ts.items():
                    v.sort()
                    w.writerow({"dist": dist, "n": n, "seed": seed, "algo": a,
                                "time_s_min": f"{v[0]:.6f}", "time_s_median": f"{v[len(v) // 2]:.6f}"})
                f.flush()
            print(f"  시간 {dist} n={n:,} 완료", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=5)
    args = ap.parse_args()
    res = Path("results")
    res.mkdir(exist_ok=True)
    env = f"Python {platform.python_version()} / {platform.platform()} / {platform.processor() or platform.machine()}"
    print(env, flush=True)
    (res / "env_extra.txt").write_text(env + "\n", encoding="utf-8")
    t = time.time()
    memory_part(res / "extra_memory.csv")
    time_part(res / "extra_time.csv", args.repeat)
    print(f"저장: results/extra_memory.csv, results/extra_time.csv ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
