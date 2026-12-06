# AnimalLift 결과 고치기 · 평가 실험 묶음 — 보정 · 디퓨전 표준 자세 · TripoSG 맞춤

| 항목 | 값 |
|---|---|
| 날짜 | 2026-11-02 ~ 2026-12-06 |
| 담당 | 3D Generation 트랙 (실험 설계 · 분석 노트는 Claude와 함께 작성) |
| 코드 커밋 | 리포 밖. 실험마다 Colab 노트북 하나 + 팀 Drive `캡스톤1/캡스톤1/eval`·`pipeline`(보정 파이프라인). 이 리포의 `inference_service`·`tools`는 쓰지 않음 |
| 환경 | Colab A100 40GB(주) · L4 · T4, 일부 분석은 CPU. AnimalLift(시드 42) · Qwen-Image-Edit-2511(변환기 NF4, 40스텝, true_cfg 4.0, 시드 0) · TripoSG(torch 2.5.1+cu124, marching cubes 2^8) · CLIP ViT-B/32 · LPIPS AlexNet. 드라이버 · CUDA는 TripoSG 환경만 기록됨 |
| 입력 데이터 | Oxford-IIIT Pet 개 50장(25품종 × 2) · CoP3D 개 영상 37개(채점 사진 235장) · 합성 쌍둥이 40장 · Animal3D test 개 69장 · 3DDogs 개 31마리(사진 60장) · BITE 렌더 개 24마리 × 5방향 · 초기 공개 사진 6장 + 새 10장 |
| 상태 | **[실험 결과]** — 아래 '진행 중 · 다음'의 두 줄(고르기 확인, 텍스처 새로 입히기)만 **[계획]** |

기록 원본 39개는 [2026-11-02_animallift-refine-eval/records/](2026-11-02_animallift-refine-eval/records/README.md), 비교 결과 43줄은 [metrics/results.csv](2026-11-02_animallift-refine-eval/metrics/results.csv)(열 설명 · 조건 정의 · Drive 원본 위치는 [metrics/README.md](2026-11-02_animallift-refine-eval/metrics/README.md)). 이 문서의 숫자는 모두 그 기록에서 옮겼다. 실험 13개를 하나씩 나눈 방법 · 결과 숫자 · 원본 결과 파일 · 대표 이미지는 [per-experiment/](2026-11-02_animallift-refine-eval/per-experiment/README.md)에 있다.

## 1. 실패 사례 (무엇이 안 되는가)

AnimalLift(사진 1장 → 메시 3,889정점 + UV 텍스처 + 털)를 그대로 쓰면:

- **귀 방향**: 선 귀를 접힌 귀로 만든다. 초기 16장 중 선 귀 개 5장(진돗개 · 포메라니안 · 시바 · 사모예드 · 보스턴테리어) 모두 접힘 ([experiment_synthesis](2026-11-02_animallift-refine-eval/records/experiment_synthesis.md)).
- **체형이 개마다 거의 같다**: 마커로 실측한 3DDogs 31마리에서 AnimalLift가 낸 다리 · 몸 비율의 개 사이 퍼짐은 실제의 0.2~0.4배이고(아래팔만 0.9배) 실제 값과 거의 상관이 없다. 등 길이만 r +0.46 ([d3d_results](2026-11-02_animallift-refine-eval/records/d3d_results_2026-11-30.md)).
- **어려운 사진**: 앉거나 누운 개, 위에서 내려다본 사진(CoP3D)에서 색 · 몸 모양이 크게 틀린다 ([cop3d_results](2026-11-02_animallift-refine-eval/records/cop3d_results_2026-11-26.md)).
- **텍스처 색 · 무늬**: 사진과 색이 눈에 띄게 다른 개가 있다 (Oxford 렌더 13장 중 5장쯤, CoP3D 허스키 → 거의 검정). 전체 색만 맞추는 변환으로는 무늬 위치가 안 고쳐진다 ([mvtex_rules](2026-11-02_animallift-refine-eval/records/mvtex_rules_2026-12-02.md) 0절).
- **기준선 수치 (c1)**: Oxford 50장 털 포함 MV-CLIP 0.849 [0.841, 0.858] · LPIPS 0.501 [0.488, 0.515] (논문 AnimalLift 0.890 / 0.535는 640장 · 다른 털 렌더러라 같은 방식으로만 비교). CoP3D 안 본 방향 맞는 방향 CLIP 0.8806. AnimalLift 장당 3.8초 (Colab GPU, 11-20) ([eval_decision](2026-11-02_animallift-refine-eval/records/eval_decision_2026-11-20.md)).

