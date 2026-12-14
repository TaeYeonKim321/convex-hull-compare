"""QuickHull. 평균 O(n log n), 최악 O(n^2).

양 끝점 A(최좌측), B(최우측)를 잇는 선분에서 가장 먼 점 C를 찾고, 삼각형 ABC 안의 점을
한 번에 버린 뒤 바깥 두 영역만 재귀로 처리한다 (중간 발표 6쪽의 구조 그대로).
C-2 처럼 분할이 0 : N-2 로 쏠리면 재귀 깊이가 O(N)이 되므로 재귀 한도를 올려 둔다.
"""
import sys

from .counter import ccw as _ccw

sys.setrecursionlimit(max(sys.getrecursionlimit(), 10**4))


def quickhull(points, counter=None):
    return quickhull_core(list(set(points)), counter)


def quickhull_core(pts, counter=None):
    """중복이 없는 점 리스트 pts 를 받는 본체."""
    cross = counter.cross if counter else _ccw
    if len(pts) <= 2:
        return sorted(pts)
    a, b = min(pts), max(pts)
    up, low = [], []
    for p in pts:
        cr = cross(a, b, p)
        if cr > 0:
            up.append(p)
        elif cr < 0:
            low.append(p)
    # 반시계 순서: A -> (아래 껍질) -> B -> (위 껍질)
    return [a] + _find(low, a, b, cross, counter, 1) + [b] + _find(up, b, a, cross, counter, 1)


def _find(pts, p, q, cross, counter, depth):
    """p->q 의 오른쪽에 있는 pts 로 p와 q 사이 껍질 꼭짓점을 p쪽부터 순서대로 돌려준다."""
    if not pts:
        return []
    if counter and depth > counter.depth:
        counter.depth = depth
    ux, uy = q[0] - p[0], q[1] - p[1]
    far, best, best_proj = None, 0, None
    for r in pts:
        d = -cross(p, q, r)  # 오른쪽으로 멀수록 큼
        if d > best:
            far, best = r, d
            best_proj = None
        elif d == best:
            # 거리가 같은 점이 여럿(선분과 평행한 한 줄)이면 p 쪽 끝 점을 고른다.
            # 가운데 점을 고르면 변 위의 공선점이 꼭짓점으로 잘못 들어간다.
            if best_proj is None:
                best_proj = (far[0] - p[0]) * ux + (far[1] - p[1]) * uy
            proj = (r[0] - p[0]) * ux + (r[1] - p[1]) * uy
            if proj < best_proj:
                far, best_proj = r, proj
    left, right = [], []
    for r in pts:
        if r is far:
            continue
        if cross(p, far, r) < 0:
            left.append(r)
        elif cross(far, q, r) < 0:
            right.append(r)
        # 둘 다 아니면 삼각형 p-far-q 안(또는 변 위) → 버림
    return (_find(left, p, far, cross, counter, depth + 1) + [far]
            + _find(right, far, q, cross, counter, depth + 1))
