# exp-04 — 입력 3안(exp-03)과 텍스처 패딩(exp-04)의 A/B 비교, 베이스라인 품질(exp-02)을 한 세션으로

| 항목 | 값 |
|---|---|
| 날짜 | 2026-11-26 계획 작성. ~~Pod 생성 2026-11-27, 사람 채점 2026-11-28~~ → 2026-11-28 입력 사진 변경·전처리, ~~Pod 생성·사람 채점 2026-11-29~30 **[계획]**~~ → Pod 생성·자동 지표는 2026-11-28 KST 에 했다(환경 칸, 4.1 2·3번). 사람 채점은 **[계획]** |
| 담당 | 3D(실행·지표), 팀 전원(채점, 평가자 2~3명) |
| 코드 커밋 | 도구 `2ebda9e`(브랜치 `w6/eval3d`). 실행: Beside `e222ec1`(볼륨 리포, main), 모델 `animallift-baseline@5d364cf:latest`([env.json](2026-11-26_exp-04/env.json)) |
| 환경 | Runpod A40 Pod `rnrtuehl1youv0`(SECURE, EU-SE-1, 볼륨 `z4kgw4v5zi`, 시작 명령 없이 만들어 추론 서비스는 띄우지 않음, 2026-11-27 16:34~16:45 UTC, 끝난 뒤 지움). 드라이버 595.112.07, 46,068 MiB, torch 2.4.0+cu124, CUDA 12.4, Python 3.10.20, `ctrlSize` 256, `nfe` 50, `cfgScale` 3.0, 시드 42, 배치 1, `OMP/MKL/OPENBLAS_NUM_THREADS=8`(운영 Pod 와 같게). 모델 로딩 54.7 s, 생성·변환 72행 263 s |
| 입력 데이터 | 사진 12장, 개 6마리. CC0 3장(`backend/src/test/resources/photos/`: `dog.jpg` 블랙앤탄 하운드, `dog-single-black.jpg` 카렐리안 베어 독, `dog-single-edge.jpg` 크림색 개, 각 1장)과 ~~팀 반려견 3마리 × 3장(`<개>_<n>.jpg`, 리포에 넣지 않음)~~ → **2026-11-28 변경(실행 전)**: 팀 반려견 사진이 없어 Wikimedia Commons 공개 사진 3마리 × 3장으로 바꿨다(사용자 결정). `skinna_n`(아이슬란드 쉽독, CC0), `taro_n`(시바, CC BY 2.0), `madsen_n`(흑백·탄 삼색 테리어, CC0·CC BY-SA 4.0). 출처·작가·라이선스·sha256 은 [2026-11-26_exp-04/photos.csv](2026-11-26_exp-04/photos.csv) 에 있고, 사진 파일은 리포에 넣지 않는다(`C:\beside\eval-photos`). 개마다 같은 촬영자의 사진이라 팀 사진과 촬영 조건이 다르다(4.4) |
| 상태 | 생성·자동 지표 **[실험 결과]**(2026-11-28 KST, 4.3). Claude 블라인드 채점 **[실험 결과: 참고, 사람 평가 아님]**(4.3.1, 사용자 요청). 사람 채점 **[계획]** — 보드는 만들었다(4.1 4번). 도구는 [구현됨] — [tools/README.md](../tools/README.md) 'A/B 평가 도구' |

이 기록은 세 실험을 한 번의 생성·채점으로 묶는다. Pod 시간이 짧아(11/27 약 1~1.5 h 추가) 모델을 한 번 올려 모든 안을 만든다.

- **exp-02** 베이스라인 품질: 운영 설정(`remove`, pad 끔)의 6항목 점수와 시간·크기. PLAN 3단계의 "우리 사진 3마리 이상" 이다.
- **exp-03** 입력 3안: [2026-11-05 틀](2026-11-05_exp-03_input-preprocess.md) 을 이 세션에서 실행한다. 그 틀의 "서버를 세 번 띄워 e2e 로 올리기" 대신 `eval_arms.py` 를 쓴다. 입력은 서버와 같은 설정으로 `preprocessBatch` 가 만든다.
- **exp-04** 텍스처 패딩: `convert_asset.convert(padded_texture=True)` 를 `remove` 안에 켠다.