## 2. 원인 가설

1. **사진 속 자세 · 가림** — 앉은 · 누운 · 잘린 사진은 몸 정보가 없다. 디퓨전으로 '서 있는 표준 자세' 그림을 다시 그려 AnimalLift에 넣으면 나아질 것 → **c3**.
2. **출력 메시가 그 사진과 안 맞음** — 메시를 사진의 윤곽 · 관절점 · 깊이에 다시 맞추면(역렌더링 보정) 나아질 것 → **c2 · c4 · c5**.
3. **체형 사전 부족** — 사진 한 장의 윤곽 · 깊이는 접힌 귀 각도나 다리 비율을 알려 주지 못한다. 생성 3D(TripoSG)를 사전으로 쓰면 나아질 것 → **c6 · c6b**.
4. **겉모습 오차** — 점수 차이가 모양에서 오는지 텍스처 · 털에서 오는지 → 바꿔 끼우기 **m3t1 · m1t3**.

확인 방법: 조건마다 c1과 같은 사진 · 같은 개끼리 짝지은 차이(부트스트랩 1만 번, 시드 0, 95% CI). 주 지표와 판정 규칙은 결과를 보기 전에 기록에 고정했다. 그리고 **그 지표가 체형을 재는지를 조건 비교와 따로 먼저 점검**했다(구별: 자기 개 > 다른 개, 체형 민감도: 다리 ×0.8 · 몸통 ×1.15를 알아채는지).

## 3. 개선 (무엇을 바꿨는가)

| 조건 | 바꾼 것 | 그대로 둔 것 |
|---|---|---|
| c2 보정 | c1 메시를 사진에 다시 맞춤: 관절점 SuperAnimal, 자세 · 카메라 AniMer, 깊이 Depth Anything V2, 손잡이(귀 · 얼굴 · 목 · 몸통 · 다리 · 꼬리) + 귀 정점 이동, 설정 `final_photo` | 텍스처 · 털 |
| c3 디퓨전 | 입력 사진 → Qwen-Image-Edit-2511 `v2_tail`(서 있는 3/4 모습 + 꼬리 보이게) → rembg → AnimalLift. 설정 3개(v1 · v2_tail · v3_front)를 예비 25장으로 먼저 고름 | AnimalLift 모델 · 시드 |
| c4 · c5 | c3 메시를 원래 사진(c4) 또는 디퓨전 그림(c5)에 c2와 같은 설정으로 보정 | 텍스처 · 털 |
| c6 · c6b | 디퓨전 그림 → TripoSG 3D → c3 메시를 뼈 비율 → 매끄러운 나머지 이동 순서로 맞춤(`fit_v3`, 개발 5마리로 a~l 12판) | UV · 텍스처 · 털 지도 |
| m3t1 · m1t3 | 모양과 겉모습을 c1 · c3 사이에서 바꿔 끼움 | 새로 만든 것 없음 |

통제한 것: AnimalLift 모델과 시드, 렌더러 · 카메라(기본 자세 6방향 또는 12방향), CLIP · LPIPS 모델, 채점 사진. 보정 설정은 `final_photo` 하나만 봤다. 털 렌더 점수는 세션(GPU)이 다르면 개별로 ±0.01까지 흔들려서, 12-02부터는 비교하는 조건을 한 세션에서 다시 채점했다 ([hyb_results](2026-11-02_animallift-refine-eval/records/hyb_results_2026-12-02.md)).

## 4. 비교 실험

### 4.1 평가 방법 (자)과 점검 결과

