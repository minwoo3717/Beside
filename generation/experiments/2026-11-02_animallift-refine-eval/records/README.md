# records — 실험 기록 원본 39개

실험하면서 쓴 노트를 그대로 옮겼다(Claude와 함께 쓴 작업 노트, 2026-11-02 \~ 12-06). 정리본은 [../../2026-11-02_animallift-refine-eval.md](../../2026-11-02_animallift-refine-eval.md).

## 읽는 법

- **규칙 문서**(`*_rules_*`)는 결과를 보기 전에 판정 기준을 고정한 것, **결과 문서**(`*_results_*`)는 그 규칙대로 판정한 것이다. 결과를 본 뒤 바꾼 것은 문서 안에 "사후"라고 적혀 있다.
- 조건 이름(c1\~c6b, m3t1 · m1t3)은 [../metrics/README.md](../metrics/README.md)의 조건 표.
- "계정 A" · "Drive" = 팀 Drive `캡스톤1/캡스톤1`(결과 파일 위치), "계정 B" = 실험을 돌린 Colab 계정. "로컬 `eval/…`" = 그때 Claude 작업 공간이라 지금은 없다. 노트북(`run_*.ipynb`)은 리포 밖. 기록이 가리키는 `eval_data/` 결과 파일 중 CSV · JSON · txt는 [../per-experiment/](../per-experiment/README.md)에 실험별로 복사해 두었다.
- 공개 리포라서 개인 결제 메모 한 구절만 뺐다(`next_experiment_plan.md`의 실행 환경 줄). 나머지는 원문 그대로다.

## 목록 (날짜순)