## 1. 실패 사례 (무엇이 안 되는가)

- 3D 품질 점수가 0건이고 개선 실험도 0건이다([METRICS](../../docs/METRICS.md) [계획] 줄, [PLAN](../../docs/PLAN.md) 3단계). 2026-11-25 멘토는 "3D 모델만 개선하고 숫자로 비교" 하라고 했다.
- 지금 아는 현상(관찰이며 수치가 아니다):
  - 입력 늘림: runner 는 사진을 `Resize((ctrl, ctrl))` 로 정사각형으로 늘린다([animallift_runner.py](../inference_service/animallift_runner.py)). 원본을 그대로 넣으면 가로 사진의 개가 눌린다. `model_in_before.png` 에서 볼 수 있다.
  - 초록 테두리: AnimalLift `uv.png` 의 섬 사이 배경은 순수 초록이다. 2026-11-26 도구 확인 중 2026-11-17(exp-01 날) 변환 GLB 1개를 채점 화면(model-viewer)으로 열었을 때 꼬리 끝에 초록 테두리가 보였다(1건 관찰, 채점 아님).
- baseline 행의 수치와 점수는 이 세션에서 처음 잰다(4.3 표).

## 2. 원인 가설

1. **가설 A — 늘림 (exp-03)**: `Resize((ctrl, ctrl))` 가 가로세로 비를 지키지 않아 체형 비율과 귀 위치가 틀어진다.
   - 근거: `animallift_runner.py` 의 `transforms.Resize((self.rt.ctrl_size, self.rt.ctrl_size))`. `PreprocessBatch.stretch` 가 같은 늘림을 `model_in_before.png` 로 재현한다.
   - 확인: `off` 의 `bodyProportion`·`ears` 가 `keep`·`remove` 보다 낮은지 본다.
2. **가설 B — 배경 번짐 (exp-03)**: 사진 배경 색이 털 텍스처로 번진다.
   - 근거: 2026-11-05 [일관성 조사](2026-11-05_animallift-consistency.md) 에서 배경 제거가 가장 일관적이었다(차이는 작음, AI 생성 사진).
   - 확인: `furColorDeltaE` 와 `furColor` 가 `off` → `keep` → `remove` 순으로 좋아지는지 본다.
3. **가설 C — 초록 번짐 (exp-04)**: 순수 초록 배경이 바이리니어·밉맵 필터링으로 섬 가장자리에 섞인다.
   - 근거: [convert_asset.py](../tools/convert_asset.py) `pad_texture` 의 설명.
   - 확인: pad 를 켜면 `seamGreenRatio@mip2` 와 `textureArtifacts` 가 좋아지는지 본다. pad 는 섬 밖만 바꾸므로 색·모양 지표는 그대로여야 한다.

## 3. 개선 (무엇을 바꾸는가)

| 안 | 입력 파일(preprocessBatch) | 텍스처 | 역할 |
|---|---|---|---|
| `remove` (baseline) | `cutout.png` 크롭+배경 제거 | pad 끔 | 운영 설정. exp-02 베이스라인, exp-03·04 의 기준 |
| `off` | `model_in_before.png` 사진 전체를 늘림 | pad 끔 | exp-03 |
| `keep` | `crop_pad.png` 크롭+패딩, 배경 유지 | pad 끔 | exp-03 |
| `remove+pad` | `cutout.png` | pad 켬(`padded_texture=True`) | exp-04 |

- `off+pad`·`keep+pad` 도 만들어지지만 채점하지 않는다(자동 지표만).
- 바꾸지 않는 것(통제 변수): 같은 12장, 같은 Pod·체크포인트(`modelVersion`), 시드 42(runner 가 predict 마다 다시 시드), `nfe`·`cfg_scale` 기본값, 털 맵 넣음, `forward_axis +x`, 같은 `preprocessBatch` 출력(사진 검사 기준값 그대로).
- 운영과 다른 점: 리깅을 끈다(정적 GLB 로 비교). 운영 서버를 거치지 않고 runner 를 직접 부른다.