| 평가 | 데이터 | 주 지표 | 자 점검 |
|---|---|---|---|
| Oxford 사진 점수 | Oxford-IIIT Pet 50장 | 털 포함 MV-CLIP (기본 자세 6방향 렌더 vs 입력 사진) | 체형에 둔함: 모양만 바뀐 비교의 사진별 차이 중앙값 0.0036, 털을 켜면 +0.026 |
| CoP3D 안 본 방향 | CoP3D 37마리, 채점 사진 235장 | 맞는 방향 CLIP · 털 포함 (12방향 중 최댓값, 입력에 안 쓴 프레임) | 개 구별 통과(30/37), 색 바꾸기 −0.029 감지. 털 없는 메시 CLIP은 체형 민감도 실패 |
| CoP3D 실루엣 IoU | CoP3D 36마리 | AniMer 자세로 입힌 메시 윤곽 | 구별 실패(+0.0037 [−0.0069, +0.0138]) → 접음 |
| CoP3D 점군 맞추기 | CoP3D 22마리 | 개 점군 → 메시 남는 거리 | 구별 통과, 체형 민감도 실패 → 비교는 참고만 |
| **합성 쌍둥이** | 정답 체형(B-DoPED D-SMAL) 40개, CoP3D의 실제 자세 · 카메라로 렌더 | 몸 PA-MPVPE (기본 자세, 정답 몸길이 대비 %) | **통과**: c1 − 템플릿 −1.19%p [−1.74, −0.61] → 체형 정답으로 잴 수 있는 유일한 자 |
| Animal3D 라벨 | test 개 69장 | 라벨 체형까지 PA-MPVPE | 실패: 라벨이 평균 체형 근처(템플릿과 1.54%)라 c1 − 템플릿 +2.40%p, 0/69 |
| 3DDogs 마커 비율 | 31마리 | 6마디 비율 오차 | 정답 신뢰도 R 0.90~0.97로 좋음. 그러나 c1 · c2 · AniMer · c3(규칙 밖 참고) 모두 템플릿보다 낫지 않음 |
| BITE 방향 일관성 | 렌더 24마리 × 5방향 | r = 1 − (같은 개 다른 방향 거리 W) / (다른 개 거리 B′) | 정답 메시 없이 "같은 개 = 같은 몸"을 자로 씀. c1 · c3 모두 개를 구별(96%) |

### 4.2 결과 — c1 대비 짝지은 차이 [95% CI]

| 조건 | Oxford 털 MV-CLIP ↑ | CoP3D 안 본 방향 CLIP ↑ | 쌍둥이 체형 오차 %p ↓ | BITE 방향 일관성 r ↑ | 3DDogs 비율 오차 ↓ |
|---|---|---|---|---|---|
| c2 보정 | **+0.0019 [+0.0005, +0.0035]** 좋아짐(아주 작음) | +0.0015 [−0.0013, +0.0044] 차이 없음 | **+0.57 [+0.17, +0.99] 나빠짐** | **−0.149 [−0.200, −0.096] 나빠짐** | +0.032 [−0.014, +0.075] 차이 없음 |
| c3 디퓨전 | −0.000 [−0.005, +0.005] 차이 없음 | +0.0062 [−0.0002, +0.0127] 차이 없음(경계) | **+0.22 [+0.06, +0.39] 나빠짐** | **+0.099 [+0.042, +0.159] 좋아짐** | −0.018 [−0.068, +0.036] 차이 없음 (규칙 밖 참고) |
| c4 디퓨전 + 보정 | +0.0019 [−0.0026, +0.0064] 차이 없음 | +0.0057 [−0.0006, +0.0120] 차이 없음(경계) | 안 잼 | **−0.104 [−0.175, −0.037] 나빠짐** | 안 돌림 |
| c5 디퓨전 그림에 보정 (c3 대비) | +0.0010 [−0.0008, +0.0027] 차이 없음 | — | **+0.50 [+0.15, +0.91] 나빠짐** (c1 대비 +0.72 [+0.37, +1.12]) | **−0.318 [−0.388, −0.237] 나빠짐** (c1 대비 −0.219 [−0.296, −0.137]) | — |
| c6 · c6b TripoSG (c3 대비) | c6 +0.0000 [−0.0041, +0.0042] 차이 없음 | **c6b −0.0061 [−0.0101, −0.0023] 나빠짐** | — | — | — |
| m3t1 모양 c3 + 겉모습 c1 | — | −0.0003 [−0.0039, +0.0031] 차이 없음 | — | — | — |

![사진 점수](2026-11-02_animallift-refine-eval/figures/fig1_photo_scores.png)

![체형 · 방향 일관성](2026-11-02_animallift-refine-eval/figures/fig2_shape_consistency.png)

