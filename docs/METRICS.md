# 측정 항목 정의

세 트랙이 **같은 이름**으로 측정값을 남긴다. 이름은 여기서만 정의하고, 보고서·발표·실험 기록은 이 이름을 그대로 쓴다. 단위는 시간 ms(정수), 크기 bytes 또는 MB(정수), 비율 0~1. 측정 시점이 다른 값(예: 서버가 잰 `processingMs` 와 앱이 잰 `waitMs`)은 이름이 다르므로 섞지 않는다.

상태(2026-11-21 갱신, 안건 #16 결정대로 실제에 맞춤):

- **[구현됨]**: `JobResponse.timings`(queuedMs, processingMs, totalMs)와 서버 `events.jsonl`(2026-10-04), 실행별 측정 테이블 `job_runs` 와 `/infer` 응답 수치의 서버 저장(2026-10-06). 추론 서비스가 §2 수치를 채우는 것(#1, 2026-10-14: `animallift_runner.py`·`convert_asset.py`·`app.py`). 앱 `metrics.csv` 기록 코드(#1: `unity/Assets/Beside/Metrics/MetricsRecorder.cs`, `JobManager.cs` 가 단계마다 채움 — 실기기에서 돌린 기록은 아래 [실험 결과] 8회). 대표 사진 검사·전처리 측정 5개(`checkMs`, `checkResult`, `preprocessMs`, `preprocessResult`, `preprocessVersion`, 2026-11-04 추가)의 기록(2026-11-05 `feat/preprocess`, 2026-11-13 main 병합). 앱 `metrics.csv` 를 서버로 가져와 서버 측정과 합치는 관리 API(§3.1)와 품질 평가 저장·내보내기(§4.1, 검토 브랜치 2026-10-30 → API v1.2) — 테스트로 확인했고 실제 폰에서 뽑은 파일·실제 평가로는 아직 돌려 보지 않았다.
- **[실험 결과]**: 추론 수치는 [exp-01](../generation/experiments/2026-11-17_exp-01_baseline-runpod.md)(2026-11-17 Runpod A40, 4건)과 VM 부하 시험 2\~4차(2026-11-18\~19, VM + Runpod A40, 같은 사진 반복, [perf/load/](perf/load/) — 2차 539건은 exp-01 6절에 정리). 서버 §1 값도 같은 실행들의 `vm/events.jsonl` 에 있다. 대표 사진 검사·전처리는 개발 PC([preprocess/2026-11-05_photo-check.md](preprocess/2026-11-05_photo-check.md))와 VM 2차 부하 시험(`checkMs`·`preprocessMs`, [perf/load/2026-11-18_vm-2nd.md](perf/load/2026-11-18_vm-2nd.md)).
- **[실험 결과]**: 앱 `metrics.csv` 실기기 8회(2026-11-29, Samsung SM-S947N 1대, [기기 세션 기록](ops/data/2026-11-29_device-session/README.md)). 목표 10회와 기기 2종은 아직이다.
- **[계획]**: 앱 `metrics.csv` 의 나머지(10회·기기 2종·`/admin` 올리기), 3D 품질 점수(§4, 0건), 사진 10장 이상의 서버·추론 측정, 리깅을 켠 실행의 `convertMs` 실험 기록. 2026-11-25 확인: PR #30(`625c2a5`, 2026-11-22) 뒤 운영 서버에 리깅이 성공한 실행(`modelVersion` 끝 `+rig`)이 있다. 2026-11-25 발표 GPU 리허설의 운영 작업 9건이 모두 `+rig` 였고 `convertMs` 는 963~1,209 였다([리허설 기록](ops/data/2026-11-25_demo-gpu-rehearsal/job-runs.csv), 1회·사진 1장). 그 값을 정리한 실험 기록은 없고, exp-01·부하 시험 기록은 모두 리깅 없음이다.

## 1. 서버 `events.jsonl` (Backend, [구현됨] PLAN 0단계)

작업의 한 실행(run)이 COMPLETED/FAILED 로 끝날 때마다 한 줄씩 추가한다. retry 하면 같은 jobId 로 줄이 하나 더 생긴다(`attempt` 로 구분). 위치 `backend/storage/events.jsonl`(gitignore), 설정 `storage.events.path`(빈 값이면 꺼짐, 테스트는 끔). Mock·real 모두 같은 파일에 쓰고 `workerType` 으로 구분한다. 기록은 `JobFinisher` 한 곳에서만 하며, 줄과 §1.1 의 `job_runs` 행은 같은 객체(`JobRun`)에서 나온다. 2026-10-06 부터 처음 10개 필드 뒤에 추론 수치(§2 이름 그대로)와 실행 사실 3개가 붙는다. 2026-11 부터 그 뒤에 대표 사진 검사·전처리 5개가 붙는다(표의 마지막 5행). 값이 없으면 `null` 이고 키는 항상 있다.

| 필드 | 타입 | 정의 | 측정 시점 |
|---|---|---|---|
| `jobId` | string | 작업 ID | — |
| `attempt` | int | 1 = 첫 실행, retry 마다 +1 (서버 전용 추가 필드) | — |
| `finishedAt` | string | 실행이 끝난 시각, ISO 8601 UTC (서버 전용 추가 필드) | 종료 시 |
| `uploadBytes` | int | 업로드된 사진 바이트 합. retry 해도 처음 업로드 값 | 접수 시 |
| `uploadMs` | int \| null | 업로드 요청이 서버에 도착한 때(필터, multipart 파싱 전) → 사진 저장 완료. 수신·파싱·저장 포함. 대표 사진 검사를 켠 서버에서는 검사 시간(`checkMs`)을 뺀 값이다 — 검사는 저장 전에 하지만 이 값의 뜻을 2026-10 측정과 같게 둔다. HTTP 밖에서 만든 작업은 null. retry 해도 처음 업로드 값 | 접수 처리 중 |
| `queuedMs` | int | PENDING 유지 시간 (= `timings.queuedMs` 최종값, 같은 계산 `JobTimings`) | PROCESSING 전이 시 |
| `processingMs` | int \| null | PROCESSING 유지 시간 (= `timings.processingMs` 최종값). PROCESSING 없이 끝나면 null | 종료 시 |
| `totalMs` | int | 접수(또는 retry) → 종료 (= `timings.totalMs`) | 종료 시 |
| `workerType` | string | `mock` \| `real` | — |
| `result` | string | `COMPLETED` \| `FAILED:<error.code>` | 종료 시 |
| `inferMs`, `gpuPeakMB`, `modelParams`, `outputVertices`, `outputTriangles`, `convertMs` | int \| null | §2 의 수치를 `/infer` 응답에서 그대로 복사. real COMPLETED 에만 있고 mock·FAILED 는 null. 숫자가 아닌 값은 null | 종료 시 |
| `glbBytes` | int \| null | 서버가 저장한 base GLB 의 크기(= `asset.bytes`). mock·FAILED 는 null | 종료 시 |
| `passthrough` | bool \| null | true 면 추론 서비스가 모델 대신 샘플을 돌려준 것 → 측정에서 **제외**. `/infer` 응답이 없으면(mock·FAILED) null | 종료 시 |
| `modelVersion` | string \| null | `/infer` 선택 필드. 베이스라인과 개선안을 구분하는 모델·가중치 이름(예 `animallift-baseline@3f2a1c9`). 리깅이 성공한 실행만 끝에 `+rig` 가 붙는다(2026-11-21 #18). real 의 FAILED 행 중 모델이 돌다 실패한 것(추론 서비스가 직접 답한 실패·결과 형식 오류·시간 초과)은 그때 추론 서비스 `/healthz` 가 알린 로드된 모델이고 `+rig` 는 붙지 않는다(모르면 null) — 실패도 그 모델의 성공률에 들어가게(API v1.2, 검토 브랜치에서). 연결·토큰·모델 미준비처럼 모델이 돌지 않은 실패는 null | 종료 시 |
| `checkMs` | int \| null | 대표 사진 검사(202 전): 동시 검사 대기 + 디코딩 + 개·고양이 감지 + 밝기·선명도. `uploadMs` 와 겹치지 않는다. 검사가 꺼져 있거나 v0·HTTP 밖이면 null. retry 해도 처음 값. 거절된 업로드는 작업이 없어 남지 않는다(서버 로그만) | 접수 처리 중 |
| `checkResult` | string \| null | `PASSED` \| `SKIPPED:BUSY`(동시 검사 대기 초과) \| `SKIPPED:ERROR`(모델 오류) — 서버 사정으로 검사하지 못하고 받은 사진을 셀 수 있게. 거절은 400 이라 여기 오지 않는다. 꺼져 있으면 null | 접수 처리 중 |
| `preprocessMs` | int \| null | 전처리(다시 감지 → 크롭 → 배경 제거 → PNG 저장) 시간, 전처리 대기는 뺀다. 추론 슬롯을 잡기 전(PENDING)에 하므로 `queuedMs` 안에 들어간다 | 실행 중 |
| `preprocessResult` | string \| null | `APPLIED` \| `REUSED`(retry 때 같은 설정의 결과를 다시 씀) \| `FALLBACK:<NO_ANIMAL\|MASK_EMPTY\|MASK_FULL\|DECODE_FAILED\|BUSY\|ERROR>`(원본 사진으로 진행) \| `OFF`(전처리 꺼짐). mock 은 null | 실행 중 |
| `preprocessVersion` | string \| null | 전처리가 돈 실행의 방식·모델·설정(예 `cutout1 bg=remove det=yolox_s#c5c2d13e seg=u2net#8d10d2f3 m=0.15 f=0.85 s=1024 lcc=1`, 128자 이하). 3D 비교 실험에서 원본(`OFF`)·크롭(`bg=keep`)·배경 제거(`bg=remove`)를 이 값으로 나눈다 | 실행 중 |

예 (2026-10-04 동작 확인 때 실제로 남은 줄, 측정값 아님 — mock, real 패스스루, real 추론 서비스 꺼짐. 2026-10-06 이후 줄에는 위 9개 키가 더 붙는다):

```json
{"jobId":"ee1985af-…","attempt":1,"finishedAt":"2026-10-04T08:35:21.148009200Z","uploadBytes":136,"uploadMs":46,"queuedMs":2122,"processingMs":3011,"totalMs":5133,"workerType":"mock","result":"COMPLETED"}
{"jobId":"9457aac8-…","attempt":1,"finishedAt":"2026-10-04T09:47:46.553329600Z","uploadBytes":136,"uploadMs":47,"queuedMs":110,"processingMs":71,"totalMs":181,"workerType":"real","result":"COMPLETED"}
{"jobId":"2cd8dfbc-…","attempt":1,"finishedAt":"2026-10-04T09:49:13.554646700Z","uploadBytes":12,"uploadMs":3,"queuedMs":5,"processingMs":5,"totalMs":10,"workerType":"real","result":"FAILED:INFERENCE_UNAVAILABLE"}
```

주의: 서버 재시작으로 끊긴 실행은 `FAILED:INTERNAL_ERROR` 로 남고, `queuedMs`/`processingMs`/`totalMs` 에 서버가 꺼져 있던 시간이 들어간다. 측정표를 만들 때는 이런 줄을 빼고 계산한다. 서버 `uploadMs` 는 앱의 `uploadMs`(§3, 요청 시작 → 202 수신)보다 작다. 연결 설정과 응답 왕복이 빠지기 때문이며, 두 값은 섞지 않는다. 추론 서비스가 패스스루(`BESIDE_SAMPLE_GLB`)로 답한 real 실행도 `workerType=real`, `COMPLETED` 로 남는다. 모델이 돌지 않았으므로 측정이 아니다(서버 로그에 jobId 마다 WARN). `passthrough=true` 로 표시되므로 측정표에서는 이 값으로 거르고, `modelVersion` 으로 어떤 모델의 실행인지 구분한다.

### 1.1 `job_runs` 테이블 (Backend, [구현됨] 2026-10-06)

같은 내용이 H2 파일 DB 의 테이블 `job_runs` 에도 실행마다 한 행씩 남는다(PK `{jobId}:{attempt}`, 삽입 전용). 컬럼은 위 줄의 필드를 snake_case 로 쓴 것(`job_id, attempt, finished_at, upload_bytes, upload_ms, queued_ms, processing_ms, total_ms, worker_type, infer_ms, gpu_peak_mb, model_params, output_vertices, output_triangles, convert_ms, glb_bytes, passthrough, model_version, check_ms, check_result, preprocess_ms, preprocess_result, preprocess_version`)에 `status`(COMPLETED|FAILED)와 `error_code` 를 더한 것이다. `result` 는 `status`+`error_code` 로 대신한다. 서버 경로는 없다. 프로파일마다 DB 파일이 다르므로(`beside-mock.mv.db`, `beside-real.mv.db`) 측정표는 real 파일에서 뽑는다.

**측정표 내보내기** — 5단계 측정표는 관리 API 로 뽑는다 **[구현됨]**(2026-10-30, `AdminApiTest`). `GET /api/v1/admin/runs?format=csv` 가 헤더 행이 있는 CSV(`job_runs.csv`)를 돌려준다. 열 이름과 순서는 아래 SQL 의 별칭과 같다: `jobId, attempt, finishedAt, workerType, status, errorCode, uploadBytes, uploadMs, queuedMs, processingMs, totalMs, inferMs, gpuPeakMB, modelParams, outputVertices, outputTriangles, convertMs, glbBytes, passthrough, modelVersion`. 기본으로 패스스루 행을 빼고(`includePassthrough=true` 로 포함), `workerType`, `modelVersion`(`(none)` = 값 없음), `from`/`to`(finishedAt, ISO 8601 instant, `to` 는 제외)로 거른다. FAILED 행은 들어 있으므로 시간 통계는 `status = COMPLETED` 행으로 낸다. `GET /api/v1/admin/stats` 가 그렇게 계산한 modelVersion × workerType 별 성공률과 p50/p95(nearest-rank)를 준다. `format=json` 은 같은 이름의 객체 배열이다. 브라우저에서는 관리 페이지 `/admin` 의 "측정표 CSV 받기" 버튼을 쓴다. 배포 서버에서는 `/admin*`·`/api/v1/admin/*` 가 Caddy Basic 인증 뒤에 있다.

```powershell
curl.exe -o job_runs.csv "http://localhost:8080/api/v1/admin/runs?format=csv&workerType=real"                  # 개발·GPU PC
curl.exe -u <사용자> -o job_runs.csv "https://<도메인>/api/v1/admin/runs?format=csv&workerType=real&from=2026-11-06T00:00:00Z"   # 배포 VM
```

CSV 값 형식: null 은 빈 칸, `finishedAt` 은 ISO 8601 UTC(`2026-11-06T09:47:46.553329Z`), `passthrough` 는 `true|false`, 쉼표·따옴표가 든 값만 큰따옴표로 감싼다(RFC 4180, 줄 끝 CRLF).

개발 PC 대안 — h2-console. 배포 서버의 `prod` 프로파일(PLAN S1)은 콘솔을 끄므로 거기서는 위 API 를 쓴다. 개발 PC 에서 서버가 켜진 상태라면 `http://localhost:8080/h2-console`(mock·real 프로파일, localhost 전용; JDBC URL `jdbc:h2:file:./storage/db/beside-real`, 사용자 `sa`, 비밀번호 빈칸)에 들어가 아래를 실행해도 헤더가 이 문서의 이름과 같은 CSV 가 나온다. 이때는 H2 가 모든 값을 따옴표로 감싸고 시각을 H2 형식으로 쓴다. 경로는 서버 작업 폴더(`backend/`) 기준이다. 모든 열에 따옴표 별칭을 붙인다 — 별칭이 없는 열은 H2 가 `ATTEMPT` 처럼 대문자로 내보낸다(2026-10-06 확인).

```sql
CALL CSVWRITE('../generation/experiments/YYYY-MM-DD_exp-NN/job_runs.csv',
 'SELECT job_id AS "jobId", attempt AS "attempt", finished_at AS "finishedAt", worker_type AS "workerType", status AS "status", error_code AS "errorCode",
         upload_bytes AS "uploadBytes", upload_ms AS "uploadMs", queued_ms AS "queuedMs", processing_ms AS "processingMs", total_ms AS "totalMs",
         infer_ms AS "inferMs", gpu_peak_mb AS "gpuPeakMB", model_params AS "modelParams", output_vertices AS "outputVertices",
         output_triangles AS "outputTriangles", convert_ms AS "convertMs", glb_bytes AS "glbBytes", passthrough AS "passthrough", model_version AS "modelVersion",
         check_ms AS "checkMs", check_result AS "checkResult", preprocess_ms AS "preprocessMs", preprocess_result AS "preprocessResult",
         preprocess_version AS "preprocessVersion"
  FROM job_runs
  WHERE worker_type = ''real'' AND status = ''COMPLETED'' AND passthrough = FALSE
  ORDER BY finished_at');
```

제외 규칙: FAILED 행(실패 통계는 `error_code` 로 따로 센다), `passthrough = TRUE`(모델이 돌지 않음), 재시작으로 끊긴 `INTERNAL_ERROR`. 사용자가 대기 중에 취소한 실행(`error_code = CANCELED`)은 실패율에도 넣지 않는다(관리 API stats 의 `canceled`). 전처리 비교(3D 품질 실험)는 `preprocess_result = 'OFF'`(원본)와 `preprocess_version` 의 `bg=keep`·`bg=remove` 로 나누고, `FALLBACK:*` 행은 원본이 들어간 것이므로 개선안 쪽에서 뺀다. 서버를 끈 상태에서는 H2 Shell(`java -cp h2-2.2.224.jar org.h2.tools.Shell -url jdbc:h2:file:./storage/db/beside-real -user sa -sql "..."`)로 같은 문장을 실행할 수 있다. 서버가 켜져 있을 때 다른 프로세스가 파일을 열 수는 없다. 테이블이 생기기 전(2026-10-06 이전)에 끝난 실행은 행이 없고 `events.jsonl` 줄만 있다.

## 2. 추론 서비스 (3D Generation, 수치 채우기 [구현됨], 값 [실험 결과])

`POST /infer` 응답의 `metrics` 와 실험 기록 표에 같은 이름을 쓴다. 추론 서비스는 모델 모드에서 여섯 값을 모두 채운다 **[구현됨]**(#1, 2026-10-14: `inferMs`·`gpuPeakMB` 는 `animallift_runner.py`, `modelParams` 는 모델을 불러올 때, `outputVertices`·`outputTriangles`·`convertMs` 는 `convert_asset.py` 결과에 `app.py` 가 리깅 시간을 더한 것). 패스스루(`BESIDE_SAMPLE_GLB`)는 `inferMs`(모의 생성 시간)와 `convertMs` 0 만 채운다. Spring real 워커는 응답 `metrics`·`passthrough`·`modelVersion` 을 실행마다 `job_runs` 행과 `events.jsonl` 줄에 저장한다 **[구현됨]**(2026-10-06, §1·§1.1). 변환기는 추론 서비스의 작업 폴더에 `base.metrics.json`(vertices, triangles, textureSize, bytes, convertMs — 겹치는 이름은 같은 의미)도 쓰지만, 업로드 모드에서는 Spring 의 정리 `DELETE /artifacts/{jobId}` 로 함께 지워진다. 남는 기록은 `job_runs`·`events.jsonl` 이다.

| 필드 | 타입 | 정의 | 측정 방법 |
|---|---|---|---|
| `inferMs` | int | 이미지 입력 → `mesh.obj`/`uv.png`(와 `hair.npz`) 저장 완료까지. GPU 잠금(`MODEL_LOCK`) 대기는 빠진다 | 서비스 내부 타이머 |
| `gpuPeakMB` | int | 추론 중 GPU 메모리 최대 사용량(torch 할당 기준. nvidia-smi 의 프로세스 전체 사용은 이보다 크다 — exp-01 6절) | `torch.cuda.max_memory_allocated()` 를 MB 로 |
| `modelParams` | int | 모델 파라미터 수 | `sum(p.numel())` |
| `outputVertices` | int | 생성 메시 정점 수 (base 기준) | 변환기 `vertices` |
| `outputTriangles` | int | 생성 메시 삼각형 수 (base 기준) | 변환기 `triangles` |
| `convertMs` | int | OBJ/PNG → GLB 변환 시간. **리깅이 성공한 실행**(`modelVersion` 끝이 `+rig`)은 리깅(`rig_transfer.py`, 리깅한 파일의 크기 재검사 포함) 시간이 더해진다(2026-11-21 안건 #16 결정). 리깅이 실패해 리깅 없는 GLB 를 돌려준 실행에는 더하지 않는다. 리깅을 켠 실행과 끈 실행의 `convertMs` 는 섞지 않고 `modelVersion` 으로 나눈다 | 변환기 타이머 + 추론 서비스의 리깅 타이머 |

환경 기록 필수: GPU 모델, 드라이버/CUDA 버전, 입력 사진 수·해상도, 배치 크기, 코드 커밋.

측정값 **[실험 결과]**([exp-01](../generation/experiments/2026-11-17_exp-01_baseline-runpod.md), Runpod A40, AnimalLift `5d364cf`, 사진 1장/작업): 2차 부하 시험 539건(같은 사진 반복)은 `inferMs` 중앙값 3,761(p95 4,326), `convertMs` 중앙값 816(p95 987), `gpuPeakMB` 5,120\~5,128, `modelParams` 153,833,642, `outputVertices` 4,310, `outputTriangles` 7,774 다. 모두 리깅이 붙지 않은 실행이다(`modelVersion` `animallift-baseline@5d364cf:latest`, `+rig` 없음). 사진 다양성은 [계획]. 리깅을 켠 실행은 PR #30(2026-11-22) 뒤 운영 서버에 있다. 2026-11-25 발표 GPU 리허설 9건(1회·사진 1장)의 `gpuPeakMB` 5,120·GLB 2,100,924 B·`processingMs` 는 [리허설 기록](ops/data/2026-11-25_demo-gpu-rehearsal/README.md) 에 [실험 결과]로 있다. 그 실행들의 `inferMs`(기록에는 첫 작업 8,353 만)·`convertMs`(963\~1,209, [job-runs.csv](ops/data/2026-11-25_demo-gpu-rehearsal/job-runs.csv))를 정리한 실험 기록은 [계획].

## 3. 앱 `metrics.csv` (Unity, 기록 코드 [구현됨], 측정값 [실험 결과] 8회, 나머지 [계획] PLAN 1·2단계)

위치 `Application.persistentDataPath/metrics/metrics.csv`. 한 작업당 한 줄, 헤더는 아래 순서 그대로. 기록 코드는 #1(2026-10-14)로 들어왔다(`unity/Assets/Beside/Metrics/MetricsRecorder.cs` 가 줄을 쓰고 `Job/JobManager.cs` 가 단계마다 값을 채운다, 단계마다 logcat `[BesideMetric]` JSON 한 줄도 남긴다). 실기기에서 모은 줄은 2026-11-29 기기 세션의 8회다(Samsung SM-S947N 1대, 운영 서버, `e2eMs` 중앙값 21,121 ms) **[실험 결과]** — [기기 세션 기록](ops/data/2026-11-29_device-session/README.md). 10회·기기 2종·`/admin` 올리기는 [계획].

```csv
jobId,uploadMs,waitMs,downloadMs,loadMs,e2eMs,avgFps,minFps,memMB,device
```

| 필드 | 정의 | 측정 시점 |
|---|---|---|
| `uploadMs` | POST 요청 시작 → 202 수신 | 업로드 |
| `waitMs` | 202 수신 → status 가 COMPLETED/FAILED 로 처음 관측됨 | 폴링 |
| `downloadMs` | asset GET 시작 → 파일 저장 완료 | 다운로드 |
| `loadMs` | glTFast `Load()` 시작 → 씬에 인스턴스화 완료 | 로드 |
| `e2eMs` | 사진 선택 완료(업로드 시작) → 모델이 화면에 보임 (= 위 네 값 + 폴링 간격 손실) | 전체 |
| `avgFps`, `minFps` | 모델 배치 후 30초 동안의 평균/최저 FPS | AR 배치 중 |
| `memMB` | 배치 후 `Profiler.GetTotalAllocatedMemoryLong()` 을 MB 로 | AR 배치 중 |
| `device` | `SystemInfo.deviceModel` | — |

지금 코드의 동작(정의와 다른 점, 측정표를 만들 때 주의 — 바꿀지는 Unity 담당이 정한다):

- `downloadMs`: 캐시에 유효한 GLB 가 있으면 내려받지 않고 0 이다.
- `e2eMs`: 모델 준비 뒤 **첫 AR 배치**(`objectSpawned`) 때 끝난다. 사용자가 평면을 찾고 탭하기까지 기다린 시간이 들어간다.
- `avgFps`·`minFps`·`memMB`·`device`: 배치 뒤 30초(`fpsSampleSeconds`)를 잰 다음 줄을 쓴다. 그 전에 앱이 종료되면 줄이 남지 않는다.
- 작업당 한 줄: 파일에 이미 그 jobId 의 줄이 있으면 더 쓰지 않는다(`MetricsRecorder.HasRow`, 30초 FPS 도 재지 않는다). 같은 작업을 다시 배치하거나 이어서 기다리기·retry·캐시로 다시 열어도 그렇다. 실패한 흐름은 준비 완료까지 가지 않아 줄이 없다.
- 이어서 기다리기(앱 재시작 뒤 저장된 jobId, `ResumeJob`)나 retry 로 **처음** 끝난 작업은 줄이 생긴다. 이때 `uploadMs` 는 같은 앱 실행에서 올린 작업이면 그 업로드 값(`JobManager.uploadMsByJob`), 앱 재시작 뒤면 0 이다. `e2eMs` 는 처음 업로드가 아니라 그 흐름(`Flow`)의 시작부터, `waitMs` 는 그 흐름에서 기다린 시간만 잰 값이라, 측정표의 e2e 에는 넣지 않는다([ops/RUNBOOK.md](ops/RUNBOOK.md) '기기 측정 세션' 4번). 업로드 실패 뒤 "다시 시도"는 같은 사진을 새로 올리는 새 흐름이라 보통 줄과 같다(실패한 첫 시도 시간은 빠진다).
- 2026-10-31 리뷰([review/2026-10-31-code-review.md](review/2026-10-31-code-review.md) 'Unity 트랙에 보고')의 "`uploadMs` 0 인 줄을 하나 더 쓴다"는 그 뒤 `HasRow` 로 고쳐졌다(커밋 dc33108). 2026-11-29 이 절을 코드에 맞췄다(이름·열·정의 변경 없음).

### 3.1 서버로 가져오기와 e2e 결합표 (Backend, [구현됨] 2026-10-30, `ClientMetricsApiTest`)

앱은 바꾸지 않는다. 팀원이 `adb pull /sdcard/Android/data/<패키지명>/files/metrics/metrics.csv .` 로 받은 파일을 관리 페이지 `/admin` 의 "앱 metrics.csv 올리기" 로 올린다(API `POST /api/v1/admin/client-metrics`, multipart 파트 `file`).

- 첫 줄이 위 헤더와 **정확히** 같아야 한다. 아니면 아무것도 저장하지 않고 400. 데이터 줄은 줄마다 검사해 잘못된 줄만 결과의 `errors[{line, reason}]` 에 담고(줄 번호는 헤더 = 1) 나머지는 저장한다: 칸 10개, `jobId` 는 작업 id 형식(UUID, 2026-11-21 부터 — 그 전에는 64자 이하 아무 문자열), `uploadMs, waitMs, downloadMs, loadMs, e2eMs, memMB` 는 0 이상 정수, `avgFps, minFps` 는 0 이상 소수(`.`), `device` 는 빈 칸 허용.
- CSV 내보내기(이 절·§1.1·§4.1 모두): 글자 칸이 `=` `+` `-` `@` 탭·CR 로 시작하면 앞에 작은따옴표(`'`)를 붙여 내보낸다. Excel·Google Sheets 가 수식으로 실행하지 않게 하려는 것이다(OWASP CSV Injection). 숫자 칸은 바꾸지 않는다. 가져오기는 `device` 칸 앞의 그 작은따옴표를 떼고 읽어서, 내보낸 파일을 다시 올려도 중복으로 건너뛴다.
- `(jobId, device, e2eMs)` 가 이미 저장된 행(또는 같은 파일의 앞 줄)과 같으면 중복으로 건너뛴다(`skipped`). 같은 파일을 여러 번 올려도 한 번만 들어간다. 폰마다 파일이 따로이므로 폰 여러 대의 파일을 차례로 올리면 된다.
- 저장 위치: H2 테이블 `client_metrics`(컬럼 `job_id, upload_ms, wait_ms, download_ms, load_ms, e2e_ms, avg_fps, min_fps, mem_mb, device` + `id, imported_at`). jobId 가 이 서버에 없는 작업이어도 저장한다.
- 내보내기: `GET /api/v1/admin/client-metrics?format=csv` → `client_metrics.csv`, 열은 위 헤더 그대로(다시 올려도 전부 중복으로 건너뛴다).

**e2e 결합표** — `GET /api/v1/admin/e2e?format=csv` → `e2e.csv`. 앱 측정 한 행마다 그 jobId 의 마지막 COMPLETED 실행(`job_runs`, §1.1)의 서버·추론 열을 붙인 표다. 열 이름은 이 문서의 이름 그대로이고 **겹치는 `uploadMs` 만 서버 것을 `serverUploadMs`** 로 쓴다(서버 `uploadMs` 는 §1 의 요청 도착 → 사진 저장, 앱 `uploadMs` 는 §3 의 POST 시작 → 202 수신으로 다른 값이다). 열 순서:

```csv
jobId,modelVersion,workerType,passthrough,attempt,finishedAt,uploadBytes,serverUploadMs,queuedMs,processingMs,totalMs,inferMs,gpuPeakMB,modelParams,outputVertices,outputTriangles,convertMs,glbBytes,uploadMs,waitMs,downloadMs,loadMs,e2eMs,avgFps,minFps,memMB,device
```

COMPLETED 실행이 없으면(다른 서버·프로파일의 작업, 실패한 작업) 서버·추론 열은 빈 칸이다. 기본으로 패스스루 실행의 행을 뺀다(`includePassthrough=true` 로 포함). CSV 형식(RFC 4180, null 빈 칸, CRLF)은 §1.1 과 같다.

## 4. 3D 품질 체크리스트 (사람 평가, 1~5점)

평가자 2명 이상이 독립 채점하고 평균을 쓴다. 기준 사진(입력)과 렌더(정면·측면·위) 를 나란히 놓고 채점한다. 1 = 전혀 다름, 3 = 종을 알아볼 수 있음, 5 = 그 개체로 알아볼 수 있음.

| 항목 | 이름 | 보는 것 |
|---|---|---|
| 얼굴 형태 | `faceShape` | 주둥이 길이, 이마·눈 위치, 전체 윤곽 |
| 귀 모양/위치 | `ears` | 선 귀/접힌 귀, 크기, 붙은 위치 |
| 체형 비율 | `bodyProportion` | 다리 길이, 몸통 길이/높이 비, 꼬리 |
| 털 색상 | `furColor` | 주 색상과 밝기 |
| 무늬 재현 | `pattern` | 반점·줄무늬·얼굴 마스크의 위치와 경계 |
| 텍스처 번짐/seam | `textureArtifacts` | UV 경계선, 늘어남, 뭉개짐 (5 = 결함 없음) |

실험 기록 표 예시(`generation/experiments/TEMPLATE.md` 와 같은 형식):

| 실험 | inferMs | gpuPeakMB | outputTriangles | faceShape | ears | bodyProportion | furColor | pattern | textureArtifacts |
|---|---|---|---|---|---|---|---|---|---|
| baseline | | | | | | | | | |
| 개선안 A | | | | | | | | | |

### 4.1 평가 저장과 내보내기 (Backend, [구현됨] 2026-10-30, `RatingApiTest`)

평가자는 작업 상세 웹 페이지 `/job/?id={jobId}` 에서 3D 모델을 보고, 올린 원본 사진은 따로 옆에 두고(페이지는 파일 이름·크기만 보여 준다, v1.2 에 사진 API 없음 #11) 6항목을 채점한다(평가자 이름은 브라우저 localStorage 에 기억). 저장은 API `PUT /api/v1/jobs/{jobId}/ratings/{rater}`(본문 = 위 6개 이름, 각 1~5 정수 + 선택 `comment` ≤ 500자), COMPLETED 작업만 받는다. **같은 작업·같은 평가자는 덮어쓴다** — 평가자 한 명당 작업마다 한 행이므로 "평가자 2명 이상"은 서로 다른 이름 2개 이상이다.

- 저장 위치: H2 테이블 `job_ratings`(컬럼 `job_id, rater, face_shape, ears, body_proportion, fur_color, pattern, texture_artifacts, comment, created_at, updated_at` + `id`, `(job_id, rater)` 유일).
- 작업별 평균: `GET /api/v1/jobs/{jobId}/ratings` → `items`(평가자 이름순) + `average`(6항목 평균과 `raters`). 평가가 없으면 `average = null`.
- 측정표: `GET /api/v1/admin/ratings?format=csv` → `job_ratings.csv`. 평가 한 건 = 한 행, 그 작업의 마지막 실행(§1.1 `job_runs`)의 `modelVersion`·`workerType`·`passthrough` 를 붙인다. 열 순서:

```csv
jobId,modelVersion,rater,faceShape,ears,bodyProportion,furColor,pattern,textureArtifacts,comment,updatedAt,workerType,passthrough
```

- 보고서 표(베이스라인 vs 개선안): `GET /api/v1/admin/ratings/summary` → modelVersion 별(`(none)` = 값 없음, §1.1 stats 와 같은 이름) 6항목 평균, `ratings`(평가 행 수), `raters`(서로 다른 평가자 수), `jobs`(평가된 작업 수). 평균은 **평가 행 전체의 산술 평균**이다(작업별 평균의 평균이 아님). 관리 페이지 `/admin` 의 "품질 평가 요약" 표가 이 값을 보여 준다.
- 제외 규칙: 기본으로 패스스루 실행(§1 `passthrough = TRUE`)의 평가는 측정표·요약에서 뺀다(`includePassthrough=true` 로 포함). `from`/`to` 는 평가의 `updatedAt` 기준(ISO 8601 instant, `to` 는 제외).

## 5. 운영 지표 (Micrometer/Prometheus, Backend, [구현됨] 2026-11-01)

2026-11-01 에 추가한 절이다(필드 추가라 PR 노트로 기록, 이름 변경·삭제는 계약 회의). §1~§3 이 실행·작업 한 건마다 남기는 기록이라면, 이 절은 서버가 **지금 어떤 상태인지** 보는 누적 지표다. 멘토링 보고서의 지표 5종(생성 성공률, 생성 시간 평균/p95, 대기열 길이, API 응답 시간, 에셋 다운로드 실패율)을 Prometheus·Grafana 로 보기 위해 둔다.

- **노출**: Spring Actuator 가 관리 포트 `8081`(`management.server.port`, 환경변수 `MANAGEMENT_SERVER_PORT`)의 `/actuator/prometheus` 와 `/actuator/health` 에서만 내보낸다. 공개 포트 8080(Caddy 뒤)에는 `/actuator` 가 아예 없다. compose 는 8081 을 publish 하지 않고, Prometheus 가 compose 내부망에서 `backend:8081` 을 긁는다.
- **이름**: Prometheus 이름은 Micrometer 이름의 `.` 을 `_` 로 바꾸고 카운터에는 `_total`, 시간에는 `_seconds` 를 붙인 것이다. 모든 시계열에 `env` 태그(`local` | `prod` | `loadtest`, 환경변수 `METRICS_ENV`, 기본 `local`)가 붙어 부하 시험 값이 실제 사용 값과 섞이지 않는다.
- **단위 예외**: 이 절의 시간은 Prometheus 관례대로 **초(소수)** 다(이 문서 머리의 "시간 ms 정수" 규칙의 예외). 값 자체는 §1 과 같다. 예를 들어 `beside_job_processing_seconds` 에 기록되는 값은 같은 실행의 `processingMs / 1000` 이다(둘 다 `JobRun` 한 객체에서 나온다). 보고서 표에 옮길 때는 ms 로 바꾸고 §1 이름을 쓴다.
- **정확도**: 백분위수는 아래 고정 버킷 사이를 `histogram_quantile` 이 선형 보간한 **근사값**이다. 정확한 분포와 실행별 값은 §1.1 `job_runs` 에서 SQL 로 뽑는다. 카운터는 서버를 재시작하면 0 부터 다시 센다(`rate`·`increase` 가 이를 보정한다).
- **p50·p95**: 같은 버킷 시계열에 `histogram_quantile(0.5, …)`·`(0.95, …)` 를 쓴다. API 응답은 대부분 수 ms 라 2026-11-27 에 0.005·0.01 버킷을 더했다(그 전에는 가장 작은 버킷이 0.025 라 p50 이 0\~25 ms 사이 보간값이었다) **[구현됨]**, 운영 적용 **[구현됨: 적용]** — 배포 창 3(2026-11-27 14:59\~15:02 UTC, main `e222ec1`, 운영 Prometheus 에 `le="0.005"` 버킷 확인, [기록](ops/data/2026-11-27_obs-wave3-apply/README.md)). Grafana `beside-ops` 맨 위 '응답 시간 한눈에' 줄이 API 전체 p50·p95·p99, uri 별 p50, 추론 호출 p50·p95 를 보인다.
- 부하 시험 도구(k6) 쪽 값 `load.*` 는 `bench.*` 처럼 `docs/perf` 전용이며 여기 등록하지 않는다(REVIEW_CHECKLIST 안건 #15).

### 5.1 서버 지표 (`beside.*`)

| Micrometer 이름 | Prometheus 이름 | 종류 | 태그 | 정의 | 기록하는 곳 |
|---|---|---|---|---|---|
| `beside.jobs.finished` | `beside_jobs_finished_total` | counter | `result`(`COMPLETED`\|`FAILED`), `code`(error.code, 성공이면 `none`), `worker`(`mock`\|`real`), `passthrough`(`true`\|`false`. FAILED 실행은 늘 `false`, 아래 주의) | 끝난 실행(attempt) 수. retry 마다 하나 더 | `JobMetrics`(JobFinisher 가 내는 `JobFinishedEvent`) |
| `beside.job.queued` | `beside_job_queued_seconds_{bucket,sum,count,max}` | timer | `worker`, `result`, `passthrough` | 그 실행의 §1 `queuedMs` | 같은 곳 |
| `beside.job.processing` | `beside_job_processing_seconds_*` | timer | 같음 | §1 `processingMs`. PROCESSING 없이 끝난 실행은 기록하지 않는다 | 같은 곳 |
| `beside.job.total` | `beside_job_total_seconds_*` | timer | 같음 | §1 `totalMs` | 같은 곳 |
| `beside.jobs.queue` | `beside_jobs_queue` | gauge | `state`(`pending`\|`processing`) | 지금 PENDING / PROCESSING 인 작업 수. 5초(`metrics.queue.refresh-ms`)마다 DB 에서 센 값을 들고 있어 스크레이프는 DB 를 읽지 않는다(최대 5초 묵은 값). 두 상태는 같은 갱신에서 센 값이 함께 바뀐다. 세기가 실패하면 다음 성공까지 두 값 모두 `NaN`(그래프에 빈칸, 옛 숫자를 그대로 두지 않음)이고, 실패가 시작될 때 서버 로그에 WARN 한 줄이 남는다(종료 중에는 DEBUG) | `JobQueueGauge` |
| `beside.jobs.created` | `beside_jobs_created_total` | counter | — | 접수해 워커에 넘긴 작업(v1·v0). Idempotency-Key 재요청과 종료 중 거절은 세지 않는다 | `JobServiceImpl` |
| `beside.jobs.retried` | `beside_jobs_retried_total` | counter | — | 접수해 워커에 넘긴 retry | `JobServiceImpl` |
| `beside.jobs.refused` | `beside_jobs_refused_total` | counter | `op`(`create`\|`retry`) | 대기열 상한(`admission.max-pending`)에 걸려 503 `QUEUE_FULL` 로 거절한 v1 생성·retry. 503 으로 답한 것만 센다(같은 작업의 다른 retry 때문에 409 로 바뀐 것은 세지 않음). 상한이 꺼져 있으면(기본) 늘 0. 거절마다 서버 로그에 `Queue full: refused op=… jobId=… pending=… reserved=… cap=… retryAfter=…s` 한 줄(INFO)이 남는다(거절할 때 센 PENDING 과 접수 중 요청 수, pending + reserved ≥ cap). 의도한 503 이라 §5.3 5xx 비율에서 뺀다(2026-11-21 #21 결정 D9). 부하 가드(`scripts/load/lib/guard.js`)·`collect.py` 의 `http_5xx_ratio`·Grafana `beside-ops` 의 '5xx · 4xx 비율' 도 같이 뺀다(§5.3). 부하 시험 A3 는 이 거절을 실패로 세지 않고 `load_rejectedCount` 로 따로 센다(D10). 이름을 바꾸면 그 셋도 함께 바꾼다(`scripts/load/test_collect.py` 가 이 행과 비교한다). 2026-11-21 #21 결정, `api-v1.1`(PR #19) **[구현됨]**. 운영 서버는 상한을 꺼 두므로 늘 0 이다(Unity 새 빌드 설치 뒤 켬 [계획]. 5차 부하 시험은 2026-11-21 에 N 19 를 확인했다 — PR #28, 2026-11-25 확인) | `AdmissionGate` |
| `beside.jobs.pending.stale` | `beside_jobs_pending_stale` | gauge | — | 대기열 상한이 세지 않는 오래된 PENDING 작업 수: `queuedAt` 이 `admission.stale-after-ms`(기본은 정상 작업이 PENDING 으로 기다릴 수 있는 가장 긴 시간, prod·N 19·c 1 이면 2시간 56분 — `inference.timeout-ms` 120 s 기준, D12)보다 오래된 행. 상한을 켰을 때만 1분마다 DB 에서 센다(요청이 없어도). 꺼져 있으면 늘 0. 0 보다 크면 돌릴 워커가 없는 작업이거나 설정보다 긴 대기이고, 상한은 그만큼 더 받는다(같은 검사에서 서버 로그에 WARN 한 줄). 세기가 실패하면 다음 성공까지 `NaN`. 2026-11-21 #21 결정, `api-v1.1`(PR #19) **[구현됨]** | `AdmissionGate` |
| `beside.asset.downloads` | `beside_asset_downloads_total` | counter | `outcome`(아래) | `GET /api/v1/jobs/{id}/asset` 한 번마다 하나 | `AssetDownloadMetricsFilter` |
| `beside.asset.download` | `beside_asset_download_seconds_*` | timer | `outcome` | 요청 도착 → 마지막 바이트를 쓴 때 | 같은 곳 |
| `beside.api.errors` | `beside_api_errors_total` | counter | `status`(HTTP 상태 코드), `code`(응답의 `error.code`. Spring 이 직접 답한 오류 — 잘못된 method·Content-Type 등 — 는 `FRAMEWORK`) | [구현됨] 2026-11-26. 서버가 답한 오류 응답 수. v1·v0·웹 페이지 모두 센다(v0 는 응답에 code 가 없어도 같은 code 로). 알 수 없는 경로의 404(스캐너 포함)는 `code="NOT_FOUND"` 로 따로 보인다. `QUEUE_FULL`(503)도 세므로 5xx 비율에서는 §5.3 처럼 뺀다. 연결이 끊겨 답하지 못한 다운로드와 필터가 직접 답한 오류(다른 사이트 쓰기 400 등)는 세지 않는다. HTTP 오류 코드([api/ERROR_CODES.md](api/ERROR_CODES.md))는 기동할 때 그 상태로 0 부터 있고, `FRAMEWORK` 는 첫 오류 때 생긴다. 로그: 5xx 는 ERROR(method·경로·code·requestId·스택), 4xx 는 WARN 한 줄, `QUEUE_FULL` 과 알 수 없는 경로의 404 는 DEBUG | `GlobalExceptionHandler` |
| `beside.inference.request` | `beside_inference_request_seconds_{bucket,sum,count,max}` | timer | `call`(`infer`\|`download`\|`cleanup`\|`health`), `outcome`(아래) | real 서버가 Python 추론 서비스에 보낸 HTTP 요청 한 번의 시간. 보낸 때 → 답을 다 받은 때 또는 포기한 때. `infer` = `POST /infer`·`/infer/upload`, `download` = 업로드 모드의 GLB `GET`, `cleanup` = `DELETE /artifacts/{jobId}`(다시 보낸 것도 하나씩), `health` = `GET /healthz`(15초마다). 서버 종료로 끊긴 요청은 세지 않는다. 왜: 생성 시간(`beside.job.processing`)만으로는 느린 곳이 GPU 인지 GLB 전송인지 연결인지 모른다. JDK HttpClient 라 자동 계측이 없어 직접 잰다. 16개 조합 모두 기동 때 0 으로 등록한다(mock 에도 있고 늘 0). 2026-11-26 **[구현됨]** | `InferenceClient`, `InferenceHealthMonitor`(둘 다 `InferenceMetrics` 로) |
| `beside.inference.state` | `beside_inference_state` | gauge | `state`(`UP`\|`LOADING`\|`DOWN`\|`UNKNOWN`) | 마지막 `/healthz` 판정. 지금 상태만 1, 나머지는 0. 첫 확인 전에는 `UNKNOWN` 이 1. 왜: GPU 가 꺼지거나 모델이 안 올라온 것을 작업이 실패하기 전에 대시보드에서 바로 본다(지금까지는 관리 페이지와 Discord 알림뿐). real 프로파일에만 있다. 2026-11-26 **[구현됨]** | `InferenceHealthMonitor` |
| `beside.inference.busy.seconds` | `beside_inference_busy_seconds` | gauge | — | 마지막 `/healthz` 의 `busyForMs / 1000`: GPU 에서 가장 오래 돌고 있는 실행의 나이(초). 쉬고 있으면 0. 모르면(DOWN, 이 필드가 없는 옛 서비스) `NaN`. 왜: STUCK 알림(`inference.stuck-alert-ms`, 기본 120초, 장애 훈련 FD13) 전에 실행이 길어지는 것을 본다. real 프로파일에만 있다. 2026-11-26 **[구현됨]** | `InferenceHealthMonitor` |
| `beside.jobs.upload.rejected` | `beside_jobs_upload_rejected_total` | counter | `code`(아래 12개) | `POST /api/v1/jobs` 가 업로드 자체를 거절(400·413)한 수. `QUEUE_FULL` 은 여기가 아니라 `beside.jobs.refused` 다. Idempotency-Key 재요청, 다른 사이트에서 온 쓰기 거절(`CrossSiteWriteFilter`), v0 `/api/jobs` 는 세지 않는다. 왜: 사진을 올렸는데 작업이 만들어지지 않은 사용자가 얼마나 되는지, 어떤 이유가 많은지 본다(대표 사진 검사 기준값과 앱 안내 문구를 고칠 근거). 12개 모두 기동 때 0. 2026-11-26 **[구현됨]** Caddy 의 `request_body max_size 25MB` 를 넘는 본문은 Spring 에 오기 전에 413 으로 끝나 세지 않는다(필요하면 Loki 의 Caddy 접근 로그로 센다). | `JobServiceImpl`(검증·대표 사진 검사), `UploadRejectionCounter`(컨트롤러 전에 나는 413·`photos` 파트 없음·깨진 multipart) |
| `beside.share.created` | `beside_share_created_total` | counter | — | 만든 공유 링크 수(`POST /api/v1/jobs/{id}/shares` 의 201). 왜: 제품 퍼널의 '공유' 단계. 2026-11-26 **[구현됨]** | `ShareService` |
| `beside.share.views` | `beside_share_views_total` | counter | `outcome`(`ok`\|`not_found`\|`expired`\|`revoked`) | 공유 뷰어가 링크를 연 수(`GET /api/v1/shares/{token}` 한 번에 하나). 응답은 모두 404 `SHARE_NOT_FOUND` 로 같지만 여기서는 이유를 나눈다: `revoked` 취소된 링크(만료됐어도), `expired` 만료된 링크, `not_found` 없거나 형식이 틀린 토큰, 작업·파일이 없어진 링크. 토큰은 태그에 넣지 않는다. GLB 받기(`/asset`)·취소(`DELETE`)·서버 오류(500)는 세지 않는다. 왜: 공유한 링크가 실제로 열리는지, 유효 기간(기본 7일)이 짧지 않은지 본다. 네 값 모두 기동 때 0. 2026-11-26 **[구현됨]** 작업을 지우면 그 링크는 먼저 취소되므로(`JobDeletionService`) 지운 작업의 링크는 `revoked` 로 센다. | `ShareService.view` |

`beside.asset.downloads` 의 `outcome`:

| 값 | 뜻 |
|---|---|
| `ok` | 2xx 이고 `Content-Length` 만큼 모두 연결에 넘김 |
| `client_abort` | 쓰는 중 연결이 끊김(IOException, 마지막 flush 실패) 또는 `Content-Length` 보다 적게 씀 — 앱이 화면을 떠났거나 네트워크가 끊긴 경우. 서버 로그에는 ERROR 대신 DEBUG 한 줄만 남는다 |
| `not_found` | 404 (`JOB_NOT_FOUND`, `ASSET_NOT_FOUND`) |
| `not_completed` | 409 (`JOB_NOT_COMPLETED`, 완료 전에 받으려 함) |
| `error` | 5xx, 처리 중 예외, 그 밖의 상태(400 잘못된 variant) |

바이트는 서버가 Tomcat 에 넘긴 기준이다. 마지막 바이트까지 소켓 버퍼에 넘긴 뒤 클라이언트가 떠나면 `ok` 로 남는다. 다섯 값은 기동할 때 0 으로 등록되고, `beside_jobs_created_total`·`beside_jobs_retried_total`·`beside_jobs_queue` 와 `beside_jobs_refused_total` 의 `op` 두 값, `beside_jobs_pending_stale` 도 처음부터 있다. `beside_inference_request_seconds` 16개, `beside_jobs_upload_rejected_total` 12개, `beside_share_created_total`, `beside_share_views_total` 4개도 처음부터 있다(real 은 `beside_inference_state` 4개와 `beside_inference_busy_seconds` 도). `beside_jobs_finished_total` 과 작업 타이머는 해당 태그 조합의 첫 실행이 끝날 때 생긴다.

`beside.inference.request` 의 `outcome` (HTTP 요청 기준이다. 작업 결과는 `beside_jobs_finished_total`, healthz 판정은 `beside_inference_state` 로 본다):

| 값 | 뜻 |
|---|---|
| `ok` | 기대한 상태 코드로 답했다: `infer`·`download`·`health` 는 200, `cleanup` 은 2xx. 본문이 쓸 만한지는 보지 않는다(200 인데 `glbPath` 가 없으면 작업은 `CONVERSION_FAILED`, healthz 본문이 JSON 이 아니면 `DOWN`) |
| `error` | 다른 상태 코드로 답했다(401·403·4xx·5xx), 또는 이 서버 쪽 오류(GLB 를 디스크에 못 씀, FD4) |
| `timeout` | 시간 안에 답이 끝나지 않았다: `inference.timeout-ms`(infer·download), GLB 데이터가 `inference.download-idle-ms` 동안 없음, cleanup 10초, health 2초 |
| `unavailable` | 답이 없었다: 연결 거절, 연결 5초(health 2초) 초과, 답 없이 끊긴 연결, 또는 요청 중 `/healthz` 의 `instanceId` 가 바뀌어 포기(FD16b) |

`infer` 의 `error`·`timeout`·`unavailable` 은 작업 코드 `INFERENCE_FAILED`·`INFERENCE_TIMEOUT`·`INFERENCE_UNAVAILABLE` 과 거의 맞지만 같지는 않다. 401·403·501~504 응답은 작업 코드로는 `INFERENCE_UNAVAILABLE` 이고 여기서는 `error` 다(서비스가 답은 했다).

`beside.jobs.upload.rejected` 의 `code`(docs/api/ERROR_CODES.md 와 같은 이름): `INVALID_REQUEST`(빈 파일, 깨진 multipart, 128자 넘는 Idempotency-Key), `NO_PHOTOS`(`photos` 파트 없음 포함), `TOO_MANY_PHOTOS`, `UNSUPPORTED_IMAGE_TYPE`, `PAYLOAD_TOO_LARGE`, 대표 사진 검사 7개 `UNREADABLE_IMAGE`·`IMAGE_TOO_SMALL`·`NO_ANIMAL_DETECTED`·`TOO_MANY_ANIMALS`·`ANIMAL_TOO_SMALL`·`IMAGE_TOO_DARK`·`IMAGE_TOO_BLURRY`(검사가 켜진 real·prod 에서만 0 이 아니다). 업로드 시도는 `beside_jobs_created_total + beside_jobs_upload_rejected_total + beside_jobs_refused_total{op="create"}` 로 본다(`created` 에는 v0 도 들어 있다).

추론 서비스에 보내는 작업별 요청(`infer`·`download`·`cleanup`)에는 `X-Request-Id: {jobId}-{attempt}` 헤더가 붙는다(attempt 를 모르는 호출은 `{jobId}` 만). 본문은 바뀌지 않는다. 추론 서비스 로그와 이 서버 로그를 이 값으로 잇는다(Python 쪽은 서비스 줄마다 `rid=` 로 남긴다, 2026-11-26 **[구현됨: 적용]**, 같은 날 Pod 작업 1건으로 확인. 이 서버의 작업 실행 줄에는 `requestId` 가 없고 `jobId`·`attempt` 필드가 따로 있다). `health` 에는 붙지 않는다. 같은 요청들은 작업 실행 트레이스(`beside.job.run`, Grafana Tempo)의 client span 이기도 하고 W3C `traceparent` 를 함께 보낸다(2026-11-26 **[구현됨: 적용]**, 작업 1건의 Pod 요청 줄과 Tempo 트레이스로 확인, [CONTRACT.md](CONTRACT.md) §6). 2026-11-27 부터(코드 **[구현됨]**, 운영 적용 **[구현됨: 적용]** — 배포 창 3, main `e222ec1`) 작업 실행은 따로 된 트레이스가 아니라 그 실행을 시작한 요청(업로드·retry)의 트레이스 안에 있다: 서버 요청 span(`http post /api/v1/jobs`) 아래에 `beside.upload.check`·`beside.upload.save`, 워커를 기다린 시간 `beside.job.dispatch-wait`, 그리고 `beside.job.run`(태그 `beside.request_id`)이 형제로 붙는다. 앱이 `traceparent`(trace id = 흐름의 `X-Request-Id`)를 보내면 그 trace id 를 그대로 쓰므로 앱 흐름 id·업로드·작업 실행·추론 서비스 호출이 한 trace 다(앱은 span 을 보내지 않아 Tempo 에는 '부모 없음'으로 보이는 것이 정상). 앱이 flags `00` 을 보냈거나 서버가 재시작해 시작 요청을 모르는 실행은 예전처럼 따로 된 트레이스(링크 + `beside.dispatched.trace_id`)다. client span 에는 응답 `metrics` 의 `inferMs`·`convertMs`·`gpuPeakMB` 가 있으면 태그로 붙는다. 로컬 mock 에서 앱 흐름 id 가 업로드·작업 줄의 trace 로 이어진 기록: [ops/data/2026-11-27_obs-wave3-local](ops/data/2026-11-27_obs-wave3-local/README.md) **[실험 결과]**. 운영에서 작업 1건이 backend·추론 서비스 span 21개의 trace 하나로 들어온 기록(E4)과 기기 작업의 `requestId` = `traceId`(E2): [ops/data/2026-11-27_obs-wave3-apply](ops/data/2026-11-27_obs-wave3-apply/README.md) **[실험 결과]**. 트레이스는 span 만 남기고 지표를 더하지 않는다: 시간은 이 절의 타이머와 같은 것이다.

버킷(SLO, 초): 작업 타이머 1, 5, 10, 30, 60, 120, 300, 600, 1800(앱은 600초에 포기하고, real,prod 의 오프라인 대기는 최대 1800초). 에셋 다운로드 0.1, 0.25, 0.5, 1, 2.5, 3, 5, 6, 10, 30, 60(부하 합격 기준 3초·6초 포함). API 응답 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30(0.005·0.01 은 2026-11-27 p50 을 위해 추가). 추론 요청 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60, 120, 300, 600(health 는 수십 ms, A40 한 실행은 8.7초, `inference.timeout-ms` 는 real 120초).

주의: 재시작으로 끊긴 실행(`code="INTERNAL_ERROR"`, §1 주의)도 `FAILED` 로 세어지고 시간에는 서버가 꺼져 있던 시간이 들어간다. 패스스루 실행은 `passthrough="true"` 로 거른다. Mock 실행은 `worker="mock"` 이다. 단, `passthrough="true"` 가 붙는 것은 **성공한** 패스스루 실행뿐이다. 추론 서비스의 실패 응답에는 패스스루 여부가 없어서 백엔드는 스텁(패스스루)의 실패와 모델의 실패를 구별하지 못하고, FAILED 실행은 늘 `passthrough="false"` 로 남는다(§1 `passthrough` 가 null → 태그 `false`). 그래서 `passthrough="false"` 로 거른 성공률은 스텁의 성공만 빼고 스텁의 실패는 남긴다. 이 성공률은 추론 서비스가 실제 모델을 돌리는 동안에만 맞다(§5.3 아래).

### 5.2 내장 지표 (Spring Boot / Micrometer)

| Prometheus 이름 | 보는 것 |
|---|---|
| `http_server_requests_seconds_{bucket,sum,count,max}` (`uri`, `method`, `status`, `outcome`, `exception`) | API 응답 시간. `uri` 는 경로 템플릿(예 `/api/v1/jobs/{jobId}`)이라 jobId 마다 시계열이 생기지 않는다. 에셋 경로의 시간에는 본문 전송 시간도 들어간다 |
| `jvm_memory_used_bytes`, `jvm_memory_usage_after_gc_percent`(`area="heap"`, `pool="long-lived"`), `jvm_gc_pause_seconds_*`, `jvm_gc_memory_allocated_bytes_total` | 힙, GC. `jvm_memory_usage_after_gc_percent` 는 마지막 GC 뒤 long-lived 풀(G1 Old Gen) 사용/최대이고 이름과 달리 0~1 이다. 부하 합격 기준 'GC 뒤 힙 < 75 %' 는 이 값이다. `jvm_memory_used_bytes` 는 Eden 을 포함한 순간값이라 그 기준에 쓰지 않는다 |
| `process_cpu_usage`, `system_cpu_usage` | CPU |
| `tomcat_threads_busy_threads`, `tomcat_threads_config_max_threads` | 요청 스레드 포화(`server.tomcat.mbeanregistry.enabled=true` 가 필요해 켜 둠) |
| `hikaricp_connections_active`, `hikaricp_connections_pending`, `hikaricp_connections_acquire_seconds_*` | DB 커넥션 풀 |
| `executor_active_threads`, `executor_queued_tasks` (`name="applicationTaskExecutor"`) | 워커가 쓰는 `@Async` 풀 |
| `disk_free_bytes` | 저장소 디스크 여유 |
| `up{job="loki"}`, `up{job="alloy"}`, `up{job="tempo"}` | (2026-11-27, Prometheus 가 스스로 만드는 값) 로그·트레이스 수집기가 살아 있는지. 0 이 5분 이어지면 알림(`deploy/monitoring/grafana/provisioning/alerting/rules.yml`). Alloy 가 Loki 에 못 쓴 줄은 `loki_write_dropped_entries_total`(Alloy 자체 지표) |

### 5.3 멘토 지표 5종 → PromQL

예시는 `env="prod"` 기준이다. 부하 시험은 `env="loadtest"` 로 바꾼다. 범위(`[1h]`, `[15m]`)는 대시보드 기간에 맞춘다.

| 멘토 지표 | PromQL |
|---|---|
| 생성 성공률 | `sum(increase(beside_jobs_finished_total{env="prod",passthrough="false",result="COMPLETED"}[1h])) / sum(increase(beside_jobs_finished_total{env="prod",passthrough="false",code!="CANCELED"}[1h]))` (추론 서비스가 실제 모델일 때만 맞다, 사용자 취소는 분모에서 뺀다, 표 아래 주의) · 실패 코드별 `sum by (code) (increase(beside_jobs_finished_total{env="prod",result="FAILED"}[1h]))` |
| 생성 시간 평균 | `sum(rate(beside_job_processing_seconds_sum{env="prod",result="COMPLETED",passthrough="false"}[15m])) / sum(rate(beside_job_processing_seconds_count{env="prod",result="COMPLETED",passthrough="false"}[15m]))` |
| 생성 시간 p95 | `histogram_quantile(0.95, sum by (le) (rate(beside_job_processing_seconds_bucket{env="prod",result="COMPLETED",passthrough="false"}[15m])))` · 앱이 느끼는 시간은 `beside_job_total_seconds_bucket`, 대기만은 `beside_job_queued_seconds_bucket`(GPU 증설 기준 'p95 queuedMs > 60초') |
| 대기열 길이 | `beside_jobs_queue{env="prod",state="pending"}` · 10분 최대 `max_over_time(beside_jobs_queue{env="prod",state="pending"}[10m])` · 들어온 양 대 끝난 양 `sum(rate(beside_jobs_created_total{env="prod"}[5m]))` 대 `sum(rate(beside_jobs_finished_total{env="prod"}[5m]))` |
| API 응답 시간 | `histogram_quantile(0.95, sum by (le, uri) (rate(http_server_requests_seconds_bucket{env="prod",uri=~"/api/v1/.*"}[5m])))` · 5xx 비율 `sum(rate(http_server_requests_seconds_count{env="prod",status=~"5.."}[5m])) / sum(rate(http_server_requests_seconds_count{env="prod"}[5m]))` · 큐 상한의 의도한 503 `QUEUE_FULL` 을 뺀 5xx 비율(2026-11-21 #21 결정 D9: 5xx 비율은 이 식으로 본다) `clamp_min(sum(rate(http_server_requests_seconds_count{env="prod",status=~"5.."}[5m])) - (sum(rate(beside_jobs_refused_total{env="prod"}[5m])) or vector(0)), 0) / sum(rate(http_server_requests_seconds_count{env="prod"}[5m]))`(카운터가 없는 서버는 0 을 뺀다. 0 아래 자르기는 거절이 503 기록보다 먼저 세어져서) |
| 에셋 다운로드 실패율 | `sum(increase(beside_asset_downloads_total{env="prod",outcome=~"client_abort\|error"}[1h])) / sum(increase(beside_asset_downloads_total{env="prod",outcome=~"ok\|client_abort\|error"}[1h]))` · `not_found`·`not_completed` 는 따로 본다(완료 전 요청·잘못된 id 는 서버 실패가 아니다. 다만 완료된 작업의 파일이 없어진 `ASSET_NOT_FOUND` 도 `not_found` 에 들어가므로 0 이 아니면 로그를 확인한다) |

주의(생성 성공률): FAILED 실행은 늘 `passthrough="false"` 로 세어진다(§5.1 주의, 백엔드는 스텁의 실패와 모델의 실패를 구별하지 못한다). 그래서 위의 `passthrough="false"` 식, 그리고 Grafana `beside-ops` 성공률 패널의 B 계열 `성공률 (패스스루 제외)` 는 추론 서비스가 **실제 모델**을 돌리는 동안에만 맞다. 패스스루 스텁으로 돌리는 부하 시험(G·F 계열)에서는 분자에서 스텁의 성공이 모두 빠지고 분모에는 스텁의 실패만 남아, 성공률이 0 이 되거나(실패가 있을 때) 값이 없다(실패가 없을 때). 이때는 거르지 않은 성공률 `sum(increase(beside_jobs_finished_total{env="loadtest",result="COMPLETED"}[1h])) / sum(increase(beside_jobs_finished_total{env="loadtest",code!="CANCELED"}[1h]))`(같은 패널의 A 계열 `성공률`)이나 `scripts/load/collect.py` 가 모은 값을 쓴다.

주의(취소): 사용자가 대기 중에 취소한 실행(API v1.2 `POST /cancel`)도 `beside_jobs_finished_total{result="FAILED",code="CANCELED"}` 로 세어진다. 성공률의 **분모에서는 `code!="CANCELED"` 로 뺀다**(§1.1 제외 규칙·관리 API stats 의 `canceled` 와 같은 규칙. Grafana `beside-ops` 성공률 패널 세 식도 같다). 라벨 이름과 값은 그대로다. 실패 코드별 식에는 `CANCELED` 도 한 줄로 나온다.

표 안의 `\|` 는 표 구분자를 피하려고 쓴 것이고, PromQL 에는 `|` 로 쓴다.

확인 범위 **[구현됨]**: §5.1 의 이름·태그·버킷, 관리 포트 분리(공개 포트 `/actuator*` 404), 실제 Tomcat 연결을 RST 로 끊은 다운로드의 `client_abort` 는 backend 테스트(`ObservabilityEndpointTest`, `JobMetricsTest`, `OperationalMetricsFlowTest`, `AssetDownloadMetricsFilterTest`, `RealJobWorkerTest` 의 패스스루)로 확인했다. §5.2 중 스크레이프에 있는지 테스트가 보는 것은 `http_server_requests_seconds_bucket`(SLO 버킷·`env`), `jvm_memory_used_bytes`, `jvm_gc_memory_allocated_bytes_total`, `process_cpu_usage`, `tomcat_threads_busy_threads`, `hikaricp_connections`, `executor_active_threads`, `disk_free_bytes` 이고 나머지는 Spring Boot 3.2 기본 이름이다. **[계획]**: 위 PromQL 을 실제 Grafana 화면에서 확인하는 것. 운영 Prometheus 에 비슷한 질의(창·`worker` 조건이 조금 다름)를 넣어 본 값은 [2026-11-25 리허설](ops/data/2026-11-25_demo-gpu-rehearsal/README.md) 'Prometheus' 절에, VM 에서 잰 값은 부하 시험 1~5차([perf/load/](perf/load/))에 있다 **[실험 결과]**.

2026-11-26 에 더한 이름(추론 요청·GPU 상태·업로드 거절·공유)은 `InferenceClientTest`(헤더·call·outcome), `InferenceHealthMonitorTest`(게이지·health), `ProductMetricsTest`, `ProductFunnelMetricsTest`(API 로 거절 코드·공유 결과), `JobV1PhotoCheckTest`(대표 사진 검사 7개 코드), `ObservabilityEndpointTest`(스크레이프에 0 으로 있음, 실제 Tomcat 의 413) 로 확인했다 **[구현됨]**. Grafana `beside-ops` 에 'GPU·추론' 줄(상태·바쁜 시간·요청 p95·실패)과 '제품 퍼널(서버)' 줄(퍼널·거절 코드·거절률·공유)을 더했다. 이 JSON 은 운영 VM 에 들어갔다(배포 창 1, 2026-11-25 17:16~17:21 UTC, main `d5f4a32`). 실제 Grafana 화면에서 확인한 것은 아직 없다 **[계획]**.

## 6. 제품 이벤트 (앱·공유 뷰어 → 서버, Backend·Unity, [구현됨] 2026-11-26, 서버 배포 [구현됨: 적용] 배포 창 1·3, 기기 확인 [실험 결과] 2026-11-27)

2026-11-26 에 추가한 절이다(안건 #24, [api/REVIEW_CHECKLIST.md](api/REVIEW_CHECKLIST.md)). §1~§5 가 서버·GPU 가 **어떻게 돌았는지**(개발자 로그·운영 지표)라면, 이 절은 사용자가 **무엇을 보고 눌렀는지**(클릭·노출 로그, 제품 지표)다. 멘토 피드백(2026-11-25)대로 앱이 서버로 보내고 관리 페이지에서 본다. 앱의 `metrics.csv`(§3)는 그대로이고 이 절과 섞지 않는다.

- **보내는 곳**: Unity 앱(`unity/Assets/Beside/Metrics/ProductEvents.cs`, platform `android` — 에디터 Play 도 `android`)과 공유 뷰어(`/s/{token}`, `backend/.../static/share.js`, platform `web`)가 `POST /api/v1/events`(openapi `recordEvents`)로 1~50개씩 묶어 보낸다.
- **이름 변경·삭제**는 계약 회의 결정(이 문서 머리의 규칙). 이벤트·속성 **추가**는 PR 노트로 하고 서버 목록(`ProductEventCatalog`)·openapi `ProductEvent` enum·이 표를 함께 바꾼다(서버가 모르는 이름은 버리므로 앱만 바꾸면 저장되지 않는다).

### 6.1 이벤트와 속성

공통 필드: `name`, `at`(클라이언트 시각, ISO 8601), `seq`(세션 안 0 부터 1씩), `jobId`(관계된 작업이 있을 때, UUID), `screen`(이벤트가 일어난 화면: `home` `confirm` `progress` `preview` `ar` `error` `settings` `library` `camera` — Unity `DesignedUIController.Page` 이름의 소문자, `library`·`camera` 는 2026-11-27 추가 — 와 웹 `share`). 묶음 공통: `installId`, `sessionId`, `appVersion`, `platform`. 속성(`props`)은 아래 값만 저장하고 그 밖의 키·값은 서버가 버린다.

| 이름 | 언제 (어디서) | props | 왜 (무엇을 알려 주나) |
|---|---|---|---|
| `screen_view` | 화면이 바뀔 때(같은 화면을 잇달아 부르면 한 번). 앱 `DesignedUIController.Show`, 웹은 공유 뷰어를 열 때 | 없음 — 보여 준 화면은 `screen`(이 이름에서는 꼭 있어야 함) | 노출: 어느 화면까지 오는지, 퍼널의 시작(`home`)과 AR 진입(`ar`). 웹 `share` 는 공유 링크가 실제로 열린 수 |
| `photos_selected` | 갤러리에서 고르기를 닫을 때·화면 촬영 뒤 | `source`(`gallery`\|`camera`), `count`(0~10, 10 = 10장 이상, 0 = 고르지 않고 닫음) | 사진 고르기에서 떠나는 비율(0장), 몇 장을 고르는지(1장만 쓰는지) |
| `generate_tap` | "이 사진으로 만들기"(`new`), 홈의 이어보기 카드(`resume`), 실패 화면 "다시 시도"(`retry`) | `mode`(`new`\|`resume`\|`retry`), `photoCount`(0~10) | 확인 화면에서 생성까지 가는 전환, 실패 뒤 다시 시도하는 비율 |
| `job_cancel_tap` | 만드는 중 화면의 "취소" | `stage`(`uploading`\|`queued`\|`processing`\|`downloading`\|`loading`), `elapsedSec`(0~86400, 작업 경과 초) | 기다리다 포기하는 단계와 시간 — 대기열(`queued`)·생성 시간 개선의 근거 |
| `job_failed_shown` | 실패 화면을 띄울 때(JobManager `JobFailed`) | `code`([api/ERROR_CODES.md](api/ERROR_CODES.md) 의 코드 또는 앱 코드 `NETWORK_ERROR` `BAD_RESPONSE` `DOWNLOAD_FAILED` `FILE_CORRUPT` `LOAD_FAILED` `WAIT_TIMEOUT`), `retryable`(bool) | 사용자가 실제로 본 실패 이유의 분포(서버 실패율 §5 와 달리 앱 쪽 실패·사진 검사 거절도 들어감) |
| `model_ready` | 모델을 받아 미리보기를 띄울 때(JobManager `ModelReady`) | `cached`(bool, 앱 캐시에서 읽음), `loadMs`(0\~3600000), `waitMs`(0\~3600000, 상태 폴링 시간) | 생성이 끝까지 간 세션 수, 앱 쪽 로딩 시간(§3 `loadMs`·`waitMs` 와 같은 값, 서버로 바로 옴) |
| `fur_toggle` | 미리보기의 털 표현 버튼 | `on`(bool, 누른 뒤 상태) | 털 표현을 끄는 비율 — 셸 털의 비용(FPS) 대비 쓰임 |
| `ar_issue_shown` | AR 안내가 바뀔 때(`ARGuidance.GuidanceChanged`, None 제외) | `issue`(`CameraDenied`\|`Unsupported`\|`NeedsInstall`\|`SessionError`\|`NoPlane`) | AR 에서 막히는 이유(권한 거부·미지원 기기·바닥 인식 실패) |
| `model_placed` | AR 배치마다(2026-11-27 부터 모든 배치: 다시 배치·저장한 강아지 포함. 앱은 spawner `objectSpawned` 로 받는다. 그 전 앱은 작업의 첫 배치만 `JobManager.ModelPlaced`) | `method`(`tap`\|`center`, "화면 가운데에 바로 놓기"), `secSinceArEnter`(0~86400, AR 화면에 들어온 뒤 초), `again`(bool, 같은 모델의 두 번째 배치부터 true, 앱 세션 안), `source`(`job`\|`library` — 작업 결과 또는 저장한 강아지. 시험용 GLB 주소로 띄운 모델은 없음, 옛 앱도 없음 = 작업으로 셈) | 퍼널의 끝(§6.2 는 `source` 가 `library` 가 아닌 것만, 불러오기 퍼널은 `library`). 바닥 탭과 가운데 버튼 중 무엇으로 놓는지, 놓기까지 걸린 시간, 다시 놓는 비율 |
| `animation_play` | 앱 "상호작용 > 앉아"(2026-12-01부터, 그 전의 동작 칩은 없어짐)·키보드 1~5(`PetAnimationPlayer.ClipStarted`), 웹은 공유 뷰어의 동작 칩. 바닥 탭으로 걸어가기(`PetWalker`, 2026-11-30)는 `PlayOn` 으로 틀어 세지 않는다. 부르기·쓰다듬기·이동·엎드리기(2026-12-01)도 세지 않는다(새 이벤트 `interaction` 은 서버 재배포가 필요해 발표 뒤 [계획]) | `clip`(`Walk`\|`Sit`\|`TailWag`\|`HeadTilt`\|`Idle`) | 리깅·애니메이션 기능을 실제로 쓰는지, 어떤 동작이 인기인지 |
| `photo_saved` | (앱은 2026-11-27 부터 보내지 않는다: AR 의 "사진 찍기" 타일이 "불러오기"로 바뀜. 이름은 남긴다) AR 화면의 "사진 찍기"가 저장을 마쳤을 때 | 없음 | 결과를 남길 만큼 만족했는지(공유의 대리 지표) |
| `start_over` | "다른 사진으로 다시 만들기"·"새로 만들기"·"다른 사진 고르기" | `from`(`preview`\|`ar`\|`error`) | 결과가 마음에 들지 않아 다시 만드는 비율과 그 위치 |
| `app_error` | (2026-11-27) 앱이 잡은 예외·오류 로그(`AppErrorReporter`, `Application.logMessageReceivedThreaded` 의 Exception·Error·Assert, `[BesideMetric]`·`[BesideEvent]` 줄 제외). 세션당 20건, 같은 `sig` 3건까지 | `kind`(`exception`\|`error`\|`assert`), `sig`(0~2147483647: 오류 종류·첫 스택 줄의 FNV-1a 해시. **메시지 원문은 보내지 않는다** — 원인은 기기 logcat 의 `[BesideEvent] app_error sig=…` 줄과 맞춰 찾는다) | 사용자가 겪은 앱 쪽 오류 수와 종류(작업 실패는 `job_failed_shown` 이 따로 센다), 이탈 사유(§6.2) |
| `saved_dog_open` | (2026-11-27) 저장한 강아지(폰 안 보관함, 최대 5마리)를 열 때. 성공은 미리보기로 넘어가기 전에 보내 `screen=library`, 파일 읽기·GLB 열기 실패도 보낸다 | `ok`(bool), `from`(`home`\|`ar`, 보관함을 연 화면), `count`(0\~50, 저장한 강아지 수), `ageDays`(0\~3650, 저장한 뒤 지난 날), `loadMs`(0\~600000) | 저장한 강아지 불러오기를 실제로 쓰는지·실패하는지(불러오기 퍼널), 여는 데 걸린 시간 |
| `saved_dog_change` | (2026-11-27) 보관함이 바뀔 때 | `action`(`saved` 자동 저장 \| `replaced` 꽉 찬 보관함에서 하나 지우고 새 강아지 저장 — 이때 `deleted` 는 보내지 않음 \| `skipped` 꽉 찼을 때 저장하지 않음 \| `edited` 이름·키·메모 수정 \| `deleted` 삭제), `count`(0~50, 바뀐 뒤 수) | 보관함 5마리가 모자란지(`replaced`·`skipped`), 정보를 고쳐 쓰는지 |

### 6.2 세션 퍼널 (`GET /api/v1/admin/funnel`, 관리 페이지 '세션 퍼널')

`receivedAt` 이 `[from, to)` 인 이벤트를 `sessionId` 로 묶어 새로 만들기 흐름 여섯 단계를 센다: `home`(screen_view `screen=home`) → `photos_selected`(`count` 가 0 이 아닌 것) → `generate_tap` → `model_ready` → `ar`(screen_view `screen=ar`) → `model_placed`(`source` 가 `library` 가 아닌 것 — 2026-11-27 부터 `model_placed` 가 모든 배치라, 저장한 강아지를 놓은 것은 아래 불러오기 퍼널로 뺀다. `source` 가 없는 옛 앱의 배치는 여기 든다). 세션마다 단계 시각은 앞 단계 시각 이후(같은 세션 안에서 `at`, 같으면 `seq` 순)에 처음 나온 그 이벤트의 `at` 이고, 앞 단계에 이르지 못한 세션은 뒤 단계에 세지 않는다(이어보기처럼 단계를 건너뛴 세션은 빠진다). 값: `sessions`(그 단계에 이른 세션 수), `conversionPct`(첫 단계 대비 %), `fromPrevPct`(바로 앞 단계 대비 %), `medianSecondsFromPrev`(앞 단계에서 걸린 초의 중앙값, nearest-rank — 관리 stats 의 백분위와 같은 방식), `droppedSessions`(2026-11-27, 앞 단계에 이르렀지만 이 단계에 이르지 못한 세션 수, 첫 단계 0). 단계 사이 시간은 같은 기기의 시계끼리 뺀 값이라 기기 시계가 틀려도 영향이 적다.

2026-11-27 추가 **[구현됨]** (`ProductEventsAdminApiTest`, 관리 페이지 '세션 퍼널' 아래 표), 운영 적용 **[구현됨: 적용]** — 배포 창 3(2026-11-27, main `e222ec1`). 기기(SM-S947N)에서 보낸 이벤트로 두 퍼널·작업 완료율을 운영 관리 API 에서 본 기록은 E2 **[실험 결과]** — [기록](ops/data/2026-11-27_obs-wave3-apply/README.md):

- **이탈 분석**(`lastScreens`·`dropReasons`): 첫 단계(home)에 이르렀지만 마지막 단계에 이르지 못한 세션 중, 그 세션의 마지막 이벤트(`receivedAt`)가 `to` 와 지금 중 이른 때(`to` 가 없으면 지금)보다 30분 넘게 앞인 세션만 본다(아직 쓰는 중일 수 있는 세션은 뺀다). `lastScreens` = 그 세션의 마지막 `screen_view` 화면별 세션 수(이탈 직전 화면). `dropReasons` = 그 세션에 있었던 이유 이벤트의 (이름, 속성, 값)별 세션 수: `job_cancel_tap.stage`, `job_failed_shown.code`, `photos_selected` `count=0`(사진을 고르지 않고 닫음), `app_error.kind`. 한 세션이 여러 줄에 들어갈 수 있다. 둘 다 세션 수가 많은 순.
- **불러오기 퍼널**(`librarySteps`, 저장한 강아지): `home` → `library`(screen_view `screen=library`) → `saved_dog_open`(`ok=true`) → `ar` → `model_placed`(`source=library`). 세는 법은 위와 같다.
- **작업 완료율**(`jobs`, 서버 기준): `createdAt` 이 `[from, to)` 인 작업을 **지금 상태**로 센다. `canceled` = FAILED 중 `error.code` CANCELED, `failed` = 그 밖의 FAILED, `inProgress` = PENDING·PROCESSING, `completionPct` = completed ÷ (created − canceled). retry 한 작업은 마지막 상태 하나로 센다 — 실행(attempt)마다 세는 관리 stats 의 `successRate`·§5.3 생성 성공률과 다르다. 펫과 함께 지운 작업은 빠진다.

### 6.3 개인정보 규칙

- 보내지 않는다: IP 주소(서버도 이 표에 저장하지 않는다), 사진·파일 이름, 서버 주소(`baseUrl`), 공유 링크 토큰·주소, 기기 ID·광고 ID, 사람이 쓴 글(펫 이름·메모·서버 주소 입력 등).
- `props` 는 위 표의 enum·정수·불리언만 저장한다. 표에 없는 키, 범위 밖 값, 문자열이 enum 이 아닌 값은 서버가 버린다(이벤트는 남기고 `beside_app_events_dropped_total{reason="bad_prop"}` 로 센다). 이벤트·묶음의 다른 필드는 읽지 않는다.
- `installId` 는 앱이 처음 켤 때 만든 난수 UUID(PlayerPrefs `beside.installId`, 웹은 `localStorage` 의 `beside.installId`)다. 앱을 지우면 새로 만든다. `sessionId` 는 앱 실행(웹은 페이지 열기)마다 새 UUID다. `appVersion` 은 `[0-9A-Za-z._+-]` 1~32자만 받는다.
- 서버 로그에는 묶음마다 INFO 한 줄(받은 수·버린 수·platform·appVersion)만 남기고 `installId`·`sessionId` 는 쓰지 않는다.

### 6.4 전송·저장·보존

- **묶음**: 1~50개, 본문 32 KB 이하(넘으면 413), 형식이 틀린 묶음은 400 이고 아무것도 저장하지 않는다. 묶음 안의 잘못된 이벤트는 그것만 버리고 202 의 `dropped` 로 센다. 같은 `sessionId`·`seq` 는 한 번만 저장한다(앱이 응답을 못 받고 다시 보낸 묶음).
- **요청 수 상한**: 서버 전체 토큰 버킷(초당 50 묶음, 순간 100 묶음)을 넘은 묶음은 저장하지 않고 202 `accepted 0` 을 돌려준다(새 상태 코드를 만들지 않으려고). 그 이벤트는 `reason="rate_limited"` 로 센다.
- **앱**: 이벤트를 메모리 큐와 `persistentDataPath/metrics/events.jsonl`(오프라인 보관, 최대 500줄, 넘으면 오래된 것부터 버림)에 함께 넣고, 30초마다·20개가 쌓이면·앱이 백그라운드로 갈 때(`OnApplicationPause(true)`) 보낸다. 서버 주소·헤더는 작업 요청과 같다(`BesideApiClient`, `X-Request-Id`). 2xx 면 지우고, 4xx 면 그 묶음을 버리고, 연결 오류·5xx 면 남겨 5·10·20초 뒤 세 번까지 다시 보낸 뒤 30초 주기로 돌아간다. UI 를 막지 않는다. 끄는 법: 씬에 `ProductEvents` 컴포넌트를 두면 Inspector 의 `Send Events` 를 끌 수 있고, 없으면 자동으로 생긴다(`RuntimeInitializeOnLoadMethod`), 빌드에서 아예 빼려면 Scripting Define Symbol `BESIDE_NO_PRODUCT_EVENTS`. logcat 검색어 `BesideEvent`.
- **웹(공유 뷰어)**: 같은 출처로 `fetch(keepalive)` 한 번에 하나씩 보낸다. 실패해도 다시 보내지 않는다. 토큰·주소를 넣지 않는다(`share-viewer.test.cjs` 가 확인).
- **서버 저장**: H2 `product_events`(insert 만, `ProductEventRow`): `id, received_at, install_id, session_id, app_version, platform, name, event_at`(= `at`, 이름이 SQL 예약어와 겹치지 않게)`, seq, job_id, screen, props_json, env`. `env` 는 `management.metrics.tags.env`(§5 와 같은 `local`\|`prod`\|`loadtest`). 작업 삭제(`JobDeletionService`)는 이 표를 건드리지 않는다(측정).
- **보존**: 30일. #23 자동 삭제를 구현할 때까지는 손으로 지운다 — 서버를 멈추고 H2 Shell 로 `DELETE FROM product_events WHERE received_at < DATEADD('DAY', -30, CURRENT_TIMESTAMP);` (운영 VM 절차는 #23 구현 때 정한다) **[계획]**.
- **내보내기**: `GET /api/v1/admin/events?format=csv&from=&to=`(`product_events.csv`, 열 `receivedAt, env, platform, appVersion, installId, sessionId, seq, at, name, screen, jobId, props` — props 는 JSON 글), 관리 페이지 `/admin` 의 '세션 퍼널' 표와 CSV 버튼.

### 6.5 서버 지표 (§5 와 같은 규칙: 관리 포트, `env` 태그)

| Micrometer 이름 | Prometheus 이름 | 종류 | 태그 | 정의 |
|---|---|---|---|---|
| `beside.app.events` | `beside_app_events_total` | counter | `name`(§6.1 의 15개, 2026-11-27 에 12 → 15), `platform`(`android`\|`web`) | 저장한 이벤트 수. 기동할 때 30개 조합(15 × 2)을 0 으로 등록한다 |
| `beside.app.events.dropped` | `beside_app_events_dropped_total` | counter | `reason`(`unknown_name`\|`invalid`\|`duplicate`\|`rate_limited`\|`bad_prop`) | 버린 이벤트 수(`bad_prop` 만 이벤트가 아니라 버린 속성·필드 수). 기동할 때 0 으로 등록. 400·413 으로 거절한 묶음은 여기 세지 않는다(§5.2 `http_server_requests` 의 `uri="/api/v1/events"`) |

예: 하루 화면별 노출은 카운터에 화면 태그가 없으므로 `GET /api/v1/admin/events` 로, 이름별 흐름은 `sum by (name) (increase(beside_app_events_total{env="prod"}[1d]))`, 생성 탭 대비 모델 준비(이벤트 수 비율, 세션 퍼널의 근사) `sum(increase(beside_app_events_total{env="prod",name="model_ready"}[1d])) / sum(increase(beside_app_events_total{env="prod",name="generate_tap"}[1d]))`. 2026-11-27 부터 `model_placed` 는 모든 배치(다시 배치·저장한 강아지 포함)라 '생성 탭 대비 첫 배치' 비율에 쓰지 않는다(Grafana `beside-ops` 패널 45 도 같은 이유로 바꿨다). 정확한 세션 퍼널·이탈·작업 완료율은 §6.2 API 다.

확인 범위 **[구현됨]**(브랜치 `w7/product-events`): 수집·검사·중복·지표·내보내기·퍼널은 backend 테스트(`ProductEventsApiTest`, `ProductEventsRateLimitTest`, `ProductEventsAdminApiTest`, `ProductEventMetersTest`, 계약 `JobV1ContractTest`), 공유 뷰어 신호는 `share-viewer.test.cjs`, 관리 페이지 문구는 `admin-measurement.test.cjs`, Caddy 경로는 `deploy/test_caddy_routes.sh`(CI), Unity 는 Roslyn 컴파일만. main 병합(PR #34 `d5f4a32`)과 운영 VM 배포(배포 창 1, 2026-11-25 17:16~17:21 UTC)는 끝났다 **[구현됨: 적용]**. 2026-11-27 추가분(이벤트 3개·화면 2개·`model_placed` 의 `again`·`source`·이탈·불러오기 퍼널·작업 완료율)은 같은 시험(새 단언 포함)과 Unity batchmode 컴파일로 확인했고 **[구현됨]**, PR #42 로 main(`e222ec1`)에 들어가 배포 창 3(2026-11-27)에 운영 VM 에 적용했다 **[구현됨: 적용]**. 로컬 mock 에 앱처럼 보낸 묶음 15개가 모두 저장되고 두 퍼널이 끝 단계까지 센 기록은 [ops/data/2026-11-27_obs-wave3-local](ops/data/2026-11-27_obs-wave3-local/README.md) **[실험 결과]**. 기기(SM-S947N, main `e222ec1` 로 만든 APK)에서 보낸 이벤트 43건(dropped 0)과 운영 관리 API 의 이벤트·두 퍼널·작업 완료율은 2026-11-27 E2 **[실험 결과]** — [ops/data/2026-11-27_obs-wave3-apply](ops/data/2026-11-27_obs-wave3-apply/README.md). **[계획]**: 실사용에서 쌓인 이벤트·퍼널 수치, `app_error` 의 기기 확인(E2 에서는 0건), Grafana `beside-ops` '앱 이벤트' 줄의 화면 확인, 30일 자동 삭제(#23).
