# Beside

사진 몇 장으로 반려동물을 3D로 재현하고 AR로 곁에 두는 캡스톤 프로젝트다(중앙대학교 소프트웨어학부, 팀 Beside). 사진을 올리면 3D 모델(GLB)을 만들어 휴대폰 AR 화면에 놓고, 탭한 곳으로 걸어가게 하거나 상호작용 버튼으로 반응하게 할 수 있다. 이 리포에 앱 · 서버 · 3D 생성 · 운영 코드와 실험 기록, 보고서 · 발표 자료가 함께 있다. 작업 규칙과 계약 변경 규칙은 [CLAUDE.md](CLAUDE.md)를 먼저 읽는다.

발표는 2026-12-04 다. 발표까지 남은 일과 담당은 [docs/CHECKLIST.md](docs/CHECKLIST.md) 0절, 단계·완료 기준은 [docs/PLAN.md](docs/PLAN.md). 2026-12-02 부터 발표 전 배포 동결(`demo-1204`, [deploy/FREEZE](deploy/FREEZE))이다.

표기: **[구현됨]** 코드·테스트가 리포에 있고 실행된다 / **[실험 결과]** 측정값과 조건이 기록돼 있다 / **[계획]** 아직 안 했다. Unity 트랙은 기기 확인 여부를 **[검증됨]** · **[미검증]** 으로 따로 적는다.

## 한눈에

| 부분 | 만든 것 | 폴더 |
|---|---|---|
| 앱 | Unity 6 Android AR 앱: 갤러리 → 생성 → 미리보기 → AR 배치, 리깅 애니메이션 · 셸 털, 탭한 곳으로 걸어가기 · 상호작용 | [unity/](unity/README.md) |
| 서버 | Spring Boot 3.2 / Java 17 공개 API(v1): 작업 상태·저장·GLB 서빙, Mock·Real 워커, 계약 테스트, 브라우저 Mock UI | [backend/](backend/README.md), [docs/api/openapi.yaml](docs/api/openapi.yaml) |
| 3D 생성 | FastAPI 추론 서비스: 사진 → AnimalLift → 메시·텍스처·털 → GLB(털 맵 포함) → 자동 리깅. 생성 품질 · 속도 실험 | [generation/](generation/README.md) |
| 운영 | GCP VM `https://beside-team.duckdns.org` → Tailscale → Runpod GPU Pod. 백업·감시·장애 훈련·이중화 Phase 1 | [deploy/](deploy/README.md), [docs/ops/](docs/ops/RUNBOOK.md) |
| 보고서·발표 | 최종보고서, 슬라이드 초안, 측정표, 발표 근거표, 멘토링 대응 | [report/](report/README.md) |

## 시스템 구성

```text
Unity 앱 (Android · ARCore · glTFast)
   │  HTTPS · API v1 (업로드 → 폴링 → GLB 다운로드)
   ▼
Spring Boot API (GCP VM · Caddy HTTPS · 작업 상태 · 저장 · 백업 · 감시)
   │  Tailscale · 내부 전용 POST /infer
   ▼
추론 서비스 (Runpod GPU Pod · FastAPI) : 사진 → AnimalLift → mesh · UV · 털 → GLB → 리깅
```

Unity 는 Spring API 계약(v1)만 보고 Python 서비스를 직접 부르지 않는다. Spring 은 profile 로 `mock | real` 워커를 바꾼다. 그림과 데이터 흐름은 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), 계약 통합본은 [docs/CONTRACT.md](docs/CONTRACT.md).

## 주요 결과

숫자는 모두 오른쪽 출처 문서에서 옮겼다. 조건(기기, 사진, 횟수)은 출처에 있다.