## 4. 비교 실험

### 4.1 절차 [계획]

1. (PC, 11/26~27) 사진 12장 → `preprocessBatch`. `report.csv` 에서 12장이 모두 PASS 인지 본다. 거절된 사진은 같은 개의 다른 사진으로 바꾸고 여기에 적는다.
   - **2026-11-28 했다**: 첫 실행에서 `skinna_1`(Mud is Calling Me)이 `NO_ANIMAL_DETECTED`(개 점수 0.4 이상 없음)로 거절돼, 미리 골라 둔 같은 개의 예비 사진 `skinna_4`(Skinna in the Grass)로 바꿨다. `skinna_4` 는 **뒷모습**이라 얼굴이 보이지 않는다(얼굴·귀 점수 해석 때 고려). 다시 돌린 결과 12장 모두 PASS·배경 제거 APPLIED([preprocess-report.csv](2026-11-26_exp-04/preprocess-report.csv), 설정·모델 해시 [preprocess-settings.txt](2026-11-26_exp-04/preprocess-settings.txt)). 크롭·배경 제거 결과는 눈으로 12장 모두 개 윤곽대로 잘린 것을 봤다(사진 파일과 함께 리포 밖).
2. (Pod, 11/27) `eval_arms.py` 로 생성한다. 명령은 [tools/README.md](../tools/README.md) 1절이다. `runs.csv`·`env.json` 을 `2026-11-26_exp-04/` 에 복사한다(GLB·메시는 커밋하지 않는다).
   - **2026-11-28 했다**: 입력은 PC 에서 scp(Pod 전용 임시 SSH 키, 34 MB)로 올렸다. `--list` 로 12장·6마리·3안을 확인한 뒤 실행했다. 72행 오류 0, 263 s. 결과(GLB 포함 797 MB)는 PC 의 리포 밖 폴더로 받고, [runs.csv](2026-11-26_exp-04/runs.csv)·[env.json](2026-11-26_exp-04/env.json) 만 여기에 둔다.
3. (PC) `eval_metrics.py` → `summary.md`·`metrics.csv` 를 같은 폴더에 두고 4.3 표를 채운다.
   - **2026-11-28 했다**: [metrics/](2026-11-26_exp-04/metrics/summary.md)(`metrics.csv`·`summary.csv`·`summary.md`).
4. (11/28) `eval_board.py build` → 평가자 2~3명이 따로 채점한다. 서로 상의하지 않고, `key.csv` 는 채점이 끝날 때까지 닫아 둔다. → `eval_board.py score`.
   - 2026-11-28 보드를 만들었다(48개 = 12장 × 4안, 리포 밖). 사람 채점은 **[계획]**. 같은 날 사용자 요청으로 Claude 가 먼저 블라인드 채점했다(4.3.1, 사람 점수 칸에는 넣지 않는다).
5. 렌더 캡처: 대표 사진 2장 × 4안을 나란히(`2026-11-26_exp-04/compare-*.png`, 가로 ≤ 1024 px).
   - **2026-11-29 했다**: `generation/tools/render_compare.py --photo madsen_1 --photo taro_2 --view front|side`(Edge 헤드리스, model-viewer 3.5.0, 1024×451). 웹 뷰어 렌더라 앱의 셸 털은 없다.

### 4.2 미리 정한 주 지표와 판정

실행 전에 정한다. 결과를 본 뒤 바꾸지 않는다.

| 실험 | 비교 | 주 지표(사람) | 주 지표(자동) |
|---|---|---|---|
| exp-04 | `remove+pad` 대 `remove` | `textureArtifacts` | `seamGreenRatio@mip2` |
| exp-03 | `off`·`keep` 대 `remove` | `bodyProportion`, `ears` | `furColorDeltaE` |
| exp-02 | `remove` 만 | 6항목 평균 | `inferMs`·`gpuPeakMB`·`convertMs`·`outputTriangles`·`glbBytes` 의 중앙값과 범위 |

