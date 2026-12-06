# 기기 측정 세션 (2026-11-29)

CHECKLIST 0절 M9(앱 `metrics.csv` 10회)와 M8(실기기 전체 흐름)을 위한 첫 실기기 세션 기록이다. 절차는 [RUNBOOK '기기 측정 세션'](../../RUNBOOK.md)이고(이번에는 녹화를 1~2회차에만 켰다), 팀원 1명이 `scripts/device_session.ps1` 로 했다. 측정 10회 중 **8회만 모였고**, 녹화 파일과 M7 관찰은 받지 못했다(아래 '빠진 것').

## 조건

| 항목 | 값 |
|---|---|
| 시각 | 2026-11-29 17:22\~17:44 KST(08:22\~08:44 UTC). 세션 폴더 이름 `20261129-172233` |
| 기기 | Samsung SM-S947N(`metrics.csv` 의 `device`). Android 버전은 팀원 메모에 "17" 로 적혀 있다(확인하지 않음). 기기 1종 |
| 앱 | Unity 6 에디터에서 만든 빌드, PR #44 반영(팀원 메모). `scripts/build_demo_apk.ps1` 로 만든 시연 APK 가 아니다. 빌드 커밋 해시는 기록에 없다 |
| 폰 망 | 기록 없음(팀원 메모 빈칸) |
| 서버 | 운영 `https://beside-team.duckdns.org`, `prod,real`. VM 리포 HEAD `e222ec1`(2026-11-29 `git log -1` 확인) |
| GPU | Runpod A40 Pod `7isolved60wfds`(`beside-gpu-device`), Secure, EU-SE-1, $0.59/h. 08:00:19Z 생성 → 08:01:24Z VM 이 `LOADING -> UP` → 08:5x Z stop. Pod `/healthz` `codeCommit` `d11c32c`, `modelVersion` `animallift-baseline@5d364cf:latest`(작업 결과는 `+rig`). env `BESIDE_HAIR_META=/workspace/AnimalLift/assets/hair_map_meta_uvanchor.npz` |
| 결과 GLB | 리깅(스킨 1·클립 5) + 털 맵. 세션 전 확인 작업 `961ceb76`(사진 `dog.jpg`)의 GLB 1,781,656 B, `extras.beside.furLength` 0.017829 |
| 사진 | AI 생성 사진 13장(Figma `generate_image`, 모델 gpt-image-2.5-flare, 견종마다 1장, PNG 1024² 또는 960×1280). 실제 반려동물 사진이 아니다. 회차와 사진 파일의 짝은 기록에 없다(순서대로 썼다면 01·02 가 녹화 회차, 03~10 이 측정 회차) |
| 녹화 | 1~2회차 동안 `record -Count 2`(180 s × 2). 화면 녹화가 FPS 를 낮출 수 있다고 보고 [가설], 그 두 줄은 측정에서 뺐다 |

## 파일

| 파일 | 내용 |
|---|---|
| `metrics.csv` | 세션 끝에 폰에서 받은 누적 파일 13줄 |
| `metrics.before.csv` | 세션 시작 때 받은 기준 파일 3줄(이전 세션, 이번 요약에서 뺌) |
| `metrics.not-counted.csv` | 녹화 회차 2줄(`cc6074c0`, `2e28ec87`) |
| `summary-measured8.md` | 기준 3줄과 녹화 2줄을 뺀 8줄 요약(`scripts/metrics_summary.py`) |
| `summary-all10.md` | 기준 3줄만 뺀 10줄 요약(녹화 회차 포함, 참고) |

logcat(8,344줄, 약 0.9 MB)은 리포에 넣지 않았다. 작업자 PC 의 `scripts/out/device/20261129-172233/`(gitignore)에 있다. 그 안의 `[BesideMetric]` 70줄, `first_ar_display` 10줄, Unity 오류(`E Unity`)·`Exception` 줄 0.

## 결과 — 측정 8회 [실험 결과]

