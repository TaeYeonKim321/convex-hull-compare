"""정답 검증 (중간 발표 8쪽).

- 세 알고리즘 결과를 min(x, y) 를 시작점으로 하는 CCW 리스트로 통일해 서로 비교
- A·B (정수 좌표 ≤ 10^6, 외적이 float64 로 정확): scipy.spatial.ConvexHull 결과와 assert
- C-1 (외적 ~10^18 이라 float64 부정확)·C-2 (Fraction): scipy 대신 세 알고리즘끼리 교차 비교,
  C-2 는 len(set(pts)) == N, len(hull) == N 도 assert
- 그 밖에 일직선·중복이 많은 작은 정수 격자, 한 직선 위 점, 카운터 유무에 따른 결과 동일성

실행: python -m tests.test_hull
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scipy.spatial import ConvexHull  # noqa: E402

from hull import ALGORITHMS, Counter  # noqa: E402
from hull.generators import DISTRIBUTIONS  # noqa: E402


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def canon(h):
    """시작점을 가장 왼쪽 점으로 맞춘 순서 있는 튜플."""
    if not h:
        return ()
    i = h.index(min(h))
    return tuple(h[i:] + h[:i])


def is_convex_hull(hull, pts):
    n = len(hull)
    if n < 3:
        return True
    for i in range(n):
        a, b = hull[i], hull[(i + 1) % n]
        if cross(a, b, hull[(i + 2) % n]) <= 0:  # 꼭짓점마다 엄격히 좌회전
            return False
        for p in pts:
            if cross(a, b, p) < 0:  # 모든 점이 모든 변의 왼쪽(또는 위)
                return False
    return True


def scipy_hull(pts):
    u = sorted(set(pts))
    hv = ConvexHull(u)
    return canon([u[i] for i in hv.vertices])  # scipy 도 반시계 순서


def check(pts, label):
    results = {name: canon(f(pts)) for name, f in ALGORITHMS.items()}
    for name, f in ALGORITHMS.items():  # 계측 버전도 같은 답을 내야 한다
        assert canon(f(pts, Counter())) == results[name], f"{label}: {name} 카운터 버전 불일치"
    ref = results["monotone_chain"]
    for name, r in results.items():
        assert r == ref, f"{label}: {name} 결과가 다름 ({len(r)} vs {len(ref)})"
    assert is_convex_hull(list(ref), pts), f"{label}: 볼록 껍질 조건 위반"
    return len(ref)


def main():
    rng = random.Random(0)
    n_cases = 0
    # 1) 작은 정수 격자: 일직선·중복이 아주 많음
    for t in range(500):
        n = rng.randint(1, 40)
        pts = [(rng.randint(0, 6), rng.randint(0, 6)) for _ in range(n)]
        check(pts, f"grid#{t}")
        n_cases += 1
    # 2) 모두 한 직선 위
    for t in range(50):
        pts = [(k, 2 * k + 1) for k in rng.sample(range(100), rng.randint(3, 20))]
        h = check(pts, f"line#{t}")
        assert h == 2, "일직선이면 양 끝 두 점만 남아야 함"
        n_cases += 1
    # 3) 실험에 쓰는 분포 그대로 (작은 N)
    for dist, gen in DISTRIBUTIONS.items():
        for n in (20, 200, 1000):
            if dist == "C-2" and n > 200:
                continue
            for seed in range(3):
                pts = gen(n, seed)
                h = check(pts, f"{dist} n={n} seed={seed}")
                if dist in ("A", "B-1", "B-2"):
                    assert canon(ALGORITHMS["monotone_chain"](pts)) == scipy_hull(pts), f"{dist}: scipy 불일치"
                if dist == "A":
                    assert h == 4
                if dist == "C-2":
                    assert len(set(pts)) == n and h == n, f"C-2: h={h}, n={n}"
                n_cases += 1
    # 4) A·B 의 큰 입력은 scipy 와만 대조 (볼록성 검사는 O(nh) 라 생략)
    for dist in ("A", "B-1", "B-2"):
        for seed in range(3):
            pts = DISTRIBUTIONS[dist](100_000, seed)
            ref = scipy_hull(pts)
            for name, f in ALGORITHMS.items():
                assert canon(f(pts)) == ref, f"{dist} n=100000 seed={seed}: {name} scipy 불일치"
            n_cases += 1
    print(f"OK: {n_cases}개 입력에서 세 알고리즘 결과 일치 (A·B 는 scipy 와도 일치)")


if __name__ == "__main__":
    main()
