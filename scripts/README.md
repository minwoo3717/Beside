# scripts — 실행·운영·측정 스크립트 (공통, 유지 담당: Backend 트랙)

이 폴더의 파일을 쓰임새별로 묶었다. 하위 폴더 `load/`·`perf/`·`fault/` 는 각자 README 가 있다. 저장소 전체의 시험을 어떻게 돌리는지(무엇이 CI 에서 도는지)는 [docs/TESTING.md](../docs/TESTING.md).

## 흐름 확인

실행 중인 Spring 서버에 대해 API v1 전체 흐름을 `curl`로 실행한다: `GET /api/v1/healthz` → `POST /api/v1/jobs`(사진 업로드) → `GET /api/v1/jobs/{id}` 1초 폴링(최대 `-TimeoutSeconds`, 기본 60초) → `GET /api/v1/jobs/{id}/asset?variant=base` 다운로드. 결과 파일과 헤더 덤프는 `scripts/out/`(gitignore)에 남고, 마지막 줄에 측정값 JSON(`uploadMs`, `waitMs`, `downloadMs`, `e2eMs`, `bytes`, `states`)을 출력한다.

| 파일 | 환경 | 비고 |
|---|---|---|
| `e2e_mock.ps1` | Windows PowerShell 5.1+ | `curl.exe`(Windows 10 이상 기본 포함) 사용. mock·real 서버 모두에 쓴다 |
| `e2e_mock.sh` | Git Bash / macOS / Linux | 같은 흐름. `curl`만 필요, `jq` 불필요. 배포 VM 확인에도 쓴다([deploy/README.md](../deploy/README.md) '확인') |

## GPU 로컬 실행 (GPU PC)

| 파일 | 환경 | 비고 |
|---|---|---|
| `run_real.ps1` / `run_real.sh` | Windows PowerShell 5.1+ / Ubuntu | 같은 일을 하는 짝: 추론 서비스(AnimalLift)와 Spring real 을 한 기계에 띄운다. ps1 은 새 창 두 개로 띄우고 두 healthz 를 확인한다(`-SampleGlb` 를 주면 패스스루 — 연동 확인용, 측정 아님. 그 밖에 `-NoPreprocess`·`-InferencePython`·`-Jar`·`-AnimalLiftDir`). sh 는 백그라운드로 띄우고(로그 `logs/`) `run_real.sh stop` 으로 멈춘다(전처리 끄기는 `NO_PREPROCESS=1`). 절차는 [backend/README.md](../backend/README.md) 'GPU PC 에 real 배치' |
| `start_inference_wsl.sh` | WSL2 Ubuntu (GPU PC), Runpod Pod | 추론 서비스만 띄운다. 같은 PC 면 경로 모드, VM 의 Spring 과 Tailscale 로 이으면 `BESIDE_HOST`·`BESIDE_INFERENCE_TOKEN` 으로 업로드 모드([deploy/README.md](../deploy/README.md) 'GPU PC 쪽'). Pod 의 `deploy/runpod/start_pod.sh` 도 model 모드에서 이 스크립트를 부른다 |
| `fetch_models.ps1` / `fetch_models.sh` | Windows / Linux·VM | 대표 사진 검사·전처리 모델(YOLOX-S, U2Net, 약 210 MB)을 공식 릴리스에서 받아 `backend/models/SHA256SUMS` 로 확인한다. 이미 있으면 그대로. `run_real.*`·`deploy_vm.sh`·`sync_standby.sh` 가 부른다 |

## VM 운영 (개발 PC 에서)

