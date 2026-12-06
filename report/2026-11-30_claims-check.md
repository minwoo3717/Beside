# 발표 근거표와 피할 과장 (2026-11-30)

12/04 최종 발표와 보고서에서 세 트랙(Backend·Unity·3D 생성)이 같은 숫자를 같은 조건으로 말하게 하는 기준표다. [PLAN](../docs/PLAN.md) 5단계 산출물 '측정표 3종 + 환경, 실험 기록과 숫자 일치' 중 비어 있던 부분을 채운다.

- **새로 잰 것은 없다.** 모든 숫자는 출처 문서의 값을 원문대로 옮겼다. 출처는 `파일:줄` 이고, 줄 번호는 발표 전 동결 태그 `demo-1204`(`eca4e59`) 기준이다. 처음에는 2026-11-30 `bb23130` 기준으로 썼고, 2026-12-02 에 그 뒤 밀린 두 곳(§4 6·17번의 `unity/README.md` 줄)을 고쳤다. main 에서는 그 뒤 고친 문서의 줄이 밀릴 수 있으니 태그에서 연다. 태그에서는 이 폴더의 문서가 `docs/report/` 에 있다.
- **2026-12-02 고침**: 과장 17번(걸어가기)을 2026-12-01 기기 확인([검증됨], 세부 경우는 [계획])에 맞췄다. `unity/experiments/` 가 [실험 결과] 기록 위치가 되어(2026-12-02 결정, 루트 CLAUDE.md) 털 측정의 'S11 결정 전' 표시를 뺐다. 과장 5번에 라이선스 결정(S9, 2026-12-02)을 적었다.
- **계약 파일**(openapi.yaml·GLB_SPEC.md·METRICS.md)은 바꾸지 않았다.
- **표기**: [측정표](2026-11-27_measurements.md)와 같다. [실험 결과]·[계산]·[가설]·[가정·파생]·[제안값]·[적용]·[구현됨]·[검증됨]·[미검증]·[계획]. [검증됨]·[미검증] 은 Unity 트랙의 기기 확인 표기다([unity/README.md](../unity/README.md)).

## 0. 이 문서와 기존 문서의 관계

처음 요청은 세 가지를 새로 만드는 것이었다. 리포를 확인하니 두 가지는 이미 있었다. 이 문서는 없던 것만 더한다.

| 요청한 산출물 | 리포 상태 (2026-11-30) | 이 문서에서 한 것 |
|---|---|---|
| 1. 측정표 3종(서버·추론·앱) + 환경·조건·상태, 빈칸은 [계획] | 있음: [2026-11-27_measurements.md](2026-11-27_measurements.md) 측정표 1(서버)·2(추론)·3(앱)·환경·'빈칸과 다음 측정'. 앱 `metrics.csv` 는 2026-11-29 기기 세션 8회로 이미 채워졌다 | 다시 쓰지 않는다. §1 에 빈칸만 모았다 |
| 2. 발표 흐름 초안(문제 → 구현 → 실험 → 결과 → 개선) | 있음: [2026-11-27_slides-outline.md](2026-11-27_slides-outline.md) 세 번째 개정(22장 + 부록) | §2 에 흐름 대응표, §3 에 **슬라이드별 근거 문장·숫자·출처 표**를 새로 만들었다 |
| 3. 발표에서 피할 과장 목록 | 없음. 최종보고서 5절 '한계' 표와 슬라이드 초안의 '정직하게' 줄에 흩어져 있다 | §4 에 새로 만들었다 |

