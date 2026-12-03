# docs/ops/data — 운영·훈련 원시 기록

운영 VM·GPU Pod·스테이징 복제본에서 한 적용·훈련·확인의 원시 기록이다. 운영 문서의 [실험 결과] 근거이고, 작성 때 그대로 둔다.

- 폴더 이름과 파일 경로는 문서와 분석 스크립트(예: `docs/perf/load/data/2026-11-21_vm-5th-analysis/g5_analyze.py` 가 `2026-11-21_drills` 를 읽음)가 그대로 쓴다. 옮기거나 이름을 바꾸지 않는다.
- k6 부하 실행 폴더는 여기가 아니라 [../../perf/load/data/](../../perf/load/data/) 에 있다. 스테이징 훈련의 k6 실행(`2026-11-25_1743-s1a` ~ `2026-11-25_1856-s2d`)도 그쪽이다.
- 폴더 안의 스크립트는 결과를 다시 계산하거나(`analyze_drills.py`) 훈련 환경을 다시 꾸미는(`staging_drill_setup.sh`·`s2_probe.py`) 재현용이다. 운영 VM 에서 실행하지 않는다.

| 폴더 | 무엇 | 설명 문서 |
|---|---|---|
| [2026-11-20_failure-drills/](2026-11-20_failure-drills/) | 2026-11-20 장애 훈련 FD1~FD18 원자료: 탐침·작업 흐름(`client/`), 주입·관찰 시각과 backend 로그(`vm/`), 대응 배포 뒤 2차 확인(`window2/`), 분석 스크립트 `analyze_drills.py` 와 출력 | [../2026-11-20_failure-drills.md](../2026-11-20_failure-drills.md) |
| [2026-11-21_drills/](2026-11-21_drills/) | 5차 부하 시험 때 다시 재현한 FD16b·F1b·FD9·FD5 원자료(`client/`·`vm/`, 훈련 backend·훈련 수집기) | [../../perf/load/2026-11-21_vm-5th.md](../../perf/load/2026-11-21_vm-5th.md) 7절·12절, 요약은 [../2026-11-20_failure-drills.md](../2026-11-20_failure-drills.md) |
| [2026-11-25_demo-gpu-rehearsal/](2026-11-25_demo-gpu-rehearsal/README.md) | 발표 당일 GPU 절차 리허설 1회: 새 Pod 생성 → VM 이 `UP` 을 본 시간, 작업 결과 | [../RUNBOOK.md](../RUNBOOK.md) '발표 당일 GPU 절차' |
| [2026-11-25_redundancy-design/](2026-11-25_redundancy-design/) | 이중화 설계 조사 원문 5개(제약 `00-constraints.md`, 설계안 D1·D2·D3, 종합 `90-synthesis.md`). 측정 데이터가 아니라 2026-11-25 읽기 전용 조사 원문이고 작성 때 그대로다(종합의 개인 정산 줄만 '리포 밖' 한 줄로 바꿈) | [../REDUNDANCY.md](../REDUNDANCY.md) 6절 |
| [2026-11-26_failover-prep/](2026-11-26_failover-prep/README.md) | 계획 전환 준비: 대기 VM 을 운영 커밋에 맞추기(`sync_standby.sh` 로그), Tailscale 로그인 전후 `DRY_RUN` | [../RUNBOOK.md](../RUNBOOK.md) '대기 서버로 넘기기·되돌리기', [../REDUNDANCY.md](../REDUNDANCY.md) 6절 |
| [2026-11-26_failover-drills/](2026-11-26_failover-drills/README.md) | 계획 전환 훈련 D-1(운영 → 대기)·D-3(되돌리기) 원자료: 스크립트 로그, 단계별 타임라인 TSV, 바깥 탐침의 끊김 | [../2026-11-26_failover-drills.md](../2026-11-26_failover-drills.md) |
| [2026-11-26_pod-log-check/](2026-11-26_pod-log-check/README.md) | 배포 창 2 뒤 실제 GPU Pod 에서 추론 서비스 로그와 작업 한 건의 트레이스 확인 | [../../../generation/inference_service/README.md](../../../generation/inference_service/README.md) |
| [2026-11-26_staging-drills/](2026-11-26_staging-drills/) | 스테이징 '터뜨려 보기' S1(과부하)·S2(backend 앞 지연) 원자료: 알림 수집 로그, 주입 시각, 컨테이너 통계, 재현 파일 | [../2026-11-26_staging-drills.md](../2026-11-26_staging-drills.md), 사후 보고서 [../postmortems/](../postmortems/) |
| [2026-11-27_obs-wave3-local/](2026-11-27_obs-wave3-local/README.md) | 관측 보강 E1: 로컬 mock 서버에서 앱처럼 보낸 이벤트·퍼널 응답 | [../../../deploy/README.md](../../../deploy/README.md) 관측 보강 절 |
| [2026-11-27_obs-wave3-apply/](2026-11-27_obs-wave3-apply/README.md) | 관측 보강 운영 적용: 배포 창 3(main `e222ec1`), Pod 확인 E4(한 trace), 기기 확인 E2(이벤트 43건) | [../SLO.md](../SLO.md), [../RUNBOOK.md](../RUNBOOK.md) '문의 번호로 한 요청 따라가기', [../../../deploy/README.md](../../../deploy/README.md) 관측 보강 절 |
| [2026-11-29_device-session/](2026-11-29_device-session/README.md) | 첫 실기기 측정 세션: SM-S947N, 운영 서버, 앱 `metrics.csv` 측정 8회와 요약 | [../RUNBOOK.md](../RUNBOOK.md) '기기 측정 세션', [../../../report/2026-11-27_measurements.md](../../../report/2026-11-27_measurements.md) 3절 |
