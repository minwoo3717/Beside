# 제3자 구성요소 고지 (Third-party notices)

팀 Beside 가 쓴 코드·문서·에셋은 [LICENSE](LICENSE)(All rights reserved)를 따른다. 아래는 이 리포에 함께 들어 있거나 실행 때 내려받는 외부 구성요소다. 각 구성요소는 자기 라이선스를 따르고, 원문이 이 표보다 우선한다. 표는 2026-12-02 main `76c9d9e` 의 리포 파일을 기준으로 적었다. 2026-12-03 에 더해진 3D 실험 결과(합성 쌍둥이 보정 · 3DDogs 디퓨전)로 새로 들어온 이미지는 `generation/experiments/2026-11-02_animallift-refine-eval/per-experiment/10_3ddogs/images/c3_scatter.jpg` 하나다. 이 그림은 12-02 에 들어온 `refine_scatter.jpg` 처럼 3DDogs(Surrey, 비상업 연구용 · 재배포 금지) 마커 정답을 표준화한 값과 예측을 팀이 그린 산점도이고, 3DDogs 사진과 개별 정답 값 파일은 리포에 없다(1절 표 `per-experiment/*/images/` 줄, 정리본 '데이터 출처 · 라이선스').

## 1. 리포에 함께 들어 있는 것

| 경로 | 구성요소 | 출처 | 라이선스 |
|---|---|---|---|
| `unity/Assets/Plugins/NativeGallery/` | Native Gallery for Android & iOS v1.9.5 (Süleyman Yasir KULA) | <https://github.com/yasirkula/UnityNativeGallery> | MIT — 전문은 아래 4절 |
| `unity/Assets/Beside/UI/Resources/BesideUI/Fonts/NotoSansKR-*.ttf` | Noto Sans KR Regular·Bold(한글·영문·기호만 남긴 부분 글꼴) | 같은 폴더 [OFL.txt](unity/Assets/Beside/UI/Resources/BesideUI/Fonts/OFL.txt): Copyright 2014-2021 Adobe, Reserved Font Name 'Source' | SIL Open Font License 1.1 |
| `unity/Assets/MobileARTemplateAssets/UI/Fonts/Inter-Regular*` | Inter | 같은 폴더 [OFL.txt](unity/Assets/MobileARTemplateAssets/UI/Fonts/OFL.txt): Copyright (c) 2016-2019 The Inter Project Authors | SIL Open Font License 1.1 |
| `unity/Assets/TextMesh Pro/Fonts/`, `unity/Assets/TextMesh Pro/Resources/Fonts & Materials/LiberationSans*` | Liberation Sans | [LiberationSans - OFL.txt](<unity/Assets/TextMesh Pro/Fonts/LiberationSans - OFL.txt>): Google Corporation 2010, Red Hat, Inc. 2012 | SIL Open Font License 1.1 |
| `unity/Assets/TextMesh Pro/` (위 글꼴 밖) | TextMesh Pro Essential Resources | Unity Technologies, 패키지 `com.unity.ugui` | Unity Companion License |
| `unity/Assets/Samples/XR Interaction Toolkit/3.5.1/` | XR Interaction Toolkit 샘플 `Starter Assets`, `AR Starter Assets` | Unity Technologies, 패키지 `com.unity.xr.interaction.toolkit` | Unity Companion License |
| `unity/Assets/MobileARTemplateAssets/` | Unity AR Mobile 템플릿 에셋(URP). 단 `Models/`(`Dog_Fur_Mat.mat`, `dog_hair_*.png`)와 `Prefabs/RuntimeShell.prefab`·`Prefabs/besideObj.prefab` 은 팀이 더한 것이다 | Unity Technologies | Unity Companion License |
| `unity/Assets/Beside/Pet/Resources/BesideSounds/bark.wav` | "Barking dog #2"(BigSoundBank ID 2954)에서 짖는 소리 한 번을 잘라 편집 | <https://bigsoundbank.com/barking-dog-2-s2954.html>, 편집 내용은 [SOURCES.txt](unity/Assets/Beside/Pet/Resources/BesideSounds/SOURCES.txt) | CC0 |
| `backend/src/test/resources/photos/*.jpg` (6장) | Wikimedia Commons 사진 6장(전처리 시험용, 다시 저장해 메타데이터 없음) | 원본 페이지·작성자는 [SOURCES.md](backend/src/test/resources/photos/SOURCES.md) | CC0 1.0 |
| `generation/experiments/2026-11-26_exp-04/compare-front.png`, `compare-side.png` | 입력 사진 칸에 줄여 실은 Wikimedia Commons 사진 2장: `madsen_1`(Kent Madsen), `taro_2`(Taro the Shiba Inu (Flickr)). 나머지 칸은 팀이 만든 3D 렌더 | 원본 링크는 [exp-04 기록](generation/experiments/2026-11-26_exp-04_ab-input-texture.md) 4.3.1절 '렌더 비교', 사진 목록은 [photos.csv](generation/experiments/2026-11-26_exp-04/photos.csv) | `madsen_1` CC0 1.0, `taro_2` CC BY 2.0 |
| `generation/experiments/2026-11-02_animallift-refine-eval/per-experiment/*/images/` | 3D 결과 고치기 실험의 대표 이미지 | Oxford-IIIT Pet, CoP3D(Meta). `10_3ddogs/images/` 산점도 2장은 3DDogs 마커 값(표준화)으로 그린 그래프. 나머지는 팀이 그린 그래프 — [정리본](generation/experiments/2026-11-02_animallift-refine-eval.md) '데이터 출처 · 라이선스' | Oxford-IIIT Pet 사진에서 나온 것 CC BY-SA 4.0, CoP3D 사진에서 나온 것 CC BY-NC 4.0 |
| `unity/Assets/Models/n02085782_186 (1)_*` | AnimalLift 시험 출력 1건(SMAL 파생) | Stanford Dogs 이미지 → AnimalLift → SMAL 모델 — 아래 3절 | 연구·비상업 조건 — 아래 3절 |