처음 요청의 배경 중 지금과 다른 것이 있다.
- 'origin/Unity 브랜치에만 있다' 던 털 측정·모델 비교·일관성·견고성 기록은 지금 main 에 있다(`unity/experiments/2026-11-03_fur-benchmark.md`, `generation/experiments/2026-11-04_model-comparison.md` 등, `git ls-tree origin/main`). 그래서 '브랜치 기록' 표시 대신 각 기록의 상태 표기를 따른다. 털 측정은 2026-11-30 에는 S11 결정 전이었고([docs/CHECKLIST.md:56](../docs/CHECKLIST.md)), 2026-12-02 결정으로 `unity/experiments/` 도 [실험 결과] 기록 위치가 됐다(루트 [CLAUDE.md](../CLAUDE.md) 상태 표기).
- '앱 metrics.csv 0건' 은 2026-11-29 기기 세션으로 8회가 되었다([docs/ops/data/2026-11-29_device-session/README.md:31](../docs/ops/data/2026-11-29_device-session/README.md)).

## 1. 측정표의 빈칸 [계획]

숫자 자체는 [측정표](2026-11-27_measurements.md)에 있다. 발표에서 '없다' 고 말해야 하는 칸만 모았다.

| 칸 | 지금 | 출처 |
|---|---|---|
| 3D 품질 6항목(`faceShape`·`ears`·`bodyProportion`·`furColor`·`pattern`·`textureArtifacts`) 사람 채점 | 0건 [계획]. exp-04 의 Claude 블라인드 채점은 '참고, 사람 평가 아님' 이다 | [docs/METRICS.md:10](../docs/METRICS.md), [generation/experiments/2026-11-26_exp-04_ab-input-texture.md:10](../generation/experiments/2026-11-26_exp-04_ab-input-texture.md) |
| 앱 `metrics.csv` | 8회(목표 10회), 기기 1종. 2회 더·기기 2종·`/admin` 올리기는 [계획] | [docs/METRICS.md:10](../docs/METRICS.md), [docs/ops/data/2026-11-29_device-session/README.md:10·31](../docs/ops/data/2026-11-29_device-session/README.md) |
| 서버·추론 경로에서 사진 10장 이상 | 0건 [계획] | [docs/METRICS.md:10](../docs/METRICS.md) |
| 실기기 전체 흐름 영상 | 0개. 녹화 파일을 받지 못했다 [계획] | [docs/CHECKLIST.md:31](../docs/CHECKLIST.md) |
| 외부 가동 감시(R3) | 0개 [계획] | [docs/ops/2026-11-20_failure-drills.md:145](../docs/ops/2026-11-20_failure-drills.md) |

## 2. 발표 흐름 대응표

[슬라이드 초안](2026-11-27_slides-outline.md)의 장 번호를 루트 CLAUDE.md 의 '문제 → 구현 → 실험 → 결과 → 개선' 에 맞춘 것이다. 장 안에서는 '실패 사례 → 원인 → 개선 → 비교' 로 말한다(초안 '방향').

| 단계 | 장 | 한 줄 |
|---|---|---|
| 문제 | 3 사진 한 장으로 · 4 목표와 기준 | 사진 → 3D 는 GPU 가 들고 느리다, 폰에서 가볍게 그려야 한다, 동시 사용자가 몰리면 GPU 앞에 줄이 생긴다 |
| 구현 | 5 타임라인 · 6 시스템 구성 · 7 다섯 칸 · 8 사진 · 9~11 3D(비워 둠) · 12 털 | 계약·Mock 먼저, VM + A40, 사진 검사·크롭, AnimalLift, 털 맵을 GLB 안에 |
| 실험 | 13 실기기 · 15 부하 · 16 장애 | 실기기 8회, 부하 1~5차, 장애 18가지 재현 |
| 결과 | 19 시연 · 20 목표 대비 결과 | 숫자는 §3 표 그대로 |
| 개선 | 15 큐 상한 · 16~17 감지·알림 · 18 전환 · 21 회고·다음 | 각 개선의 전 → 뒤 값과 남은 [계획] |

## 3. 슬라이드별 근거표

장마다 화면이나 말에 쓸 문장, 그 안의 숫자, 상태, 출처다. **숫자를 바꾸거나 반올림해 말하려면 이 표와 출처를 먼저 고친다.** 숫자가 없는 장(1·2·3·5·6·7·19·21·22)은 뺐다. 9~11장(3D)은 3D 트랙이 고르기 전의 후보다.

