# 시험 한눈에

이 리포의 자동 시험을 어디서 어떻게 돌리는지 한 표로 모았다. 각 트랙의 자세한 명령은 [backend/CLAUDE.md](../backend/CLAUDE.md) '테스트', [scripts/load/README.md](../scripts/load/README.md), [scripts/perf/README.md](../scripts/perf/README.md), [generation/CLAUDE.md](../generation/CLAUDE.md), [scripts/README.md](../scripts/README.md) '시험' 에 있다. 명령은 리포 루트에서 친다(backend 만 `backend/` 에서).

## CI 는 하나다: backend-ci

[.github/workflows/backend-ci.yml](../.github/workflows/backend-ci.yml) 은 `main` 으로의 push 와 `main` 대상 PR 에서 돈다. 이름은 backend-ci 지만 backend 만이 아니라 부하 도구, VM 운영 스크립트, GPU Pod 스크립트, 추론 서비스, 3D 평가 도구의 시험까지 돈다. 작업은 둘이다.

- **gradle test + node test**(ubuntu-24.04): gradle test → node test(mock-mvp 하나) → load-test tools → VM operations scripts against stubs → systemd 단위 검사(`systemd-analyze verify`) → Runpod Pod scripts(`bash -n` + 감독 루프 시험) → Pod log shipper → inference service → evaluation tools.
- **docker build + compose/Caddy config**: backend 이미지 빌드와 기동 확인(비 root, 전처리 모델 없을 때 시작 거부, prod 에서 H2 파일 없을 때 시작 거부), compose·`.env.example`·monitoring 프로필 설정 검사, Caddyfile 검사, 로그·추적·Grafana 공급 파일 검사(Loki·Alloy·Tempo·promtool), Alloy 의 Pod 로그·span 받기, 마지막으로 `deploy/test_caddy_routes.sh`.

## 표

| 명령 | 대상 | 필요한 것 | CI 에서 도는지 | 로컬 전용 이유 |
|---|---|---|---|---|
| `cd backend && ./gradlew test`(Windows `.\gradlew.bat test`) | backend Java 전체: v0·v1 API, 계약, 영속화, 측정 기록, 예외 처리, real 워커(가짜 `/infer`), 전처리 코어 등 | JDK 17 | 예 — 'gradle test' 단계 | — |
| 같은 명령 + 모델 폴더(`-Dbeside.models=<dir>` 또는 `PREPROCESS_MODELSDIR`) | 모델 시험 `@Tag("models")` 3개(`OnnxModelsTest`·`PhotoCheckModelTest`·`CutoutModelTest`): 실제 YOLOX·U2Net 과 CC0 시험 사진 | `scripts/fetch_models.*` 로 받은 모델(약 210 MB), Windows 는 msvcp140 14.40 이상 JDK([backend/CLAUDE.md](../backend/CLAUDE.md)) | 아니오 — CI 에는 모델이 없어 건너뛴다 | 모델 파일을 리포에 두지 않는다([backend/models/README.md](../backend/models/README.md)) |
| `node --test backend/src/test/js/mock-mvp.test.cjs` | 브라우저 Mock UI(v1) JS 흐름. `BESIDE_MVP_URL` 을 주면 떠 있는 서버와 함께 | Node(CI 는 22) | 예 — 'node test' 단계 | — |
| `node --test backend/src/test/js/<이름>.test.cjs` — admin-format, admin-measurement, job-format, library-core, qr, share-viewer | 관리 페이지·작업 상세·보관함·공유 뷰어의 JS 함수 | Node | 아니오 | CI 의 node 단계가 `mock-mvp.test.cjs` 하나만 돈다 |
| `python3 -I -m unittest discover -s scripts/load -p "test_*.py"` | 부하 도구: model(`--queue-*` 포함), cap_model, collect, f3_throttled, f4_abort, make_fixtures | Python 3 표준 라이브러리 | 예 — 'load-test tools' 단계 | — |
| `node --test scripts/load/*.test.mjs` | k6 스크립트(대역 모듈 + 가짜 API 서버) | Node | 예 — 'load-test tools' 단계 | — |
| `python3 -I -m unittest discover -s scripts -p "test_metrics_summary.py"` | `scripts/metrics_summary.py`(앱 `metrics.csv` 요약) | Python 3.10 표준 라이브러리 | 예 — 'load-test tools' 단계 | — |
| `python -m unittest discover -s scripts/perf -p "test_*.py"` | 루프백 벤치마크 도구 7개 시험(fixtures·httpbench·procs·report·run·scenarios·stats) | Python 3.10+ 표준 라이브러리. Windows·Linux(`test_procs.py` 는 `os.name` 으로 갈린다) | 아니오 | CI 단계에 없다(backend-ci.yml 에 `scripts/perf` 가 없다) |
| `bash scripts/test_<이름>.sh` — deploy_vm, demo_check, watchdog, offsite_backup, block_metadata, gcp_ops, clone_vm, failover_vm, sync_standby (9개) | `scripts/` 와 `deploy/` 의 운영 스크립트를 가짜 ssh·docker·curl·gcloud·iptables 로 | Linux·WSL bash, GNU coreutils, python3 | 예 — 'VM operations scripts against stubs' 단계 | — |
| `bash deploy/runpod/test_start_pod_supervisor.sh` | Pod 의 `start_pod.sh`·감독 루프(`supervise_inference.sh`)·로그 보내기 플래그. 가짜 서비스·Tailscale, 127.0.0.1 밖으로 나가지 않음 | Linux bash, python3, curl, flock(WSL 가능) | 예 — 'Runpod Pod scripts' 단계 | — |
| `python -I deploy/runpod/test_ship_logs.py` | Pod 로그 보내기 `ship_logs.py`(가짜 Loki) | Python 3 표준 라이브러리 | 예 — 'Pod log shipper' 단계(Python 3.10) | — |
| `python -I -m unittest discover -s generation/inference_service -p test_app.py` | 추론 서비스 `app.py`(모델은 가짜) | fastapi·httpx·python-multipart(CI 가 설치) | 예 — 'inference service' 단계 | — |
| `python -I -m unittest discover -s generation/tools -p "test_*.py"` | 3D 평가 도구(eval3d·fetch_eval_photos·render_compare) | numpy·Pillow, 네트워크 없음 | 예 — 'evaluation tools' 단계 | — |
| `bash deploy/test_caddy_routes.sh` | `deploy/Caddyfile` 경로 규칙(404·401·공개·413), 가짜 백엔드 앞의 같은 Caddyfile | Linux, docker, python3, curl | 예 — docker 작업의 'Caddy route rules' 단계 | — |

