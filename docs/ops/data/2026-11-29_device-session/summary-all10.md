# metrics.csv 요약

- 입력 파일 1개: docs/ops/data/2026-11-29_device-session/metrics.csv
- 제외: 기준 파일 3줄의 jobId 3개, 입력에서 뺀 줄 3 (docs/ops/data/2026-11-29_device-session/metrics.before.csv)
- 줄 10, 건너뛴 줄 0, 중복 0
- 기준 docs/METRICS.md §3. 같은 (jobId, device, e2eMs) 줄은 한 번만 센다. p95 는 최근접 순위이고 n < 20 이면 "(n 작음)" 이다.

## device: samsung SM-S947N (줄 10)

| 지표 | n | 중앙값 | p95 | 최소 | 최대 |
|---|---|---|---|---|---|
| uploadMs | 10 | 551 | (n 작음) | 475 | 592 |
| waitMs | 10 | 12585 | (n 작음) | 12491 | 14658 |
| downloadMs | 10 | 130.5 | (n 작음) | 129 | 597 |
| loadMs | 10 | 75 | (n 작음) | 57 | 319 |
| e2eMs | 10 | 21847 | (n 작음) | 18633 | 28614 |
| avgFps | 10 | 30.0 | (n 작음) | 30.0 | 30.0 |
| minFps | 10 | 20.0 | (n 작음) | 19.8 | 29.2 |
| memMB | 10 | 212 | (n 작음) | 208 | 219 |
