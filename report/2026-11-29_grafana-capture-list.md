# Grafana 캡처 목록 (CHECKLIST M11) — [계획] [사람]

2026-11-29 작성. 무엇을, 언제, 어떤 이름으로 찍어 어느 슬라이드에 쓰는지 정리한 목록이다. 아직 한 장도 찍지 않았다 **[계획]**.

- **대시보드**: `beside-ops`(제목 "Beside 운영")와 `beside-logs`(제목 "Beside 로그"). 정의는 [beside-ops.json](../deploy/monitoring/grafana/dashboards/beside-ops.json)·[beside-logs.json](../deploy/monitoring/grafana/dashboards/beside-logs.json)이고 운영 VM 의 Grafana `grafana/grafana-oss:11.2.0`([docker-compose.yml](../deploy/docker-compose.yml))에 올라가 있다(2026-11-25 05:52 UTC [적용], [deploy/README](../deploy/README.md) '모니터링').
- **누가**: 사람이 찍는다. Grafana 는 로그인이 필요하고, 이 리포의 도구는 운영 Grafana 에 접속하지 않는다.
- **언제**: 값이 있는 시간대를 잡아야 그래프가 빈칸이 아니다.
  1. 기기 측정 세션 직후(M7·M8·M9, [RUNBOOK '기기 측정 세션'](../docs/ops/RUNBOOK.md)). 실제 앱 요청·작업·앱 이벤트가 들어간 시간대다.
  2. 12/01 GPU 리허설 직후(M12·M16). 작업 여러 건과 추론 서비스 상태 변화(LOADING → UP)가 들어간다.
  - 시간 범위는 그 작업이 들어간 구간 앞뒤 5분 정도로 좁힌다. 변수는 `env=prod`, `worker`=전체, `window` 는 기본값으로 둔다.
- **보관 기간**: 트레이스는 72시간, 로그는 7일만 남는다(beside-logs 패널 16 안내). Tempo·Loki 화면은 기기 세션·리허설 뒤 사흘 안에 찍는다. Prometheus 그래프는 더 오래 남지만 같은 날 함께 찍는다.
- **주의**: 부하 시험 요청(`X-Request-Id lt-…`)이 섞인 시간대는 피한다. 부하 시험 그림은 이미 [perf/load](../docs/perf/load/) 기록에 있다.

## 찍을 패널

패널 id·제목·종류는 대시보드 JSON 그대로다. "보여 주는 것" 은 그 패널의 쿼리에서 읽은 것만 적었다. 슬라이드 장 번호는 [슬라이드 초안](2026-11-27_slides-outline.md)의 2026-11-29 세 번째 개정 번호다(17장 = 대시보드·알림, 15장 = 부하·큐 상한, 19장 = 시연 중 대시보드 실시간, 부록 A = 한 trace, 부록 D = 서버 안의 8초). 12분판에서 17장을 16장에 합치면 17장 캡처는 16장 또는 부록으로 간다.