보조 결과 (같은 기록, 판정은 위 표로만):
- 보정은 입력 사진 윤곽에는 더 맞는다: 실루엣 IoU Oxford 0.820 → 0.838 · 3DDogs 0.80 → 0.84 · BITE 0.86 → 0.89 · 합성 쌍둥이 0.833 → 0.860. 그러나 BITE에서 같은 개의 방향끼리 메시 거리가 1.66% → 3.25%로 두 배 → 사진 한 장에 과하게 맞춘다.
- 디퓨전은 BITE에서 같은 개 거리를 1.66% → 0.98%(−41%)로 줄이지만 다른 개끼리도 3.09% → 2.22%(−28%) 가까워진다(같은 품종끼리는 절반). 쌍둥이에서 체형이 약간 덜 정확한 것과 같은 그림: **흔들림은 줄고 개별 체형 정보도 조금 잃는다.**
- 합성 쌍둥이에서 보정은 몸통 · 다리 비율을 정답 쪽으로 조금 옮겼지만 머리 길이 / 높이를 크게 어긋나게 했다(log 비율 +0.023 → +0.213). 그래서 "털 윤곽에 몸을 맞춰 굵어진다"는 가설은 뒷받침되지 않고, 나빠짐은 머리 쪽에서 온 것으로 보인다(원인 확인 전).
- 디퓨전 그림에 보정(c5)은 그 그림의 윤곽에는 더 맞지만(합성 쌍둥이 IoU 0.781 → 0.824 · BITE 0.794 → 0.845) 체형 오차는 5.46%로 평균 체형(5.93%)과 구분되지 않고(−0.48 [−1.12, +0.18]), BITE에서 같은 개 거리는 0.98% → 3.50%로 c1(1.66%)보다도 커졌다. 원래 사진에 보정한 c2와는 두 자료 모두에서 차이가 없다(체형 +0.15 [−0.42, +0.74] · 거리 +0.26 [−0.23, +0.73]).
- 3DDogs에서 c1에 남아 있던 유일한 신호(등 길이 상관 +0.46)가 c3에서는 사라졌다(−0.01). 합성 쌍둥이의 디퓨전 결과와 같은 방향이지만 한 마디의 상관이라 약한 근거다.
- CoP3D에서 c3가 조금 나은 것은 모양이 아니라 **겉모습(텍스처 · 털) 몫**: 바꿔 끼우기 분해 겉모습 효과 +0.0057 [+0.0006, +0.0109], 모양 효과 +0.0007 [−0.0017, +0.0030].
- TripoSG 맞춤은 디퓨전 그림의 윤곽에는 가까워진다(같은 자세 윤곽 IoU 0.698 → 0.794, +0.0765 [+0.0590, +0.0943]). 단 c3로 대체된 개가 10마리라 미리 정한 조건(5마리 이하)은 못 미쳤다. 털 포함 LPIPS는 나빠짐(+0.0222).
- 초기 6장(개발용)에서는 `final_photo`가 AnimalLift보다 나았지만(시각 점수 16.33 vs 15.67, 독립 블라인드 2승 4무 0패) 새 10장에서는 15.20 vs 15.70(2승 6패 2무)으로 뒤집혔다 → 이후 모든 평가는 규칙을 먼저 고정하고 개발에 안 쓴 데이터로 했다.

시간 · 비용 (기록에 있는 값): 합성 쌍둥이 보정 40장 약 2시간(A100) · AnimalLift 장당 3.8초 · 디퓨전 장당 약 105초(A100, NF4) / 약 354초(L4) · 보정 사진 한 장 c2 + c4 4.6~7.9분(A100) · TripoSG 생성 한 마리 76~97초(T4) + 맞춤 204~236초(CPU 2코어).

GLB_SPEC 검사: 해당 없음 — 이 실험들은 GLB를 만들지 않았다(메시 · 텍스처 · 털을 직접 렌더해서 채점).

## 5. 결론 · 다음 실험

