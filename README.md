# Bellalun Viewer 기본기능·Windows Update QA 자동화

개발·검증을 시작할 때는 [변경 작업과 TC 판정](docs/harness.md)에서 기준서 판본, 구현 함수, 보고서와 검증 명령을 찾으세요. 현재 설치판의 실제 수용 결과와 남은 작업은 [진행 상태](progress.md)에서 확인하세요. 공식 WF·WU의 원본 위치와 과거 검증을 대조하는 방법은 [공식 단계 원장](docs/harness.md#공식-체크리스트-단계-원장)을 참고하세요.

1.0.21 후보에서는 결과 창 자동 닫기를 무인 실행에만 적용했고, 설치판 1.0.20은 기본·WU 전체 수용을 마쳤습니다. 1.0.21은 사람이 연 화면의 결과 창을 남기고, 무인 실행이 자동으로 닫힐 때 알림 센터에 결과를 남깁니다([안내](docs/followup-reliability.md)). 1.0.19부터 Windows 알림 배너가 Viewer를 가리면 알림 센터로 옮기고, 입력이 가려질 때 가린 창의 프로그램 정보를 남깁니다. 1.0.20은 XIPL PIM 편집기(XIPL이 띄운 보조 프로세스 창) 클릭이 막히던 XIPL06 문제를 고칩니다. 설치판1.0.18·1.0.19 기본 전체는 각각 PASS23/FAIL1(XIPL06)/MANUAL1/SKIP10이었고 복원을 확인했습니다.

P1–P14와 공용 보존·판정 수정의 기능, 구현·시험 연결, 버전별 실제 확인 범위와 남은 작업은 [후속 구현 정리](docs/issue137-implementation-summary.md)를 참고하세요. 설치판1.0.17의 기본 PASS25·WU PASS10을1.0.18 수용으로 대신하지 않습니다. 화면 녹화·편집·업로드는 포함하지 않습니다.

전파교육 자료: [Bellalun·VXvue 자동화 구현과 워크플로우](docs/automation-training.md) — 구조 비교, 시나리오 추적, 실행 주의점과 보고서 판독 실습을 설명합니다.

의료영상 진단 소프트웨어(디지털 유방촬영 Viewer)의 **QA 체크리스트를 실제 UI로
자동 수행하고 Pass/Fail을 스스로 판정하는** 테스트 자동화 프레임워크입니다.

기본기능과 Windows Update 시험을 실행하고 화면·DB·파일 근거를 함께 남깁니다.
팀원 PC용 BellalunAuto 실행·설정 화면과 내부 설치 패키지 빌드 계층을 구현했습니다.

1.0.20 후보 당시의 후속 개선(P1~P14와 무인 실행의 완료 60초 자동 닫기)은 [실행 보존 안내](docs/followup-reliability.md)를 따릅니다. 소스 단위·통합시험과 설치판의 실제 수용 검증은 구분합니다. 현재 진행과 남은 확인은 [progress.md](progress.md), TC 고도화 범위와 VXvue 비교는 [구현·검증 기록](docs/tc-upgrade-2026-11-12.md)을 참고하세요.

이전 1.0.12 후보는 빌드·CLI만 검증했으며, 이후 1.0.13 후보를 설치했습니다. 기본기능·WU 실물 수용을 통과하기 전까지 후보로 표시합니다. [이전 로컬 검증과 후보 정보](docs/followup-validation.md), [원격 실행 설정과 제한](remote/README.md)을 확인하세요.

최신 소스는 WF14의 숨은 목록 행 판독, WF15의 Overlay OCR과 원본 검사 선택, WU09의 실행 전 USB 준비 확인을 보강했습니다. 긴 증거 로그는 파일에 모두 저장하고 화면에는 한 줄의 앞부분만 표시합니다. 사람 전용 TC는 사유를 포함한 SKIP으로 기록하며, 제품 FAIL과 기준값 미확정 결과는 유지합니다.

2026-11-13 소스 GUI 전체 확인은 기본기능 PASS 23 / 기존 제품 FAIL 2 / 기준값 미확정 MANUAL 1 / SKIP 10, WU PASS 10 / SKIP 3입니다. WU는 75.7분 수행 후 GUI 완료와 백업 복원을 확인했습니다. 자동화 등급은 기본기능 FULL 24 / PARTIAL 3 / SKIP 10, WU FULL 10 / SKIP 3입니다. [실행 시간·실패 수정·복원 제한](docs/tc-upgrade-2026-11-12.md)을 함께 확인하세요.

기존1.0.3·1.0.4의 검증 기록을 보존합니다. 구버전 빌드 중간물과 중복 배포 사본은 디스크 정리 대상이며 소스 이력·보고서·증거는 보존합니다. 1.0.4 전체 실행은 기본 PASS19/FAIL6/MANUAL1/SKIP1·WU PASS9/FAIL1/SKIP3으로 배포 게이트가 거부됐습니다. 당시 run546 빌드·업데이트·전체 시험과 개선 조사는 [1.0.4 기록](docs/reliability-2026-11-10.md)에 있습니다.

1.0.3은 프린트 오버레이 OCR 재판독·모호한 선택 차단과 준비 점검의 OCR 지문·실패 증거 안내를 제공합니다.
실패한 컨트롤 크롭과 OCR 환경을 남겨 PC별 차이를 비교합니다. [OCR 점검 방법](docs/ocr-portability.md)을 참고하세요.
릴리즈 ZIP은 Setup 설치 파일을 묶는 형식입니다. 새 EXE의 실제 UI 검증은 해당 빌드의 검증 기록을 따릅니다.

HTML 보고서는 VXvue와 같은 양식으로 결론·시간·실패·수동 확인을 먼저 보여 주고, TC 검색·판정 필터·PASS 상세 접기·인쇄를 지원합니다. [비교·검증 기록](docs/report-unification.md)을 참고하세요. 1.0.3 설치판에는 이 개선이 포함됩니다.

이전1.0.3 Setup부터 OCR과 승인 Baseline·시험 자료를 자동 준비합니다. 당시 실제 업데이트에서 설치 파일1,010개 일치와 기존 작업401개 누락0·config 보존을 확인했습니다. 이후 같은 설치판으로 기본기능과 실시간 WU 전체를 각1회 수행했으며, 기본 PASS19/FAIL6/MANUAL1/SKIP1·WU PASS6/FAIL4/SKIP3으로 **배포 게이트는 거부됐습니다**. [1.0.3 설치 ZIP 위치·검증 결과](docs/ocr-release-validation.md)를 참고하세요. 다른 PC의 OCR 누락 설치와 OS 실측은 미확인입니다. 이전1.0.2 설치 준비 근거는 [과거 검증](docs/setup-preparation-validation.md)에 보존합니다.

결과 HTML의 복잡한 실제값은 펼쳐서 항목별로 읽을 수 있습니다. WF14의 전후 페이지·목록 수집 시간을 기록합니다. 별도 빌드 EXE의 WF14 단독 실행은 [단독 검증 기록](docs/wf14-single-validation.md), 이전1.0.3 전체 실행의 실패·HTML 확인은 [당시 설치판 검증](docs/ocr-release-validation.md)에 구분합니다. 속도 개선 입증은 남아 있습니다.

실행 화면의 **기본기능 체크리스트 자동화 수행** 또는 **Windows Update 체크리스트 자동화 수행**을 선택하면 해당 체크리스트만 수행합니다. 대상 Viewer·SQL·DB·Baseline 판과 변경·복구 범위를 확인한 뒤 직접 동의합니다.
탐색기나 바로가기에서는 프로그램 창만 열도록 GUI 실행 파일로 빌드합니다. PowerShell에서 CLI를 사용할 때는 `& 'C:\Program Files\BellalunAuto\BellalunAuto.exe' --version | Out-Default`처럼 파이프로 호출해 출력과 종료를 기다립니다.
실행 번호별 진행·보고서는 `C:\BellalunAuto\Runs\<run_id>un.json`에 연결됩니다. 자동 실행이 끝나면
화면의 **수동 검토**에서 PASS가 아닌 TC를 확인하고 검수 완료를 별도로 기록하세요.
**공유 ZIP**에서는 스크린샷·DICOM·Viewer 로그 구간을 선택하며, 기본은 모두 제외입니다.
받은 파일은 `BellalunAuto.exe verify-share <ZIP 경로>`로 무결성과 상대 링크를 점검합니다.
준비 실패는 **준비 점검 → 실패 행 선택 → 선택 항목 조치 열기 → 다시 점검** 순서로 해결합니다.
[복원 대기]가 실패하면 **준비 점검 → 복원 대기 → 복원 재개**에서 실행 번호를 고릅니다.
관리자 승인 후 시험 DB와 파일을 복원합니다. 복원 화면을 닫으면 준비 점검 결과를 다시 확인할 수 있습니다.
지원 OS·다른 계정·설치 수명주기의 실제 확인 범위는 [인수표](docs/installation-acceptance.md)에 있습니다.
이전 소스173eb3c의1.0.1 설치판 WU는109.3분·PASS10/SKIP3·WU 게이트14개 통과였습니다. [당시 실행 결과와 제한](docs/wu-installed-validation.md)을 참고하세요. 이후 버전의 검증 결과는 각 EXE의 기록을 따릅니다. UAC 취소·사람 검수·다른 OS와 계정의 미완료 범위는 유지합니다.
[WF_02 대기 결함](docs/wf02-acquisition-investigation.md)은 수정 후 통과했습니다. 후보9의 [WU_09 USB Export 제품 충돌](docs/wu09-export-crash-investigation.md)은 이후1.0.1 실행에서 재현되지 않고 USB 왕복이 통과했지만 원인 수정·재발 해소는 미확정입니다. 이전1.0.3 WU09는 검색 옵션을 찾지 못해 USB 왕복을 완료하지 못했고, 1.0.4에서는 USB 왕복이 PASS였습니다. 기존 UPS·XIPL 결함과 이번에 관찰된 자동화 실패를 각 검증 기록에서 구분합니다.

수정 후에는 소스에서 단위시험·정적 검사를 수행하고, 필요한 UI 회귀는 빌드한 EXE로 실행합니다.
영향 범위에 따라 단독 TC·기본기능·WU·두 묶음 전체를 선택하며, UI 실행 전에 대상·시간·DB 복원 여부를 설명하고 사용자 승인을 받습니다.
선택 기준과 명령은 [검증 안내](docs/testing-guide.md), 시험한 EXE의 배포 판정은 [배포 안내](docs/distribution-guide.md)에 있습니다.

**이전 1.0.0 설치판 검증(후보11, 2026-10-20~21):** 개발 도구를 뺀 최소 환경에서 후보11 설치 EXE로 기본기능 전체와
실시간 Windows Update 전체를 끝까지 수행했습니다. 기본기능은 27 TC 중 PASS 23 / FAIL 2(기존 제품 결함) / MANUAL 2입니다.
Windows Update는 13 TC 중 PASS 10 / MANUAL 3(기존 수동 범위)으로 목표를 달성했습니다.
2026-10-21에는 이전과 다른 USB를 연결해 실시간 WU 전체를 다시 수행했고, WU_09의 USB Export와 Import 되읽기까지 PASS입니다.
결과·해시는 [호환성 검증 기록](docs/compatibility-2026-10-18.md) 6절, 후보8 결과는 [최종 검증 결과](docs/handoff-2026-10-18.md)에 있습니다.
실제 LTSC·Windows 10·개발 도구 없는 PC·다른 관리자 계정은 아직 검증하지 않았습니다(`SPEC.md` 13절).

---

## 팀원 PC에서 시작하기

현재 소스의 실행 전 확인창은 다른 GUI 작업 종료·자료 백업을 각각 확인하며, Windows Update는
시험 USB 연결과 `BellalunWU09` 폴더 사용도 확인해야 시작할 수 있습니다. USB 연결은 시작할 때
자동으로 다시 검사합니다. CLI는 `python run.py run-winupdate` 또는 USB 단독인
`python run.py run-wu09`에서 준비 목록을 보여 줍니다. 입력 없는 실행은 준비 확인 후
`--prepared`를 붙입니다. [이번 고도화 범위와 VXvue 검토](docs/tc-upgrade-2026-11-12.md)를 참고하세요.
이 변경의 설치 패키지는 아직 만들지 않았습니다.

다음은 검증·승인된 내부 패키지를 전달받은 뒤의 절차입니다. 검증한 범위는 [호환성 검증 기록](docs/compatibility-2026-10-18.md)을 봅니다.
팀원용 `BellalunAuto`는 기존 자동화 엔진을 실행하는 설치 프로그램과 한국어 실행 화면을 제공합니다.
배포 PC에는 Python·pip·Git·소스 저장소를 설치하지 않습니다. Viewer·제품 SQL/Server/XIPL과 시험용 외부 서버·USB를 준비합니다.
새 Setup은 OCR과 승인 Baseline·시험 자료를 포함하고 설치 중 실행·해시를 검사합니다. OCR이 없으면 자동 설치하며 정상 기존 OCR과 설정은 재사용합니다. 빌드와 실제 설치판 검증 상태는 [진행 기록](progress.md)에 둡니다.

1. 승인된 내부 `BellalunAuto-<version>-setup.exe`를 관리자 권한(UAC [예])으로 설치합니다.
2. 완료 화면과 `C:\BellalunAuto\install-preparation.txt`에서 준비 결과를 확인하고 "BellalunAuto 열기" 또는 시작 메뉴에서 엽니다. 신규 설정에는 탐지한 제품·OCR·Baseline 경로가 연결됩니다. 설치 중 DB 복원·제품 시험은 실행하지 않습니다.
3. 화면 맨 위의 단계 표시(1. 시작 → 2. 준비 점검 → 3. 실행 동의 → 4. 진행 → 5. 결과)를 따라갑니다. VXvue 자동화와 같은 화면입니다(SPEC REQ-FRAME-002).
4. 처음 실행이면 준비 점검이 바로 보입니다. 표 위쪽의 "조치 필요" 행을 해결 방법대로 고치고, 서버 주소·시험 계정처럼 찾을 수 없는 값만 [PC별 설정]에서 입력한 뒤 [다시 점검]을 누릅니다.
5. **기본기능 체크리스트** 또는 **Windows Update 체크리스트**를 고르고, 실행 전 확인 화면의 항목을 모두 체크해 동의한 뒤 시험 시작 때 UAC를 승인합니다.
6. 진행 화면에서 지금 실행 중인 TC와 단계 n/N을 봅니다. 끝나면 결과 화면이 열려 사람이 확인할 TC와 레포트 열기 버튼을 보입니다. 결과는 `C:\BellalunAuto\Reports`에, 설정은 `C:\BellalunAuto\Settings\config.json`에 있습니다. 예전 판(`C:\Program Files\BellalunAuto\작업`)의 설정·결과는 업데이트 때 복사됩니다(SPEC REQ-FRAME-003).

```powershell
BellalunAuto.exe --version
BellalunAuto.exe selfcheck
BellalunAuto.exe run-regression
BellalunAuto.exe run-winupdate
```

설치·설정·제거 시 자료 보존과 내부 패키지 빌드 방법은 [배포 안내](docs/distribution-guide.md)를 참고합니다.
[PC1 설치판 검증 기록](progress.md)에서 WF·WU 단독 GUI와 결합 실행 결과를 확인할 수 있습니다.
공식 체크리스트와 자동화가 실행하는 개정본의 항목은 검증 기록에서 각각 확인합니다.

사내 체크리스트·사양서·매뉴얼·Baseline이 든 설치 파일은 공개 저장소나 공개 Release에 올리지 않습니다.
정식 배포의 기준 버전은 `1.0.0`입니다. 내부 개발 검증판은 `1.0.0.001` 형식을 사용합니다.
배포용 Setup과 설치용 ZIP은 등록된 `auto/release/<버전>/`에 보관합니다. 별도 작업 트리에서
빌드한 파일도 이 경로에 모읍니다. 후보 빌드는 수용을 통과할 때까지 후보 표시를 유지합니다.
ZIP 생성 절차는 [배포 안내](docs/distribution-guide.md)를 참고합니다.
아래는 소스 저장소를 사용하는 개발·유지보수 안내입니다.

## 0. 온보딩 요약 — 5분 안에 전체 그림

| 무엇 | 한 줄 |
|---|---|
| **목적** | 의료영상 진단 SW의 QA 체크리스트를 **실제 UI로 자동 수행하고 Pass/Fail을 스스로 판정**한다. 사람이 하루씩 돌리던 회귀를 명령 한 줄로 돌리고 판정 근거까지 남긴다 |
| **기준 문서** | 기본기능은 개정본의 `개정 TC` 시트, Windows Update는 전용 체크리스트의 `Checklist` 시트를 쓴다. 판본과 TC·사양 인용은 [추적표](traceability.json)에서 확인한다. |
| **자동화 범위** | 기본기능과 WU의 TC별 등급, 제외 사유와 해제 조건은 [범위 원장](automation_scope.json)에서 확인한다. |
| **실행 1줄** | `python run.py run-regression` — 그 전에 `python run.py portability-check`로 **`관리자 권한`이 True**인지 먼저 본다(False면 UI 자동화가 전부 막힌다) |
| **필수 조건** | 관리자 권한(High Integrity) · 1920×1080 @100%(96 DPI) · Tesseract-OCR · SQL Server 인스턴스 · XIPL Studio |

**작업에 따라 읽을 문서**

- 처음 개발하거나 TC를 고칠 때는 [작업 규칙](AGENTS.md)과 [변경 작업 안내](docs/harness.md)에서 해당 REQ, 원문과 실행 함수를 찾는다.
- 이전 작업을 이을 때는 [진행 상태](progress.md)와 [후속 작업](NEXT_WORK.md)에서 대상 빌드·회차와 남은 검증을 확인한다.
- 과거 장애를 조사할 때는 지식 폴더의 자동화 운영 지침에서 증상·원인·조치 색인을 확인한 뒤 당시 보고서와 커밋을 대조한다.

---

## 1. 프로젝트 구조

프로젝트 루트는 `...\Bellalun Viewer`이고, **Git 저장소는 그 아래 `auto/` 하나뿐**입니다.
루트의 나머지는 저장소 밖 자산(기준 문서·근거 문서·DB 스냅샷)입니다.

```
Bellalun Viewer\
├─ (운영 상세 문서)          ← 사내 정보가 섞여 저장소 밖에 둔다. tools/render_docs.py 가 관리
├─ Bellalun_Viewer_기본기능_Checklist_개정본.xlsx   ← 기본기능 기준
├─ Windows Update 호환성 검증 Checklist_Bellalun Viewer_R-25-782.xlsx   ← WU 기준
├─ Baseline\                 회귀 기준 DB 스냅샷 4종(.bak)
├─ 지식\                     판정 근거 원본 — 사양서, Operation·Service Manual,
│                            DICOM Conformance Statement, 영구 지침 3종
├─ ORG\                      사내 선행 자산(참고용. 자동화가 참조하지 않는다)
└─ auto\                     ★ Git 저장소
   ├─ run.py                 CLI · 환경 게이트 · 회귀 사슬 · 리포트 호출
   ├─ core\                  재사용 계층 35개 모듈 (UI·OCR·DB·DICOM·리포트)
   ├─ tests\                 TC 시나리오·판정 31개 모듈 (workflowNN.py = TC 번호)
   ├─ tools\                 자체 검사·운영 도구 11개 + _paths.py
   ├─ automation_scope.json  TC별 등급·사유·커버리지·해제 조건 (원본)
   ├─ traceability.json      사양↔TC 추적성 데이터
   ├─ config.example.json    설정 템플릿 (config.json 은 커밋하지 않는다)
   ├─ AGENTS.md              저장소 작업 규칙
   ├─ NEXT_WORK.md           현재 상태와 다음 할 일
   ├─ Reports\               리포트 2종 + 체크리스트 결과 xlsx   ┐
   ├─ Evidence\              단계별 캡처·크롭 (판정 근거 이미지)  │ 전부
   └─ work\ Temp\ Log\ Cache\  런타임 산출물                      ┘ 커밋 제외
```

**왜 프로젝트 루트와 저장소를 나누는가** — 기준 체크리스트·사양서·매뉴얼·DB 스냅샷과
운영 상세 문서에는 제품 내부 구조와 사내 정보가 들어 있고, `auto/`는 GitHub 공개
원격에 push하기 때문입니다. 문서 렌더러(`tools/render_docs.py`)처럼 사내 정보가 없는
스크립트만 저장소 안에서 관리합니다 — 작업 규칙·사전 검사와 함께 리뷰되어야 하기
때문입니다.

### `tools/` — 자체 검사와 운영 도구

`auto/` 바닥에 흩어져 있던 `tools_*.py` 10개를 2026-08-26에 한 폴더로 모으고 접두사를
뗐습니다. `tools/_paths.py`가 `sys.path`와 작업 디렉터리를 저장소 루트로 맞추므로,
어디서 실행하든 결과가 같습니다.

| 도구 | 무엇을 막는가 |
|---|---|
| `tools/check_module_attrs.py` | 모듈 속성 오염·없는 이름 참조 (`'list' object is not callable`) |
| `tools/check_self_attrs.py` | 구간 교체 편집이 지운 `self.` 메서드 (`AttributeError`) |
| `tools/check_cleanup_stop.py` | `finally` 안의 FAIL이 TC 밖으로 새어 리포트를 삼키는 것 |
| `tools/check_regression_names.py` | 다른 분기의 `import`가 만든 `UnboundLocalError` |
| `tools/traceability.py` | 인용·쪽·SRS·모듈·명령·Step 범위를 원문과 대조 |
| `tools/check_docs_sync.py` | 운영 문서 갱신 누락 · HTML 재생성 누락 |
| `tools/report_numbers.py` | 문서에 적을 수치를 리포트·저장소에서 재계산 |
| `tools/run_regression.py` | 회귀 Python 바깥에서 비정상 종료 감시 (권장 진입점) |
| `tools/automation_status.py` | 마지막 완료 전체 회귀 경과일 |
| `tools/render_docs.py` | 프로젝트 루트의 운영 상세 문서를 md → html 로 재생성 |

---

## 2. 한눈에 보기

| 항목 | 내용 |
|---|---|
| 대상 | Bellalun Viewer 1.0.12 (Windows 데스크톱 의료영상 SW) |
| 기준 문서 | 기본기능과 WU에 해당하는 승인 판본은 [TC 판정 절차](docs/harness.md)에 따라 확인한다. |
| 규모 | Python **32,700줄** / 모듈 86개 — core 15,925(37) · tests 14,139(36) · `run.py` 1,089(1) · `tools/` 1,547(12). 2026-09-03 재실측 |
| 시험 범위 | [범위 원장](automation_scope.json)에서 해당 TC의 등급과 조건을 확인한다. |
| 회귀 밖 단독 점검 | **설치 패키지 검증** — 신규 설치용 `Install.exe` 를 **설치하지 않고** Welcome~Summary 까지 확인 (`verify-install-package`). 회귀는 설치된 Viewer 를 보고 이 점검은 설치 이전 패키지를 보므로 전제가 달라 사슬에서 분리했습니다 |
| 1.0.4 설치판 전체 회귀 기록 | 1.0.4 — 기본27 TC: PASS 19 / FAIL 6 / MANUAL 1 / SKIP 1, 실시간WU13 TC: PASS 9 / FAIL 1 / SKIP 3. 배포 게이트 거부. 1.0.5 소스 단독 WF05·XIPL02는 PASS이며 새 후보 EXE 검증은 미완료 |
| 과거 소스 기준 회귀 | 2026-10-15 변경 전 기준 실행 — TC 27건: PASS 17 / FAIL 8 / MANUAL 2. 당시 OCR 경로·XIPL 준비 대기·DB 복원 경로 등을 수정하고 후속 전체 실행을 준비했음 |
| 남은 검증 | 실제 LTSC·Windows 10·개발 도구 없는 PC·다른 관리자 계정·한글 계정 설치판 검증(후보11 최소 환경 실행과 USB 연결 WU는 2026-10-21 완료). 새 DB 불일치와 자동화 실패를 과거 UPS/XIPL 결함으로 일괄 분류하지 않음 |
| 과거 기준 회귀 | 2026-09-03 20:45~22:45 (29차) — TC 27건: PASS 23 / FAIL 2 / MANUAL 2 (119.9분), 검증 303개: PASS 293 / FAIL 7 / MANUAL 2 / SKIP 1. 당시 남은 FAIL은 문서화한 UPS 복원과 XIPL_03 기본값 복귀였음 |
| 외부 의존성 | Pillow, pytesseract, openpyxl, pypdf **4개뿐** |
| 추적성 | `traceability.json` + `tools/traceability.py` — 인용한 사양 문구·쪽·SRS ID를 **원문과 매번 대조**하고 사양↔TC 양방향 인덱스를 만듭니다. TC 37건 중 **24건**에 사양 인용 73건, 위반 0 |
| 자체 검사 | 2026-10-15 중간 단위시험 **367개 / 하위 사례 183개 통과**. 과거 2026-09-03 기준은 단위시험 151건 |

### 이 자동화가 실제로 하는 일

명령을 넣으면 사람의 개입 없이 아래를 **순서대로 전부** 수행합니다.

```
DB를 기준 스냅샷으로 복원 → 시험 파라미터 재생성
  → Viewer 실행·로그인 → DICOM 서버 3종 등록 + C-ECHO 연결 확인
  → MWL 처방 조회·검사 생성 → 2D/3D 촬영(Demo) → Tool 적용 검증
  → Image/Print Overlay 설정 + 영상·Film 창 표시 OCR 대조
  → 2D/3D/All Images/Emergency DICOM Send + 수신 객체 식별 Tag 대조
  → DICOM Print 실제 출력 + 출력물 웹 프리뷰 OCR 대조
  → Export(Normal/Anonymous), Reject·Restore, 계정·권한, Setting Export/Import
  → XIPL 연동 7종(2D/3D 영상처리 파라미터 왕복 검증)
  → 리포트(HTML·JSON) + 체크리스트 xlsx 결과 기록
```

**회귀와 별개로 도는 단독 점검** — 설치 패키지가 사양·매뉴얼대로 구성됐는지
확인합니다. 실제 설치는 하지 않습니다.

```
python run.py verify-install-package
  → 패키지 구성·코드 서명·Install Package 버전
  → Install.xml 이 참조하는 파일 18건 실존 대조 · Config.xml 설치 기본값
  → Install.exe 실행 → Welcome(EULA 원문·분량·인코딩 대조 + 스크롤 캡처,
     비동의 시 진행 차단 확인)
  → Configure Path(기본 경로) → Register Options(고를 값을 물어 **한 번에** 선택,
     드롭다운 항목 수와 화면을 증거로 남김)
  → Input License(Hardware Key·18자 4-5-4-5 구조 확인 → **사람이 직접 입력**할 때까지 대기)
  → Summary(스크롤하며 선택한 값이 그대로 실렸는지 대조. 라이선스는 입력 여부와
     형식만 보고 값은 가려서 기록) → **여기서 멈춘다**
  → 리포트(HTML·JSON) + 선택 옵션 JSON(설치 후 대조용) + 화면 캡처
```

**Windows Update 호환성 검증 체크리스트 자동화** — OS 업데이트 후 제품이 여전히
정상 동작하는지 확인하는 별도 체크리스트(`TC_WindowsUpdate_01~13`)입니다.
**새 TC를 만들지 않고** 위 회귀가 이미 검증한 TC들을 재사용해 이 체크리스트의
판정 기준으로 재매핑하는 얇은 계층입니다(`tests/winupdate.py`).

```
python run.py run-winupdate                       # 필요한 TC만 순서대로 실제 실행
python run.py run-winupdate --resume              # 중단된 실행을 저장점에서 이어 실행
python run.py run-winupdate --from-regression <전체 회귀 결과.json>   # 재실행 없이 변환
python run.py update-watch                        # OS 빌드·KB가 바뀌었을 때만 run-winupdate 1회
  → MWL 조회·영상 조작(Zoom/Pan/Rotation 등)·2D/3D Image Processing
  → DICOM 전송(2D/3D)·Print·Export(USB 자동 탐지, 없으면 SKIP)
  → Setting 화면 표시(전 메뉴 순회 + 탭 빠른 클릭)·Setting Import/Export
  → 원본 xlsx 사본에 K열로 새 Result 열 삽입(Pass/Fail/Manual) + 상단 실측
     OS/OS Version/OS Build/Viewer Version 기재 + Issues 탭(재사용 TC 기준
     결함이지만 이 체크리스트 판정에는 영향 없는 항목을 별도로 명시)
```

실시간 체인은 시작 전에 해상도·DPI·메모리·USB 유무·재부팅 대기·검증된 환경을 점검합니다.
단계마다 시간 상한과 Viewer 응답 없음을 감시하고, 끝난 단계를 `work/winupdate_checkpoint.json`에 저장합니다.
끊긴 실행은 `--resume`으로 남은 단계만 이어 실행하며 재개 여부를 리포트에 적습니다.

USB 연결 흐름: 후보8 이후 실시간 WU 체인에서 USB 왕복을 PASS로 확인했습니다.
2026-10-21 후보11에서 이전과 다른 USB로 다시 수행해 Export와 Import 되읽기(완료 신호·재생성 UID·파일·Examined 재검색)가 PASS였습니다.
USB가 없으면 USB 단계는 SKIP이고, 그때 WU_09 표시 방식은 `SPEC.md` REQ-WU-003을 따릅니다.
과거 2026-09-07 라이브 전체 실행(PASS 9 / MANUAL 4, USB Import MANUAL)은 교차 확인 구현 전 결과입니다.

---

## 3. 왜 만들었나 — 해결한 문제

이 제품의 QA에는 자동화를 어렵게 만드는 조건이 겹쳐 있었습니다.

| 문제 | 이 프로젝트의 해결 |
|---|---|
| 버튼 대부분이 **커스텀 렌더링**(`AfxWnd140u`)이라 표준 UI 자동화 도구가 인식 못 함 | `ctypes`로 Win32를 직접 다루고 물리 마우스·키보드를 제어 |
| 화면 값이 **텍스트가 아니라 그림**으로 그려져 읽을 수 없음 | 창 기준 상대 좌표로 크롭 → Tesseract OCR, 다중 psm 다수결로 오독 방지 |
| 같은 컨트롤 ID가 화면마다 **다른 뜻** (`501`이 `Selected`이기도 `Yes`이기도 함) | 누르기 전에 **버튼 문구를 OCR로 읽고**, 후보가 하나일 때만 누름 |
| "버튼 눌렀다"만으로는 기능 동작을 증명할 수 없음 | DB · 제품 로그 · 생성 파일 · UI 재진입 · 화면 OCR을 **교차 검증** |
| 시험마다 데이터가 쌓여 결과가 달라짐 | DB 기준 스냅샷 복원 + 시험 픽스처 자동 정리로 **반복 가능**하게 |
| 실제 X-ray 노출은 자동으로 쏠 수 없음 | Demo 모드(F8 가상 촬영)로 대체하고 **안전 게이트**로 실촬영을 차단 |

---

## 4. 어떻게 판정하는가

### 판정 기준은 화면이 아니라 문서에서 가져온다

TC가 **무엇을 하는지**는 기준 체크리스트에서, **왜 그것이 정상인지**는 제품 사양서·
Operation Manual·Service Manual·DICOM Conformance Statement에서 확인합니다. 판정의
`note`에 인용한 문서와 **쪽 번호·SRS ID**를 남겨, 리포트만 보고도 기준의 출처를
감사할 수 있게 했습니다.

사양서가 `.pdf`라 grep이 되지 않아 근거를 대기 어려웠습니다. `core/specs.py`가
`pypdf`로 문구를 찾아 **쪽 번호와 SRS ID까지** 돌려줍니다.

```python
specs.cite(ctx, r"3D Viewposition은 촬영 모드")
# 근거: 사양서 668쪽 SRS 03-10-110 — "3D Viewposition은 촬영 모드
#  (Narrow / Wide)에 대해 각각 Parameter를 설정한 다. ○ 2D License의 경우
#  3D-N / 3D-W Preset 설"      ← 추출 텍스트 그대로. 손으로 다듬지 않는다
```

**화면을 보고 합격 기준을 역산하면 결함을 정상으로 인증합니다.** 실제로 두 번
겪었습니다 — Window Level은 매뉴얼이 *"W1/W2 값의 증가·감소"* 로 정의하는데 초기
구현은 "화면 픽셀이 몇 % 바뀌었나"라는 대리 지표를 써서 **정상 동작을 FAIL로
뒤집었고**, Q.C 파라미터는 형식을 확인하지 않아 **깨진 파일이 PASS처럼 보였습니다.**

### 추적성을 데이터로 고정한다

추적성 표를 문서에 손으로 적으면 사양서가 개정될 때 **문서만 낡아 "근거가 있다"고
거짓말합니다.** 그래서 데이터는 `traceability.json` 한 곳에만 두고, 도구가 매번
원문과 대조합니다.

```bash
python tools/traceability.py --reverse
# 출력에는 검사한 TC 수와 원문에 대조한 인용 수가 표시됩니다.
# === 사양 → TC ===
#   사양서 SRS 03-10-110   TC_Basic_WorkFlow_02(Step 1),
#                           TC_XIPL_compatibility_04(Step 1,6,7,8),
#                           TC_XIPL_compatibility_07(Step 1,2,5,6,7,8)
# 이상 없음 — 모든 인용이 원문과 일치하고 모듈·명령·Step 범위도 맞다.
```

검사하는 것: TC ID가 기준 체크리스트에 실존하는가 / 빠진 TC가 없는가 / 등급이
`automation_scope.json`과 일치하는가 / 구현 파일과 함수가 있는가 / `run.py`에 그
명령이 있는가 / **인용 문구가 문서 원문에 실제로 있는가**(공백 무시) / 쪽·SRS가
실측값과 같은가 / Step 번호가 체크리스트 범위 안인가.

위조한 쪽 번호·SRS·없는 인용·범위 밖 Step·없는 함수·없는 명령·등급 불일치 7건을
주입해 **전부 검출되는 것을 확인**했습니다.

### 증거 5종 — 하나에만 의존하지 않는다

1. **DB 조회** — 검사·영상 구조, UID 유일성, 설정 저장값
2. **제품 로그** — 적용된 파라미터명·수치 (줄마다의 타임스탬프로 시점 필터링)
3. **생성 파일** — 영상 `.img`의 `<ReconParam>`, Export 산출물, 해시·크기
4. **UI 재진입** — 저장 후 화면을 다시 열어 표시값 재확인
5. **화면 캡처 + OCR** — 커스텀 렌더링 값 판독, 증거 이미지 보존

DB에 없는 것도 있습니다. **적용된 3D Recon 파라미터 이름은 `DATA` 데이터베이스 어느
컬럼에도 없습니다**(컬럼 전수 조회로 확인). 사양서 767쪽 SRS 03-50-230이 저장 위치를
`img` 파일로 명시하고 있어, `core/imginfo.py`가 `.img` 꼬리의 UTF-16LE XML을 읽어
`XtpName`/`EgpName`을 화면 표시와 교차 확인합니다. 3D Raw가 700MB를 넘으므로 꼬리만
읽습니다.

---

## 5. 설계 원칙

대부분 실패를 겪고 나서 규칙으로 승격시킨 것입니다. 여섯 개만 옮깁니다.

**① DB는 조회 전용 — 상태 변경은 반드시 UI로.** `core/db.py`에는 `SELECT`만 있고
저장소 전체에 `INSERT`/`UPDATE`/`DELETE`가 한 줄도 없습니다. DB를 직접 고치면
"제품 UI가 그 동작을 실제로 했다"는 판정 근거가 무너집니다.

**② 클릭 성공을 PASS로 쓰지 않는다.** DB / 로그 / 생성 파일 / UI 재진입 / 화면 OCR
중 최소 하나로 교차 확인합니다.

**③ 조작 전·후 모두 상태를 확인한다.** 클릭만 보내고 결과를 확인하지 않는 코드는
단독 실행에서 통과하고 **회귀에서만** 깨집니다. 그런 결함 5건(메뉴 토글, 콤보 스크롤,
저장 팝업, 카드 배치, 툴바 펼침)이 모두 같은 형태였습니다. 여섯 번째는 거울상 —
조작 *전*에 그 화면이 존재하는지 확인하지 않은 것이었습니다.

**④ 환경 오염을 제품 결함처럼 보고하지 않는다.** 이전 실행이 남긴 데이터로 수행
불가한 경우는 `FAIL`이 아니라 무엇을 정리해야 하는지 알려주는 `MANUAL`로 분리합니다.

**⑤ 고정 sleep 대신 상태 기반 대기.** 컨트롤 출현·팝업·로그 기록·DB 행 도착·파일
생성 등 **실제 증거**가 나타날 때까지 상한을 두고 polling합니다. 조건 대기는
**부분 도착을 성공으로 보지 않습니다** — 3D 촬영은 Raw/Recon/Synthetic 세 건이 다
들어와야 완료입니다(단위 시험으로 고정).

**⑥ 이식 가능한 선택자만.** Win32 컨트롤 ID, 화면 텍스트, OCR, **창 기준 상대 좌표**를
씁니다. 저장소에 절대 데스크톱 좌표 클릭은 없습니다.

---

## 6. 기술 선택

외부 의존성을 **4개**로 억제했습니다. 새 QA PC에서 `pip install -r requirements.txt`
한 번으로 준비가 끝납니다.

| 필요 기능 | 흔한 선택 | 이 프로젝트 | 이유 |
|---|---|---|---|
| Win32 UI 제어 | pywin32 | **`ctypes`** 직접 호출 | 설치 부담 제거, QA PC 이식성 |
| SQL Server 접근 | pyodbc | **PowerShell + .NET `SqlClient`** | Windows 기본 제공, 드라이버 설치 불필요 |
| DICOM 파싱 | pydicom | **자체 `dicomlite.py`** | 필요한 태그만 읽으면 충분 |
| 사양서 PDF 읽기 | PyMuPDF, pdfplumber | **`pypdf`** | MIT, 순수 Python. PyMuPDF는 AGPL/상용 이중 라이선스라 의료기기 QA 저장소에 넣기 부담 |
| 제품 `.img` 파싱 | (없음) | **자체 `imginfo.py`** | 제품 고유 컨테이너. 꼬리 XML만 읽어 700MB도 seek 한 번 |
| md → html 문서 | markdown, mkdocs | **자체 `tools/render_docs.py`** | QA PC에 변환기를 새로 깔지 않는다 |

---

## 7. 실제로 잡아낸 것

대표 여덟 건입니다.

**제품 결함 — `TC_XIPL_compatibility_03` Step 9.** 3D Post Reconstruction의 Apply 후
재진입하면 값이 기본값으로 되돌아갑니다(`Not use`→`Use`, 14→10). 사양서 767쪽
SRS 03-50-230이 *"Apply를 누르게 되면 해당 img 파일에 영상 조정 파라미터 값들이
저장된다"* 고 정하고 있어 **완화하지 않고 계속 FAIL로 보고**합니다.

**기준 문서를 잘못 골라 정상 구현을 결함으로 판정한 일.** 파일명이 비슷한 다른
체크리스트를 기준으로 착각해 정상 구현된 `WF_02`를 "범위 불일치"로 강등했습니다.
같은 형태의 TC ID에 다른 내용이 붙어 있었고, 어긋난 것은 하나가 아니라 10개였습니다.
현재는 [TC 판정 절차](docs/harness.md)에 따라 승인 판본과 해당 시트의 원문 셀을 함께 확인합니다.

**세 번 만에 잡은 것 — 회귀에서만 실패하던 TC.** `XIPL_04`가 3회 연속 같은 지점에서
실패했습니다. 원인은 **저장 확인 팝업**이었고(직전 TC가 파라미터를 바꿔 "변경사항"이
생김), 아무도 답하지 않아 모달이 이후 모든 클릭을 삼켰습니다. 두 번 잘못 짚은 뒤
**세 번째 추측 대신 실패 시점의 화면 랜드마크와 대화상자 문구를 증거로 남기게 했고**
그것이 팝업을 드러냈습니다.

아래 설치 패키지 누락·설치 후 실행 불가와 별도 기록된 Export Manager 충돌은 과거 조사 기록이다.
원본 증적·Release Note 대조와 실제 결함 여부를 다시 확인할 작업은 [잔여작업](NEXT_WORK.md)에 정리했다.
현재 환경에서 재현하거나 원인을 확정한 결과로 읽지 않는다.

**패키지에 빠진 파일 — `Support\XIPLInstall.reg`(과거 점검 기록).** `Install.xml` 이
`regedit /s "[RunningDirectory]Support\XIPLInstall.reg"` 로 실행하는 파일이 배포
패키지에 없습니다(참조 18건 중 1건). 사양서 SRS 08-10-10 도 *"XIPL 설치 (기존 버전
제거 후 새 버전 설치. 설치 후 registry 변경 -XIPLInstall.reg 실행)"* 로 명시합니다.
같은 방식으로 참조되는 `shell_Kiosk.reg`/`shell_NoKiosk.reg` 는 들어 있고, **압축 해제
전 원본 zip 에도 없어** 해제 누락이 아닙니다. 화면만 훑어서는 드러나지 않는 결함이라
`Install.xml` 의 **모든 속성값**에서 패키지 내부 경로를 뽑아 실존을 대조하게 했습니다
— 경로가 `ExecuteFile` 이 아니라 `Argument` 안에 들어 있어서, 경로 전용 속성만 보면
놓칩니다.

