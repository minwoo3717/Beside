# backend — Spring Boot 3.2 / Java 17

Beside 의 공개 API 서버. 트랙 규칙과 명령 요약은 [CLAUDE.md](CLAUDE.md), 계약은 [docs/api/openapi.yaml](../docs/api/openapi.yaml).

프로젝트·패키지 이름(`mock-backend`, `com.example.mockbackend`, 메인 클래스 `MockBackendApplication`)은 초기 Mock 서버 시절 이름이다. 지금은 mock·real 워커를 모두 가진 공개 API 서버이고, 운영 VM 은 `real,prod` 로 돈다([deploy/docker-compose.yml](../deploy/docker-compose.yml)). 스크립트·시험·측정 원본 로그가 이 이름을 쓰므로 바꾸지 않았다.

- **[구현됨]** API v1 `/api/v1` (Unity 가 보는 계약), API v0 `/api/jobs` (동결, 리포 안 사용처 없음 — 제거 대기), 브라우저 Mock UI(v1 사용), Mock 워커(`PENDING → PROCESSING → COMPLETED | FAILED`, retry), 대기 순번·예상 시간(`JobResponse.queue`·`estimate`)과 PENDING 취소(`POST /cancel` → `CANCELED`), 공유 링크·보관함·관리 화면·품질 평가(API v1.2, 아래 표), 계약 테스트(openapi.yaml ↔ springdoc), 프로파일 `mock | real`, H2 파일 DB(작업·Idempotency-Key 를 재시작 후에도 보존), 서버 측정 로그 `storage/events.jsonl` 과 실행별 측정 테이블 `job_runs`(서버 타이밍 + `/infer` 수치 + 패스스루·모델 버전, 측정표는 SQL 로), real 워커(Python `/infer` 호출·순차 처리·결과 GLB 저장 — 가짜 추론 서버 테스트와 FastAPI 스텁 패스스루로 확인), 디스크를 공유하지 않는 배치용 업로드 전송 모드(`inference.transfer=upload`, `X-Inference-Token` — 2026-10-30, 같은 PC 패스스루로 연동 확인), 운영 지표(Actuator·Prometheus, 관리 포트 8081 전용 — 2026-11-01, 아래 '운영 지표').
- **[구현됨]** VM ↔ GPU 분리 배치(업로드 모드): 운영 VM 의 backend 는 `real,prod` + `INFERENCE_TRANSFER=upload` 로 돌고, 추론 서비스는 Runpod Pod 에 있다(Tailscale). 2026-11-17 공개 주소 → VM → Runpod Pod 전체 흐름을 확인했다([deploy/README.md](../deploy/README.md) '상태').
- **[실험 결과]** 실제 AnimalLift 모델로 돌린 E2E: 2026-11-17 Runpod A40 Pod 에서 실제 모델로 3건 성공(모델 4~6 s, 전체 12~16 s) — [exp-01](../generation/experiments/2026-11-17_exp-01_baseline-runpod.md). 2026-11-18 2차 부하 시험에서 `dog.jpg` 539건을 더했다([vm-2nd](../docs/perf/load/2026-11-18_vm-2nd.md)).
- **[계획]** 사람 품질 6항목 채점(exp-01 의 품질 점수 칸은 [계획]).
- **알려진 한계**: `storage/results/sample-dog.glb`(mock 프로파일의 샘플 결과)는 **0바이트** 자리표시 파일이다. 그래서 mock 흐름의 v1 `asset.bytes` 는 0 이고, 이 파일로는 Unity 로드를 확인할 수 없다. 실제 GLB 는 real 프로파일에서 추론 서비스가 만든다. 운영 이미지는 `storage/` 를 넣지 않는다(`.dockerignore`).

## 실행

Java 17 환경에서 `backend` 폴더의 PowerShell 로 실행한다.

```powershell
.\gradlew.bat clean build
.\gradlew.bat bootRun                                            # profile mock (기본)
.\gradlew.bat bootRun --args="--spring.profiles.active=real"      # real: Python 추론 서비스 필요 (아래 '프로파일 real')
```

`Started MockBackendApplication` 이후:

| 주소 | 내용 |
|---|---|
| http://localhost:8080/ | 브라우저 Mock UI (v1 사용) |
| http://localhost:8080/swagger-ui/index.html | v1 스펙 브라우저 (springdoc) |
| http://localhost:8080/v3/api-docs | 생성된 OpenAPI JSON (계약 테스트가 openapi.yaml 과 비교) |
| http://localhost:8080/api/v1/healthz | `{ "status": "ok", "profile": "mock", "workerType": "mock" }` |
| http://localhost:8081/actuator/prometheus | 운영 지표(관리 포트 전용, 아래 '운영 지표'). `/actuator/health` 도 같은 포트 |
| http://localhost:8080/h2-console | DB 보기 (mock·real 모두, 이 PC 에서 직접 연 요청만 — 폰용 터널(cloudflared·ngrok)이나 프록시를 거친 요청은 `H2ConsoleGuardFilter` 가 404). JDBC URL `jdbc:h2:file:./storage/db/beside-mock` 또는 `beside-real`, 사용자 `sa`, 비밀번호 빈칸. 측정표 내보내기는 아래 '측정 내보내기' |
| http://localhost:8080/admin | 운영 대시보드: 상태별 작업 수·대기열·GPU·디스크 카드, 최근 작업(작업 id → 작업 상세), 모델 버전별 통계, 측정표 CSV 받기, 품질 평가 요약·평가 CSV, 앱 `metrics.csv` 올리기·e2e 결합표 CSV. 5초마다 갱신(탭을 숨기면 멈춤). 디스크 카드는 `storage.root.dir`(기본 `storage`)가 있는 파일시스템. 배포에서는 Caddy Basic 인증 뒤 |
| http://localhost:8080/job/?id=<jobId> | 작업 상세: 상태·타이밍·시도·modelVersion, 입력 사진의 이름·크기와 3D 모델(model-viewer)(사진 자체는 v1.2 에 보여 주는 API 가 없음), 품질 6항목 평가(평가자 이름은 브라우저 localStorage), 공유 링크 만들기·복사·QR. 실패 작업은 `error.code`·문구·개발자 message. 배포에서는 Caddy Basic 인증 뒤 |

기존 서버가 실행 중이면 해당 터미널에서 `Ctrl+C` 로 종료한 뒤 다시 실행한다. `bootRun` 이 EXECUTING 상태로 유지되는 것은 서버가 실행 중이라는 뜻이다.

## API v1 요약