- **서비스 파이프라인에 넣을 근거가 된 조건은 없다.** 체형 정답으로 잰 유일한 검증된 자(합성 쌍둥이)에서 c1을 이긴 조건이 없고, 실제 개 비율(3DDogs)은 c1 · 보정 · AniMer · 디퓨전(규칙 밖 참고) 모두 따라가지 못했다. 사진 점수로는 보정 c2가 Oxford에서만 아주 조금(+0.0019) 나았다.
- **보정(c2 · c4 · c5)**: 입력 사진 윤곽엔 더 맞지만 3D 모양을 그 방향에 맞게 바꿔서 다른 방향과는 안 맞는다(BITE r −0.149 · −0.203). 체형 정답으로 재도 c1보다 나빠졌고(합성 쌍둥이 +0.57%p), 실제 비율은 못 고친다. 보정 대상을 디퓨전 그림으로 바꿔도(c5) 같았다(체형 +0.72%p, BITE 같은 개 거리 3.50%).
- **디퓨전 표준 자세(c3)**: 방향 · 자세에 덜 흔들리는 메시를 내지만(BITE r +0.099) 개들을 평균 · 품종 쪽으로 끌어당겨 체형 정확도는 조금 떨어진다(쌍둥이 +0.22%p). 사진 점수 이득은 텍스처 · 털 몫. 실제 개 비율(3DDogs, 규칙 밖 참고)에서도 c1과 차이 없고 평균 체형보다 못했다.
- **평가에서 배운 것**: MV-CLIP · LPIPS · 털 없는 메시 CLIP · 실루엣 IoU · 점군 맞추기는 모두 체형 변화(다리 ×0.8 · 몸통 ×1.15)에 둔했다. 체형 개선을 주장하려면 체형 정답이 있는 자가 필요하고, 지표는 조건 비교 전에 따로 점검해야 한다.
- 아직 설명 못 한 것: 합성 쌍둥이에서 보정이 머리 길이 / 높이를 +19% 어긋나게 한 이유(겹침 그림 · 부위별 오차로 확인 전), CoP3D에서 c6b가 털 포함 점수만 나빠진 이유(털 지도 · 텍스처를 새 메시에 그대로 얹어서로 추정), 디퓨전이 작은 누운 개를 다른 생김새로 바꾸는 경우(BITE 프렌치 불독 2마리).
- **진행 중 · 다음 [계획]**:
  - 고르기 — 후보(c1~c4) 중 입력 사진과 가장 닮은 것을 자동으로 고르기. CoP3D 사후 계산 +0.0119 [+0.0075, +0.0171](28/37 나아짐)으로 지금까지 가장 컸지만 사후 탐색이다. BITE에서 확인할 규칙(`pick 1.0`)만 고정했고 결과는 없다 ([pick_rules](2026-11-02_animallift-refine-eval/records/pick_rules_2026-12-02.md)).
  - 텍스처 새로 입히기 — MV-Adapter로 c1 메시에 텍스처를 다시 생성(`mvtex 1.0`). 규칙만, 시범 전 ([mvtex_rules](2026-11-02_animallift-refine-eval/records/mvtex_rules_2026-12-02.md)).
  - 실제 스캔 정답: BITE 테스트셋 zip에는 렌더만 있어 스캔을 사야 메시 대 스캔으로 잴 수 있다 ([bite_check](2026-11-02_animallift-refine-eval/records/bite_check_2026-12-01.md)).

## 6. 최종 발표(2026-12-04)의 정리 — 세 가설

최종 발표에서는 위 결과를 세 가설의 순서로 묶었다. 발표에서 쓴 이름은 기본 = c1, 보정 = c2, 디퓨전 입력 = c3, 디퓨전 + 보정 = c5, 평균 모양 = 템플릿이다. 발표에 쓰지 않은 조건(c4 · c6 · 바꿔 끼우기 · 고르기)은 위 4 · 5절에만 있다.

**문제.** AnimalLift로 만든 3D가 사진 속 개의 특징을 반영하지 못했다. 귀가 선 개가 접힌 귀로, 귀가 긴 개가 짧은 귀로 나왔다(눈으로 본 관찰). 체형도 개마다 비슷했다: 마커로 실측한 실제 개 31마리(3DDogs)에서 AnimalLift가 낸 몸 비율의 개 사이 폭은 실제의 0.23~0.42배였다(6마디 중 5마디, 아래팔만 0.86배. 구간을 계산하지 않은 참고 값).