| 장 | 문장 | 숫자 | 상태 | 출처 |
|---|---|---|---|---|
| 4 | 쏘카 규모를 가정해 목표 트래픽을 정했다 | 피크 동시 1,800명, 평상시 약 37 RPS, 최악 약 920 RPS | [가정·파생] | [docs/perf/load/TRAFFIC_MODEL.md:22·65](../docs/perf/load/TRAFFIC_MODEL.md) |
| 8 | 공개 개 사진으로 업로드 검사를 맞춰 봤다 | 6장 모두 사람 기대와 같음(임계 0.40) | [실험 결과] | [docs/preprocess/2026-11-05_photo-check.md:5·42](../docs/preprocess/2026-11-05_photo-check.md) |
| 8 | 업로드 검사 시간(개발 PC) | 검사 중앙값 221 ms(198~227, 실행 a) | [실험 결과] | [docs/preprocess/2026-11-05_photo-check.md:62·64](../docs/preprocess/2026-11-05_photo-check.md) |
| 8 | 운영 VM 의 크롭·배경 제거 | 1,900 ms(1,883~1,942), 기기 세션 8회 서버 로그 | [실험 결과] | [docs/ops/data/2026-11-29_device-session/README.md:31·64](../docs/ops/data/2026-11-29_device-session/README.md) |
| 9~11 후보 | 같은 GPU 에서 AnimalLift 가 가장 느리다 | 1장당 SF3D 0.67 s · TripoSR 1.63 s · AnimalLift 5.31 s (RTX 4060 Ti) | [실험 결과] | [generation/experiments/2026-11-04_model-comparison.md:7·14](../generation/experiments/2026-11-04_model-comparison.md) |
| 9~11 후보 | 그래도 고른 이유: 고정 토폴로지와 털 정보 | 정점 4,310 고정, 털 맵(hair.npz) | [실험 결과] | [generation/experiments/2026-11-04_model-comparison.md:15·32](../generation/experiments/2026-11-04_model-comparison.md) |
| 9~11 후보 | 결과에서 개를 구분하는 것은 거의 털색이다 | 털색 AUC 0.98, 털 길이 0.88, 모양 0.64 | [실험 결과] | [generation/experiments/2026-11-05_animallift-consistency.md:14](../generation/experiments/2026-11-05_animallift-consistency.md) |
| 9~11 후보 | 텍스처 패딩으로 섬 가장자리 초록이 줄었다 | `seamGreenRatio@mip2` 0.075 → 0.025, 12장 모두 | [실험 결과] | [generation/experiments/2026-11-26_exp-04_ab-input-texture.md:165](../generation/experiments/2026-11-26_exp-04_ab-input-texture.md) |
| 9~11 후보 | (참고) Claude 블라인드 채점도 같은 방향 | `textureArtifacts` 3.00 → 3.92, 12장 중 11장. 사람 평가 아님 | [실험 결과: 참고] | [generation/experiments/2026-11-26_exp-04_ab-input-texture.md:10·168](../generation/experiments/2026-11-26_exp-04_ab-input-texture.md) |
| 9~11 또는 20 | A40 에서 사진 한 장 추론 | `inferMs` 중앙값 3,761 ms(평균 3,989, p95 4,326), 539건 | [실험 결과] | [generation/experiments/2026-11-17_exp-01_baseline-runpod.md:8·68·72](../generation/experiments/2026-11-17_exp-01_baseline-runpod.md) |
| 12 | 쉘 털은 겹 수에 비례한다 | 가까이 1겹당 1.33 ms, 30 FPS 예산 26.7 ms 안에서 약 18겹 | [실험 결과] | [unity/experiments/2026-11-03_fur-benchmark.md:16](../unity/experiments/2026-11-03_fur-benchmark.md) |
| 12 | 최적화 효과(가까이) | 쉘 수 자동 조절 −45%, 셰이더 v2 −16% | [실험 결과] | [unity/experiments/2026-11-03_fur-benchmark.md:19](../unity/experiments/2026-11-03_fur-benchmark.md) |
| 13 | 실기기에서 업로드부터 첫 AR 배치까지 | `e2eMs` 중앙값 21,121 ms(18,633~23,660), 8회 | [실험 결과] | [docs/ops/data/2026-11-29_device-session/README.md:31·41](../docs/ops/data/2026-11-29_device-session/README.md) |
| 13 | 그중 서버를 기다린 시간 | `waitMs` 12,561 ms, 몫 중앙값 60.3 % | [실험 결과] | [docs/ops/data/2026-11-29_device-session/README.md:38·51](../docs/ops/data/2026-11-29_device-session/README.md) |
| 13 | 앱 쪽 구간은 모두 1 s 미만 | `uploadMs` 537.5 · `downloadMs` 130 · `loadMs` 71 ms | [실험 결과] | [docs/ops/data/2026-11-29_device-session/README.md:37·39·40](../docs/ops/data/2026-11-29_device-session/README.md) |
| 13 | 나머지는 평면 찾기·탭 대기 | 7,570 ms(5,191~10,408) | [계산] | [docs/ops/data/2026-11-29_device-session/README.md:50](../docs/ops/data/2026-11-29_device-session/README.md) |
| 13 | FPS | `avgFps` 8회 모두 30.0(상한으로 봄) · `memMB` 216 | [실험 결과], 상한 해석 [가설] | [docs/ops/data/2026-11-29_device-session/README.md:42·44·56](../docs/ops/data/2026-11-29_device-session/README.md) |
| 15 | API 계층은 9,000명을 8분 버텼다 | 185.1 요청/s, 서버 5xx 0 | [실험 결과] | [docs/perf/load/2026-11-18_vm-1st.md:104·111](../docs/perf/load/2026-11-18_vm-1st.md) |
| 15 | 폴링을 올리면 어디서 무너지나 | 900 요청/s 유지(VM CPU 평균 85.8 %), 1,200 요청/s 에서 무너짐, 규칙상 마지막 통과 300 요청/s | [실험 결과] | [docs/perf/load/2026-11-18_vm-1st.md:14](../docs/perf/load/2026-11-18_vm-1st.md) |
| 15 | 900 요청/s 의 흠 | drop 509건(0.19 %), CPU 85.8 % 로 기준 85 % 를 넘음 | [실험 결과] | [docs/perf/load/2026-11-18_vm-1st.md:177](../docs/perf/load/2026-11-18_vm-1st.md) |
| 15 | GPU 1대의 처리 용량 | S_busy 8.81 s → 409건/h | [실험 결과·계산] | [docs/perf/load/2026-11-21_vm-5th.md:34](../docs/perf/load/2026-11-21_vm-5th.md) |
| 15 | 상한이 없으면 | 383건 중 132건(34.5 %)이 600 s 흐름 시간 초과 | [실험 결과] | [docs/perf/load/2026-11-21_vm-5th.md:34·50](../docs/perf/load/2026-11-21_vm-5th.md) |
| 15 | 상한 19 이면 | 337건 중 51건(15.1 %) 바로 503 `QUEUE_FULL`, 받은 286건 모두 COMPLETED, 최대 대기 176.3 s | [실험 결과] | [docs/perf/load/2026-11-21_vm-5th.md:35](../docs/perf/load/2026-11-21_vm-5th.md) |
| 16 | 실제 배포에서 장애를 일부러 재현했다 | 18가지 | [실험 결과] | [docs/ops/2026-11-20_failure-drills.md:1](../docs/ops/2026-11-20_failure-drills.md) |
| 16 | backend 멈춤(FD2) 전 → 뒤 | 189 s 응답 없음·재시작 없음 → 112 s 에 VM 감시가 재시작 | [실험 결과·계산] | [docs/ops/2026-11-20_failure-drills.md:37](../docs/ops/2026-11-20_failure-drills.md) |
| 16 | 추론 토큰 불일치(FD17) 뒤 | 9.8 s 에 🔑 알림(스텁 재시작 포함) | [실험 결과] | [docs/ops/2026-11-20_failure-drills.md:116](../docs/ops/2026-11-20_failure-drills.md) |
| 17 | 운영에 알림을 깔았다 | Grafana 알림 공급 파일 18개 | [적용] | [docs/ops/data/2026-11-27_obs-wave3-apply/README.md:25](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) |
| 17 | 문의 번호 하나로 앱 → 서버 → GPU 가 한 trace | span 21개 | [실험 결과] | [docs/ops/data/2026-11-27_obs-wave3-apply/README.md:44](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) |
| 17 | 스테이징에서 터뜨려 본 첫 감지 | 과부하 1분 42초, backend 앞 지연 3분 35초(옛 규칙은 감지 없음) | [실험 결과] | [docs/ops/2026-11-26_staging-drills.md:27](../docs/ops/2026-11-26_staging-drills.md) |
| 18 | 대기 VM 으로 계획 전환 끊김 | 넘기기 65.0\~68.1 s, 되돌리기 63.0\~64.1 s | [실험 결과] | [docs/ops/2026-11-26_failover-drills.md:33](../docs/ops/2026-11-26_failover-drills.md) |
| 18 | 계획 전환에서 잃은 작업 | RPO 0 | [실험 결과] | [docs/ops/2026-11-26_failover-drills.md:85](../docs/ops/2026-11-26_failover-drills.md) |
| 18 | 훈련에서 찾은 정지 SIGKILL 을 고쳤다 | 운영 정지 1.18 s, 종료 코드 143 | [실험 결과] | [docs/ops/2026-11-27_backend-stop.md:83](../docs/ops/2026-11-27_backend-stop.md) |
| 20 | 서버가 내는 GLB 가 표준에 맞는다 | 리깅 + 털 맵 GLB 2,100,924 B, validator 오류 0 | [실험 결과] | [generation/experiments/2026-11-27_glb-validator.md:25·42](../generation/experiments/2026-11-27_glb-validator.md) |
| 20 | 목표 대비 숫자 | `e2eMs` 21,121 ms · `inferMs` 3,761 ms · `loadMs` 71 ms · `avgFps` 30.0 | 위 13·9~11 행과 같음 | 위 행들의 출처 |

