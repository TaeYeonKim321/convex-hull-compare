"""Gift Wrapping (Jarvis march). O(nh): 껍질 꼭짓점 하나를 찾을 때마다 n개를 전부 훑는다."""
from .counter import ccw as _ccw


def gift_wrapping(points, counter=None):
    return gift_wrapping_core(list(set(points)), counter)


def gift_wrapping_core(pts, counter=None):
    """중복이 없는 점 리스트 pts 를 받는 본체. 메모리 측정에서 입력 복사를 빼고 재려고 분리했다."""
    cross = counter.cross if counter else _ccw
    if len(pts) <= 2:
        return sorted(pts)
    start = min(pts)  # 가장 왼쪽(같으면 아래) 점은 반드시 껍질 위
    hull = []
    p = start
    while True:
        hull.append(p)
        q = pts[0] if pts[0] != p else pts[1]
        for r in pts:
            if r == p:
                continue
            cr = cross(p, q, r)
            # r 이 p->q 의 오른쪽이면 더 바깥이므로 교체.
            # 일직선이면 더 먼 점을 택해 변 위의 점(공선점)은 건너뛴다.
            if cr < 0 or (cr == 0 and _dist2(p, r) > _dist2(p, q)):
                q = r
        p = q
        if p == start:
            break
    return hull  # 반시계, 가장 왼쪽 점부터


def _dist2(a, b):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return dx * dx + dy * dy