| 가설 | 시도 | 결과 | 한계 |
|---|---|---|---|
| 1. 모델 자체를 개선할 수 있다 | 사진을 안 쓴 평균 모양과 비교, 입력을 디퓨전 그림으로 바꿔 봄 | 합성 개 40마리 체형 오차 5.93% → 4.74%(−1.19%p [−1.74, −0.61])로 평균 모양보다 정확. 실제 개 31마리 몸 비율 오차는 0.799 대 0.879(+0.080 [−0.001, +0.160])로 평균 모양보다 낫지 않음. 입력을 바꿔도 체형 오차 4.74% → 4.96% | 고치려면 데이터 · 구조를 바꿔 다시 학습시켜야 하는데 그럴 인프라가 없음 |
| 2. 원래 사진을 보고 3D를 고칠 수 있다 (보정) | 윤곽 · 관절점 · 깊이에 맞춰 보정. 부위 조정 + 귀 정점 자유 + 조건부 깊이를 조합한 설정 하나 | 넣은 사진에서는 윤곽 겹침 0.820 → 0.838, 닮음 점수 +0.0019, LPIPS −0.0032로 조금 오름. 방향에 따른 흔들림 1.66% → 3.25%(+1.58%p [+1.26, +1.93]), 체형 오차 4.74% → 5.30%(+0.57%p [+0.17, +0.99])로 나빠짐 | 사진 한 장은 한 방향의 정보만 줌 |
| 3. 디퓨전으로 사진에 없는 정보를 채울 수 있다 | 선 자세의 전신 그림으로 다시 그려 넣음(디퓨전 입력), 그 그림에 다시 보정(디퓨전 + 보정) | 디퓨전 입력: 흔들림 1.66% → 0.98%(−0.68%p [−0.85, −0.53]), 체형 오차 4.74% → 4.96%(+0.22%p [+0.06, +0.39]). 디퓨전 + 보정: 체형 오차 5.46%(기본 대비 +0.72%p [+0.37, +1.12]), 닮음 점수 · LPIPS는 기본과 차이 없음 | 채운 것은 그럴듯한 개의 모습이고 그 개의 체형이라는 보장이 없음 |

- 결론: 보정도 디퓨전도 그 개의 체형에 더 가깝게 만들지 못했고, 둘 다 서비스에는 넣지 않았다. 사진 한 장에서 그 개의 체형을 더 정확히 얻으려면 출발점인 모델이 개마다의 차이를 더 크게 낼 수 있어야 한다.
- 발표 뒤에 끝난 측정: 디퓨전 + 보정의 방향 흔들림은 3.50%였다(디퓨전 입력 대비 +2.52%p [+2.15, +2.88], 12-06). 발표 자료의 부록 표에서는 이 칸이 비어 있다.
- 발표에서 함께 밝힌 것: 보정은 설정 한 가지만 쟀다. 닮음 점수는 3D의 다리를 20% 줄여도 거의 변하지 않아 체형이 맞는지는 말해 주지 못한다. 흔들림(스캔 24개)과 체형 오차(합성 개 40마리)는 자료가 달라 같은 개로 둘을 함께 재지는 못했다. 실제 개에서 평균 모양보다 낫지 않은 원인(합성 학습 데이터와 실제 사진의 차이인지, 사진 한 장의 모호성인지)은 가르지 못했다. 귀 모양은 수치로 재지 못했다.

## 실험 목록 (날짜순)

