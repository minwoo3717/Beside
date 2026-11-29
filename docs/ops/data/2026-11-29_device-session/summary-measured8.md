# metrics.csv 요약

- 입력 파일 1개: docs/ops/data/2026-11-29_device-session/metrics.csv
- 제외: 기준 파일 5줄의 jobId 5개, 입력에서 뺀 줄 5 (docs/ops/data/2026-11-29_device-session/metrics.before.csv, docs/ops/data/2026-11-29_device-session/metrics.not-counted.csv)
- 줄 8, 건너뛴 줄 0, 중복 0
- 기준 docs/METRICS.md §3. 같은 (jobId, device, e2eMs) 줄은 한 번만 센다. p95 는 최근접 순위이고 n < 20 이면 "(n 작음)" 이다.

## device: samsung SM-S947N (줄 8)

| 지표 | n | 중앙값 | p95 | 최소 | 최대 |
|---|---|---|---|---|---|
| uploadMs | 8 | 537.5 | (n 작음) | 475 | 592 |
| waitMs | 8 | 12561 | (n 작음) | 12491 | 14658 |
| downloadMs | 8 | 130 | (n 작음) | 129 | 164 |
| loadMs | 8 | 71 | (n 작음) | 57 | 86 |
| e2eMs | 8 | 21121 | (n 작음) | 18633 | 23660 |
| avgFps | 8 | 30.0 | (n 작음) | 30.0 | 30.0 |
| minFps | 8 | 20.0 | (n 작음) | 19.8 | 29.2 |
| memMB | 8 | 216 | (n 작음) | 210 | 219 |
