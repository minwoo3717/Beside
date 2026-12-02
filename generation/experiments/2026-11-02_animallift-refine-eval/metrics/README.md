# metrics — 결과 숫자 모음

[results.csv](results.csv)는 [records/](../records/)의 실험 기록에 적힌 비교 결과 33줄이다. 숫자는 기록에서 그대로 옮겼고 새로 계산한 것은 없다(1·2번 줄의 차이만 기록에 있는 두 평균을 뺀 값).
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
| `preregistered` | 판정 규칙을 결과를 보기 전에 정했는지. "아니오 (사후 …)" 줄은 참고만 |
| `ruler_check` | 그 지표가 재려는 것을 재는지 따로 점검한 결과 (구별·체형 민감도) |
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

## 원본 결과 파일 (리포 밖)

사진별·개별 CSV, JSON, 렌더, 메시는 용량과 데이터셋 라이선스(재배포 조건) 때문에 이 리포에 넣지 않았다. 팀 Drive `캡스톤1/캡스톤1/eval_data/`에 있다 ([폴더](https://drive.google.com/drive/folders/1QR5xIELkwsIPMvXrxenDj45dH7mX2_4f), Drive 권한이 있어야 열림).

| 실험 | Drive 폴더 (`eval_data/` 아래) | 주요 파일 |
|---|---|---|
| Oxford c1 · c2 · c3 · c4 · c5 · c6 · c6b | `oxford_final/metrics/` | `summary_c1_animallift.json`, `compare_c3_dif_v2_tail_vs_c1.json`, `compare_refine_2x2.json`, `compare_refine_c5.json`, `compare_stage3_c6.txt/.json`, `compare_c6b.txt/.json`, `per_photo_*.csv` |
| 디퓨전 설정 고르기 | `dif_pilot/<설정>/` | 설정별 점수 · `sheet.jpg` |
| CoP3D c1~c4 · c6b | `cop3d_mv_eval/metrics/` | `compare_conditions.json`, `per_dog_c*.csv`, `per_photo_c*.csv`, `summary_c*.json` |
| CoP3D 실루엣 IoU · 털 없는 메시 CLIP 점검 | `cop3d_mv_eval/silcheck/`, `cop3d_mv_eval/meshclip_check/` | `report.txt`, `summary.json` |
| CoP3D 점군 확인 · 맞추기 | `cop3d_mv/pointclouds/`, `cop3d_mv/pcfit/` | `report.txt`, `summary.json`, `per_seq.csv` |
| CoP3D 바꿔 끼우기 | `cop3d_mv_hybrid/metrics/` | `report_hybrid.txt`, `compare_hybrid.json`, `per_dog_*.csv` |
| 합성 쌍둥이 | `twins/metrics/` | `report.txt`, `summary.json`, `per_input.csv`, `overlay.jpg` |
| Animal3D | `animal3d/metrics/` | `gate_report.txt`, `gate.json`, `gate_per_photo.csv` |
| 3DDogs 1 · 2부 | `dogs3d/metrics/` | `gate_report.txt`, `gate.json`, `refine_report.txt`, `refine_summary.json`, `refine_per_dog.csv` |
| BITE 방향 일관성 (+보정) | `bite/views/metrics/` | `report_all.txt`, `summary_all.json`, `report_refine.txt`, `summary_refine.json` |
