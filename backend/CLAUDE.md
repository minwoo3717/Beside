# backend — Spring Boot 3.2 / Java 17 (Backend 트랙)

공통 규칙은 루트 [CLAUDE.md](../CLAUDE.md). 여기에는 이 트랙의 규칙·실행·테스트 명령만 적는다.

## 규칙

- `/api/jobs`(v0)는 **동결**이다. `controller/JobController`, `controller/LegacyJobResponse` 는 계약 회의에서 제거를 정할 때까지 바꾸지 않는다. 브라우저 Mock UI(`static/`)는 2026-10-04 부터 v1 을 쓰므로 v0 의 리포 안 사용처는 보호 테스트(`JobAsyncIntegrationTest`)뿐이다.
- 새 기능은 `/api/v1`(`api/v1/JobV1Controller`)에만 추가한다. 응답 DTO는 `api/v1/dto/`, 클래스 이름은 [docs/api/openapi.yaml](../docs/api/openapi.yaml)의 컴포넌트 스키마 이름과 같아야 한다(계약 테스트가 비교).
- 계약을 바꿀 때 순서: `docs/api/openapi.yaml` 수정 → 코드 수정 → `JobV1ContractTest` 통과 → `docs/api/CHANGELOG.md` 기록. 계약 테스트가 실패하면 코드가 아니라 문서가 맞는지 먼저 확인한다.
- 오류 응답: v1은 `{ "error": { "code", "message", "jobId?" } }`, 코드는 `exception/ErrorCode`와 [docs/api/ERROR_CODES.md](../docs/api/ERROR_CODES.md)가 1:1. v0는 기존 평면 `{ "error": "문자열" }` 유지. 분기는 `GlobalExceptionHandler`가 요청 경로(`/api/v1/` 접두사)로 한다.
- 클라이언트가 보는 프로파일 차이(파일 시그니처 검사 `upload.verify-magic` 은 prod 만, 대표 사진 검사 `preprocess.check.enabled` 는 real·prod)와 `inference.timeout-ms`(real 120000, prod 물려받음 — REVIEW_CHECKLIST #7)는 계약 문서(openapi createJob, ERROR_CODES '프로파일 차이')에 적혀 있다. 바꿀 때는 그 문서를 먼저 고치고 `ProfileContractSettingsTest` 를 맞춘다.
- 서버 내부 경로(`resultPath`, 업로드 저장 경로)는 v1 응답에 넣지 않는다. `error.message` 도 마찬가지다: real 워커는 경로·내부 주소·추론 서비스의 원문 메시지를 서버 로그에만 남긴다(`InferenceFailure` 의 message 와 logDetail).
- Discord 알림(`WebhookNotifier`)은 큐 둘(GPU 먼저)과 실패 뒤 쉬기(`notify.retry-base-ms`)로 보낸다(장애 훈련 FD9). 보내는 곳은 `send` 한 곳이고, 리스너는 큐에 넣기만 한다.
- 실행을 끝낼 때(COMPLETED/FAILED)는 항상 `JobFinisher.complete/fail` 을 쓴다. 상태와 메타데이터를 한 번에 저장하고, 그 뒤 `job_runs` 행과 `events.jsonl` 줄을 같은 `JobRun` 객체로 남기는 곳이 여기뿐이다. `setStatus(COMPLETED|FAILED)` 를 다른 곳에서 직접 부르지 않는다. 측정 기록(행 insert·파일 append)이 실패해도 로그만 남기고 작업 결과는 바꾸지 않는다. real 워커는 `/infer` 가 돌려준 수치를 `RunDetails` 로 `complete` 에 넘기고, mock 은 `RunDetails.NONE` 을 넘긴다.
- 측정 필드를 추가하는 순서: `RunDetails` → `JobRun` 컬럼(박싱 타입, 필요하면 `@Column(name=...)`) → `EventLog` 의 줄 **끝**에 추가(앞 필드 순서 유지) → [docs/METRICS.md](../docs/METRICS.md) §1·§1.1 과 [docs/CONTRACT.md](../docs/CONTRACT.md) §5 → `JobEventsTest` 의 `containsExactly`. 이름은 METRICS 의 이름을 그대로 쓴다(이름 변경은 계약 회의).
- 워커는 `service/JobWorker` 인터페이스로만 호출한다. `MockJobWorker`는 profile `mock`, `RealJobWorker`는 profile `real`. 기본 profile은 `mock`(`spring.profiles.default`).
- real 워커의 추론 서비스 전송은 `InferenceClient` 한 곳이다. `inference.transfer=path`(기본, 공유 파일시스템 가정: 절대 경로를 보내고 GLB 경로를 받는다) 또는 `upload`(디스크 공유 없음, REVIEW_CHECKLIST #6 (b): `POST /infer/upload` 로 사진 파일을 올리고 응답의 `glbUrl` 을 `storage.tmp.dir/{jobId}/base.glb` 로 받는다). 업로드 모드는 실행이 끝나면(성공·실패 모두) `RealJobWorker` 가 `InferenceClient.cleanup` 으로 임시 파일 삭제 + `DELETE /artifacts/{jobId}` 를 부른다(응답 없는 연결 오류는 한 번 더 보낸다, `CLEANUP_ATTEMPTS`. 시간 초과는 다시 보내지 않는다) — 실패해도 로그만 남기고 작업 결과는 바꾸지 않는다. `inference.token` 이 비어 있지 않으면 두 모드 모두 `X-Inference-Token` 헤더를 보내고, 토큰은 로그·`error.message` 에 남기지 않는다. 끝나지 않는 요청은 일찍 포기한다(장애 훈련 FD16b): GLB 내려받기는 `inference.download-idle-ms` 동안 데이터가 없으면, prod 는 healthz `instanceId` 가 요청을 보낼 때와 달라지면(`RealJobWorker.restartWatch`). 이 서버 디스크 때문에 GLB 를 쓰거나 복사하지 못하면 `INTERNAL_ERROR` 다(FD4). 응답 → Job 실패 코드 매핑은 이 클래스 Javadoc 과 [generation/inference_service/README.md](../generation/inference_service/README.md) 의 오류 표('전송 모드' 의 추가 표 포함)가 같아야 한다(`InferenceClientTest`, 워커 흐름은 `RealJobWorkerTest`·`RealJobWorkerUploadTest`). `/infer` 는 `inference.max-concurrency`(기본 1)건만 동시에 부르고 나머지 작업은 PENDING 으로 기다린다.
- Job 상태 전이는 `PENDING → PROCESSING → COMPLETED | FAILED`, `FAILED → (retry) → PENDING`, `PENDING → (cancel) → FAILED(CANCELED)`뿐이다. 결과 메타데이터와 `status` 는 한 번의 save 로 함께 바꾼다(저장소 호출마다 짧은 트랜잭션, 읽는 쪽은 COMPLETED 와 asset 을 함께 본다). PENDING 을 떠나는 전이(워커의 시작, cancel, 오프라인 대기 시간 초과·종료 중단·예기치 못한 오류)와 retry 는 `JobTransitions` 의 한 잠금 안에서 DB 를 다시 읽고 "같은 attempt 의 PENDING" 일 때만 한다. 워커는 `dispatch(jobId, attempt)` 로 받은 attempt 로 확인하므로, 취소된 작업은 시작하지 않고 취소 뒤 retry 한 새 attempt 에도 손대지 않는다. retry 는 그 잠금 안에서 조건부 update(`JobRepository.startRetry`, FAILED 일 때만)로 바꾸고, 큐 상한(`AdmissionGate.admitRetry`)이 그 바깥을 감싼다. 대기 순번·예상 시간(`JobResponse.queue`·`estimate`)은 `QueueEstimator` 이고, 큐 상한이 켜져 있으면 `ahead` 는 상한이 세는 것과 같은 PENDING(오래된 `admission.stale-after-ms` 밖의 행은 빼고)만 센다.
- 저장소는 H2 파일 DB(`storage/db/beside-{mock|real}.mv.db`, Spring Data JPA)다. 스키마는 `ddl-auto=update`라서 테이블·컬럼 추가만 자동이고 이름 변경·삭제는 반영되지 않는다. 엔티티에 필드를 추가할 때는 박싱 타입(nullable)으로 한다. enum 컬럼은 `@Enumerated` 대신 변환기(`JobStatusColumnConverter`)를 쓴다: Hibernate 가 붙이는 CHECK 제약을 update 가 고치지 못한다.
- DB 파일 하나는 서버 하나만 연다(AUTO_SERVER 없음). 다른 인스턴스를 띄울 때는 `--storage.db.path=...` 로 다른 파일을 쓴다.
- prod 는 H2 DB 파일이 없으면 시작하지 않는다(`config/DatabaseFileGuard`, `storage.db.create-if-missing=false`, 장애 훈련 FD5). 새 서버의 첫 시작과 부하·훈련 덮어쓰기만 true 로 둔다. 테스트는 인메모리 URL 이라 검사하지 않는다.
- 서버가 시작될 때 PENDING/PROCESSING 으로 남은 작업은 FAILED(`INTERNAL_ERROR`)가 된다(`InterruptedJobRecovery`). 워커 스레드는 재시작을 넘지 못하기 때문이다.
- 서버 정지(SIGTERM, 2026-11-26 전환 훈련 찾은 것 4 → [docs/ops/2026-11-27_backend-stop.md](../docs/ops/2026-11-27_backend-stop.md)): Spring 6.1 의 `@Async` 실행기는 정지 때 돌고 있는 작업이 끝나기를 기다린다(`spring.lifecycle.timeout-per-shutdown-phase`, 이 서버는 5 s). 그래서 워커 안에서 오래 기다리는 곳(잠, 슬롯 줄, 추론 응답·GLB 대기, 전처리 permit)은 `ShutdownSignal` 을 본다(`sleep`·`check`·`onClose`, 요청은 `InferenceClient.Watch` 가 `InterruptedException` 을 던져 끊는다). 새 대기를 넣을 때 `Thread.sleep`·끝없는 대기를 쓰지 않고, 스레드를 interrupt 하지 않는다(H2 호출 중 interrupt 는 DB 파일 채널을 닫을 수 있다). 작업은 DB 가 열려 있을 때 `INTERNAL_ERROR`("... interrupted (server shutting down)")로 끝난다. `ShutdownTimeTest` 가 지킨다.
- 작업 삭제는 `JobDeletionService` 한 곳이고, API v1.2 에서는 펫과 함께 삭제(`DELETE /api/v1/pets/{id}?withJobs=true`)만 부른다. 작업 하나를 지우는 공개 엔드포인트·썸네일·입력 사진 엔드포인트는 검토 브랜치에 있었지만 v1.2 에 받지 않았다(REVIEW_CHECKLIST #11, `JobDeleteTest` 가 응답하지 않는 것을 확인). 끝난 작업(COMPLETED/FAILED)만 지우고, 사진·`storage.result.dir/{jobId}`·`storage.tmp.dir/{jobId}`·배경 제거 사진(`storage.preprocessed.dir/{jobId}-*.png`, real 의 `CutoutStage`)·공유 링크(취소)·Idempotency-Key 를 정리하지만 **`job_runs`·`events.jsonl`·`job_ratings`(품질 평가)·`client_metrics`(앱 측정)는 측정이라 남긴다**(평가 CSV 의 modelVersion 은 남은 `job_runs` 에서 온다, 지운 작업의 `GET …/ratings` 는 404). 작업에 딸린 테이블을 새로 만들면 측정인지 아닌지 정해 여기서 함께 정리한다.
- `Job.petId`(보관함)는 `@Column(updatable = false)` 다. 워커가 몇 분 전에 읽은 Job 사본을 저장해도 사용자가 그동안 옮긴 펫을 되돌리지 않도록, 바꿀 때는 `JobRepository.updatePetId/unassignPet`(JPQL update)만 쓴다. 바꾸는 곳은 `PetService` 뿐이고(공개 `POST /api/v1/jobs` 는 펫을 받지 않는다 — 보관함 쓰기는 모두 Caddy 인증 뒤), 펫 삭제와 작업 넣기는 `PetService` 의 잠금 안에서 한다.
- 제품 이벤트(`POST /api/v1/events`, REVIEW_CHECKLIST #24, [docs/METRICS.md](../docs/METRICS.md) §6)는 공개 경로다. 받는 이름·화면·속성은 `service/ProductEventCatalog` 한 곳이 정하고(openapi `ProductEvent` enum·METRICS §6.1 표와 같게), 그 밖의 값은 400 이 아니라 버리고 센다(`ProductEventMetrics`). 본문은 `EventV1Controller` 가 32 KB 까지만 직접 읽는다(Jackson 바인딩 금지 — 잘못된 이벤트 하나가 묶음 전체를 400 으로 만든다). 요청 수 상한(`events.rate.*`)을 넘으면 202 `accepted 0`(새 상태 코드 없음). `product_events` 는 측정이라 `JobDeletionService` 가 지우지 않고, 보존 30일은 #23 자동 삭제 전까지 손으로.
- `/api/v1` 쓰기(POST·PUT·PATCH·DELETE)는 `config/CrossSiteWriteFilter` 를 지난다: 브라우저가 다른 사이트의 페이지에서 보낸 요청(`Sec-Fetch-Site`·`Origin`)은 400 `INVALID_REQUEST`. 관리 CSV 는 모두 `service/Csv` 로 쓴다(수식으로 읽힐 글자 칸 앞에 `'`).
- 테스트는 `src/test/resources/config/application.properties` 덕분에 컨텍스트마다 인메모리 H2 를 쓴다. `spring.datasource.url` 을 프로파일 파일(application-mock.properties)에 두지 않는다: 프로파일 파일이 이 오버라이드를 이긴다.

- 대표 사진 검사·전처리(2026-11): 코어는 `preprocess/`(JDK 와 ONNX Runtime 만, Spring import 금지 — `CorePurityTest`), Spring 연결은 `service/preprocess/`. 폴더 도구(`tool/PreprocessBatch`)가 코어와 설정을 그대로 쓴다.
  - 플래그 `preprocess.check.enabled`·`preprocess.cutout.enabled`: `application.properties` 는 false, `application-real.properties` 는 true(prod 는 물려받음), mock 은 끔. 테스트는 `src/test/resources/config/application-{real,mock,prod}.properties` 로 끈다(프로파일 파일이 `config/application.properties` 를 이기므로, `PreprocessFlagsTest` 가 지킨다). 켜야 하는 테스트는 `@SpringBootTest(properties=...)` + `@MockBean PreprocessModels`.
  - 검사는 `JobServiceImpl.submitJobV1` 의 Idempotency 재생 확인 뒤·`saveUploads` 앞에서 첫 장만 한다. 거절하면 사진·작업·키를 남기지 않고, `uploadMs` 는 검사 시간을 뺀 값, 검사 시간은 `checkMs`. 서버 사정(대기 초과·모델 오류)으로 못 돌리면 받고 `checkResult=SKIPPED:*` (팀 결정).
  - 크롭·배경 제거는 `RealJobWorker.dispatch` 에서 추론 슬롯을 잡기 전(PENDING)에 `CutoutStage` 가 한다. 작업을 실패시키지 않는다(실패하면 원본 + `preprocessResult=FALLBACK:*`). 실패한 실행도 `JobFinisher.fail(..., RunDetails)` 로 전처리 기록을 남긴다.
  - 모델은 시작 때 `PreprocessModels` 가 켠 단계에 필요한 것만 로드하고, 없으면 받는 법·끄는 법을 적고 시작하지 않는다. Windows 는 msvcp140.dll 14.40 이상 JDK 가 필요하다(Red Hat JDK 17 은 14.29 → `OnnxModel.checkWindowsRuntime` 이 크래시 대신 오류).
  - 기준값(제안값)을 바꾸는 순서: `docs/api/ERROR_CODES.md`·`REVIEW_CHECKLIST.md` #19 → `PhotoCheck.Rules.DEFAULT`·`PreprocessProperties`·`application.properties`(셋이 같아야 한다, `PreprocessPropertiesTest`) → 폴더 도구와 `PhotoCheckModelTest` 로 실제 사진 확인.

## 실행

```powershell
cd backend
.\gradlew.bat bootRun                                            # profile mock (기본)
.\gradlew.bat bootRun --args="--spring.profiles.active=real"      # real: Python 추론 서비스(inference.base-url, 기본 :8001) 필요. 꺼져 있으면 INFERENCE_UNAVAILABLE
```

- Swagger UI: http://localhost:8080/swagger-ui/index.html · 생성 스펙: http://localhost:8080/v3/api-docs
- Mock 실패 재현: 업로드 파일명에 `fail`이 들어가면 FAILED(`error.code=INFERENCE_FAILED`). 토큰은 `mock.worker.fail-when-filename-contains`, 빈 값이면 비활성.
- Mock 지연: `mock.worker.pending-ms`(기본 2000), `mock.worker.processing-ms`(기본 3000).
- DB 보기: http://localhost:8080/h2-console (mock·real, 이 PC 에서 직접 연 요청만. 터널·프록시를 거친 요청은 `H2ConsoleGuardFilter` 가 404). JDBC URL `jdbc:h2:file:./storage/db/beside-mock` 또는 `beside-real`, 사용자 `sa`, 비밀번호 빈칸. 비우려면 서버를 끄고 `storage/db/` 삭제. 측정표는 `GET /api/v1/admin/runs?format=csv`(관리 페이지 `/admin` 의 버튼, 헤더 = METRICS §1.1)로 뽑는다. 개발 PC 에서는 `job_runs` 에서 `CALL CSVWRITE(...)` 도 된다([README.md](README.md) '측정 내보내기').
- 관리 API `/api/v1/admin/*` 와 `/admin` 페이지에는 Spring 인증 코드가 없다. 배포에서는 Caddy Basic 인증이 막는다. 작업 상태를 바꾸지 않는다(쓰기는 앱 `metrics.csv` 가져오기 `POST /api/v1/admin/client-metrics` 뿐, `client_metrics` 테이블).
- 작업 상세 페이지 `/job/?id=` 와 그 API(태그 quality: `GET·PUT /api/v1/jobs/{id}/ratings[/{rater}]`)도 인증 코드가 없고 배포에서는 Caddy Basic 인증 뒤다(앱은 쓰지 않는다). 페이지는 입력 사진의 이름·크기만 보여 준다(사진을 내주는 엔드포인트는 v1.2 에 없다). 평가 6항목·앱 측정 열 이름은 [docs/METRICS.md](../docs/METRICS.md) §3·§4 그대로, CSV 열 순서는 §3.1·§4.1(이름 변경은 계약 회의).
- GPU 없이 real 시험: 추론 서비스를 패스스루(`BESIDE_SAMPLE_GLB`)로 띄우고 real 로 bootRun → `e2e_mock.ps1`. 절차는 [README.md](README.md) '프로파일 real'. 업로드 모드는 같은 절차에 `--inference.transfer=upload`(+ 양쪽 같은 토큰), [README.md](README.md) '업로드 모드'.

## 테스트

```powershell
cd backend
.\gradlew.bat test                                               # Java 전체: v0 통합, v1 API, 계약, 영속화(재시작·job_runs), events.jsonl, 예외 핸들러, real 워커(가짜 /infer)
.\gradlew.bat test --tests "com.example.mockbackend.JobV1ContractTest"
node --test src/test/js/mock-mvp.test.cjs                        # 브라우저 Mock UI(v1) JS 흐름
node --test src/test/js/admin-format.test.cjs                    # 관리 페이지 포맷 함수(ms·바이트·퍼센트·GPU 카드 문구)
node --test src/test/js/admin-measurement.test.cjs               # 관리 페이지 보고서 패널(평가 요약·metrics.csv 결과 문구·CSV 주소)
node --test src/test/js/job-format.test.cjs src/test/js/qr.test.cjs   # 작업 상세 페이지 규칙(평가자 이름·점수 본문)과 QR 인코더(다시 읽어 확인)
node --test src/test/js/library-core.test.cjs                    # 보관함 페이지 순수 함수(경로·라벨·대기 문구·사진 검사)
node --test src/test/js/share-viewer.test.cjs                    # 공유 뷰어(/s/{token})의 토큰·동작 칩·만료 문구·제품 이벤트(토큰 없음)
$env:BESIDE_MVP_URL = 'http://localhost:8080'                    # 실행 중 서버와 함께 돌릴 때
node --test src/test/js/mock-mvp.test.cjs
Remove-Item Env:BESIDE_MVP_URL
..\scripts\e2e_mock.ps1                                          # 실행 중 서버에 v1 전체 흐름
$env:JAVA_HOME = 'C:\Users\<you>\.jdks\ms-17.0.17'; $env:PREPROCESS_MODELSDIR = 'C:\beside\models'
.\gradlew.bat test                                               # 모델 테스트(@Tag("models"))까지: 실제 YOLOX·U2Net 과 CC0 시험 사진. 모델이 없으면 건너뛴다
.\gradlew.bat preprocessBatch --args="--in src/test/resources/photos --out C:\beside\pre-out"   # 폴더 일괄 도구(전/후 이미지·report.csv·index.html)
```

## 알려진 한계

- `storage/results/sample-dog.glb`(mock 샘플 결과)는 **0바이트** 자리표시 파일이다. mock 흐름의 `asset.bytes` 는 0 이고, 이 파일로는 Unity 로드를 확인할 수 없다. 실제 GLB 는 real 프로파일에서 추론 서비스가 만든다([README.md](README.md) 맨 위).