TextMesh Pro 와 XR Interaction Toolkit 샘플의 라이선스는 Unity Package Manager 가 받은 패키지의 `LICENSE.md`(`com.unity.ugui`, `com.unity.xr.interaction.toolkit`)로 확인했다(2026-12-02). 패키지 자체는 리포에 없고 `unity/Packages/manifest.json` 으로 받는다. AR Mobile 템플릿은 라이선스 파일이 리포에도 패키지 캐시에도 없어, Unity 가 패키지·샘플에 쓰는 Unity Companion License 로 적었다.

## 2. 실행 때 내려받는 것 (리포에 없음)

| 구성요소 | 쓰는 곳 | 출처 | 라이선스 |
|---|---|---|---|
| `yolox_s.onnx` (YOLOX-S) | 대표 사진 검사(개·고양이 감지) | Megvii-BaseDetection/YOLOX 릴리스 0.1.1rc0 | Apache-2.0 — [backend/models/README.md](backend/models/README.md) |
| `u2net.onnx` (U2Net) | 배경 제거 | danielgatis/rembg 릴리스 v0.0.0 | U-2-Net 은 Apache-2.0, rembg 는 MIT — [backend/models/README.md](backend/models/README.md) |
| AnimalLift 코드(커밋 `5d364cf`) | GPU Pod 추론 서비스 | <https://github.com/Chuny1/AnimalLift> | 원본 리포에 라이선스 파일이 없다. 학습·연구 목적 사용은 저자 안내를 따르고, 결과물·가중치를 공개 배포하기 전에 확인한다 — [ANIMALLIFT_SETUP.md](generation/inference_service/ANIMALLIFT_SETUP.md) |
| AnimalLift 체크포인트 `latest.pt` | GPU Pod 추론 서비스 | Hugging Face `Chunyi99/AnimalLift` | CC BY-NC 2.0(라이선스 태그) — [ANIMALLIFT_SETUP.md](generation/inference_service/ANIMALLIFT_SETUP.md) |
| SD VAE `stabilityai/sd-vae-ft-mse`, DINOv2 `timm/vit_small_patch14_dinov2.lvd142m` | AnimalLift 첫 로드 때 Hugging Face 캐시로 받음 | Hugging Face | 리포에 기록 없음 **[계획]** — 각 모델 카드의 라이선스를 확인해 이 표에 적는다 |
| 리깅 템플릿(리깅된 SMAL 템플릿 GLB) | GPU Pod 자동 리깅(`BESIDE_RIG_TEMPLATE`) | 리포 밖에 둔다 — [generation/tools/README.md](generation/tools/README.md) | SMAL 파생, 학술용 라이선스라 커밋하지 않는다 |
| Unity 패키지(`unity/Packages/manifest.json`) | Unity 앱 | Unity Package Manager | 각 패키지의 `LICENSE.md` 를 따른다(AR Foundation·ARCore XR Plugin·XR Interaction Toolkit·uGUI·Newtonsoft Json 은 Unity Companion License, glTFast 는 Apache-2.0) |
| backend 의 Gradle 의존성, `requirements.txt` 의 Python 패키지 | 빌드·실행 | Maven Central, PyPI | 각 패키지의 라이선스를 따른다 |

