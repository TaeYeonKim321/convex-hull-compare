# 2D 볼록 껍질(Convex Hull) 알고리즘 3종 비교

고급알고리즘 개인프로젝트. 같은 점 집합의 볼록 껍질을 구하는 세 가지 기존 방식을
**순수 Python 3.11(표준 라이브러리만)** 으로 직접 구현하고, 같은 입력·같은 환경에서
실행 시간, CCW(방향 판정) 횟수, 정렬 비교 횟수, 최대 추가 메모리를 비교한다.

| 방식 | 핵심 아이디어 | 시간 복잡도 | 파일 |
|---|---|---|---|
| Gift Wrapping (Jarvis march) | 현재 꼭짓점에서 가장 바깥으로 꺾이는 점을 n개 전부 훑어 찾기 | O(nh) | `hull/gift_wrapping.py` |
| Andrew's Monotone Chain | x로 정렬 후 아래·위 껍질을 스택으로 쌓기 | O(n log n) | `hull/monotone_chain.py` |
| QuickHull | 직선에서 가장 먼 점으로 나누고, 삼각형 안 점은 버리기 | 평균 O(n log n), 최악 O(n²) | `hull/quickhull.py` |

h는 껍질 꼭짓점 수. 일직선 위 점(변 위의 점)은 껍질 꼭짓점에 넣지 않는다.

## 입력 분포 (`hull/generators.py`, 중간 발표 8쪽 설계)

| 이름 | 내용 | H | N |
|---|---|---|---|
| A | 정사각형 꼭짓점 4개 + 엄밀 내부 정수 점 (좌표 ≤ 10⁶) | 4 | 1,000 · 10,000 · 100,000 |
| B-1 | 표준편차 10⁵ 정규분포, 정수로 반올림 | ∝ √ln N | 〃 |
| B-2 | [0, 10⁶]² 균등 정수 | ∝ ln N | 〃 |
| C-1 | 원 둘레, R = 10⁹, 정수로 반올림 | ≈ N | 〃 |
| C-2 | 단위원 위 유리점 t = 2⁻ⁱ, `fractions.Fraction` 정확 연산 | N | 20 · 50 · 100 · 200 |

좌표는 numpy 로 만든 뒤 `.tolist()` 로 파이썬 int 로 바꾼다. 같은 (분포, N, 시드)는 항상 같은 점 집합을
만들므로 입력 데이터 파일 대신 이 생성 스크립트를 올린다. 시드는 0~9 (10개).

## 실행 방법

Python 3.11 기준 (결과 CSV 는 3.11.18 로 만들었다. 다른 버전에서는 정렬 비교 횟수가 조금 달라질 수 있다). 세 알고리즘은 표준 라이브러리만 쓴다. 입력 생성에 numpy, 정답 검증에 scipy, 그래프에 matplotlib 가 필요하다.

```bash
git clone https://github.com/TaeYeonKim321/convex-hull-compare.git
cd convex-hull-compare
pip install -r requirements.txt

python -m tests.test_hull            # 1) 정답 검증 (약 30초)
python run_experiments.py --quick    # 2) 빠른 확인 (약 10분, C-1 Gift Wrapping N=10,000 이 대부분)
python run_experiments.py            # 3) 전체 실험 (약 20분) → results/results.csv
python plot_results.py               # 4) 그래프 figures/*.png, 요약표 results/summary.md
python run_extra.py                  # 5) 보충 실험 (약 10분): N=100,000 시간 5회 반복, 알고리즘 본체 메모리
python analyze_extra.py              # 6) 시드별 짝지은 시간 비교, 본체 메모리, C-1 H<N 예측 → results/extra_summary.md
```

## 측정 방법 (항목마다 별도 실행)

- **시간**: 카운터 없는 `ccw`, 래퍼 없는 기본 `sort`(C 구현 Timsort). `time.perf_counter`, 측정 중 gc 끔. N ≤ 10,000 은 3번 중 최솟값.
- **CCW 횟수**: 카운터가 붙은 `ccw` 로 바꾼 별도 실행 (`hull/counter.py`).
- **정렬 비교 횟수**: `__lt__` 를 세는 래퍼로 정렬한 별도 실행 (Monotone Chain 만).
- **QuickHull 재귀 깊이**: 같은 계측 실행에서 최대 깊이.
- **메모리**: `tracemalloc` peak, 별도 실행. 본 실험은 입력 복사(`list(set(points))`)가 포함되고, 보충 실험(`run_extra.py`)은 복사를 밖에서 하고 본체(`hull.CORES`)만 잰다.
- **짝지은 비교**: 같은 시드의 같은 입력에서 두 방식의 시간 비율을 구해 기하평균과 더 빠른 시드 수를 본다 (`analyze_extra.py`).
- **정답**: 매 입력마다 세 결과를 꼭짓점 순서까지 비교하고, 다르면 실험을 멈춘다. 테스트에서는 A·B 를 `scipy.spatial.ConvexHull` 과도 비교한다.
- **C-1 Gift Wrapping**: O(N²) 이라 N = 10,000 까지만 재고(10,000 은 시드 3개), N = 100,000 은 a·N² 추세선으로 추정한다 (a 는 N = 1,000·10,000 평균 시간의 t/N² 두 값의 평균).

## 폴더

```
hull/            알고리즘 3종, 계측 카운터, 입력 생성기
tests/           정답 검증
run_experiments.py, plot_results.py      본 실험, 그래프
run_extra.py, analyze_extra.py          보충 실험, 짝지은 비교
results/         results.csv(원자료), summary.md(요약표), env.txt(실행 환경), run_log.txt(로그)
                 extra_time.csv, extra_memory.csv, extra_summary.md, env_extra.txt, run_extra_log.txt (보충)
figures/         그래프
report/          보고서 (REPORT.md, REPORT.pdf)
```

## 출처와 AI 사용

- 알고리즘은 R. A. Jarvis(1973), A. M. Andrew(1979), Barber et al.(1996, QuickHull)의 방식을 따랐고, 코드는 직접 작성했다.
- 외부 코드는 가져오지 않았다. scipy 는 정답 검증에만 쓴다.
- AI(Claude)를 구현·검증·보고서 초안, 제출 전 점검·보완에 사용했다. 내역은 보고서 8장에 적었다.