**설치가 "성공" 인데 제품이 실행되지 않는 경우.** 신규 설치를 마친 PC 에서 뷰어가
더블클릭해도 뜨지 않았습니다. 뷰어 로그가 4회 시도 모두 같은 지점을 가리켰습니다 —
`Database service is stopped.` (`CViewerApp::CheckDatabaseServer`). 원인은 두 겹이었고,
둘 다 설치 프로그램이 알려 주지 않았습니다.

1. 이전 설치가 남긴 SQL 인스턴스가 `Manual`/`Stopped` 로 있어서, 인스톨러가
   `CheckFile`(master.mdf) 조건으로 **MSSQL 설치를 건너뛰며** 서비스 상태를 손대지 않음
2. 그 상태로 Viewer 설치가 돌아 **DB 가 하나도 만들어지지 않았는데** 설치 로그는
   `Succeed to all install program` 으로 끝남 (MSSQL·DB 초기화 단계는 로그에 없음)

`master` 에는 DB 4개가 등록돼 있는데 데이터 파일이 없어서 `.bak` 복원조차
`SET SINGLE_USER` 에서 막혔습니다. 그래서 **회귀 전제를 자동으로 복구**하게 했습니다 —
DB 서비스를 살리고(수동 시작이면 자동 시작으로), 파일 없는 DB 는 등록을 지우고
`RESTORE ... WITH REPLACE, MOVE` 로 되살립니다. **고친 내용은 판정에 적습니다**(조용히
고치면 다음 사람이 같은 함정을 밟습니다). `portability-check` 는 진단 전용이라 고치지
않고 알리기만 합니다.