- 짝 비교는 사진마다 (안 − 기준)이다. 나아짐/같음/나빠짐 개수와 양측 부호 검정 p 를 적는다.
- "같음" 범위: 자동 지표는 ΔE 1.0, 색상각 2°, seam 비율 0.005, sameDogId 0. 사람 점수는 평가자 평균이 정확히 같을 때만 같음이다.
- 주 지표에서 p < 0.05 이면 "차이 있음" 으로 적는다. 아니면 방향과 개수만 적는다(예: 12장 중 8장 나아짐).
- 보조 지표(서술만): `furHueErrorDeg`, `seamGreenRatio@mip1·mip3`, `shapeDeltaPct`, `sameDogId`, 주 지표가 아닌 사람 항목. 여러 개를 보므로 p 는 참고로만 쓴다.
- 평가자 일치: 평가자 쌍마다 ±1 일치율과 이차 가중 kappa 를 적는다. kappa 가 0.4 미만이면 사람 점수 결론에 "평가자 간 차이가 큼" 을 붙인다.

### 4.3 결과 표 — 자동 지표 [실험 결과, 2026-11-28 KST, 1회 실행], 사람 점수 [계획]

시간·크기는 사진 12장의 중앙값(최소~최대)이다. 사람 6항목 칸은 채점 전이라 비어 있다.

| 실험 | inferMs | gpuPeakMB | modelParams | outputVertices | outputTriangles | convertMs | faceShape | ears | bodyProportion | furColor | pattern | textureArtifacts | GLB bytes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline (`remove`) | 3,513 (3,226\~3,728) | 5,120 | 153,833,642 | 4,310 | 7,774 | 830 (666\~1,013) | | | | | | | 1,936,394 (1,829,596\~2,136,536) |
| `off` | 3,452 (3,167\~3,707) | 5,120 | 153,833,642 | 4,310 | 7,774 | 901 (664\~1,042) | | | | | | | 2,002,196 (1,863,136\~2,166,144) |
| `keep` | 3,449 (3,213\~3,848) | 5,120 | 153,833,642 | 4,310 | 7,774 | 816 (674\~1,116) | | | | | | | 1,956,838 (1,822,116\~2,138,116) |
| `remove+pad` | 3,513 (`remove` 와 같은 predict) | 5,120 | 153,833,642 | 4,310 | 7,774 | 1,119 (972\~1,278) | | | | | | | 1,895,030 (1,663,848\~1,990,552) |

자동 지표는 12장 평균이다(원자료 [metrics.csv](2026-11-26_exp-04/metrics/metrics.csv), 요약 [summary.md](2026-11-26_exp-04/metrics/summary.md)).

| 실험 | furColorDeltaE | furHueErrorDeg | seamGreenRatio@mip2 | shapeDeltaPct | sameDogId (chance) |
|---|---|---|---|---|---|
| baseline (`remove`) | 12.235 | 35.185 | 0.075 | 0 | 0.333 (0.167) |
| `off` | 13.747 | 32.324 | 0.078 | 1.225 | 0.333 (0.167) |
| `keep` | 13.970 | 32.454 | 0.076 | 0.692 | 0.444 (0.167) |
| `remove+pad` | 12.235 | 35.185 | 0.025 | 0 | 0.333 (0.167) |

짝 비교(사진마다 안 − `remove`, 미리 정한 "같음" 범위, 양측 부호 검정):

| 비교 | 주 지표(자동) | 평균 차 | 나아짐 / 같음 / 나빠짐 | p | 판정(4.2) |
|---|---|---|---|---|---|
| exp-04 `remove+pad` 대 `remove` | `seamGreenRatio@mip2` | −0.050 | 12 / 0 / 0 | 0.0005 | 차이 있음 |
| exp-03 `off` 대 `remove` | `furColorDeltaE` | +1.51 | 5 / 0 / 7 | 0.77 | 차이 없음(12장 중 7장 나빠짐) |
| exp-03 `keep` 대 `remove` | `furColorDeltaE` | +1.73 | 5 / 1 / 6 | 1.0 | 차이 없음(12장 중 6장 나빠짐) |

