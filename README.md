# 게임 격자의 최단 경로 탐색 비교

장애물이 있는 2차원 격자에서 BFS, 다익스트라, A*의 실행 시간, 확정 처리 칸 수,
경로 길이, 파이썬 피크 메모리를 비교합니다. 상하좌우로 이동하고 모든 이동 비용은 1입니다.

## 실행

Python 3.10 이상과 Make를 사용합니다. 파이썬 외부 패키지는 필요 없습니다.
아래 명령은 저장소 루트에서 실행합니다. Codespaces 또는 Docker Compose의 `lab`
컨테이너에서 같은 명령을 실행할 수 있습니다.

```sh
make demo-pathfinding
make benchmark-pathfinding
make test
```

- `make demo-pathfinding MAP_ID=100x100-p30-01`로 다른 지도의 경로 길이와 확정 처리 칸 수를 볼 수 있습니다.
- `make benchmark-pathfinding`은 제공된 지도 90개를 읽고 결과를 `results/reproduced/`에 씁니다.
- `make test`는 C·파이썬 템플릿 테스트와 파이썬 경로 검증 테스트를 실행합니다.

Make 없이 파이썬 실험만 실행할 수도 있습니다.

```sh
python3 src/pathfinding_benchmark.py --demo 20x20-p20-01
python3 src/pathfinding_benchmark.py --maps data/maps.jsonl --output results/reproduced
python3 -m unittest discover -s tests -p test_pathfinding.py -v
```

## 입력과 결과

- `data/maps.jsonl`에 실험에 실제로 사용한 지도 90개를 담았습니다. 20×20, 50×50, 100×100 격자와 장애물 10%, 20%, 30%를 조합하여 조건마다 연결된 지도 10개를 사용합니다. 행의 `.`은 이동 가능, `#`은 장애물입니다. 좌표는 0부터 시작하는 (행, 열)입니다.
- `make generate-pathfinding-maps MAPS=results/reproduced/maps.jsonl`은 시드 `20261206`으로 입력을 다시 생성합니다. Python 버전에 따른 난수 샘플링 구현 차이를 피하려면 제공된 입력 파일을 사용하세요.
- `results/timings.csv`는 시간 원자료 1,350행, `results/memory.csv`는 별도 측정한 메모리 원자료 810행입니다. `results/summary.csv`는 9개 조건의 알고리즘별 집계 27행입니다. 실행 시간과 메모리는 지도별 반복 중앙값을 구한 뒤 조건별로 다시 중앙값을 구합니다.
- `results/environment.json`에는 측정 시각·환경, 반복 횟수, 입력 SHA-256을 기록했습니다. 같은 입력과 구현에서 경로 길이와 확정 처리 칸 수는 재현됩니다. 시간과 메모리는 실행 환경의 영향을 받습니다.

탐색 함수는 `src/pathfinding.py`에 있습니다. 코드는 Python 표준 라이브러리의
`collections.deque`와 `heapq`를 사용합니다. 지도 생성과 경로 검증은
`src/pathfinding_maps.py`, 측정과 집계는 `src/pathfinding_benchmark.py`에 있습니다.

## 참고 자료

- [고급알고리즘 개인프로젝트 공지](https://lec-algorithm.github.io/lecture/article/project-2026/)
- Cormen 외, *Introduction to Algorithms*, 4판, 20장과 22장
- Hart, Nilsson, Raphael, [A Formal Basis for the Heuristic Determination of Minimum Cost Paths](https://doi.org/10.1109/TSSC.1968.300136)
- Python 3.13 문서의 [heapq](https://docs.python.org/3.13/library/heapq.html), [time.perf_counter](https://docs.python.org/3.13/library/time.html#time.perf_counter), [tracemalloc](https://docs.python.org/3.13/library/tracemalloc.html)

ChatGPT Codex를 코드와 테스트 초안 작성, 실험 실행·집계, 최종 보고서 작성과 확인에 사용했습니다.
