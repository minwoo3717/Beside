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
- Python: venv `$env:TEMP\beside-venv` 에 fastapi·httpx·python-multipart·numpy·Pillow 가 이미 있다(2026-11-28 Claude Code 가 설치, `generation/tools` 시험 24개 통과 확인). 언제나 `& "$env:TEMP\beside-venv\Scripts\python.exe" -I ...` 로 부른다. 전역 `python`·`py` 와 `pip install` 은 쓰지 않는다(승인이 거절된다). 패키지가 더 필요하면 멈추고 보고한다. CI 는 Python 3.10 이므로 3.10 문법만 쓴다.
- `.ps1` 실행: 이 PC 의 실행 정책은 Restricted 이고 `-ExecutionPolicy Bypass` 는 거절된다. 우회하지 않는다. `.ps1` 은 구문 분석만 한다: `[System.Management.Automation.Language.Parser]::ParseFile(<경로>, [ref]$null, [ref]$errs)` 로 오류 0. 실제 실행 확인은 리뷰 때 Claude Code 가 한다. 커밋 메시지와 보고에는 "실행 확인: Claude Code 리뷰에서" 라고 적는다.
- 서버를 띄워 확인할 때는 8080 대신 18080 같은 다른 포트를 쓰고, 끝나면 띄운 프로세스만 끈다.
- Unity 6000.6.0f1: `C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe`. 이 PC 에는 Android 모듈이 없다. batchmode 컴파일 확인은 에디터가 이 프로젝트를 열고 있지 않을 때만 한다. batchmode 가 바꾼 `unity/ProjectSettings` 는 커밋하지 않는다. 스크립트 파일을 지우고 새로 만들지 않는다(.meta GUID).
- adb·runpodctl 은 PATH 에 없다.

## 승인이 막히지 않게 (2026-11-28 밤 실행에서 거절된 것)
- 커밋은 세 번의 명령으로 나눈다. ① `git add <경로>` ② `git diff --cached --name-only` 로 이 조각 파일만 있는지 확인 ③ `git commit -m ...`. add 와 commit 을 한 줄에 묶지 않는다.
- 커밋 전에 그 조각 프롬프트의 '검증' 을 모두 마친다. 끝내지 못한 검증이 있으면 커밋하지 말고 멈춰서 보고한다.
- 커밋이나 다른 동작이 거절되면 다시 시도하지 않는다. 바꿔 말하거나 쪼개서 다시 보내지도 않는다. **되돌리지도 않는다**(작업 트리를 그대로 두면 Claude Code 가 리뷰하고 커밋한다). 그 조각을 멈추고 보고한다. 다음 조각은 새 채팅에서 시작한다.
- 리포 밖으로 파일을 복사하지 않는다(백업 포함). 로그 파일은 `scripts/out/` 안에 새 이름으로만 만든다. 있는 파일을 덮어쓰지 않는다.
- 프롬프트가 읽으라고 한 파일과 그 파일이 직접 부르는 파일만 읽는다. 그 파일은 전체를 읽어도 된다(프롬프트의 줄 번호는 볼 곳 안내일 뿐 읽기 제한이 아니다. 2026-11-29 WP5-2 가 "지정 부분만" 이유로 거절됐다). 검색은 경로를 좁혀서 한다(`-s scripts`, `generation/tools/*.py` 처럼). 리포 전체를 `.` 패턴으로 검색하지 않는다.
- Unity batchmode 컴파일 확인은 해도 된다(에디터가 닫혀 있을 때). 끝난 뒤 `git status` 에 새로 생긴 `unity/ProjectSettings` 변경은 스테이징하지 않는다.

## 시험 명령 (CI = `.github/workflows/backend-ci.yml`)
- backend `cd backend; .\gradlew.bat test` · Mock UI `node --test backend/src/test/js/mock-mvp.test.cjs`
- 추론 서비스 `python -I -m unittest discover -s generation/inference_service -p test_app.py`(venv)
- 평가 도구 `python -I -m unittest discover -s generation/tools -p "test_*.py"`(venv, 지금 24개)
- 운영 스크립트 `scripts/test_*.sh`, `deploy/runpod/test_start_pod_supervisor.sh`
- 새 시험을 만들면 CI 파일의 알맞은 단계에 한 줄 추가한다.

## 끝나면 보고
바꾼 파일 / 돌린 시험과 결과(통과 수) / 커밋 해시·메시지 / [구현됨]·[계획] 구분 / 못 한 것과 이유 / 사람이 할 일.
