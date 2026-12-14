"""2D 볼록 껍질 알고리즘 3종 (순수 Python 3.11, 표준 라이브러리만 사용)."""
from .counter import Counter, ccw
from .gift_wrapping import gift_wrapping, gift_wrapping_core
from .monotone_chain import monotone_chain, monotone_chain_core
from .quickhull import quickhull, quickhull_core

ALGORITHMS = {
    "gift_wrapping": gift_wrapping,
    "monotone_chain": monotone_chain,
    "quickhull": quickhull,
}

# 중복 제거(list(set(points)))를 뺀 본체. 메모리 보충 측정(run_extra.py)에서 쓴다.
CORES = {
    "gift_wrapping": gift_wrapping_core,
    "monotone_chain": monotone_chain_core,
    "quickhull": quickhull_core,
}
