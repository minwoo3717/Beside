# 다음 실험 계획 (2026-11-18 확정, 11-19 조건 실행·데이터 확정 규칙 추가)

## 조건 (2×2)
| | 보정 없음 | 보정 있음 (원본 사진에 맞춤, po_base 고정) |
|---|---|---|
| 원본 사진 → AnimalLift | 1 (기준선) | 2 |
| 디퓨전 표준 자세 이미지 → AnimalLift | 3 | 4 |

- 디퓨전 이미지는 AnimalLift 입력으로만 사용. 4번 보정은 원본 사진의 윤곽·관절점에 맞춤.
- 디퓨전 설정(모델·프롬프트·시드)은 모든 사진에 동일, 골라 쓰기 금지.
- 작업 위치: Google Drive 캡스톤1 (기존 폴더는 수정하지 않고 새 폴더에 결과 저장).
- 실험 성격: **털 영향을 뺀 통제 실험** — 털 짧은 개 모델만, 털 가닥 없이 렌더. "털 없이 각 방법이 메시를 정답에 얼마나 가깝게 고치나"를 본다. 보정은 모양만 바꾸므로 모양을 재는 것이 맞는 측정. 실제 사진 성능·텍스처/털 품질은 말할 수 없음.
- 데이터 결정 (2026-11-19): Objaverse 합성 세트로 확정, 30마리(180장). 문의 없이 받을 수 있는 실제 개 메시+사진 데이터는 없음 (RGBT-Dog 11마리 메시는 공개 주소 없음).
- 3D 정답 측정은 유지 (11-19 사용자 질문 "3D mesh 측정 하지 말까?" → 유지 권고): 3D 정답 없는 외형 지표는 "입력과 비슷해 보이나"만 재고, 보정은 텍스처를 안 바꿔 차이가 작으며, 실루엣은 보정이 직접 맞추므로 순환. 위험은 처음 돌리는 코드 → 2~3마리 → 5마리 끝까지 → 30마리 순서로 키움. 5마리 단계에서 막혀 시간 안에 안 되면 그때 외형 지표만으로 전환.

## 평가 데이터 확정 규칙 (2026-11-19 오전, 결과 보기 전에 정함)
- 후보: find_dogs 자동 점수(스캔 2 + 털 짧은 품종 1 + 면 수 적정 1) 상위 40개. 갤러리에서 EXCLUDE(만화풍·털 긴 개·받침대·목줄·개 아님).
- 정답 변환 후 빼는 것: 변환 실패, 변환 오차(chamfer_l1) > 중앙값 × 3, 확인 그림(gt_check.png, 자세 3개)에서 깨진 것(BROKEN).
- 남은 것 중 **자동 점수 순서로 앞 30마리** (오차 작은 순으로 고르지 않음: SMAL에 가까운 개만 남아 SMAL 기반 보정에 유리해지므로). 규칙·제외 목록은 final_rule.json.
- 입력 180장 전체 그림(inputs_sheet.jpg) 확인 후 동결: dataset.json에 정답·입력 해시, 라이선스, 저작자, URL, 변환 오차 기록. 이후 바꾸지 않음.
- 제안(미적용): AnimalLift HF 데이터셋 manifest.json의 원래 이름과 최종 30마리를 대조해 AnimalLift가 학습 때 본 모델을 제외.

## 정답 후보로 검토 후 제외한 데이터 (2026-11-19)
- Animal3D: 실제 사진 3,379장 + 마스크·관절점 26개 + SMAL 파라미터. 정답이 SMAL 맞춤값이라 귀 모양 표현 불가, 같은 마스크·관절점에 맞춘 것이라 보정과 순환. 쓴다면 실제 사진 보조 실험(외형 지표, 실루엣 IoU 제외)으로만, 본 실험 뒤 선택.
- AnimalLift HF 데이터셋(296GB, 메시·텍스처·털·입력 이미지, CC BY-NC-ND): AnimalLift 학습 데이터라 기준선이 과대평가됨, 시험 분할·품종 정보 없음, ND라 변형 렌더 공개 불가. 겹침 확인·코드 시험용으로만.

## 조건 실행 (2026-11-19, `run_conditions.ipynb` + `run_conditions.py`)
- 기존 pipeline 코드를 그대로 호출 (Drive 원본은 읽기만, Colab 로컬 사본): `refine_pipeline.py`(전처리 → AnimalLift → 관절점 → AniMer 자세·카메라), `scripts/run_experiment.py --config configs/eval_po_base.yaml`(보정), c3는 `prep_animallift_input.py` + `run_animallift_cpu.py`.
- 이름: 원본 `<sid>`, 디퓨전 `<sid>__dif`. c4는 `<sid>__dif`에 원본 입력의 마스크·관절점을 복사하고, 디퓨전 메시로 원본 입력에 자세·카메라부터 다시 맞춘 뒤 같은 보정.
- 입력 렌더(투명 배경)는 흰 배경 RGB + 알파 마스크로 바꿔 넣음. 디퓨전 이미지는 rembg.
- **보정 설정 = po_base + `erode: none`** (털 없는 렌더라서; 결과 보기 전에 정함). `ERODE='part'`로 두면 po_base 그대로.
- 일정 단축(fast) 끔, compare 렌더 생략, AnimalLift 시드 42. 관절점: SuperAnimal 설치되면 사용, 아니면 없이 — 모든 샘플 같게. 설정은 `eval_data/cond_work/settings.json`에 기록, 다른 설정으로 이어 돌리면 멈춤.
- 결과: `eval_data/results/<조건>/<sid>/mesh.obj + mesh.mtl + texture.png`. 중간 결과 `eval_data/cond_pipeline/`, 상태·로그·시간 `cond_work/`.
- 시범 5마리(30장) → 관문 B(c1 CD-L1·그림만, 조건 비교는 전체 뒤 한 번) · 관문 C(시간, WORKERS만 조절) → 전체.
- 모의 pipeline으로 흐름 확인. 실제 pipeline의 Colab 실행은 미검증.

