# generation — 3D Generation 트랙 (AnimalLift)

사진 → 반려동물 3D 메시 → GLB 를 만드는 트랙의 작업 폴더다. 규칙과 명령 요약은 [CLAUDE.md](CLAUDE.md), 품질 기준과 측정 항목은 [docs/METRICS.md](../docs/METRICS.md), GLB 파일 계약은 [docs/asset/GLB_SPEC.md](../docs/asset/GLB_SPEC.md).

```text
generation/
├─ CLAUDE.md
├─ README.md
├─ inference_service/      # FastAPI 내부 서비스: POST /infer·/infer/upload, GET /healthz, AnimalLift 실행 (계약은 Backend 와 합의)
│  ├─ app.py
│  ├─ animallift_runner.py # AnimalLift 를 한 번 불러 두고 사진 → mesh.obj, uv.png, hair.npz
│  ├─ otlp_spans.py        # 요청별 span 을 OTLP/JSON 으로 VM 에 보냄(표준 라이브러리만, BESIDE_OTLP_URL 이 있을 때)
│  ├─ ANIMALLIFT_SETUP.md  # AnimalLift 설치, 환경 변수, WSL/Runpod 실행, 모델 교체
│  ├─ test_app.py          # 추론 서비스·변환기·리깅 시험(모델 없이)
│  ├─ requirements.txt
│  └─ README.md            # GPU 서버 실행법, /infer 계약
├─ tools/                  # 변환·리깅·평가 도구. 자세히 tools/README.md
│  ├─ convert_asset.py     # OBJ+PNG(+hair.npz) → GLB + metrics.json, 털 맵은 GLB 안
│  ├─ rig_transfer.py      # 템플릿의 뼈대·애니메이션 이식
│  ├─ reorder_rig_template.py  # 리깅 템플릿 정점 번호를 변환기 출력에 맞춤(한 번, 템플릿은 리포 밖)
│  ├─ eval_arms.py         # 3D A/B 평가 1: Pod 에서 입력 안·텍스처 패딩별 생성
│  ├─ eval_metrics.py      # 3D A/B 평가 2: 자동 지표(furColorDeltaE·seamGreenRatio 등)
│  ├─ eval_board.py        # 3D A/B 평가 3: 블라인드 채점 보드와 점수 집계
│  ├─ fetch_eval_photos.py # 평가용 공개 사진 받기(매니페스트·sha256·출처)
│  ├─ render_compare.py    # 입력 사진과 안별 모델을 나란히 렌더(Edge 헤드리스)
│  ├─ test_eval3d.py · test_fetch_eval_photos.py · test_render_compare.py   # 도구 시험(모델·GPU 없이)
│  ├─ requirements.txt
│  └─ README.md
└─ experiments/            # 실험 기록. 색인과 한 줄 결론은 experiments/README.md
   ├─ README.md
   ├─ TEMPLATE.md
   ├─ 2026-11-17_exp-01_baseline-runpod.md      # 베이스라인 1건 시간·메모리(Runpod A40)
   ├─ 2026-11-26_exp-04_ab-input-texture.md     # exp-02·03·04 를 한 세션으로: 입력 3안·텍스처 패딩 A/B (+ 같은 이름 폴더에 지표·그림)
   ├─ 2026-11-27_glb-validator.md               # GLB 3종 gltf-validator·GLB_SPEC 검사 (+ 같은 이름 폴더에 보고서)
   ├─ 2026-11-05_exp-03_input-preprocess.md     # 입력 전처리 비교 틀(실행은 exp-04 세션으로 옮김)
   ├─ 2026-11-04_model-comparison.md, 2026-11-05_animallift-robustness.md, 2026-11-05_animallift-consistency.md   # Unity 트랙 조사(옮겨 옴)
   └─ 2026-11-02_animallift-refine-eval.md      # 결과 고치기 실험 묶음 (+ 같은 이름 폴더에 원본 기록·실험별 결과)
```

## 파이프라인

```text
사진 1~10장(AnimalLift 는 첫 장만) ─▶ AnimalLift 추론 ─▶ mesh.obj + uv.png (+ hair.npz) ─▶ tools/convert_asset.py ─▶ {jobId}/base.glb (털 맵은 그 안 extras.beside) + base.metrics.json
                 inferMs, gpuPeakMB, modelParams                         convertMs, vertices, triangles, textureSize, bytes
```

