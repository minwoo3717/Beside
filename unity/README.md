# unity — Beside Android AR 클라이언트 (Unity 트랙)

Unity 트랙의 소스 폴더다. **실행 가능한 Unity 프로젝트**로, `Assets/`, `Packages/`, `ProjectSettings/` 가 올라가 있다. Unity 가 생성하는 폴더(`Library/`, `Temp/`, `Logs/`, `obj/`)는 `.gitignore` 로 제외되며 프로젝트를 열면 자동으로 다시 만들어진다. 규칙과 명령 요약은 [CLAUDE.md](CLAUDE.md). 문서(`docs/`)·앱 실험 기록(`experiments/`)·`CHANGELOG.md` 도 `unity/` 에 두지만 `Assets/`·`Packages/` 밖이라 Unity 가 가져오지 않는다.

```text
unity/
├─ CLAUDE.md
├─ README.md
├─ CHANGELOG.md                # Unity 트랙 날짜별 변경
├─ docs/
│  ├─ FUR_RENDERING.md         # 털 방식·구조·설정값·한계
│  └─ ui-preview/              # 디자인 UI 웹 재현 (serve.py·index.html·app.js·style.css)
├─ experiments/                # 앱 쪽 실험 기록 (털 렌더링 성능 등)
├─ Packages/                   # manifest.json (설치 패키지 목록)
├─ ProjectSettings/            # Android 빌드 설정, XR 설정, Define Symbols
└─ Assets/
   ├─ Scenes/SampleScene.unity # 앱 씬은 이것 하나(빌드 목록도 이것 하나). 다른 .unity 3개는 템플릿·샘플 씬
   ├─ MobileARTemplateAssets/  # Unity AR Mobile 템플릿(ObjectSpawner, 메뉴, 코칭 UI). 팀 에셋이 섞여 있다(아래 '외부·팀 경계')
   ├─ Samples/XR Interaction Toolkit/3.5.1/  # XRI 샘플(Starter Assets·AR Starter Assets). 폴더 이름은 3.5.1, 설치 패키지는 3.6.0
   ├─ Plugins/NativeGallery/   # 갤러리 선택 플러그인 (unitypackage 로 설치)
   ├─ Models/                  # Dog_Mat(로더 기본 머티리얼) + SMAL 파생 시험 샘플 n02085782_186 (1)_*(아래 '외부·팀 경계')
   └─ Beside/
      ├─ AppIcon/                 # Android 적응형 앱 아이콘 (2026-11-28)
      ├─ Editor/BesideBuild.cs    # 시연 APK 빌드 (메뉴 Beside > Build Demo APK, 아래 '시연 APK')
      ├─ Api/
      │  ├─ ApiV1Routes.cs        # 경로 상수와 URL 빌더 (= docs/api/openapi.yaml)
      │  ├─ ApiEnums.cs           # JobStatus / AssetVariant + Unknown 처리
      │  ├─ JobResponse.cs        # JobResponse, Timings, AssetInfo, JobError, UploadedFile
      │  ├─ ApiResponses.cs       # JobCreatedResponse, JobListResponse, ErrorResponse, HealthResponse
      │  ├─ BesideApiClient.cs    # UnityWebRequest 경계: 업로드·조회·다운로드·retry·healthz
      │  └─ ErrorMessages.cs      # error.code → 사용자 문구, 재시도 가능 여부 (= ERROR_CODES.md)
      ├─ Job/JobManager.cs        # 업로드 → 폴링 → 캐시/다운로드 → 로드 수명주기, 복원, retry, 측정, 서버 주소 변경
      ├─ Library/ModelLibrary.cs  # 저장한 강아지 (최대 5마리, persistentDataPath/library)
      ├─ Loader/
      │  ├─ RuntimeModelLoader.cs # glTFast 로드, 정면·크기·바닥·콜라이더 보정, 머티리얼 교체, 스포너 등록,
      │  │                        #   GLB 속 털 맵 읽기(extras.beside), 그림자 바닥면, 털 붙이기
      │  ├─ ShellFur.shader       # 쉘 털 v2 (Custom/ShellFur): 털 결 방향, 노이즈 털 자리, 털 하이라이트, alpha-to-coverage
      │  ├─ ShellFurRenderer.cs   # 쉘 털 그리기, 화면 차지율에 따른 쉘 수 자동 조절, 스프링 물리
      │  ├─ FurNoise.cs           # 털 자리 노이즈 텍스처(256², 밉맵) 생성
      │  └─ ShadowCatcher.shader  # 그림자만 보이는 투명 바닥면 (+ ShadowCatcher_Mat)
      ├─ Pet/
      │  ├─ PetAnimationPlayer.cs # 리깅 GLB 의 클립 재생 (Idle/Walk/Sit/TailWag/HeadTilt, Rest 레이어)
      │  ├─ PetWalker.cs          # 탭한 바닥으로 걸어가기 (Walk 클립 + 루트 이동, 보폭 속도 재기, 실행 중 스스로 생김)
      │  ├─ PetWalkGate.cs        # 걷기를 막는 쪽 모음 (엎드리기·상호작용·FurLab)
      │  ├─ PetLiePose.cs         # 엎드린 자세·중간 자세 뼈 회전 (로더가 Lie·LieMid·Sit 클립으로 만듦)
      │  ├─ Behaviour/            # 실행 중 스스로 붙는 행동: PetLookAt(고개 따라보기)·PetRest(엎드리기)·
      │  │                        #   PetInteractions(상호작용 버튼)·PetMouth(짖기)·PetRig·PetBehaviours
      │  └─ Resources/BesideSounds/ # bark.wav (CC0, 출처 SOURCES.txt)
      ├─ Metrics/
      │  ├─ MetricsRecorder.cs    # metrics.csv 기록, 구간별 JSON 로그, FPS·메모리 샘플링
      │  ├─ ProductEvents.cs      # 제품 이벤트 (POST /api/v1/events, events.jsonl 오프라인 보관, 실행 중 스스로 생김)
      │  ├─ AppErrorReporter.cs   # 앱 오류를 sig(해시)로 app_error 이벤트에 (메시지 원문은 보내지 않음)
      │  └─ FpsOverlay.cs         # 화면 FPS 표시 (세 손가락 탭으로 켜고 끔)
      ├─ FurLab/                  # 털 성능 측정 전용 (가닥·핀 털, 측정 패널, 결과 공유, 자세 굽기 공유 FurPose). 사용법은 FurLab/README.md
      ├─ AR/
      │  ├─ ARGuidance.cs         # 카메라 권한·AR 미지원·바닥 미인식 안내
      │  ├─ CenterPlacer.cs       # 화면 중앙 배치 (바닥만)
      │  ├─ SpawnLimiter.cs       # 배치 개수 제한(기본 1, 추가 터치 무시), 벽·천장 배치 차단
      │  ├─ PlaneVisibility.cs    # 모델 배치 후 바닥 점 숨김
      │  └─ PlaneScanGate.cs      # AR 화면에서만 바닥 인식 (진입 시 세션 리셋)
      └─ UI/
         ├─ MainUIController.cs   # 기본 UI (테스트용 Canvas)
         ├─ UiKit.cs              # uGUI 위젯 빌더
         ├─ PhotoPicker.cs        # NativeGallery 선택 / 에디터 경로 / 화면 캡처 대체
         ├─ ModelPreview.cs       # 배치 전 3D 미리보기 (RenderTexture)
         ├─ Resources/BesideUI/   # Fonts(Noto Sans KR, OFL)·Icons(선 아이콘, 홈 예시 그림 dog_*)·Examples(사진 3장, 웹 미리보기만 씀)
         └─ Designed/
            ├─ DesignKit.cs       # 디자인 토큰, 둥근 위젯
            ├─ LongPress.cs       # 버튼 길게 누르기(0.5 s) → 설명
            └─ DesignedUIController.cs # 시안 적용 UI: 홈·사진 확인·만드는 중·미리보기·AR·실패·서버 설정
```

## 외부·팀 경계