- exp-04 보조: `seamGreenRatio@mip1`·`@mip3` 도 12장 모두 나아졌다(p 0.0005). pad 안의 색·모양 지표(`furColorDeltaE`·`furHueErrorDeg`·`shapeDeltaPct`)는 12장 모두 "같음" 이다.
- `inferMs` 는 통제 확인용이다. 세 입력 안의 중앙값이 3,449~3,513 ms 로 비슷하다.
- `gpuPeakMB` 는 72행 모두 5,120 이다.
- `sameDogId`: 사진이 여러 장인 개 3마리의 9장만 묻는다. `remove` 는 9장 중 3장이 맞았다(우연 기대 0.167). `off`·`keep` 과의 차이는 p 1.0 이다.

### 4.3.1 Claude 블라인드 채점 [실험 결과: 참고, 사람 평가 아님]

2026-11-28 사용자 요청으로 Claude(Opus 5.5, 비전)가 평가자 1명 자리에서 채점했다. 미리 정한 주 지표의 **사람** 점수가 아니므로 4.3 의 사람 칸에는 넣지 않고, 4.2 의 판정도 이것으로 내리지 않는다.

**방법**
- 보드(`board/` 의 코드 A01..A48)만 읽었다. 코드와 안을 잇는 `key.csv` 는 점수 파일을 다 쓴 뒤 `eval_board.py score` 가 처음 열었다.
- GLB 마다 model-viewer 3.5.0 으로 다섯 방향을 Edge 헤드리스에서 렌더했다: 정면, 측면, 위, 머리 정면 확대, 머리 3/4 확대. 렌더 스크립트는 리포 밖에 있다.
- 사진 1장의 4개 코드를 한 화면에 나란히 놓고 METRICS §4 기준(1 = 전혀 다름, 3 = 종을 알아볼 수 있음, 5 = 그 개체로 알아볼 수 있음)으로 채점했다.
- `skinna_4` 는 뒷모습 사진이라 `faceShape` 를 비웠다.
- 점수는 [claude-rating/claude-vision.csv](2026-11-26_exp-04/claude-rating/claude-vision.csv)(코드별), 안별 집계는 [claude-rating/scores_summary.md](2026-11-26_exp-04/claude-rating/scores_summary.md)에 있다.

| 안 | faceShape | ears | bodyProportion | furColor | pattern | textureArtifacts | 6항목 평균 |
|---|---|---|---|---|---|---|---|
| baseline (`remove`) | 3.45 | 3.42 | 3.25 | 3.67 | 3.25 | 3.00 | 3.35 |
| `off` | 3.36 | 3.33 | 3.25 | 3.00 | 2.83 | 2.83 | 3.11 |
| `keep` | 3.45 | 3.33 | 3.25 | 3.25 | 3.00 | 3.08 | 3.26 |
| `remove+pad` | 3.45 | 3.42 | 3.25 | 3.67 | 3.25 | 3.92 | 3.50 |

| 비교 | 항목 | 평균 차 | 나아짐 / 같음 / 나빠짐 | p |
|---|---|---|---|---|
| `remove+pad` 대 `remove` | `textureArtifacts` | +0.92 | 11 / 1 / 0 | 0.001 |
| `off` 대 `remove` | `bodyProportion` · `ears` | 0.00 · −0.08 | 0/12/0 · 0/11/1 | 1.0 · 1.0 |
| `keep` 대 `remove` | `bodyProportion` · `ears` | 0.00 · −0.08 | 0/12/0 · 0/11/1 | 1.0 · 1.0 |
| `off` 대 `remove`(보조) | `furColor` | −0.67 | 1 / 3 / 8 | 0.039 |