| 날짜 | 실험 | 한 줄 결과 | 기록 |
|---|---|---|---|
| 11-02 ~ 11-06 | 사진 맞춤 보정 파이프라인 · VARCO 3D 타깃 · BITE 몸통 교체 | 개발 6장 16.33 vs 15.67, 새 10장 15.20 vs 15.70(우위 유지 안 됨). VARCO 3D 타깃은 6장 평균 17.50이지만 실제로 적용된 것은 3장(발표에서는 제외). BITE는 선 귀 5장 성공 · 앉거나 누운 6장 붕괴 | [animallift_refine_notes](2026-11-02_animallift-refine-eval/records/animallift_refine_notes.md) · [experiment_synthesis](2026-11-02_animallift-refine-eval/records/experiment_synthesis.md) |
| 11-18 ~ 11-19 | Objaverse 3D 정답 평가 설계 | 설계 · 코드만 만들고 11-20에 보류(실행 안 함) | [next_experiment_plan](2026-11-02_animallift-refine-eval/records/next_experiment_plan.md) |
| 11-20 ~ 11-23 | Oxford 50장: c1 기준선 · 디퓨전 설정 고르기 · c3 · 보정 2×2 · c5 · 지표 민감도 분석 | c1 0.849, c3 차이 없음, c2 +0.0019, c4 · c5 차이 없음, MV-CLIP은 체형에 둔함 | [eval_decision](2026-11-02_animallift-refine-eval/records/eval_decision_2026-11-20.md) |
| 11-23 ~ 11-27 | 3D 정답 데이터 조사 · 3D 지표 계획 | 후보 비교(BITE · Animal3D · B-DoPED 등), 11-25 보류 후 11-27 재검토 | [3d_eval_plan](2026-11-02_animallift-refine-eval/records/3d_eval_plan.md) · [3d_metric_plan](2026-11-02_animallift-refine-eval/records/3d_metric_plan_2026-11-27.md) |
| 11-24 ~ 11-26 | TripoSG 맞춤 c6 · c6b (Oxford, CoP3D) · CoP3D 실루엣 IoU 시험 | 윤곽은 디퓨전 그림 쪽으로, 사진 점수는 차이 없음 · CoP3D c6b 나빠짐. 실루엣 IoU는 구별 실패 | [method_like_diffusion](2026-11-02_animallift-refine-eval/records/method_like_diffusion.md) |
| 11-25 ~ 11-26 | CoP3D 안 본 방향 평가 c1~c4 | 네 조건 모두 차이 없음(c3 · c4 경계) | [multiview_eval_plan](2026-11-02_animallift-refine-eval/records/multiview_eval_plan.md) · [cop3d_results](2026-11-02_animallift-refine-eval/records/cop3d_results_2026-11-26.md) |
| 11-27 ~ 11-28 | 털 없는 메시 CLIP 점검 · CoP3D 점군 맞추기 | 둘 다 체형 민감도 실패 → 체형 근거로 안 씀 | [mesh_clip_check](2026-11-02_animallift-refine-eval/records/mesh_clip_check_2026-11-27.md) · [pcfit_rules](2026-11-02_animallift-refine-eval/records/pcfit_rules_2026-11-27.md) |
| 11-27 ~ 11-29 | 합성 쌍둥이 | 자 통과, c3 − c1 +0.22%p 나빠짐 | [twins_rules](2026-11-02_animallift-refine-eval/records/twins_rules_2026-11-27.md) · [twins_results](2026-11-02_animallift-refine-eval/records/twins_results_2026-11-29.md) |
| 11-29 | Animal3D 라벨 · 실제 체형 데이터 고르기 | 라벨이 평균 근처라 자로 못 씀 → BITE · 3DDogs로 | [a3d_rules](2026-11-02_animallift-refine-eval/records/a3d_rules_2026-11-29.md) · [a3d_results](2026-11-02_animallift-refine-eval/records/a3d_results_2026-11-29.md) · [real_shape_data_plan](2026-11-02_animallift-refine-eval/records/real_shape_data_plan_2026-11-29.md) |
| 11-30 | 3DDogs 마커 비율 1부(c1) · 2부(c2 · AniMer) | 정답은 믿을 만한데 c1 · c2 · AniMer 모두 못 따라감, c2 − c1 차이 없음 | [d3d_rules](2026-11-02_animallift-refine-eval/records/d3d_rules_2026-11-30.md) · [d3d_results](2026-11-02_animallift-refine-eval/records/d3d_results_2026-11-30.md) · [d3d_refine_rules](2026-11-02_animallift-refine-eval/records/d3d_refine_rules_2026-11-30.md) · [d3d_refine_results](2026-11-02_animallift-refine-eval/records/d3d_refine_results_2026-11-30.md) |
| 12-01 ~ 12-02 | BITE 방향 일관성 (+보정) | c3 좋아짐(r +0.099), c2 · c4 나빠짐 | [bite_check](2026-11-02_animallift-refine-eval/records/bite_check_2026-12-01.md) · [bv_rules](2026-11-02_animallift-refine-eval/records/bv_rules_2026-12-01.md) · [bv_results](2026-11-02_animallift-refine-eval/records/bv_results_2026-12-01.md) · [bvr_rules](2026-11-02_animallift-refine-eval/records/bvr_rules_2026-12-02.md) · [bvr_results](2026-11-02_animallift-refine-eval/records/bvr_results_2026-12-02.md) |
| 12-02 | CoP3D 바꿔 끼우기 | m3t1 차이 없음, c3 이득은 겉모습 몫 | [hyb_rules](2026-11-02_animallift-refine-eval/records/hyb_rules_2026-12-02.md) · [hyb_results](2026-11-02_animallift-refine-eval/records/hyb_results_2026-12-02.md) |
| 12-02 | 개선 방법 찾기 · 고르기 · 텍스처 새로 입히기 | 고르기 사후 +0.0119(확인 전), 나머지는 규칙만 **[계획]** | [improve_search](2026-11-02_animallift-refine-eval/records/improve_search_2026-12-02.md) · [pick_rules](2026-11-02_animallift-refine-eval/records/pick_rules_2026-12-02.md) · [mvtex_rules](2026-11-02_animallift-refine-eval/records/mvtex_rules_2026-12-02.md) |
| 12-02 ~ 12-03 | 합성 쌍둥이 + 보정 | c2 − c1 +0.57%p 나빠짐(머리 비율이 어긋남), 털 가설은 뒷받침 안 됨 | [twr_rules](2026-11-02_animallift-refine-eval/records/twr_rules_2026-12-02.md) · [twr_results](2026-11-02_animallift-refine-eval/records/twr_results_2026-12-03.md) |
| 12-03 | 3DDogs + 디퓨전 (규칙 밖 참고) | c3 − c1 −0.018 차이 없음, c3도 평균 체형보다 못함 | [d3d_c3_rules](2026-11-02_animallift-refine-eval/records/d3d_c3_rules_2026-12-03.md) · [d3d_c3_results](2026-11-02_animallift-refine-eval/records/d3d_c3_results_2026-12-03.md) |
| 12-04 | 합성 쌍둥이 + 디퓨전 그림에 보정 (c5) | c5 − c3 +0.50%p 나빠짐, 평균 체형과 구분되지 않음 | [twd_rules](2026-11-02_animallift-refine-eval/records/twd_rules_2026-12-04.md) · [twd_results](2026-11-02_animallift-refine-eval/records/twd_results_2026-12-04.md) |
| 12-04 ~ 12-06 | BITE 방향 흔들림 + 디퓨전 그림에 보정 (c5) | 같은 개 거리 0.98% → 3.50% 나빠짐, c1(1.66%)보다도 큼 | [bvd_rules](2026-11-02_animallift-refine-eval/records/bvd_rules_2026-12-04.md) · [bvd_results](2026-11-02_animallift-refine-eval/records/bvd_results_2026-12-06.md) |
| 11-29 ~ 12-03 | 발표 자료 | 슬라이드 덱(11-29), 팀 발표 PPT에 3D 실험 본편 2장 + 부록 2장, 스토리 문서 2장에 측정 결과(12-03 판) | [presentation_deck](2026-11-02_animallift-refine-eval/records/presentation_deck_2026-11-29.md) |

## 데이터 출처 · 라이선스

이 폴더에는 데이터셋 원본 이미지 · 메시가 없다. `per-experiment/`의 대표 이미지 중 Oxford-IIIT Pet 사진에서 나온 것은 CC BY-SA 4.0, CoP3D 사진에서 나온 것은 CC BY-NC 4.0을 따르고, 나머지는 팀이 그린 그래프다. 3DDogs 개별 정답 값은 재배포 조건 때문에 넣지 않았다. 실험에 쓴 데이터: Oxford-IIIT Pet(CC BY-SA 4.0) · CoP3D(Meta, CC BY-NC 4.0)와 AnimalAvatar의 평가 목록 · 다듬은 마스크 · BITE 3D 테스트셋 렌더(MPI 비상업 연구용) · 3DDogs(Surrey, 비상업 연구용 · 재배포 금지) · Animal3D · B-DoPED(비상업 연구용). 허스키 3마리는 원본 스캔의 NoAI 조항 때문에 BITE 평가에서 뺐다. SMAL 계열 모델 파일은 리포 규칙대로 커밋하지 않는다.