| 항목 | 결과 | 출처 |
|---|---|---|
| 생성 시간 (Runpod A40, 표본 4건) | **[실험 결과]** `inferMs` 3.9~5.7 s, `convertMs` 0.85~1.1 s, `gpuPeakMB` 5,120(1건), 삼각형 7,774, GLB 약 1.3 MB. 공개 주소로 잰 전체는 12~16 s 이고, 서버 처리 시간이 모델보다 5~7 s 긴 것은 VM ↔ Pod 중계 전송으로 본다(따로 재지 않음) | [exp-01](generation/experiments/2026-11-17_exp-01_baseline-runpod.md) |
| 앱 기기 측정 (SM-S947N, 8회) | **[실험 결과]** `e2eMs` 중앙값 21,121 ms, `avgFps` 8회 모두 30.0(Android 기본 상한으로 봄) | [기기 세션 기록](docs/ops/data/2026-11-29_device-session/README.md) |
| GLB 검사 | **[실험 결과]** 운영 GLB 3종(정적·털 맵·리깅) gltf-validator 오류 0·경고 0, GLB_SPEC 기준 7개 통과 | [glb-validator](generation/experiments/2026-11-27_glb-validator.md) |
| 텍스처 패딩 | **[실험 결과]** `seamGreenRatio@mip2` 0.075 → 0.025 (12장 모두 나아짐) | [exp-04](generation/experiments/2026-11-26_exp-04_ab-input-texture.md) |
| VM 부하 시험 1~5차 | **[실험 결과]** 5차: 큐 상한 19 판정 통과, 장애 재현 | [docs/perf/load/](docs/perf/load/) |
| 이중화 계획 전환 훈련 | **[실험 결과]** 바깥에서 잰 끊김 약 65 s · 63 s, 표지 작업 모두 남음 | [failover-drills](docs/ops/2026-11-26_failover-drills.md) |
| 3D 결과 고치기 실험 (보정 · 디퓨전 · TripoSG) | **[실험 결과]** 서비스에 넣을 근거가 된 조건 없음. 체형 정답이 있는 합성 쌍둥이에서 디퓨전 입력의 체형 오차가 조금 크고(+0.22%p) 보정은 더 큼(+0.57%p). 보정은 사진 점수가 아주 조금 오르지만(+0.0019) 같은 개를 다른 방향에서 찍은 메시끼리 차이가 두 배(1.66% → 3.25%) | [정리본](generation/experiments/2026-11-02_animallift-refine-eval.md) |

## 실험 기록

| 분야 | 위치 | 들어 있는 것 |
|---|---|---|
| 3D 생성 | [generation/experiments/](generation/experiments/README.md) | AnimalLift 베이스라인 exp-01 · 생성 모델 비교 · 방해 요소 · 같은 개 일관성 · 입력·텍스처 exp-02~04 · GLB 검사 · 결과 고치기 실험 묶음([실험 13개별](generation/experiments/2026-11-02_animallift-refine-eval/per-experiment/README.md) 방법 · 결과 파일 · 대표 이미지, 기록 원본 35개) |
| 앱 | [unity/experiments/](unity/experiments/README.md) | 털 렌더링 성능(SM-S947N 1대) |
| 서버 성능 | [docs/perf/](docs/perf/README.md) | 백엔드 단독 성능, VM 부하 시험 1~5차 |
| 운영 | [docs/ops/](docs/ops/RUNBOOK.md) | 장애 훈련, 스테이징 터뜨려 보기, 계획 전환 훈련, GPU Pod 로그·트레이스 확인, 기기 측정 세션 |
| 사진 전처리 | [docs/preprocess/](docs/preprocess/2026-11-05_photo-check.md) | 대표 사진 검사 |

## 보고서 · 발표 자료

[report/](report/README.md) — [최종보고서](report/최종보고서.md), [슬라이드 초안](report/2026-11-27_slides-outline.md), [발표 수치와 측정표](report/2026-11-27_measurements.md), [발표 근거표](report/2026-11-30_claims-check.md), [멘토링 대응](report/2026-11-25_mentoring-response.md), [Grafana 캡처 목록](report/2026-11-29_grafana-capture-list.md).

## 폴더 구조