**한계**
- 평가자가 1명이고 사람이 아니다. 평가자 일치도(kappa)는 낼 수 없다.
- 채점 전에 가설과 자동 지표 결과(pad 가 초록 테두리를 줄임)를 알고 있었다. 코드만 가려졌고 가설은 가려지지 않았다.
- 사진마다 4개를 나란히 봤다. 같은 predict 인 pad 짝은 모양이 같아 눈으로 짝을 알아볼 수 있었다. pad 짝의 `textureArtifacts` 외 5항목이 모두 같은 점수인 것도 그 때문이다.
- 렌더는 서 있는 기본 자세다. `bodyProportion` 은 안 사이에서 거의 구별하지 못했다(모든 안 3.25). 그래서 가설 A(늘림이 체형을 바꾼다)를 판정하는 데는 쓸 수 없다.

렌더 비교: [compare-front.png](2026-11-26_exp-04/compare-front.png), [compare-side.png](2026-11-26_exp-04/compare-side.png) (baseline | off | keep | remove+pad, 행 madsen_1·taro_2). 눈으로 본 것(채점 아님): taro_2 는 off 가 입력보다 훨씬 어둡고 keep 은 붉은 기가 돌며, remove·remove+pad 가 입력 색에 가장 가깝다. madsen_1 은 off·keep 의 몸통 뒤쪽이 흰색으로 넓게 번졌다.
그림의 입력 사진 칸은 원본을 줄여 실은 것이다(사진 파일 자체는 리포에 넣지 않는다): madsen_1 = [Madsen-dog-001](https://commons.wikimedia.org/wiki/File:Madsen-dog-001.jpg), Kent Madsen, CC0 1.0 / taro_2 = [Taro the Shiba Inu at Shorebreaks Patio Pet-a-Potty](https://commons.wikimedia.org/wiki/File:Taro_the_Shiba_Inu_at_Shorebreaks_Patio_Pet-a-Potty.jpg), Taro the Shiba Inu (Flickr), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/), 줄이고 3D 렌더와 나란히 놓음.

GLB_SPEC 검사: 변환기의 상한 검사(삼각형·텍스처·파일 크기)는 `eval_arms.py` 가 부르는 `convert()` 안에서 그대로 돈다. gltf-validator 는 이 세션 범위 밖이다 **[계획]**.

### 4.4 주장하지 않는 것

- **일반화**: 사진 12장, 개 6마리다. 다른 품종·고양이·다른 촬영 조건으로 넓히지 않는다.
- **우리 사진**: 2026-11-28 입력을 공개 사진으로 바꿨으므로 PLAN 3단계의 "우리 사진 3마리 이상" 을 채운 것이 아니다. 사용자가 앱으로 찍는 사진(폰 카메라, 실내·가까운 거리)과 조건이 다를 수 있다.
- **유의성**: 주 지표의 p 가 0.05 이상이면 "좋아졌다" 고 쓰지 않는다. 방향과 개수만 쓴다.
- **3D 정확도**: 실제 개의 3D 정답 형상이 없다. `shapeDeltaPct` 는 기준 안과의 차이일 뿐 정확도가 아니다. 사람 점수도 사진과 얼마나 닮았는가이다.
- **앱의 털 모습**: 채점 화면(model-viewer)에는 앱의 셸 털이 없다. 앱에서 털 색·이음매가 어떻게 보이는지는 기기에서 따로 봐야 한다.
- **같은 개 식별**: `sameDogId` 는 텍스처 색 중앙값 하나로 가른 것이다. 모델이 개를 알아본다는 근거가 아니다. 사진이 1장인 CC0 개 3마리는 질문에서 빠지고 방해 후보로만 쓰인다.
- **속도**: `inferMs` 는 안끼리 같은지 보는 통제 확인용이다. 속도 개선은 주장하지 않는다.

## 5. 결론 · 다음 실험

자동 지표까지의 결론이다(2026-11-28). 사람 채점 결과가 나오면 이어서 적는다.

- **exp-04 텍스처 패딩**: 자동 주 지표에서 차이가 있다. 섬 가장자리 초록 비율(`seamGreenRatio@mip2`)이 0.075 에서 0.025 로 줄었고, 12장 모두 나아졌다(p 0.0005).
  - 가설 C 의 "pad 는 섬 밖만 바꾼다" 와 맞게 색·모양 지표는 그대로였다.
  - 비용은 두 가지다. `convertMs` 중앙값이 830 ms 에서 1,119 ms 로 약 0.3 s 늘었다. GLB 는 1.94 MB 에서 1.90 MB 로 조금 작아졌다.
  - Claude 블라인드 채점(참고, 4.3.1)에서도 `textureArtifacts` 가 3.00 에서 3.92 로 올랐다(12장 중 11장 나아짐, p 0.001). 자동 지표와 같은 방향이다.
  - 운영 반영(채택)은 사람 주 지표 `textureArtifacts` 채점 뒤 정한다 **[계획]**.
- **exp-03 입력 3안**: 자동 주 지표 `furColorDeltaE` 에서는 차이가 없다.
  - 평균은 `remove` 12.2, `off` 13.7, `keep` 14.0 으로 `remove` 가 가장 낮다. 하지만 짝 비교는 12장 중 5장만 나아졌고 p 는 0.77·1.0 이다.
  - 가설 B(`off` → `keep` → `remove` 순으로 좋아짐)는 자동 지표로는 확인되지 않았다. `keep` 의 평균이 `off` 보다 높았다.
  - 가설 A(늘림이 체형·귀를 바꾼다)는 사람 주 지표(`bodyProportion`·`ears`)로 본다 **[계획]**.
  - `shapeDeltaPct` 는 `off` 1.2 %, `keep` 0.7 % 로 입력에 따라 형상이 달라졌다. 다만 이 값은 기준 안과의 차이일 뿐 정확도는 아니다(4.4).
  - Claude 채점(참고)에서도 `bodyProportion`·`ears` 차이는 없었다. 다만 위 한계 때문에 판정에 쓰지 않는다. 보조 항목 `furColor` 는 `off` 가 12장 중 8장 나빴다(p 0.039, 보조라 참고만).
- **exp-02 베이스라인**: 운영 설정 `remove` 의 수치는 위 표와 같다.
  - `inferMs` 중앙값 3,513 ms, `convertMs` 830 ms, 삼각형 7,774, GLB 1.94 MB 다.
  - 6항목 사람 점수는 **[계획]** 이다. Claude 채점(참고)의 6항목 평균은 3.35 다(3 = 종을 알아볼 수 있음).
  - Claude 가 본 공통 약점은 네 가지다. 사진에 없는 무늬가 생겼다(`skinna_2`·`skinna_3` 몸통 얼룩, `dog-single-black` 은 네 안 모두 이마 흰 줄, `taro_1` 은 `off` 안만 이마 흰 줄). 털색이 사진보다 진하거나 갈색으로 갔다(`dog-single-edge` 크림색 개, `taro_2` 의 `off` 안은 초콜릿색). 말린 꼬리가 곧은 꼬리가 됐다. 귀·머리 둘레에 초록 선이 보였다.
- **설명되지 않는 현상**:
  - 세 입력 안 모두 `furColorDeltaE` 가 12\~14 로, 안끼리 차이(1.5\~1.7)보다 사진 전경과 텍스처 사이 차이가 훨씬 크다. 원인은 아직 모른다([가설]: 텍스처 섬의 그늘·어두운 부분이 중앙값을 끌어내림).
  - 모든 행의 `gpuPeakMB` 가 5,120 으로 같다. 측정 방식(할당기 단위 반올림 등)을 확인하지 않았다.
- 다음 실험 후보(가설 한 줄):
  - pad 가 채우지 않는 덜 초록인 가장자리 텍셀까지 채우면 seam 이 더 줄어든다. 도구 확인(리포 샘플 1장, 실험 아님)에서 pad 뒤에도 `seamGreenRatio@mip2` 가 0.011 로 남았다.
  - 여러 장 중 대표 사진 고르기(exp-03 틀의 후보).
