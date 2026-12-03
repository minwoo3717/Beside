# 운영 VM 배포 기록

운영 VM `beside-vm`(`~/Beside`)에 무엇을 언제 배포했는지 최신 것부터 적는다. 절차는 [deploy/README.md](../../deploy/README.md) 이고, 이 기록은 그 문서의 '코드' 행과 '지금 상태(2026-11-13)' 문단에 쌓였던 이력을 2026-12-02 에 옮긴 것이다(문장은 옮기기 전 그대로). 시각은 UTC 다. 이 기록의 배포는 모두 **[구현됨: 적용]** 이다.

## 지금 (2026-12-02)

- VM 의 `~/Beside` 는 `main` `e222ec1`(배포 창 3, 2026-11-27)이다. 그 뒤 운영 VM 은 다시 배포하지 않았다: 2026-11-29 기기 세션 때 VM `git log -1` 이 `e222ec1` 이었고([기록](../ops/data/2026-11-29_device-session/README.md)), 2026-12-02 부터 배포 동결이다(태그 `demo-1204` = `eca4e59`, [deploy/FREEZE](../../deploy/FREEZE) '운영 VM 재배포 없음', [deploy/README.md](../../deploy/README.md) '배포 동결').
- 추론 서비스 변경(PR #11, PR #20 의 `loadError`·`busyForMs`·감독 루프)은 VM 이 아니라 Pod 에서 돈다.

## 배포 목록 (최신 먼저)

| 시각 (UTC) | 커밋 | 무엇을 했나 |
|---|---|---|
| 2026-11-27 14:59~15:02 | `e222ec1`(PR #42, 배포 창 3) | alloy 다시 만듦·prometheus 재시작·`deploy_vm.sh` 로 backend·grafana 재시작, 되돌리기 이미지 `beside-backend:rollback-2569998`. [기록](../ops/data/2026-11-27_obs-wave3-apply/README.md) |
| 2026-11-27 08:08:31~08:10:18 | `2569998`(PR #40) | `scripts/deploy_vm.sh`: backend 만 다시 만듦, 배포 직전 대기열 0, 공개 경로 63/63, backend 정지 1.18 s·종료 코드 143 — [backend-stop](../ops/2026-11-27_backend-stop.md). 그 사이 main 의 PR #39 는 `unity/` 만 바꿨다. 대기 VM `beside-standby` 도 같은 날 08:14~08:16 UTC `scripts/sync_standby.sh` 로 `2569998` 에 맞췄다(이미지 빌드·받기, 아무것도 띄우지 않음, 끝나고 임시 외부 IP 뗌) |
| 2026-11-26 00:04:32 | `a44b3ed`(PR #35, 배포 창 2) | `git pull --ff-only`, tempo 00:04:38 처음 띄움, backend 00:07:33 다시 만듦, alloy·grafana 00:08:17. 되돌리기용 이미지 `beside-backend:rollback-d5f4a32` |
| 2026-11-25 17:16~17:21 | `d5f4a32`(PR #34, 배포 창 1) | backend·caddy·prometheus·grafana 다시 만듦, loki·alloy 처음 띄움 |
| 2026-11-22 07:05:35 | `625c2a5`(PR #30 병합 뒤) | backend 컨테이너 07:07:56 UTC 다시 만듦. 2026-11-25 확인: VM `git reflog`·`docker inspect`. main 의 그 뒤 커밋(PR #31)은 `unity/` 만 바꿨다 |
| 2026-11-21 01:06 | `fe10683`(`api-v1.1`) | 5차 부하 시험 전 |
| 2026-11-20 15:50:40~15:53:14 | `7230dea`(PR #22) | backend 만 다시 빌드·다시 만듦 |
| 2026-11-20 05:32:32~05:33:49 | `ce1a685`(PR #18·#20) | caddy 컨테이너는 이때 만든 그대로였다(배포 창 1 에서 다시 만들기 전까지) |

'코드' 행의 목록은 위에서 끝났다. 그 전 배포는 다른 기록에 흩어져 있어 출처와 함께 모은다.

| 날짜 | 커밋 | 무엇을 했나 · 출처 |
|---|---|---|
| 2026-11-19 (UTC) | 리포 HEAD `a9aa091`, backend 이미지는 `3b12c7b` 내용 | 4차 부하 시험 때의 VM 상태. `a9aa091` 은 추론 서비스만 바꿨다 — [4차](../perf/load/2026-11-20_vm-4th.md) '서버 코드' 행 |
| 2026-11-18 | `b6c0e6c` | PR #5 병합 뒤 VM 을 main `b6c0e6c` 로 바꾸고 `deploy/Caddyfile` 로컬 수정은 되돌렸다 — [docs/CHECKLIST.md](../CHECKLIST.md), [1차 부하 시험](../perf/load/2026-11-18_vm-1st.md) '서버 코드' 행. 서버 이름이 든 Discord 메시지(`NOTIFY_INFERENCE_LABEL`)는 이 배포부터다([deploy/README.md](../../deploy/README.md) '상태' 표) |
| 2026-11-17 | — | Tailscale 설치와 Runpod Pod 전환(아래 '2026-11-13 ~ 17') |
| 2026-11-13 | `feat/preprocess` 브랜치 | 첫 배포(아래 '2026-11-13 ~ 17', [첫 배포 기록](2026-11-13_gcp-first-deploy.md)) |

## 2026-11-13 ~ 17 (옮기기 전 '지금 상태(2026-11-13)' 문단)

공개 주소에서 HTTPS·Basic 인증·404 규칙·전체 흐름(스텁)·재부팅 복구·`deploy_vm.sh beside-gcp` 를 확인했다. 수치와 보안 감사 결과는 [2026-11-13_gcp-first-deploy.md](2026-11-13_gcp-first-deploy.md). 감사 뒤 강화한 `deploy/Caddyfile` 은 VM 의 `~/Beside` 에 **로컬 수정**으로 들어가 있다. 이 강화는 `deploy/gcp` → `main` PR 로만 들어가고 `feat/preprocess` 에서 pull 해도 오지 않으므로, PR 이 병합되기 전에는 VM 의 Caddyfile 을 되돌리지 않는다. 병합 뒤 VM 에서 `git checkout deploy/Caddyfile && git checkout main && git pull --ff-only`, 그다음 개발 PC 에서 `scripts/deploy_vm.sh beside-gcp`(main 의 compose 변경으로 컨테이너가 다시 만들어진다). 2026-11-17 에 VM 에 Tailscale 을 설치하고(apt 저장소, `beside-vm` 100.98.76.5) `INFERENCE_BASE_URL` 을 Runpod Pod(100.83.86.62:8002)로 바꿨다. 이전 값은 `deploy/.env.bak-20261117-stub` 에 있고 스텁 컨테이너 `beside-stub` 는 되돌릴 때를 위해 남겨 두었다.

- 그 뒤: 감사 뒤 강화한 Caddyfile 은 PR #5 로 main 에 들어갔고 VM 의 로컬 수정은 되돌렸다(위 절차).
- Runpod Pod 연결 기록은 [2026-11-17_runpod-connect.md](2026-11-17_runpod-connect.md).

## 다른 배포 기록

- 운영 대응(R1~R5) 설치 시각과 확인 결과: [deploy/README.md](../../deploy/README.md) '운영 대응 설치' 의 '적용 기록' 표.
- 로그·알림·추적(배포 창 1~3)의 적용 순서와 확인: [deploy/README.md](../../deploy/README.md) '로그 · 알림 (2026-11-26)' 의 '적용 기록'.
- 대기 VM 동기화·전환 훈련: [docs/ops/data/2026-11-26_failover-prep/README.md](../ops/data/2026-11-26_failover-prep/README.md), [docs/ops/2026-11-26_failover-drills.md](../ops/2026-11-26_failover-drills.md).