```text
Beside/
├─ README.md        이 파일
├─ CLAUDE.md        공통 작업 원칙, 아키텍처, 계약 변경 규칙
├─ report/          보고서·발표 자료 — 최종보고서, 슬라이드 초안, 측정표, 발표 근거표, 멘토링 대응
├─ docs/            CONTRACT.md(계약 통합본), 아키텍처, 단계별 계획·점검표, openapi.yaml, GLB 에셋 계약, 측정 항목, 운영(ops)·성능(perf) 기록
├─ backend/         Spring Boot 3.2 / Java 17 — API v0(동결)·v1, Mock/Real 워커, 브라우저 Mock UI
├─ unity/           Unity 6 Android AR 앱 (앱 코드는 Assets/Beside, 셸 털·털 측정 도구 FurLab), 문서 docs/·앱 실험 기록 experiments/
├─ generation/      3D 생성 트랙 — FastAPI 추론 서비스(AnimalLift), GLB 변환·리깅 도구, 실험 기록 experiments/
├─ deploy/          VM 배포 — Docker Compose, Caddy(HTTPS·Basic 인증), 절차
└─ scripts/         e2e_mock.ps1 / e2e_mock.sh(업로드 → 폴링 → GLB 다운로드), GPU PC·VM 실행 스크립트, 털 측정 분석(analyze_fur_bench.py·make_rating_set.py)
```

## 진행 상황

### 2026-11-27 ~ 12-02 에 더해진 것