**사양서의 경로 표기를 절대경로로 단정한 오판.** SRS 08-10-10 의
`C:\Documents\Bellalun\InstallLog` 를 드라이브 루트로 읽고 폴더가 없는 것을 확인해
"설치 로그가 생성되지 않는다(사양 불일치)" 고 보고했는데 **틀렸습니다.** 실제 위치는
사용자 Documents 폴더 아래였고 로그는 사양대로 생성되고 있었습니다. 지금은 경로를
셸에 물어 해석하고(`SHGetFolderPathW`), 후보를 여러 개 두고 실제로 있는 것을 고릅니다.
"없다" 를 결함으로 올리기 전에 **찾는 위치가 맞는지 먼저 의심**해야 한다는 교훈입니다.

**Summary 가 KIOSK 선택을 알려 주지 않는다.** Register Options 에서 KIOSK Option 을
고를 수 있는데(SRS 08-10-10 "KIOSK 사용 여부는 신규 설치 시에도 설정할 수 있다"),
설치 직전 Summary 에는 그 값이 실리지 않습니다 — Operation System / Viewer Version /
Database·Viewer Location / Default Language / Default Theme / License / XIPL License /
XIPL Tomo License 9개 항목뿐입니다. 매뉴얼은 *"설치 정보를 확인하고 Install 버튼을
클릭"* 하라고 하는데, **사용자가 고른 값 하나를 마지막 확인 화면에서 볼 수 없습니다.**
다만 Summary 에 어떤 항목이 실려야 하는지는 사양서·매뉴얼에 정의돼 있지 않아
**결함으로 단정하지 않고 MANUAL 로 사실만 남깁니다**(사양 확인 필요).

