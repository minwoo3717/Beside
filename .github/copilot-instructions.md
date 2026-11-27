# Beside — Copilot 작업 규칙

중앙대 캡스톤 "Beside"(사진 → 반려동물 3D GLB → Unity AR) 모노레포다. 발표 2026-12-04, 배포 동결 2026-12-01.

## 먼저 읽기
- 공통 규칙 `CLAUDE.md`, 트랙 규칙 `backend/CLAUDE.md`·`unity/CLAUDE.md`·`generation/CLAUDE.md` 중 작업과 관련된 것.
- 남은 일 목록 `docs/CHECKLIST.md` 0절.

## 규칙
- 상태 표기: [구현됨](코드·시험이 있고 돈다) / [실험 결과](측정값과 조건이 기록됨) / [계획](안 함). 실행·측정하지 않은 것을 했다고 쓰지 않는다. 숫자를 지어내지 않는다.
- 계약 파일(`docs/api/openapi.yaml`, `docs/asset/GLB_SPEC.md`, `docs/METRICS.md`, `docs/CONTRACT.md`)은 응답 필드 **추가**만 한다(커밋 메시지에 한 줄). 이름·타입·enum·상태 코드 변경이나 삭제가 필요하면 멈추고 보고한다.
- 시험 먼저 쓰고, 기존 시험을 깨지 않는다. 시험을 바꿔야 하면 이유를 커밋 메시지에 적는다.
- 커밋은 파일 3~5개 단위, 메시지 `feat|fix|docs|test|chore: [트랙] 무엇을 — 왜`.
- 스테이징은 `git add <경로>` 로 고른 파일만. `git add -A`·`git add .`·`git commit -a` 금지.
- 건드리지도 올리지도 않는 파일(사용자 미커밋): `unity/ProjectSettings/**`, `OVERNIGHT_REVIEW_2026-10-31.md`, `claudecode_bootstrap_prompt.md`, `docs/budget/`, `docs/perf/data/2026-11-01_2156_socar/`, `docs/perf/versions-socar.json`.
- 문서·주석은 한국어로, 기존 문서처럼 짧은 평서문("~다")으로 쓴다. 식별자·커밋 접두사는 영어.

## 하지 말 것
- `git push`, PR, 태그, 브랜치 바꾸기, main 에 커밋.
- 운영에 닿는 실행: `ssh`(beside-gcp, 34.64.91.254, 대기 VM), `scripts/deploy_vm.sh`·`failover_vm.sh`·`sync_standby.sh`, `deploy/gcp/*.sh`(DRY_RUN 아닌 것), `gcloud`(`--help` 제외), Runpod, beside-team.duckdns.org 로 요청. 이런 스크립트는 만들고 가짜(stub) 시험으로만 확인한다. 실제 실행은 사람이 한다.
- 비밀값(토큰·비밀번호·Basic 인증·메일 주소)을 파일·로그·명령 인자에 남기기. `deploy/.env` 읽기·쓰기.
- 큰 파일(GLB·사진·영상·APK) 커밋, 인터넷에서 파일 내려받기.

## 이 PC 환경 (Windows 11, OneDrive 아래 한글 경로)
- 터미널은 PowerShell 5.1: `&&` 대신 `;` 와 `if ($?) { }`.
- `.ps1` 은 UTF-8 **BOM 포함**으로 저장한다(BOM 이 없으면 5.1 이 CP949 로 읽어 한글 줄이 깨진다).
- `.sh` 는 LF(`.gitattributes`). bash 시험은 `& "C:\Program Files\Git\bin\bash.exe" scripts/test_x.sh`. 프로세스·시그널 동작은 Git Bash 결과를 믿지 말고 CI(ubuntu)에 맡긴다.
- Python: 전역 3.14 에는 fastapi 가 없다. 리포 밖 venv 를 쓴다: `python -m venv $env:TEMP\beside-venv` 뒤 `& $env:TEMP\beside-venv\Scripts\pip install fastapi httpx python-multipart pillow numpy`. 도구는 `python -I` 로 돌린다. CI 는 Python 3.10 이므로 3.10 문법만 쓴다.
- 서버를 띄워 확인할 때는 8080 대신 18080 같은 다른 포트를 쓰고, 끝나면 띄운 프로세스만 끈다.
- Unity 6000.6.0f1: `C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe`. 이 PC 에는 Android 모듈이 없다. batchmode 컴파일 확인은 에디터가 이 프로젝트를 열고 있지 않을 때만 한다. batchmode 가 바꾼 `unity/ProjectSettings` 는 커밋하지 않는다. 스크립트 파일을 지우고 새로 만들지 않는다(.meta GUID).
- adb·runpodctl 은 PATH 에 없다.

## 시험 명령 (CI = `.github/workflows/backend-ci.yml`)
- backend `cd backend; .\gradlew.bat test` · Mock UI `node --test backend/src/test/js/mock-mvp.test.cjs`
- 추론 서비스 `python -I -m unittest discover -s generation/inference_service -p test_app.py`(venv)
- 평가 도구 `python -I -m unittest discover -s generation/tools -p "test_*.py"`
- 운영 스크립트 `scripts/test_*.sh`, `deploy/runpod/test_start_pod_supervisor.sh`
- 새 시험을 만들면 CI 파일의 알맞은 단계에 한 줄 추가한다.

## 끝나면 보고
바꾼 파일 / 돌린 시험과 결과(통과 수) / 커밋 해시·메시지 / [구현됨]·[계획] 구분 / 못 한 것과 이유 / 사람이 할 일.
