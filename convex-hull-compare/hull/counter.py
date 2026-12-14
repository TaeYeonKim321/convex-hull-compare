"""연산 횟수 계측.

중간 발표 7쪽의 원칙: 시간·CCW·정렬 비교·메모리는 각각 **별도 실행**으로 잰다.
- 시간 측정: 알고리즘에 counter=None 을 넘긴다 → 카운터 없는 ccw, 래퍼 없는 기본 sort (C 구현 Timsort)
- 횟수 측정: Counter 를 넘긴다 → 세는 ccw, __lt__ 를 세는 래퍼 객체로 sort
"""


def ccw(o, a, b):
    """(a-o) x (b-o). 양수면 o->a->b 반시계(좌회전), 0이면 일직선, 음수면 시계."""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


class Counter:
    __slots__ = ("ccw", "cmp", "depth")

    def __init__(self):
        self.ccw = 0
        self.cmp = 0
        self.depth = 0  # QuickHull 최대 분할 깊이 (재귀 깊이에 해당)

    def cross(self, o, a, b):
        self.ccw += 1
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def counting_sort_key(counter):
    """list.sort(key=...)에 넣으면 비교(__lt__)할 때마다 counter.cmp 를 1 올리는 래퍼."""

    class K:
        __slots__ = ("p",)

        def __init__(self, p):
            self.p = p

        def __lt__(self, other):
            counter.cmp += 1
            return self.p < other.p

    return K