| 파일 | 환경 | 비고 |
|---|---|---|
| `deploy_vm.sh` | Git Bash / macOS / Linux | ssh 로 VM 에 들어가 `git pull --ff-only` → `docker compose up -d --build` → healthz. 재시작하면 진행 중 작업이 `INTERNAL_ERROR` 가 되므로 생성 중이 아닐 때. 체크아웃에 `deploy/FREEZE` 가 있으면 ssh 전에 종료 코드 3 으로 멈춘다(긴급 배포 `BESIDE_ALLOW_FROZEN=1`, [deploy/README.md](../deploy/README.md) '배포 동결') |
| `check_public_routes.sh` | Git Bash / macOS / Linux | 떠 있는 서버의 공개 경로를 인증 없이 확인한다: 내부 경로 404, 팀 화면·관리·Grafana 401, 앱 공개 경로가 Spring 까지 가는지, 보안 헤더. VM 배포 뒤·대기 VM 전환 뒤·스테이징 복제본에서 쓴다(2026-11-26 부터 63개). 둘째 인자로 도메인을 그 IP 에 고정한다(`curl --resolve`) |
| `demo_check.sh` | Git Bash / macOS / Linux | 동결 확인·발표 당일 점검(`[--freeze-only] <tag> [photo]`, `BESIDE_VM` 필요). 태그(로컬과 origin)·wave3 포함·VM 커밋(VM 이 돌리는 `backend/`·`deploy/` 만 비교)·태그의 `deploy/FREEZE`·GPU Pod `/healthz` 의 `codeCommit`·공개 healthz·작업 1건을 한 줄씩 PASS/WARN/FAIL/SKIP 로 낸다. ssh 는 한 번, 추론 토큰은 읽지 않는다. 결과 `out/demo-check-<UTC>.txt`. 스크립트와 가짜 시험 `test_demo_check.sh` 는 **[구현됨]**, 실제 실행 결과는 리포에 기록이 없다 — 절차는 [RUNBOOK](../docs/ops/RUNBOOK.md) '발표 당일 GPU 절차' |

## 이중화 (대기 VM, 개발 PC 에서)

| 파일 | 환경 | 비고 |
|---|---|---|
| `sync_standby.sh` | Git Bash / Linux (gcloud 소유자 로그인 + VM SSH 키) | 계획 전환 전에 대기 VM 을 운영 VM 과 같은 커밋·이미지로 맞춘다. 대기 VM 에서 아무것도 띄우지 않고 운영 VM 은 바꾸지 않는다. `DRY_RUN=1` 은 확인과 명령만 |
| `failover_vm.sh` | Git Bash / Linux (gcloud 소유자 로그인 + VM SSH 키) | 계획 전환(`--planned <FROM> <TO>`): 확인 → FROM backend 정지 → 데이터·`.env` 복사 → TO 띄우기 → 고정 IP 옮기기 → 공개 확인 → 역할 바꾸기. 단계마다 UTC 시각을 남긴다. 2026-11-26 전환 훈련 D-1·D-3 에 썼다([docs/ops/2026-11-26_failover-drills.md](../docs/ops/2026-11-26_failover-drills.md)). 절차는 [RUNBOOK](../docs/ops/RUNBOOK.md) '대기 서버로 넘기기·되돌리기'. `deploy/FREEZE` 는 보지 않는다 |

## 기기·Unity

| 파일 | 환경 | 비고 |
|---|---|---|
| `device_session.ps1` | Windows PowerShell + adb | 기기 측정 세션 도구: 기기 확인, logcat 저장, 화면 녹화, 폰의 `metrics.csv` 받기, 관리 API 로 올리기. 출력 `scripts/out/device/<세션>/`(gitignore). 절차는 [RUNBOOK](../docs/ops/RUNBOOK.md) '기기 측정 세션', 2026-11-29 세션 기록은 [docs/ops/data/2026-11-29_device-session/](../docs/ops/data/2026-11-29_device-session/README.md) |
| `metrics_summary.py` | Python 3.10 표준 라이브러리 | 앱 `metrics.csv`([docs/METRICS.md](../docs/METRICS.md) §3) 여러 개를 기기별 markdown 표(n·중앙값·p95·최소·최대)로 요약한다. `--exclude` 로 세션 전 기준 파일의 줄을 뺀다 |
| `build_demo_apk.ps1` | Windows PowerShell + Unity 6 | 시연 APK 를 batchmode 로 빌드한다(`BesideBuild.BuildDemoApk`). 빌드되는 씬 사본에만 시연 서버 주소를 넣는다. 결과 `unity/Builds/BesideApp-demo-<sha>.apk`. 에디터가 이 프로젝트를 열고 있으면 실패한다 |
| `analyze_fur_bench.py` | Python 3 (+ matplotlib, 그래프용) | Unity FurLab 측정 결과(폰에서 공유한 텍스트·CSV) → 표(`summary.csv`·`summary.md`·`unit_costs.md`)·그래프. 유지 담당: Unity 트랙 |
| `make_rating_set.py` | Python 3 (+ Pillow, board.png 용) | 털 조건별 스크린샷으로 블라인드 화질 평가 세트 만들기(`prepare`)·점수 집계(`score`). 유지 담당: Unity 트랙 |