**자동 치환이 모듈 함수를 리스트로 덮어쓴 일.** `py_compile`과 `ast` 미정의 이름 검사
모두 통과했지만 회귀에서만 죽었습니다 — 둘 다 "존재하는 이름에 대입하는 것"은 잡지
못합니다. 그래서 `tools/check_module_attrs.py`를 만들었습니다. **고친 뒤의 검증도 한
번 잘못했습니다** — 두 TC를 따로 돌리면 별도 프로세스라 오염 경로를 지나가지 않습니다.

---

## 8. AI(Claude Code)를 활용한 개발 방식

이 저장소는 AI 세션을 여러 번 이어 만들었습니다. 매 세션 같은 품질로 일하게 만드는
장치를 코드와 문서에 심었습니다.

- **`AGENTS.md`가 영구 규칙을 담습니다** — 기준 문서가 무엇인지, 작업 순서,
  검증 기준, Git 규약. 세션이 바뀌어도 처음 읽는 문서가 같습니다.
- **실패를 규칙으로 승격시킵니다.** 같은 실수를 두 번 하지 않도록, 겪은 사고를
  주석과 문서에 **경위까지** 적습니다(위 §7).
- **AI 결과물을 그대로 믿지 않습니다.** `tools/`의 정적 검사 5종과 단위 시험 71건이
  긴 실행 전에 돌아갑니다. `py_compile`이 못 잡는 다섯 가지(누락 import, 다른 분기의
  import, 모듈 속성 오염, 구간 교체가 지운 메서드, `finally` 안의 FAIL 누출)를
  각각 다른 검사가 막습니다.
