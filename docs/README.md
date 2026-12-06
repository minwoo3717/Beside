# docs — 설계 · 계약 · 운영 · 측정 문서 색인

Beside 의 설계·계약·운영·측정 문서를 모은 폴더다. 보고서·발표 자료는 [../report/](../report/README.md), 실험 기록 원본은 [../generation/experiments/](../generation/experiments/README.md)(3D 생성)와 [../unity/experiments/](../unity/experiments/README.md)(앱)에 있다. 파일을 옮기지 않고 이 색인만 둔다. `api/openapi.yaml`·`api/ERROR_CODES.md`·`METRICS.md`·`ops/RUNBOOK.md` 는 시험·코드가 경로로 읽으므로 옮기지 않는다.

## 읽는 순서

1. [최종보고서](../report/최종보고서.md) — 문제와 목표, 시스템 구성, 구현, 실험, 결과와 한계를 한 문서로.
2. [ARCHITECTURE.md](ARCHITECTURE.md) — 시스템 그림(mermaid), 데이터 흐름, `mock | real` 프로파일.
3. [CONTRACT.md](CONTRACT.md) — 계약 통합본. 원본은 [api/openapi.yaml](api/openapi.yaml)(API v1)과 [asset/GLB_SPEC.md](asset/GLB_SPEC.md)(GLB 에셋).
4. 실험·측정 — [발표 수치와 측정표](../report/2026-11-27_measurements.md), 측정 항목 이름 [METRICS.md](METRICS.md), 서버 성능·부하 [perf/](perf/README.md), 3D 생성 [generation/experiments](../generation/experiments/README.md), 앱 [unity/experiments](../unity/experiments/README.md).
5. 운영 — 장애 대응 [ops/RUNBOOK.md](ops/RUNBOOK.md), 이중화 [ops/REDUNDANCY.md](ops/REDUNDANCY.md), 목표 [ops/SLO.md](ops/SLO.md), 훈련 기록(아래 표). 배포 절차는 [../deploy/README.md](../deploy/README.md).
6. 계획·점검 — 단계·완료 기준 [PLAN.md](PLAN.md), 남은 일·점검표 [CHECKLIST.md](CHECKLIST.md)(맨 위 '최종 점검 결과' 가 2026-12-02 요약), 시험 한눈에 [TESTING.md](TESTING.md).

## 파일 · 폴더

| 위치 | 내용 |
|---|---|
| [CONTRACT.md](CONTRACT.md) | 계약 통합본: API·오류 코드·GLB·측정·`/infer`·변경 규칙을 사람이 읽는 한 파일로 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 시스템 그림, 데이터 흐름, 프로파일 |
| [PLAN.md](PLAN.md) | 단계별 계획·주차·담당·완료 기준(DoD) |
| [CHECKLIST.md](CHECKLIST.md) | 점검표: 단계별 DoD 에서 빠진 것, 트랙별 할 일, 문서 불일치 |
| [METRICS.md](METRICS.md) | 세 트랙이 같은 이름으로 쓰는 측정 항목 |
| [TESTING.md](TESTING.md) | 시험 한눈에: 명령·대상·CI 단계·로컬 전용 이유, 문서를 읽는 시험 |
| [api/](api/) | [openapi.yaml](api/openapi.yaml)(API v1 단일 진실 공급원, 계약 테스트가 읽음), [ERROR_CODES.md](api/ERROR_CODES.md)(`error.code` 와 앱 문구, 시험이 읽음), [CHANGELOG.md](api/CHANGELOG.md)(계약 변경 이력, 태그 `api-v1.x`), [REVIEW_CHECKLIST.md](api/REVIEW_CHECKLIST.md)(계약 안건과 결정) |
| [asset/](asset/GLB_SPEC.md) | GLB 에셋 계약 `GLB_SPEC.md` |
| `deploy/` | 배포 기록: 운영 VM 에 언제 무엇을 배포했는지 [DEPLOY_LOG.md](deploy/DEPLOY_LOG.md), [2026-11-13 GCP 첫 배포](deploy/2026-11-13_gcp-first-deploy.md), [2026-11-17 Runpod 연결](deploy/2026-11-17_runpod-connect.md). 절차는 루트 [../deploy/README.md](../deploy/README.md) |
| `ops/` | 운영: [RUNBOOK](ops/RUNBOOK.md)(장애 대응), [SLO](ops/SLO.md), [REDUNDANCY](ops/REDUNDANCY.md)(이중화), [POSTMORTEM_TEMPLATE](ops/POSTMORTEM_TEMPLATE.md). 훈련 기록: [2026-11-20 장애 훈련](ops/2026-11-20_failure-drills.md), [2026-11-26 스테이징 훈련](ops/2026-11-26_staging-drills.md), [2026-11-26 계획 전환 훈련](ops/2026-11-26_failover-drills.md), [2026-11-27 backend 정지](ops/2026-11-27_backend-stop.md). 사후 분석 `postmortems/`, 원시 기록 [data/](ops/data/README.md) |
| `media/` | 루트 README 첫 화면의 앱 시연 GIF [beside-demo.gif](media/beside-demo.gif)(320×694, 56.5 s, 약 21 MB) |
| `perf/` | 성능: 백엔드 단독 성능 [README](perf/README.md)(보고서 PDF, `notes/`, `data/`), VM 부하 시험 `load/`(1~5차, 큐 상한, [TRAFFIC_MODEL](perf/load/TRAFFIC_MODEL.md), `data/`) |
| `preprocess/` | [대표 사진 검사 첫 측정](preprocess/2026-11-05_photo-check.md)과 `data/` |
| `review/` | [2026-10-31 전체 코드 리뷰](review/2026-10-31-code-review.md) |

## 상태 표기

기본 규칙은 루트 [CLAUDE.md](../CLAUDE.md) '상태 표기 규칙'이다. 아래는 리포 문서에서 쓰는 보조 표기까지 모은 것이다. 문서 머리말에 따로 정의한 표기가 있으면 그 문서의 정의를 따른다.

| 표기 | 뜻 |
|---|---|
| **[구현됨]** | 코드와 테스트가 이 리포에 있고 실행된다 |
| **[적용]** · **[구현됨: 적용]** | 운영(VM·GPU Pod)에 켜 두었다. 언제·어느 커밋인지 기록 링크를 함께 적는다 |
| **[실험 결과]** | 측정값과 조건이 `generation/experiments/`, `unity/experiments/` 또는 `docs/` 에 기록돼 있다 |
| **[실험 결과: 참고, 사람 평가 아님]** | AI(Claude) 채점처럼 기록은 있지만 판정에 쓰지 않는 값 |
| **[계산]** | 측정값으로 계산한 값 |
| **[가정]** · **[파생]** | 팀이 정한 비율·크기, 그리고 [가정]과 공식으로 계산한 값([TRAFFIC_MODEL](perf/load/TRAFFIC_MODEL.md)) |
| **[가설]** | 확인하지 않은 해석·원인 추정 |
| **[제안값]** | 계약 회의에서 확정하기 전의 임시 기준 |
| **[계획]** | 아직 하지 않았다 |
| **[사람]** | 사람이 해야 하는 일(콘솔·기기·계정·회의). 주로 [CHECKLIST.md](CHECKLIST.md) |
| **[검증됨]** | (Unity) 팀원이 에디터 또는 실기기에서 확인했다. 날짜·기기를 함께 적는다 |
| **[미검증]** | (Unity) 코드는 main 에 있고 컴파일만 확인했다 |
| **[참고용]** | (Unity) 화면 확인을 대신하지 않는 참고 자료(디자인 UI 웹 재현) |
