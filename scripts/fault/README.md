# scripts/fault — 장애 훈련 도구

운영 VM 에서 장애를 실제로 일으켜 감지·복구 시간과 잃은 데이터를 잰 도구다. 주입마다 자동 되돌림을 먼저 걸고, 운영 backend·기존 스텁·운영 볼륨에는 닿지 않게 하려고 만들었다(커밋 `91cd655`, 2026-11-20). caddy 는 운영과 같은 컨테이너라 `fd7` 은 운영 caddy 를 죽인다 — 그래서 부하 시험과 같은 공지·창에서만 한다(아래 '지키는 것'). 결과는 아래 '결과 기록'.

| 파일 | 어디서 | 하는 일 | 지금 쓰나 |
|---|---|---|---|
| [vm_drill.sh](vm_drill.sh) | 운영 VM(`~/fault` 로 복사해서) | 훈련 backend 띄우기(부하 덮어쓰기 + 훈련 덮어쓰기), 장애 주입(FD1·FD2·FD4·FD5·FD7·FD10·FD11·FD12), 시각 기록(`mark`)·로그 모으기(`collect`) | **일회성** — 2026-11-20 장애 훈련과 2026-11-21 5차 부하 시험의 장애 재현에 썼다. 기록을 다시 만들 때만 쓴다 |
| [drill_client.py](drill_client.py) | GCP 밖(Runpod CPU Pod. 머리말: 개발 PC 에서는 돌리지 않는다, k6 와 같은 규칙) | 1초마다 공개 healthz 를 묻는 외부 탐침(`run`), 정한 간격의 실제 작업 흐름, 표지 작업 만들기(`mark`)·살아남았는지 보기(`check`). 표준 라이브러리만 쓴다 | 대기 VM 전환 절차([RUNBOOK](../../docs/ops/RUNBOOK.md) '대기 서버로 넘기기·되돌리기')와 2026-11-26 전환 훈련에서도 썼다 |

명령과 인자는 각 파일 머리말에 있다. `vm_drill.sh` 를 인자 없이 실행하면 머리말(명령 목록)을 출력하고 종료 코드 2 로 끝난다.

## vm_drill.sh 를 VM 에서 쓰려면

- 이 폴더를 VM 의 `~/fault` 로 복사한다. `~/Beside` 의 브랜치는 바꾸지 않고(운영 compose 의 원본이다), 훈련 중에는 `--build` 하지 않는다(머리말).
- 훈련 덮어쓰기 [deploy/loadtest/docker-compose.drill.yml](../../deploy/loadtest/docker-compose.drill.yml)(FD4 는 [docker-compose.drill-loop.yml](../../deploy/loadtest/docker-compose.drill-loop.yml) 도)을 같은 `~/fault` 에 복사한다. 스크립트가 `~/fault/docker-compose.drill.yml` 을 붙인다.
- `~/lt-env.sh` 가 있어야 한다(18행이 `source` 한다). 이 파일은 리포에 없다. 18행 주석대로 `cd ~/Beside` 와 변수 `C`(운영 compose)·`L`(C + 부하 덮어쓰기)·`D`(공개 주소)를 둔다. 아래는 [deploy/loadtest/README.md](../../deploy/loadtest/README.md) '1. 운영 백업' 의 같은 이름 줄로 다시 쓴 것이다. 그때 VM 의 원본 파일과 같은지는 확인하지 않았다.

  ```bash
  cd ~/Beside
  C="docker compose -f deploy/docker-compose.yml --env-file deploy/.env --profile monitoring"
  L="$C -f deploy/docker-compose.loadtest.yml"
  D=https://beside-team.duckdns.org   # hz() 가 --resolve beside-team.duckdns.org:443:127.0.0.1 로 VM 안에서 부른다
  ```

- 스텁 쪽: `init` 은 `~/beside-stub/stub.env` 에서 훈련 전용 토큰 파일 `~/fault/stub-drill.env`(권한 600)를 만들고, `stub` 은 이미지 `beside-stub:local` 과 `~/beside-stub/sample.glb` 로 `beside-stub-drill` 컨테이너를 `beside_default` 망에 띄운다.
- `up pod` 와 `fd10` 은 GPU Pod 주소를 환경 변수 `POD_IP` 로 받는다. 없으면 2026-11 부하 시험·훈련 때 Pod 의 tailnet 주소 `100.83.86.62` 를 쓴다([deploy/loadtest/README.md](../../deploy/loadtest/README.md), 그 Pod 는 지웠다). 다른 Pod 면 `POD_IP=<tailnet IP>` 를 붙여 부른다.
- git 에 실행 비트가 있다(모드 100755). VM 으로 복사할 때 비트가 빠지면 `bash ~/fault/vm_drill.sh <명령>` 으로 부른다. 주입은 `sudo`(kill, iptables, tc, systemd-run, mount)를 쓴다.

지키는 것:

- 부하 시험과 같은 창에서만 한다: 팀 공지, 운영 백업, 운영 backend 를 내린 동안([deploy/loadtest/README.md](../../deploy/loadtest/README.md) '지키는 것'), VM 감시의 점검 표시([deploy/README.md](../../deploy/README.md) '운영 대응 설치' 7번).
- backend 에 주입하는 명령(`fd1`·`fd2`·`fd5-wipe`)은 먼저 backend 컨테이너가 부하 볼륨(`beside-loadtest-storage`)이나 루프 장치(`/mnt/lt-full`)를 붙였는지 보고, 아니면 종료 코드 3 으로 멈춘다(`need_load_backend`). `loop-fill` 은 컨테이너 안 `/app/storage` 가 1 GB 를 넘으면 멈춘다.
- 주입마다 되돌림(`systemd-run` 타이머)을 먼저 건다. 세션이 끊겨도 장애가 남지 않게 하려는 것이다.
- 토큰은 셸 변수나 권한 600 파일로만 다루고 출력하지 않는다.

## 결과 기록

- 2026-11-20 장애 훈련(1차와 2차 확인): [docs/ops/2026-11-20_failure-drills.md](../../docs/ops/2026-11-20_failure-drills.md), 데이터 [docs/ops/data/2026-11-20_failure-drills/](../../docs/ops/data/2026-11-20_failure-drills/) **[실험 결과]**
- 2026-11-21 5차 부하 시험의 장애 재현(FD16b·F1b·FD9·FD5): [docs/perf/load/2026-11-21_vm-5th.md](../../docs/perf/load/2026-11-21_vm-5th.md) 7절, 데이터 [docs/ops/data/2026-11-21_drills/](../../docs/ops/data/2026-11-21_drills/) **[실험 결과]**
- 2026-11-26 대기 VM 전환 훈련 D-1·D-3(`drill_client.py run --no-jobs`): [docs/ops/2026-11-26_failover-drills.md](../../docs/ops/2026-11-26_failover-drills.md) **[실험 결과]**
- 사후 검토 양식의 '주입' 칸: [docs/ops/POSTMORTEM_TEMPLATE.md](../../docs/ops/POSTMORTEM_TEMPLATE.md)