- **사람이 판단해야 하는 지점은 묻고 설계합니다.** 파괴적 동작, 판정 기준이 문서에
  없는 항목, 실물 장비가 필요한 항목은 추측으로 자동화하지 않고 `MANUAL`/`SKIP`으로
  남기고 **해제 조건**을 적습니다.
- **수치는 실측합니다.** `tools/report_numbers.py`가 문서에 적을 코드 규모·등급
  건수·회귀 판정을 리포트와 저장소에서 다시 계산합니다.
- **문서에도 읽는 비용이 있습니다.** 그래서 문서는 4개로 유지하고, 끝난 기록은
  커밋한 뒤 지웁니다 — 과거 경위는 `git log`에 남고, 줄어드는 것은 매 세션
  읽어야 하는 분량뿐입니다. 실측 지식은 지우기 전에 **코드 상수나 docstring으로
  승격**합니다(예: `.img` 파일 구조는 `core/imginfo.py`가 들고 있습니다).

---

## 9. 실행

```bash
python -m pip install -r requirements.txt
copy config.example.json config.json     # 계정·경로·서버 주소 입력
python run.py portability-check          # 해상도·DPI·권한·필수 경로 사전 점검

python run.py list                       # 개정본 37개 TC + 보조 4개의 자동화 수준
python run.py run-regression             # 전체 회귀 (기준 복원부터 리포트까지)
python run.py run-xipl-07                # 개별 TC (전수는 python run.py --help)
python run.py verify-install-package     # 설치 패키지 점검 (회귀와 분리된 단독 실행)
python run.py run-winupdate              # Windows Update 호환성 검증 체크리스트 (TC_WindowsUpdate_01~13)
python tools/run_regression.py           # 외부 감시가 붙은 전체 회귀(권장, run_all.cmd가 사용)
check_automation_status.cmd 7            # 마지막 완료 전체 회귀가 7일 넘었는지 알림
```