## 측정

| 폴더 | 무엇 | 안내 |
|---|---|---|
| `load/` | 배포 VM 부하 시험: k6 스크립트, 수집기 `collect.py`, 트래픽·상한 모형, 장애 도우미와 그 시험 | [load/README.md](load/README.md), VM 절차 [deploy/loadtest/README.md](../deploy/loadtest/README.md) |
| `perf/` | 개발 PC 루프백 벤치마크: 백엔드 버전(커밋)별 jar 를 같은 시나리오로 재고 A4 PDF 보고서를 만든다(Python 3.10+ 표준 라이브러리, 서버를 직접 띄운다). 버전 목록 [docs/perf/versions.json](../docs/perf/versions.json) | [perf/README.md](perf/README.md) |

## 장애 훈련

| 폴더 | 무엇 | 안내 |
|---|---|---|
| `fault/` | `vm_drill.sh`(VM 에서 장애 주입, **일회성** — 2026-11-20 장애 훈련·2026-11-21 5차 장애 재현), `drill_client.py`(GCP 밖 외부 탐침, 대기 VM 전환 절차에서도 씀) | [fault/README.md](fault/README.md) |

## 일회성 확인

| 파일 | 환경 | 비고 |
|---|---|---|
| `queue_cap_local.ps1` | Windows PowerShell 5.1 + 로컬 mock 서버 | 큐 상한(안건 #21)의 로컬 동작 확인: 상한까지 202, 그다음 503 `QUEUE_FULL` + `Retry-After`, 상한이 찬 동안 retry 503, 풀리면 다시 202. 동작 확인용이고 용량 결과가 아니다. 결과 [docs/perf/load/2026-11-20_queue-cap-local.md](../docs/perf/load/2026-11-20_queue-cap-local.md) |

## 시험 (VM·GCP 없이, 가짜 도구로)

모두 Linux·WSL 의 bash(GNU coreutils, python3)에서 돈다. `test_*.sh` 9개는 모두 CI(backend-ci)의 'VM operations scripts against stubs' 단계에서, `test_metrics_summary.py` 는 'load-test tools' 단계에서 돈다([.github/workflows/backend-ci.yml](../.github/workflows/backend-ci.yml)).

| 파일 | 시험하는 것 |
|---|---|
| `test_deploy_vm.sh` | `deploy_vm.sh`: Caddyfile 이 다르면 caddy 재시작, 전처리 모델 받기, `.env` 읽기, `deploy/FREEZE` 가드 |
| `test_demo_check.sh` | `demo_check.sh`: 가짜 origin·VM 클론·ssh·curl 로 단계별 판정, 추론 토큰이 어디에도 나오지 않는지 |
| `test_watchdog.sh` | `deploy/watchdog/beside-watchdog.sh`: 재시작·알림 판단(health 3번 실패, 재시작 반복 🧱, 디스크, 백업 멈춤) |
| `test_offsite_backup.sh` | `deploy/backup/offsite_backup.sh`: 버킷 업로드 순서·한 번만, 실패 뒤 다시 보내기, 5분 판 |
| `test_block_metadata.sh` | `deploy/backup/block-metadata.sh`: `DOCKER-USER` 규칙 한 번만, 53(DNS) 열어 둠, check·remove |
| `test_gcp_ops.sh` | `deploy/gcp/{snapshot_schedule,backup_bucket,uptime_check}.sh`: `DRY_RUN`, 처음·두 번째 실행, pause·resume, 메일 주소를 출력하지 않음 |
| `test_clone_vm.sh` | `deploy/gcp/clone_vm.sh`·`deploy/standby/clone_init.sh`: 격리된 복제본, `beside-<역할>` 이 아닌 호스트(운영 VM)에서는 거부 |
| `test_failover_vm.sh` | `failover_vm.sh --planned`: 거부 조건, 단계 순서, 고정 IP 옮기기 |
| `test_sync_standby.sh` | `sync_standby.sh`: 거부 조건, `DRY_RUN`, 단계 순서, 빌드 표지 |
| `test_metrics_summary.py` | `metrics_summary.py`(`python -I -m unittest discover -s scripts -p "test_metrics_summary.py"`) |

## 명령 예

```powershell
cd backend; .\gradlew.bat bootRun                  # 터미널 1
.\scripts\e2e_mock.ps1                             # 터미널 2: 1x1 PNG 두 장을 만들어 업로드
.\scripts\e2e_mock.ps1 -Photos C:\photos\dog1.jpg, C:\photos\dog2.jpg
.\scripts\e2e_mock.ps1 -BaseUrl http://192.168.0.10:8080   # 다른 기기에서 보는 PC 주소로 점검
.\scripts\e2e_mock.ps1 -Photos C:\photos\fail-dog.jpg      # 파일명에 fail → FAILED 흐름(종료 코드 1)
```

```bash
scripts/e2e_mock.sh
scripts/e2e_mock.sh http://localhost:8080 ~/photos/dog1.jpg ~/photos/dog2.jpg
```

GPU PC 에서 real 프로파일(실제 모델 E2E):

```powershell
.\scripts\run_real.ps1                                                     # 추론 서비스 + Spring real, 각각 새 창
.\scripts\run_real.ps1 -SampleGlb C:\beside\sample.glb -NoPreprocess       # 모델 없이 연동만 확인(대표 사진 검사도 끔: e2e 의 1x1 시험 사진이 걸리지 않게)
.\scripts\run_real.ps1 -InferencePython C:\miniconda3\envs\beside-infer\python.exe -Jar C:\beside\Beside\backend\build\libs\mock-backend-0.0.1-SNAPSHOT.jar
.\scripts\e2e_mock.ps1 -BaseUrl http://192.168.0.20:8080 -Photos C:\photos\dog1.jpg -TimeoutSeconds 600   # real 은 수 분, 실제 사진으로
```

`e2e_mock.*` 의 종료 코드 0은 COMPLETED와 다운로드 성공, 1은 FAILED·타임아웃·HTTP 오류다. 다운로드한 GLB가 0바이트이면 경고를 출력한다. mock 워커는 리포의 `backend/storage/results/sample-dog.glb` 를 결과로 돌려주는데 이 파일이 0바이트라, mock 서버에서는 이 경고가 난다(알려진 한계).

털 측정 분석 (Unity 트랙, [unity/experiments/2026-11-03_fur-benchmark.md](../unity/experiments/2026-11-03_fur-benchmark.md)):

```bash
pip install matplotlib   # 그래프만 필요, 없으면 표만 쓴다
python scripts/analyze_fur_bench.py unity/experiments/2026-11-03_fur-benchmark/data/method_*.csv \
       unity/experiments/2026-11-03_fur-benchmark/data/optim_*.csv --out fur_report
python scripts/make_rating_set.py prepare <스크린샷 폴더> --out rating --distance near
python scripts/make_rating_set.py score rating
```

위 첫 명령은 기록된 원본 CSV 4개로 `data/summary.csv`·`data/unit_costs.md` 를 같은 내용으로 다시 만든다(2026-11-21 확인, 줄 끝 제외). `fur_report/`, `rating/`, `fur_bench/` 은 커밋하지 않는다(.gitignore).
