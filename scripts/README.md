# scripts — 전체 흐름 확인 스크립트 (공통, 유지 담당: Backend 트랙)

실행 중인 Spring 서버에 대해 API v1 전체 흐름을 `curl`로 실행한다: `GET /api/v1/healthz` → `POST /api/v1/jobs`(사진 업로드) → `GET /api/v1/jobs/{id}` 1초 폴링(최대 `-TimeoutSeconds`, 기본 60초) → `GET /api/v1/jobs/{id}/asset?variant=base` 다운로드. 결과 파일과 헤더 덤프는 `scripts/out/`(gitignore)에 남고, 마지막 줄에 측정값 JSON(`uploadMs`, `waitMs`, `downloadMs`, `e2eMs`, `bytes`, `states`)을 출력한다.

| 파일 | 환경 | 비고 |
|---|---|---|
| `e2e_mock.ps1` | Windows PowerShell 5.1+ | `curl.exe`(Windows 10 이상 기본 포함) 사용. mock·real 서버 모두에 쓴다 |
| `e2e_mock.sh` | Git Bash / macOS / Linux | `curl`만 필요, `jq` 불필요 |
| `run_real.sh` | Ubuntu (GPU PC) | 같은 기계에 추론 서비스(AnimalLift)와 Spring real 을 백그라운드로 띄운다. 로그 `logs/`, 멈춤은 `run_real.sh stop` |
| `start_inference_wsl.sh` | WSL2 Ubuntu (GPU PC) | 추론 서비스만 띄운다. 같은 PC 면 경로 모드, VM 의 Spring 과 Tailscale 로 이으면 `BESIDE_HOST`·`BESIDE_INFERENCE_TOKEN` 으로 업로드 모드([deploy/README.md](../deploy/README.md)) |
| `deploy_vm.sh` | Git Bash / macOS / Linux (개발 PC) | ssh 로 VM 에 들어가 `git pull --ff-only` → `docker compose up -d --build` → healthz. 재시작하면 진행 중 작업이 `INTERNAL_ERROR` 가 되므로 생성 중이 아닐 때. 체크아웃에 `deploy/FREEZE` 가 있으면 ssh 전에 종료 코드 3 으로 멈춘다(긴급 배포 `BESIDE_ALLOW_FROZEN=1`, [deploy/README.md](../deploy/README.md) '배포 동결') |
| `demo_check.sh` | Git Bash / macOS / Linux (개발 PC) | 동결 확인·발표 당일 점검(`[--freeze-only] <tag> [photo]`, `BESIDE_VM` 필요). 태그(로컬과 origin)·wave3 포함·VM 커밋(VM 이 돌리는 `backend/`·`deploy/` 만 비교)·태그의 `deploy/FREEZE`·GPU Pod `/healthz` 의 `codeCommit`·공개 healthz·작업 1건을 한 줄씩 PASS/WARN/FAIL/SKIP 로 낸다. ssh 는 한 번, 추론 토큰은 읽지 않는다. 결과 `out/demo-check-<UTC>.txt`. 가짜 시험 `test_demo_check.sh` 는 CI 도 돌린다 [구현됨], 실제 실행 [계획]([RUNBOOK](../docs/ops/RUNBOOK.md) '발표 당일 GPU 절차') |
| `test_deploy_vm.sh`, `test_watchdog.sh`, `test_offsite_backup.sh`, `test_block_metadata.sh`, `test_gcp_ops.sh` | Linux·WSL (bash, GNU coreutils, python3) | VM·GCP 없이 가짜 `ssh`·`docker`·`curl`·`gcloud`·`iptables`·`df` 로 `deploy_vm.sh` 와 운영 대응 스크립트([deploy/README.md](../deploy/README.md) '운영 대응 설치')의 판단을 시험한다. 다섯 모두 CI(backend-ci)도 돌린다 |
| `fetch_models.ps1` / `fetch_models.sh` | Windows / Linux·VM | 대표 사진 검사·전처리 모델(YOLOX-S, U2Net, 약 210 MB)을 공식 릴리스에서 받아 `backend/models/SHA256SUMS` 로 확인한다. 이미 있으면 그대로. `run_real.*`·`deploy_vm.sh` 가 부른다 |
| `run_real.ps1` | Windows PowerShell 5.1+ (GPU PC) | 추론 서비스(uvicorn, 127.0.0.1:8001)와 Spring real 을 새 창 두 개로 띄우고 두 healthz 를 확인한다. `-SampleGlb` 를 주면 패스스루(연동 확인용, 측정 아님). 절차는 [backend/README.md](../backend/README.md) 'GPU PC 에 real 배치' |
| `analyze_fur_bench.py` | Python 3 (+ matplotlib, 그래프용) | Unity FurLab 측정 결과(폰에서 공유한 텍스트·CSV) → 표(`summary.csv`·`summary.md`·`unit_costs.md`)·그래프. 유지 담당: Unity 트랙 |
| `make_rating_set.py` | Python 3 (+ Pillow, board.png 용) | 털 조건별 스크린샷으로 블라인드 화질 평가 세트 만들기(`prepare`)·점수 집계(`score`). 유지 담당: Unity 트랙 |
| `perf/` | Python 3.10+ 표준 라이브러리 (Windows·Linux·macOS) | 백엔드 버전(커밋)별 jar 를 만들어 같은 시나리오로 재고 한국어 A4 PDF 보고서를 만든다. 서버를 직접 띄우므로 실행 중인 서버가 필요 없다. 버전 목록 [docs/perf/versions.json](../docs/perf/versions.json), 사용법 [perf/README.md](perf/README.md) |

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

종료 코드 0은 COMPLETED와 다운로드 성공, 1은 FAILED·타임아웃·HTTP 오류다. 다운로드한 GLB가 0바이트이면 경고를 출력한다(`backend/storage/results/sample-dog.glb` 교체 필요).

털 측정 분석 (Unity 트랙, [unity/experiments/2026-11-03_fur-benchmark.md](../unity/experiments/2026-11-03_fur-benchmark.md)):

```bash
pip install matplotlib   # 그래프만 필요, 없으면 표만 쓴다
python scripts/analyze_fur_bench.py unity/experiments/2026-11-03_fur-benchmark/data/method_*.csv \
       unity/experiments/2026-11-03_fur-benchmark/data/optim_*.csv --out fur_report
python scripts/make_rating_set.py prepare <스크린샷 폴더> --out rating --distance near
python scripts/make_rating_set.py score rating
```

위 첫 명령은 기록된 원본 CSV 4개로 `data/summary.csv`·`data/unit_costs.md` 를 같은 내용으로 다시 만든다(2026-11-21 확인, 줄 끝 제외). `fur_report/`, `rating/`, `fur_bench/` 은 커밋하지 않는다(.gitignore).