| 날짜 | 기록 | 내용 |
|---|---|---|
| 11-02 | [animallift_refine_notes.md](animallift_refine_notes.md) | 보정 파이프라인 첫 노트 (사진에 메시 다시 맞추기) |
| 11-02 \~ 11-05 | [experiment_synthesis.md](experiment_synthesis.md) | 6장 실험 종합: 사진 맞춤 · 깊이 · VARCO · BITE, `final_photo` 선정 |
| 11-18 \~ 11-19 | [next_experiment_plan.md](next_experiment_plan.md) | 2×2 조건(c1\~c4) 정의, Objaverse 3D 정답 평가 설계 (보류) |
| 11-20 \~ 11-23 | [eval_decision_2026-11-20.md](eval_decision_2026-11-20.md) | Oxford 50장 평가 결정과 결과: c1 · 디퓨전 설정 · c3 · 보정 2×2 · c5 · 지표 민감도 · 사진 종류 분석 |
| 11-23 \~ 11-27 | [3d_eval_plan.md](3d_eval_plan.md) | 3D 정답 데이터 조사와 3D 지표 계획 |
| 11-24 \~ 11-26 | [method_like_diffusion.md](method_like_diffusion.md) | TripoSG 맞춤(c6 · c6b) 1\~3단계, CoP3D 실루엣 IoU 시험, CoP3D c6b |
| 11-25 | [multiview_eval_plan.md](multiview_eval_plan.md) | CoP3D 안 본 방향 평가 설계, 프레임 고르기 규칙 |
| 11-26 | [cop3d_results_2026-11-26.md](cop3d_results_2026-11-26.md) | CoP3D c1\~c4 결과 |
| 11-27 | [3d_metric_plan_2026-11-27.md](3d_metric_plan_2026-11-27.md) | 체형 지표 갈래 계획(점군 · 쌍둥이)과 결과 요약 |
| 11-27 | [mesh_clip_check_2026-11-27.md](mesh_clip_check_2026-11-27.md) | 털 없는 메시 CLIP 점검 → 체형 민감도 실패 |
| 11-27 \~ 11-28 | [pcfit_rules_2026-11-27.md](pcfit_rules_2026-11-27.md) | CoP3D 점군 맞추기 규칙과 결과 → 체형 민감도 실패 |
| 11-27 \~ 11-29 | [twins_rules_2026-11-27.md](twins_rules_2026-11-27.md) | 합성 쌍둥이 규칙 · 시범 |
| 11-29 | [twins_results_2026-11-29.md](twins_results_2026-11-29.md) | 합성 쌍둥이 결과: c3가 c1보다 체형이 조금 덜 정확 |
| 11-29 \~ 12-03 | [presentation_deck_2026-11-29.md](presentation_deck_2026-11-29.md) | 발표 슬라이드 구성(11-29), 팀 발표 PPT의 3D 실험 장 · 스토리 문서 · 실험 정리 문서에 넣은 내용(12-03 판) |
| 11-29 | [a3d_rules_2026-11-29.md](a3d_rules_2026-11-29.md) | Animal3D 라벨 측정 규칙 |
| 11-29 | [a3d_results_2026-11-29.md](a3d_results_2026-11-29.md) | Animal3D 관문 결과 → 라벨을 자로 못 씀 |
| 11-29 | [real_shape_data_plan_2026-11-29.md](real_shape_data_plan_2026-11-29.md) | 실제 체형 정답 데이터(BITE · 3DDogs) 고르기 |
| 11-30 | [d3d_rules_2026-11-30.md](d3d_rules_2026-11-30.md) | 3DDogs 마커 비율 규칙 |
| 11-30 | [d3d_results_2026-11-30.md](d3d_results_2026-11-30.md) | 3DDogs 1부 결과 + 체형 평가 정리 표 |
| 11-30 | [d3d_refine_rules_2026-11-30.md](d3d_refine_rules_2026-11-30.md) | 3DDogs 2부(보정 · AniMer) 규칙 |
| 11-30 | [d3d_refine_results_2026-11-30.md](d3d_refine_results_2026-11-30.md) | 3DDogs 2부 결과 |
| 12-01 | [bite_check_2026-12-01.md](bite_check_2026-12-01.md) | BITE 테스트셋 확인 (렌더만 있음) |
| 12-01 | [bv_rules_2026-12-01.md](bv_rules_2026-12-01.md) | BITE 방향 일관성 규칙 |
| 12-01 | [bv_results_2026-12-01.md](bv_results_2026-12-01.md) | BITE 방향 일관성 결과: c3 좋아짐 |
| 12-02 | [bvr_rules_2026-12-02.md](bvr_rules_2026-12-02.md) | BITE + 보정 규칙 |
| 12-02 | [bvr_results_2026-12-02.md](bvr_results_2026-12-02.md) | BITE + 보정 결과: c2 · c4 나빠짐, 조건별 정리 표 |
| 12-02 | [hyb_rules_2026-12-02.md](hyb_rules_2026-12-02.md) | CoP3D 바꿔 끼우기 규칙 |
| 12-02 | [improve_search_2026-12-02.md](improve_search_2026-12-02.md) | 개선 방법 찾기 · 고르기 사후 계산 |
| 12-02 | [pick_rules_2026-12-02.md](pick_rules_2026-12-02.md) | BITE 고르기 확인 규칙 **[계획]** |
| 12-02 | [hyb_results_2026-12-02.md](hyb_results_2026-12-02.md) | CoP3D 바꿔 끼우기 결과: c3 이득은 겉모습 몫 |
| 12-02 | [mvtex_rules_2026-12-02.md](mvtex_rules_2026-12-02.md) | 텍스처 새로 입히기 규칙 **[계획]** |
| 12-02 | [twr_rules_2026-12-02.md](twr_rules_2026-12-02.md) | 합성 쌍둥이 + 보정 규칙 |
| 12-03 | [d3d_c3_rules_2026-12-03.md](d3d_c3_rules_2026-12-03.md) | 3DDogs + 디퓨전 규칙 (관문 실패 뒤 규칙 밖 참고 실행) |
| 12-03 | [twr_results_2026-12-03.md](twr_results_2026-12-03.md) | 합성 쌍둥이 + 보정 결과: c2 − c1 +0.57%p 나빠짐, 머리 비율이 어긋남 |
| 12-03 | [d3d_c3_results_2026-12-03.md](d3d_c3_results_2026-12-03.md) | 3DDogs + 디퓨전 결과(참고): c3 − c1 차이 없음, c3도 평균 체형보다 못함 |
| 12-04 | [twd_rules_2026-12-04.md](twd_rules_2026-12-04.md) | 합성 쌍둥이 + 디퓨전 그림에 보정(c5) 규칙 |
| 12-04 | [twd_results_2026-12-04.md](twd_results_2026-12-04.md) | 합성 쌍둥이 c5 결과: c5 − c3 +0.50%p 나빠짐, 평균 체형과 구분되지 않음 (발표 반영 절은 줄여 옮김) |
| 12-04 | [bvd_rules_2026-12-04.md](bvd_rules_2026-12-04.md) | BITE 방향 흔들림 + 디퓨전 그림에 보정(c5) 규칙 |
| 12-06 | [bvd_results_2026-12-06.md](bvd_results_2026-12-06.md) | BITE c5 결과: 흔들림 0.98% → 3.50% 나빠짐, 기본(1.66%)보다도 큼 |
