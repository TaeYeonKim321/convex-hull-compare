"""입력 분포 생성기 (중간 발표 8쪽의 설계 그대로).

모든 좌표는 numpy 로 만든 뒤 .tolist() 로 파이썬 int 로 바꾼다
(numpy int64 는 외적에서 오버플로가 날 수 있고, 원소 접근도 느리다).
같은 (분포, N, 시드)는 항상 같은 점 집합을 만든다. 모든 분포에서 중복을 없애고 정확히 N개를 맞춘다.

A   극소 H     : 고정 꼭짓점 4개(정사각형) + 엄밀 내부 정수 점      → H = 4
B-1 정규       : 평균 0, 표준편차 10^5 정규분포를 반올림한 정수 좌표 → 기대 H ∝ √ln N
B-2 정사각형 균등: [0, 10^6]^2 균등 정수 좌표                     → 기대 H ∝ ln N
C-1 원 둘레     : θ ~ Uniform, 반지름 R = 10^9, 정수로 반올림      → H ≈ N (반올림으로 극소수 탈락)
C-2 비대칭 편향 호: 단위원 위 유리점, t = 2^-i (i = 0..N-1)
                 x = (1-t²)/(1+t²), y = 2t/(1+t²) 를 Fraction 으로 정확히 계산 → H = N.
                 점 간격이 한쪽으로 지수적으로 좁아져 QuickHull 분할이 0 : N-2 로 쏠린다.
                 난수가 없으므로 시드와 무관하게 같은 입력.
"""
from fractions import Fraction

import numpy as np

SIDE = 10**6


def _unique_fill(n, draw):
    """draw(k) 로 k개씩 뽑아 중복 없이 n개를 채운다 (처음 나온 순서 유지)."""
    seen = {}
    while len(seen) < n:
        for p in draw(n - len(seen)):
            seen.setdefault(p, None)
            if len(seen) == n:
                break
    return list(seen)


def dist_A(n, seed):
    rng = np.random.default_rng(seed)
    corners = [(0, 0), (SIDE, 0), (SIDE, SIDE), (0, SIDE)]

    def draw(k):
        xy = rng.integers(1, SIDE, size=(k, 2))  # 1..SIDE-1: 엄밀 내부
        return [tuple(p) for p in xy.tolist()]

    pts = corners + _unique_fill(n - 4, lambda k: [p for p in draw(k) if p not in corners])
    order = rng.permutation(n).tolist()
    return [pts[i] for i in order]


def dist_B1(n, seed):
    rng = np.random.default_rng(seed)
    return _unique_fill(n, lambda k: [tuple(p) for p in np.rint(rng.normal(0, 1e5, size=(k, 2))).astype(np.int64).tolist()])


def dist_B2(n, seed):
    rng = np.random.default_rng(seed)
    return _unique_fill(n, lambda k: [tuple(p) for p in rng.integers(0, SIDE + 1, size=(k, 2)).tolist()])


def dist_C1(n, seed, R=10**9):
    rng = np.random.default_rng(seed)

    def draw(k):
        th = rng.uniform(0, 2 * np.pi, size=k)
        xy = np.rint(np.stack([R * np.cos(th), R * np.sin(th)], axis=1)).astype(np.int64)
        return [tuple(p) for p in xy.tolist()]

    return _unique_fill(n, draw)


def dist_C2(n, seed=0):
    pts = []
    for i in range(n):
        t = Fraction(1, 2**i)
        d = 1 + t * t
        pts.append(((1 - t * t) / d, 2 * t / d))
    return pts


DISTRIBUTIONS = {
    "A": dist_A,
    "B-1": dist_B1,
    "B-2": dist_B2,
    "C-1": dist_C1,
    "C-2": dist_C2,
}
