# metrics — 결과 숫자 모음

[results.csv](results.csv)는 [records/](../records/)의 실험 기록에 적힌 비교 결과 37줄이다. 숫자는 기록에서 그대로 옮겼고 새로 계산한 것은 없다(1·2번 줄의 차이만 기록에 있는 두 평균을 뺀 값).
그림 두 장([../figures/](../figures/))은 이 파일만 읽어서 그린다. 실험 폴더(`2026-11-02_animallift-refine-eval/`)에서 `python figures/make_figs.py .` (matplotlib + Noto Sans CJK 글꼴).

## 열

| 열 | 뜻 |
|---|---|
| `id` · `date` | 줄 번호 · 결과가 나온 날 |
| `evaluation` · `dataset` · `n` | 평가 이름 · 데이터 · 짝지은 단위의 수(사진 또는 개) |
| `metric` · `better` | 지표 · 좋은 쪽(`higher` 높을수록, `lower` 낮을수록) |
| `comparison` | 비교한 두 조건 (아래 조건 표) |
| `diff` · `ci_low` · `ci_high` | 짝지은 차이의 평균 · 95% 신뢰구간. 모두 짝지은 부트스트랩 1만 번, 시드 0 |
| `n_better` | 나아진 단위 수 / 전체 (자 점검 줄은 기록의 기준대로 센 수) |
| `verdict` | 미리 정한 판정 규칙의 결과: CI가 0을 안 지나면 좋아짐/나빠짐, 지나면 차이 없음 |
| `preregistered` | 판정 규칙을 결과를 보기 전에 정했는지. "아니오 (…)" 줄(개발용 · 사후 … · 관문 실패 뒤 규칙 밖 참고 실행)은 참고만 |
| `ruler_check` | 그 지표가 재려는 것을 재는지 따로 점검한 결과 (구별·체형 민감도) |
| `note` | 같은 기록에 있는 참고 값 · 메모 (조건별 평균, 점검 결과 등) |
| `record` | 근거 기록 파일 (`records/` 안) |

## 조건 (모든 실험 공통 이름)

| 조건 | 만드는 법 |
|---|---|
| **c1** | 사진 → AnimalLift (기준선) |
| **c2** | c1 메시를 그 사진의 윤곽·관절점·깊이에 다시 맞춤 (역렌더링 보정, pipeline `final_photo` 설정, 모양만 바꾸고 텍스처·털은 그대로) |
| **c3** | 사진 → 디퓨전(Qwen-Image-Edit-2511, 설정 `v2_tail`)으로 '꼬리가 보이는 서 있는 3/4 모습' 그림 → AnimalLift |
| **c4** | c3 메시를 **원래 사진**에 맞춰 보정 (c2와 같은 설정) |
| **c5** | c3 메시를 **디퓨전 그림**에 맞춰 보정 |
| **c6 · c6b** | c3 메시를 TripoSG가 디퓨전 그림으로 만든 3D에 맞춤 (뼈 비율 → 매끄러운 나머지 이동). c6b = 맞춤이 관문에 걸린 개를 '뼈 비율만 맞춘 메시'로 대체 |
| **m3t1 · m1t3** | 모양과 겉모습(텍스처·털)을 바꿔 끼움: m3t1 = 모양 c3 + 겉모습 c1, m1t3 = 모양 c1 + 겉모습 c3 |
| **템플릿** | 입력을 안 본 평균 체형 (자 점검의 기준선) |

## 원본 결과 파일

실험별 결과 파일(CSV · JSON · txt)은 2026-12-02에(12-02 ~ 12-03에 돌린 `twins_refine/` · `dogs3d_c3/`는 2026-12-03에) 팀 Drive `캡스톤1/캡스톤1/eval_data/`에서 그대로 복사해 [`../per-experiment/`](../per-experiment/README.md)의 실험 폴더마다 `metrics/`에 넣었다. 렌더 zip · 메시 · 점군 · 임베딩(`npz` · `npy`) · 실행 로그, 그리고 3DDogs 개별 정답 값(`dogs3d/metrics/gate_per_dog.csv`)은 용량과 데이터셋 라이선스(재배포 조건) 때문에 Drive에만 있다 ([폴더](https://drive.google.com/drive/folders/1QR5xIELkwsIPMvXrxenDj45dH7mX2_4f), Drive 권한이 있어야 열림).

| 실험 | 리포 | Drive 폴더 (`eval_data/` 아래) |
|---|---|---|
| 디퓨전 설정 고르기 | [02](../per-experiment/02_diffusion-setting-pilot/README.md) | `dif_pilot/<설정>/` |
| Oxford c1 ~ c6b | [03](../per-experiment/03_oxford-photo-score/README.md) | `oxford_final/`, `oxford_final/metrics/` |
| CoP3D c1 ~ c4 · c6b | [04](../per-experiment/04_cop3d-unseen-view/README.md) | `cop3d_mv_eval/metrics/`, `cop3d_mv_eval/tsg/metrics_cop3d/`, `cop3d_mv/report.json` |
| CoP3D 실루엣 IoU | [05](../per-experiment/05_cop3d-silhouette-check/README.md) | `cop3d_mv_eval/silcheck/` |
| 털 없는 메시 CLIP 점검 | [06](../per-experiment/06_mesh-clip-check/README.md) | `cop3d_mv_eval/meshclip_check/` |
| CoP3D 점군 확인 · 맞추기 | [07](../per-experiment/07_cop3d-pointcloud-fit/README.md) | `cop3d_mv/pointclouds/`, `cop3d_mv/pcfit/` |
| 합성 쌍둥이 (+보정) | [08](../per-experiment/08_synthetic-twins/README.md) | `twins/metrics/`, `twins/sources.json`, `twins_refine/metrics/`, `twins_refine/refine_work/` |
| Animal3D | [09](../per-experiment/09_animal3d/README.md) | `animal3d/metrics/`, `animal3d/sources.json` |
| 3DDogs 1 · 2 · 3부 | [10](../per-experiment/10_3ddogs/README.md) | `dogs3d/metrics/`, `data_probe/dogs3d/`, `dogs3d_c3/metrics/` |
| BITE 방향 일관성 (+보정) | [11](../per-experiment/11_bite-view-consistency/README.md) | `bite/views/metrics/` |
| CoP3D 바꿔 끼우기 | [12](../per-experiment/12_cop3d-hybrid-swap/README.md) | `cop3d_mv_hybrid/metrics/` |
