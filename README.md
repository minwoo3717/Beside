<div align="center">

# Beside

**사진 한 장으로 만드는 우리 아이 3D, AR 로 곁에 두기**

<sub>중앙대학교 소프트웨어학부 캡스톤디자인 · 팀 Beside</sub>

<br>

<a href="unity/README.md"><img src="https://img.shields.io/badge/Unity_6-ARCore-000000?style=flat-square&logo=unity&logoColor=white" alt="Unity 6 · ARCore"></a>&nbsp;<a href="unity/README.md"><img src="https://img.shields.io/badge/Android-API_34%2B-3DDC84?style=flat-square&logo=android&logoColor=white" alt="Android API 34+"></a>&nbsp;<a href="backend/README.md"><img src="https://img.shields.io/badge/Spring_Boot-3.2-6DB33F?style=flat-square&logo=springboot&logoColor=white" alt="Spring Boot 3.2"></a>&nbsp;<a href="backend/README.md"><img src="https://img.shields.io/badge/Java-17-ED8B00?style=flat-square&logo=openjdk&logoColor=white" alt="Java 17"></a>&nbsp;<a href="generation/README.md"><img src="https://img.shields.io/badge/FastAPI-AnimalLift-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI · AnimalLift"></a>&nbsp;<a href="deploy/README.md"><img src="https://img.shields.io/badge/GCP_VM-Runpod_A40-4285F4?style=flat-square&logo=googlecloud&logoColor=white" alt="GCP VM · Runpod A40"></a>

<br><br>

<img src="docs/media/beside-demo.gif" width="320" alt="Beside 앱 시연: 사진 고르기 → 3D 만드는 중 → 미리보기 → AR 바닥 찾기·배치 → 상호작용(부르기·앉아·쓰다듬기·이동) → 두 번째 강아지 → 저장한 강아지">

<sub>앱 시연 — 사진 고르기 → 3D 만들기 → 미리보기 → AR 배치 → 상호작용 → 저장한 강아지</sub>

<br><br>

<table align="center">
  <tr>
    <th>📷 고르기</th>
    <th>🧊 만들기</th>
    <th>🐾 곁에 두기</th>
  </tr>
  <tr>
    <td align="center">갤러리에서 고르거나<br>바로 촬영</td>
    <td align="center">서버가 AnimalLift 로<br>3D 모델(GLB) 생성</td>
    <td align="center">AR 바닥에 놓고<br>부르기 · 앉아 · 쓰다듬기 · 이동</td>
  </tr>
</table>