## 실행 환경 (2026-11-19)
- GPU: 계정 B Colab Pro+ (A100). 계정 A는 Drive(400GB) 저장용.
- rclone으로 계정 A Drive 연결 (`driveA`, 토큰은 계정 B Colab 보안 비밀 `RCLONE_DRIVE_A_TOKEN`). rclone 공용 client_id 2026년 중 중단 예정 → 끊기면 자기 client_id.
- 디퓨전 모델(57.7GB)은 세션마다 Hugging Face에서 받음 (약 3분). L4(22GB)면 메모리 부족 → A100.

## 디퓨전 표준 자세 (2026-11-19)
- Qwen-Image-Edit-2511 (Apache 2.0), 설정 v1 (40스텝, true_cfg 4.0, 시드 0, 한 장만). 실제 사진 10장 평균 54초/장 → 180장 약 2.7시간. **v1로 진행 결정**.
- 10장은 설정 고르기용이라 평가에 안 씀. 평가 입력 180장에 같은 설정, 실패도 포함. `diffusion_pilot.ipynb` 8번: 10장마다 저장 → `eval_data/diffusion/v1/`.
- CLIP은 transformers `openai/clip-vit-base-patch32`.

## 지표 (2026-11-18 최종)
| 지표 | 무엇과 비교 | 렌더 | 역할 |
|---|---|---|---|
| CD-L1 (몸 전체) | 정답 메시 | — | **주 지표** (논문 비교, AnimalLift 0.098) |
| 실루엣 IoU | 정답의 6방향 렌더 | 회색 | 보조 |
| LPIPS | 정답의 6방향 렌더 | 회색, 부드러운 음영 | 보조 |
| MV-CLIP | 정답의 6방향 렌더, 같은 방향끼리 | 텍스처 | 보조 (논문 방식은 참고로 저장) |
- 귀 CD-L1은 사용하지 않음. "좋아졌다"는 CD-L1로만.
- 개마다 6장 평균 → 개 단위 쌍 부트스트랩. 네 조건 모두 있는 입력만 비교. 자세별로도 보고.
- 변환 오차(약 0.005)는 절댓값 비교 때 바닥값.

## 구현 (Drive 캡스톤1/캡스톤1/eval)
- 코드: metrics.py, gt_convert.py, repose.py, make_poses.py, blender_render.py, find_dogs.py(저작자 기록), package_results.py, evaluate.py, smal_rig.py + assets, run_eval.ipynb(rclone, 확정 규칙·확인 그림·동결), diffusion_edit.py, diffusion_pilot.ipynb, run_conditions.py, run_conditions.ipynb, README.md.
- 순서: run_eval 1\~3(정답·입력, 확정·동결) → diffusion_pilot 8 → run_conditions(시범 → 전체) → run_eval 5\~6(평가).
- 정답 = 원래 공개 모델을 기본 자세로 푼 것(repose, 텍스처 유지). 자세 맞출 때 귀·입 관절 고정.
- 입력 자세: Dog_07 서 있음, Dog_09 앉음, Dog_05 누움의 SMAL 자세, 루트·귀·입 관절 0. 렌더: 털 가닥 없이, 평가 512px 6방향, 입력 1024px front34·side.

## 코드 검증 기록
- test_metrics.py 통과. test_gt_convert.py: 귀 복원, 몸 전체 0.0049 = 변환 바닥값 (판정식은 결과를 본 뒤 고침, 기록).
- Blender 렌더, 정답 변환 GPU 실행, evaluate.py 전체, pipeline Colab 실행은 미검증. diffusion_pilot은 Colab A100에서 실행 완료.

## 한계
- 정답은 공개 3D 모델, 입력은 털 없는 렌더 → 실제 사진 검증 아님. 렌더 입력은 보정이 실제보다 쉬움. AnimalLift가 털 없는 입력을 낯설어할 수 있음(관문 B). Objaverse와 AnimalLift 학습 데이터 겹침 가능성(manifest 대조 전까지 미확인). 자세 3개뿐, LBS로 자세 입힌 아티팩트 가능.

## AnimalLift 논문 평가 방식 (참고)
- 합성: 품종 단위 held-out, CD-L1(similarity ICP + 단위 바운딩 박스), L1-Hair.
- 표 1 (합성 CD-L1 / 실제 LPIPS / 실제 MV-CLIP): AnimalLift 0.098 / 0.535 / 0.890, BITE 0.109 / 0.629 / 0.799, AniMer 0.113 / 0.630 / 0.777, Hunyuan-3D 2.1 0.103 / 0.641 / 0.882, Trellis 2 0.109 / 0.604 / 0.848, Fauna-3D 0.111 / 0.639 / 0.757.
