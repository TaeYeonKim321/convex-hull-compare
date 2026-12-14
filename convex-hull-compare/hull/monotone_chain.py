"""Andrew's Monotone Chain. O(n log n): (x, y)로 정렬한 뒤 아래/위 껍질을 스택으로 쌓는다."""
from .counter import ccw as _ccw, counting_sort_key


def monotone_chain(points, counter=None):
    return monotone_chain_core(list(set(points)), counter)


def monotone_chain_core(pts, counter=None):
    """중복이 없는 점 리스트 pts 를 받는 본체 (pts 를 제자리 정렬한다)."""
    cross = counter.cross if counter else _ccw
    if len(pts) <= 2:
        return sorted(pts)
    if counter:
        pts.sort(key=counting_sort_key(counter))  # 정렬 비교 횟수 측정용 (느림)
    else:
        pts.sort()  # 시간 측정용: C로 구현된 Timsort 그대로

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]  # 반시계, 가장 왼쪽 점부터