| 메서드·경로 | 응답 | 비고 |
|---|---|---|
| `POST /api/v1/jobs` (multipart `photos` 1~10장, jpeg/png/webp, 장당 ≤5MB, 전체 ≤20MB, 헤더 `Idempotency-Key` 선택) | 202 + `Location` + `{ jobId }` | 400 `NO_PHOTOS`/`TOO_MANY_PHOTOS`/`UNSUPPORTED_IMAGE_TYPE`/`INVALID_REQUEST`, 413, 503 `QUEUE_FULL`(상한을 켠 경우). 펫은 받지 않는다(새 작업은 미분류, 보관함은 `PUT /jobs/{id}/pet`). prod 만 파일 시그니처도 검사(`upload.verify-magic`), real·prod 는 대표 사진 검사 400 코드 7개(ERROR_CODES '프로파일 차이') |
| `GET /api/v1/jobs/{id}` | 200 `JobResponse` | 404 `JOB_NOT_FOUND` |
| `GET /api/v1/jobs/{id}/asset?variant=base` | 200 `model/gltf-binary`, `Content-Disposition: attachment` | 409 `JOB_NOT_COMPLETED`, 404 `ASSET_NOT_FOUND`(GLB 파일 없음), 400 `INVALID_REQUEST`(base 가 아닌 variant. `hair` 는 2026-11-21 에 계약에서 뺐고 작업 상태와 상관없이 400) |
| `POST /api/v1/jobs/{id}/retry` | 202 + `{ jobId }` | FAILED 만, 그 외 409 `JOB_NOT_FAILED` |
| `POST /api/v1/jobs/{id}/cancel` | 200 `JobResponse`(FAILED, `error.code=CANCELED`) | PENDING 만, 그 외(PROCESSING 포함) 409 `JOB_NOT_PENDING` |
| `POST /api/v1/jobs/{id}/shares` (선택 쿼리 `?ttlDays=` 1~30, 기본 `share.ttl-days`=7) | 201 `{ token, url: /s/{token}, expiresAt }` | 공유 링크(v1.2, 웹 작업 상세만 씀, 배포에서는 Caddy Basic 인증). 완료 작업만: 409 `JOB_NOT_COMPLETED`, 404 `JOB_NOT_FOUND`/`ASSET_NOT_FOUND`, 400 `INVALID_REQUEST`(ttlDays 범위, 작업당 살아 있는 링크 20개 초과) |
| `DELETE /api/v1/jobs/{id}/shares` | 200 `{ revoked }` | 작업의 살아 있는 공유 링크를 토큰 없이 모두 끊는다(v1.2). 404 `JOB_NOT_FOUND`. 배포에서는 Caddy Basic 인증 |
| `GET /api/v1/shares/{token}`, `GET /api/v1/shares/{token}/asset` | 200 `ShareInfo` / GLB | 공개(웹 뷰어 `/s/{token}`). 없는·만료·취소 토큰은 404 `SHARE_NOT_FOUND`(작업 id 없음) |
| `DELETE /api/v1/shares/{token}` | 204 | 공유 취소. 배포에서는 Caddy Basic 인증 |
| `GET /api/v1/jobs?limit=&cursor=` | 200 `{ items, nextCursor }` | 개발·디버그용, 최신순 |
| `GET /api/v1/healthz` | 200 `{ status, profile, workerType }` | `profile` 은 활성 프로파일을 쉼표로 이은 값(공개 서버는 `real,prod`) |
| `GET /api/v1/admin/overview` | 200 `AdminOverview` (상태별 수, 대기열, 디스크, `inference` — real 은 GPU 상태, mock 은 null) | 관리용, 앱은 쓰지 않음. 배포에서는 Caddy Basic 인증 |
| `GET /api/v1/admin/runs?format=json\|csv&from=&to=&modelVersion=&includePassthrough=&workerType=` | 200 `AdminRun[]` 또는 `text/csv`(`job_runs.csv`) | 측정표(METRICS §1.1). 400 `INVALID_REQUEST` |
| `GET /api/v1/admin/stats?from=&to=&includePassthrough=` | 200 `AdminStats` (modelVersion × workerType, p50/p95 nearest-rank) | 400 `INVALID_REQUEST` |
| `GET /api/v1/admin/jobs?limit=` | 200 `AdminJobList` (최신순, 마지막 실행의 modelVersion) | 400 `INVALID_REQUEST` |
| `GET /api/v1/admin/jobs/{id}` | 200 `AdminJobSummary` (작업 하나, 작업 상세 페이지용) | 404 `JOB_NOT_FOUND` |
| `GET /api/v1/jobs/{id}/ratings` | 200 `JobRatingList` (평가자 이름순 + 6항목 평균, 없으면 `average: null`) | 404 `JOB_NOT_FOUND`. 배포에서는 Caddy Basic 인증 |
| `PUT /api/v1/jobs/{id}/ratings/{rater}` (JSON: METRICS §4 6항목 각 1~5 정수, `comment` ≤500자) | 200 `JobRating` | 같은 평가자는 덮어쓰기. 400 `INVALID_REQUEST`, 404, 409 `JOB_NOT_COMPLETED` |
| `GET /api/v1/admin/ratings?format=json\|csv&from=&to=&includePassthrough=` | 200 `AdminRating[]` 또는 `text/csv`(`job_ratings.csv`) | 평가 측정표(METRICS §4.1), 마지막 실행의 modelVersion 포함 |
| `GET /api/v1/admin/ratings/summary?from=&to=&includePassthrough=` | 200 `AdminRatingSummary` (modelVersion 별 6항목 평균·평가·평가자·작업 수) | 400 `INVALID_REQUEST` |
| `POST /api/v1/admin/client-metrics` (multipart `file` = 앱 `metrics.csv`) | 200 `{ imported, skipped, errors[{line, reason}] }` | 헤더가 METRICS §3 과 다르면 400. (jobId, device, e2eMs) 중복은 건너뜀 |
| `GET /api/v1/admin/client-metrics?format=json\|csv` | 200 `AdminClientMetric[]` 또는 `text/csv`(`client_metrics.csv`) | 열 = 앱 metrics.csv 헤더 |
| `GET /api/v1/admin/e2e?format=json\|csv&includePassthrough=` | 200 `AdminE2eRow[]` 또는 `text/csv`(`e2e.csv`) | 앱 측정 + 그 작업의 마지막 COMPLETED 실행(서버 uploadMs 는 `serverUploadMs`, METRICS §3.1) |
| `POST /api/v1/events` (JSON `ProductEventBatch`, 이벤트 1~50개, 본문 ≤32 KB) | 202 `{ accepted, dropped }` | 제품 이벤트 수집(tag events, 공개 — 앱·공유 뷰어, 2026-11-26 안건 #24, openapi 의 '다음 태그 전 추가'). 묶음 오류 400 `INVALID_REQUEST`, 큰 본문 413 `PAYLOAD_TOO_LARGE`. 잘못된 이벤트·속성은 버리고 `dropped` 로 센다. 서버 전체 요청 수 상한을 넘으면 202 `accepted 0`([docs/METRICS.md](../docs/METRICS.md) §6) |
| `GET /api/v1/admin/events?format=json\|csv&from=&to=` | 200 `AdminProductEvent[]` 또는 `text/csv`(`product_events.csv`) | 제품 이벤트 내보내기(from·to 는 receivedAt 기준). 400 `INVALID_REQUEST` |
| `GET /api/v1/admin/funnel?from=&to=` | 200 `AdminFunnel` | 세션 퍼널(home → photos_selected → generate_tap → model_ready → ar → model_placed): 단계별 세션 수·전환율·단계 사이 시간. 400 `INVALID_REQUEST` |
| `POST /api/v1/pets` `{ name, species?, note? }` | 201 + `Location` + `PetResponse` | 보관함(tag pets, 웹 전용). name 1~40자·species `DOG\|CAT\|OTHER`(기본 DOG)·note ≤500자, 어기면 400 `INVALID_REQUEST` |
| `GET /api/v1/pets` | 200 `{ items: PetResponse[] }` (추가한 순서, `jobCount`·`coverJobId`·`latestJobAt`) | |
| `GET /api/v1/pets/{petId}` | 200 `PetDetailResponse` (+ `jobs` 최신순 JobResponse, `modelVersions`) | 404 `PET_NOT_FOUND` |
| `PATCH /api/v1/pets/{petId}` `{ name?, species?, note?, coverJobId? }` | 200 `PetResponse` (보낸 필드만, null 은 note·coverJobId 지우기) | coverJobId 는 이 펫의 COMPLETED 작업만, 아니면 400 |
| `DELETE /api/v1/pets/{petId}?withJobs=` | 204 (기본: 작업은 미분류로, `withJobs=true`: 작업도 삭제) | 409 `JOB_IN_PROGRESS`(진행 중 작업이 있으면 아무것도 지우지 않음) |
| `PUT /api/v1/jobs/{id}/pet` `{ petId \| null }` | 200 `JobResponse` | 없는 펫·petId 필드 없음 400, 없는 작업 404 |

API v1.2(2026-11-21 #11)는 검토 브랜치의 `DELETE /api/v1/jobs/{id}`·`GET /api/v1/jobs/{id}/thumbnail`·`GET /api/v1/jobs/{id}/photos/{index}` 를 받지 않았다. 끝난 작업은 펫 삭제(`withJobs=true`)로만 지운다(사진·결과 폴더 삭제, 공유 링크 취소, Idempotency-Key 삭제, `job_runs`·평가는 남김).

오류는 `{ "error": { "code", "message", "jobId?" } }` 봉투, 코드와 앱 표시 문구는 [docs/api/ERROR_CODES.md](../docs/api/ERROR_CODES.md). `JobResponse` 는 서버 경로를 노출하지 않는다(`asset.url` 은 `/api/v1/jobs/{id}/asset?variant=base` 상대 경로).

```powershell
curl.exe -i -F "photos=@C:\photos\dog1.jpg" -F "photos=@C:\photos\dog2.jpg" http://localhost:8080/api/v1/jobs
curl.exe -i http://localhost:8080/api/v1/jobs/<jobId>
curl.exe -i -o model.glb "http://localhost:8080/api/v1/jobs/<jobId>/asset?variant=base"
curl.exe -i -X POST http://localhost:8080/api/v1/jobs/<jobId>/retry
curl.exe -i -X POST http://localhost:8080/api/v1/jobs/<jobId>/cancel
..\scripts\e2e_mock.ps1        # 위 흐름을 한 번에
```

### Mock 워커 동작 (profile `mock`)

- 접수 후 `mock.worker.pending-ms`(기본 2000) 동안 PENDING(progress 0.0) → `mock.worker.processing-ms`(기본 3000) 동안 PROCESSING(progress 0.5) → COMPLETED(progress 1.0, `asset` = `storage.result.sample`).
- **실패 재현**: 업로드 파일명에 `fail` 이 들어가면 FAILED, `error.code = INFERENCE_FAILED`. Unity 의 실패 UI 와 retry 흐름을 Mock 으로 테스트하기 위한 장치다. 토큰은 `mock.worker.fail-when-filename-contains`, 빈 값이면 비활성. 같은 사진으로 retry 하면 다시 실패한다(결정적).
- `Idempotency-Key` 는 DB(`idempotency_keys`)에 저장돼 재시작 후에도 같은 키 → 같은 jobId 가 유지된다.

### 프로파일 `real` (Python 추론 서비스 호출)

`RealJobWorker` 가 [내부 계약 v0](../generation/inference_service/README.md) 대로 `POST {inference.base-url}/infer` 를 부른다 **[구현됨]**(2026-10-04, PLAN 4단계 선행). AnimalLift 모델 연결은 #1(2026-10-14)로 추론 서비스에 들어갔다. 실제 모델로 돌린 기록은 [exp-01](../generation/experiments/2026-11-17_exp-01_baseline-runpod.md)(2026-11-17, Runpod A40) **[실험 결과]** 이다. 아래 이 PC 절차는 GPU 없이 하는 패스스루 연동 확인이다.

1. 추론 슬롯을 기다린다. `inference.max-concurrency`(기본 1 = GPU 1장)건만 동시에 `/infer` 를 부르고, 나머지 작업은 PENDING 으로 기다린다(`queuedMs` = 대기열 시간).
2. PROCESSING(progress `null` — 추론 서비스가 진행률을 주지 않는다) → `{ jobId, imagePaths(절대 경로), options.hair=false }` 전송. `options.hair` 는 내부 `/infer` 계약의 필드로 늘 false 다(공개 API 의 hair variant 는 2026-11-21 에 뺐다, REVIEW_CHECKLIST #4).
3. 돌아온 `glbPath` 가 glTF 2.0 바이너리인지 헤더만 확인하고 `storage/results/{jobId}/base.glb` 로 복사 → COMPLETED. 전체 검증(gltf-validator·상한)은 변환기 몫이다([GLB_SPEC](../docs/asset/GLB_SPEC.md)).

| 상황 | `error.code` |
|---|---|
| 오류 본문 `detail.code` 가 Job 실패 코드 | 그 코드 |
| 그 밖의 HTTP 401·403(토큰 누락·불일치) / 501~504 / 그 밖 4xx·500 | `INFERENCE_UNAVAILABLE` / `INFERENCE_UNAVAILABLE` / `INFERENCE_FAILED` |
| 연결 거부·끊김·5초 안에 연결 못 함 | `INFERENCE_UNAVAILABLE` |
| `inference.timeout-ms`(기본 120000, 2026-11-21 전에는 600000) 안에 답 없음 | `INFERENCE_TIMEOUT` |
| 200 인데 `glbPath` 없음·파일 없음·GLB 아님 | `CONVERSION_FAILED` |
| 업로드 모드: 200 인데 `glbUrl` 없음, GLB 다운로드가 200 아님·연결 실패·시간 초과 | `CONVERSION_FAILED` |
| 서버 종료로 끊김, 예기치 못한 오류 | `INTERNAL_ERROR` |

`error.message` 에는 서버 경로·내부 주소·추론 서비스의 원문 메시지를 넣지 않는다. 자세한 원인은 서버 로그의 `stage=FAILED` 줄에 있다.

GPU 없이 이 PC 에서 시험하기(패스스루). 8080 에 mock 서버가 떠 있으면 먼저 끈다.

```powershell
# 터미널 1 — 추론 서비스 스텁: 모델 대신 샘플 GLB 경로를 돌려준다
cd generation\inference_service
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:BESIDE_SAMPLE_GLB = 'C:\path\to\valid.glb'     # 유효한 glTF 2.0 .glb. 0바이트 sample-dog.glb 는 CONVERSION_FAILED
.\.venv\Scripts\python -m uvicorn app:app --port 8001

# 터미널 2 — Spring real
cd backend
.\gradlew.bat bootRun --args="--spring.profiles.active=real"

# 터미널 3 — 리포 루트
.\scripts\e2e_mock.ps1        # healthz workerType=real → PROCESSING → COMPLETED → GLB 다운로드
```

패스스루로 끝난 실행도 `events.jsonl` 과 `job_runs` 에 `workerType=real`, `COMPLETED` 로 남는다. 모델이 돌지 않았으므로 측정이 아니다(서버 로그에 jobId 마다 WARN). `passthrough=true` 로 기록되므로 측정표에서는 이 값으로 거른다.

### 업로드 모드 (Spring 과 추론 서비스가 디스크를 공유하지 않을 때)

결정(2026-10-30 제안, 2026-11-21 확정, REVIEW_CHECKLIST #6 (b)): Spring 은 클라우드 VM, 추론 서비스는 원격 GPU(운영은 Runpod Pod, 대안은 팀원 GPU PC — Tailscale 사설망). 경로 모드(위)는 그대로 두고 `inference.transfer=upload` 로 고른다 **[구현됨]**. 계약은 [inference_service/README.md](../generation/inference_service/README.md) '전송 모드', [docs/CONTRACT.md](../docs/CONTRACT.md) §6.1.

1. `POST {inference.base-url}/infer/upload` — multipart `request`(JSON `{jobId, options.hair=false}`) + `photos`(저장한 사진 파일, 업로드 원래 파일명, 확장자로 Content-Type).
2. 응답은 경로 모드와 같은 필드 + `glbUrl`(서비스 기준 상대 경로). Spring 은 `inference.base-url` 뒤에 붙여 GET 하고 `storage/tmp/{jobId}/base.glb` 에 받는다. 절대 URL 은 받지 않는다(그 호스트로 토큰이 가지 않도록).
3. 경로 모드와 같은 GLB 헤더 확인 → `storage/results/{jobId}/base.glb` 복사 → COMPLETED.
4. 성공·실패 모두 실행이 끝나면 임시 파일을 지우고 `DELETE /artifacts/{jobId}` 로 GPU PC 의 작업 폴더(업로드 사진·결과)를 지운다. 응답 없이 연결 오류가 나면 한 번 더 보낸다(서비스가 유휴 연결을 막 닫은 경우, 2026-11-18 부하 시험에서 539건 중 1건). 시간 초과(연결 5 s·응답 10 s)는 다시 보내지 않는다: 경로나 서비스가 멈춘 것이고, 워커는 정리를 마친 뒤에 GPU 슬롯을 놓으므로 두 번 기다리면 다음 작업이 그만큼 늦어진다. 그래도 실패하면 서버 로그에 WARN 만 남고 작업 결과는 그대로다.

| 설정 (`application-real.properties`) | 기본 | 설명 |
|---|---|---|
| `inference.transfer` | `path` | `path` 또는 `upload`. 다른 값이면 기동 실패 |
| `inference.token` | 빈 값 | 비어 있지 않으면 두 모드 모두 `X-Inference-Token` 헤더로 보낸다. 서비스의 `BESIDE_INFERENCE_TOKEN` 과 같아야 한다(다르면 401 → `INFERENCE_UNAVAILABLE`). 파일에 적지 말고 환경변수 `INFERENCE_TOKEN` 으로 준다 |
| `storage.tmp.dir` | `storage/tmp` | 업로드 모드에서 내려받은 GLB 가 복사 전까지 머무는 곳 |
| `inference.stuck-alert-ms` | `120000` | 추론 서비스 `/healthz` 의 `busyForMs`(GPU 에서 도는 가장 오래된 실행의 나이)가 이 값을 넘으면 Discord(`notify.webhook-url`)에 한 번, 내려오면 한 번 알린다. `tokenOk=false`(토큰 불일치)와 `loadError`(모델 불러오기 실패, FD18 — 메시지에는 예외 이름만)도 같은 방식으로 알린다. 0 이면 멈춤 알림 끔(다른 두 알림은 그대로). 작업 처리(UP 판정)는 바뀌지 않는다 (2026-11-20, `InferenceHealthMonitorTest`·`InferenceAlertIntegrationTest`) |

이 PC 에서 패스스루로 시험. 2026-10-30 에 같은 설정을 `java -jar`(bootJar)·포트 18001/18081·토큰은 환경변수 `INFERENCE_TOKEN` 으로 돌려 `e2e_mock.ps1` COMPLETED, GPU 쪽 작업 폴더와 Spring `storage/tmp` 가 비는 것까지 확인했다:

```powershell
# 터미널 1 — 추론 서비스: 패스스루 + 토큰
cd generation\inference_service
$env:BESIDE_SAMPLE_GLB = 'C:\path\to\valid.glb'; $env:BESIDE_INFERENCE_TOKEN = 'dev-secret'
.\.venv\Scripts\python -m uvicorn app:app --host 127.0.0.1 --port 8001

# 터미널 2 — Spring real, 업로드 모드
cd backend
$env:INFERENCE_TOKEN = 'dev-secret'
.\gradlew.bat bootRun --args="--spring.profiles.active=real --inference.transfer=upload"

# 터미널 3 — 리포 루트
.\scripts\e2e_mock.ps1        # PROCESSING → COMPLETED → GLB 다운로드. 추론 서비스 로그에 POST /infer/upload → GET /artifacts/… → DELETE
```

### 대표 사진 검사·전처리 (2026-11, real·prod 기본 켬)

발표에서 약속한 백엔드 이미지 전처리다. 계약은 [docs/api/ERROR_CODES.md](../docs/api/ERROR_CODES.md) '대표 사진 검사', 측정은 METRICS §1 의 `checkMs`·`checkResult`·`preprocessMs`·`preprocessResult`·`preprocessVersion`, 첫 측정은 [docs/preprocess/2026-11-05_photo-check.md](../docs/preprocess/2026-11-05_photo-check.md).

- **업로드 검사(202 전)**: 첫 장을 디코딩(EXIF 반영)한 뒤 해상도·개/고양이 0마리·2마리 이상·동물 크기·밝기·선명도 순으로 보고 처음 걸린 이유로 400. 기준값은 `application.properties` 의 `preprocess.check.*`(제안값).
- **크롭·배경 제거(202 뒤)**: real 워커가 추론 슬롯을 잡기 전에 개를 여백 15% 로 자르고 U2Net 으로 배경을 지워 정사각 투명 PNG(`storage/preprocessed/`)를 만들어 `/infer` 의 첫 사진으로 보낸다. 실패하면 원본.
- **모델**: 리포에 없다. `.\scripts\fetch_models.ps1 -Target C:\beside\models`(OneDrive 밖) 후 `$env:PREPROCESS_MODELSDIR = 'C:\beside\models'`. 출처·해시는 [models/README.md](models/README.md). 켠 상태로 모델이 없으면 real 이 시작하지 않는다.
- **Windows JDK**: Red Hat OpenJDK 17 은 오래된 msvcp140.dll(14.29)을 실어 ONNX Runtime 을 쓸 수 없다(서버가 그 이유로 시작을 거부). Microsoft Build of OpenJDK 17 처럼 14.40 이상을 가진 JDK 로 실행한다: `$env:JAVA_HOME = 'C:\Users\<you>\.jdks\ms-17.0.17'`. 리눅스(VM·Docker·CI)는 해당 없음.
- **끄기**: `--preprocess.check.enabled=false --preprocess.cutout.enabled=false`(환경변수 `PREPROCESS_CHECK_ENABLED`·`PREPROCESS_CUTOUT_ENABLED`, `scripts/run_real.ps1 -NoPreprocess`). 패스스루 시험의 1×1 시험 사진은 검사에 걸리므로 끄거나 실제 개 사진을 쓴다.
- **3D 비교 실험**: 원본 = `--preprocess.cutout.enabled=false`, 크롭+패딩 = `--preprocess.cutout.background=keep`, 크롭+배경 제거 = 기본. `job_runs` 의 `preprocessResult`·`preprocessVersion` 으로 나눈다(METRICS §1.1).
- **폴더 일괄 도구**: `.\gradlew.bat preprocessBatch --args="--in <사진 폴더> --out <폴더> [--set preprocess.check.min-sharpness=80]"` — 서버와 같은 설정으로 사진마다 원본·감지 박스·크롭+패딩·배경 제거·흰 배경 합성·지금/새 모델 입력과 `report.csv`·`index.html`·`settings.txt` 를 만든다. 발표용 전/후 비교와 기준값 조정에 쓴다.

### GPU PC 에 real 배치 (실제 모델 E2E, PLAN 3단계 10-20 주 선행)

> 2026-10 초기 방식이다(#6 (a), GPU PC 한 대). 지금 운영은 VM + Runpod Pod, 업로드 모드다(2026-11-21 #6 (b) 확정) — [deploy/README.md](../deploy/README.md). 이 절은 같은 PC 에서 개발·대안으로 띄울 때의 절차로 남긴다.

결정(2026-10-05): Spring 과 Python 추론 서비스를 **팀원 GPU PC 한 대**에 함께 띄운다(공유 파일시스템 가정 그대로, [REVIEW_CHECKLIST](../docs/api/REVIEW_CHECKLIST.md) #6 (a)). 폰과 다른 PC 는 그 PC 의 IP 로 붙는다.

준비(한 번):

1. Java 17, Git. 리포를 **ASCII·공백 없는 경로**에 클론한다(예 `C:\beside\Beside`, AnimalLift 는 `C:\beside\AnimalLift` — [ANIMALLIFT_SETUP.md](../generation/inference_service/ANIMALLIFT_SETUP.md) 와 같은 배치). OneDrive 의 `바탕 화면` 같은 한글·공백 경로는 모델 쪽 이미지 로더(cv2 등)가 업로드 사진을 못 읽어 `INFERENCE_FAILED` 가 날 수 있다.
2. 추론 서비스 환경: `cd generation\inference_service; python -m venv .venv; .\.venv\Scripts\python -m pip install -r requirements.txt`. AnimalLift 를 쓸 때는 추론 서비스를 AnimalLift conda env 안에서 띄운다(같은 프로세스에서 모델을 불러온다 — [ANIMALLIFT_SETUP.md](../generation/inference_service/ANIMALLIFT_SETUP.md)).
3. 방화벽 8080 인바운드 허용(관리자 PowerShell): `netsh advfirewall firewall add rule name="Beside 8080" dir=in action=allow protocol=TCP localport=8080`. 8001 은 열지 않는다(추론 서비스는 127.0.0.1 전용).

실행(세션마다): 리포 루트에서 `.\scripts\run_real.ps1` — 추론 서비스와 Spring real 이 새 창 두 개로 뜨고, 두 healthz 가 응답하면 폰에서 쓸 IP 를 출력한다. 모델이 아직 없으면 `-SampleGlb <유효한 .glb>` 로 패스스루(연동 확인용, 측정 아님). 폰 쪽 절차는 [unity/README.md](../unity/README.md) 'GPU PC real 서버'. 폰보다 먼저 PC 에서 `.\scripts\e2e_mock.ps1 -BaseUrl http://<IP>:8080 -Photos <실제 사진> -TimeoutSeconds 600` 으로 전체 흐름을 점검한다.

파일 위치(모두 그 PC, gitignore): H2 `backend\storage\db\beside-real.mv.db`(서버 하나만 연다), 업로드 `backend\storage\uploads\`, 결과 `backend\storage\results\{jobId}\base.glb`, `backend\storage\events.jsonl`. 세션이 끝나면 `job_runs` 를 CSV 로 내보내고(아래 '측정 내보내기') `events.jsonl` 사본과 함께 `generation/experiments/<exp 폴더>/` 에 넣어 커밋한다. DB 파일 자체는 커밋하지 않는다.

타임아웃: `inference.timeout-ms` 는 120000(2분)이다. 2026-11-21 에 600000(10분)에서 줄였다(REVIEW_CHECKLIST #7). exp-01 에 기록된 1건 시간(Runpod A40, 표본 4건, 전체 약 12~16 s)보다 넉넉하고, 이 시간은 그 작업 자신의 요청에만 걸린다(PENDING 대기 제외). 바꿀 때는 `--inference.timeout-ms`. Unity `maxWaitSeconds` 는 600 그대로다. 앱의 대기는 큐 대기(PENDING)를 포함하고 서버는 `/infer` 를 1건씩 부르므로, 둘이 동시에 올리면 뒤 작업은 앞 작업 시간만큼 더 기다린다(REVIEW_CHECKLIST #7).

### 측정 내보내기 (`job_runs`)

실행(attempt)이 끝날 때마다 `JobFinisher` 가 `job_runs` 에 한 행을 넣는다: 서버 타이밍(`upload_ms, queued_ms, processing_ms, total_ms`) + `/infer` 가 돌려준 수치(`infer_ms, gpu_peak_mb, model_params, output_vertices, output_triangles, convert_ms`) + `glb_bytes, passthrough, model_version` + `status, error_code`. 같은 객체로 `events.jsonl` 줄도 쓴다(필드 정의 [docs/METRICS.md](../docs/METRICS.md) §1·§1.1).

5단계 측정표는 관리 API 로 뽑는다(2026-10-30). 헤더가 METRICS §1.1 이름·순서와 같은 CSV 이고, 기본으로 패스스루 행을 뺀다. 브라우저에서는 `/admin` 의 "측정표 CSV 받기".

```powershell
curl.exe -o job_runs.csv "http://localhost:8080/api/v1/admin/runs?format=csv&workerType=real"
curl.exe "http://localhost:8080/api/v1/admin/stats"        # modelVersion × workerType 별 성공률, p50/p95 (완료된 실행만)
```

개발 PC 대안: 서버가 켜진 상태에서 `/h2-console`(JDBC URL `jdbc:h2:file:./storage/db/beside-real`)에 들어가 다음을 실행해도 된다(배포의 prod 프로파일에서는 콘솔이 꺼진다). 경로는 `backend/` 기준, 헤더는 METRICS 이름과 같다(모든 열에 따옴표 별칭 — 별칭이 없으면 H2 가 `ATTEMPT` 처럼 대문자로 내보낸다).

```sql
CALL CSVWRITE('../generation/experiments/YYYY-MM-DD_exp-NN/job_runs.csv',
 'SELECT job_id AS "jobId", attempt AS "attempt", finished_at AS "finishedAt", worker_type AS "workerType", status AS "status", error_code AS "errorCode",
         upload_bytes AS "uploadBytes", upload_ms AS "uploadMs", queued_ms AS "queuedMs", processing_ms AS "processingMs", total_ms AS "totalMs",
         infer_ms AS "inferMs", gpu_peak_mb AS "gpuPeakMB", model_params AS "modelParams", output_vertices AS "outputVertices",
         output_triangles AS "outputTriangles", convert_ms AS "convertMs", glb_bytes AS "glbBytes", passthrough AS "passthrough", model_version AS "modelVersion"
  FROM job_runs
  WHERE worker_type = ''real'' AND status = ''COMPLETED'' AND passthrough = FALSE
  ORDER BY finished_at');
```

빠르게 보려면 `SELECT * FROM job_runs ORDER BY finished_at`. 서버가 켜져 있는 동안 다른 프로세스는 DB 파일을 열 수 없다(AUTO_SERVER 없음). 측정 행을 넣지 못해도(디스크·DB 오류) 서버 로그에 ERROR 만 남고 작업 결과는 바뀌지 않는다. 같은 attempt 를 두 번 끝내는 것은 버그이며 첫 행이 유지된다.

### 운영 지표 (Actuator · Prometheus, 관리 포트 8081)

**[구현됨]** 2026-11-01. 멘토 지표 5종(생성 성공률, 생성 시간 평균/p95, 대기열 길이, API 응답 시간, 에셋 다운로드 실패율)을 Prometheus 형식으로 내보낸다. 이름·태그·PromQL 은 [docs/METRICS.md](../docs/METRICS.md) §5.

- Actuator 는 **관리 포트 8081 에만** 있다(`management.server.port`, 환경변수 `MANAGEMENT_SERVER_PORT` 로 바꾼다). 공개 포트 8080 에는 `/actuator` 가 없다(404). 노출하는 엔드포인트는 `health`(UP/DOWN 만, 상세 없음)와 `prometheus` 둘뿐이다.
- **내부 전용**이다. VM 에서는 compose 가 8081 을 publish 하지 않고 Prometheus 가 compose 내부망에서 `backend:8081` 을 긁는다. compose 없이 jar 를 인터넷에 직접 띄우면 8081 도 열리므로 방화벽에서 막는다.
- 모든 시계열에 `env` 태그(`METRICS_ENV`, 기본 `local`)가 붙는다. compose 는 `prod`, 부하 시험 덮어쓰기는 `loadtest` 로 둔다.
- 서버 지표: `JobMetrics`(실행이 끝날 때 `JobFinishedEvent` 로 `beside.jobs.finished` 와 queued/processing/total 타이머, 접수·retry 카운터), `JobQueueGauge`(5초마다 PENDING/PROCESSING 개수), `AssetDownloadMetricsFilter`(에셋 GET 의 outcome 과 시간). 내장: `http.server.requests`(SLO 버킷), JVM·GC, CPU, Tomcat 스레드, Hikari, `@Async` 풀, 디스크.
- 다운로드 중 앱이 연결을 끊으면(`ClientAbortException`) `client_abort` 로 세고, 서버 로그에는 ERROR 스택 대신 DEBUG 한 줄만 남긴다.

이 PC 에서 보기(`bootRun` 뒤):

```powershell
curl.exe -s http://localhost:8081/actuator/health                                   # {"status":"UP"}
curl.exe -s http://localhost:8081/actuator/prometheus | Select-String "^beside_"     # 작업·다운로드 지표
curl.exe -s http://localhost:8081/actuator/prometheus | Select-String "http_server_requests_seconds_count"
curl.exe -i http://localhost:8080/actuator/prometheus                               # 404 — 공개 포트에는 없다
```

8081 을 이미 다른 프로그램이 쓰고 있으면 `--management.server.port=18081` 처럼 바꿔 띄운다. 서버 두 개를 한 PC 에 띄울 때(벤치마크 등)도 관리 포트를 서로 다르게(또는 `0` = 빈 포트, `-1` = 끔) 준다. 테스트는 `management.server.port=0` 이라 8081 을 잡지 않는다.

### 품질 평가와 앱 측정 (`job_ratings`, `client_metrics`)

5단계 측정표의 나머지 두 가지(2026-10-30). 정의와 열 순서는 [docs/METRICS.md](../docs/METRICS.md) §3.1·§4.1.

- **품질 평가**: 평가자가 `/job/?id=<jobId>` 에서 모델을 보고(입력 사진은 올린 원본을 옆에 두고) 6항목(1~5)을 저장한다. 평가자당 작업 한 행이고 다시 저장하면 덮어쓴다. 평가 측정표는 그 작업의 마지막 실행의 `modelVersion` 을 붙여 내보낸다.
- **앱 측정**: 폰에서 `adb pull /sdcard/Android/data/<패키지명>/files/metrics/metrics.csv .` 로 받은 파일을 `/admin` 의 "앱 metrics.csv 올리기" 로 올린다(앱은 바꾸지 않는다). 헤더가 METRICS §3 과 정확히 같아야 하고, 잘못된 줄만 결과에 줄 번호와 함께 남는다.

```powershell
curl.exe -o job_ratings.csv "http://localhost:8080/api/v1/admin/ratings?format=csv"
curl.exe "http://localhost:8080/api/v1/admin/ratings/summary"                         # modelVersion 별 6항목 평균 (베이스라인 vs 개선안)
curl.exe -F "file=@metrics.csv" http://localhost:8080/api/v1/admin/client-metrics      # 앱 측정 올리기
curl.exe -o e2e.csv "http://localhost:8080/api/v1/admin/e2e?format=csv"                # 서버·추론·앱 한 줄 결합표
```

## 구조

```text
src/main/
├─ java/com/example/mockbackend/
│  ├─ api/v1/JobV1Controller.java        # v1 엔드포인트 (operationId = 메서드명, @ApiResponses = 계약 상태 코드)
│  ├─ api/v1/JobResponseMapper.java      # Job → JobResponse (timings 계산, asset.url)
│  ├─ api/v1/ApiV1Paths.java             # 경로 상수
│  ├─ api/v1/AdminV1Controller.java      # 관리 API /api/v1/admin/* (overview·runs·stats·jobs), 인증은 Caddy 몫
│  ├─ api/v1/dto/                        # JobResponse, Timings, AssetInfo, JobError, UploadedFile, JobCreatedResponse,
│  │                                     # JobListResponse, ErrorResponse, ErrorDetail, HealthResponse, JobQueue, JobEstimate, Admin*
│  │                                     # (= openapi.yaml 스키마 이름)
│  ├─ service/AdminService.java          # 측정표 CSV·통계(nearest-rank)·현황·최근 작업 (읽기 전용)
│  ├─ api/v1/QualityV1Controller.java    # 작업 상세 페이지 API: 품질 평가 ratings (태그 quality)
│  ├─ api/v1/AdminMeasurementV1Controller.java  # 관리: 평가 측정표·요약, 앱 metrics.csv 가져오기, e2e 결합표
│  ├─ service/RatingService.java         # 평가 저장(덮어쓰기)·평균·측정표·요약. ClientMetricService = metrics.csv 가져오기·e2e
│  ├─ service/Csv.java                   # RFC 4180 쓰기·읽기 (TimeRange = from/to 검사)
│  ├─ domain/JobRating.java              # job_ratings 행 (jobId+rater 유일), ClientMetric = client_metrics 행
│  ├─ config/JobPageConfig.java          # /job, /job/ → static/job/index.html
│  ├─ service/InferenceStatusSource.java # overview.inference 를 채우는 인터페이스 (real: InferenceHealthMonitor, mock: 없음 → null)
│  ├─ config/AdminPageConfig.java        # /admin, /admin/ → static/admin/index.html
│  ├─ api/v1/PetV1Controller.java        # 보관함 API(tag pets): 펫 CRUD, 작업 넣기(PUT /jobs/{id}/pet), 펫 삭제(작업과 함께)
│  ├─ api/v1/PetResponseMapper.java      # 펫 + 작업 → PetResponse(대표 규칙)·PetDetailResponse(작업별 modelVersion)
│  ├─ service/PetService.java            # 펫 검사(이름·종·메모), 작업 이동, 대표 지정 규칙, 펫 삭제 두 방식
│  ├─ service/JobDeletionService.java    # 펫과 함께 끝난 작업 삭제: 공유 링크 취소·Idempotency-Key·파일 삭제, job_runs 는 남김
│  ├─ api/v1/ShareV1Controller.java      # 공유 링크 API(tag share): 만들기·모두 끊기는 작업 상세 페이지, 토큰 경로 3개는 공개
│  ├─ service/ShareService.java          # 완료 작업만 공유. 토큰 경로의 모든 문제는 작업 id 없는 404 SHARE_NOT_FOUND
│  ├─ web/SharePageController.java       # /s/{token} → static/share.html (API 가 아닌 페이지)
│  ├─ api/v1/EventV1Controller.java      # 제품 이벤트 수집 POST /api/v1/events (tag events, 본문 32 KB 까지 직접 읽음)
│  ├─ api/v1/AdminEventsV1Controller.java  # 관리: 제품 이벤트 내보내기·세션 퍼널 (/api/v1/admin/events·funnel)
│  ├─ service/ProductEventService.java   # 이벤트 묶음 검사·저장·내보내기·퍼널. ProductEventCatalog = 받는 이름·화면·속성(METRICS §6.1)
│  ├─ service/AdmissionGate.java         # 큐 상한(안건 #21, api-v1.1): 503 QUEUE_FULL + Retry-After, 기본 꺼짐
│  ├─ service/InferenceHealthMonitor.java  # real: 추론 서비스 /healthz 를 주기적으로 → UP/LOADING/DOWN (오프라인 대기·알림의 근거)
│  ├─ service/WebhookNotifier.java       # Discord 알림(notify.webhook-url, 비면 꺼짐): 실행 종료·GPU 상태 변화
│  ├─ service/DatabaseBackup.java        # H2 온라인 백업 zip (prod 켬, storage.backup.*)
│  ├─ service/ShutdownSignal.java        # 서버 정지 신호: 워커의 긴 대기를 바로 끝낸다(SIGKILL 대신 약 1초 정지)
│  ├─ service/JobTracing.java            # 작업 실행 분산 추적(Grafana Tempo). config/TracingConfig = Spring Boot 추적 설정
│  ├─ service/EventLog.java              # events.jsonl 한 줄 (METRICS §1, job_runs 행과 같은 JobRun)
│  ├─ config/RequestIdFilter.java        # X-Request-Id → 로그 MDC requestId, 응답 헤더로 돌려줌
│  ├─ config/DatabaseFileGuard.java      # H2 DB 파일이 없으면 시작하지 않음 (prod, 장애 훈련 FD5)
│  ├─ config/CrossSiteWriteFilter.java   # 다른 사이트 페이지에서 보낸 /api/v1 쓰기는 400
│  ├─ config/H2ConsoleGuardFilter.java   # H2 콘솔은 이 PC 에서 직접 연 요청만 (터널·프록시를 거치면 404)
│  ├─ config/LibraryPageConfig.java      # /library, /library/ → static/library/index.html
│  ├─ controller/JobController.java      # v0 /api/jobs (동결) + LegacyJobResponse
│  ├─ service/JobServiceImpl.java        # 검증, 저장, Idempotency-Key, retry, cancel, 목록, 에셋 경로
│  ├─ service/JobTransitions.java        # PENDING 을 떠나는 전이(워커 시작·cancel·대기 포기)를 한 잠금 안에서, 같은 attempt 일 때만
│  ├─ service/QueueEstimator.java        # JobResponse.queue(앞선 작업 수·INFERENCE_OFFLINE)·estimate(최근 20건 processingMs 중앙값, 60초 캐시)
│  ├─ service/JobWorker.java             # 워커 인터페이스 — MockJobWorker(@Profile mock) / RealJobWorker(@Profile real)
│  ├─ service/RealJobWorker.java         # real: 추론 슬롯 대기 → PROCESSING → /infer → GLB 헤더 확인·복사 → JobFinisher
│  ├─ service/InferenceClient.java       # 추론 서비스 전송(path: /infer, upload: /infer/upload + glbUrl 다운로드 + cleanup)과 응답 → Job 실패 코드 매핑,
│  │                                     # metrics·passthrough·modelVersion → RunDetails, X-Inference-Token (전송 방식은 여기만)
│  ├─ repository/JobRepository.java      # Spring Data JPA (H2). IdempotencyKeyRepository·JobRunRepository 도 같은 폴더
│  ├─ service/InterruptedJobRecovery.java  # 시작 시 PENDING/PROCESSING 으로 남은 작업을 FAILED 로
│  ├─ preprocess/                       # 대표 사진 검사·크롭 코어(JDK + ONNX Runtime): ImageDecoding, PhotoCheck, Cutout, YoloxDetector, OnnxSaliencySegmenter
│  ├─ service/preprocess/               # Spring 연결: PreprocessProperties, PreprocessModels(시작 때 로드), UploadCheck(202 전), CutoutStage(real, 슬롯 전)
│  ├─ tool/PreprocessBatch.java         # 폴더 일괄 도구(.\gradlew.bat preprocessBatch)
│  ├─ service/JobFinisher.java           # 실행 종료(COMPLETED/FAILED)는 여기서만 → job_runs 행 + events.jsonl 줄 (같은 JobRun) → JobFinishedEvent
│  ├─ service/JobMetrics.java            # 운영 지표: JobFinishedEvent → beside.jobs.finished·작업 타이머, 접수·retry 카운터 (METRICS §5)
│  ├─ service/JobQueueGauge.java         # 운영 지표: beside.jobs.queue (5초마다 PENDING/PROCESSING 개수)
│  ├─ config/AssetDownloadMetricsFilter.java  # 운영 지표: 에셋 GET 의 outcome(ok·client_abort·…)과 시간
│  ├─ domain/JobRun.java                 # job_runs 행: 서버 타이밍 + /infer 수치 + glbBytes·passthrough·modelVersion (삽입 전용)
│  ├─ domain/RunDetails.java             # 워커가 JobFinisher 에 넘기는 추론 결과 값 객체 (mock 은 NONE)
│  ├─ domain/JobTimings.java             # queuedMs/processingMs/totalMs 계산 (API 응답과 events.jsonl 공용)
│  ├─ config/RequestStartFilter.java     # 업로드 요청 도착 시각 (서버 uploadMs)
│  ├─ exception/GlobalExceptionHandler.java  # /api/v1/ 는 ErrorResponse 봉투, 그 외는 v0 평면 오류
│  ├─ exception/ErrorCode.java           # ERROR_CODES.md 와 1:1
│  └─ config/OpenApiConfig.java
└─ resources/
   ├─ application.properties             # 공통 (spring.profiles.default=mock, H2 데이터소스, multipart 제한, springdoc, 관리 포트 8081·지표)
   ├─ application-mock.properties        # Mock 지연·실패 토큰·샘플 GLB 경로, DB 파일 beside-mock, h2-console
   ├─ application-real.properties        # inference.base-url·transfer·token·timeout-ms·max-concurrency, storage.result.dir·tmp.dir, DB 파일 beside-real, h2-console
   ├─ application-prod.properties        # 공개 서버 덮어쓰기(real,prod): H2 콘솔·Swagger 끔, forward-headers, 파일 시그니처 검사, DB 파일 없으면 시작 안 함, 백업, 오프라인 대기
   ├─ logback-spring.xml                 # 콘솔 로그: prod 는 한 줄 JSON(requestId·jobId·traceId 등), 그 밖은 텍스트
   └─ static/                            # 브라우저 Mock UI (v1), admin/ = 운영 대시보드, job/ = 작업 상세,
                                         # library/ = 반려동물 보관함 (순수 함수 파일은 node:test 로 확인)
```

- Controller 가 요청을 받고 Service 가 파일과 Job 을 저장한다. 별도 Spring Bean 인 워커의 `@Async` 메서드가 백그라운드 작업을 수행한다.
- 저장소는 H2 파일 DB 다. 테이블은 `jobs`(작업, 보관함의 `pet_id` 포함), `idempotency_keys`, `job_runs`(실행별 측정), `share_links`(공유 링크), `job_ratings`(품질 평가), `client_metrics`(앱 측정), `pets`(보관함). 프로파일마다 파일이 따로 있다: `storage/db/beside-mock.mv.db`, `storage/db/beside-real.mv.db` (gitignore). 위치는 `--storage.db.path=...` 로 바꾼다. 스키마는 `ddl-auto=update` 가 기동 때 맞춘다(테이블·컬럼 추가만). `job_runs` 가 생기기 전에 끝난 실행은 행이 없다.
- 서버를 재시작해도 작업과 Idempotency-Key 는 남는다. 다만 처리 중이던 워커 스레드는 사라지므로, 시작할 때 PENDING/PROCESSING 으로 남은 작업은 FAILED(`INTERNAL_ERROR`)가 되고 앱이 retry 로 다시 실행한다.
- DB 파일 하나는 서버 하나만 연다. 같은 파일로 두 번째 서버를 띄우면 시작 단계에서 실패한다. 개발 DB 를 비우려면 서버를 끄고 `storage/db/` 를 지운다.
- 서버 업로드 제한은 파일당 5MB, 요청 전체 20MB (v0·v1 공통, 초과 시 413).
- 측정 로그: 실행이 끝날 때마다 `storage/events.jsonl` 에 한 줄(24개 필드, 정의 [docs/METRICS.md](../docs/METRICS.md) §1)과 `job_runs` 에 한 행. 위치는 `--storage.events.path=...`, 빈 값이면 파일 기록만 꺼진다. 재시작으로 끊긴 실행(`FAILED:INTERNAL_ERROR`)과 패스스루 실행(`passthrough=true`)은 측정표에서 뺀다.

## 브라우저 Mock UI (`static/`, API v1)

서비스 흐름을 눈으로 확인하는 개발용 화면이다(제품의 웹 버전이 아니다). 2026-10-04 부터 v1 을 쓴다: `POST /api/v1/jobs` → `Location` 이 `/api/v1/jobs/{uuid}` 인지 확인 → 1초 간격 폴링(최대 60초, 요청당 15초 제한) → 완료 시 대표 사진으로 Mock 결과 표시. 오류와 실패는 `error.code` 로 [docs/api/ERROR_CODES.md](../docs/api/ERROR_CODES.md) 문구를 보여 주고, 서버의 개발자용 `message` 는 보여 주지 않는다.

테스트 순서: 홈에서 **사진 선택** → JPG/PNG/WEBP (장당 5MB, 최대 10장, 합계 18MB) → **3D 모델 생성** → `WAITING → PROCESSING → COMPLETED` (API 의 `PENDING` 을 `WAITING` 으로 표시) → Mock 결과 확인 → **다른 사진으로 다시 만들기**. 파일명에 `fail` 이 들어간 사진을 고르면 실패 문구까지 확인할 수 있다.

## 반려동물 보관함 (`/library`, 웹 전용)

팀 내부 테스트용 화면이다. 앱은 바꾸지 않았고(마지막 작업 1개만 기억), 웹에서 반려동물별로 생성 기록을 모은다. 배포에서는 Caddy Basic 인증 뒤이고 Spring 에는 인증 코드가 없다. 관리 대시보드(`/admin`) 머리에 링크가 있다.

- **첫 화면**: 펫 목록(이름·종·모델 수, 그림 자리는 자리표시 — 썸네일은 v1.2 에 없음) + **펫 추가**. 아래 **미분류 작업**은 `GET /api/v1/jobs` 에서 `petId` 가 없는 작업(앱에서 만든 작업, 펫에 넣기 전의 작업)이다 — 펫을 골라 **넣기**(`PUT /jobs/{id}/pet`). 최근 500건까지만 살펴본다.
- **펫 화면**(`/library/#/pets/{petId}`): 이름·종·메모 편집, 3D 보기(model-viewer 3.5.0, 동작 칩은 공유 뷰어와 같은 라벨), 생성 기록(날짜·상태·modelVersion). 기록마다 3D 보기·대표로·상세(`/job/?id=` — 품질 평가·공유 링크·QR 은 작업 상세 페이지)·미분류로(작업 하나 지우기는 v1.2 에 없음). 펫 삭제는 기본으로 작업을 미분류로 돌리고, 확인 대화에서 고르면 작업도 지운다.
- **새 모델 만들기**: 사진 1~10장(JPG·PNG·WEBP, 장당 5MB, 합계 18MB — Mock UI 와 같은 사전 검사) → `POST /api/v1/jobs`(공개 경로라 펫을 받지 않는다) → 202 뒤 `PUT /api/v1/jobs/{id}/pet` 으로 이 펫에 넣기(실패하면 작업은 미분류에 남고 화면이 알려 준다) → 2초 폴링(최대 20분)으로 "앞에 N명 · 약 M분"(`queue.ahead`·`estimate.remainingMs`), 대기 중이면 **취소**(`POST /cancel`). 끝나면 브라우저 알림(허용했을 때)을 보내고 기록을 새로 읽는다.
- 검토 브랜치의 썸네일(첫 사진 256px JPEG, `thumbnailUrl`)은 v1.2 에 받지 않았다(#11). 펫과 함께 지우는 작업은 사진·`storage.result.dir/{jobId}` 를 지우지만 Mock 의 공용 샘플 GLB 와 `job_runs`(측정)는 남긴다.

## v0 `/api/jobs` (동결)

처음 브라우저 Mock UI 가 쓰던 API. 지금은 리포 안의 사용처가 보호 테스트(`JobAsyncIntegrationTest`)뿐이다. Unity 가 v1 으로 옮긴 뒤 계약 회의에서 제거 시점을 정하고, 그때까지 바꾸지 않는다.

- `POST /api/jobs`: multipart `photos` → **202 + 빈 본문 + Location: /api/jobs/{jobId}**. 타입 검증 없음(GIF 허용).
- `GET /api/jobs/{jobId}`: `id, status, createdAt, updatedAt, uploadedFiles(서버 경로), resultPath, durationMs`.
- `GET /api/jobs/{jobId}/result`: 샘플 GLB 다운로드. 미완료 시 **400**(v1 은 409).
- 오류는 평면 `{ "error": "문자열" }`. 없는 페이지 404, 큰 업로드 413, 잘못된 방식 405.

## 검증

```powershell
.\gradlew.bat test                                               # Java 전체
.\gradlew.bat test --tests "com.example.mockbackend.JobV1ContractTest"
node --test src/test/js/mock-mvp.test.cjs                        # Node.js 20 이상, npm 설치 불필요
node --test src/test/js/job-format.test.cjs src/test/js/qr.test.cjs src/test/js/admin-measurement.test.cjs   # 작업 상세·QR·관리 보고서 패널
$env:BESIDE_MVP_URL = 'http://localhost:8080'                    # 실행 중 서버와 함께 app.js 흐름 검증
node --test src/test/js/mock-mvp.test.cjs
Remove-Item Env:BESIDE_MVP_URL
```

아래 표는 대표 테스트만 적는다. 전체는 `src/test/java`·`src/test/js` 이고, JS 시험 명령 전체는 [CLAUDE.md](CLAUDE.md) '테스트'.

| 테스트 | 확인 내용 |
|---|---|
| `JobAsyncIntegrationTest` | v0: 홈페이지·정적 파일·404·잘못된 요청·비동기 상태 전이·다운로드 API (동결 보호) |
| `JobV1ApiTest` | v1: 202/Location/jobId, 폴링, timings, asset 409→200, asset Range 206(한 구간은 그 길이, 여러 구간은 파일 전체 Content-Length 없음), `?variant=hair` 는 완료·미완료·없는 작업 모두 400 `INVALID_REQUEST`(jobId 없음, 2026-11-21 계약에서 삭제), retry 202/409, 검증 400, Idempotency-Key, 목록 cursor, healthz, 오류 봉투 |
| `ProfileContractSettingsTest` | 계약 문서가 적은 프로파일 차이를 설정 파일에서 확인: 파일 시그니처 검사는 prod 만(`upload.verify-magic`), 대표 사진 검사는 real 켬·mock 끔·prod 는 물려받음, `inference.timeout-ms` 는 real 120000·prod 는 물려받음 |
| `JobServiceRetryRaceTest` | 같은 FAILED 작업에 retry 8건을 동시에: 202 한 건·409 `JOB_NOT_FAILED` 일곱 건, dispatch 한 번, attempt 2 의 PENDING 으로 필드 정리 |
| `JobV1ContractTest` | `/v3/api-docs` 와 `docs/api/openapi.yaml` 의 경로×메서드·operationId·상태 코드·스키마 이름·JobResponse 속성·enum·오류 봉투 비교 |
| `RatingApiTest` | 품질 평가: 완료 전 409, 1~5 밖·3.5·"3"·잘못된 이름·JSON 아님 400, 같은 평가자 덮어쓰기, 평균, 관리 CSV 열 순서·마지막 실행의 modelVersion·패스스루 제외, modelVersion 별 요약, adminJob |
| `ClientMetricsApiTest` | 앱 metrics.csv: Unity 형식 그대로 가져오기, BOM·CRLF, 중복 건너뜀, 헤더 불일치 400, 잘못된 줄만 errors(줄 번호, UUID 가 아닌 jobId 포함), CSV 수식 주입 막기(`=`·`@` 등으로 시작하는 칸 앞 `'`, 다시 올려도 중복), 다른 사이트 페이지의 쓰기 거절(`CrossSiteWriteFilter`), e2e 결합(마지막 COMPLETED 실행, serverUploadMs) |
| `JobDetailPageTest` | /job 페이지(끝 `/` 있든 없든)와 그 스크립트, 공유 페이지와 같은 model-viewer, 사진 엔드포인트를 부르지 않음, 관리 페이지 스크립트 |
| `JobEventsTest` | events.jsonl: 완료·실패·retry 실패가 각각 한 줄, 24개 필드 이름·순서(mock 은 추론 필드 null), uploadBytes/uploadMs/타이밍/result, `job_runs` 행 3개가 줄과 같은 값 |
| `JobPersistenceTest` | H2: 같은 DB 파일로 컨텍스트를 두 번 띄워 재시작 재현. 작업·업로드·타이밍 보존, 같은 Idempotency-Key 재요청, 키 삽입 전용, 끊긴 작업 FAILED → retry. `job_runs`: 삽입 전용, 모든 컬럼 보존, 같은 attempt 두 번 종료해도 첫 행 유지·예외 없음, attempt 1·2 두 행. 한 연결로 계속 폴링해도 마지막 커밋을 읽음(H2 결과 재사용 끔) |
| `InferenceClientTest` | `/infer` 요청 형태(jobId, 절대 경로, hair=false), 응답 12종 → Job 실패 코드, 타임아웃·끊김·연결 거부, 응답 메시지에 경로·내부 주소 없음, `modelVersion`·숫자 아닌 metric → null·선택 필드 기본값. 업로드 모드: multipart 파트·파일명(한글·따옴표)·바이트·토큰 헤더, 응답 12종 같은 매핑, `glbUrl` 없음·절대 URL·다운로드 404/500/503/끊김 → `CONVERSION_FAILED`, 401·403 → `INFERENCE_UNAVAILABLE`(두 모드), cleanup 의 삭제·DELETE·실패 무시, 응답 없는 연결 오류에 DELETE 한 번 더(두 번째도 끊기면 포기)·시간 초과는 다시 보내지 않음(2026-11-19) (가짜 추론 서버) |
| `RealJobWorkerTest` | profile real 전체 흐름: PROCESSING 의 progress null, GLB 복사·서빙, 실패 4종 코드, retry, `/infer` 한 번에 1건, `job_runs` 행과 events 줄이 같은 수치(inferMs·glbBytes·passthrough·modelVersion), 패스스루 실행 표시(운영 지표 `passthrough="true"` 포함) (가짜 추론 서버) |
| `RealJobWorkerUploadTest` | profile real + `inference.transfer=upload` + 토큰: 업로드 → COMPLETED → asset 서빙, 보낸 파트, 호출 순서 POST → GET → DELETE, 임시 폴더 정리, `job_runs` 행. GLB 404 면 `CONVERSION_FAILED` 이어도 DELETE·정리 (가짜 추론 서버) |
| `GlobalExceptionHandlerTest` | 413 이 v1 봉투 / v0 평면으로 나뉘는지 (멀티파트 한도는 MockMvc 로 재현 불가), 클라이언트가 끊은 연결은 응답 없이 DEBUG(다른 IOException 은 500 + ERROR) |
| `ObservabilityEndpointTest` | 실제 Tomcat: 공개 포트 `/actuator*` 404, 관리 포트 health(상세 없음)·prometheus 200, `http_server_requests` SLO 버킷·`env`·JVM/Tomcat/Hikari/디스크, `beside_*` 기동 직후 존재, RST 로 끊은 32 MB 다운로드가 `client_abort` 이고 ERROR 로그 없음 |
| `JobMetricsTest` | `beside.jobs.finished` 태그(완료·실패 코드·패스스루), 작업 타이머 값과 버킷, processingMs 없음, 이상한 이벤트에도 예외 없음, 대기열 게이지 갱신과 실패 시 마지막 값 유지 (SimpleMeterRegistry) |
| `OperationalMetricsFlowTest` | mock 흐름: created(재요청 제외)·retried·finished·타이머·게이지, 에셋 GET 409/404/200/400(`variant=hair` → error) outcome, 폴링은 세지 않음 |
| `AssetDownloadMetricsFilterTest` | outcome 판정: 전체·빈 GLB·짧은 본문·헤더 Content-Length·쓰는 중 끊김·flush 끊김·404/409/500/400·예외, 대상 아닌 요청 |
| `mock-mvp.test.cjs` | 브라우저 Mock UI(v1): 성공·오류·시간 초과·중복 클릭, 오류 봉투와 `error.code` → ERROR_CODES 문구, v0 Location 거부, GIF 거부, 503 `QUEUE_FULL`(안건 #21, 2026-11-21 결정, `api-v1.1`)의 문구와 `Retry-After` 초 동안 생성 버튼 잠금(다시 보내지 않음, 양의 정수만 인정) (작은 DOM 대역에서 실제 app.js 실행, `BESIDE_MVP_URL` 이 있으면 실제 서버와 함께) |
| `RealJobWorkerOfflineTest` | profile real + `inference.offline-wait-ms`: GPU 가 꺼져 있으면 PENDING 으로 기다렸다 돌아오면 시작, 시간 초과면 `INFERENCE_UNAVAILABLE`, 대기 중 `queue.reason=INFERENCE_OFFLINE`, 대기 중 취소하면 `/healthz` 확인을 멈추고 `/infer` 없이 `CANCELED` 유지 (가짜 추론 서버) |
| `JobV1CancelTest` | mock: PENDING 취소 → 200 FAILED `CANCELED`, 워커가 시작하지 않음, `job_runs` 행 `FAILED:CANCELED`, COMPLETED·이미 취소한 작업 409 `JOB_NOT_PENDING`, 없는 작업 404, 취소 → retry → COMPLETED(앞 attempt 의 워커가 새 attempt 를 건드리지 않음) |
| `RealJobQueueTest` | profile real, GPU 슬롯 1개: 처리 중 1건 + 대기 2건의 `queue.ahead` 1·2, 완료 실행이 없으면 `estimate=null`, 생긴 뒤 `remainingMs`·`basedOnRuns`, PROCESSING 취소 409, 대기 중 취소하면 순번이 줄고 `/infer` 가 그 작업으로 불리지 않음, 슬롯을 기다리다 취소된 작업은 차례를 기다리지 않고 줄을 떠남(`waitingForSlot`) (가짜 추론 서버) |
| `ShareApiTest` | 공유 링크: 만들기(완료 작업만, ttlDays 범위, 작업당 살아 있는 링크 20개)·보기·GLB·취소·작업의 링크 모두 끊기, 없는·만료·취소 토큰 404 `SHARE_NOT_FOUND`(작업 id 미노출), `/s/{token}` 페이지 |
| `QueueEstimatorTest` | JPA 슬라이스: 최근 20건 중앙값(짝수는 가운데 둘의 평균), 실패·패스스루·다른 워커 제외, 근거 없음 → null, 같은 queuedAt 은 id 순, 처리 중 작업의 경과는 중앙값까지만 뺌, PROCESSING 은 0 이상, 60초 캐시와 완료 시 무효화 |
| `PetApiTest` | 보관함: 펫 CRUD·검사(이름 공백·41자, 모르는 종, 메모 501자, JSON 아님 → 400), PATCH 는 보낸 필드만, 공개 업로드는 `petId` 파트를 무시하고 미분류로 만듦, 작업 이동·미분류, 펫 삭제와 작업 넣기가 겹쳐도 지운 펫을 가리키는 작업이 남지 않음, 워커가 옛 사본을 저장해도 `petId` 유지, 대표 규칙(고른 COMPLETED → 아니면 최신 COMPLETED), 작업별 modelVersion, 펫 삭제 두 방식(진행 중이면 409 로 아무것도 안 지움), `/library` 페이지 |
| `JobDeleteTest` | 펫과 함께 작업 삭제(`withJobs=true`): 사진·결과 폴더·배경 제거 사진(`storage.preprocessed.dir/{jobId}-*.png`) 삭제, Mock 공용 샘플 GLB 는 남김, 공유 링크 취소, Idempotency-Key 삭제(같은 키로 새 작업), `job_runs`·평가 유지, PENDING 409 `JOB_IN_PROGRESS` → 취소 후 삭제, FAILED 삭제. v1.2 에 받지 않은 `DELETE /jobs/{id}`(405)·`/thumbnail`·`/photos/{index}`(404) 는 응답하지 않음 |
| `library-core.test.cjs` | 보관함 페이지 순수 함수: 경로(`#/pets/{id}`), 종·상태 라벨(모르는 값), 오류 코드 문구, "앞에 N명 · 약 M분", 사진 선택 규칙, 펫 폼 검사, 미분류 거르기, 3D 첫 모델, 애니메이션 칩이 share.js 와 같은지 |

계약을 바꿀 때는 `openapi.yaml` → 코드 → 계약 테스트 → `CHANGELOG.md` 순서를 지킨다([CLAUDE.md](CLAUDE.md)).