## 3. 알려진 예외: SMAL 파생 AnimalLift 시험 출력

| 항목 | 내용 |
|---|---|
| 파일 | `unity/Assets/Models/n02085782_186 (1)_mesh.obj`(660,876 B), `_uv.png`(1,272,650 B), `_hair.npz`(14,698,928 B), `_hair.png`(166,429 B)와 각 `.meta`. 2026-10-14 PR #1(`e0e1c2b`)로 들어왔다 |
| 출처 | Stanford Dogs 데이터셋 이미지 `n02085782_186` → AnimalLift 추론 → SMAL 모델 위상의 메시(정점 3,889, 면 7,774), UV 텍스처, 털 지도 |
| 쓰는 곳 | `_uv.png` 는 `unity/Assets/Models/Dog_Mat.mat`·`unity/Assets/MobileARTemplateAssets/Models/Dog_Fur_Mat.mat` 이, `_mesh.obj` 는 `besideObj.prefab` 이 참조한다. `_hair.npz`·`_hair.png` 를 참조하는 에셋은 없다. 변환기 확인에도 썼다([generation/tools/README.md](generation/tools/README.md), [GLB_SPEC.md](docs/asset/GLB_SPEC.md)) |
| 조건 | 연구·교육 목적의 비상업적 이용만 한다. 상업적 이용이나 재배포 허락은 없다. SMAL 은 학술용 라이선스([unity/CLAUDE.md](unity/CLAUDE.md)), AnimalLift 체크포인트는 CC BY-NC 2.0 이다 |
| 리포 규칙과의 관계 | 'SMAL 파생 데이터는 커밋하지 않는다'([unity/CLAUDE.md](unity/CLAUDE.md)) 규칙의 알려진 예외다. 2026-12-02 결정으로 리포에 남기고 이 고지에 출처와 조건을 적는다 |

## 4. NativeGallery 라이선스 전문

`unity/Assets/Plugins/NativeGallery/` 의 원본 리포 [LICENSE.txt](https://github.com/yasirkula/UnityNativeGallery/blob/master/LICENSE.txt)(master, 2026-12-02 확인)를 그대로 옮긴다.

```text
MIT License

Copyright (c) 2017 Süleyman Yasir KULA

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 5. 출처를 아직 적지 않은 것 [계획]

아래 파일은 리포에 출처·라이선스 기록이 없다. 만든 팀원이 출처를 확인해 1절 표에 옮긴다.

| 경로 | 내용 | 아는 것 |
|---|---|---|
| `unity/Assets/Beside/UI/Resources/BesideUI/Examples/example_1~3.jpg` | 홈 '좋은 사진 예시' 사진 3장(512px) | 2026-11-22 `88f3ca4` 로 들어옴. 2026-11-28 부터 앱은 쓰지 않고 웹 미리보기(`unity/docs/ui-preview`)만 읽는다([unity/CHANGELOG.md](unity/CHANGELOG.md)) |
| `unity/Assets/Beside/UI/Resources/BesideUI/Icons/*.png` | 흰색 선 아이콘 14개(128px)와 홈 예시 그림 `dog_*` 3장 | 2026-11-22 `88f3ca4`, 2026-11-28 `d6b2eec` 로 들어옴 |
| `unity/Assets/MobileARTemplateAssets/Models/dog_hair_flow.png`, `dog_hair_length.png` | 털 결·길이 맵(팀 에셋, `Dog_Fur_Mat` 이 씀) | 만든 방법 기록 없음 |
| `unity/Assets/Beside/AppIcon/AppIcon_Source.png` | 앱 아이콘 원본 한 장(배경·그림은 여기서 나눔) | 2026-11-28 `d6b2eec`([unity/CHANGELOG.md](unity/CHANGELOG.md) 2026-11-28) |