| 대시보드 | 패널 id | 제목 | 종류 | 보여 주는 것(쿼리) | 잡을 시간대 | 저장 파일 이름 | 쓰는 슬라이드 |
|---|---|---|---|---|---|---|---|
| beside-ops | 2 | 생성 성공률 (선택 기간) | stat | `beside_jobs_finished_total` 의 COMPLETED 비율 | 리허설 | `grafana-2-success-rate-<시각>.png` | 17장(지표 5종) |
| beside-ops | 5 | 생성 시간 p95 (선택 기간) | stat | `beside_job_processing_seconds_bucket` 의 p95 | 리허설 | `grafana-5-gen-p95-<시각>.png` | 17장(지표 5종) |
| beside-ops | 6 | 대기열 (지금) | stat | `beside_jobs_queue` 를 state 별 합 | 리허설 중 작업이 대기할 때 | `grafana-6-queue-now-<시각>.png` | 17장(지표 5종) |
| beside-ops | 7 | 에셋 다운로드 실패율 (선택 기간) | stat | `beside_asset_downloads_total` 중 client_abort·error 비율 | 기기 세션 | `grafana-7-asset-fail-<시각>.png` | 17장(지표 5종) |
| beside-ops | 49 | API 응답 시간 p50 · p95 · p99 (전체) | timeseries | `http_server_requests_seconds_bucket`(actuator 제외)의 p50·p95·p99 | 기기 세션 | `grafana-49-api-latency-<시각>.png` | 17장(API p50·p95 상시 그래프, 지표 5종의 API 응답 시간) |
| beside-ops | 51 | 추론 호출 시간 p50 · p95 (call 별, $window 창) | timeseries | `beside_inference_request_seconds_bucket`(outcome ok) 의 call 별 p50·p95 | 리허설 | `grafana-51-infer-latency-<시각>.png` | 17장(추론 p50·p95), 부록 D 보조 |
| beside-ops | 10 | 생성 시간 평균 · p95 ($window 창) | timeseries | `beside_job_processing_seconds`·`beside_job_total_seconds` 의 평균·p95 | 리허설 | `grafana-10-gen-time-<시각>.png` | 19장 시연 실시간 화면, 부록 D 보조(수치는 측정표에서만) |
| beside-ops | 11 | 대기열 길이 | timeseries | `beside_jobs_queue` state 별 + `beside_jobs_pending_stale` 최대 | 리허설 | `grafana-11-queue-<시각>.png` | 15장 보조, 19장 시연 실시간 화면 |
| beside-ops | 33 | 추론 서비스 상태 추이 | state-timeline | `beside_inference_state` 의 UP·LOADING 등 | 리허설(Pod 기동 구간 포함) | `grafana-33-infer-state-<시각>.png` | 17장 또는 보고서만 |
| beside-ops | 53 | 실패했거나 30초 넘은 작업 실행 (Tempo, 최근 20개) | table | Tempo `{name="beside.job.run" && (status=error \|\| duration>30s)}` | 리허설(해당 작업이 있을 때만) | `grafana-53-slow-jobs-<시각>.png` | 보고서만 |
| beside-ops | 38 | 제품 퍼널 (선택 기간) | bargauge | 업로드 시도 → 작업 생성 → 완료 → 에셋 받기 → 공유 생성 → 공유 보기 | 기기 세션 | `grafana-38-funnel-<시각>.png` | 17장(제품 지표) |
| beside-ops | 44 | 앱 이벤트 — 이름별 (선택 기간) | bargauge | `beside_app_events_total` 을 name 별 합 | 기기 세션 | `grafana-44-app-events-<시각>.png` | 17장(제품 지표) |
| beside-logs | 7 | backend · inference ERROR · WARN | logs | Loki `{service=~"backend\|inference", level=~"ERROR\|WARN"}` | 리허설 | `grafana-logs7-errors-<시각>.png` | 보고서만 |

`<시각>` 은 `YYYYMMDD-HHmm`(KST)이다. 예: `grafana-49-api-latency-20261130-1520.png`.

이 표에 없는 패널(beside-ops 의 API·서버 자원, GPU·추론, 앱 이벤트 나머지, beside-logs 의 로그 양·부하 시험)은 찍지 않는다. 필요하면 같은 규칙으로 더한다.

## 따로 찍을 화면 두 개

- **Tempo 한 trace**(17장·부록 A '앱 → 서버 → GPU 한 줄'): 기기 세션의 작업 1건을 앱 오류 화면의 '문의 번호' 또는 `X-Request-Id` 로 찾아 Explore → Tempo 에서 연다. 업로드·작업 실행·추론 서비스 span 이 한 화면에 보이게 찍는다. 같은 모양의 trace 를 2026-11-27 에 Tempo API 로 읽은 기록이 있다([obs-wave3-apply](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) '작업 1건의 한 trace', 화면 캡처는 아님). 파일 `grafana-tempo-trace-<시각>.png`.
- **Loki 로 한 요청 따라가기**(부록 A '문의 번호로 찾는다'): beside-logs 의 패널 16 "문의 번호로 한 요청 따라가기"(text) 설명대로 맨 위 '찾을 글자'(`$q`)에 같은 id 를 넣어 패널 12 "ID·글자로 찾기 ($q)" 에 Caddy·backend·inference 줄이 함께 나온 화면. 파일 `grafana-logs12-request-<시각>.png`.

## 주소 틀

```text
https://<도메인>/grafana/d/<uid>?orgId=1&var-env=prod&from=<시작 epoch ms>&to=<끝 epoch ms>&viewPanel=<패널 id>&kiosk
```

- `<도메인>` 은 운영 `.env` 의 `BESIDE_DOMAIN` 이다(`GF_SERVER_ROOT_URL https://<도메인>/grafana/`). `<uid>` 는 `beside-ops` 또는 `beside-logs`.
- Grafana 11 의 대시보드(scenes)는 `viewPanel` 값이 `panel-<id>` 꼴일 수 있다. 숫자만으로 안 열리면 패널 메뉴의 View 로 연 뒤 주소창의 값을 그대로 쓴다(확인하지 않음 [계획]).

## 저장

- 그림은 리포 밖(개발 PC)에 둔다. 리포에는 커밋하지 않는다.
- 슬라이드에 넣은 그림만 따로 고르고, 이 문서 표의 슬라이드 칸을 실제로 쓴 것에 맞춰 고친다.
- 찍은 뒤 CHECKLIST M11 에 찍은 날·시간대·장 수를 적는다.