## 4. 발표에서 피할 과장

왼쪽처럼 말하지 않고 오른쪽처럼 말한다. 질문을 받았을 때의 답도 오른쪽이다. 1~6번은 처음 요청에 있던 예시를 출처로 확인한 것이고, 7번부터는 기록을 읽다 찾은 것이다.

| # | 이렇게 말하지 않는다 | 이렇게 말한다 | 근거 |
|---|---|---|---|
| 1 | "사진 여러 장으로 3D 를 만든다" | 사진은 1~10장 올리지만 AnimalLift 는 **첫 사진 1장**만 쓴다. 검사도 첫 장만 한다 | [generation/README.md:26](../generation/README.md), [generation/inference_service/app.py:1036](../generation/inference_service/app.py), [docs/api/ERROR_CODES.md:35](../docs/api/ERROR_CODES.md) |
| 2 | "539건으로 다양한 사진을 검증했다" | 539건은 CC0 사진 1장(`dog.jpg`)의 **반복**이라 출력이 같다. 사진에 따른 시간·메모리 차이는 재지 않았다 | [docs/perf/load/2026-11-18_vm-2nd.md:13·297](../docs/perf/load/2026-11-18_vm-2nd.md) |
| 3 | "큐 상한으로 운영 서버의 과부하를 막고 있다" | 큐 상한 N 19 는 구현하고 5차 시험에서 쟀다. **운영 서버는 꺼 두었다**(`admission.max-pending=0`). 5차는 `Retry-After` 167 s 로 시험했고 결정값은 165 s 다 | [docs/perf/load/2026-11-20_queue-cap.md:158](../docs/perf/load/2026-11-20_queue-cap.md), [deploy/README.md:164](../deploy/README.md), [docs/perf/load/2026-11-21_vm-5th.md:35·44](../docs/perf/load/2026-11-21_vm-5th.md) |
| 4 | "한국 사용자 기준 응답 시간이다" | 부하 발생기는 **미국 서부**(Runpod US-CA-2)였다. 서울 VM 까지 왕복 약 153 ms 가 클라이언트 지연에 들어 있다. 전환 끊김도 같은 곳에서 쟀다 | [docs/perf/load/2026-11-18_vm-1st.md:9·40](../docs/perf/load/2026-11-18_vm-1st.md), [docs/ops/2026-11-26_failover-drills.md:33](../docs/ops/2026-11-26_failover-drills.md) |
| 5 | "바로 상용 서비스로 낼 수 있다" | 체크포인트 `latest.pt` 의 라이선스 태그는 **CC BY-NC 2.0**(비상업)이다. 라이선스 결정(S9, 2026-11-30 에는 열려 있었음)은 2026-12-02 에 했다: 팀 코드는 평가·열람용 공개(All rights reserved)이고, 리포의 SMAL 파생 AnimalLift 시험 출력은 연구·비상업 조건이다 | [generation/inference_service/ANIMALLIFT_SETUP.md:134](../generation/inference_service/ANIMALLIFT_SETUP.md), [docs/CHECKLIST.md:54](../docs/CHECKLIST.md), [LICENSE](../LICENSE), [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md) 3절 |
| 6 | "앱은 10월부터 실기기에서 검증됐다" | unity/README 의 '[검증됨] 실제 Android 기기' 줄은 **기기·날짜·영상 증빙이 리포에 없다**. 리포에 증빙이 있는 첫 실기기 측정은 2026-11-29 세션이다 | [unity/README.md:81](../unity/README.md), [docs/ops/data/2026-11-29_device-session/README.md:1·3](../docs/ops/data/2026-11-29_device-session/README.md) |
| 7 | "폰에서 30 FPS 로 여유 있게 돈다" | `avgFps` 8회 모두 30.0 은 프레임 상한으로 본다 [가설]. 여유는 모른다 | [docs/ops/data/2026-11-29_device-session/README.md:42·56](../docs/ops/data/2026-11-29_device-session/README.md) |
| 8 | "앱에서 21초 만에 3D 가 생성된다" | `e2eMs` 21,121 ms 는 업로드부터 **첫 AR 배치**까지다. 평면 찾기·탭 대기 7,570 ms 가 들어 있고, 서버를 기다린 것은 `waitMs` 12,561 ms 다 | [docs/ops/data/2026-11-29_device-session/README.md:38·41·50](../docs/ops/data/2026-11-29_device-session/README.md) |
| 9 | "3D 생성은 3.8초면 된다" | `inferMs` 3,761 ms 는 GPU 추론만이다. 한 건 처리(`processingMs`) 중앙값은 8.09 s 다(4차, 전송 등 포함) | [generation/experiments/2026-11-17_exp-01_baseline-runpod.md:72](../generation/experiments/2026-11-17_exp-01_baseline-runpod.md), [docs/perf/load/2026-11-20_vm-4th.md:38](../docs/perf/load/2026-11-20_vm-4th.md) |
| 10 | "사진과 닮았다는 것을 평가로 확인했다" | 품질 6항목 **사람 채점은 0건** [계획]. exp-04 의 Claude 블라인드 채점은 참고이고 사람 평가가 아니다 | [docs/METRICS.md:10](../docs/METRICS.md), [generation/experiments/2026-11-26_exp-04_ab-input-texture.md:10](../generation/experiments/2026-11-26_exp-04_ab-input-texture.md) |
| 11 | "GPU 만 늘리면 쏘카 규모를 처리한다" | A40 1대가 409건/h 다. T3 에 13대는 선형으로 나눈 [계산]이고, 2대 이상은 재지 않았다 | [docs/perf/load/2026-11-21_vm-5th.md:34](../docs/perf/load/2026-11-21_vm-5th.md), [docs/perf/load/2026-11-20_vm-4th.md:395](../docs/perf/load/2026-11-20_vm-4th.md) |
| 12 | "서버가 스파이크(약 920 RPS)를 버틴다" | mock 워커로 API 계층만 쟀다. 900 요청/s 에서 지연 기준은 지켰지만 drop 509건(0.19 %), CPU 85.8 % 였고, 규칙상 마지막 통과는 300 요청/s 다. 약 920 RPS 는 T3 스파이크에 GPU 포화가 겹친 가정값이다 [가정·파생] | [docs/perf/load/2026-11-18_vm-1st.md:9·14·177](../docs/perf/load/2026-11-18_vm-1st.md), [docs/perf/load/TRAFFIC_MODEL.md:22](../docs/perf/load/TRAFFIC_MODEL.md) |
| 13 | "서버가 죽어도 65초면 넘어간다" | 잰 것은 원본이 살아 있을 때의 **계획 전환**이다. GPU 없이 healthz 만, 방향마다 1회다. 원본이 죽은 비계획 전환은 Phase 2 [계획]이고, 그때 운영 RPO 는 약 5~8분이다 | [docs/ops/2026-11-26_failover-drills.md:21·22·33](../docs/ops/2026-11-26_failover-drills.md), [docs/ops/REDUNDANCY.md:6·68](../docs/ops/REDUNDANCY.md) |
| 14 | "장애 18가지를 모두 막았다" | 18가지를 **재현**했다. 블록 1 추론은 훈련 스텁이었다. VM 이 통째로 죽을 때의 외부 가동 감시(R3)는 0개다 | [docs/ops/2026-11-20_failure-drills.md:1·52·145](../docs/ops/2026-11-20_failure-drills.md) |
| 15 | "앱의 털은 1겹당 1.33 ms 다" | 연구용 프로젝트(브랜치 `Unity` 4e6f190) 코드로, 플래그십 1대에서 쟀다. main 코드로는 다시 재지 않았다 | [unity/experiments/2026-11-03_fur-benchmark.md:8·16·121](../unity/experiments/2026-11-03_fur-benchmark.md) |
| 16 | "AnimalLift 는 5.31 s, 서비스에서는 3.76 s 로 빨라졌다" | 5.31 s 는 RTX 4060 Ti 에서 로딩을 뺀 1장당 시간이고, 3,761 ms 는 A40 의 `inferMs` 다. 정의와 GPU 가 달라 잇지 않는다 | [generation/experiments/2026-11-04_model-comparison.md:7·24·32](../generation/experiments/2026-11-04_model-comparison.md), [generation/experiments/2026-11-17_exp-01_baseline-runpod.md:72](../generation/experiments/2026-11-17_exp-01_baseline-runpod.md) |
| 17 | "어디를 탭해도 강아지가 알아서 걸어간다" | 2026-12-01 기기에서 '이동'을 켜고 바닥을 탭해 걸어가는 것을 확인했다 [검증됨]. 강아지·버튼 위 탭, 거절 안내(높이·거리), 벽·탁자 같은 세부 경우는 [계획] 이다. 바닥 인식이 수평 전용이라 벽을 탭하면 벽 너머 쪽으로 걸어간다(한계) | [unity/README.md:74·238-245](../unity/README.md), [unity/CHANGELOG.md:22](../unity/CHANGELOG.md) |
| 18 | "모든 결과에 뼈대·애니메이션이 붙는다" | 리깅은 `BESIDE_RIG_TEMPLATE` 이 있을 때만 붙는다. 템플릿은 리포 밖이다 | [generation/inference_service/ANIMALLIFT_SETUP.md:63](../generation/inference_service/ANIMALLIFT_SETUP.md), [generation/README.md:35](../generation/README.md) |
| 19 | "사진 검사가 정확하다" | 개 사진 6장에서 사람 기대와 같았다. 잘못 거절·잘못 통과 비율은 말할 수 없다 | [docs/preprocess/2026-11-05_photo-check.md:5·42](../docs/preprocess/2026-11-05_photo-check.md) |
| 20 | "실제 반려동물 사진으로 쟀다" | 기기 세션·일관성 조사 사진은 **AI 생성**이다. 부하 시험은 CC0 공개 사진 1장이다 | [docs/ops/data/2026-11-29_device-session/README.md:16](../docs/ops/data/2026-11-29_device-session/README.md), [generation/experiments/2026-11-05_animallift-consistency.md:7](../generation/experiments/2026-11-05_animallift-consistency.md), [docs/perf/load/2026-11-18_vm-2nd.md:13](../docs/perf/load/2026-11-18_vm-2nd.md) |
| 21 | "부하 결과가 반복해서 같았다" | 각 시험은 **1회**다(3회 반복은 하지 않았다) | [docs/perf/load/2026-11-18_vm-1st.md:305](../docs/perf/load/2026-11-18_vm-1st.md) |

