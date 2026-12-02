# AnimalLift 보정 파이프라인 (animallift_Refine) — 작업 노트

2026-11-02. 코드는 사용자 PC `바탕 화면\animallift_Refine\`에 직접 설치됨 (AnimalLift-main 옆).

## 무엇
AnimalLift(Chuny1/AnimalLift, SIGGRAPH Asia 2026)가 사진 한 장에서 만든 메시·텍스처·털을
그 사진에 다시 맞춰서 틀린 부분(예: 귀가 짧음)을 고치고, 같은 카메라·자세로 렌더해 비교하는 도구.

## 사용 (사용자 PC)
```
setup.bat                                   # 1회
python refine_pipeline.py --image "C:\사진\dog.jpg" --name dog
```
→ `work\fits\dog\compare.png`(사진|렌더|겹침), `before_after.png`, `refine_metrics.json`, `outputs\dog_refined\`(Blender용)
- 관절점: SuperAnimal(DeepLabCut) 자동, 실패 시 클릭 창(`--keypoints manual`)
- 텍스처: SD VAE 자동 다운로드(인터넷 1회 필요)

## 확인된 사실
- AnimalLift 템플릿 = 3889 정점 = SMAL 토폴로지. 출력은 OBJ + UV 텍스처 + hair NPZ뿐 (뼈대·포즈·카메라 없음).
- `assets/part_masks` UV 마스크로 부위 라벨 → 자동 22관절 뼈대·관절점 대응표 (손 작업 없음).
- 텍스처 헤드는 이미지만 조건 → 메시 수정 후 재생성 불필요; 사진 색 투영/블렌딩으로 처리.
- DINOv2 가중치는 체크포인트에 포함 → 인터넷 없이 추론 가능 (`scripts/run_animallift_cpu.py`). CPU에서 메시·털 4초, 텍스처 잠재변수 2분.

## 결과
- 합성 테스트(귀 1.7배): IoU 0.943→0.954, 귀 끝 오차 3.5%→2.2%/1.1%, 몸통 변형 없음.
- 실제 사진 my_dog(누운 자세): 귀 잔차 8.2px→2.1px, IoU 0.80→0.84. 다리는 자동 뼈대 한계.
- 실제 사진 진돗개(서 있는 3/4): IoU 0.87→0.89, 꼬리·다리·머리 방향 재현. 텍스처는 VAE 없어 미생성.

## 다음 할 일 / 한계
- 포즈·카메라를 직접 회귀하는 학습 모델(AniMer, BITE, SAM 3D Animal) 연동은 미구현 — 현재는 관절점 검출(학습 모델) + 최적화.
- 누운 자세의 다리, 깊이 방향 모호성, 털 두께(`--fur_erode_px`).