`tools/run_regression.py`는 회귀 Python 바깥에서 기다리므로 Python 자체가 죽어
리포트를 못 남긴 경우도 감지합니다. TC 수행 중 Viewer가 사라지면 WER 덤프를 확인해
실제 크래시와 원인 불명 종료를 구분하고, 다음 TC를 위해 재기동합니다. 완료·비정상
종료는 Windows 알림 영역에도 표시됩니다.

**긴 실행 전 사전 검사**

```bash
python -m py_compile <바꾼 파일>
python tools/check_module_attrs.py
python tools/check_self_attrs.py
python tools/check_cleanup_stop.py
python tools/check_regression_names.py
python tools/traceability.py
python tools/check_docs_sync.py
python -m unittest discover -s tests -p "test_*.py"
```

**필수 조건** — 충족하지 않으면 자동화가 시작 시점에 명확히 FAIL시킵니다.

- **관리자 권한**(High Integrity). `VIEWER.exe`가 `requireAdministrator`라 자동화가
  일반 권한이면 Windows UIPI가 입력 주입을 막는데, 이때 **화면 캡처는 되고 클릭만
  조용히 실패**해 엉뚱한 증상으로 보입니다.
- **1920×1080 @ 100%(96 DPI)**
- Tesseract-OCR, SQL Server 인스턴스, XIPL Studio (경로는 `config.json`)