- **[실험 결과]** 2026-11-27 운영 GLB 3종 검사, 2026-11-28 exp-02~04 생성·자동 지표(사람 블라인드 채점은 [계획], [generation/experiments](generation/experiments/README.md)).
- **[실험 결과]** 2026-11-29 첫 기기 측정 세션 8회([기록](docs/ops/data/2026-11-29_device-session/README.md)). 앱 `metrics.csv` 10회 중 남은 2회와 `/admin` 올리기는 [docs/CHECKLIST.md](docs/CHECKLIST.md) M9.
- **Unity [검증됨]** 탭한 곳으로 걸어가기(2026-11-30 구현, 12-01 기기 확인), 상호작용·엎드리기·고개 따라보기(2026-12-01 기기 확인). [unity/README.md](unity/README.md), [unity/CHANGELOG.md](unity/CHANGELOG.md).
- **[실험 결과]** 2026-11-02 ~ 12-03 3D 결과 고치기 실험 묶음을 리포로 옮김([정리본](generation/experiments/2026-11-02_animallift-refine-eval.md)). 최종보고서에는 아직 안 들어가 있다.
- 2026-12-02 발표 전 배포 동결 `demo-1204`(PR #49 병합 뒤, 운영 VM 재배포 없음). 해제는 [deploy/FREEZE](deploy/FREEZE) 를 지우는 커밋.
- 2026-12-02 보고서·발표 문서를 `docs/report/` 에서 [report/](report/README.md) 로 옮김(링크 함께 고침). 코드 폴더 위치는 그대로다.

### 2026-11-26 기준 (그때 쓴 그대로)

- **[구현됨] 서버·계약**: Spring v1 `/api/v1`(Unity·브라우저가 쓰는 계약, v0 `/api/jobs` 는 동결), Mock·Real 워커, H2 파일 DB, 실행별 측정(`job_runs`·`events.jsonl`), 계약 테스트. 계약 안건 #1~#23 은 2026-11-21 계약 회의 대신 Backend 담당이 정했다([docs/CONTRACT.md](docs/CONTRACT.md) §7). 태그 `api-v1.0`(3ae3ca1)·`api-v1.1`(fe10683, 큐 상한 — 운영은 꺼 둠)·`api-v1.2`(f6dfa66, 2026-11-22: 대기 정보·취소·공유·보관함·관리·품질 평가)가 main 에 있다([docs/api/CHANGELOG.md](docs/api/CHANGELOG.md)).
- **[구현됨] 운영**: GCP VM `https://beside-team.duckdns.org`(main `2569998`, 2026-11-27 08:08~08:10 UTC 배포, real·prod, 추론 시간 제한 120 s) → Tailscale → Runpod A40 Pod 의 AnimalLift + GLB 변환(털 맵은 GLB 안) + 자동 리깅(템플릿이 있을 때만, 번호 맞추기 도구 PR #30). Pod 는 쓸 때만 켠다. 배포·백업·감시는 [deploy/README.md](deploy/README.md), 장애 대응은 [docs/ops/RUNBOOK.md](docs/ops/RUNBOOK.md). 서버 이중화는 2026-11-26 사용자 결정으로 발표 전 Phase 1 까지 실행한다([docs/ops/REDUNDANCY.md](docs/ops/REDUNDANCY.md)): 5분 백업 **[구현됨: 적용]**(배포 창 1), 대기 VM `beside-standby` 만듦(운영과 같은 커밋·이미지, Tailscale 로그인), 계획 전환 훈련 D-1·D-3 **[실험 결과]**(2026-11-26, 바깥에서 잰 끊김 약 65 s·63 s, 표지 작업 모두 남음, [기록](docs/ops/2026-11-26_failover-drills.md)).
- **[실험 결과]**: AnimalLift 베이스라인 [exp-01](generation/experiments/2026-11-17_exp-01_baseline-runpod.md)(A40 시간·VRAM), VM 부하 시험 1~5차 [docs/perf/load/](docs/perf/load/)(5차: 큐 상한 19 판정 통과, 장애 재현), 장애 훈련 [docs/ops/2026-11-20_failure-drills.md](docs/ops/2026-11-20_failure-drills.md), 스테이징 터뜨려 보기 S1·S2 [docs/ops/2026-11-26_staging-drills.md](docs/ops/2026-11-26_staging-drills.md), 운영 계획 전환 D-1·D-3 [docs/ops/2026-11-26_failover-drills.md](docs/ops/2026-11-26_failover-drills.md), GPU Pod 로그·작업 트레이스 확인 [docs/ops/data/2026-11-26_pod-log-check/](docs/ops/data/2026-11-26_pod-log-check/README.md), 3D 생성 모델 비교·방해 요소·같은 개 일관성 [generation/experiments](generation/experiments/README.md), 백엔드 단독 성능 [docs/perf/README.md](docs/perf/README.md). 털 렌더링 성능(SM-S947N 1대)은 [unity/experiments](unity/experiments/README.md)에 있다(이 위치를 [CLAUDE.md](CLAUDE.md) 의 [실험 결과] 정의에 넣을지는 결정 전).
- **Unity 앱 [미검증]**(Unity 트랙 표기: 코드는 main 에 있고 컴파일만 확인): 업로드 → 폴링 → 다운로드 → AR 배치, 애니메이션 5종, 셸 털 v2·그림자 바닥면·FurLab(PR #29), 디자인 UI 시안 E(PR #31). main 코드의 Unity 6 에디터 Play·실기기 확인은 [계획]. 털 자세히: [unity/docs/FUR_RENDERING.md](unity/docs/FUR_RENDERING.md).
- **[계획] 발표 전**: 실기기 전체 흐름 영상·logcat, 앱 `metrics.csv` 10회, 품질 평가(exp-02, 평가자 2명 이상), 측정표 3종, 리허설, 이중화 전환 훈련의 GPU 부분(GPU 를 켠 채 넘긴 뒤 작업 COMPLETED, 대기 VM → Pod 8002 — 2026-11-26 훈련은 GPU 재고가 없어 빠짐). **발표 뒤**: 큐 상한을 운영에서 켜기(Unity 새 빌드 뒤), 요청 제한, 보존 정책 자동 삭제, 이중화 Phase 2·3.
- **직접 할 일**: `backend/storage/results/sample-dog.glb`는 0바이트다. [GLB_SPEC](docs/asset/GLB_SPEC.md)을 만족하고 라이선스 문제없는 GLB로 바꿔야 Mock 흐름에서 Unity 로드를 확인할 수 있다.

## 빠른 시작

```powershell
cd backend
.\gradlew.bat test            # Java 테스트 전체
.\gradlew.bat bootRun         # http://localhost:8080 (브라우저 Mock UI), /swagger-ui/index.html (v1 스펙)
```

다른 터미널에서:

```powershell
.\scripts\e2e_mock.ps1        # healthz → 업로드 → 폴링 → GLB 다운로드, 결과는 scripts/out/
node --test backend/src/test/js/mock-mvp.test.cjs
```

## 트랙별 진입점

| 트랙 | 문서 |
|---|---|
| Backend | [backend/README.md](backend/README.md), [backend/CLAUDE.md](backend/CLAUDE.md) |
| Unity | [unity/README.md](unity/README.md), [unity/CLAUDE.md](unity/CLAUDE.md) |
| 3D Generation | [generation/README.md](generation/README.md), [generation/CLAUDE.md](generation/CLAUDE.md) |
| 공통 | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/PLAN.md](docs/PLAN.md), 계약 안건과 결정 [docs/api/REVIEW_CHECKLIST.md](docs/api/REVIEW_CHECKLIST.md) |
| 보고서·발표 | [report/README.md](report/README.md) |
