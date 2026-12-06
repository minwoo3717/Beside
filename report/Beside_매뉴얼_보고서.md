# Beside 매뉴얼 보고서

**설치·실행·사용 안내**

중앙대학교 소프트웨어학부 캡스톤디자인 2026 · 03분반 7조 · 멘토 우승진

팀 Beside — 이민우 · 정병학 · 이상헌

2026-12-06 · 저장소 [github.com/minwoo3717/Beside](https://github.com/minwoo3717/Beside) · 코드 기준은 발표 전 동결 태그 `demo-1204`

---

## 1. 개요

이 매뉴얼은 Beside(사진 한 장으로 반려동물 3D를 만들어 AR로 배치하는 서비스)를 설치·실행·사용하는 방법을 설명한다. 목적에 따라 아래 세 가지 중 하나를 고른다.

| 하고 싶은 것 | 필요한 것 | 볼 절 |
|---|---|---|
| A. 앱만 써 보기 | ARCore를 지원하는 Android 14 이상 폰, 앱 APK, 켜 있는 서버 주소 | 6·7절 |
| B. 내 PC에서 개발·시험(GPU 없이) | JDK 17, Node.js 20 이상, (앱까지 보려면) Unity 6 | 4.1·6·9절 |
| C. 실제 3D 모델까지 전체 구성 | NVIDIA GPU(또는 Runpod GPU Pod), Python 3.10, Docker, Tailscale | 4.2~4.4·5절 |

- **구성 요소**: Unity Android 앱 → Spring Boot 공개 API 서버 → FastAPI 추론 서비스(AnimalLift). 앱은 공개 API(v1)만 부르고, 추론 서비스는 서버만 부른다.
- **저장소**: github.com/minwoo3717/Beside(공개). 기준 코드는 발표 전 동결 태그 `demo-1204`다.

```
git clone https://github.com/minwoo3717/Beside.git
```

> Windows에서는 공백·한글이 없는 경로(예: `C:\beside\Beside`)에 받는다. 한글 경로에서는 모델의 이미지 로더와 Android Gradle 빌드가 실패할 수 있다.

> 팀 운영 서버는 `https://beside-team.duckdns.org`다. GPU는 비용 때문에 시연할 때만 켜고, 꺼져 있으면 생성 작업이 최대 30분 기다린 뒤 실패한다. 운영 자원은 학기가 끝나면 지운다.

## 2. 필요 환경과 버전

버전은 저장소의 설정 파일과 CI에서 확인한 값이다. 표에 없는 버전은 시험하지 않았다.

| 대상 | 필요한 것 |
|---|---|
| 백엔드 빌드·시험 | JDK 17(CI는 Temurin 17). Windows에서 사진 검사(ONNX Runtime)를 켜려면 msvcp140 14.40 이상을 가진 JDK(예: Microsoft Build of OpenJDK 17) |
| 브라우저 Mock UI·JS 시험 | Node.js 20 이상(CI는 22), npm 설치는 필요 없음 |
| 추론 서비스·3D 도구 | Python 3.10. 실제 모델은 NVIDIA GPU + conda Python 3.10.20 + PyTorch 2.4.0(CUDA 12.4). GPU는 Ampere·Ada 계열(A40, RTX A5000·A6000, RTX 4090 등)이고, RTX 5090 같은 Blackwell은 PyTorch 2.4가 지원하지 않는다 |
| 모델 파일 | AnimalLift 체크포인트 약 2.3 GB(Hugging Face `Chunyi99/AnimalLift`), 사진 검사 모델(YOLOX-S·U²-Net ONNX) 약 210 MB. 둘 다 저장소에 없고 스크립트로 받는다 |
| Unity 앱 | Unity 6000.6.0f1 + Android Build Support(OpenJDK·SDK·NDK 포함). 패키지는 프로젝트를 열면 자동 설치된다(AR Foundation 6.6, ARCore XR Plugin 6.6, XR Interaction Toolkit 3.6, glTFast, Newtonsoft Json). NativeGallery는 저장소에 들어 있다 |
| 폰 | ARCore를 지원하는 Android 14(API 34) 이상. 확인한 기기는 Samsung Galaxy SM-S947N |
| 서버 배포 | Ubuntu 24.04, 2 vCPU·4 GB 이상(운영은 8 GB), 디스크 30 GB, Docker Engine + Compose v2, 도메인, Tailscale |
| 부하 시험 | k6 v2.3.0 |

## 3. 저장소 구조

트랙마다 폴더가 나뉘고, 폴더마다 README가 자세한 절차를 담고 있다.

| 폴더 | 내용 | 자세한 문서 |
|---|---|---|
| `backend/` | Spring Boot 3.2 공개 API 서버(API v1), mock·real 워커, 브라우저 Mock UI·관리 화면 | [backend/README.md](../backend/README.md) |
| `unity/` | Unity 6 Android AR 앱(앱 코드는 `Assets/Beside`), 털 렌더링 문서, 앱 실험 기록 | [unity/README.md](../unity/README.md) |
| `generation/` | FastAPI 추론 서비스(AnimalLift), GLB 변환·리깅·평가 도구, 3D 실험 기록 | [ANIMALLIFT_SETUP.md](../generation/inference_service/ANIMALLIFT_SETUP.md) |
| `deploy/` | Docker Compose, Caddy, 백업·감시·모니터링 설정, GCP·Runpod 스크립트 | [deploy/README.md](../deploy/README.md) |
| `scripts/` | 전체 흐름 확인(`e2e_mock`), 실행·배포·전환, 기기 측정·시연 APK 빌드, 부하·장애 도구 | [scripts/README.md](../scripts/README.md) |
| `docs/` | API 계약(`openapi.yaml`)·오류 코드, GLB 명세, 측정 항목, 아키텍처, 운영·성능 기록 | [docs/README.md](../docs/README.md) |
| `report/` | 보고서와 발표 근거 자료 | [report/README.md](README.md) |

저장소에 없는 것: AnimalLift 코드·가중치, 사진 검사 ONNX 모델, 리깅 템플릿(SMAL 파생, 연구·비상업 조건), 비밀값(`deploy/.env`), 빌드된 APK.

## 4. 서버 설치와 실행

> GPU 없이 돌아가는 Mock 서버로 먼저 전체 흐름을 확인하고, 그다음 실제 모델(real)과 클라우드 배포로 넘어간다. 앱은 어느 서버에 붙든 코드가 같다.

### 4.1 백엔드 빠른 시작(Mock, GPU 없이)

```
cd C:\beside\Beside\backend
.\gradlew.bat test        # 전체 시험
.\gradlew.bat bootRun     # profile mock, http://localhost:8080
```

Linux·macOS에서는 `./gradlew test`, `./gradlew bootRun`이다. `Started MockBackendApplication`이 나오면 아래 주소를 쓸 수 있다.

| 주소 | 내용 |
|---|---|
| `http://localhost:8080/` | 브라우저 Mock UI: 사진 업로드부터 결과까지 |
| `http://localhost:8080/api/v1/healthz` | `{"status":"ok","profile":"mock","workerType":"mock"}` |
| `http://localhost:8080/swagger-ui/index.html` | API v1 스펙 |
| `http://localhost:8080/admin` | 관리 대시보드: 상태별 작업 수·대기열·디스크, 측정표 CSV |
| `http://localhost:8081/actuator/prometheus` | 운영 지표(관리 포트 8081 전용) |
| `http://localhost:8080/h2-console` | DB 보기(이 PC에서만). JDBC `jdbc:h2:file:./storage/db/beside-mock`, 사용자 `sa`, 비밀번호 없음 |

다른 터미널에서 전체 흐름을 한 번에 확인한다. 결과는 `scripts/out/`에 남는다.

```
.\scripts\e2e_mock.ps1                                  # healthz → 업로드 → 상태 확인 → GLB 다운로드
.\scripts\e2e_mock.ps1 -Photos C:\photos\dog1.jpg
.\scripts\e2e_mock.ps1 -Photos C:\photos\fail-dog.jpg   # 파일 이름에 fail → 실패 흐름 시험
```

- Mock 작업은 PENDING 2초 → PROCESSING 3초 → COMPLETED로 진행한다. 파일 이름에 `fail`이 들어가면 `INFERENCE_FAILED`로 실패해 앱의 실패·재시도 화면을 시험할 수 있다.
- Mock 결과 파일 `backend/storage/results/sample-dog.glb`는 0바이트 자리표시 파일이다. Mock으로 앱에서 모델까지 보려면 각자 PC에서 이 파일을 유효한 GLB로 바꾼다(커밋하지 않는다).

### 4.2 실제 모델 연결(real, GPU PC 한 대)

AnimalLift를 한 번 설치한다. 경로에 공백·한글이 없어야 한다.

```
cd C:\beside
git clone https://github.com/Chuny1/AnimalLift.git
cd AnimalLift
conda create -n animallift python=3.10.20 pip -y
conda activate animallift
python -m pip install -r requirements.txt              # PyTorch 2.4.0 + CUDA 12.4
hf download Chunyi99/AnimalLift --local-dir ckpt       # ckpt/latest.pt
python test.py --max_images 1 --batch_size 1          # 원본이 먼저 도는지 확인
python -m pip install -r C:\beside\Beside\generation\inference_service\requirements.txt
python -m pip install -r C:\beside\Beside\generation\tools\requirements.txt
```

추론 서비스와 Spring(real)을 한 번에 띄운다. 사진 검사 모델(약 210 MB)은 스크립트가 알아서 받는다.

```
cd C:\beside\Beside
.\scripts\run_real.ps1 -AnimalLiftDir C:\beside\AnimalLift -InferencePython C:\miniconda3\envs\animallift\python.exe
.\scripts\e2e_mock.ps1 -BaseUrl http://localhost:8080 -Photos C:\photos\dog1.jpg -TimeoutSeconds 600
```

- 추론 창에 `model loaded … on cuda`가 뜨면 준비된 것이다. `http://127.0.0.1:8001/healthz`의 `modelLoaded: true`로도 확인한다. 그 전 요청은 `INFERENCE_UNAVAILABLE`이 된다.
- Ubuntu에서는 `./scripts/run_real.sh ~/AnimalLift "$(which python)"`로 띄우고 `./scripts/run_real.sh stop`으로 멈춘다.
- GPU 없이 연동만 확인하려면 `-SampleGlb <유효한 .glb>`를 준다. 모델 대신 그 파일을 돌려주는 패스스루라 측정값이 아니다.
- **리깅**: 환경 변수 `BESIDE_RIG_TEMPLATE`에 리깅 템플릿(.glb)을 주면 모든 결과에 뼈대와 동작이 붙는다. 템플릿은 SMAL 파생이라 저장소에 없고, 없으면 정적 GLB가 나오며 앱은 동작 버튼을 숨긴다.
- 3D는 사진 첫 장만 쓴다. 배경이 단순하고 몸 전체가 보이는 사진이 결과가 좋다.

### 4.3 클라우드 VM 배포(운영 구성)

운영에서는 Spring을 VM 한 대에 Docker Compose로 올리고, GPU 추론은 Tailscale 사설망 너머의 GPU 서버에서 부른다(업로드 모드).

1. **VM 준비**: Ubuntu 24.04, 클라우드 방화벽은 TCP 80·443만 연다(8080은 열지 않는다). Docker Engine과 Compose 플러그인을 설치한다.
2. **도메인**: DuckDNS 등에서 도메인이 VM 고정 IP를 가리키게 한다. HTTPS 인증서는 Caddy가 처음 뜨면서 자동으로 받는다.
3. **Tailscale**: VM에서 `curl -fsSL https://tailscale.com/install.sh | sh` 뒤 `sudo tailscale up --hostname=beside-vm --accept-dns=false`.
4. **리포와 비밀값**: 아래처럼 받고 `deploy/.env`를 채운다.
5. **띄우기**(리포 루트에서): 운영 프로파일은 DB 파일이 없으면 시작을 거부하므로, 새 서버의 첫 시작에만 변수를 붙인다.
6. **확인**(개발 PC에서): healthz, 공개 경로 검사, 사진 1건 생성.

```
git clone https://github.com/minwoo3717/Beside.git ~/Beside && cd ~/Beside
cp deploy/.env.example deploy/.env && chmod 600 deploy/.env
docker run --rm caddy:2.11.7 caddy hash-password --plaintext '팀 비밀번호'   # → BASIC_AUTH_HASH
openssl rand -hex 32                                                        # → INFERENCE_TOKEN
```

| `deploy/.env` 변수 | 값 |
|---|---|
| `BESIDE_DOMAIN` | 도메인(스킴·경로 없이) |
| `BASIC_AUTH_USER` / `BASIC_AUTH_HASH` | 관리 화면용 팀 계정. 해시는 작은따옴표로 감싼다(`'$2a$14$...'`) |
| `INFERENCE_BASE_URL` | `http://<GPU 서버의 Tailscale IP>:8002`(Runpod Pod) 또는 `:8001`(GPU PC) |
| `INFERENCE_TOKEN` | 긴 무작위 문자열. GPU 쪽 토큰과 같아야 한다 |
| `NOTIFY_WEBHOOK_URL` | (선택) Discord 웹훅. 작업 완료·실패, GPU 연결·끊김 알림 |
| `ADMISSION_MAX_PENDING` | (선택) 대기열 상한. 비우면 꺼짐. 상한을 아는 앱 빌드를 깐 뒤 19로 켠다 |
| `GRAFANA_ADMIN_PASSWORD` | 모니터링을 쓸 때만(5절) |

```
scripts/fetch_models.sh backend/models
STORAGE_DB_CREATE_IF_MISSING=true docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d --build
docker compose -f deploy/docker-compose.yml --env-file deploy/.env ps    # backend 가 healthy 가 되면
docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d # 변수 없이 한 번 더
```

```
D=https://<도메인>
curl $D/api/v1/healthz                       # {"status":"ok","profile":"real,prod","workerType":"real"}
bash scripts/check_public_routes.sh $D       # 내부 경로 404, 관리 화면 401 확인
TIMEOUT_SECONDS=600 scripts/e2e_mock.sh $D ~/photos/dog1.jpg
```

- 업데이트는 개발 PC에서 `scripts/deploy_vm.sh <ssh 호스트>`로 한다(git pull → 다시 빌드 → healthz). 다시 시작하면 진행 중인 작업이 `INTERNAL_ERROR`가 되므로 생성 중이 아닐 때 한다.
- 체크아웃에 `deploy/FREEZE` 파일이 있으면 배포 스크립트가 멈춘다(발표 전 배포 동결). 풀려면 이 파일을 지우는 커밋을 한다.

### 4.4 GPU 서버 연결(Runpod Pod)

Pod는 Secure Cloud에 네트워크 볼륨(30 GB)을 `/workspace`로 붙여 만든다. 이미지는 `runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04`, GPU는 A40 등이다.

설치는 한 번 `deploy/runpod/install_animallift.sh`로 한다. conda·AnimalLift·체크포인트를 모두 `/workspace`에 둔다. 실행은 Pod 안에서 아래처럼 한다. 토큰 줄은 사람이 직접 붙여 넣는다(VM `.env`의 `INFERENCE_TOKEN`과 같은 값).

```
git clone https://github.com/minwoo3717/Beside.git /workspace/Beside
(umask 077; cat > /workspace/beside-token)      # 토큰을 붙이고 Enter, Ctrl-D
mkdir -p /workspace/beside-logs
nohup bash /workspace/Beside/deploy/runpod/start_pod.sh > /workspace/beside-logs/start.log 2>&1 &
```

- 첫 실행 때 Tailscale 로그인 링크가 `/workspace/beside-logs/tailscale-up.log`에 남는다. 승인하면 `start.log` 끝에 `INFERENCE_BASE_URL=http://100.x.y.z:8002`가 나온다.
- VM `.env`의 `INFERENCE_BASE_URL`을 그 값으로 바꾸고 `docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d backend`를 실행한다. 확인은 healthz만이 아니라 실제 사진 1건으로 한다.
- 쓰지 않을 때는 Pod를 Terminate한다(볼륨은 남는다). 다시 쓸 때는 같은 데이터센터에 새 Pod를 만들고, 볼륨의 리포를 main에 맞춘 뒤 마지막 두 줄만 실행한다.
- 추론 서비스가 죽으면 감독 루프가 자동으로 다시 띄운다. 로그는 `/workspace/beside-logs/`에 있다.

### 4.5 주요 서버 설정

설정은 `--이름=값` 인자나 환경 변수(대문자·밑줄, 예: `INFERENCE_TOKEN`)로 바꾼다.

| 설정 | 기본 | 설명 |
|---|---|---|
| `spring.profiles.active` | `mock` | `mock`(가짜 3D) 또는 `real`(추론 서비스 호출). 운영은 `real,prod` |
| `inference.base-url` | `http://localhost:8001` | 추론 서비스 주소 |
| `inference.transfer` | `path` | `path`(같은 디스크) 또는 `upload`(다른 기계, 운영) |
| `inference.token` | 빈 값 | 추론 서비스의 `BESIDE_INFERENCE_TOKEN`과 같아야 한다. 파일에 적지 말고 환경 변수로 준다 |
| `inference.timeout-ms` | 120000 | 추론 응답을 기다리는 시간 |
| `inference.max-concurrency` | 1 | GPU에 동시에 보내는 작업 수 |
| `admission.max-pending` | 0(꺼짐) | 대기열 상한 N. 넘으면 503 `QUEUE_FULL` |
| `admission.retry-after-seconds` | 165 | 거절할 때 알려 주는 다시 시도 시간 |
| `preprocess.check.enabled` / `preprocess.cutout.enabled` | mock 꺼짐, real 켜짐 | 대표 사진 검사 / 크롭·배경 제거 |
| `management.server.port` | 8081 | Actuator 지표 포트(공개하지 않음) |

## 5. 모니터링 실행

운영 VM에서는 `monitoring` 프로필로 Prometheus·Grafana·Loki·Tempo를 함께 띄운다. 지표·로그·작업 추적·알림을 Grafana 한 곳에서 본다. `deploy/.env`에 `GRAFANA_ADMIN_PASSWORD`를 먼저 넣는다(비어 있으면 grafana가 뜨지 않는다).

```
cd ~/Beside
M="docker compose -f deploy/docker-compose.yml --env-file deploy/.env --profile monitoring"
$M up -d
$M ps
$M exec prometheus wget -qO- 'http://localhost:9090/api/v1/query?query=up'   # beside-backend 값이 1 이면 수집 중
```

- 접속: `https://<도메인>/grafana/` → Basic 인증(팀 계정) → Grafana 로그인(`GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD`).
- monitoring을 쓰기 시작하면 compose 명령에 늘 `--profile monitoring`을 붙인다(`$M`). 설정 파일이 바뀐 배포 뒤에는 `$M restart prometheus grafana`를 한다.
- Prometheus(9090)는 VM 안(127.0.0.1)에만 열린다. 개발 PC에서 보려면 `ssh -L 9090:127.0.0.1:9090 <VM>`으로 터널을 연다.

| 보는 것 | 어디서 |
|---|---|
| 멘토 지표 5종(생성 성공률, 생성 시간 평균·p95, 대기열 길이, API 응답 시간, 에셋 다운로드 실패율) | Grafana Beside 폴더 → Beside 운영 대시보드 |
| 서비스별 로그, ERROR, 실패 코드 | Grafana Beside 로그 대시보드(Loki) |
| 요청 한 건 추적 | 앱 오류 화면의 문의 번호(8자)를 Beside 로그의 찾기 칸에 넣는다. backend 줄의 `traceId`를 누르면 Tempo에서 업로드 → 대기 → 추론 → GLB 변환까지 단계별 시간이 보인다 |
| 알림 | Grafana 알림 18개와 서버 알림이 Discord로 온다. 추론 멈춤(🐢), 토큰 불일치(🔑), 모델 로드 실패(🧩), GPU 연결·끊김(🟢·🔴) 등 |
| 작업·측정표·퍼널 | `https://<도메인>/admin`(Basic 인증): 상태별 작업 수, 대기열, GPU 상태, 측정표 CSV, 앱 `metrics.csv` 올리기, 세션 퍼널 |
| 빠른 점검 | `curl -s https://<도메인>/api/v1/healthz`, VM에서 `docker compose -f deploy/docker-compose.yml --env-file deploy/.env ps` |

장애별 대응 절차(DB 복구, VM 다시 세우기, 대기 서버로 넘기기, GPU Pod 다시 세우기)는 [RUNBOOK](../docs/ops/RUNBOOK.md)에 있다.

## 6. Unity 앱 빌드와 설치

> 앱은 저장소의 `unity/` 폴더를 Unity로 열어 Android APK로 빌드하고, 폰에 설치한 뒤 서버 주소를 저장해서 쓴다.

### 6.1 프로젝트 열기

1. Unity Hub → Projects → Add → Add project from disk → 저장소의 `unity/` 폴더를 고른다. Unity 6000.6.0f1이 없으면 Hub가 설치를 안내한다(Android Build Support 포함).
2. 처음 열 때 패키지를 자동으로 설치하므로 몇 분 걸린다.
3. Console에 빨간 오류가 없어야 한다. 노란 경고(`FindFirstObjectByType is obsolete` 등)는 무시해도 된다.
4. 앱 씬은 `Assets/Scenes/SampleScene.unity` 하나다.

### 6.2 직접 빌드

1. File → Build Profiles → 플랫폼 Android, Scene List에 `SampleScene`을 체크한다. 다른 플랫폼이면 Switch Platform.
2. Edit → Project Settings → XR Plug-in Management → Android에서 Google ARCore를 체크하고, Project Validation 경고는 Fix All.
3. Player → Other Settings를 확인한다: Minimum API Level 34, Scripting Backend IL2CPP, ARM64, Graphics API는 OpenGLES3가 맨 위(Vulkan만 두면 AR 카메라 화면이 검게 나온다), Scripting Define Symbols에 `BESIDE_NATIVEGALLERY`.
4. 폰의 USB 디버깅을 켜고 연결한 뒤, Build Profiles의 Run Device에서 고르고 Build And Run. 첫 빌드는 Gradle 때문에 5~10분 걸린다.
5. APK만 만들려면 Build로 저장하고 `adb install -r 파일.apk`로 설치한다. 설치 뒤 카메라 권한을 허용한다.

- `http://` 서버(같은 Wi-Fi·USB)를 쓸 때는 Player → Allow downloads over HTTP를 Always allowed로 둔다. HTTPS 서버만 쓰면 필요 없다.
- adb는 Unity에 들어 있다: `C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Data\PlaybackEngines\AndroidPlayer\SDK\platform-tools\adb.exe`.

### 6.3 시연 APK를 명령 한 줄로

씬 파일을 고치지 않고 시연 서버 주소를 넣은 APK를 만든다. Unity 에디터를 닫고 실행한다. 실패하면 6.2의 직접 빌드를 쓴다.

```
.\scripts\build_demo_apk.ps1                              # 서버 주소 = https://beside-team.duckdns.org
.\scripts\build_demo_apk.ps1 -BaseUrl https://<다른 서버>
adb install -r unity\Builds\BesideApp-demo-<커밋>.apk
```

- 결과는 `unity/Builds/BesideApp-demo-<git 짧은 sha>.apk`, 로그는 `scripts/out/unity-build-<시각>.log`다. 로그 끝의 `[BesideBuild] ok`를 확인한다.
- 씬에서 `FurBenchmark` · `FpsOverlay` · `MainUIController`가 켜져 있으면 빌드가 실패한다. 경로에 한글이 있으면 Gradle이 실패할 수 있으니 영문 경로 복사본에서 실행한다.
- 앱에 저장된 서버 주소가 빌드 주소보다 우선한다. 전에 주소를 저장한 폰이면 '서버 설정'에서 확인한다.

### 6.4 서버 주소 설정

앱 홈 맨 아래 **서버 설정** → 주소 입력(`https://` 생략 가능, 경로 없이) → **연결 확인** → **저장**. 연결되면 '연결됐어요 · real,prod/real'처럼 서버 종류가 나온다. 저장한 주소는 앱을 다시 켜도 유지되고, 주소를 바꾸면 이전 서버의 작업 기록은 지워진다.

내 PC의 서버에 붙일 때는 아래 중 하나를 쓴다. 폰 브라우저에서 `<주소>/api/v1/healthz`가 열리면 연결된 것이다.

| 상황 | 방법 | 앱에 넣을 주소 |
|---|---|---|
| USB로 연결 | `adb reverse tcp:8080 tcp:8080`(USB를 뽑으면 다시) | `http://localhost:8080` |
| 같은 Wi-Fi | PC IP 확인(`ipconfig`), 관리자 PowerShell에서 `netsh advfirewall firewall add rule name="Beside 8080" dir=in action=allow protocol=TCP localport=8080` | `http://<PC IP>:8080` |
| 다른 네트워크·모바일 데이터 | `cloudflared tunnel --url http://localhost:8080`(창을 켜 둔다) | 출력된 `https://….trycloudflare.com` |

> 빠른 터널 주소는 아는 사람 누구나 접속할 수 있다. 시험할 때만 켜고, 주소를 문서에 남기지 않는다.

## 7. 앱 사용법

> 사진을 고르면 약 20초 뒤 내 방 바닥에 3D 강아지가 선다. 아래는 화면 순서대로의 사용법이다.

![그림 1. 앱 화면 흐름 — 사진 고르기부터 AR 상호작용까지](img/fig_app_flow.png)

1. **홈**: '좋은 결과를 위한 사진' 안내를 먼저 본다. 얼굴과 몸 전체가 한 장에 들어오고 밝고 선명한 사진이 좋다. 여러 마리가 함께 있거나 가려지거나 몸이 잘린 사진은 피한다. **갤러리에서 고르기** 또는 **지금 촬영하기**를 누른다.
2. **사진 확인**: 사진은 최대 10장(JPG·PNG·WEBP, 장당 5MB 이하)이다. 첫 장에 '대표'가 붙고, 3D는 대표 사진으로 만든다. **이 사진으로 만들기**를 누른다.
3. **만드는 중**: 사진 올리기 → 3D 모델 만들기 → 모델 받기 → AR 준비가 차례로 진행된다. 다른 사람의 작업이 있으면 '순서 기다리는 중'이 보이고, 기다리는 동안에는 취소할 수 있다. 앱을 닫아도 서버는 계속 만들고, 다시 열면 홈의 '만들던 모델이 있어요' 카드에서 이어 본다.
4. **미리보기**: 드래그해서 돌려 본다. 털 표현 켜기·끄기, 높이(cm), 파일 크기, 폴리곤 수가 보인다. 만든 강아지는 자동으로 '저장한 강아지'에 저장된다. **AR로 배치하기**를 누른다.
5. **AR 배치**: 폰을 좌우로 천천히 움직여 바닥을 비춘다. '바닥 인식됨'이 뜨면 흰 점이 보이는 바닥을 터치하거나 **화면 가운데에 바로 놓기**를 누른다. 무늬가 적고 밝은 바닥에서 잘 인식된다. 한 손가락으로 옮기고 두 손가락으로 돌린다.
6. **상호작용**: 상호작용 버튼을 누르면 아래 네 가지가 펼쳐진다. 버튼을 길게 누르면 설명이 나온다.
7. **그 밖의 버튼**: 다시 배치, 버튼 보기(버튼 숨기기·보기), 새로 만들기, 홈으로.
8. **저장한 강아지**: 홈의 '저장한 강아지'를 누르면 서버를 거치지 않고 바로 불러온다. 수정에서 이름, 키(5~200 cm, 비우면 자동), 메모(견종·나이 등)를 적는다. 키를 넣으면 AR에서 그 크기로 선다. 최대 5마리까지 저장되고 삭제로 지운다.
9. **실패했을 때**: '만들지 못했어요' 화면에 이유와 오류 코드, 문의 번호가 나온다. **같은 사진으로 다시 시도** 또는 **다른 사진 고르기**를 누른다. 문의 번호는 운영자가 서버 기록을 찾을 때 쓴다(5절).

| 상호작용 | 동작 |
|---|---|
| 부르기 | 내 쪽으로 몸을 돌리고 고개를 갸웃한다 |
| 앉아 | 나를 보면서 앉았다가 일어난다 |
| 쓰다듬기(켜고 끔) | 강아지를 누르고 있는 동안 꼬리를 흔들고, 손을 떼면 한 번 짖는다 |
| 이동(켜고 끔) | 켜져 있는 동안 바닥을 누른 곳으로 걸어간다 |
| (자동) 쉬기 | 20초 동안 아무것도 하지 않으면 엉덩이부터 엎드려 쉬고, 아무 데나 누르면 일어난다 |

### 사진이 거절될 때

운영 서버는 대표 사진을 올릴 때 검사해, 문제가 있으면 바로 거절한다. 다른 사진을 고르면 된다.

| 화면 문구 | 다시 고를 사진 |
|---|---|
| 대표 사진에서 강아지나 고양이를 찾지 못했어요 | 반려동물이 잘 보이는 사진 |
| 대표 사진에 반려동물이 여러 마리 있어요 | 한 마리만 나온 사진 |
| 반려동물이 너무 작게 나왔어요 | 더 가까이에서 찍은 사진 |
| 대표 사진이 너무 어두워요 / 흔들렸어요 | 밝은 곳에서 찍은 선명한 사진 |
| 대표 사진의 해상도가 너무 낮아요 | 더 큰 사진(짧은 변 320 px 이상) |
| 사진 용량이 너무 커요 | 장당 5MB, 전체 20MB 이하 |

## 8. API 요약

앱은 공개 API v1(`/api/v1`)만 쓴다. 계약 원본은 [openapi.yaml](../docs/api/openapi.yaml), 오류 코드는 [ERROR_CODES.md](../docs/api/ERROR_CODES.md)이고, 서버를 띄우면 `/swagger-ui/index.html`에서 볼 수 있다.

![그림 2. 작업 상태 흐름](img/fig_job_states.png)

앱은 작업이 COMPLETED가 될 때까지 2초마다 상태를 읽고, 최대 600초까지 기다린다.

### 8.1 앱이 쓰는 엔드포인트

| 메서드·경로 | 응답 | 쓰는 곳 |
|---|---|---|
| `GET /api/v1/healthz` | 200 `{status, profile, workerType}` | 서버 설정의 연결 확인 |
| `POST /api/v1/jobs`(multipart `photos` 1~10장, 헤더 `Idempotency-Key` 선택) | 202 + `Location` + `{jobId}` | 생성 요청 |
| `GET /api/v1/jobs/{id}` | 200 `JobResponse`: `status`, 대기 순번·예상 시간, 구간 시간, `asset.url`, `error` | 2초마다 상태 확인 |
| `GET /api/v1/jobs/{id}/asset?variant=base` | 200 `model/gltf-binary` | GLB 내려받기 |
| `POST /api/v1/jobs/{id}/retry` | 202 (FAILED인 작업만) | 다시 시도 |
| `POST /api/v1/jobs/{id}/cancel` | 200 (PENDING인 작업만) | 취소 |
| `POST /api/v1/events` | 202 `{accepted, dropped}` | 화면 이동·오류 같은 제품 이벤트 |

웹 화면과 관리용 API도 있다. 운영 서버에서는 Basic 인증 뒤에 있다.

- 공유 링크: `POST /api/v1/jobs/{id}/shares` → `/s/{token}` 웹 3D·AR 뷰어(보기는 인증 없이)
- 보관함: `/api/v1/pets`(반려동물별로 작업 묶기)
- 품질 평가: `PUT /api/v1/jobs/{id}/ratings/{평가자}`(6항목 1~5점)
- 관리: `/api/v1/admin/overview` · `runs` · `stats` · `funnel` · `client-metrics`(측정표는 `?format=csv`)

```
curl -i -F "photos=@dog1.jpg" http://localhost:8080/api/v1/jobs
curl -i http://localhost:8080/api/v1/jobs/<jobId>
curl -o model.glb "http://localhost:8080/api/v1/jobs/<jobId>/asset?variant=base"
```

### 8.2 오류 코드

모든 오류는 `{"error": {"code", "message", "jobId?"}}` 하나의 모양이다. 앱은 `code`로 한국어 문구를 고르고, 모르는 코드는 일반 문구로 보여 준다.

| code | HTTP | 뜻 |
|---|---|---|
| `NO_PHOTOS` · `TOO_MANY_PHOTOS` · `UNSUPPORTED_IMAGE_TYPE` | 400 | 사진 없음 · 11장 이상 · JPG·PNG·WEBP가 아님 |
| `UNREADABLE_IMAGE` ~ `IMAGE_TOO_BLURRY`(7개) | 400 | 대표 사진 검사 거절(real·prod에서만) |
| `PAYLOAD_TOO_LARGE` | 413 | 장당 5 MB 또는 전체 20 MB 초과 |
| `JOB_NOT_FOUND` | 404 | 없는 작업(다른 서버에 연결한 경우 포함) |
| `JOB_NOT_COMPLETED` · `JOB_NOT_FAILED` · `JOB_NOT_PENDING` | 409 | 작업 상태가 그 요청에 맞지 않음 |
| `QUEUE_FULL` | 503 + `Retry-After` | 대기열 상한에 닿음(상한을 켰을 때) |
| `INTERNAL_ERROR` | 500 | 예기치 않은 서버 오류 |

작업이 FAILED가 되면 `JobResponse.error.code`가 이유를 말한다.

| code | 뜻 | 다시 시도 |
|---|---|---|
| `INFERENCE_FAILED` | 3D 생성 실패(모델 오류, 사진 품질) | 예 |
| `INFERENCE_TIMEOUT` | 추론이 120초 안에 끝나지 않음 | 예 |
| `INFERENCE_UNAVAILABLE` | GPU 서버에 연결할 수 없음. 운영 서버는 최대 30분 기다린 뒤 이 코드로 끝냄 | 잠시 후 |
| `CONVERSION_FAILED` | GLB 변환·검사 실패 | 예 |
| `INTERNAL_ERROR` | 서버 재시작으로 끊김, 디스크 쓰기 실패 등 | 예 |
| `CANCELED` | 사용자가 대기 중에 취소함 | 처음부터 |

## 9. 테스트 실행

자동 시험은 GitHub Actions(`backend-ci`)에서 main으로의 push와 PR마다 돈다. 로컬에서는 아래 명령으로 같은 시험을 돌린다. 명령은 리포 루트에서 친다(백엔드만 `backend/`에서).

| 명령 | 대상 | 필요한 것 |
|---|---|---|
| `./gradlew test`(Windows `.\gradlew.bat test`) | 백엔드 전체: API v1·계약·영속화·측정 기록·real 워커(가짜 추론 서버) | JDK 17 |
| `node --test backend/src/test/js/mock-mvp.test.cjs` | 브라우저 Mock UI 흐름 | Node.js |
| `python -I -m unittest discover -s generation/inference_service -p test_app.py` | 추론 서비스·변환기·리깅(모델 없이) | fastapi·httpx·python-multipart |
| `python -I -m unittest discover -s generation/tools -p "test_*.py"` | 3D 평가 도구 | numpy·Pillow |
| `python3 -I -m unittest discover -s scripts/load -p "test_*.py"`, `node --test scripts/load/*.test.mjs` | 부하 시험 도구·k6 스크립트 | Python 3, Node.js |
| `bash scripts/test_<이름>.sh`(9개) | VM 운영 스크립트(가짜 ssh·docker·gcloud로) | Linux·WSL bash |
| `bash deploy/test_caddy_routes.sh` | Caddy 경로 규칙(404·401·공개·413) | Linux, Docker |

- 사진 검사 모델 시험 3개는 모델 폴더를 줄 때만 돈다(`-Dbeside.models=<폴더>` 또는 `PREPROCESS_MODELSDIR`). CI에는 모델이 없어 건너뛴다.
- 계약 시험(`JobV1ContractTest`)은 openapi.yaml과 서버 스펙을, `ErrorCodesDocumentTest`는 ERROR_CODES.md와 코드를 비교한다. 문서만 고쳐도 시험이 다시 돈다.

떠 있는 서버가 필요한 확인은 아래와 같다.

| 명령 | 확인하는 것 |
|---|---|
| `scripts/e2e_mock.ps1` / `scripts/e2e_mock.sh [주소] [사진]` | API 흐름 한 번(healthz → 업로드 → 상태 확인 → GLB). 마지막 줄에 `uploadMs` · `waitMs` · `downloadMs` · `e2eMs` |
| `bash scripts/check_public_routes.sh <주소>` | 배포 서버의 내부 경로 404, 관리 화면 401, 보안 헤더 |
| `scripts/demo_check.sh <태그> [사진]` | 시연 당일 점검: 태그·VM 커밋·GPU healthz·작업 1건(환경 변수 `BESIDE_VM` 필요) |
| `scripts/device_session.ps1` | 기기 측정 세션: logcat·화면 녹화·`metrics.csv` 수집·업로드(adb 필요) |
| k6 부하 시험, 장애 훈련 | [scripts/load/README.md](../scripts/load/README.md), [scripts/fault/README.md](../scripts/fault/README.md) |

Unity 프로젝트에는 자동 시험이 없다. 기기에서 아래 시나리오를 확인한다.

| 시나리오 | 방법 | 기대 결과 |
|---|---|---|
| 정상 흐름 | 사진 선택 → 생성 → 미리보기 → AR로 배치하기 → 바닥 터치 | 모델 배치, 30초 뒤 `metrics.csv`에 한 줄 추가 |
| 실패 흐름(Mock) | 파일 이름에 `fail`이 든 사진으로 생성 | 실패 화면 → 다시 시도 가능 |
| 바닥 인식 시점 | 홈·미리보기에서 폰을 움직인 뒤 AR로 배치하기 | AR 화면에서 비춘 바닥부터 인식 |

- `metrics.csv` 위치: `/storage/emulated/0/Android/data/<패키지명>/files/metrics/metrics.csv`. `adb pull`로 가져오고, 서버 `/admin`에서 올릴 수 있다.
- 폰 로그는 Android Logcat에서 `BesideMetric`, `JobManager`, `RuntimeModelLoader`, `PetWalker`로 검색한다.

## 10. 문제 해결

> 가장 흔한 원인은 서버 주소·연결과 꺼져 있는 GPU다. 먼저 앱의 '서버 설정 → 연결 확인'과 폰 브라우저의 `<주소>/api/v1/healthz`를 본다.

| 증상 | 원인 | 조치 |
|---|---|---|
| 앱에서 생성 요청이 바로 실패(네트워크 오류, '연결 안 됨') | 서버 꺼짐, adb reverse 풀림, Wi-Fi가 다름, 터널 주소 바뀜, HTTP 차단 | 서버 설정의 연결 확인, healthz, Allow downloads over HTTP(6.2절) |
| 작업이 오래 '순서 기다리는 중' | 운영 서버는 GPU가 꺼져 있으면 최대 30분 기다린다 | GPU 서버를 켠다(4.4절). 막 켜면 모델을 불러오는 데 1~2분 걸린다 |
| 작업이 `INFERENCE_UNAVAILABLE`로 끝남 | GPU 서버 꺼짐, Tailscale 끊김, 추론 토큰 불일치 | Pod에서 `start_pod.sh` 실행, VM에서 `curl http://<100.x>:8002/healthz`로 `modelLoaded` · `tokenOk` 확인 |
| 사진이 바로 거절됨(400) | real·prod의 대표 사진 검사. Mock에서 통과한 사진도 거절될 수 있다 | 7절 '사진이 거절될 때' |
| Mock 흐름에서 모델이 보이지 않음 | `sample-dog.glb`가 0바이트 자리표시 파일 | 유효한 GLB로 바꾼다(4.1절) |
| Windows에서 real 서버가 시작하지 않음 | JDK의 msvcp140이 오래돼 ONNX Runtime을 못 씀, 또는 사진 검사 모델 없음 | Microsoft Build of OpenJDK 17, `scripts/fetch_models.ps1`, 또는 `--preprocess.check.enabled=false --preprocess.cutout.enabled=false` |
| Windows에서 `INFERENCE_FAILED`가 바로 남 | 리포·사진 경로에 한글·공백 | `C:\beside\Beside` 같은 영문 경로로 옮긴다 |
| 폰에서 모델이 분홍색 | 셰이더가 빌드에서 빠짐 | `ModelLoader`의 Base Material Template(`Dog_Mat`) 연결 확인 |
| AR 카메라 화면이 검정 | Graphics API가 Vulkan만 있음 | OpenGLES3를 맨 위로 |
| 털이 거의 안 보임 | MSAA 꺼짐 | URP 에셋 MSAA 2x 이상 |
| 모델이 옆이나 뒤를 봄 | GLB 정면 축과 `Model Facing` 불일치 | 리깅 GLB는 `PlusZ` |
| Gradle 빌드 실패 | 경로에 한글, SDK·JDK 경로 | 영문 경로, Preferences → External Tools에서 Unity 내장 SDK·JDK |
| 폰이 Run Device에 없음 | 케이블·드라이버·USB 디버깅 | 데이터 케이블, 폰의 디버깅 허용 팝업 |
| 바닥을 눌러도 강아지가 걸어가지 않음 | '이동'이 꺼져 있음 | 상호작용 → 이동을 켠다 |
| 강아지가 벽 너머로 걸어감 | 바닥 인식이 수평 면 전용 | 알려진 한계. 바닥만 누른다 |
| (배포) 브라우저 인증서 경고 | 도메인이 VM IP를 가리키지 않거나 80·443이 막힘 | DNS·방화벽을 고치고 caddy 재시작 |
| (배포) 맞는 비밀번호인데 계속 401 | `.env`의 해시가 따옴표 없이 들어가 `$`가 변수로 바뀜 | `BASIC_AUTH_HASH`를 작은따옴표로 감싸고 `up -d` |
| (배포) 502 Bad Gateway | backend가 아직 뜨는 중이거나 종료됨 | 30~60초 기다린다. 안 되면 `docker compose ... logs backend` |

더 많은 경우는 [unity/README.md](../unity/README.md) '빌드·실행 문제 해결', [deploy/README.md](../deploy/README.md) '문제 해결', [RUNBOOK](../docs/ops/RUNBOOK.md)에 있다.