실행 중에는 **마우스·키보드를 점유합니다.** 사람이 끼어들면 판정이 틀립니다.

Viewer가 주 모니터 좌표 범위 밖에서 열리면 `cold_start()`가 좌표 기반 조작 전에
중단합니다. 다중 모니터/DPI 환경에서 창을 임의로 옮기지는 않으므로, 1920×1080
주 모니터에 Viewer를 둔 뒤 다시 실행해야 합니다.

### 다른 PC로 옮길 때

절대 좌표·절대 경로를 쓰지 않는 것이 이식성의 핵심입니다. 실행 전 해상도를
1920×1080으로 맞추고 실제 결과를 검증하며, DPI가 100%가 아니면 조작 전에
중단합니다. Viewer 조작은 MFC Control ID와 실제 control rectangle로 하고,
XIPL은 WPF UI Automation을 우선합니다. 팝업 좌표는 팝업 실제 크기에 대한
비율로 계산하고, 영상 로딩은 고정 sleep 대신 유효 프레임을 기다립니다.
DB 기준 스냅샷은 저장소 기준 상대경로로 찾아 `sys.master_files` 기반
`WITH MOVE`로 복원하므로 드라이브 문자에 의존하지 않습니다. 체크리스트 원본도
`지식` 폴더에서 상대경로로 찾고, `config.json`의 경로는 **실제로 존재할 때만**
씁니다 — 다른 PC의 Downloads 경로가 박혀 결과 기록이 조용히 빠진 적이 있습니다.