## 5. 문서끼리 어긋난 곳

이 문서를 만들며 찾았다. 2026-11-30 같은 PR 에서 고쳤다. 다만 v9 숫자 줄은 사람이 출처를 확인해야 해서 남겼다.

| 곳 | 어긋남 | 맞는 값 | 처리 |
|---|---|---|---|
| [최종보고서.md](최종보고서.md) 5절 한계 표 | '앱·기기 측정 0건' | 2026-11-29 기기 세션 8회([docs/ops/data/2026-11-29_device-session/README.md:1·31](../docs/ops/data/2026-11-29_device-session/README.md)) | 고침. 같은 이유로 3절 Unity 행의 '`metrics.csv` 가 리포에 없다' 와 6.4절 아래 M9 행도 고쳤다. 머리말(2026-12-02 부터 맨 끝 '변경 이력')에 '2026-11-30 고침' 줄을 넣었다 |
| [최종보고서.md](최종보고서.md) 5절 한계 표 '사진은 첫 1장만' | `app.py:776` `image_paths[0]` | 지금은 [generation/inference_service/app.py:1036](../generation/inference_service/app.py) | 고침 |
| [2026-11-27_slides-outline.md:131](2026-11-27_slides-outline.md) | v9 6장 메모의 '털색 0.96, 모양 0.65' | 기록은 털색 AUC 0.98, 모양 0.64다([generation/experiments/2026-11-05_animallift-consistency.md:14](../generation/experiments/2026-11-05_animallift-consistency.md)). 0.96 은 털색 '식별 96%' 일 수 있다([:37](../generation/experiments/2026-11-05_animallift-consistency.md)) [가설] | 고침: 기록 값을 쓰라고 적었다 |
| [2026-11-27_slides-outline.md:116·117·140](2026-11-27_slides-outline.md) | v9 숫자 '배경 제거 0.49 → 0.44', '상황 차이 0.33~0.62', '털 약 92,000 삼각형(12배)' | 리포에서 출처를 찾지 못했다. 출처를 찾기 전에는 화면에 쓰지 않는다 | 남김. 초안에 이미 '출처 확인 [사람]' 으로 적혀 있다 |
| [2026-11-27_measurements.md](2026-11-27_measurements.md) 출처 줄 번호 | METRICS 상태 줄을 `METRICS.md:9` 로 인용한 6곳. 2026-11-29 에 [실험 결과] 줄이 하나 늘어 [계획] 줄이 10 으로 밀렸다 | `METRICS.md:10` | 고침. 표의 '값' 칸 숫자를 인용한 줄과 다시 대조했고, 남은 불일치는 '상한 19'·날짜 같은 이름뿐이다 |