[시스템 구성](#시스템-구성) · [주요 결과](#주요-결과) · [최종보고서](report/최종보고서.md) · [빠른 시작](#빠른-시작)

</div>

---

사진 한 장으로 반려동물을 3D로 재현하고 AR로 곁에 두는 캡스톤 프로젝트다(중앙대학교 소프트웨어학부, 팀 Beside). 사진을 올리면 3D 모델(GLB)을 만들어 휴대폰 AR 화면에 놓고, 탭한 곳으로 걸어가게 하거나 상호작용 버튼으로 반응하게 할 수 있다. 이 리포에 앱 · 서버 · 3D 생성 · 운영 코드와 실험 기록, 보고서 · 발표 자료가 함께 있다.

발표는 2026-12-04 다. 2026-12-02 부터 발표 전 배포 동결이다(태그 `demo-1204` = `eca4e59`, [deploy/FREEZE](deploy/FREEZE)). 운영 VM 은 main `e222ec1`(배포 창 3, 2026-11-27)로 돈다. 남은 일과 담당은 [docs/CHECKLIST.md](docs/CHECKLIST.md), 단계·완료 기준은 [docs/PLAN.md](docs/PLAN.md).

표기: **[구현됨]** 코드·테스트가 리포에 있고 실행된다 / **[실험 결과]** 측정값과 조건이 기록돼 있다 / **[계획]** 아직 안 했다. Unity 트랙은 기기 확인 여부를 **[검증됨]** · **[미검증]** 으로 따로 적는다. 보조 표기까지 모은 정의는 [docs/README.md](docs/README.md).

## 팀 · 실제로 한 일

계획([docs/PLAN.md](docs/PLAN.md))은 Backend · Unity · 3D Generation 세 트랙을 한 사람씩 맡는 것이었지만, 실제 일은 아래처럼 나뉘었다. git 커밋 작성자 기준이다(2026-12-06 `origin/main`, 병합 커밋 제외). 한 사람이 처음 만들고 다른 사람이 main 에 다시 올린 작업은 처음 만든 사람에게 적었다. 측정은 아래에 따로 적은 것 말고는 이민우가 했다. 커밋 수는 일의 양이 아니라 누가 리포에 올렸는지이고, AI 도구를 쓴 방식은 아래 'AI 도구 사용' 절에 있다.

| 이름 | GitHub | main 커밋 | 주로 한 일 |
|---|---|---|---|
| 이민우 | minwoo3717 | 643 | Backend 전부 · 추론 서비스 서버 쪽 · 배포 운영 · 측정 대부분 · 계약·문서·보고서 · Unity 일부, PR 52개 중 51개 병합 |
| 정병학 | Iceagest | 7 (+ `Unity` 브랜치 3개: 이민우가 main 에 다시 올림) | Unity 앱 첫 구현과 기기 확인 · AnimalLift 첫 연동(추론 실행·GLB 변환·자동 리깅) · 셸 털 · 털 측정과 3D 생성 조사 |
| 이상헌 | sangheon55 | 3 (+ 열린 PR #54 에 1) | 3D 결과 고치기 실험(보정·디퓨전·TripoSG) · 보고서 폴더 정리 |

**이민우**
- Backend: Spring API v0·v1, 작업 상태 머신·저장·H2, Mock·Real 워커, 계약 테스트, 브라우저 Mock UI, 사진 전처리(ONNX: 여러 마리 거절·배경 제거·품질 검사). 계약 안건 #1~#23 결정과 `api-v1.0`~`v1.2`.
- 추론 서비스 서버 쪽: `/infer` 업로드 모드·토큰, 취소·정리(PR #11), `/healthz` 감시 필드, 요청별 시간·로그·트레이스, 리깅 템플릿 정점 번호 맞추기(PR #30), 털 맵을 GLB 안에 넣기(PR #25).
- 배포·운영: GCP VM · Caddy · Runpod Pod · Tailscale, 백업·감시·알림·Grafana·Tempo, 장애 훈련 18가지, 이중화 Phase 1 과 계획 전환 훈련, 배포 동결 `demo-1204`.
- 측정: AnimalLift 베이스라인 exp-01, exp-02~04(입력·텍스처 A/B), 운영 GLB 검사, 기기 측정 세션 8회, VM 부하 시험 1~5차, 백엔드 단독 성능, 사진 전처리 검사.
- Unity: 계약 DTO·뼈대(10월), 정병학이 `Unity` 브랜치에 만든 셸 털 v2 · FurLab · 그림자 바닥면 · 털 맵 개선을 main 에 다시 올림(PR #29 — 그 브랜치는 폴더 구조가 옛 것이라 그대로 병합할 수 없어 main 구조에 맞춰 다시 커밋했다), 큐 상한 화면·취소, 제품 이벤트·trace, UI 개선: 디자인 UI 시안 E — 지금 화면 7개(PR #31), 탭한 곳으로 걸어가기(PR #47), 시연 빌드.
- 문서·보고서: 계약·아키텍처·계획·점검표, 최종보고서·슬라이드 초안·측정표·발표 근거표·멘토링 대응.

**정병학**
- Unity 앱 첫 구현(PR #1, 2026-10-14): AR 바닥 인식·가운데 배치, API 클라이언트·작업 관리, 런타임 GLB 로더, 셸 털 첫 판, 갤러리 선택, 애니메이션 재생, 앱 측정(metrics), 디자인 UI 첫 판(지금 화면은 이민우의 시안 E 로 바뀜).
- 같은 PR #1 의 3D 생성 첫 판: AnimalLift 실행기(`animallift_runner.py`), GLB 변환기(`convert_asset.py`), 자동 리깅(`rig_transfer.py`), WSL 실행 스크립트.
- `Unity` 브랜치에 올린 작업(2026-11-17, 이민우가 PR #29 로 main 에 다시 올림): 셸 털 v2 · 그림자 바닥면 · 털 측정 도구 FurLab, 변환기의 가이드 텍셀 털 맵(코·발바닥 털 제거)과 텍스처 배경 채우기(`BESIDE_HAIR_META` · `--pad-texture` 의 원본), [털 렌더링 성능 측정](unity/experiments/README.md)(SM-S947N)과 분석 스크립트, [3D 생성 모델 비교](generation/experiments/2026-11-04_model-comparison.md) · [AnimalLift 강건성](generation/experiments/2026-11-05_animallift-robustness.md) · [같은 개 일관성](generation/experiments/2026-11-05_animallift-consistency.md) 조사.
- 기기 확인과 고침: PR #39(털 렌더링·저장한 강아지·촬영 화면, 2026-11-27), PR #44(홈 예시 아이콘·핀치 확대 제거·앱 아이콘, 11-28), `metrics.csv` 작업당 한 줄(11-23).
- PR #49(2026-12-01): 상호작용 버튼 · 엎드리기 · 짖기 · 고개 따라보기(이상헌의 코드를 가져와 붙임), 탭한 곳으로 걸어가기 기기 확인 [검증됨].

**이상헌**
- [3D 결과 고치기 실험 묶음](generation/experiments/2026-11-02_animallift-refine-eval.md)(2026-11-02~12-02): 정리본 · 기록 원본 31개 · 결과 CSV · 그림, 실험별 13개 폴더로 정리, PR #51 병합.
- 2026-12-03 합성 쌍둥이 보정(c2) · 3DDogs 디퓨전(c3) 결과(`docs/gen-twins-refine-d3d-c3-2026-12-03` 브랜치, 열린 PR #54 — main 에는 아직 없음).
- 보고서·발표 문서를 `docs/report/` → [report/](report/README.md) 로 옮기고 README 를 제출용으로 다시 씀(2026-12-02).
- 고개 따라보기 `PetLookAt` 원본: 이상헌이 자기 리포 `sangheon55/beside` 에 올린 코드를 정병학이 PR #49 에서 앱에 가져와 붙였다([unity/CHANGELOG.md](unity/CHANGELOG.md) 2026-12-01).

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
| 3D 결과 고치기 실험 (보정 · 디퓨전 · TripoSG) | **[실험 결과]** 서비스에 넣을 근거가 된 조건 없음. 체형 정답이 있는 합성 쌍둥이에서 디퓨전 입력의 체형 오차가 조금 큼(+0.22%p). 보정은 사진 점수가 아주 조금 오르지만(+0.0019) 같은 개를 다른 방향에서 찍은 메시끼리 차이가 두 배(1.66% → 3.25%) | [정리본](generation/experiments/2026-11-02_animallift-refine-eval.md) |

## 실험 기록

| 분야 | 위치 | 들어 있는 것 |
|---|---|---|
| 3D 생성 | [generation/experiments/](generation/experiments/README.md) | AnimalLift 베이스라인 exp-01 · 생성 모델 비교 · 방해 요소 · 같은 개 일관성 · 입력·텍스처 exp-02~04 · GLB 검사 · 결과 고치기 실험 묶음([실험 13개별](generation/experiments/2026-11-02_animallift-refine-eval/per-experiment/README.md) 방법 · 결과 파일 · 대표 이미지, 기록 원본 31개) |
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
├─ CLAUDE.md        공통 작업 원칙, 아키텍처, 계약 변경 규칙, 상태 표기 규칙
├─ LICENSE          팀 코드·문서: All rights reserved (캡스톤 평가·열람용 공개)
├─ THIRD_PARTY_NOTICES.md  외부 구성요소(글꼴·플러그인·Unity 샘플·소리·사진·모델)의 출처와 라이선스
├─ report/          보고서·발표 자료 — 최종보고서, 슬라이드 초안, 측정표, 발표 근거표, 멘토링 대응
├─ docs/            색인 docs/README.md — CONTRACT.md(계약 통합본), 아키텍처, 단계별 계획·점검표, openapi.yaml, GLB 에셋 계약, 측정 항목, 운영(ops)·성능(perf) 기록, 이 README 첫 화면 시연 GIF(media/)
├─ backend/         Spring Boot 3.2 / Java 17 — API v0(동결)·v1, Mock/Real 워커, 브라우저 Mock UI
├─ unity/           Unity 6 Android AR 앱 (앱 코드는 Assets/Beside, 셸 털·털 측정 도구 FurLab), 문서 docs/·앱 실험 기록 experiments/
├─ generation/      3D 생성 트랙 — FastAPI 추론 서비스(AnimalLift), GLB 변환·리깅·평가 도구, 실험 기록 experiments/
├─ deploy/          VM 배포 — Docker Compose, Caddy(HTTPS·Basic 인증), 백업·감시·모니터링·GCP·Runpod 스크립트, 배포 동결 FREEZE, 절차 README
└─ scripts/         색인 scripts/README.md — e2e_mock(업로드 → 폴링 → GLB 다운로드), VM 배포·점검, 이중화 전환, 기기 세션·시연 APK, 부하(load/)·성능(perf/)·장애 훈련(fault/), 털 측정 분석
```

## 진행 상황

### 최종 상태 (2026-12-02, 동결 태그 `demo-1204` 기준)

- **[구현됨] 서버·계약**: Spring API v1 `/api/v1`(앱·브라우저가 쓰는 계약, v0 `/api/jobs` 는 동결), Mock·Real 워커, H2 파일 DB, 실행별 측정, 계약 테스트. 계약 태그는 `api-v1.0`(3ae3ca1) · `api-v1.1`(fe10683, 큐 상한 — 운영은 꺼 둠) · `api-v1.2`(f6dfa66)다 — [docs/api/CHANGELOG.md](docs/api/CHANGELOG.md).
- **[구현됨: 적용] 운영**: 운영 VM `https://beside-team.duckdns.org` 은 main `e222ec1`(PR #42, 배포 창 3: 2026-11-27 14:59~15:02 UTC)로 돈다 — [deploy/README.md](deploy/README.md) '코드' 행. `e222ec1` 뒤 `demo-1204` 까지 `backend/` 는 바뀌지 않았다. GPU 는 Runpod A40 Pod 를 쓸 때만 켠다. 백업·VM 감시·로그·알림·추적과 대기 VM(이중화 Phase 1)은 [docs/ops/RUNBOOK.md](docs/ops/RUNBOOK.md), [docs/ops/REDUNDANCY.md](docs/ops/REDUNDANCY.md).
- **[구현됨: 적용] 배포 동결**: 2026-12-02 PR #49 병합 뒤 `deploy/FREEZE` 커밋 `eca4e59` 에 태그 `demo-1204` 를 달았다. 운영 VM 은 다시 배포하지 않았다. `deploy/FREEZE` 가 있는 체크아웃에서는 `scripts/deploy_vm.sh` 가 멈춘다(긴급 배포·해제는 [deploy/README.md](deploy/README.md) '배포 동결').
- **[실험 결과]**: AnimalLift 베이스라인 [exp-01](generation/experiments/2026-11-17_exp-01_baseline-runpod.md), 입력·텍스처 [exp-04](generation/experiments/2026-11-26_exp-04_ab-input-texture.md) 자동 지표(사람 채점은 [계획]), [운영 GLB 3종 검사](generation/experiments/2026-11-27_glb-validator.md), [기기 측정 세션 8회](docs/ops/data/2026-11-29_device-session/README.md)(2026-11-29, SM-S947N), [관측 보강 확인](docs/ops/data/2026-11-27_obs-wave3-apply/README.md)(Pod 한 trace, 기기 앱 이벤트 43건), VM 부하 시험 1~5차 [docs/perf/load/](docs/perf/load/), [장애 훈련](docs/ops/2026-11-20_failure-drills.md), [스테이징 훈련](docs/ops/2026-11-26_staging-drills.md), [계획 전환 훈련](docs/ops/2026-11-26_failover-drills.md), [GPU Pod 로그·트레이스 확인](docs/ops/data/2026-11-26_pod-log-check/README.md), 3D 생성 모델 비교·방해 요소·같은 개 일관성·결과 고치기 실험 [generation/experiments](generation/experiments/README.md), 백엔드 단독 성능 [docs/perf/README.md](docs/perf/README.md), 털 렌더링 성능 [unity/experiments](unity/experiments/README.md).
- **Unity [검증됨]**: 2026-11-28 기기(SM-S947N)에서 홈 예시 아이콘·핀치 확대 제거·동작 끊김 자세·기본 서버·앱 아이콘, 2026-12-01 기기에서 탭한 곳으로 걸어가기·상호작용·엎드리기·고개 따라보기를 확인했다 — [unity/CHANGELOG.md](unity/CHANGELOG.md). 컴파일만 확인한 **[미검증]** 범위는 [unity/README.md](unity/README.md) '상태' 절이 원본이다.
- **[계획]** 발표 당일: GPU Pod 를 태그 `demo-1204` 코드로 띄우고 `scripts/demo_check.sh` 로 점검한다 — [docs/ops/RUNBOOK.md](docs/ops/RUNBOOK.md) '발표 당일 GPU 절차'. 발표 뒤: 동결 해제, 사람 품질 채점, 앱 `metrics.csv` 남은 2회, 큐 상한을 운영에서 켜기(Unity 새 빌드 뒤), 요청 제한, 보존 정책 자동 삭제, 이중화 Phase 2·3.

### 2026-11-27 ~ 12-02 에 더해진 것

- **[실험 결과]** 2026-11-27 운영 GLB 3종 검사, 2026-11-28 exp-02~04 생성·자동 지표(사람 블라인드 채점은 [계획], [generation/experiments](generation/experiments/README.md)).
- **[실험 결과]** 2026-11-29 첫 기기 측정 세션 8회([기록](docs/ops/data/2026-11-29_device-session/README.md)). 앱 `metrics.csv` 10회 중 남은 2회와 `/admin` 올리기는 [docs/CHECKLIST.md](docs/CHECKLIST.md) M9.
- **Unity [검증됨]** 탭한 곳으로 걸어가기(2026-11-30 구현, 12-01 기기 확인), 상호작용·엎드리기·고개 따라보기(2026-12-01 기기 확인). [unity/README.md](unity/README.md), [unity/CHANGELOG.md](unity/CHANGELOG.md).
- **[실험 결과]** 2026-11-02 ~ 12-02 3D 결과 고치기 실험 묶음을 리포로 옮김([정리본](generation/experiments/2026-11-02_animallift-refine-eval.md)).
- 2026-12-02 발표 전 배포 동결 `demo-1204`(PR #49 병합 뒤, 운영 VM 재배포 없음). 해제는 [deploy/FREEZE](deploy/FREEZE) 를 지우는 커밋.
- 2026-12-02 보고서·발표 문서를 `docs/report/` 에서 [report/](report/README.md) 로 옮김(링크 함께 고침). 코드 폴더 위치는 그대로다.

<details>
<summary>2026-11-26 기준 (그때 쓴 그대로, 기록용 — 위 '최종 상태' 가 지금 사실이다)</summary>

- **[구현됨] 서버·계약**: Spring v1 `/api/v1`(Unity·브라우저가 쓰는 계약, v0 `/api/jobs` 는 동결), Mock·Real 워커, H2 파일 DB, 실행별 측정(`job_runs`·`events.jsonl`), 계약 테스트. 계약 안건 #1~#23 은 2026-11-21 계약 회의 대신 Backend 담당이 정했다([docs/CONTRACT.md](docs/CONTRACT.md) §7). 태그 `api-v1.0`(3ae3ca1)·`api-v1.1`(fe10683, 큐 상한 — 운영은 꺼 둠)·`api-v1.2`(f6dfa66, 2026-11-22: 대기 정보·취소·공유·보관함·관리·품질 평가)가 main 에 있다([docs/api/CHANGELOG.md](docs/api/CHANGELOG.md)).
- **[구현됨] 운영**: GCP VM `https://beside-team.duckdns.org`(main `2569998`, 2026-11-27 08:08~08:10 UTC 배포, real·prod, 추론 시간 제한 120 s) → Tailscale → Runpod A40 Pod 의 AnimalLift + GLB 변환(털 맵은 GLB 안) + 자동 리깅(템플릿이 있을 때만, 번호 맞추기 도구 PR #30). Pod 는 쓸 때만 켠다. 배포·백업·감시는 [deploy/README.md](deploy/README.md), 장애 대응은 [docs/ops/RUNBOOK.md](docs/ops/RUNBOOK.md). 서버 이중화는 2026-11-26 사용자 결정으로 발표 전 Phase 1 까지 실행한다([docs/ops/REDUNDANCY.md](docs/ops/REDUNDANCY.md)): 5분 백업 **[구현됨: 적용]**(배포 창 1), 대기 VM `beside-standby` 만듦(운영과 같은 커밋·이미지, Tailscale 로그인), 계획 전환 훈련 D-1·D-3 **[실험 결과]**(2026-11-26, 바깥에서 잰 끊김 약 65 s·63 s, 표지 작업 모두 남음, [기록](docs/ops/2026-11-26_failover-drills.md)).
- **[실험 결과]**: AnimalLift 베이스라인 [exp-01](generation/experiments/2026-11-17_exp-01_baseline-runpod.md)(A40 시간·VRAM), VM 부하 시험 1~5차 [docs/perf/load/](docs/perf/load/)(5차: 큐 상한 19 판정 통과, 장애 재현), 장애 훈련 [docs/ops/2026-11-20_failure-drills.md](docs/ops/2026-11-20_failure-drills.md), 스테이징 터뜨려 보기 S1·S2 [docs/ops/2026-11-26_staging-drills.md](docs/ops/2026-11-26_staging-drills.md), 운영 계획 전환 D-1·D-3 [docs/ops/2026-11-26_failover-drills.md](docs/ops/2026-11-26_failover-drills.md), GPU Pod 로그·작업 트레이스 확인 [docs/ops/data/2026-11-26_pod-log-check/](docs/ops/data/2026-11-26_pod-log-check/README.md), 3D 생성 모델 비교·방해 요소·같은 개 일관성 [generation/experiments](generation/experiments/README.md), 백엔드 단독 성능 [docs/perf/README.md](docs/perf/README.md). 털 렌더링 성능(SM-S947N 1대)은 [unity/experiments](unity/experiments/README.md)에 있다(이 위치를 [CLAUDE.md](CLAUDE.md) 의 [실험 결과] 정의에 넣을지는 결정 전).
- **Unity 앱 [미검증]**(Unity 트랙 표기: 코드는 main 에 있고 컴파일만 확인): 업로드 → 폴링 → 다운로드 → AR 배치, 애니메이션 5종, 셸 털 v2·그림자 바닥면·FurLab(PR #29), 디자인 UI 시안 E(PR #31). main 코드의 Unity 6 에디터 Play·실기기 확인은 [계획]. 털 자세히: [unity/docs/FUR_RENDERING.md](unity/docs/FUR_RENDERING.md).
- **[계획] 발표 전**: 실기기 전체 흐름 영상·logcat, 앱 `metrics.csv` 10회, 품질 평가(exp-02, 평가자 2명 이상), 측정표 3종, 리허설, 이중화 전환 훈련의 GPU 부분(GPU 를 켠 채 넘긴 뒤 작업 COMPLETED, 대기 VM → Pod 8002 — 2026-11-26 훈련은 GPU 재고가 없어 빠짐). **발표 뒤**: 큐 상한을 운영에서 켜기(Unity 새 빌드 뒤), 요청 제한, 보존 정책 자동 삭제, 이중화 Phase 2·3.
- **직접 할 일**: `backend/storage/results/sample-dog.glb`는 0바이트다. [GLB_SPEC](docs/asset/GLB_SPEC.md)을 만족하고 라이선스 문제없는 GLB로 바꿔야 Mock 흐름에서 Unity 로드를 확인할 수 있다.

</details>

## 사전 요구

| 대상 | 필요한 것 | 근거 |
|---|---|---|
| Backend 빌드·시험(빠른 시작) | JDK 17(CI 는 Temurin 17). Windows 에서 전처리(ONNX Runtime)를 켜려면 msvcp140 14.40 이상을 가진 JDK(예 Microsoft Build of OpenJDK 17) | [backend-ci.yml](.github/workflows/backend-ci.yml), [backend/README.md](backend/README.md) 'Windows JDK' |
| 브라우저 Mock UI·스크립트 시험 | Node.js 20 이상(CI 는 22), npm 설치 불필요 | [backend/README.md](backend/README.md), [backend-ci.yml](.github/workflows/backend-ci.yml) |
| 추론 서비스·3D 도구 | Python 3.10(CI 와 같음). 실제 모델은 NVIDIA GPU + conda Python 3.10.20 · torch 2.4.0+cu124(exp-01 은 Runpod A40) | [ANIMALLIFT_SETUP.md](generation/inference_service/ANIMALLIFT_SETUP.md), [exp-01](generation/experiments/2026-11-17_exp-01_baseline-runpod.md) |
| Unity 앱 | Unity 6000.6.0f1 + Android Build Support. 기기는 ARCore 를 쓰는 Android, 최소 API 34(Android 14) | `unity/ProjectSettings/ProjectVersion.txt`, [unity/README.md](unity/README.md) '환경' |
| VM 배포 | Docker Compose, Tailscale(VM ↔ GPU Pod) | [deploy/README.md](deploy/README.md) |
| 부하 시험 | k6 v2.3.0 | [scripts/load/README.md](scripts/load/README.md) |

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

## 알려진 한계

- **Mock 샘플 GLB 는 0바이트다.** `backend/storage/results/sample-dog.glb` 는 빈 자리표시 파일이라 mock 흐름의 `asset.bytes` 가 0 이고, `e2e_mock` 은 마지막에 0바이트 경고를 낸다. 실제 GLB 는 real 프로파일(GPU Pod)에서 만든다. AnimalLift 출력은 SMAL 파생(학술용 라이선스)이라 이 자리에 그대로 넣지 않는다.
- **3D 는 사진 첫 1장만 쓴다.** 앱이 여러 장을 올려도 추론 서비스는 첫 장으로 만든다(`generation/inference_service/app.py` 의 `image_paths[0]`).
- **리깅은 템플릿이 있는 Pod 에서만 된다.** 리깅 템플릿은 SMAL 파생이라 리포 밖에 두고, 없으면 정적 GLB 를 내고 앱은 동작 버튼을 숨긴다 — [ANIMALLIFT_SETUP.md](generation/inference_service/ANIMALLIFT_SETUP.md).
- **기기 측정은 1종·8회다.** Samsung SM-S947N 1대, 목표 10회 중 8회, 입력은 AI 생성 사진이다 — [기기 세션 기록](docs/ops/data/2026-11-29_device-session/README.md).
- **사람 품질 채점은 아직 없다 [계획].** exp-04 는 자동 지표와 Claude 채점(참고, 사람 평가 아님)만 있다 — [exp-04](generation/experiments/2026-11-26_exp-04_ab-input-texture.md).
- **큐 상한(`api-v1.1`)은 운영에서 꺼 두었다.** `QUEUE_FULL` 을 아는 Unity 빌드를 깐 뒤에 켠다 — [docs/api/CHANGELOG.md](docs/api/CHANGELOG.md).
- **탭 걷기는 수평 바닥만 안다.** 벽을 탭하면 벽 너머 쪽으로 걸어간다 — [unity/README.md](unity/README.md) '상태'.

## 트랙별 진입점

| 트랙 | 문서 |
|---|---|
| Backend | [backend/README.md](backend/README.md), [backend/CLAUDE.md](backend/CLAUDE.md) |
| Unity | [unity/README.md](unity/README.md), [unity/CLAUDE.md](unity/CLAUDE.md) |
| 3D Generation | [generation/README.md](generation/README.md), [generation/CLAUDE.md](generation/CLAUDE.md) |
| 공통 | [docs/README.md](docs/README.md)(문서 색인·읽는 순서·상태 표기), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/CONTRACT.md](docs/CONTRACT.md), [docs/PLAN.md](docs/PLAN.md), 계약 안건과 결정 [docs/api/REVIEW_CHECKLIST.md](docs/api/REVIEW_CHECKLIST.md) |
| 배포·운영 | [deploy/README.md](deploy/README.md)(VM 배포 절차·동결), [docs/ops/RUNBOOK.md](docs/ops/RUNBOOK.md)(장애 대응) |
| 스크립트 | [scripts/README.md](scripts/README.md) |
| 보고서·발표 | [report/README.md](report/README.md) |

## 기여 규칙

- 작업 원칙, 상태 표기, 계약 변경 규칙, 커밋 접두사는 [CLAUDE.md](CLAUDE.md) 를 먼저 읽는다. 트랙 규칙과 명령은 `backend/` · `unity/` · `generation/` 의 `CLAUDE.md` 에 있다. 이 파일들은 AI 도구가 읽는 이름이지만 팀 규칙 문서다.
- 계약(API·GLB·측정 이름)은 문서를 먼저 고치고 계약 테스트를 돌린다. 원본은 [docs/api/openapi.yaml](docs/api/openapi.yaml), [docs/asset/GLB_SPEC.md](docs/asset/GLB_SPEC.md), [docs/METRICS.md](docs/METRICS.md).
- 2026-12-02 부터 발표 전 배포 동결이다. 운영 VM 배포 절차와 해제는 [deploy/README.md](deploy/README.md) '배포 동결'.

## AI 도구 사용

- 코딩·문서·리뷰에 Claude Code(Anthropic)와 GitHub Copilot 을 썼다. 2026-12-02 main `76c9d9e` 기준 커밋 709개 중 666개에 AI 도구 공동 작성자 줄(`Co-Authored-By`: Claude 623개, Copilot 43개)이 있다(`git log`). Unity 기능 일부는 Copilot 이 명세대로 쓰고 Claude Code 가 리뷰했다([unity/CHANGELOG.md](unity/CHANGELOG.md)).
- 무엇을 만들지와 계약·배포·병합 결정은 팀원이 했고, 결과는 팀원이 시험과 기기에서 확인했다. Unity 의 [검증됨] 은 팀원이 에디터·기기에서 확인한 것이다.
- AI 도구가 읽는 규칙 파일은 `CLAUDE.md`(루트와 트랙 3개)다. Copilot 용 `.github/copilot-instructions.md` 는 발표 전 작업용 지시라 발표(12/04) 뒤 지운다 [계획].
- Claude 채점은 사람 평가가 아니다. exp-04 의 Claude 블라인드 채점은 **[실험 결과: 참고, 사람 평가 아님]** 으로 적고 판정에 쓰지 않았다. 사람 채점은 [계획]이다.
- 일부 입력 사진은 AI 생성 이미지다(2026-11-05 강건성·일관성 조사, 2026-11-29 기기 측정 세션). 각 기록의 조건 표에 AI 생성 사진이라고 밝혔다. 3D 결과 고치기 실험의 설계·분석 노트는 Claude 와 함께 썼다([정리본](generation/experiments/2026-11-02_animallift-refine-eval.md) '담당' 행).

## 라이선스

- 팀이 쓴 코드·문서·에셋은 **All rights reserved** 다. 캡스톤 평가와 열람을 위해 공개하며, 허락 없이 재사용할 권리는 주지 않는다 — [LICENSE](LICENSE).
- 함께 들어 있거나 실행 때 받는 외부 구성요소(글꼴, NativeGallery, Unity 샘플·템플릿, 소리·시험 사진, ONNX 모델, AnimalLift)는 각자의 라이선스를 따른다 — [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- `unity/Assets/Models/n02085782_186 (1)_*` 는 SMAL 파생 AnimalLift 시험 출력이다. 연구·비상업 조건이고, 'SMAL 파생 데이터는 커밋하지 않는다' 규칙의 알려진 예외다 — [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 3절.