`summary-measured8.md` 의 값이다. n = 8 이라 p95 는 내지 않는다.

| 지표(METRICS §3) | 중앙값 | 최소 | 최대 |
|---|---|---|---|
| `uploadMs` | 537.5 ms | 475 | 592 |
| `waitMs` | 12,561 ms | 12,491 | 14,658 |
| `downloadMs` | 130 ms | 129 | 164 |
| `loadMs` | 71 ms | 57 | 86 |
| `e2eMs` | 21,121 ms | 18,633 | 23,660 |
| `avgFps` | 30.0 | 30.0 | 30.0 |
| `minFps` | 20.0 | 19.8 | 29.2 |
| `memMB` | 216 | 210 | 219 |

녹화 회차 2줄은 `e2eMs` 28,614·22,416, `minFps` 20.0·20.0 이다(첫 회차는 녹화를 켜고 홈부터 시작해 사람 조작이 더 들어갔다).

## 계산 [계산]

- `e2eMs` 는 첫 AR 배치 때 끝나므로 평면 찾기·탭 대기가 들어간다([METRICS.md](../../../METRICS.md) §3). 회차마다 `e2eMs` − (`uploadMs` + `waitMs` + `downloadMs` + `loadMs`) 를 내면 중앙값 7,570 ms(5,191~10,408)다. 네 구간의 합은 중앙값 13,334 ms 다.
- `waitMs` 가 `e2eMs` 에서 차지하는 몫은 중앙값 60.3 % 다. 앱 쪽 세 구간(`uploadMs` + `downloadMs` + `loadMs`)은 모두 1 s 보다 작다.
- `minFps` 20.0 은 배치 뒤 30초 중 가장 긴 프레임이 약 50 ms 였다는 뜻이다(`MetricsRecorder` 는 프레임마다 1/dt 의 최솟값을 쓴다).

## FPS 30.0 의 뜻 [가설]

8회 모두 `avgFps` 30.0 이다. 앱 코드(`unity/Assets/Beside`)에서 `Application.targetFrameRate` 를 정하는 곳은 FurLab 벤치마크와 FPS 표시뿐이다(2026-11-29 grep). 측정 보고 3.1 은 FurLab 이 "30 FPS 고정을 풀고" 쟀다고 적는다([measurements 3.1](../../../../report/2026-11-27_measurements.md)). 그래서 30.0 은 기기 성능이 아니라 Android 기본 프레임 상한으로 본다. 목표 `avgFps` ≥ 30 [제안값]은 상한에서 통과했지만, 여유가 얼마인지는 이 측정으로 알 수 없다.

## 서버 쪽 (METRICS 밖, 참고)

운영 VM backend 로그(2026-11-29 08:2x~08:4x UTC)에서 뽑은 값이다. 정의를 이 기록에서 다시 확인하지 않았으므로 METRICS 이름으로 옮기지 않는다.

| 값 | 측정 8회 중앙값 | 범위 |
|---|---|---|
| 사진 잘라 내기 `cutout ... in N ms` | 1,900 ms | 1,883~1,942 |
| `stage=COMPLETED durationMs` | 11,633.5 ms | 10,774~13,372 |
| 사진 검사의 개 점수(`dog`) | — | 0.63~0.94 |

## 빠진 것 [계획]

- 측정 2회(10회 중 8회). 세션 파일을 받은 뒤 08:51:04Z 에 작업 `5629f854` 가 하나 더 COMPLETED 됐다. 그 줄은 이 `metrics.csv` 에 없다.
- 녹화 파일(M8). 받은 압축 파일에 mp4 가 없다.
- M7 관찰(털·동작·사진과 닮음)과 스크린샷. 팀원 메모가 빈칸이다. 그래서 `BESIDE_EMBED_HAIR` 결정도 아직이다.
- `/admin` 업로드(`upload-metrics`). 팀원에게 계정이 없어 하지 않았다.
- 기기 2종 이상(C9), 폰 망 기록.