Spring 의 real 워커가 `POST /infer` 로 이 파이프라인을 호출하고, 돌아온 GLB 경로를 `storage/results/{jobId}/` 로 옮겨 Unity 에 서빙한다. Unity 는 이 서비스를 직접 호출하지 않는다([docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md)).

## 상태

- **[구현됨]** `inference_service/app.py`: 입·출력 스키마, `GET /healthz`, 모델 미설정 501·로딩 중 503, `BESIDE_SAMPLE_GLB` 패스스루, 업로드 모드(2026-10-30).
- **[구현됨]** (#1, 2026-10-14) AnimalLift 실행(`animallift_runner.py`), `tools/convert_asset.py`, 자동 리깅(`tools/rig_transfer.py`, 템플릿은 리포 밖). 시험은 `inference_service/test_app.py`(모델 없이).
- **[실험 결과]** 이 코드로 시험 사진 3장(`backend/src/test/resources/photos/`)을 돌린 1건 시간·GPU 메모리·출력 크기: [exp-01](experiments/2026-11-17_exp-01_baseline-runpod.md)(Runpod A40, 리깅 끔, 표본 4건 + 2차 부하 539건).
- **[구현됨]** (2026-11-26~29) 3D A/B 평가 도구: `eval_arms.py`(Pod 생성) → `eval_metrics.py`(자동 지표) → `eval_board.py`(블라인드 채점), 보조 `fetch_eval_photos.py`·`render_compare.py`. 시험 `tools/test_*.py` 54개(CI 'evaluation tools' 단계) — [tools/README.md](tools/README.md) 'A/B 평가 도구'.
- **[실험 결과]** (2026-11-28 KST) exp-04: 공개 사진 12장(개 6마리)으로 입력 3안 × 텍스처 패딩을 A40 에서 생성하고 자동 지표를 쟀다. 패딩은 `seamGreenRatio@mip2` 0.075 → 0.025(12장 모두 나아짐, p 0.0005), 입력 3안은 `furColorDeltaE` 차이 없음. 사람 블라인드 채점은 **[계획]** (Claude 채점은 참고이고 사람 평가가 아니다) — [experiments/2026-11-26_exp-04_ab-input-texture.md](experiments/2026-11-26_exp-04_ab-input-texture.md).
- **[실험 결과]** (2026-11-27) 운영 GLB 3종(정적·털 맵·리깅)이 gltf-validator 2.0.0-dev.3.10 에서 오류 0·경고 0, GLB_SPEC 기준 7개 통과 — [experiments/2026-11-27_glb-validator.md](experiments/2026-11-27_glb-validator.md). Unity glTFast 로드는 이 검사 밖이다: 기기 로드는 2026-11-29 기기 세션 8회(`loadMs` 중앙값 71 ms) **[실험 결과]**, 에디터 확인은 **[계획]**.
- **[실험 결과]** (2026-11-04~05, RTX 4060 Ti, Unity 트랙 조사 — 브랜치 `Unity` 에서 2026-11-21 옮김) 생성 모델 비교: 1장당 SF3D 0.67 s·TripoSR 1.63 s·AnimalLift 5.31 s, 고정 토폴로지·`hair.npz` 는 AnimalLift 만. AnimalLift 방해 요소·같은 개 일관성: 동물이 없는 사진에도 강아지를 낸다(서버 입력 검사 필요), 사진 고르기가 전처리보다 영향이 크다, 개 구분은 거의 털색. 시간·VRAM 정의가 METRICS 와 다르다 — [experiments/README.md](experiments/README.md).
- **[실험 결과]** (2026-11-02 ~ 12-03, Colab A100 · L4 · T4) AnimalLift 결과 고치기 실험 묶음 — 사진 맞춤 보정(c2·c4), 디퓨전 표준 자세 입력(c3), TripoSG 맞춤(c6)을 같은 사진끼리 짝지어 비교. 서비스에 넣을 근거가 된 조건은 없다: 체형 정답으로 잰 합성 쌍둥이에서 c3가 c1보다 조금 나쁨(+0.22%p), 보정은 더 나쁨(+0.57%p). 보정은 사진 점수가 아주 조금 오르지만(+0.0019) 방향마다 메시가 달라짐. [experiments/2026-11-02_animallift-refine-eval.md](experiments/2026-11-02_animallift-refine-eval.md).
- **[구현됨]** (2026-11-21, 브랜치 `Unity` 2d2e235 를 main 변환기에 맞춰 옮김) 추론 서비스 `BESIDE_EMBED_HAIR=0`(털 맵 끄기), 변환기 선택 기능 `--hair-meta`/`BESIDE_HAIR_META`(가이드 텍셀로 털 맵 다시 만들기·코·발바닥 털 없애기)·`--pad-texture`/`BESIDE_PAD_TEXTURE=1`(uv.png 초록 배경 채우기). 둘 다 기본 꺼짐이라 기본 GLB 는 그대로다. 시험은 `test_app.py`. `BESIDE_HAIR_META` 는 2026-11-27 Pod 에 켜고 기기(SM-S947N)에서 코·눈에 털이 나지 않는 것을 확인했다 **[실험 결과]** — [기록](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) '털 설정'. 발표 당일 시연 Pod 의 env 목록에도 들어 있다([RUNBOOK](../docs/ops/RUNBOOK.md) '발표 당일 GPU 절차'). `BESIDE_PAD_TEXTURE` 는 그 env 에 없다(효과는 exp-04 자동 지표). 자세히 [tools/README.md](tools/README.md).
- **[구현됨]** 털 맵을 GLB 안에(2026-11-21 PR #25, [docs/asset/GLB_SPEC.md](../docs/asset/GLB_SPEC.md) §4.1). 2026-11-29 기기 측정 세션(운영 VM + A40 Pod)의 GLB 는 리깅 + 털 맵(`extras.beside.furLength` 0.017829)이었고, 앱 측정 8회의 `avgFps` 는 모두 30.0 이다 **[실험 결과]** — [기기 세션](../docs/ops/data/2026-11-29_device-session/README.md). 그 세션의 털 모양 관찰(M7)은 받지 못해 **[계획]** 이다.
- **[계획]** ([docs/PLAN.md](../docs/PLAN.md) 3단계) 사람 품질 6항목 채점(exp-01·exp-04 모두 사람 점수는 [계획]), 팀이 찍은 우리 사진으로 E2E(exp-04 는 공개 사진이라 PLAN 의 '우리 사진 3마리 이상' 을 채우지 않는다 — exp-04 4.4). 개선 후보(가설): 여러 장 중 가장 좋은 사진 고르기, 털 색 재현 개선(흰 개·붉은 털), 부위 번호 지도(`hair_region.png`, `--hair-meta` 사본)를 GLB 에 넣어 부위별 털 혼합(GLB 계약 추가 필요). 입력 전처리 3안(늘림·크롭+패딩·크롭+배경 제거)은 exp-04 에서 자동 지표까지 쟀다(위).
- AnimalLift 리포에 라이선스 파일이 없다(체크포인트 태그는 [inference_service/ANIMALLIFT_SETUP.md](inference_service/ANIMALLIFT_SETUP.md)). 결과물·가중치를 공개 배포하기 전에 확인한다. 리깅 템플릿(SMAL 파생)은 커밋하지 않는다. 외부 구성요소의 출처·라이선스는 [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)이고, 리포에 든 SMAL 파생 시험 출력(`unity/Assets/Models/n02085782_186 (1)_*`)은 그 3절의 알려진 예외다.
- **[계획]** Unity 에디터 glTFast 로드 확인을 검사 기록에 더한다(glb-validator 기록의 [계획] 줄). 기기 앱이 서버 GLB 를 불러오는 시간 `loadMs` 는 기기 세션 8회 중앙값 71 ms 다 [실험 결과]. 모델은 추론 서비스와 같은 conda env 에서 같은 프로세스로 돈다([inference_service/ANIMALLIFT_SETUP.md](inference_service/ANIMALLIFT_SETUP.md)).

## 실험 기록 규칙

- 파일명 `experiments/YYYY-MM-DD_exp-NN_주제.md`, 내용은 [TEMPLATE.md](experiments/TEMPLATE.md) 순서: 실패 사례 → 원인 가설 → 개선 → 비교 실험(지표 표) → 결론·다음 실험.
- 품질은 사람 평가 1~5점 6항목(얼굴 형태, 귀 모양/위치, 체형 비율, 털 색상, 무늬 재현, 텍스처 번짐/seam), 수치는 `inferMs, gpuPeakMB, modelParams, outputVertices, outputTriangles, convertMs`.
- 모델 가중치와 생성 결과물은 커밋하지 않는다(`.gitignore`). 대표 렌더 이미지는 작게 줄여 실험 기록 옆에 둔다.