옮겨도 해결되지 않는 제약은 다음과 같습니다.

- 제품 버전이나 UI 언어가 달라 **Control ID가 바뀌면** 새 control map이 필요합니다.
- Windows 배율은 안전하게 강제 변경할 수 없어 100%가 아니면 중단합니다.
- 디스플레이 드라이버가 1920×1080을 지원하지 않으면 해상도를 바꾸지 않고 중단합니다.
- MWL/Storage/Print 연결은 대상 PC의 NIC·방화벽·서버 접근성에 달려 있습니다.
- 시험 환자 `DATA_FLOW_MWL_01`과 InstanceType 0/1/2/3 데이터가 대상 DB에 있어야 합니다.
- DICOM Send는 SCP가 수락하는 Transfer Syntax에 달려 있습니다. 자동화가 전송 전에
  Conformance Statement 선언값(Implicit VR LE)으로 맞추지만, 제품 기본값인
  JPEG 2000 Lossless로는 conformant SCP가 Presentation Context를 거절합니다.
- 실물 장비 의존 항목은 자동화 대상이 아닙니다 — Detector/Gantry, 2430 패들(3D 촬영),
  ACR Phantom, 바코드/QR 스캐너.

**개별 TC를 단독 실행할 때 챙겨야 하는 전제** (2026-08-31 다른 PC에서 실측):

- `reset-environment`가 복원하는 기준 스냅샷에는 **DICOM 서버 등록이 들어 있지 않습니다**
  (`CONFIGURATION`의 MWL/Storage/Print 모두 0행). 전체 회귀는 복원 직후
  `DICOM_Server_Setup`(`setup_all`)이 MWL·Storage·Print를 전부 등록해 이 전제를
  만들지만, TC를 단독 실행하면 그 단계가 빠집니다. **복원 뒤에는
  `python run.py setup-dicom`을 한 번 돌리세요**(`setup-storage`는 Storage만 등록합니다).
  빠졌을 때 실제로 본 증상은 다음과 같습니다.

  | 빠진 등록 | 증상 |
  |---|---|
  | Storage | `run-wf07` Step 0 전제가 `{'storage': None}`으로 FAIL |
  | MWL | `run-wf10` Step 3에서 **Hospital Code Mapping 콤보(2453)가 비활성**이라 목록이 열리지 않고 FAIL — SCP List가 비어 있으면 이 콤보를 못 씁니다 |
- 새 PC에 DB 데이터 파일이 없으면 `reset-environment`가 `.bak`에서 새로 만듭니다
  (`sys.master_files` 기반 `WITH MOVE`). 드라이브 문자가 달라도 됩니다.

### 지식 폴더를 서버 최신 판으로 맞추기

사양서·매뉴얼·TC·QA 지침의 원본은 담당자 PC가 검증 자료 관리 서버에 올립니다. 다른 PC는 아래 명령으로
상위 `지식` 폴더를 서버와 같게 맞춥니다. `config.json`의 `knowledge_sync`에 서버 주소와 이 PC 이름(`hosts`)을
적어야 돌고, 서버로 올리는 담당자 PC에서는 돌지 않습니다.

```powershell
python run.py sync-knowledge --dry-run              # 받아서 비교만 한다
python run.py sync-knowledge                        # 실제로 맞춘다
python run.py sync-knowledge --install-task --apply # 평일 11:00 예약 작업(Bellalun_Knowledge_Sync) 등록
```

같은 문서의 옛 판은 지우지 않고 `지식/_이전판/<날짜>/`로 옮깁니다. 서버에 없는 로컬 자료(텍스트 캐시,
작성 규칙 문서)는 그대로 둡니다. 자동화의 사양 근거 조회(`core/specs.py`)는 `사양서(YYMMDD).pdf` 형식의
통합 사양서 가운데 가장 늦은 판을 씁니다. 실행 기록은 프로젝트 루트 `logs/knowledge-sync/`에 남습니다.

---

## 10. 문서

| 문서 | 무엇 |
|---|---|
| `AGENTS.md` | 저장소 작업 규칙 (기준 문서 · 작업 순서 · 검증 · Git 규약) |
| `NEXT_WORK.md` | 현재 상태, 이번 변경, 남은 문제, P0/P1/P2, 다음 세션용 프롬프트 |
| `automation_scope.json` | TC별 자동화 등급·사유·커버리지 분류·**못 한 지점과 해제 조건** |
| `traceability.json` | 사양↔TC 추적성 데이터 (`tools/traceability.py`가 검사) |
| `..\지식\` | 판정 근거 원본 — 사양서, Operation/Service Manual, DICOM Conformance Statement, 영구 지침 3종 |

문서는 **이 4개와 데이터 2개**로 유지합니다(2026-08-28 정리). 끝난 기록을
쌓아 두면 새 세션이 상태를 파악하는 데만 큰 비용이 들어, 완료 기록은 Git
이력에 맡기고 현재 상태만 문서로 둡니다. 과거 경위는 `git log`로 찾습니다.