자동 시험이 아닌 확인(떠 있는 서버·VM·GPU Pod 가 있어야 해서 CI 에서 돌지 않는다):

| 명령 | 대상 | 필요한 것 |
|---|---|---|
| `scripts/e2e_mock.ps1` / `scripts/e2e_mock.sh` | API v1 전체 흐름 한 번 | 떠 있는 서버 |
| `bash scripts/check_public_routes.sh [주소] [IP]` | 공개 경로 404·401·공개·보안 헤더 | 배포된 서버 |
| `scripts/queue_cap_local.ps1` | 큐 상한 거절·retry·회복(일회성, [결과](perf/load/2026-11-20_queue-cap-local.md)) | 상한을 켠 로컬 mock 서버 |
| `scripts/demo_check.sh [--freeze-only] <tag> [photo]` | 동결·발표 당일 점검 | 개발 PC 의 ssh·태그, VM, GPU Pod |
| `node validate.cjs …`([generation/experiments/2026-11-27_glb-validator.md](../generation/experiments/2026-11-27_glb-validator.md)) | 운영 GLB 의 gltf-validator·GLB_SPEC 검사 | 다른 폴더에 받은 npm `gltf-validator` |

Unity 프로젝트에는 자동 시험 파일이 없다. 기기 확인은 [unity/README.md](../unity/README.md) 의 [검증됨]·[미검증] 줄과 [unity/CHANGELOG.md](../unity/CHANGELOG.md) 에 적는다.

## 문서를 읽는 시험 — 이 문서를 고치면 시험도 본다

| 시험 | 읽는 문서 | 무엇을 맞추나 |
|---|---|---|
| `backend/.../JobV1ContractTest` | [docs/api/openapi.yaml](api/openapi.yaml) | springdoc 이 만든 `/v3/api-docs` 와 계약 문서. 문서만 고쳐도 gradle 이 시험을 다시 돌린다(`build.gradle.kts` 의 `inputs.file`) |
| `backend/.../ErrorCodesDocumentTest` | [docs/api/ERROR_CODES.md](api/ERROR_CODES.md) | 문서의 코드 목록과 `exception/ErrorCode` 가 1:1 (같은 `inputs.file`) |
| `scripts/load/test_collect.py` | [docs/METRICS.md](METRICS.md) 의 `beside.jobs.refused` 행, [scripts/load/README.md](../scripts/load/README.md) | 거절 카운터 이름이 METRICS 행과 같은지, README 가 적은 CSV 수와 'GC 뒤 힙 < 75 %' 기준이 `collect.py` 와 같은지 |
| `scripts/load/failure.test.mjs` | [scripts/load/README.md](../scripts/load/README.md) | README 의 F3 명령 블록이 `failure/f3_uploads.js`·`failure/f3_throttled.py` 의 것과 같은지 |
| `scripts/load/test_cap_model.py` | `docs/perf/load/data/2026-11-20_queue-cap/cap_model-output.txt` | [큐 상한 회의 자료](perf/load/2026-11-20_queue-cap.md)가 인용하는 출력 중 난수가 없는 절(1~4)이 지금 `cap_model.py` 가 내는 것과 같은지. 부하 시험 실행 폴더가 없는 체크아웃에서는 건너뛴다 |
| `scripts/load/test_model.py` | (파일을 읽지는 않는다) | [TRAFFIC_MODEL.md](perf/load/TRAFFIC_MODEL.md) §3·§5 의 수치를 시험 안에 옮겨 적고 `model.py` 결과와 비교한다. 문서 수치를 바꾸면 시험의 기대값도 고친다 |