팀 코드는 `Assets/Beside/` 다. `Samples/`(XR Interaction Toolkit 샘플)·`MobileARTemplateAssets/`(Unity AR Mobile 템플릿)·`TextMesh Pro/`·`Plugins/`(NativeGallery) 는 Unity 템플릿·패키지 샘플·외부 플러그인을 가져온 것이다. 예외로 `MobileARTemplateAssets/Models/`(`Dog_Fur_Mat`·`dog_hair_length`·`dog_hair_flow`)와 `MobileARTemplateAssets/Prefabs/` 의 `RuntimeShell`·`besideObj` 는 팀 에셋이다(씬이 `RuntimeShell`·`Dog_Fur_Mat`·두 털 맵을 참조한다). 외부 구성요소의 출처·라이선스는 루트 [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

`Assets/Models/n02085782_186 (1)_*`(메시 `mesh.obj`·텍스처 `uv.png`·털 데이터 `hair.npz`·`hair.png`)는 Stanford Dogs 사진으로 AnimalLift 가 만든 SMAL 파생 시험 샘플이다(2026-10-14 PR #1 `e0e1c2b`). [CLAUDE.md](CLAUDE.md) 의 'SMAL 파생 데이터는 커밋하지 않는다' 규칙의 알려진 예외로 남겨 둔다(2026-12-02 결정). 앱 씬이 쓰는 것은 `uv.png` 뿐이다(`Dog_Mat`·`Dog_Fur_Mat` 의 `_BaseMap`). `mesh.obj` 는 씬에서 참조하지 않는 `besideObj.prefab` 만 쓰고, `hair.npz`·`hair.png` 는 참조가 없다(2026-12-02 `.meta` GUID 검색). 출처(Stanford Dogs 사진 → AnimalLift → SMAL 모델)와 연구·비상업 조건은 [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).

## 상태

- **[구현됨]** 계약 DTO (`Assets/Beside/Api/*.cs`): [openapi.yaml](../docs/api/openapi.yaml) v1 과 필드 이름 1:1. 알 수 없는 `status`/`variant` 는 `Unknown`.
- **[구현됨]** API 클라이언트: multipart 업로드(`Idempotency-Key`, `X-Request-Id`), 상태 조회, `DownloadHandlerFile` 다운로드, `POST /retry`, `healthz`, `ErrorResponse` 봉투 파싱.
- **[구현됨]** JobManager: 업로드 → 2초 폴링 → `persistentDataPath/models/{jobId}-base.glb` 캐시 확인 → 다운로드 → GLB 매직 검증 → glTFast 로드 → ObjectSpawner 0번 칸 교체. 앱 재실행 시 저장된 jobId 로 복원, 서버 실패는 `/retry`, 앱 실패는 재실행, 업로드 실패는 같은 사진을 같은 `Idempotency-Key` 로 다시 보낸다. 생성 중 취소하면 로드 중이던 모델은 등록하지 않고 버린다. **서버 주소를 앱에서 바꿔 저장**(`SetBaseUrl`, PlayerPrefs).
- **[구현됨]** 런타임 로더: 정면 보정(`modelFacing`, 머리 → +Z), 최장 축 0.6 m 정규화(기본), 발바닥 원점, BoxCollider, glTFast 머티리얼 → URP/Lit 교체(빌드 셰이더 누락 방지), 쉘 털 v2·그림자 바닥면(아래 쉘 털 v2 줄). 새 모델이 0번 칸을 바꾸면 이전 모델(템플릿·import·머티리얼·털 지도)을 해제한다(배치된 복사본이 남아 있으면 둔다).
- **[검증됨]** 쉘 털 v2·그림자 바닥면(브랜치 `Unity` 4e6f190, 2026-11-21 main 에 옮김. 기기 기록은 이 줄 끝): 그림자 바닥면은 배치 뒤 바닥 점을 숨겨도 펫 아래 그림자를 남긴다(템플릿 아래 Quad, `ShadowCatcher_Mat`, 콜라이더 없음). 쉘 털 v2 는 GLB 털 맵(`extras.beside`)으로 그 개의 털을 그린다. GLB 에 TANGENT 가 있으면 털이 결 방향으로 눕는다 — **main 의 변환기 GLB 에는 TANGENT 가 없어 지금은 털 결을 끄고 법선 쪽으로 세운다**([docs/FUR_RENDERING.md](docs/FUR_RENDERING.md) §1). 펫이 화면의 20%→60% 를 차지하면 쉘을 20겹→10겹으로 줄인다. 리깅 메시는 프레임당 한 번 `BakeMesh` 해 공유하고(`FurPose`), 크기 1 행렬 + `_FurUnitScale` 로 그려 리깅 모델 털이 약 0.36배로 작게 그려지던 문제를 고쳤다. 지워진 모델의 굽기 메시는 `OnDestroy` 에서 해제한다. main 에 옮긴 뒤의 기기 기록: 2026-11-27 SM-S947N 기기 확인 피드백으로 미리보기 털·TANGENT 없는 GLB 의 빗질·이음매 털 길이·그림자 해상도를 고쳤다(로컬 복사본에서 확인한 뒤 옮긴 코드는 컴파일만 다시 확인, [CHANGELOG.md](CHANGELOG.md) 2026-11-27). 같은 날 운영 서버가 만든 모델의 털을 SM-S947N 에서 보고 코·눈 털을 서버 설정 `BESIDE_HAIR_META` 로 고친 뒤 다시 확인했다(2026-11-28 KST 보고, [기록](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) '털 설정'). 그림자 바닥면 크기·가장자리 흐림은 2026-11-30 기기에서 맞췄다(CHANGELOG 2026-12-01). 그 전 기기 확인은 연구용 프로젝트에서 브랜치 코드로 했다(아래 연구용 프로젝트 줄). 쉘 수 자동 조절의 FPS 를 main 코드로 기기에서 잰 기록은 없다 [계획].
- **[미검증]** 털 측정 도구 FurLab(측정 전용. main 에 합친 코드는 컴파일만 확인했고, 아래 [실험 결과] 는 연구용 프로젝트에서 브랜치 코드로 잰 것): 털 방식(없음·노멀맵·쉘·핀·가닥)과 최적화 조건을 바꿔 가며 펫 1마리당 GPU 시간(msPerPet)을 잰다. 네 손가락 탭(에디터 F9)으로 패널을 연다. FPS 표시(`FpsOverlay`)는 세 손가락 탭.
- **[구현됨]** 리깅 GLB 애니메이션: glTFast 레거시 Animation 으로 클립 재생, AR 화면 "상호작용" 버튼(2026-12-01, 아래 [검증됨] 줄 — 그 전의 동작 칩 다섯 개를 바꿈). 에디터 단축키 1~5.
- **[검증됨]** 탭한 곳으로 걸어가기(`PetWalker`, 2026-11-30. 2026-12-01 기기에서 '이동'을 켜고 바닥 탭으로 걸어가기 확인. 거절 안내 같은 세부 경우는 아래 테스트 시나리오의 [계획] 줄): 리깅 강아지를 놓은 뒤 바닥을 짧게 탭하면 그쪽으로 몸을 돌려 `Walk` 로 걸어가고, 도착하면 `Idle`. `Walk` 는 제자리 클립이라 루트를 옮긴다. 속도는 강아지마다 처음 걸을 때 `Walk` 클립에서 발이 바닥에 닿은 채 뒤로 가는 속도로 잰다(값이 이상하면 몸 길이 × 0.7 /s). 강아지·버튼 위 탭, 끌기·핀치·비틀기는 걷기가 아니다. 인식된 면이 강아지 발보다 10 cm 넘게 높거나 낮거나 3 m 넘게 멀면 안내만 띄운다. 끄는 방법은 코드 상수 `PetWalker.TapToWalk` 뿐이다. 탭 걷기는 제품 이벤트 `animation_play` 로 세지 않는다. 한계: 바닥 인식이 수평 전용(씬 `m_DetectionMode: 1`)이라 벽을 탭하면 3 m 안일 때 벽 너머 쪽으로, 평면으로 인식되지 않은 탁자를 탭하면 탁자 아래 바닥 쪽으로 걸어간다(벽을 뚫고 지나간다). 2026-12-01부터 "상호작용 > 이동"을 켰을 때만 걷는다.
- **[검증됨]** 상호작용·엎드리기·고개 따라보기(2026-12-01, 기기 확인. 자세한 내용은 [CHANGELOG.md](CHANGELOG.md) 2026-12-01): "상호작용" 버튼을 누르면 부르기(사용자 쪽으로 돌아 고개 갸웃)·앉아(사용자 쪽으로 돌아 앉음)·쓰다듬기(켜고 끔. 누르는 동안 꼬리 흔들기, 떼면 짖기)·이동(켜고 끔. 켜졌을 때만 바닥 탭으로 걸어감)이 펼쳐지고, 길게 누르면 위 안내 카드에 설명이 나온다. 상호작용 없이 20 s 서 있으면 엉덩이부터 엎드리고(스핑크스 자세), 아무 터치에나 앞부터 일어난다. 고개는 평소 사용자 쪽을 조금 따르고 가끔 둘러본다. 앱이 GLB 의 `Sit`·`TailWag` 을 자체 클립으로 바꾼다. 한계: 엎드린 자세에서 접힌 엉덩이 일부의 털이 빠져 보인다(모델 한계).
- **[구현됨]** AR 배치 규칙: 1마리 제한(추가 터치 무시), 바닥에만 배치(벽·천장 차단), 배치 후 바닥 점 숨김, **"AR로 배치하기" 이후에만 바닥 인식**(다른 화면에서는 인식 중지, 진입 시 세션 리셋).
- **[구현됨]** 측정: 구간별 JSON 로그(`[BesideMetric]`), `metrics.csv`(e2eMs 는 첫 AR 배치 시점), 배치 후 30초 FPS·메모리.
- **[구현됨]** UI 두 종류: 기본 UI(`MainUIController`)와 디자인 UI(`DesignedUIController`). 둘 다 붙이고 하나만 켠다(화면은 `OnEnable` 에서 생성되므로 꺼진 쪽은 나타나지 않는다). 디자인 UI: 갤러리 선택, 사진 확인, 진행 단계, 미리보기, AR 3단계 안내, 상단 안내 닫기(×), 하단 버튼 숨기기/보기, 서버 설정 화면, 템플릿 UI 자동 숨김.
- **[검증됨]** 디자인 UI 시안 E(2026-11-22, "Beside 앱 UI 개선 시안"): 밝은 회색 바탕·흰 카드·남색 강조, Noto Sans KR(`Assets/Beside/UI/Resources/BesideUI/Fonts`, OFL, `DesignKit` 이 Resources 에서 바로 읽음), 선 아이콘 14개, 7개 화면 전체. 홈에 **이어보기 카드**("만들던 모델이 있어요", 작업 첫 사진 썸네일)와 **사진 예시 3칸**(2026-11-28 부터 사진 대신 그림 `Icons/dog_*`), 미리보기 3D 배경은 흰 카드색. 디자인 UI 가 켜져 있으면 저장된 작업을 앱 시작 때 자동으로 이어 가지 않고 홈 카드에서 고르게 한다(`offerResumeOnHome` → `JobManager.ResumeOnStart = false`, 기본 UI 는 그대로 자동 복원). 기기 기록: 2026-11-27 main `e222ec1` APK 로 SM-S947N 에서 운영 서버 흐름을 돌며 화면 `home`·`settings`·`confirm`·`progress`·`preview`·`ar`·`library`·`camera`·`error` 를 지났다([기록](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) '기기 확인 E2'), 2026-11-28 홈 예시 그림·핀치 확대 제거·앱 아이콘을 SM-S947N 에서 확인, 2026-12-01 상호작용 버튼을 기기에서 확인([CHANGELOG.md](CHANGELOG.md)). 2026-11-22 당시 컴파일은 Unity 2021.3 참조 DLL + uGUI 2018.3 + 외부 패키지 대체 스텁으로만 했고, 그 뒤 Unity 6000.6.0f1 로 컴파일했다(CHANGELOG 2026-11-25 Roslyn·11-27 batchmode·12-01 에디터).
- **[참고용]** 디자인 UI 웹 재현(`unity/docs/ui-preview/`, `python3 unity/docs/ui-preview/serve.py 5173`): 7개 화면을 Unity 코드의 문구·색·크기와 같은 글꼴·아이콘·예시 사진(`Resources/BesideUI` 를 그대로 읽음)으로 옮겨 눌러 보는 브라우저 미리보기. 홈 예시는 아직 사진이다(앱은 2026-11-28 부터 그림, 맞추기는 [계획] — CHANGELOG 2026-11-28). 3D 모델·카메라·생성 서버는 그림과 가짜 진행(약 12초)으로 대신하므로 Unity 화면 확인을 대신하지 않는다. 이 폴더의 파일을 고치면 열린 페이지가 1초 안에 저절로 다시 읽히고(`/live-version`), css·js 주소에 수정 시각을 붙이고 캐시를 막아(`no-store`) 새로고침하면 항상 최신 파일을 받는다.
- **[검증됨]** 실제 Android 기기: 바닥 인식·배치·조작, 서버 GLB 런타임 로드, v1 Mock 서버 전체 흐름(갤러리 → 생성 → 미리보기 → AR 배치), AR 화면 진입 후 바닥 인식. 2026-10-14 PR #1(`e0e1c2b`) 때 적은 줄이고, **증빙이 리포에 없다**: 기기 이름·날짜·빌드 커밋·영상·logcat·`metrics.csv` 가 없다(2026-11-25 확인: `git ls-files`, [CHANGELOG.md](CHANGELOG.md)). 증빙이 리포에 있는 main 빌드의 기기 기록은 다음 줄이다.
- **[검증됨]** main 빌드로 실제 기기(SM-S947N) 전체 흐름: 2026-11-27 main `e222ec1` APK 로 운영 서버(`https://beside-team.duckdns.org`)에 갤러리·카메라 사진 → 생성 → 미리보기 → AR 배치, 저장한 강아지 불러오기, 사진 검사 거절 오류 화면과 문의 번호, 제품 이벤트 전송(옛 주소로 실패한 이벤트를 남겼다가 다시 보냄)을 확인했다([기록](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) '기기 확인 E2'). 2026-11-29 기기 측정 세션(PR #44 반영 빌드, 운영 서버, 리깅·털 맵 GLB)에서 녹화 회차 2회를 뺀 측정 8회 **[실험 결과]**: `e2eMs` 중앙값 21,121 ms, `avgFps` 8회 모두 30.0([기록](../docs/ops/data/2026-11-29_device-session/README.md)). 기기는 1종뿐이고 화면 녹화 파일은 리포에 없다.
- **[검증됨]** 에디터: 리깅 GLB 애니메이션·정면·크기, 동작 버튼, 배치 제한·벽 차단·바닥 점 숨김, `metrics.csv` 기록. 같은 PR #1 때 적은 줄이고, 날짜·커밋·기록 같은 증빙이 리포에 없다(2026-11-25 확인).
- **[검증됨]** (연구용 프로젝트 Beside_Reserch, 브랜치 `Unity` 코드, 2026-11-01~03, SM-S947N) 리깅 모델 털(애니메이션 중 크기·위치), 그림자 바닥면, 그 프로젝트의 서버(`embed_hair.py`: TANGENT 있음, 결 맵 G 부호 뒤집기 없음)가 넣은 GLB 털 맵 적용. main 코드와 main 변환기(PR #25) GLB 로 본 기록은 위 쉘 털 v2 줄(2026-11-27 뒤).
- **[실험 결과]** 털 렌더링 성능(브랜치 코드, SM-S947N 1대, MSAA 4x): [experiments/2026-11-03_fur-benchmark.md](experiments/2026-11-03_fur-benchmark.md). `unity/experiments/` 를 [실험 결과] 기록 위치로 넣기로 했다(2026-12-02 결정, 루트 [CLAUDE.md](../CLAUDE.md) 상태 표기 규칙, [experiments/README.md](experiments/README.md)). 앱 기본값(쉘 20겹 + 자동 조절)은 펫이 화면 87% 일 때 13.5 ms, 20% 일 때 4.2 ms.
- **[미검증]** 브랜치 `Unity` 포트(2026-11-21: 쉘 털 v2·FurLab·그림자 바닥면·FpsOverlay·씬, MSAA 4x, Graphics API OpenGLES3 + Vulkan)는 Unity 6000.6.0f1 의 Roslyn 으로 Assembly-CSharp 컴파일만 확인했다: 오류 0, 경고 39 — 같은 방법으로 컴파일한 main 과 같은 경고다(줄 번호만 다름. 포트가 처음 더한 FurLab 의 `FindFirstObjectByType` 4·`ShellFurRenderer.bakedFrame` 미사용 1 은 리뷰 뒤 고침). 정의 기호 `BESIDE_NATIVEGALLERY` 를 더하거나 Android 처럼 `UNITY_EDITOR` 를 빼고 `UNITY_ANDROID` 를 더해도 오류 0. 그 뒤 쉘 털 v2·그림자 바닥면은 main 빌드로 기기에서 봤다(위 쉘 털 v2 줄). FurLab·FpsOverlay 와 아래 표의 나머지 줄은 [계획] — 아래 "브랜치 Unity 포트 다시 시험" 절.
- **[미검증]** 2026-11-20 코드 리뷰 수정(다운로드 오류 응답 처리, 업로드 실패 재시도, 취소한 로드 버림, 이전 모델·확인 화면 썸네일 해제, 기본 UI "새로 만들기" 의 배치 모델 지우기)은 Unity 6000.6.0f1 의 Roslyn 으로 Assembly-CSharp 컴파일만 확인했다(오류 0, 경고는 main 과 같은 36개). 이 코드가 든 main 빌드가 기기에서 정상 흐름을 돈 기록은 있지만(위 main 빌드 줄), 이 오류·취소 경우를 기기에서 따로 시험한 기록은 없다 [계획].
- **[미검증]** 대기열 상한(503 `QUEUE_FULL` + `Retry-After`, 안건 #21 2026-11-21 결정·`api-v1.1`, 운영 서버는 이 대응이 든 새 빌드를 깐 뒤에 켠다 — [ERROR_CODES.md](../docs/api/ERROR_CODES.md) '대기열 상한') 대응: 문구, 다시 시도 대상, `Retry-After`(양의 정수 초) 동안 "다시 시도" 와 새 사진 생성("처음부터" 뒤) 잠금과 남은 시간 표시, 자동 재전송 없음. 거절된 생성은 같은 사진·같은 `Idempotency-Key` 로, 거절된 `/retry` 는 `/retry` 로 다시 보낸다. Unity 6000.6.0f1 의 Roslyn 으로 Assembly-CSharp 컴파일만 확인했다: 오류 0, 경고 39줄(CS0618 36 + UAC1001 3), 같은 방법으로 컴파일한 main 과 같음(줄 번호만 다름). 에디터 Play·기기 확인은 [계획] — 아래 "대기열 상한" 시나리오.
- **[미검증]** 중저가 기기 FPS(기기 기록은 SM-S947N 1종뿐), Cloudflare 터널 경유 전체 흐름, 실패 시나리오(fail.jpg, 서버 종료, 생성 중 앱 종료), 기기 `metrics.csv` 남은 2회(2026-11-29 세션은 8회, [CHECKLIST](../docs/CHECKLIST.md) M9). [PLAN.md](../docs/PLAN.md) 3·4단계.
- **[계획]** 화질 옵션(낮음: 노멀맵 / 중간: 쉘 8겹 / 높음: 쉘 20겹 + 자동 조절, 3차 멘토링 제안), 털 색 보존·귀 가장자리 초록 번짐(서버 `--pad-texture` 선택 기능을 켤지 결정), 털 결용 TANGENT(서버 또는 앱)와 결 맵 G 부호 결정, 부위별 털(꼬리·귀만 가닥), 블라인드 화질 평가. 리깅 다음 단계(아래 "리깅 GLB" 참고): 실제 사진 E2E 측정, 자세 따라하기. 그 밖에 분류 모델(Jev) 연동, 크래시 수집(Sentry/Crashlytics).

## 환경 (실제 프로젝트 값)

| 항목 | 값 |
|---|---|
| Unity | **6 (6000.6.0f1)**, AR Mobile 템플릿 (URP). 다른 6000.x 버전으로 열면 업그레이드 안내가 뜬다. 2022.3 이하로는 열 수 없다 |
| 패키지 | AR Foundation 6.6.x · Google ARCore XR Plugin 6.6.x · XR Interaction Toolkit 3.6.0 (Starter Assets, AR Starter Assets 샘플은 `Assets/Samples/XR Interaction Toolkit/3.5.1/` 폴더) · Input System 1.20 · glTFast (`com.unity.cloud.gltfast`) · Newtonsoft Json (`com.unity.nuget.newtonsoft-json`) · NativeGallery (yasirkula, unitypackage) |
| Scripting Define Symbols | `BESIDE_NATIVEGALLERY` — NativeGallery 가 설치된 경우에만. 없으면 갤러리 코드가 꺼진 채 컴파일되고 화면 캡처가 사진을 대신한다. `BESIDE_NATIVESHARE` — FurLab 결과 공유(NativeShare 플러그인, 선택, 지금은 정의 안 됨) |
| Android | Minimum API Level **34**(`ProjectSettings.asset` 의 `AndroidMinSdkVersion: 34`, 2026-10-14 PR #1 `e0e1c2b` 부터. 템플릿 기본값 24 가 아니다. 의도한 값인지는 확인 전 — 2026-11-25 확인). API 34 = Android 14 라 그보다 낮은 기기에는 설치되지 않는다. Scripting Backend IL2CPP, ARM64 |
| Graphics API | Auto 끔, **OpenGLES3 를 맨 위, Vulkan 을 그 아래**(2026-11-21 브랜치 `Unity` 값으로 바꿈, 전에는 OpenGLES3 만). Vulkan 만 두면 SM-S947N 에서 AR 카메라 화면이 검게 나온다(2026-11-02 확인) |
| 렌더링 | URP 에셋(`Assets/Settings/URP-Performant.asset`) **MSAA 4x**(전에는 꺼짐), QualitySettings Balanced 안티에일리어싱 4x — 쉘 털 v2 는 alpha-to-coverage 라 MSAA 를 끄면 털 대부분이 사라진다(2x 이상 유지. 2x 는 4x 보다 가까이(화면 87%, 쉘 16겹)에서 32%, 멀리(22%)에서 23% 싸다 [실험 결과], 멀리는 라운드마다 흔들림). Player 의 **Frame Timing Stats** 켬(FurLab·FpsOverlay GPU 시간) |
| 권한 | `INTERNET`, `CAMERA`(AR Foundation), 사진 접근은 NativeGallery |
| 개발용 HTTP | Player Settings → Other Settings → **Allow downloads over HTTP: Always allowed** (같은 Wi-Fi·USB 의 `http://` 서버용. 터널(https)만 쓰면 `Not allowed` 로 되돌려도 된다. 릴리스 전 `Not allowed`) |
| 외부 접속 (선택) | `cloudflared` (`winget install --id Cloudflare.cloudflared --source winget`) |

JSON 역직렬화는 Newtonsoft 를 쓴다. `JsonUtility` 는 `progress`(nullable), `asset`/`error`(null 객체), 문자열 enum 을 처리하지 못한다.

## 프로젝트 열기

1. 저장소를 받는다. `unity/` 가 Unity 프로젝트 루트다.
2. Unity Hub → Projects → **Add** → **Add project from disk** → `unity/` 폴더 선택. Unity 6000.6.0f1 이 없으면 Hub 가 설치를 안내한다.
3. 처음 열 때 `Library/` 를 만들며 수 분 걸린다. Package Manager 가 `Packages/manifest.json` 의 패키지를 자동 설치한다.
4. **NativeGallery 는 git 저장소에 포함돼 있다** (`Assets/Plugins/NativeGallery/`). 없거나 빠졌으면 [releases](https://github.com/yasirkula/UnityNativeGallery/releases) 의 `NativeGallery.unitypackage` 를 받아 Project 창에 드래그 → Import 한다. git URL 설치는 PC 에 Git 이 있어야 한다.
5. Console 에 빨간 오류가 없어야 한다. 노란 경고(`FindFirstObjectByType is obsolete`, `type 'long?' is skipped by serializer`, `LoadGltfBinary is obsolete`)는 무시한다.

## 씬 구성 (SampleScene)

씬은 저장돼 있어 보통 손댈 것이 없다. 참조가 끊겼을 때(Inspector 에 "Missing Script") 아래대로 복구한다.

| 오브젝트 | 컴포넌트 | 설정 |
|---|---|---|
| `ModelLoader` | `RuntimeModelLoader` | Shell Prefab = `RuntimeShell`, Replace Slot 0, **Normalize Mode LongestAxis, Target Size 0.6, Model Facing PlusZ** (리깅 GLB 기준. 예전 OBJ 기반 샘플은 Height 0.4 / MinusX), Base Material Template = `Dog_Mat`, **Shadow Catcher Material = `ShadowCatcher_Mat`, Shadow Quad Scale 2.2**(2026-11-30 기기에서 맞춘 값 — CHANGELOG 2026-12-01, 코드 기본값 1.6), Fur Material Template = `Dog_Fur_Mat`, Fur Shell Count 20, Fallback Hair 칸 비움(GLB 에 털 맵이 없으면 털을 끔), Test 칸 비움 |
| `Beside` | `JobManager` | Base Url = 빌드 기본 주소(2026-11-28 부터 `https://beside-team.duckdns.org`, 아래 연결 절차). 앱 서버 설정에서 저장한 주소가 있으면 그쪽이 우선 |
| `Beside` | `PhotoPicker` | Editor Test Image Paths 에 에디터용 테스트 사진 절대 경로 (선택) |
| `Beside` | `ModelPreview`, `ARGuidance`, `MetricsRecorder` | 기본값 |
| `Beside` | `SpawnLimiter` | Max Instances 1, Mode Block, Floor Only 체크, Verbose(확인 후 해제) |
| `Beside` | `PlaneVisibility` | Hide When Placed 체크 |
| `Beside` | `DesignedUIController` **또는** `MainUIController` | 하나만 체크. 디자인 UI: Font(Noto Sans KR TTF, 선택 — 비우면 Resources 의 Noto Sans KR), Show AR Instructions, Reshow On New Message, **Scan Only In AR** 체크, Hide Template Objects |
| `Beside` | `PlaneScanGate`, `CenterPlacer`, `PetAnimationPlayer` | 디자인 UI 가 없으면 자동으로 붙인다. 수동 추가 불필요 |
| `XR Origin (AR Rig)` | `ARPlaneManager` | **Detection Mode = Horizontal** (벽 인식 안 함) |
| `XR Origin > Camera Offset > Object Spawner` | `ObjectSpawner` | **Apply Random Angle At Spawn 해제** (정면이 카메라를 향함) |
| 같은 오브젝트 | `ARInteractorSpawnTrigger` | **Require Horizontal Up Surface 체크** |
| `FurLab`, `Beside` (측정용) | `FurBenchmark`, `FpsOverlay` | 씬에 붙어 있지만 꺼져 있다(2026-11-27). 측정할 때 Inspector 에서 켠다: 네 손가락 탭 = 털 측정 패널, 세 손가락 탭 = FPS 표시. 설정은 [FurLab/README.md](Assets/Beside/FurLab/README.md) |

`RuntimeShell` 은 템플릿 샘플 프리팹에서 모델(`Visuals`)·콜라이더(`Cube_COL`)·**Interaction Affordance** 를 뺀 껍데기(XR Grab Interactable, AR Transformer 만 남김)다. Interaction Affordance 를 남기면 지워진 `Visuals` 를 찾느라 매 프레임 NullReferenceException 이 난다. 로더가 이 안에 GLB 를 넣어 스포너에 등록한다. `Dog_Fur_Mat` 의 Shader 는 `Custom/ShellFur`, `ShadowCatcher_Mat` 은 `Custom/ShadowCatcher` 여야 한다.

## 폰 ↔ 서버 연결

앱에서 주소를 바꾸려면 **홈 맨 아래 "서버 설정"**(디자인 UI. 시안 E 전 빌드는 홈 오른쪽 위. 기본 UI(`MainUIController`)에는 서버 설정 화면이 없다 — 2026-11-25 코드 확인) → 주소 입력(`https://` 생략 가능, 경로 없이) → **연결 확인**(healthz) → **저장**. 저장한 주소는 앱을 다시 켜도 유지되고, 주소를 바꾸면 이전 서버의 작업 기록은 지워진다. "기본 주소로 되돌리기" = Inspector 의 `JobManager.baseUrl`.

### A. USB (adb reverse) — Wi-Fi 가 막힌 환경

1. PC: `cd backend; .\gradlew.bat bootRun` (Java 17 이상. Java 21 은 Lombok 1.18.34 이상 필요).
2. 폰 USB 디버깅 켜고 연결. adb 는 Unity 에 포함: `C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Data\PlaybackEngines\AndroidPlayer\SDK\platform-tools\adb.exe`.
3. `.\adb devices` 로 `device` 확인 후 `.\adb reverse tcp:8080 tcp:8080`.
4. 폰 브라우저에서 `http://localhost:8080/api/v1/healthz` 가 `{"status":"ok","profile":"mock","workerType":"mock"}` 를 보이면 연결된 것이다.
5. 서버 주소 = `http://localhost:8080` (에디터에서 로컬 서버를 쓸 때와 같음).
6. USB 를 뽑거나 폰을 재부팅하면 reverse 가 풀린다. 다시 3번.

### B. 같은 Wi-Fi

1. PC IPv4 확인: `ipconfig` (예 `192.168.0.10`).
2. 방화벽 8080 인바운드 허용: 관리자 PowerShell 에서 `netsh advfirewall firewall add rule name="Beside 8080" dir=in action=allow protocol=TCP localport=8080`.
3. 폰 브라우저에서 `http://192.168.0.10:8080/api/v1/healthz` 확인. 공유기가 AP 격리를 하면 폰 핫스팟에 PC 를 연결한다.
4. 서버 주소 = `http://192.168.0.10:8080`.

### C. 다른 네트워크 / 모바일 데이터 (Cloudflare 빠른 터널)

1. 백엔드 실행 (A-1).
2. 새 PowerShell 에서 `cloudflared tunnel --url http://localhost:8080`. 출력 박스의 `https://…trycloudflare.com` 주소를 복사하고 **창을 켜둔다**.
3. 폰(모바일 데이터)에서 `{주소}/api/v1/healthz` 확인. 502 면 백엔드가 꺼진 것이다.
4. 앱 서버 설정에 주소 저장.
- 빠른 터널 주소는 실행할 때마다 바뀐다. 고정 주소가 필요하면 Cloudflare 계정의 named tunnel 또는 ngrok 고정 도메인을 쓴다(앱은 `ngrok-skip-browser-warning` 헤더를 이미 보낸다).
- 주소를 아는 누구나 접속할 수 있다. 테스트 중에만 켜고(`Ctrl+C` 로 종료), 주소를 레포·발표 자료에 적지 않는다. 인증은 백엔드 계약 회의 안건.

### D. 흐름 사전 점검

PC 에서 `.\scripts\e2e_mock.ps1 -BaseUrl http://localhost:8080` 으로 서버 쪽 전체 흐름을 먼저 확인한다. **알려진 한계**: Mock 서버가 결과로 내주는 `backend/storage/results/sample-dog.glb` 는 **리포에서는 0 B 빈 파일**이다(2026-11-25 확인: blob `e69de29`, 2026-10-01 `4ea8dbb` 부터 바뀐 적 없음. `e2e_mock.ps1` 이 0바이트 경고를 낸다). 앱에서 모델까지 보려면 각자 PC 에서 이 파일을 유효한 GLB(리깅 GLB 등)로 바꿔 둔다 — 커밋하지 않는 이유와 방법은 아래 "리깅 GLB".

## 빌드 (Android)

1. `File > Build Profiles` → 플랫폼 **Android**, Scene List 에 `SampleScene` 체크. 다른 플랫폼이면 **Switch Platform**.
2. `Edit > Project Settings > XR Plug-in Management > Android` 에서 **Google ARCore** 체크, Project Validation 경고는 **Fix All**.
3. `Player > Other Settings` 확인: Package Name(기본값 유지. 두 빌드를 같이 설치하려면 변경), Minimum API Level(지금 34, 위 환경 표), IL2CPP, ARM64, **Allow downloads over HTTP**(위 환경 표), Scripting Define Symbols 에 `BESIDE_NATIVEGALLERY`(NativeGallery 설치 시).
4. 폰을 USB 로 연결하고 Build Profiles 의 **Run Device** 에서 선택(안 보이면 Refresh).
5. **Build And Run**. 저장 경로는 영문 폴더(예 `Builds/`). 첫 빌드는 Gradle 때문에 5~10분 걸린다.
6. 설치 후 카메라 권한 허용 → 홈 화면(디자인 UI) → 필요하면 "서버 설정"에서 주소 저장.

APK 만 만들려면 **Build** 로 `.apk` 를 저장해 `adb install -r 파일.apk` 로 설치한다.

### 시연 APK

발표용 APK 는 씬 파일을 고치지 않고 명령 하나로 만든다(`Assets/Beside/Editor/BesideBuild.cs`, 컴파일 확인 [구현됨] 2026-11-28, 기기 빌드 [계획]). 씬의 `JobManager` 주소(2026-11-28 부터 `https://beside-team.duckdns.org`)는 그대로 두고, 빌드되는 씬 사본에만 시연 서버 주소(`-BaseUrl`)를 넣는다.

```powershell
.\scripts\build_demo_apk.ps1                          # 주소 = https://beside-team.duckdns.org
.\scripts\build_demo_apk.ps1 -BaseUrl https://<다른 서버>
```

- Unity 에디터를 닫고 돌린다. 에디터 메뉴 `Beside > Build Demo APK` 도 같은 빌드다(Build Profiles 의 플랫폼이 Android 여야 한다. 자동으로 바꾸지 않는다).
- Android 모듈이 없으면 빌드 전에 멈춘다. Unity Hub 에서 Android Build Support(OpenJDK·SDK/NDK 포함)를 추가한다.
- 결과는 `unity/Builds/BesideApp-demo-<git 짧은 sha>.apk`(Development 끔), 로그는 `scripts/out/unity-build-<시각>.log` 다. 로그 끝의 `[BesideBuild] ok path=… size=…MB baseUrl=… sha=…` 를 본다.
- 씬에서 `FurBenchmark`·`FpsOverlay`·`MainUIController` 가 켜져 있으면 빌드가 실패한다. 시연 빌드에서는 끈다.
- 설치는 `adb install -r unity\Builds\BesideApp-demo-<sha>.apk`. 앱에 저장된 서버 주소(PlayerPrefs `beside.baseUrl`)가 빌드 주소보다 우선한다. 전에 주소를 저장한 폰이면 '서버 설정'에서 주소를 확인하거나 앱 데이터를 지운다.
- 확인: `adb logcat -s Unity | findstr /L /C:"[Beside] baseUrl="` 가 `source=scene`(빌드 주소) 또는 `source=saved`(앱에 저장한 주소)를 보인다.
- 경로에 한글이 있으면 Gradle 이 실패할 수 있다(아래 표). 그러면 영문 경로 복사본(예 `C:\beside-build\Beside`)에서 같은 명령을 돌린다.

### 빌드·실행 문제 해결

| 증상 | 원인 | 조치 |
|---|---|---|
| `The name 'NativeGallery' does not exist` | 심볼은 있는데 플러그인 없음 | NativeGallery 설치, 또는 심볼 `BESIDE_NATIVEGALLERY` 제거 |
| 폰에서 모델이 분홍색 | 셰이더가 빌드에서 제외 | 로더가 URP/Lit 로 교체하므로 보통 안 생김. 생기면 `ModelLoader` 의 Base Material Template(`Dog_Mat`) 연결 확인 |
| 생성 요청 시 `NETWORK_ERROR` | 서버 미실행, adb reverse 풀림, Wi-Fi 다름, 터널 꺼짐/주소 바뀜, HTTP 차단 | 서버 설정의 "연결 확인", healthz, Allow downloads over HTTP 확인 |
| 받은 모델 대신 기존 모델이 배치됨 | 로드 실패로 스포너 0번 칸이 교체되지 않음 | Logcat 에서 `RuntimeModelLoader` 오류 확인 |
| 모델이 옆이나 뒤를 봄 | GLB 정면 축과 `Model Facing` 불일치 | 리깅 GLB 는 PlusZ, 예전 OBJ 기반은 MinusX. 뒤를 보면 반대 부호 |
| 모델이 여러 마리 생김 | `SpawnLimiter` 미부착 | `Beside` 에 추가, Console 의 `[SpawnLimiter] spawner=…` 로그 확인 |
| 매 프레임 `NullReferenceException … MaterialHelperBase` | `RuntimeShell` 에 Interaction Affordance 가 남음 | 프리팹에서 삭제 |
| 기본 UI 패널이 디자인 UI 위에 겹침 | 두 UI 컨트롤러가 모두 켜짐 | 하나만 체크 |
| Inspector 에 "Missing Script" | 스크립트를 지웠다 넣어 GUID 변경 | 위 씬 구성 표대로 재설정. 파일 교체는 덮어쓰기, 이동은 Unity Project 창 안에서 |
| Gradle 빌드 실패 | 경로에 한글, SDK/JDK 경로 | 영문 경로, `Preferences > External Tools` 에서 Unity 내장 SDK/JDK 사용 |
| 폰이 Run Device 에 없음 | 케이블·드라이버·USB 디버깅 | 데이터 케이블, 제조사 USB 드라이버, 폰의 디버깅 허용 팝업 |
| AR 카메라 화면이 검정 | Graphics API 가 Vulkan 만 있음 | OpenGLES3 를 맨 위로 (위 환경 표) |
| 털이 거의 안 보임 / 점처럼 보임 | MSAA 꺼짐 | URP 에셋 MSAA 2x 이상 |
| 털이 몸보다 작게 다리 사이에 그려짐 | 크기가 두 번 곱해짐 | `ShellFurRenderer.bakeUseScale` 끈 상태 유지(기본값). [FUR_RENDERING.md](docs/FUR_RENDERING.md) §4 |
| 털이 결 없이 곧게 섬 | GLB 에 TANGENT 없음(지금 main 변환기) | 알려진 상태. [FUR_RENDERING.md](docs/FUR_RENDERING.md) §1 |
| 바닥 점을 숨기면 그림자가 사라짐 | 그림자 받을 면 없음 | `ModelLoader` 의 Shadow Catcher Material 연결 |

폰 로그는 Package Manager 의 **Android Logcat** 설치 후 `Window > Analysis > Android Logcat` 에서 `BesideMetric`, `RuntimeModelLoader`, `JobManager`, `SpawnLimiter`, `PlaneScanGate`, `PetWalker`, `PetRest`, `PetLookAt` 로 검색한다.

## 테스트 시나리오

| 시나리오 | 방법 | 기대 결과 |
|---|---|---|
| 정상 흐름 | 사진 선택 → 생성 → 미리보기 → "AR로 배치하기" → 바닥 터치 | 서버 모델 배치, 30초 뒤 `metrics.csv` 한 줄 추가 |
| 바닥 인식 시점 | 홈·미리보기에서 폰을 움직인 뒤 "AR로 배치하기" | 이전 화면에서는 점이 생기지 않고, AR 화면에서 비춘 바닥부터 인식 |
| 배치 제한 | 바닥을 여러 번 터치 | 1마리만 유지, 추가 터치 무시 |
| 벽 차단 | 벽·천장 터치 / 가운데 놓기 | 생성 안 됨 |
| 바닥 점 숨김 | 배치 → "다시 배치" | 배치 후 점 사라짐, 지우면 다시 표시 |
| 상호작용 펼치기 | 리깅 GLB 배치 → "상호작용" | 부르기·앉아·쓰다듬기·이동 네 버튼이 펼쳐짐. 다시 누르면 접힘 |
| 상호작용 설명 | 네 버튼 중 하나를 0.5 s 넘게 누름 | 위쪽 안내 카드에 설명 4 s, 동작은 실행 안 됨 |
| 부르기 | 강아지가 옆이나 뒤를 볼 때 "부르기" (작은 각도도) | 걷는 동작으로 제자리에서 사용자 쪽으로 돈 뒤 고개 갸웃, 잠시 바라봄. 도는 동안 버튼 강조 |
| 앉아 | "앉아" | 사용자 쪽으로 돈 뒤 사용자를 보며 앉았다 일어남. 로그 `[BesideEvent] animation_play` (`clip=Sit`) |
| 쓰다듬기 | "쓰다듬기" 켬 → 강아지를 누르고 있다가 뗌 → 짖는 중 다시 누름 | 누르는 동안 꼬리만 흔들고 사용자를 봄, 손가락으로 옮겨지지 않음 / 떼면 "멍" 한 번 / 소리가 끊기지 않음 |
| 이동 | "이동" 켬 → 바닥 탭 / 끄고 바닥 탭 / 쓰다듬기 켬 | 걸어감 / 걷지 않음 / 이동이 꺼짐 |
| 엎드리기 | 배치 뒤 20 s 아무것도 안 함 → 바닥 탭 → 다시 바닥 탭(이동 켬) | 엉덩이부터 엎드리고 고개는 계속 살짝 움직임 / 앞부터 일어남(걷지 않음) / 걸어감. 로그 `[PetRest] lie down …`·`stand up …` |
| 엎드린 채 버튼 | 엎드린 상태에서 "부르기" 또는 "앉아" | 일어난 뒤 그 동작 |
| 걸어가기 — 바닥 탭 | 리깅 GLB 배치 → "상호작용 > 이동" 켬 → 강아지 옆 바닥을 짧게 탭 → 걷는 중 다른 곳 탭 | 몸을 돌려 걷기 동작으로 걸어가고 도착하면 기본 자세. 두 번째 탭은 목표만 바꿈. 로그 `[PetWalker] stride v=… fallback=…` 한 번(값을 기록), 탭 걷기로는 `[BesideEvent] animation_play` 가 나가지 않음, 칩 강조는 걷기 → 기본 |
| 걸어가기 — 강아지 탭 [계획] | 강아지 몸을 짧게 탭 | 걷지 않음 |
| 걸어가기 — 버튼 [계획] | 상호작용 버튼 위 탭 / 걷는 중 "부르기"·"앉아" | 걷지 않음 / 멈추고 그 동작 |
| 걸어가기 — 제스처 [계획] | 강아지 밖에서 시작한 끌기·핀치·비틀기, 1초 넘게 누르기 | 걷지 않음 |
| 걸어가기 — 잡기 [계획] | 걷는 중 강아지를 한 손가락으로 끎 | 멈추고 기본 자세, 끄는 대로 옮겨짐 |
| 걸어가기 — 거절 [계획] | 인식된 탁자 면(10 cm 넘게 높음) 탭 / 3 m 넘게 먼 바닥 탭 | 디자인 UI 토스트 3초 "강아지가 있는 바닥을 눌러 주세요" / "조금 더 가까운 바닥을 눌러 주세요" |
| 걸어가기 — 정적 모델 [계획] | 리깅 없는 GLB 배치 → 바닥 탭 | 아무 일 없음, 안내 문구는 예전 그대로("한 손가락으로 옮기고…") |
| 걸어가기 — Move 모드 [계획] | `SpawnLimiter` Mode = Move → 바닥 탭 | 지금처럼 그 자리에 다시 놓기만 함 |
| 걸어가기 — 놓기·화면 이동·FurLab [계획] | 놓는 탭 / 걷는 중 홈으로 갔다 돌아옴 / FurLab 패널을 연 채 바닥 탭 | 놓는 탭은 걷기 아님 / 멈추고 기본 자세 / 걷지 않음 |
| 서버 변경 | 서버 설정 → 터널 주소 → 연결 확인 → 저장 | "연결됨 · mock/mock", 모바일 데이터로 전체 흐름 |
| 실패 + 재시도 | 파일명에 `fail` 이 든 사진(기본 UI 의 "실패 테스트") → "다시 시도" | 실패 화면 → `/retry` → 다시 폴링 → **다시 실패**(`INFERENCE_FAILED`): Mock 은 retry 때도 같은 사진 이름을 다시 본다. 성공하는 재시도를 보려면 Mock 을 `--mock.worker.fail-when-filename-contains=`(빈 값)로 다시 띄운 뒤 "다시 시도" — FAILED 작업은 H2 에 남아 있다 |
| 복원 | 생성 중 앱 강제 종료 → 재실행 | 기본 UI: 저장된 jobId 로 폴링 재개. 디자인 UI: 홈에 "만들던 모델이 있어요"(첫 사진 썸네일) → 누르면 진행 화면에서 폴링 재개, 완료된 작업이면 "생성 완료 · 이어서 AR로 보기" → 캐시로 미리보기 |
| 캐시 | 완료된 작업 상태에서 앱 재실행 | 재다운로드 없이 로드(로그 `cache hit`) |
| 서버 종료 | 서버 끄고 요청 | `NETWORK_ERROR` 문구 + 다시 시도 |
| AR 안내 | 카메라 권한 거부 / AR 화면에서 12초 이상 바닥 미인식 | 안내, 권한은 "설정 열기" |

### 대기열 상한 (`QUEUE_FULL`) — 안건 #21, 2026-11-21 결정(`api-v1.1`)

서버 기본값은 상한 꺼짐(`admission.max-pending=0`)이고 운영 서버도 이 대응이 든 새 빌드를 팀·시연 기기에 깐 뒤에야 켠다(다른 조건이던 5차 부하 시험은 2026-11-21 에 N 19 를 확인했다). 그래서 지금 서버에서는 `QUEUE_FULL` 을 받지 않는다. 아래 시나리오는 모두 **[계획]** 이다(에디터 Play·기기에서 아직 하지 않았다). 로컬 서버를 mock 프로필, 상한 1, 작업마다 120초 PENDING 으로 띄운다:

```powershell
cd backend
.\gradlew.bat bootRun --args="--spring.profiles.active=mock --admission.max-pending=1 --mock.worker.pending-ms=120000"
# Retry-After 는 기본 165초다. 빨리 보려면 --admission.retry-after-seconds=30 을 더한다.
```

| 시나리오 | 방법 | 기대 결과 |
|---|---|---|
| 생성 거절 | 브라우저 Mock UI(`http://localhost:8080`)로 사진 1장을 올려 대기열을 채운 뒤(120초 동안 PENDING) 앱에서 생성 | 실패 화면 "지금 생성 요청이 많아요. 잠시 후 다시 시도해 주세요." "다시 시도" 는 꺼져 있고 남은 시간을 보인다(기본 UI 버튼 "N초 뒤 다시 시도", 디자인 UI 버튼 "N초 뒤 다시 시도할 수 있어요" + '다시 시도' 칸 "HH:mm:ss 이후"). 서버 로그 `Queue full: refused op=create` 한 줄 |
| 자동 재전송 없음 | 위 화면에서 `Retry-After` 가 지날 때까지 아무것도 누르지 않음 | 시간이 지나면 버튼만 켜진다. 서버 로그에 `Job created:`·`Queue full: refused` 줄이 늘지 않는다 |
| 생성 다시 시도 | 버튼이 켜진 뒤(브라우저 작업이 끝나 대기열이 비었을 때) "다시 시도" | 같은 사진을 같은 `Idempotency-Key` 로 다시 올려 202 → 정상 흐름. 거절은 키를 남기지 않으므로 새 작업이다 |
| retry 거절 | 앱 "실패 테스트"(약 2분 뒤 FAILED) → 브라우저로 대기열을 채움 → 120초 안에 앱 "다시 시도" | `QUEUE_FULL` 화면과 잠금, 서버 로그 `refused op=retry jobId=<그 작업>`, `GET /api/v1/jobs/{id}` 는 계속 FAILED |
| retry 다시 시도 | 잠금이 풀린 뒤 "다시 시도" | `/retry` 202 → 다시 폴링(Mock 은 파일명이 `fail` 이라 다시 `INFERENCE_FAILED`) |
| 새 사진도 기다림 | "생성 거절" 화면에서 잠금 중에 "처음부터"(디자인 UI "다른 사진 고르기") | 기본 UI 는 "사진 선택"·"캡처로 테스트"·"실패 테스트" 가 꺼지고 "N초 뒤 사진 선택" 을 보인다. 디자인 UI 는 사진은 고를 수 있고 확인 화면의 "이 사진으로 만들기" 가 꺼진 채 "N초 뒤 만들 수 있어요" 를 보인다. 그 시각이 지나면 켜진다. 그동안 서버 로그에 `Job created:`·`Queue full: refused` 줄이 늘지 않는다 |
| 서버를 바꾸면 풀림 | 디자인 UI 에서 잠금 중에 서버 설정에 다른 주소를 저장 → 사진 고르기 | "이 사진으로 만들기" 가 켜져 있다(`Retry-After` 는 앞 서버의 값) |

알려진 한계:
- **이미 깔린 옛 빌드**(이 변경 전)는 `QUEUE_FULL` 을 모르는 코드로 본다. 일반 문구 "문제가 생겼어요. 잠시 후 다시 시도해 주세요." 를 보이고, 기본 UI 는 "(다시 시도할 수 없어요. 새 사진으로 시작해 주세요.)" 와 "처음부터" 만, 디자인 UI 는 '다시 시도: 불가' 에 버튼을 숨긴다. 처음부터 다시 만들면 새 `Idempotency-Key` 로 사진 전체를 다시 올리고, 대기열이 차 있으면 또 거절된다. 거절된 `/retry` 의 FAILED 작업은 버려진다. 그래서 **운영 서버에서 상한을 켜기 전에 팀·시연 기기에 이 빌드를 깔고 빌드·커밋을 기록한다.**
- `Retry-After` 는 메모리에만 둔다. 앱을 다시 켜면 잊는다: 거절된 생성은 사진도 메모리에만 있어 사라지고, 거절된 `/retry` 는 저장된 jobId 로 복원되어 바로 다시 시도할 수 있다(대기열이 아직 차 있으면 서버가 다시 503).

### 브랜치 Unity 포트 다시 시험 (2026-11-21)

브랜치 `Unity` 의 쉘 털 v2·FurLab·그림자 바닥면을 main 에 합친 빌드로 다시 확인한다. 위 "테스트 시나리오" 와 "대기열 상한" 도 이 빌드로 한 번 더 돈다. 결과(기기·빌드 커밋·Graphics API·MSAA)는 이 README 상태 줄과 [CHANGELOG.md](CHANGELOG.md) 에 적는다. 2026-11-27 뒤 main 빌드의 기기 기록이 생긴 것은 '서버 털'(운영 서버 모델)과 '그림자 바닥면'(2026-11-30 크기 조정)이다(위 쉘 털 v2 줄). 표의 나머지 줄은 [계획].

| 시나리오 | 방법 | 기대 결과 |
|---|---|---|
| 열기·컴파일 | Unity 6000.6.0f1 로 `unity/` 열기 | Console 에 빨간 오류 없음, Missing Script 없음(씬의 `FurLab`·`FpsOverlay`·`ShadowCatcher_Mat` 연결) |
| Android 빌드 | Unity Hub 에서 6000.6.0f1 에 Android Build Support 를 더한 뒤 Android(OpenGLES3 + Vulkan) 빌드 | 셰이더 오류 없음(`Loader/ShellFur`·`ShadowCatcher`, FurLab 의 `ShellFurV1`·`StrandFur`·`FinFur`). 포트를 확인한 PC 에는 Android 모듈이 없어, 이 셰이더들은 가져오기만 했고(오류 없음) 변형을 컴파일한 적이 없다 |
| 미리보기 털 | 생성 → 미리보기 화면(AR 배치 전) | 털이 AR 화면과 비슷하게 촘촘함. 미리보기 RenderTexture 도 URP 에셋의 MSAA 수를 쓴다(`ModelPreview`, 2026-11-21) — 털이 듬성하면 MSAA 가 빠진 것 |
| 에디터 털 | `ModelLoader` 의 Test Glb Url + Test Hair Length/Flow Url(로컬 PNG)로 Play | 털이 몸 크기에 맞게 보임(리깅 GLB 는 다리 사이에 작게 그려지지 않음). TANGENT 없는 GLB 는 털이 결 없이 섬 |
| 서버 털 | 작업 흐름(사진 → 생성 → 미리보기 → 배치), 털 맵이 든 서버 GLB(GLB_SPEC §4.1) | GLB 의 `furLength` 로 털이 그려짐. `Dog_Fur_Mat` 0.025 와 길이가 다를 수 있음(GLB_SPEC §4.1 '알려진 점') |
| 그림자 바닥면 | 배치 → 바닥 점이 숨은 뒤 | 펫 아래 그림자가 남음, 사각형이 터치·잡기를 막지 않음 |
| 쉘 수 자동 조절 | 펫에 다가가기 / 멀어지기 | 가까이서 FPS 가 크게 떨어지지 않음(FpsOverlay) |
| 측정 UI | 세 손가락 탭 / 네 손가락 탭(에디터 F9) | FPS 표시 켜고 끔 / FurLab 패널 |
| 모델 교체 | "처음부터" 로 여러 번 생성 | 메모리가 계속 늘지 않음(지워진 모델의 털 굽기 메시 해제) |
| 서버 털 끔 | 로컬 추론 서비스를 `BESIDE_EMBED_HAIR=0` 으로 띄워 생성 | 털 없는 모델(앱은 털을 그리지 않음) |

에디터 없이 컴파일만 보려면(2026-11-21 포트 확인 방법): Unity 가 만든 `unity/Library/Bee/artifacts/*/Assembly-CSharp.rsp` 의 참조로 에디터 동봉 Roslyn(`<Unity 6000.6.0f1>/Editor/Data/DotNetSdk/dotnet.exe exec .../DotNetSdk/sdk/8.0.318/Roslyn/bincore/csc.dll @rsp`)을 돌린다. rsp 의 소스 목록은 `Assets/` 의 `.cs`(Samples·TextMesh Pro·Plugins·XR 제외)로 바꾸고 `-out` 은 임시 폴더로 바꾼다(`Library/` 를 덮어쓰지 않게). 2026-11-21 기준 오류 0·경고 39(main 과 같음).

## 리깅 GLB (SMAL 기반)

AnimalLift(SMAL 계열 canonical 메시) 출력에 SMAL 뼈대·웨이트를 입힌 GLB. Mock 서버는 `backend/storage/results/sample-dog.glb` 를 내려주지만, 리포의 그 파일은 0 B 빈 파일이다(2026-11-25 확인). 리깅 GLB 는 아래 라이선스 때문에 리포에 없고, 각자 PC 에서만 이 자리에 둔다.

| 항목 | 값 |
|---|---|
| 뼈대 | 36개 (Root, Pelvis, Spine1\~5, Chest, 네 다리 각 4, Neck, Head, Jaw, Tail1\~7, Ear_L/R) |
| 클립 | `Idle`(4 s, 반복) · `Walk`(1 s, 반복, 제자리) · `TailWag`(0.5 s, 반복) · `HeadTilt`(3 s, 1회 후 Idle) · `Sit`(3 s, 1회 후 Idle). 앱은 `Sit`·`TailWag` 을 자체 클립으로 바꾼다(2026-12-01, `RuntimeModelLoader.ReplaceSit`·`ReplaceTailWag`) |
| 정점당 뼈 | 최대 4 (Unity 기본 Skin Weights 와 호환) |
| 좌표 | 머리 +Z, 발바닥 y = 0, 최장 축 1 m (GLB_SPEC 정규화) → 앱 Model Facing PlusZ, LongestAxis 0.6 |
| 텍스처 | 1장(`pet_body`), 기존 OBJ 와 같은 UV 라 털 지도 공용 |

- **SMAL 은 학술용 라이선스**라 리깅 GLB 도 파생물로 취급해 공개 레포에 커밋하지 않는다. `sample-dog.glb` 는 이미 추적 중인 파일이므로 `.gitignore` 만으로는 부족하다: 로컬은 `git update-index --assume-unchanged backend/storage/results/sample-dog.glb`, 레포에서 빼려면 백엔드 담당과 `git rm --cached` 후 `.gitignore`.
- 털 지도 전달(2026-11-21 안건 #4·#14 결정): 서버 GLB 하나(`base.glb`) 안 `extras.beside` 에 털 맵 두 장과 `furLength` 가 들어간다([GLB_SPEC §4.1](../docs/asset/GLB_SPEC.md)). 변환기·리깅 쪽은 PR #25 로 **[구현됨]**(브랜치 `feat/contract-v1.0` 에 합침, 2026-11-21 main 병합). 5차 부하 시험(2026-11-21)에서 볼륨 리포를 main `fe10683` 에 맞춘 Pod 가 만든 GLB 에 털 맵 두 장(`hair_length`·`hair_flow`)과 `furLength` 0.02041 이 들어 있었다 **[실험 결과]**([vm-5th](../docs/perf/load/2026-11-21_vm-5th.md) 1절 '털 맵 확인'). 운영에 붙이는 Pod 의 커밋은 세션마다 기록에 적는다(예: 2026-11-29 기기 세션 Pod `/healthz` `codeCommit` `d11c32c` — [기록](../docs/ops/data/2026-11-29_device-session/README.md). Pod 를 켤 때 main 을 받는 점은 [GLB_SPEC §4.1](../docs/asset/GLB_SPEC.md) '알려진 점'). 앱은 이 맵을 **작업 흐름(`JobManager` 가 내려받은 GLB 바이트)에서만** 읽는다(`RuntimeModelLoader.TryReadEmbeddedHair`). `ModelLoader` 의 Test Glb Url(URL·로컬 경로)로 연 GLB 는 안의 털 맵을 읽지 않으므로, 그 경로로 털을 보려면 지금처럼 Test Hair Length/Flow Url(로컬 PNG)을 함께 준다(먼저 앱에서 "처음부터"로 저장된 작업을 지운다). 서버 모델의 털은 2026-11-27 SM-S947N 에서 봤다 **[검증됨]** — 코·눈 털을 `BESIDE_HAIR_META` 로 고친 뒤 다시 확인, 2026-11-28 KST 보고([기록](../docs/ops/data/2026-11-27_obs-wave3-apply/README.md) '털 설정').
- 다음 단계: ① ~~리깅 모델 털 확인~~ (2026-11 연구용 프로젝트·SM-S947N, 브랜치 코드. main 에 옮긴 뒤로는 2026-11-27 운영 서버 모델·2026-12-01 엎드린 자세에서 다시 봄 — CHANGELOG 2026-12-01 '한계') ② Mock 서버 설정·.gitignore 정리 ③ ~~바닥 위 걷기(이동 + Walk)~~ — 2026-11-30 `PetWalker`(탭한 곳으로 걸어가기, 2026-12-01 기기 확인) ④ ~~GLB_SPEC 에 rigged 추가(노드·클립 이름, 정점당 뼈 4개 이하, 털 지도 전달)~~ — 2026-11-21 GLB_SPEC §3·§3.1(리깅은 선택 항목, 클립 이름 다섯 개)·§4.1(털 맵) ⑤ 추론 서비스에 "추론 → 리깅" 연결 ⑥ 실제 사진 E2E + 측정(리깅·털 켜고 끈 FPS 비교) ⑦ 사진·영상 자세 따라하기(확장).

## 기록: 폰 ↔ GPU PC real 서버 (2026-10 배치, 실제 모델 E2E 선행)

이 절은 2026-10 GPU PC 배치 때의 기록이다. **지금은 이 절 대신 운영 VM 을 쓴다**: 2026-11-28 부터 씬 기본 주소가 `https://beside-team.duckdns.org` 라 새로 설치한 앱은 그대로 쓰고, 전에 다른 주소를 저장한 폰은 앱 "서버 설정"에 이 주소를 저장한다. 연결 확인에서 `real,prod` 를 본다(HTTPS 라 "Allow downloads over HTTP" 가 필요 없다). 추론은 Runpod GPU Pod 가 켜져 있을 때만 돈다. 꺼져 있으면 서버는 작업을 최대 30분 PENDING 으로 두고 `INFERENCE_UNAVAILABLE` 로 끝내며, 앱은 그 전에 `maxWaitSeconds`(600 s) 가 지나 `WAIT_TIMEOUT` 을 보인다. 절차는 [deploy/README.md](../deploy/README.md) '폰 앱'·'Runpod Pod 쪽'. 이 경로로 기기에서 끝까지 본 기록은 2026-11-27 '기기 확인 E2'·2026-11-29 기기 측정 세션이다(위 '상태' 의 main 빌드 줄). 아래는 2026-10 GPU PC 배치 때의 절차다.

real 프로파일은 Spring 과 Python 추론 서비스가 **같은 PC(팀원 GPU PC)** 에서 돈다(결정 2026-10-05). 그 PC 에서 `.\scripts\run_real.ps1` 로 두 서버를 띄운다([backend/README.md](../backend/README.md) 'GPU PC 에 real 배치'). 앱 쪽에서 Mock 때와 달라지는 것:

1. `JobManager.baseUrl` = `http://<GPU PC IP>:8080`. 폰 브라우저에서 `/api/v1/healthz` 가 `"profile":"real","workerType":"real"` 을 보이면 연결된 것이다. 방화벽 8080 허용은 Mock 과 같다.
2. 수 분이 걸릴 수 있다. `maxWaitSeconds` 는 600 이다(코드·씬 기본값, 2026-11-21 REVIEW_CHECKLIST #7 로 그대로 확정). 서버가 추론 요청 하나를 기다리는 시간(`inference.timeout-ms`)은 이와 별개로 120 s 다(같은 날 600 s 에서 줄임). 앱의 대기는 서버 큐 대기(PENDING)도 포함한다: 서버는 `/infer` 를 한 번에 1건만 부르므로 두 사람이 동시에 올리면 뒤 작업은 앞 작업이 끝날 때까지 PENDING 이다.
3. `progress` 는 PROCESSING 동안 `null` 이다(추론 서비스가 진행률을 주지 않는다). 퍼센트 대신 `timings.queuedMs`/`processingMs` 로 경과 시간을 보여 준다.
4. 패스스루(`-SampleGlb`)로 띄운 서버는 어떤 사진을 올려도 같은 모델을 돌려준다 — 연동 확인용이지 결과가 아니다. 실제 모델이 돌 때만 `metrics.csv` 를 측정값으로 기록한다.

## API 사용 규칙 (v1)

- 업로드: `UnityWebRequest.Post(url, List<IMultipartFormSection>)` + `MultipartFormFileSection("photos", bytes, fileName, mime)`. 서버는 **파트의 Content-Type** 으로 jpeg/png/webp 를 검사하고, 공개 서버(prod, healthz `profile` 이 `real,prod`)는 사진마다 파일 앞 바이트(JPEG·PNG·WEBP 시그니처)도 본다(#17). real·prod 는 첫 장으로 대표 사진 검사도 해 400 코드 7개로 거절할 수 있다(#19) — 그래서 mock 에서 통과한 사진이 공개 서버에서 400 일 수 있다([ERROR_CODES.md](../docs/api/ERROR_CODES.md) '프로파일 차이'). 1~10장, 장당 ≤5MB, 전체 ≤20MB — `PhotoPicker` 가 갤러리 사진을 긴 변 1600px JPEG 로 재인코딩해 제한을 맞춘다.
- 202 응답의 `JobCreatedResponse.jobId` 를 쓴다(없으면 `Location` 헤더).
- 폴링 2초 간격(`pollingIntervalSeconds`), 최대 대기 600초(`maxWaitSeconds`).
- `COMPLETED` → `asset.url` 을 `baseUrl` 과 결합해 `DownloadHandlerFile` 로 `{jobId}-base.glb` 저장 → 매직 바이트 검증 → glTFast 로드. 같은 jobId 는 다시 받지 않는다.
- `FAILED` → `ErrorMessages.ForCode(error.code)` 문구, 재시도 가능하면 `POST /retry`.
- 503 `QUEUE_FULL`(안건 #21, 2026-11-21 결정, `api-v1.1`): `Retry-After`(초) 전에는 다시 보내지 않는다(`JobManager.RetryAvailableAt`, 그 전의 `Retry()`·`StartJob()` 은 아무것도 하지 않는다. "처음부터"(`ClearSavedJob`)는 이 시각을 남기고, 서버 주소를 바꾸면 지운다). 자동 재전송은 없고 사용자가 "다시 시도" 를 누른다. 생성 거절은 같은 사진·같은 `Idempotency-Key`, `/retry` 거절은 `/retry` 로 다시 보낸다.
- 모든 오류 응답은 `ErrorResponse` 봉투. 알 수 없는 `code`·`status` 는 일반 문구/`Unknown`.
- 배치 규칙은 [GLB_SPEC.md](../docs/asset/GLB_SPEC.md) §7: 생성기가 최장 축 1 m·머리 +Z·발바닥 원점으로 정규화하고, 앱은 최장 축 0.6 m 로 표시한다(`RuntimeModelLoader` 기본값). 털은 `base.glb` 안 털 맵(`extras.beside`, GLB_SPEC §4.1)으로 받는다 — 2026-11-21 결정(#4·#14)으로 `variant=hair` 는 계약에서 빠졌고 서버는 `hair` 를 400 `INVALID_REQUEST` 로 거절한다. 앱 코드의 `AssetVariant.Hair` 는 남아 있지만 쓰지 않는다.

## metrics.csv

- 위치: `Application.persistentDataPath/metrics/metrics.csv` — Android 에서는 `/storage/emulated/0/Android/data/<패키지명>/files/metrics/metrics.csv`.
- 헤더(순서 고정, [METRICS.md](../docs/METRICS.md)): `jobId,uploadMs,waitMs,downloadMs,loadMs,e2eMs,avgFps,minFps,memMB,device`
- `e2eMs` 는 업로드 시작부터 **첫 AR 배치(ObjectSpawner.objectSpawned)** 까지(미리보기·바닥 찾는 시간 포함). 배치 후 30초 FPS 를 샘플링한 뒤 한 줄을 쓴다. 에디터 FPS 는 기기와 다르므로 측정표는 기기 값으로 만든다.
- 회수: `adb pull /sdcard/Android/data/<패키지명>/files/metrics/metrics.csv .`
- 구간별 로그는 Logcat 에서 `BesideMetric` 으로 검색(JSON 한 줄, `stage`: upload / status_wait / download / model_load / ready / first_ar_display).
- 비교 실험 시 열을 늘리지 말고 조건(Wi-Fi / 터널, 리깅·털 on/off)을 jobId 별로 따로 기록한다.
- 기기 측정 세션 절차(기준 파일로 이번 세션 줄만 요약): [RUNBOOK](../docs/ops/RUNBOOK.md) '기기 측정 세션'.

## 직접 할 일

- 걸어가기 세부 경우 기기 확인(위 테스트 시나리오 '걸어가기' 의 [계획] 줄, 발 미끄러지면 `PetWalker.SpeedMultiplier`). "브랜치 Unity 포트 다시 시험" 표의 남은 줄(FurLab·쉘 수 자동 조절·모델 교체 메모리 등). 화질 옵션 UI, 중저가 기기 털 측정.
- 실패 시나리오 기기 확인 (PLAN 3·4단계). 기기 `metrics.csv` 남은 2회. Wi-Fi 와 터널의 업로드·다운로드 시간 비교.
- 계약 회의: ~~GLB_SPEC rigged, 털 지도 전달 방식~~(2026-11-21 결정: 리깅은 선택 항목, 털 맵은 `base.glb` 안 — GLB_SPEC §3.1·§4.1), 서버 인증(터널 공개 대비). `sample-dog.glb` 0 B 는 알려진 한계로 둔다(위 '흐름 사전 점검').
- 크래시 수집(Sentry 또는 Firebase Crashlytics) 연결, 측정값 서버 전송 방식.
