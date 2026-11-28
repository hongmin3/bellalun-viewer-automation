# 진행 상태

## 2026-11-29 1.0.0.018 검증판 통합

- 1.0.0.017 검증 계보에 공용 무인 결과 자동 닫기, 수동 검토, PC별 설정과 폴더 격리 잠금 대응을 합쳤다. Bellalun `cc46008`과 VXvue `4ffca2d`에서 공용 파일 11개 일치, Bellalun 시험 2,039개와 VXvue 시험 2,637개 통과를 확인했다.

## 2026-11-29 1.0.0.017 설치판 검증 (AI-Remote #249, job 273)

- 기본기능 2차와 WU 1차가 게이트를 통과했다. 기본기능 1차는 WF_10 Patient source 목록, WU 2차는 WU_11 Tag Mapping OCR과 TC 내부 원복에서 실패했다. 네 회차의 원상복원과 시험 전 3화면 배치를 확인했다. [설치판 인수표](docs/installation-acceptance.md#100017-검증판-2026-11-29)
- 같은 설치판의 별도 WF_14 선택 진단에서는 목록 판독과 TC 내부 원복을 포함해 실행한 7개 TC가 통과했다. 진단 후 원상복원과 3화면 배치를 확인했다. WU 전체에서 실패가 발생한 원인은 미확정이다.
- 두 기본기능 회차에서 누락된 판독 대조표의 표시 캡처를 원본 HTML에서 각각 55개 복구했다. 원본 칸 파일은 해시가 맞는 55개를 별도 보존했고 5개는 회차 연결을 확인하지 못했다. 회차 증거 수집기는 대조표의 원본·확대·문맥 캡처도 해시를 확인해 복사한다.

## 2026-11-29 공용 PC별 설정 화면

- 공용 PC별 설정에 기존 설정 검증과 자동 탐지, 저장 확인을 연결했다. 비밀번호 입력은 가려 보이고 Python과 WinForms의 표준 입출력으로 전달한다.
- 전체 소스 검사에서 임시 Image 폴더의 격리에 Windows 오류 5가 났다. 실제 읽기 핸들로 재현하고, 잠금이 풀린 뒤 같은 원본과 격리 위치를 다시 확인하는 2초 한도 재시도를 적용했다.

## 2026-11-29 공용 수동 검토 화면

- Bellalun과 VXvue의 무인 결과 자동 닫기를 각각 `0354911`, `b65c5f5`로 게시했다. Bellalun 수동 검토 창에는 검토자, TC 선택, 검토 결과, 의견, 결함 번호와 리포트 열기를 연결했다.

## 2026-11-28 1.0.0.016 설치판 검증 (AI-Remote #249, job 273)

- `68e8e85`를 `job273/candidate-016`에 게시했다. 소스·빌드 시험 각각 2,026개 통과, 3개 건너뜀, 하위 검사 348개 통과. 설치 파일 1,012개, 배포 build-info와 PC별 설정 보존을 확인했다.
- WU·WF 선택 안전 중단에서 각각 부분 리포트의 진행 중 TC BLOCKED 1행, 미시작 TC 미수행, 종료 130, 원상복원을 확인했다. WF_15 선량 표시, XIPL_03 칸별 캡처, 원본 보존 및 BLOCKED 검토본 다운로드를 확인했다.
- 첫 WU·기본기능 전체 회차는 각각 FAIL 1로 게이트가 거부됐다. WU_11은 Procedure OCR 행의 상세값 하나가 불일치했고, XIPL_07은 Windows Terminal 가림 뒤 UI 정리와 XIPL 기본값 복구가 실패했다. 원상복원은 네 회차 모두 검증했다. [설치판 인수표](docs/installation-acceptance.md#100016-검증판-2026-11-28)
- 같은 설치판의 WU 전체 재시험은 PASS 10 · SKIP 3으로 게이트를 통과했다. 기본기능 전체 재시험은 XIPL_07이 통과했으나 WF_14 설정 저장·TC 내부 복원 FAIL로 게이트가 거부됐다. 두 재시험의 원상복원과 3화면 배치를 확인했다.
- WF_14·XIPL 선택 재시험은 WF_03 선행 단계에서 새로 열린 Windows Terminal에 가려 중단됐고 원상복원은 검증됐다. 14:40 예약 작업 구간에 Terminal이 다시 시작됨을 관찰했다. 커서 이동 뒤 첫 입력 직전에도 기존 활성화 기한을 사용하도록 수정했다. 1.0.0.017에서 다시 확인한다.

## 2026-11-28 1.0.0.015 설치판 수용 (AI-Remote #249, job 273)

- qa-test-01 Windows 11 Enterprise 25H2에서 게시된 설치기 SHA-256을 대조하고 설치했다. 빌드 소스는 `dcf88db`이며 설치 파일 1,012개, 배포 build-info, PC별 설정 파일 보존을 확인했다. 설치 준비 로그의 Tesseract 버전 경고와 해시는 [설치판 인수표](docs/installation-acceptance.md#100015-검증판-2026-11-27)에 기록했다.
- 설치판 GUI에서 기본기능과 WU를 각각 2회 실행했다. 기본 2회는 각각 PASS 25 · MANUAL 1 · SKIP 10, WU 1차는 PASS 10 · SKIP 3이다. 세 회차가 게이트를 통과했다. WU 2차 `20261128-040707-bce2a4b7`는 Windows Terminal에 가린 WU_10 Gantry 메뉴에 입력하지 않아 FAIL 1과 게이트 거부가 남았다. 네 회차의 DB·파일 원상복원과 시험 전 3화면 배치를 확인했다.
- WF_03 Overlay 선택은 두 회차 모두 PASS였다. 설치판 원본 HTML에서 MANUAL·SKIP·FAIL 기능 검토본을 내려받고 Python 검토본과 판정·집계가 일치하는지, 원본 HTML·JSON·xlsx 해시가 그대로인지 확인했다.
- XIPL_03은 원본 Overlay 캡처가 바뀌어도 예전 OCR 판독 영역과 확대 파일을 재사용했다. 파생 이미지 경로에 원본 바이트 해시를 넣어 같은 경로에 새 캡처가 들어온 경우를 보완했다. 재현 단위시험 2건으로 이전 파일 보존과 새 캡처로 생성되는 것을 확인했다. 수정판 설치판 확인은 남아 있다.
- WF_15 실측 두 회차의 3D 패널 하단은 `-- mAs`였다. 상단 OCR 끝 숫자와 하단 OCR의 단위만 읽힌 판독을 합쳤을 때 값으로 오분류돼 카드에 불일치가 표시됐다. 판정과 카드가 같은 OCR 판독 안에서 숫자·대시와 단위를 찾게 고쳤다.
- 1.0.0.015 WU 별도 안전 중단 `20261128-071828-2b5a9dfd`에서 진행 중 WF_01이 끊기고 리포트에 중단 위치가 남았으나 WU 결과표에는 BLOCKED 행이 빠졌다. 중단 버튼 뒤 5분 8초에 원상복원과 종료 코드 130을 확인했고 HTML·JSON·xlsx가 생성됐다. WU 부분 리포트는 실제 끊긴 단계를 BLOCKED로 한 번 표시하도록 보완했다. WF_01·02·03·06·08 및 XIPL 묶음의 재현 시험으로 누락·중복·미시작 FAIL을 확인한다.
- `--resume` `20261128-072913-e43a692f`는 원상복원 뒤 다른 실행 지문을 확인해 재개를 거부했다. 중단 전 단계 5개만 저장에 남았다. 같은 지문에서 남은 단계만 재개하는 것은 단위시험으로 확인하며, 이 PC의 복원 후에는 새 회차를 시작한다.
- 화면 3-후속은 세 부분으로 진행한다. 무인 결과 화면은 공용 WinForms의 결과 화면에 60초 카운트다운, 클릭·휠·키 입력 취소, 자동 닫기 결과를 추가한다. Bellalun의 알림·결과 확인 기록과 VXvue의 기존 무인 신호 계약을 유지한다. 수동 검토는 TC 선택과 초안을 별도 화면 데이터로 넣고 기존 `save_review`로 검수 완료 조건을 적용한다. PC별 설정은 기존 필드·검증을 쓰되 설정 비밀번호를 공용 화면 임시 JSON으로 넘기는 경로의 대안을 먼저 검증한다.
- 분리 실행 기록은 `work/job273/followup-1194`, 수정판 재빌드·수용은 `work/job273/candidate-016`에서 관리한다. 상태는 `../work/regression_state.273.753.json`에 남긴다.

## 2026-11-27 OCR 글자 차이·사람 확인 반영·#246 실패 보완 (AI-Remote #247, job 271)

- 시작: `main = origin/main = b9ef12c`. 작업 브랜치 `job271/ocr-review-20261127`(worktree `.worktrees/job271`). 공유 파일(`frame/frame.lock.json` 목록)은 고치지 않았다.
- #246 WF_03 실패 원인(확정): 1.0.0.012(`dd264e3`) 기본 r1 `20261127-061323-847ee574` WF_03 Step 0 `SelectionError(unreadable): 'TC_WF03_OVERLAY'`는 `apply_to_print_server`가 Overlay 콤보(2474)를 누르고 0.4초 뒤 보임·인접 여부 없이 마지막 `ItemList`를 읽어 후보 0개로 `select([])`를 부른 것이다. 근거: 저장된 `Evidence\Flow\03_Overlay\ocr-hwtdpe38\selection.json`이 후보 0개·4회 시도·진단 없음이고, 그 판에서 Step 2 기록은 이 호출 뒤에 있어 Step 2가 비어 있다. `ensure_print_overlay`의 같은 이름 선택은 행 0개를 먼저 막는다. 같은 폴더의 `05_*`는 07:56 WU r2가 덮어쓴 파일이라 근거가 아니다. 수정: 검증된 `combo_popup.wait_items`로 바꿈(재현 `tests/test_print_overlay_combo.py`). 과거 리포트 전체에서 같은 실패는 이 1건이다.
- 같은 패턴(대기·보임·인접 확인 없이 `ItemList`를 읽음)이 남은 곳: `core/uitext.pick_combo_by_text`·`read_combo_items`, `core/flows._login_id_items`, `core/viewer_processing`(View 검색 항목, Parameter 목록), `tests/xipl_flows._qc_score_items`. 이번 실패와 무관하고 제품 실행 확인 없이 넓히면 영향이 커서 바꾸지 않았다. 다음 설치판 회귀에서 같은 증상이 나오면 같은 방식으로 고친다.
- #246 WU r2 `20261127-073915-7f9ee6b9`: 중지 파일 `stop`(공용 진행 화면의 안전 중단 버튼 형식)이 08:22에 생겨 감독 프로세스가 작업 프로세스를 바로 끝냈다. 그래서 리포트·원상복원이 없었고(`reports: []`, `restoration` 없음) 요약이 "TC를 시작하기 전에 멈췄을 수 있다", `stop_requested: false`였다. 누가 버튼을 눌렀는지는 기록으로 확인하지 못했다(GUI 실행 도구 로그에 중지 조작 없음, 이슈 `/cancel`과 시각이 겹침). 수정: REQ-QA-002 안전 중단(부분 리포트·선택한 복원·종료 코드 130). 같은 날 사용자 결정(90분 대기는 너무 길다)으로 진행 중인 TC도 단계 감시자가 5초 안에 끊고 BLOCKED(사용자 안전 중단)로 남긴 뒤 바로 리포트·복원으로 간다. 감독 프로세스 강제 종료 안전망은 15분이다. 기존 회차 기록은 바꾸지 않았다.
- 간헐 단위시험(`test_image_cleanup`·`test_archive_hash_once`·`test_execution_session`)은 이번 전체 검증에서 재현되지 않았다. 빌드 셸 `PSModulePath` 문제는 빌드를 하지 않아 다시 보지 않았다.
- REQ-REPORT-002 보강: `compare`(WF_03·WF_15 환자 정보, 필름 6칸, XIPL_03 10칸, Print Overlay 선택 후보, 3D 촬영 카드 라벨·Patient ID), XIPL_03 칸별 크롭(저장된 판독 영역에서 줄 위치), 3D 촬영 판독 조각 저장, WF_08 Step 7 픽셀 비교 근거·Header 판독표, XIPL_05 선택 근거. 실제 1.0.0.012 XIPL_03 캡처 2장으로 10칸 크롭과 카드 글자 강조를 확인했다.
- REQ-REPORT-003 사람 확인 반영: 리포트 입력란·브라우저 내려받기(`core/manual_review.py`), `tools/reviewed_report.py`, 수동 검토 창의 리포트 열기 버튼. 실제 1.0.0.012 기본 r1 결과 JSON을 현재 코드로 다시 그린 리포트를 헤드리스 Chromium에서 열어(화면 조작 없음) 사유 없는 FAIL 변경 거부, 부분 검토 4건 내려받기, 브라우저와 Python 검토본의 TC 판정·집계·종합 판정 일치, 원본 JSON 해시 보존을 확인했다.
- 3-후속(`frame/FRAME.md` 4절) 범위: 공유 ZIP 범위 선택만 공용 확인 화면으로 옮겼다(공용 파일 변경 없음, `Reports\Share\`). 남은 것과 완료 조건은 아래와 같다. 모두 공용 `core/frame_ui.ps1`·`frame_ui.py`에 새 화면 형식이 필요해 VXvue 동기화와 함께 한다.
  - PC별 설정: 입력 칸·검증 오류 표시가 있는 설정 화면 형식. 완료 조건은 기존 Tk 설정과 같은 키를 저장하고 준비 점검의 "설정 열기"에서 돌아오는 것.
  - 수동 검토 창: TC 목록·결과 선택·의견 칸 화면 형식. 완료 조건은 `review.json` 형식과 검수 완료 조건(REQ-QA-003)을 그대로 지키는 것.
  - 무인 Tk 화면: 결과 화면의 60초 자동 닫기 카운트다운과 취소 입력(REQ-FOLLOWUP-003)을 공용 결과 화면에 넣는 것. VXvue의 무인 규칙(#148)과 같이 바꿔야 한다.
- 남은 일:
  - `frame/FRAME.md` 4절 3-후속·7-보완·8을 Bellalun 반영 상태로 고쳤다(추천안 승인). VXvue 공유 checkout은 다른 세션의 미커밋 변경이 있어 건드리지 않고, VXvue 전용 worktree(`origin/main` 기준)에서 같은 사본을 커밋·push했다.
  - 설치판 수용: 이 변경을 담은 새 검증판을 빌드·설치한 뒤 REQ-DIST-009로 기본/WU를 따로 실행한다(사용자 승인 필요). Windows 11 Pro와 Windows 11 IoT Enterprise LTSC 24H2 실측은 환경별로 남긴다. 이 PC(Windows 11 Enterprise 26200)는 두 대상 OS가 아니다.
  - 설치판 수용은 사용자가 승인했다(2026-11-27). 1.0.0.015 검증판(`dcf88db`)을 빌드했다([설치판 인수표](docs/installation-acceptance.md#100015-검증판-2026-11-27), 다른 OS 영향 검토 포함). 이 배경 실행은 화면을 쓸 수 없어 설치·GUI 실행은 화면 사용(EXECUTION: desktop) 실행에서 한다. 이전 파이프라인 형식은 `work/job270/pipeline-012.py`(설치 → `tools/run_installed_gui.py` → `tools/release_gate.py`). 공유 ZIP 저장 위치는 사용자 확인으로 그대로 둔다.

## Windows 검증 범위와 보고서 하네스 (2026-11-27)

- Bellalun 검증 대상은 Windows 11 Pro와 Windows 11 IoT Enterprise LTSC 24H2다. VXvue의 네 대상 및 이전 후보의 결과와 별도로 기록한다.
- 오판 시나리오, 화면과 기대값 대조표, 실제 중단과 후속 미실행 집계를 기본 [하네스](docs/harness.md)에 연결했다. 지원 대상 지정은 이번 후보의 두 OS 실측을 의미하지 않는다.
- 1.0.0.014 검증판을 빌드하고 설치기와 ZIP 내부 파일의 해시를 확인했다. Windows 실측 상태와 산출물은 [설치판 인수표](docs/installation-acceptance.md#100014-검증판-2026-11-27)에 기록했다.

## 2026-11-27 PC1 설치판 GUI 2회 반복 검증 (AI-Remote-Control #246, 취소로 중단)

- 사용자 요청(2026-11-26): PC1(qa-test-01)에서 최신화·병합·설치 후 WU 전체와 기본기능 전체를 각 2회 반복하고, 의도와 다르면 원인을 고친다. `fix/harness-evidence-20261125`를 main에 fast-forward 병합했고, 자동화 결함 2건을 고쳤다(`d87f510` WU_09 프로세스 종료 판정, `46dfdac` WU_11 가린 화면 캡처). 내부 검증판 1.0.0.010·011·012를 빌드·설치했다. 정식 지정은 하지 않았다.
- 1.0.0.010 첫 회차는 Viewer 창이 오른쪽 세로 모니터에 열려 주 화면 밖 조작 금지 안전장치로 중단됐다(환경 문제). 이후 회차는 시험 동안만 주 화면 하나로 바꾸고 끝나면 3화면으로 되돌렸다.
- 회차별 결과:
  - 1.0.0.010 r1b: WU `20261126-201908-5b356489` PASS 9 · FAIL 1(WU_09) · SKIP 3, 기본기능 `20261126-212919-0d538f93` 게이트 기준 통과.
  - 1.0.0.011 r1: WU `20261126-235011-75e81904` PASS 9 · FAIL 1(WU_11) · SKIP 3, 기본기능 `20261127-010453-d94e1ec8` PASS 25 · MANUAL 1 · SKIP 10(게이트 기준 통과).
  - 1.0.0.012 r1: WU `20261127-050241-53ca9ff5` PASS 10 · SKIP 3(목표 판정). 기본기능 `20261127-061323-847ee574` PASS 24 · FAIL 1 · MANUAL 1 · SKIP 10. 게이트는 허용 목록 밖 FAIL `TC_Basic_WorkFlow_03`(Step 0, `SelectionError: OCR 선택 중단(unreadable): 'TC_WF03_OVERLAY'`)으로 거부했다. 원인은 분석하지 못했다.
  - 1.0.0.012 r2: WU `20261127-073915-7f9ee6b9`가 07:39에 시작해 08:22에 중지 요청 파일로 13/17 단계에서 멈췄다(exit 130). 중지 요청을 누가 남겼는지는 확인하지 못했다. 이 회차의 원상복원이 실행되지 않아 2026-11-27 `tools/recover_preservation.py --apply`로 복구했다. 파일 7개 루트·DB 모두 `verified`, 남은 보존 journal 없음.
- 이슈는 r2 진행 중 사용자 `/cancel`로 취소됐고, 2회 반복 검증은 끝나지 않았다. 남은 일: WF_03 OCR 선택 실패 원인 분석, 1.0.0.012(또는 수정판)로 WU·기본기능 2회 재검증.
- 단위시험 간헐 실패(`test_image_cleanup`, `test_archive_hash_once`, `test_execution_session`의 복원 마무리 `error`)는 재현하지 못했다. 빌드 임시 폴더를 `work/job270/pytest-build-*`에 남겼다. PowerShell 7에서 띄운 빌드가 `PSModulePath`를 물려받아 `Get-Acl`을 못 불러오는 환경 문제도 확인했다.
- 증거: `work/job270/`(파이프라인·빌드·설치 로그), `work/gui-1.0.0.01*-r*/`(verification·게이트), `C:\BellalunAuto\Runs`·`Reports`.

## 2026-11-27 OCR 판독 대조표 (REQ-REPORT-002)

- 사용자 요청: VXvue에 만든 OCR 판독 대조표(`frame/FRAME.md` 2.9)를 Bellalun에도 적용한다. 작업 브랜치 `frame/reading-evidence-20261127`.
- 완료: 공용 파일(VXvue `abb5462`) 반영, `core/reading_evidence.py`, 결과 모델·JSON·저장점 복원·HTML 카드 연결, 단위시험 `tests/test_reading_evidence.py`.
- 붙인 자리: XIPL_03 Step 9 영상 Overlay, WF_03 Step 5(Image Overlay 항목, 환자 정보 교차 확인), WF_03 Step 6·WF_08 Step 5·6(Print Overlay 영역별 항목).
- WF_15 추가(2026-11-27, 사용자 답 "2, ㅇ해주고"): Step 3 패널별 선량(2D 값·3D `--`)·생년월일·환자 ID 칸, Step 4 Preview·View 항목 비교 칸을 붙였다(`core/image_overlay.dose_reading_rows`·`comparison_reading_rows`, 단위시험 `tests/test_reading_evidence.py` 2건). 실제 제품 실행 리포트로는 아직 확인하지 않았다. 같은 날 `frame/reading-evidence-20261127`을 main에 병합했다.
- 남은 자리: WF_08 Step 7 3D 인쇄(OCR 판정이 아니라 픽셀 유사도), XIPL_05 Q.C 점수 항목 OCR(화면 선택용 판독이라 기대 텍스트 대조가 아님), XIPL_03 Overlay의 칸별 크롭(한 영역을 통째로 읽어 칸 위치가 없음), 3D 촬영 TC(`tests/system_compat.py`)의 Step 카드 라벨·환자 정보 OCR(크롭을 파일로 저장하지 않아 조작을 바꾸지 않고는 캡처가 없음).
- 실제 제품 실행으로 리포트 모양을 확인하지 않았다. 다음 설치판 회귀 리포트에서 MANUAL·FAIL 카드의 표를 확인한다.

## 2026-11-25 배포 보관과 설치판 회귀 증거

- 임시 Git 작업 트리와 합성 설치 산출물로 등록 경로 보관, 체크섬 변조 거부, 중간 복사와 최종 이름 변경 실패 후 재시도를 확인했다.
- 모의 설치판 GUI와 회차 자료를 사용해 인수 없는 실행, 정확한 회차·보고서·로그 선택, 다른 회차 자료와 미복원 기록 거부를 확인했다.
- 임시 USB 전용 폴더와 모의 Setting 상태를 사용해 Export 전 나타난 기존 파일, 빠른 전환 순서 누락·중복·비활성 탭을 확인했다. 이 변경의 새 빌드와 실제 설치판 회귀는 남아 있다.
- Windows PowerShell 기본 모듈 경로를 검증 프로세스에 지정한 전체 단위시험에서 1,900건 통과, 3건 건너뜀을 확인했다. 이후 추가한 일시 읽기 오류 재시도와 게시 뒤 정리 오류 회귀를 포함해 변경 범위 76건이 통과했다.

## 2026-11-25 보존본 최근 3회 유지

- 사용자 결정(2026-11-25): 실행마다 쌓인 이미지 사본으로 C: 여유가 부족해 보존본을 최근 3회만 남긴다(REQ-FOLLOWUP-004 개정). `core/preservation_retention.py`를 실행 끝(`run.py` `_finish_generated_image_cleanup`)에 연결했다. 단위시험 `tests/test_preservation_retention.py`.
- 같은 날 사용자 승인으로 PC의 기존 보존본 21회분(`C:\Program Files\BellalunAuto\작업\preservation`)과 격리 사본 109개(`C:\BellalunData\.*.bellalun-*`)를 수동으로 지웠다. 삭제 전 모두 마무리된 실행이었고, 삭제 후 `RunPreservation.pending` = [] 확인. `Reports`·`Evidence`는 남김.
- 설치판에는 다음 빌드부터 적용된다. 현재 설치된 1.0.0은 이전 정책(자동 삭제 안 함)대로 동작한다.

## 2026-11-24 정식 1.0.0 지정

- PC2에서 1.0.0.009 설치판 GUI로 WU 전체(`20261124-151416-48b4bb5c`, PASS 10 · SKIP 3)와 기본기능 전체(`20261124-161528-b8f18f15`, PASS 25 · MANUAL 1 · SKIP 10)를 각 1회 완료했다. 두 회차의 DB·대상 파일 원상복원이 검증됐다.
- 초기 게이트는 기본기능 SKIP 9건 때문에 35/36이었다. 사용자 승인 SKIP 목록을 `REQ-DIST-005`에 반영한 뒤 기존 리포트와 동일 EXE 해시로 재판정해 36/36을 통과했다. 설치판 후보를 다시 빌드하지 않고 정식 1.0.0으로 지정했다. [배포 기록](docs/distribution-guide.md#정식-100-배포-기록)

## 2026-11-24 1.0.0.007 설치판 점검과 하네스 보완

- 1.0.0.007 설치판 기본 회귀(`20261123-212308-5fab6356`)는 PASS 17/FAIL 8/MANUAL 1/SKIP 10, 13.7시간이었다. FAIL 6건(WF05·06·07·08·10·15)은 시험 서버 10.13.0.222 장애에서 왔고, XIPL_06은 Save As 동기 호출에 12.3시간 묶였다. 2026-11-24 현재 시험 서버는 ping·전 포트 무응답이다.
- 사용자 승인(2026-11-24)으로 판정 기준표(REQ-VERDICT-004), 환경 재점검 BLOCKED(005), 멈춤 방지(006), 남은 실행 기록 정리(REQ-QA-002)를 구현했다. VXvue에도 같은 기준표와 TC 판정 순서를 적용했다.
- 2026-11-24 시험 서버 복구 확인. 사용자 지시: 1.0.0.008 빌드·설치 후 WU 단독 검증부터 진행하고, 기본기능은 사용자 승인 뒤에만 실행한다.
- 2026-11-24 1.0.0.008 설치판 WU(`20261124-132044-ad7b473d`, 57.7분)는 PASS 9/FAIL 1/SKIP 3이다. FAIL은 WU_04의 XIPL_06 Save As 파일명 입력이다(멈춤은 없어짐). `WM_CHAR` 입력으로 고쳤고 표준 저장 대화상자 비교로 원인을 확인했다. 소스 XIPL_06 단독 진단은 오늘 날짜 데이터 준비(WF01 재실행)의 Patient List 인식 실패로 판정까지 가지 못했다.
- 사용자 결정(2026-11-24): 1.0.0.009를 빌드·설치해 WU 전체와 기본기능 전체를 각 1회 실행하고, 게이트를 통과하면 다시 컴파일하지 않고 그 EXE를 정식 1.0.0으로 지정한다.
- 사용자 결정(2026-11-24): 전체 회귀는 설치판 GUI로 실행한다(REQ-DIST-009). 에이전트가 승인 문구와 함께 화면을 조작하며, 1.0.0.009 GUI 전체 회귀(WU → 기본기능)는 AI-Remote-Control 이슈로 이 PC(qa-test-02)의 Codex xhigh가 진행한다. VXvue에도 같은 규칙을 적용한다.
- 2026-11-23 배포 후 빌드 전용 폴더 정리 기준을 명시했다.

- 2026-11-23 PC2 설치판 최종 검증은 WF·WU 단독 각 1회로 정했다. 실제 실행 결과는 AI-Remote-Control #216에서 확인한다.

## 2026-11-23 공용 프레임 내부 후보

- 공용 프레임 기준 734f47f의 내부 검증판 번호를 1.0.0.007로 지정했다. 기본기능 결과 XLSX를 다시 열어 원본 TC 수와 준비 단계가 분리되는 것을 확인했다. 설치 수용 결과는 별도로 기록한다.


## 공통 자동화 프레임 1단계 (2026-11-23)

- 목표: VXvue 자동화와 실행 화면·진행 표시·레포트를 같은 틀로 맞춘다(사용자 요청 2026-11-23). 결정: 공용 WinForms 화면, 두 사본 + 해시 검사, 산출물 HTML·JSON·체크리스트 xlsx.
- 완료: `frame/FRAME.md`(계약), `frame/frame.lock.json`, `frame/sync_check.py`, 시험, REQ-FRAME-001, `AGENTS.md` 동기화 규칙. 제품 실행·판정·레포트 동작은 바꾸지 않았다.
- 2단계(레포트 통일) 완료: 공통 절 목록으로 목차·순서 통일, Bellalun CSV·TXT 중단, VXvue 체크리스트 xlsx 저장 위치 수정.
- 3단계(공용 실행 화면) 완료: `core/frame_ui.ps1`·`core/frame_ui.py`를 공유하고 사람이 여는 기본 흐름을 이 화면으로 바꿨다. 다섯 화면은 `-Snapshot` PNG로 그려 확인했다. 실제 제품 실행은 하지 않았다.
- 3-위치 완료: 설치 위치를 C:\ 아래 제품 폴더 하나로 통일, 설정은 `Settings\config.json`, 설치 폴더 권한 정리, 예전 위치 자료 복사(`core/frame_install.py`). 실제 icacls 권한 시험 포함.
- 5단계 완료: 체크리스트 결과 xlsx 공통 "결과 요약" 시트(`core/frame_checklist.py`), 판정 뜻 공통 문장(REQ-FRAME-004).
- 다음 시작점: 4단계 EXE 빌드·설치·화면 확인(사용자 승인 2026-11-23: 빌드·설치·화면 확인까지, 체크리스트 실행 없음), 3-후속(보조 창 이전).

## 릴리즈 폴더 정리 (2026-11-23)

- 최신 빌드 후보 `1.0.0.005`의 Setup과 빌드 기록을 `release/1.0.0.005/`로 옮겼다. 같은 Setup으로 만든 ZIP을 그 폴더에 두고 ZIP CRC·내부 SHA-256·외부 Setup 해시를 대조했다. 이전 빌드 폴더 10개는 휴지통으로 보냈다.
- 다음 배포도 등록된 `auto/release/<버전>/`에 모은다. 생성과 확인 절차는 [배포 안내](docs/distribution-guide.md)에 있다.

## QA 하네스 소스 변경 (2026-11-19)

- 후속 TC·판본·보고서 변경은 [프로젝트 작업 안내](docs/harness.md)에서 시작한다. 기본기능과 WU 기준서를 구분하는 경로와 실제 제출 JSON 예시가 소스 검증에 포함된다.

- 기준서 해시·시트·셀과 TC·구현 함수를 기본 및 WU 보고서에 연결했다. 구판 충돌, 과거 체크리스트의 Pass, 이번 실행의 관찰값을 구별하는 채점 시험을 추가했다. 명령과 제출 형식은 `SPEC.md`의 REQ-TRACE-001에 둔다.

## 현재 상태 — 1.0.27 남은 점 보완, 결합 실행 판정 같음 99.9분 (2026-11-17 run746~749)

사용자 지시(run746): 1.0.26의 남은 점(마무리 9분, WF14·XIPL 각 약 20분, 재사용이 적어 재시작 비용 그대로, WF09 증가 원인 미확정)을 보완하고 검증한다.

| 항목 | 내용 |
|---|---|
| 구현 1.0.27 `44b613a` | REQ-SPEEDUP-007(마무리 해시 줄이기), 008(Viewer 시작 판단·Setting 대기·판정 기록 시각 진단 기록), 009(Setting 그룹·페이지 클릭 대기와 강제 종료 뒤 대기를 신호로). SPEC → 시험 → 구현 |
| 빌드·설치 | 빌드 선행 pytest 1787 통과, runtime 1010개 해시 일치, 작업 파일 2167개 변경·누락 0, 설정 보존 (`work/run746-*`) |
| 결합 실행 `20261117-071745-ee077139` | 99.9분(1.0.26 108.9분). 기본 PASS 25/MANUAL 1/SKIP 10, WU PASS 10/SKIP 3, 세부 224(PASS 220/SKIP 4) — 1.0.26과 TC별로 같음. 파일·DB verified, 서비스 RUNNING, 이미지 격리 파일 0, 미완료 복구 없음, USB 해시 일치, 제품 프로세스 남지 않음 |
| 시간 | 마무리 542.6 → 415.8초(파일 복원 130.7 → 36.2, DB 사전 검증 44.4 → 0.6, 보관본 검증 44.2 → 25.7, 보관 263.9 → 298.5). WF14 1209 → 1028초, XIPL_07 628 → 552초 |
| 실측 중 찾은 결함 | 결합·WU 리포트의 판정 기록 시각이 저장점 재읽기 때 새로 찍힘. 소스에서 수정(`wu_chain.result_from_dict`), 다음 빌드에 반영 |

다음 시작점: 릴리스 수용은 기본·WU를 따로 전체 실행한다(사용자 결정 2026-11-16). 남은 큰 시간은 WF14(약 17분)·XIPL(약 23분)·시험 후 보관(약 5분)이다. 보관 단계 증가 원인과 WF09의 1.0.22 대비 증가 원인은 확정하지 않았다. 상세는 `docs/regression-timing.md` 5.4·6.6·7절.

## 이전 상태 — 1.0.26 남은 단축 후보·콘솔 문구 완료, 결합 실행 판정 같음 (2026-11-17 run742~745)

사용자 지시(run742): 남은 문제와 남은 후보를 개선하고 검증까지 완료한다.

| 항목 | 내용 |
|---|---|
| 구현 1.0.25 `b50092a` | 선택 실행 콘솔·감시 종료 문구(REQ-SPEEDUP-002), `close_examine` 신호 대기·WF13 그룹당 공용 3초(REQ-SPEEDUP-004), 깨끗한 Viewer 재사용(REQ-SPEEDUP-005 신규), 보관본 검증 1회(REQ-SPEEDUP-006 신규). SPEC → RED → GREEN |
| 1.0.25 선택 실행 WF10~13 `20261117-010353-a34eee3f` | PASS 8 / FAIL 1. WF12 FAIL은 재사용 확인이 View 화면을 Patient로 옮겨 재사용한 자동화 결함. 문구·닫기 신호는 확인 |
| 수정 1.0.26 `1a7e1f2` | 재사용 확인을 읽기 전용으로: 앞 TC가 Patient 화면(Examined 창 없음)에 두고 끝났을 때만 재사용 |
| 1.0.26 빌드·설치 | pytest 1765 통과, runtime 1010개 해시 일치, 작업 파일 2129개 변경·누락 0, 설정 보존 (`work/run744-*`) |
| 1.0.26 선택 실행 WF10~13 `20261117-030620-c2cb94b8` | 25.8분, PASS 9 / FAIL 0 |
| 1.0.26 결합 실행 `20261117-033213-01441d1f` | 108.9분(1.0.22 125.9분). 기본 PASS 25/MANUAL 1/SKIP 10, WU PASS 10/SKIP 3, 세부 224(PASS 220/SKIP 4) — 1.0.22와 TC별로 같음. 파일·DB verified, 서비스 RUNNING, 이미지 정리, USB 해시 일치, 프로세스 남지 않음 |

다음 시작점: 릴리스 수용은 기본·WU를 따로 전체 실행한다(사용자 결정 2026-11-16). 남은 큰 시간은 WF14(약 20분)와 XIPL(약 20분), 시험 후 보관(약 4.4분)이다. 상세는 `docs/regression-timing.md` 6.4·6.5절.

## 이전 상태 — 1.0.24 설치판 선택 실행 WF14 PASS (2026-11-16 run738)

사용자 승인(run738): 1.0.24 빌드·설치 뒤 선택 회귀 `--select wf14` 1회.

| 항목 | 내용 |
|---|---|
| 빌드·설치 | 소스 `3e537d9` dirty=false, 빌드 선행 pytest 1748 통과(308 subtests), runtime 1010개 해시 일치. 1.0.23→1.0.24 무인 업데이트 종료0, 작업 파일 2107개 변경·누락0, 설정 보존 (`work/run738-*`) |
| 선택 실행 `20261116-205152-a88ea63c` | 20:51~21:38 KST, 46.1분, completed. 실행 목록 기준 상태 복원·Install_02·DICOM·WF01·WF02·WF03·WF14. **PASS 7 / FAIL 0**. 리포트 `Result_20261116_213422` |
| WF14 | PASS. 열거 행 Print Overlay 6·Image Overlay 8(1.0.22 기본·결합 실행과 같음). 1286초 → 1253초 |
| 설정 그룹 재클릭 생략 효과 | 같은 열거 대상에서 목록 수집 2회 298·300초 → 269·268초(약 60초 감소). 페이지 수집 114초는 그대로. WF14 전체는 33초(2.6%) 짧다 |
| 복원·정리 | 파일 6곳·DB verified, Bellalun Service RUNNING, 이미지 8개(882,668,820 bytes) 정리, 마무리 197초. 제품·자동화 프로세스 남지 않음 |
| 남은 표시 문제 | 콘솔 요약 줄이 여전히 "전체 회귀 완료"·"전체 실행 종료"(리포트·실행 기록은 selected). `NEXT_WORK.md` 후보 |

다음 시작점: 선택 실행 콘솔 문구 정리와 남은 단축 후보(`close_examine` 고정 대기, WF13 숨김 확인, Viewer 재시작 제거, 파일 복원 단축). 릴리스 수용은 기본·WU 따로 전체 실행이다. 상세는 `docs/regression-timing.md` 6.3절.

## 이전 상태 — 1.0.23 설치판 선택 실행 확인, WF14 선행 TC 보완 (2026-11-16 run736)

사용자 승인(run736): 1.0.23 빌드·설치 뒤 선택 회귀 WF14+XIPL 1회.

| 항목 | 내용 |
|---|---|
| 빌드·설치 | 소스 `63d1146` dirty=false, 빌드 선행 pytest 1747 통과, runtime 1010개 해시 일치. 1.0.22→1.0.23 무인 업데이트 종료0, 작업 파일 2096개 변경·누락0, 설정 보존 (`work/run736-*`) |
| 선택 실행 `20261116-191248-48515288` | 19:12~20:20 KST, 68.0분, completed. 실행 목록 Install_02·DICOM·WF01·WF02·WF14·XIPL. PASS 12 / FAIL 1 |
| 선택 실행 동작 | `run_scope: selected`, 리포트 첫 줄 "선택 실행(영향 TC+smoke) — 전체 회귀 아님", meta `selection` 기록 확인 |
| 복원·정리 | 파일 6곳·DB verified, Bellalun Service RUNNING, 이미지 32개(3,996,025,334 bytes) 정리. 복원 `phases`·`timings` 기록 확인(파일 복원 413.8초가 가장 김) |
| XIPL | 01~07 PASS(1.0.22와 같음), 1629초 → 1286초 |
| WF14 FAIL | Step 7 "Overlay 이름 목록에 행이 없다". 선택 규칙이 WF03을 빼서 Print Overlay 행(기준 0, WF03이 6행 생성)이 없었다. 1.0.22 기본 전체는 같은 TC PASS. 제품·대기 변경 문제가 아니다 |
| 수정 | 1.0.24 소스: WF14 선행 TC에 WF03 추가(SPEC REQ-SPEEDUP-002 → RED → 수정 → GREEN). 판정 기준은 그대로 |

다음 시작점: 사용자 승인을 받으면 1.0.24 빌드·설치 → 선택 회귀 `--select wf14`(WF03 포함)로 WF14 PASS와 설정 그룹 재클릭 생략 효과를 확인한다. 상세는 `docs/regression-timing.md` 6.2절.

## 현재 상태 — 1.0.23 소스: 선택 회귀·복원 시간 기록·상태 기반 대기 (2026-11-16 run734)

사용자 지시(run734): "추천대로 진행" — 남은 단축 후보 1~3을 SPEC부터 구현한다.

| 항목 | 내용 |
|---|---|
| REQ-SPEEDUP-002 선택 회귀 | `run-regression --select <TC>`. 기준 상태 복원·DICOM 설정·smoke(Install_02·WF01)·선행 TC 자동 추가. `run_scope: selected`, 전체 회귀·릴리스 게이트에서 제외. 선택 실행 자신의 완료(실행 기록·이미지 정리·정리 재개)는 선택 기준으로 판정. 범위 추천 `tools/impact_scope.py`, 설치판 `--suites run-selected` |
| REQ-SPEEDUP-003 복원 시간 기록 | `restoration.json`·리포트 meta에 `phases`(보관·파일 복원·DB 복원·DB별·대조)와 `timings`(제품 종료·복원 전체·서비스 재기동) |
| REQ-SPEEDUP-004 상태 기반 대기 | 설정 페이지 버튼이 이미 보이면 그룹 재클릭 생략. `ensure_ready`는 기동·실제 로그인 때만 팝업 8초 대기 |
| 순서 | SPEC → RED → 구현 → GREEN. 구현 중 선택 실행이 완료 판정에서 빠지는 결함(전체 회귀 리포트만 찾음)을 찾아 재현 시험 후 고쳤다 |
| 버전 | `bellalunauto/__init__.py` 1.0.23. 빌드·설치·UI 실행은 하지 않았다 |

다음 시작점: 사용자 승인을 받으면 1.0.23 빌드·설치 → 설치판 선택 회귀 1회(제안: WF14+XIPL, 약 60분)로 선택 실행 동작, 복원 `phases`, 상태 기반 대기(WF14 그룹 재클릭·XIPL `ensure_ready`)를 확인한다. 판정은 1.0.22 기본 전체의 같은 TC(WF14 PASS, XIPL 01~07 PASS)와 비교한다.

## 이전 상태 — 1.0.22 설치판 결합 실행 비교 완료 (2026-11-16 run729~733)

사용자 승인(run729): 1.0.22 빌드·설치 뒤 결합 실행 1회. 릴리스 수용은 추천대로 기본·WU를 따로 돌리는 지금 방식을 유지한다.

| 항목 | 내용 |
|---|---|
| 빌드 전 수정 1 | `7dd8f38` 설치판 실행 도구가 `--restore-after`·`--prepared`를 EXE에 넘기지 않아 CLI 전체 실행이 바로 거부되던 문제(REQ-DIST-004) |
| 빌드 전 수정 2 | `6139040` 첫 빌드가 회귀 이름 검사 오탐(주석 속 `install_01`)으로 중단. 검사를 `ast` 기반으로 바꾸고 사슬 함수도 검사, verify 시험 추가(REQ-DIST-003) |
| 빌드·설치 | 소스 `6139040` dirty=false, runtime 1010개 해시 일치. 1.0.21→1.0.22 무인 업데이트 종료0, 기존 작업 파일 2069개 변경·누락0, 설정 보존 (`work/run729-install/`) |
| 결합 실행 `20261116-153658-96d60922` | 15:36~17:42 KST, 125.9분, completed/종료0. 기본 PASS25/MANUAL1/SKIP10/FAIL0, WU TC PASS10/SKIP3, 세부 224(PASS220/SKIP4). 따로 실행과 판정 같음 |
| 복원·정리 | 파일 6곳·DB verified, Bellalun Service·SQL RUNNING, 이미지 37개(4,144,646,340 bytes) 정리, 제품·자동화 프로세스 남지 않음 |
| USB | `D:\BellalunWU09` 6파일·폴더 3개가 실행 전 manifest(`work/run729-usb/`)와 해시 일치 |
| 소요 비교 | 따로 약 206분 → 결합 125.9분(약 80분 단축). 복원 단계는 14.9분으로 따로 실행 1회보다 길다(`docs/regression-timing.md` 6.1절) |

다음 시작점: 후보 2 영향 기반 선택 회귀를 SPEC부터 작성한다. 이어서 후보 3 복원 단계 안 DB·파일·서비스 시간 기록(결합 실행 복원 14.9분 원인 확인), 후보 4 고정 대기 정리 순서.

## 이전 상태 — 회귀 시간 단축: 측정과 결합 실행 구현 (2026-11-16 run728)

지시: 기본·WU 회귀 시간 단축. 1단계 측정은 새 회귀 없이 기존 기록으로 했다(`docs/regression-timing.md`).

| 항목 | 내용 |
|---|---|
| 현재 소요 | 기본 전체 113.5분, WU 전체 92.4~94.3분(run.json 시작~끝). 따로 돌리면 약 206분 |
| 가장 큰 낭비 | WU 체인 79분 중 73.7분이 기본 전체와 같은 TC. WU 전용 실시간 단계는 4.9분 |
| 마무리 | 복원 단계 8.6~9.8분이 대부분. 이미지 정리는 1~2분 |
| 구현 | REQ-SPEEDUP-001 `run-winupdate --with-basic`. SPEC → RED(9건 실패) → 구현 → GREEN |
| 설치판 | 아직 빌드·설치하지 않았다. 비교용 UI 실행(결합 실행 1회, 약 2시간)은 사용자 승인 대기 |

다음 시작점: 승인을 받으면 1.0.22 빌드·설치 → `tools/run_installed_suites.py --suites run-combined`로 1회 실행 → 기본 PASS25/MANUAL1/SKIP10, WU TC PASS10/SKIP3·세부 224와 소요를 `docs/regression-timing.md` 6절에 비교한다.
측정 보조 스크립트는 `work/speedup/`(Git 제외)에 있다.

## 이전 상태 — 1.0.21 결과 창 자동 닫기 개선, 설치판 실측 완료 (2026-11-16 run720·723·727)

REQ-FOLLOWUP-003을 바꿨다(`ea5b0d8`, push 완료). 60초 자동 닫기는 무인 실행에만 적용한다.

| 항목 | 내용 |
|---|---|
| 무인 신호 | `--unattended` 또는 `QA_AUTOMATION_UNATTENDED=1`. 없으면 사람 실행 |
| 표시 | 창 제목 끝 `자동 닫기 꺼짐(사람 실행)` / `N초 뒤 자동 닫힘(무인 실행)` |
| 취소 | 버튼·키보드 버튼 + 창 안 클릭·휠·키 입력 |
| 흔적 | 자동 닫힘 때 알림 센터 알림, `run.json`의 `auto_close`·`result_seen: false`, 다음 실행 때 맨 위 표시 |
| wrapper | `tools/launch_gui.py`, 원격 실행·`tools/run_installed_suites.py` 환경 변수 |
| 소스 검증 | RED 확인 뒤 구현. verify 4개 통과, pytest 1675 passed/2 skipped. 실제 알림이 알림 센터 기록에 남는 것을 확인하고 시험 알림은 지웠다 |

**설치판 1.0.21 실측 (run720·723):**

| 단계 | 결과 |
|---|---|
| 빌드·설치 | 소스 `ea5b0d8`(dirty=false), 실행 파일 1010개 해시 일치. 기존 작업 파일 2023개 변경·누락 0, 설정 보존 |
| 무인 WU 전체 `20261116-074148-cc2791b3` | `tools/launch_gui.py`로 열어 제목 `BellalunAuto 1.0.21 · 60초 뒤 자동 닫힘(무인 실행)` 확인. completed/종료0, PASS10/SKIP3/FAIL0, 복원 verified. 완료 기록 09:14:45 → 창 닫힘 09:15:46, `auto_close.notification`=shown, `result_seen`=false. 알림 센터에 실행 번호·`PASS 10 / FAIL 0 / MANUAL 0 / SKIP 3 / BLOCKED 0`·HTML 리포트 경로가 남음(`work/run720-unattended/notification-history.json`) |
| 무인 재실행 | 같은 도구로 다시 열자 막힘 없이 열리고 맨 위에 "확인하지 않은 마지막 실행 결과"가 보임. 입력 없이 닫은 뒤에도 `result_seen`=false 유지 (`work/run720-chain/`) |
| 사람 실행 WU 전체 `20261116-110601-b740206d` | 신호 없이 연 창 제목 `자동 닫기 꺼짐(사람 실행)`, 같은 미확인 결과 표시, 로그 클릭 뒤 `result_seen`=true. completed/종료0, PASS10/SKIP3/FAIL0, 복원 verified. 완료(12:40:17) 뒤 243초 관찰과 1시간 33분 뒤 캡처에서 창 유지, `auto_close` 없음·알림 없음, `launch_mode` human. 확인 뒤 창을 닫았다 (`work/run720-human/`) |

> **참고** 1회차 관찰기(`work/run720_observer.py`)가 `tasklist` 출력 인코딩 오류로 완료 직후 멈춰, 카운트다운 중 창 제목의 초 단위 기록은 없다. 닫힌 시각은 `run.json`의 `auto_close.closed_at`으로 확인했다. 관찰기는 고쳤다.

VXvue(#148)는 같은 신호 이름과 문구를 쓴다. VXvue 저장소는 이 작업에서 고치지 않았다.

## run718 — 1.0.20 설치판 수용 완료 (2026-11-16)

#140·#145의 1.0.20 설치판 수용 항목을 모두 확인했다. 기본 전체(run710), WU 전체 두 번, 60초 자동 닫기,
다른 GUI 버튼('버전')과 키보드 버튼 실행의 자동 닫기 취소다.

두 번째 WU 전체 `20261116-040240-27920a74`는 05:35 KST에 정상 완료(completed/종료0)했다.

| 항목 | 결과 |
|---|---|
| 판정 | TC13: PASS10 / SKIP3(WU_01·12·13 기존 제외) / FAIL0. 검증 224개: PASS220 / SKIP4 / FAIL0 (79.1분) |
| 복원·정리 | Config·Image·ImageTemp·Export·xipl·usb와 DB verified, Bellalun Service RUNNING. 생성 이미지 29개(2,509,800,758 bytes) 정리 |
| 키보드 취소 | 카운트다운 "51초 후 이 창을 닫습니다" 중 로그 글상자 클릭 → Tab 3번 → '버전'에서 Space. '버전' 창이 열리고 카운트다운 문구가 사라졌다. 80초 뒤에도 GUI 유지 (`work/run714-wu/keyboard-probe.json`, 캡처 `countdown-before-keys.png`·`after-space.png`) |
| USB | `D:\BellalunWU09` 6파일이 실행 전 보존 목록(manifest)과 해시 일치, 빈 폴더 `20261113_045914_48`도 유지 |
| 정리 | 확인 뒤 열린 '버전' 창은 닫았다. 1.0.20 GUI는 열린 상태로 두었다 |

남은 별도 범위(NAS 인증, P10 승인 설치 기준, P11 실제 제품 수명주기, P14 Windows 원격, 다른 OS·계정)는
`NEXT_WORK.md`를 따른다. 이번 결과로 정식 릴리스 판정을 대신하지 않는다.

## run718 — 동작 변경과 SPEC 동기화 검사 (2026-11-16)

| 항목 | 결과 |
|---|---|
| 변경-사양 동반 | `tools/spec_sync_check.py`, commit-msg hook 설치 `tools/install_git_hooks.py`(이 checkout에 설치함). 예외 표기 `[spec-unchanged: <REQ-ID> <사유>]` (REQ-SPECSYNC-001) |
| 추적 범위 | `tests/test_spec_trace_coverage.py`. 미추적 61개 중 근거 있는 기존 파일 7개와 새 시험 2개를 12절로, 52개는 줄이기만 하는 `UNTRACED_BASELINE`에 남김 (REQ-SPECSYNC-002) |
| 게이트 | `botyard.json` 커밋: spec-sync·readiness·traceability·pytest. autoSync·autoPush false. 통과 뒤 42개 행 verified, NFR-BOUNDARY-001 implemented, REQ-VERDICT-003 draft (REQ-SPECSYNC-003) |
| RED→GREEN | 새 시험 RED(모듈·`botyard.json` 없음, 미추적 61개) 확인 뒤 구현. 실제 저장소 사본에서 ① 예외 없는 동작 커밋 ② 없는 REQ-ID ③ hook 우회 커밋의 push 전 검사 ④ 12절 밖 새 파일 ⑤ `verifyTests` 누락 ⑥ 목록 미정리를 모두 실패로 확인. 정당한 예외 표기는 통과 |
| 검증 | pytest 1646 passed/2 skipped, readiness failed0, traceability 이상 없음, spec-sync 위반0 |

공통 SPEC 관리 블록의 "필요하면 `SPEC.md`" 문구는 키트가 덮어쓰는 구역이라 고치지 않았다. 같은 커밋 규칙은 `AGENTS.md` 앞쪽 "동작 변경과 SPEC 동기화" 절에 두고 우선한다고 적었다.
VXvue(#148)는 같은 도구 이름(`tools/spec_sync_check.py`, `tools/install_git_hooks.py`)과 예외 표기를 쓴다.

**다음 작업:** `UNTRACED_BASELINE` 52개를 근거(REQ 본문·`Validates:` 표기) 확인 뒤 12절로 옮겨 줄인다.

## run714 — 1.0.20 WU 통과·버튼 취소 확인 (2026-11-16)

설치판1.0.20 WU 전체 `20261116-005751-f4890649`는 02:18 KST에 정상 완료(completed/종료0)했다.

| 항목 | 결과 |
|---|---|
| 판정 | TC13: PASS10 / SKIP3(WU_01·12·13 기존 제외) / FAIL0. 검증 224개: PASS220 / SKIP4 / FAIL0 (79.3분) |
| 복원·정리 | 파일6·DB·서비스 verified, Bellalun Service RUNNING. 생성 이미지 29개(2,509,800,766 bytes) 정리 |
| 다른 GUI 버튼 취소 | 카운트다운 "51초 후 이 창을 닫습니다" 표시 중 '버전'을 눌렀다. 문구가 사라지고 80초 뒤에도 창 유지 (`work/run710-wu/cancel-probe.json`, 캡처 `countdown-before-click.png`·`after-80s.png`) |
| 알림 처리 | 실행 중 알림 가림 없음 |
| USB | 실행 뒤에도 `D:\BellalunWU09` 6파일이 보존본과 해시 일치 |

키보드 취소를 보려고 같은 GUI에서 WU 전체를 다시 시작했다(04:02 KST, `20261116-040240-27920a74`, 복원=True).
완료되면 로그 글상자를 눌러 포커스 기준을 고정하고 Tab 3번으로 '버전'에 포커스를 옮긴 뒤 Space를 누른다.
이 순서는 실행 전 같은 GUI에서 캡처로 확인했다(`work/run710-wu/focus-strip-t.png`).
결과는 `work/run714-wu/keyboard-probe.json`에 남는다.


## run710 — 1.0.20 기본 전체 통과, WU 전체 (2026-11-16)

설치판1.0.20 기본 전체 `20261115-213201-a2a44246`은 23:11 KST에 정상 완료(completed/종료0)했다.

| 항목 | 결과 |
|---|---|
| 판정 | PASS25 / MANUAL1(Install_01: 승인 Release Note 기준값 필요) / SKIP10(기존 사람 전용·성능·QC 제외) / FAIL0 |
| XIPL06 | 6개 항목 모두 PASS. 1.0.18·1.0.19의 입력 가림 FAIL이 1.0.20 수정으로 해소됨 |
| WF01 | 29개 항목 PASS, Local 성별 F 판독 |
| 복원·정리 | 파일6·DB·서비스 verified, Bellalun Service RUNNING. 생성 이미지 34개(4,024,502,110 bytes) 정리 |
| 자동 닫기 | 정상 완료 뒤 60.45초에 GUI가 스스로 닫힘 (REQ-FOLLOWUP-003) |
| 알림 처리 | 실행 중 알림 가림 없음 |
| 증거 | `work/run705-basic/`, 리포트 `Result_20261115_231102.*` |

00:57 KST에 같은1.0.20 GUI로 WU 전체를 시작했다. 실행 번호 `20261116-005751-f4890649`,
GUI 동의·복원=True다. USB `D:\BellalunWU09` 6파일은 `work/run674-wu/usb-before-manifest.json`과 해시가 같다.
관찰 `work/run710-wu/`. WU가 정상 완료되면 카운트다운 중 '버전' 버튼을 눌러 자동 닫기 취소를
확인하는 분리 확인(`work/run710_cancel_probe.py`, 결과 `cancel-probe.json`)을 함께 띄웠다.

**재개 첫 단계:** WU 결과·복원·정리와 '버전' 버튼 취소 결과를 확인한다. 키보드 버튼 취소는 다음 정상 완료에서 확인한다.

## run705 — 1.0.20 설치와 기본 전체 (2026-11-15)

| 항목 | 결과 |
|---|---|
| 빌드 | 소스 `6e510c0`, dirty=false. Setup SHA256 `85eb55b9…be5a`, EXE `554c9087…7912`, ZIP `cd862106…0f4b`, runtime 1010개 대조 |
| 설치 | 1.0.19→1.0.20 무인 업데이트 종료0. runtime 1010개 해시 일치, 기존 작업 1957파일 변경·누락0, 설정 보존 (`work/run705/installation.json`) |
| 시작 전 | pending 없음, 제품 프로세스 없음 |
| 기본 전체 | 21:32 KST `20261115-213201-a2a44246` 시작. GUI 동의·복원=True. 관찰 `work/run705-basic/` |

**재개 첫 단계:** 기본 전체 종료 뒤 XIPL06 결과, 복원·정리·60초 자동 닫기를 확인한다. 그다음 WU 전체, 다른 GUI 버튼·키보드 취소 수용 순서로 진행한다.

## run703 — XIPL06 원인 확정·수정, 1.0.20 후보 빌드 (2026-11-15)

설치판1.0.19 기본 전체 `20261115-163113-8ee03a21`은 19:3x KST에 abnormal/종료1로 끝났다.
결과는 1.0.18과 같은 PASS23/FAIL1(XIPL06)/MANUAL1/SKIP10이고, 파일·DB·서비스 복원은 verified다.

1.0.19의 가린 창 진단이 원인을 보였다. 적중 창은
`AddInProcess.exe pid=9504 class=HwndWrapper[Process;…] rect=(503,211,841,961) topmost=False`였다.
이 창은 XIPL.STUDIO가 띄운 PIM 편집기이며, 클릭 목표(편집기 제목줄)와 위치가 맞는다.
가림 확인이 XIPL.STUDIO와 프로세스 번호가 다르다는 이유로 제품 창을 막은 자동화 결함이다. 제품 결함이 아니다.

| 항목 | 결과 |
|---|---|
| 수정 | `6e510c0`: XIPL.STUDIO의 직접 자식 `AddInProcess.exe`만, 포커스 해제 클릭 동안만 제품 창으로 인정. 다른 프로그램은 계속 차단 |
| 시험 | 재현 시험 `tests/test_xipl_addin_pointer.py` 3건, 전체 pytest 1618 passed/2 skipped/실패0, readiness failed0 |
| 복구 | 1.0.19 실행의 마무리 대기를 `recover_preservation.py --apply`로 해제(verified, 이미지 보존, pending 없음, `work/run703-recovery/`). 1.0.19 GUI는 정상 닫기 |
| 알림 처리 | 1.0.19 실행 로그에 실행 중 시험 알림 1건 처리 기록. 그 밖의 알림 가림은 없었다 |
| 빌드 | 1.0.20 후보, 깨끗한 소스 `work/run703-1.0.20-source`, 결과 `work/run703-build-result.json` |

**재개 첫 단계:** 빌드 결과를 확인하고 1.0.20을 설치한 뒤 기본 전체를 다시 실행한다. XIPL06 PASS를 본 뒤 WU 전체, 60초 자동 닫기, 다른 GUI 버튼·키보드 취소 수용 순서로 진행한다.

## run702 — 1.0.19 설치와 기본 전체 (2026-11-15)

| 항목 | 결과 |
|---|---|
| 빌드 | 소스 `35701e6`, dirty=false, 빌드 안 시험 1617 passed. Setup SHA256 `2a056d7e…cd77`, EXE `5be3044e…8367`, ZIP `311e7f93…8370`, runtime 1010개 대조 |
| 설치 | 해제한 Setup으로 1.0.18→1.0.19 무인 업데이트, 종료0. runtime 1010개 해시 일치, 기존 작업 1934파일 변경·누락0, 설정 보존 (`work/run702/installation.json`) |
| 첫 시작 | `20261115-162918-f4094d7d`가 TC 전에 abnormal/종료3. 직전 1.0.18 실행의 마무리 대기(pending)가 남아 사양(REQ-FOLLOWUP-004)대로 차단된 것 |
| 중단 복구 | `recover_preservation.py --apply`로 `20261115-121801-bd066fcb` 복구, 종료0. 파일6·DB·서비스 verified, 생성 이미지 보존(삭제0), pending 없음 (`work/run702-recovery/`) |
| 기본 전체 | 16:31 KST `20261115-163113-8ee03a21` 시작. GUI 동의·복원=True. 관찰 `work/run702-basic/` |
| 알림 처리 실물 | 실행 중 사라지지 않는 시험 알림 1개를 띄우자 설치판 실행 로그에 `[toast-guard] … 알림 센터로 옮김 … 배너 사라짐`. 남은 배너0. 외부 감시는 설치 전에 종료 |

> **참고** GUI의 첫 실패 문구는 "새 전체 리포트가 생성되지 않았습니다"뿐이라 마무리 대기 차단이라는 원인이 보이지 않았다. 다음 보완 후보로 남긴다.

**재개 첫 단계:** 기본 전체 종료 뒤 결과·복원·정리·60초 자동 닫기를 확인한다. 그다음 WU 전체, 다른 GUI 버튼·키보드 취소 수용 순서로 진행한다.

## run701 — 1.0.18 기본 전체 결과와 1.0.19 후보 빌드 (2026-11-15)

설치판1.0.18 기본 전체 `20261115-121801-bd066fcb`는 14:01 KST에 abnormal/종료1로 끝났다.

| 항목 | 결과 |
|---|---|
| 판정 | PASS23 / FAIL1 / MANUAL1(Install_01) / SKIP10(사람 전용·성능·QC 등 기존 제외) |
| FAIL | TC_XIPL_compatibility_06 Step1 PASS 뒤 PIM 편집기 제목줄 클릭 전 `ForegroundError`. 다른 프로세스 창(hwnd 22810870)이 10초 넘게 그 점을 차지함. 가린 창: None |
| 복원 | 파일 6범위·4DB·서비스 verified, Bellalun Service RUNNING. 비정상 실행이라 이미지 정리 skipped(삭제0), 자동 닫기 없음(사양대로) |
| 알림 감시 | 실행 중 처리 1건(14:01, 보낸 앱 Windows PowerShell 5.1: 비정상 종료 알림). XIPL06 시각(13:51)에는 처리 기록 없음 → 가림은 알림 배너가 아님 |
| 원시 증거 | `work/run700-basic/`(runtime 스냅숏 포함), 리포트 `Result_20261115_135208.*` |

XIPL06의 가림 창은 이미 사라져 프로그램을 확인하지 못했다. 원인 미확정으로 두고, 제품 결함으로 판정하지 않는다.
오류에 가린 창의 실행 파일·pid·창 종류·위치·항상 위 여부를 남기도록 고쳤다(`35701e6`, 제목은 남기지 않음).
#140의 승인 범위(자동화 장애 수정·재빌드·같은 범위 재실행)에 따라 1.0.19 후보를 빌드한다.
1.0.19에는 알림 배너 자동 처리(REQ-FOLLOWUP-005)와 이 진단이 들어간다.
깨끗한 소스는 `work/run701-1.0.19-source`(35701e6), 빌드 로그·결과는 `work/run701-build*.log`, `work/run701-build-result.json`이다.
1.0.18 GUI는 정상 닫기로 닫았고 제품 프로세스는 남지 않았다.

**재개 첫 단계:** 빌드 결과를 확인한 뒤 1.0.19를 설치한다. 그다음 기본 전체, WU 전체, 60초 자동 닫기, 다른 GUI 버튼·키보드 취소 수용 순서로 진행한다.

## run700 — 알림 배너 자동 처리 구현, 1.0.18 기본 전체 재실행 (2026-11-15)

사용자가 Defender 알림 같은 가림이 다시 생기지 않도록 보완하고 이후 작업을 이어가라고 지시했다.

| 항목 | 결과 |
|---|---|
| 구현 | REQ-FOLLOWUP-005 `core/system_toasts.py`. 제품 조작 중 `새 알림` 배너의 닫기 버튼(`DismissButton`)만 눌러 알림 센터로 옮긴다. 시작 때·1초마다·입력 직전 가림 확인에서 처리 |
| 지킨 것 | 동작 버튼(해제·파일 보내기·검토)·설정 버튼, 다른 앱 창, OS 알림·Defender 설정은 건드리지 않음. 로그에는 보낸 앱 이름·개수만 |
| VXvue 참고 | `VXvue/auto/core/ui.py` `_aim`은 가린 창을 최소화하며 재시도한다. 배너는 최소화할 수 없는 셸 창이라 배너 자체의 닫기 버튼으로 대신했다. VXvue에 알림 배너 전용 처리는 없었다 |
| 실물 확인 | 화면에 남아 있던 Defender 배너 1개(Windows 보안)를 이 모듈로 옮겨 배너가 사라진 것을 화면으로 확인 (`work/run700/live-dismiss.log`) |
| 검증 | 전체 pytest 1613 passed/2 skipped/실패0, readiness failed0(기존 경고2), 커밋 `9799a39` push |

설치판 1.0.18에는 이 코드가 없다. 남은 1.0.18 수용은 승인된 같은 EXE로 진행하고,
그 동안 같은 소스 모듈을 쓰는 분리 감시(`work/run700_toast_guard.py`, 로그 `work/run700/toast-guard.log`)로
배너를 처리한다. 설치판 반영은 새 빌드(1.0.19)와 그 수용 승인이 필요하다.

12:18 KST에 설치된 1.0.18 GUI로 기본 전체를 처음부터 새로 시작했다.
실행 번호 `20261115-121801-bd066fcb`, GUI 동의·복원=True다. 시작 전 pending 없음,
서비스 RUNNING, Viewer·자동화 프로세스 없음, EXE SHA256 `5e74f69c…5788`을 다시 확인했다.
관찰 기록은 `work/run700-basic/`, 상태는 상위 `work/regression_state.143.393.json`이다.

**재개 첫 단계:** 기본 전체의 종료·복원·60초 자동 닫기를 관찰 결과로 확인한다.
그 뒤 WU 전체, 다른 GUI 버튼·키보드 취소 수용 순서로 진행한다.

## run699 — 재개 전 알림 가림으로 대기 (2026-11-15)

run696은 아래 문서 정리와 문서 검사 도중 11:29:47 KST에 강제 종료됐다. run699에서 영향을 다시 확인했다.

| 확인 항목 | 결과 |
|---|---|
| 미완료 복구 | `recover_preservation.py` 조회에서 pending 없음 |
| 중단 실행 기록 | `20261115-110448-0d8dbc80`의 stopped/130·restoration verified 유지, 복구 후 사본6개 SHA 일치 |
| 파일·DB | 6개 보존 범위와 DB 선언 조회 범위가 회귀 전 기준과 일치(조회만 수행) |
| 서비스·프로세스 | Bellalun Service와 SQL 인스턴스 RUNNING, Viewer·자동화 GUI·회귀 프로세스 없음 |
| 문서 | 아래 run696 초안은 증거와 일치해 유지했다. 끊긴 것은 문서 검사 로그뿐이다 |
| 설치 EXE | 1.0.18, SHA256 `5e74f69c…5788`, 소스 `a87d94f`, dirty=false |

새 기본 전체를 시작하기 전 화면 오른쪽 아래에 Windows 보안 `새 알림`이 최상위로 떠 있었다.
승인된 알림 표시기 재시작을 한 번 적용했으나 같은 알림이 새 표시기에서 다시 나타났다.
내용은 Defender가 Worker·키트 파일의 Microsoft 전송 동의를 묻는 것이다.
다른 프로젝트 파일의 보안 결정이므로 해제·파일 보내기·검토·닫기를 누르지 않았다.
같은 위치의 알림이 run690 WF01을 중단시켰으므로 가림이 풀리기 전에는 회귀를 시작하지 않는다.
기록은 Git 제외 `work/run699/`에 있다.

**재개 첫 단계:** 알림이 사라진 것을 확인하고 기본 전체를 처음부터 새로 시작한다.
그 뒤 WU 전체, 정상 마무리·60초 자동 닫기, 다른 GUI 버튼·키보드 취소 수용 순서로 진행한다.

## run696 — 사용자 요청 일시중단 (2026-11-15)

PC2 Worker·키트 업데이트를 먼저 적용하기 위해 사용자가 중단을 요청했다.
기본 전체 `20261115-110448-0d8dbc80`은 WF02 진행 중 11:15:44 KST에 프로젝트의 정식
중단 신호를 전달했고 11:15:46에 stopped/종료130으로 마쳤다. 새 전체 리포트는 없으며
정상 완주·전체 PASS·릴리스 수용으로 판정하지 않는다. 새 회귀나 분리 실행은 시작하지 않았다.

중단 원시 자료 12개 파일과 복구 전 실행 기록·진행 저장점을 SHA 대조해 보존했다.
정식 복구 도구는 종료0이며 Config/Image/ImageTemp/Export/ExportSettingTemp/xipl과 4개 DB의
선언 조회 범위·백업 VERIFYONLY 대조가 verified다. 서비스 RUNNING과 미완료 복구 없음도
확인했다. 생성 Image 정리는 중단 실행이므로 건너뛰었고 삭제 0개다. 기존 원본·사전 사본·
실행 증거를 보존하며 원래 stopped/130 판정을 유지했다.
Viewer·자동화 GUI·감독/시험 프로세스·분리 관찰기의 종료를 확인했다.
복구 영수증과 전후 사본은 Git 제외 `work/run696-stop/`, 원시는 `work/run692-basic/`에 있다.

앞서 같은 설치 1.0.18 EXE의 단독 WF01 `20261115-105624-e8f33ae7`은 29개 항목 모두 PASS였고
성별 F, 파일·4DB 복원과 서비스 RUNNING을 확인했다. EXE SHA256은
`5e74f69c6e721b095a4c5a52182aba4b2f5a70ecf21a861019d5cdc9600a5788`이다.
PC 정리 창의 정상 종료와 승인된 Windows 알림 표시기 복구도 마쳤다. 과거 성별 None의
원인 전체가 확정됐다는 뜻은 아니며 이전 실패 증거는 그대로 둔다. 제품 코드는 변경하지 않았다.

**재개 첫 단계:** 사용자가 이 Issue에서 재개를 지시하면 PC2 업데이트 완료·현재 실행 없음·
복구 영수증과 pending 없음·설치 EXE 신원을 먼저 확인한다. 준비 점검 뒤 기본 전체를 새로
시작한다. 복원 전 회귀의 중간 저장점을 그대로 재개하지 않는다. WU 전체, 정상 마무리·60초
자동 닫기와 다른 GUI 버튼·키보드 버튼의 취소 수용은 남아 있다. SMB/P10/P11/P14와 과거
원본 복구의 기존 제외·미확인, 녹화 제외를 유지한다. 기존 AGENTS.md 사용자 변경은 보존한다.

## run685 문서 정리 이력 — 2026-11-15

사용자가 PC 정리·용량 확보와 이번 구현의 사양 정리를 요청했다. 제어 이슈 #137·#138을
정리 후 종료하고 이후 작업을 Codex Sol/high 새 이슈로 옮기는 요청이다.
현재 소스·설치판은1.0.18 후보이며 제품 회귀는 실행 중이 아니다. 전체 실물 수용은 미완료다.
기존 AGENTS.md 사용자 변경과 Git 제외 원시 결과·백업은 보존한다.

[후속 구현 정리](docs/issue137-implementation-summary.md)에 P1–P14, 공용 보존과 판정 수정의
요구사항·구현·시험·버전별 실물 확인·미완료 조건을 연결했다. SPEC 표지·README 설치 파일 경로·
배포/보존 안내의 현재 버전을 정정했다. 제품 코드와 정상 판정 기준은 변경하지 않았다.
기존 승인·NAS 제외·녹화 제외를 유지하며 문서 정리에 새 제품 사양 결정은 필요하지 않다.

작업 시작 시 job135/command379/run685의 desktop·project_write 예약 소유권을 확인했다.
이전run684 wrapper는 종료됐고 상태는 needs_input/restoration verified였다.
PC 정리 창은 시스템에서 확인됐으나 공식 화면 도구 목록에는 나타나지 않았다.
같은 PC 점검 도구의 temp-old 명령으로24시간 지난 임시 항목만 정리했다.
정리 전218항목/0.73GB에서 이후5항목/표시0.00GB로 줄었고 C: 여유는143.24→약143.80GiB다.
동시 작업이 있어 디스크 차이를 전부 이번 정리의 정확한 확보량으로 보지 않는다.
도구의 최종 완료 요약은 미기록이다. 백업·제품 데이터·원시 증거·다른 앱은 정리 대상에서 제외했다.
PC 정리 창의 버튼 클릭·닫힘은 확인하지 못했으므로 가림 해소 완료로 보고하지 않는다.

문서 검사·준비 게이트 결과는 아래 run685 검증 절에 기록한다.
새 전체 제품 회귀는 후속 이슈에서 가림 해소와 실행 소유권을 확인한 뒤 이어간다.

### run685 문서 검증

문서9개의 제어문자 검사, 로컬 링크82개와 요약의 Python 구현/시험 경로40개 존재 확인을 마쳤다.
SPEC 보존 검사는 기존71개 ID·667개 사실·3개 흐름에서 findings0이다. 관련 범위 시험5개가 통과했고
정적4종·추적성·범위 문서·WU 자체 검사·사내 상세 원본/HTML 동기화는 실패0이다.
독립 검토에서 Critical/Important는 없었고 변경 이력의 Requirement 연결과 예약 소유권의 현재형
표현2곳을 정정했다. 완료 정리94문서/대상0/삭제0/실패0, readiness failed0,
workspace failed0/gateFailures0/checkerError=false를 확인했다.

기존 미확정 사양·문장 길이·보관 후보·생성물 경고와 botyard.json verify 미설정 경고는 유지한다.
문서만 변경했으므로 새 전체 소스 시험·빌드·제품 UI 회귀는 수행하지 않았으며 관련5개 시험을
전체 시험으로 표현하지 않는다. 검증 로그는 Git 제외 `work/run685-docs/`에 있다.
제어 이슈 종료와 신규 이슈 링크는 Hub 최종 보고 및 신규 이슈 본문에서 확인한다.

## run684 진단 이력 — 2026-11-15

설치1.0.18의 전체 수용은 미완료다. run683 기본 전체 실행은34행
PASS8/MANUAL1/FAIL15/SKIP10에서 비정상 종료했다. 최초 WF01 MWL 성별 UI 판독은None이며,
이후 입력 차단으로 남은 TC를 수행하지 못했다. 원시206파일/20,600,247bytes를 별도 보존하고
파일·4DB·서비스 복구와 pending 해제를 확인했다. 이전 절의 실행 중 표현은 당시 기록이다.

같은 EXE로 전면 유지 보조 기능을 끈 WF01 단독 진단을 수행했다.
실행 번호는 `20261115-005517-e51e52d1`이며 전체 GUI 수용 실행이 아니다.
MWL 사전 연결·시험 처방 준비 뒤 Viewer 화면 진입에서 ForegroundError로 중단했다.
실제 클릭 적중 창71060은 다른 프로젝트의 ‘PC 정리’ 창이며 취소 버튼이 있음을 읽기 전용으로
확인했다. 이 창은 조작하지 않았다. 성별 판독 단계는 미도달이므로 원인 해결로 보고하지 않는다.
00:59 KST에6개 파일 범위·4DB 비교·서비스RUNNING 복원 확인을 마쳤다. 원시 결과5파일은
별도 복사 후 SHA 대조했다. 다른 프로젝트 창의 취소 버튼 조작 허용 여부를 기다린다.
허용 전에는 같은 입력 차단 상태에서 전체 회귀를 반복하지 않는다.
증거는 Git 제외 `work/run684-wf01/`, 이전 전체 원시는 `work/run684-basic-preserved/`에 있다.

## 2026-11-13 run666 — 사전 DB 보존 차단 수정 이력

사용자가1.0.13의 설치·기본기능/WU 전체 검증을 승인했다. NAS는 직접 연결을 시도한 뒤
안 되면 이번 실물 범위에서 제외하도록 했고 별도 영상은 없다고 답했다. 승인된 공유에
현재 Windows 계정으로 한정해 연결했으나 오류86/1326이 유지됐다. 자격증명·다른 공유 연결은
바꾸지 않았다. 실제 SMB 수용은 제외하며 성공으로 기록하지 않는다.

납품 ZIP을 해제한 동일 Setup으로1.0.11→1.0.13 업데이트했다. 관리자 설치창은 공식 화면 도구의
권한 수준 제한으로 읽지 못해 Inno 공식 무인 옵션을 사용했다. Setup·자동 준비 종료0,
재부팅 요구 없음, 설치 runtime1,010개 크기·SHA256 일치, 기존 config 보존을 확인했다.
설치된 Auto GUI에서 별도 로컬 차이 보존 경로 저장·준비 점검·전체 실행 전 확인창을 확인했다.
config는 보존 경로 외의 모든 값이 같았다. EXE SHA256은
`d59a3738a917c7d474b2edee9e83af04e3e91c3190ea83abd122068b01d3bb48`이다.
설치 마법사 화면 수용과 기본/WU 전체 제품 회귀·복원·정리·자동 닫기는 아직 완료하지 않았다.

실행 전 DB 보존을 확인하던 중 CONFIGURATION.QC_SCHEDULE에 없는 Key 열을 정렬하는
자동화 오류를 발견했다. 실제 스키마 조회48개 중 이1개만 실패했고 실제 열은
QCType int, ScheduleType int 두 개다. 확인창을 취소했으며 제품 시험·DB 복원은 시작하지 않았다.
소스1.0.14는 모든 행을 실제 두 열로 정렬한다. 조회 실패를 무시하거나 비교 범위를 줄이지 않는다.
스키마를 재현한 시험은 수정 전1 failed/1 passed, 수정 후 관련51 passed다.
독립 코드 검토는 추가 Critical/Important/Minor 없음, 별도 재현시험2 passed다.
이전1.0.14 전체 소스 시험은 `python -X utf8=0 -m pytest tests -q`, 실제 Inno 경로 지정으로
1409 passed+302 subtests passed, skip0,253.33초다. 정적4종·추적성·WU 매핑·범위 검사는 실패0이며
문서 동기화의 기존 시각 경고는 남았다. 완료 정리86문서/삭제0/실패0,
readiness·workspace gate는 실패0이다. workspace는 앱 시험을 실행하지 않아 위 pytest를 별도로 수행했다. 수정 후보 빌드는 별도 수행하며
실제 수용 성공으로 대체하지 않는다.

## 1.0.14 후보 준비와 설치 — 전체 제품 회귀는 미시작

분리 빌드run666은2026-11-13 14:32 KST에 완료됐다. 소스는
`7c7731f6414c6a5e3d1d9123f14d7db8a1a164ca`, source_dirty=false이며 시험·컴파일 생략은 모두false다.
분리 소스의 전체 선행시험은1409 passed+302 subtests passed/skip0,172.08초다.
run667에서 기존 산출물만 독립 재검증했다. ZIP CRC·5개 항목·4개 payload 해시,
해제 파일·런타임1,010개 전체 크기/해시/파일 집합, EXE 버전·도움말 종료0이 확인됐다.
run667에서는 빌드를 반복하거나 후보를 설치하지 않았다. 증거는 Git 제외
`work/run666-build-result.json`, `work/run667-candidate-verification.json`이다.

| 산출물 | SHA256 |
|---|---|
| `release/1.0.14/BellalunAuto-1.0.14-candidate-setup.exe` | `f755127389670e71e5e9bcab44b2c210f76acf8df2adca1c1f06beb361dcb700` |
| 컴파일된 `BellalunAuto.exe` | `8fa4f490c15782b35817ee185cb323a12389713c3a19f9be6770ca0f4a431206` |
| `release/BellalunAuto-1.0.14-release.zip` | `75ee564b2acbdefab2078e35cf43947aca789d27a331494e489d4f4200838ea3` |

사용자가run668에서1.0.14 설치·전체 검증과 자동화 결함의 수정·재빌드·전체 재실행을 승인했다.
같은 목표·범위의 이 승인된 반복 작업은 다시 묻지 않는다. 계획은 ZIP해제→Setup업데이트→
설치된Auto GUI→기본/WU전체→선택복원·결과·Image정리→60초자동닫기·모든취소조건이다.
공용 보존·실행·DB·판정 변경의 영향이 넓어 두 묶음 전체가 필요하다.4–6시간 이상 예상하며
마우스·키보드를 점유하고4DB복원·설정변경·USB왕복을 수행한다. NAS는 이번 범위에서 제외하고
별도 로컬 차이 보존을 사용한다. 새 녹화는 하지 않는다. 전체 수용·릴리스 게이트는 미통과다.

실행 전4DB·빈 Image·QC 참조 및 설정·XIPL·DemoImage의 별도 사전 보존·해시 검증을 마쳤다.
SQL BACKUP/VERIFYONLY와48개 선언 비교 범위의 사본/현재값 일치를 확인했다.
검증 증거는 Git 제외 `work/run666/`와 별도 로컬 저장소에 둔다. 당시 로컬 차이 보존 모델은
C필요39.50GiB/가용176.95GiB로 차단 없음이다. DB 원본 또는 Image를 정상 baseline으로 간주하지 않는다.
제품 DemoImage70개/1,582,850,400bytes를 확인했다. 이후 Demo 획득으로 시험 선행조건을 만들 수
있는지 검증한다. 과거1,938개 영상의 전체 복구를 주장하지 않는다.

## run668 설치 수용과 화면 도구 제약

납품 ZIP에서 해제한1.0.14 Setup을 기존 관리자 실행 환경에서 Inno 지원 옵션으로 설치했다.
설치·자동 준비 종료0, 재부팅 요구 없음이다. 설치 파일1,010개 크기·SHA256을 후보와 대조했고,
기존 작업 파일1,614개 모두 변경·누락0이며 config의 바이트도 같다.
증거는 Git 제외 `work/run668/installation.json`, `workspace-before.json`, `setup.log`다.
설치된 EXE의 조회 전용 selfcheck를 로그 경로를 지정해 실행해 종료0과 기본 설치·연결 점검 통과를 확인했다.
OCR5.4.0/기준5.5.3 차이는 기존 환경 경고로 유지한다.

관리자 GUI를 열었으나 공식 화면 도구는 권한 수준 제한을 표시했고, 기본기능 버튼 클릭이 전달되지 않았다.
창 재조회·새 캡처로 미시작 상태를 확인했다. 제품 시험·DB 복원은 시작하지 않았다.
기존 관리자 환경의 프로젝트 검증 스크립트(pywin32)로 설치된 GUI를 조작하는 방법을 제안했고,
사용자가run669에서 이를 명시적으로 허용했다. 아래 실제 실행으로 이어갔다.
빌드·설치·전체 재검증 자체의 승인도 유지한다. Windows 보안·자격증명 설정은 변경하지 않았다.

## run669 첫 기본기능 실행 중단과 복구

프로젝트 전용 가상 환경에pywin32를 준비했고 관리자 GUI의 기본기능 버튼·실행 전 준비/동의/시작을
실제 화면에서 조작했다. 기본 원상복원 선택은True다. 실행 번호는
`20261113-153021-75e6513f`, GUI 동의 시각은2026-11-13 15:30 KST다.
실제 설치된1.0.14 EXE의 실행 기록에 consent.source=GUI, action=run-regression,
restore_after=true를 확인했다. 사전 보존이prepared를 통과해 TC 실행을 진행했다.
이번 실행은 CLI 전체 회귀로 대신하지 않았다. 승인 Baseline 복원과 제품 조작은 이 실행이 수행한다.

GUI와 제품 실행은 세션에서 분리돼 계속 동작한다. 별도 읽기 전용 감시 프로세스가 실행 상태·
현재 단계·복원 journal·최종 실행 기록과 GUI 종료 시각을 수집한다. 감시는 입력·중단·재실행을 하지 않는다.
진행 파일은 상위 컨테이너 `work/regression_state.135.377.json`, 분리 실행run669의 원래 시작 시각을 유지한다.
원시 로그·실행 전 동의 화면·감시 기록은 Git 제외 `work/run669/` 및 설치 작업 폴더에 둔다.
다른 작업의PC정리 창이 전경에 나타나 다른 창에 입력이 전달되지 않도록 이번 회귀의 중단 파일만 요청했다.
다른 작업의 창·파일·프로세스는 변경하지 않았다. 기존 판정에 미친 영향은 확정하지 않는다.
실행은stopped/130이며 전체 보고서는 생성되지 않았다. 완료나PASS로 취급하지 않는다.
중단 뒤96초 관찰 동안Auto GUI는 닫히지 않았다. 정상완주60초 자동 닫기는 아직 미검증이다.

파일·DB 복원은verified였지만 마무리 대기가 남는 복구 CLI 결함을 재현해 수정했다.
영수증이중단/비정상이고 정상완주 증거·정리 대기가 없는 경우에만 사본·원본·DB·서비스를 재검증한다.
별도 중단 복구 영수증과 원래 판정을 보존한 실행 기록을 저장한 뒤 마무리 대기를 해제한다.
서비스/원본/사본/영수증 저장 실패와 정상완주 증거 우회는 시험으로 차단한다.
독립 검토의 코드1 비정상 경로·고립된 정상완주 증거 지적2건도 실패 시험으로 재현해 수정했다.
최종 관련32개 시험과 독립 재검토의 추가Critical/Important/P2없음을 확인했다.

실제 첫 실행의 복구 CLI를 재검증해 종료0, 파일·DB verified, 서비스RUNNING,
마무리 대기0을 확인했다. 원래stopped/130은 유지했고 image_cleanup은skipped/interrupted_run/삭제0이다.
원시 실행 기록·원본 사본·시험 후 사본·격리 파일은 유지한다. 기본 전체 재실행과WU·정리·
정상완료60초 자동 닫기/모든취소조건 수용은 미완료다. GUI 실행 경로가 바뀌지 않은 운영 복구 도구 수정이며,
설치된1.0.14 EXE는 재빌드하거나 교체하지 않았다.
복구 CLI 수정 뒤 최신 전체 시험은실제Inno경로와Windows기본문자셋으로1423 passed+302 subtests passed,
skip0,143.63초다. 코드 정적4종도 실패0이다. 새 전체 GUI 재실행은 이 단위시험과 구분한다.

복구 도구 수정과 문서·시험은 로컬 게이트를 통과한 뒤 `978906a`로 main에 푸시했다.
같은 설치판1.0.14 GUI에서 기본기능 전체를 다시 시작했다. 새 실행 번호는
`20261113-160917-b9c748bd`이며 GUI 동의와 기본 원상복원True를 기록했다.
다른 작업의 창은 변경하지 않고, 검증 대상 Viewer/XIPL의 창만 앞에 배치하는 프로젝트 전용 조작을 추가했다.
이 조작은 실행이 끝나면 해당 프로그램 창의 원래 배치를 복원하며 읽기 전용 진행 감시와 분리돼 있다.
이 재실행의 최종 결과·복원·정리·자동 닫기와 WU 전체는 아직 미완료다.

## 보존할 기준과 남은 실행

- 현재 설치판1.0.14의 소스는7c7731f이며, 최신 문서 커밋은Git에서 확인한다. 사용자 AGENTS.md 변경은 보존·커밋 제외한다.
- 이전1.0.13 전체시험1407 passed+302 subtests/skip0는 과거 결과다. 새1.0.14 결과와 구분한다.
- 과거 inventory1,938개/152.51GiB 모델은 C513.55/USB15.11GiB에서 공유 보존 시
  C21.60/USB0.79/NAS상한324.27GiB다. 현재 빈 Image는 사용자 삭제 결과다.
- WF14 UPS는Import 제외이며 변경값 유지 검증을 구현했다. 과거 원시 FAIL은 보존하고 별도
  사양 재평가만PASS다. XIPL03은 실제 img/Overlay/재시작 증거가 부족해 전체PASS로 바꾸지 않는다.
- ZIP해제·Setup업데이트는 확인했다. 남은 범위는 설치된Auto GUI→기본/WU전체→
  선택복원·결과·Image정리→60초자동닫기·모든취소조건이다. 승인 범위 안의 자동화 결함 수정·재빌드·전체 재실행은run668의 사용자 허용을 따른다.
- P10은Bellalun 제품 설치/업데이트/제거 검증이다. 현재Auto 설치와 구분한다. 실제 제품
  wrapper의 검증된 인자와 승인 버전 기준 없이 실행하지 않는다. P14는다른Windows PC의
  원격 검증이다. 대상/계정/WinRM·VHD잠금이 없으므로 현재PC의 전체 회귀와 구분해 미검증으로 둔다.
- 녹화·영상 편집·업로드를 수행하지 않는다. 공유 백업·발표 원본을 자동 삭제하지 않는다.

상세 근거는 [검증 범위](docs/practical-preservation-validation.md),
[사양 재평가](docs/spec-reevaluation-2026-11-13.md), [다음 작업](NEXT_WORK.md)을 따른다.


## run670 — 기본 완료 증거 보존과 XIPL 자동화 수정

run669 재실행 `20261113-160917-b9c748bd`는 PASS23/MANUAL1/SKIP10/FAIL2로 완료됐다.
선택한 파일·4DB 복원 검증, Bellalun Service RUNNING, 해당 실행 생성 Image34개
(4,024,501,872 논리 bytes) 정리, 완료 관찰 약60.52초 뒤 GUI 닫힘을 확인했다.
제품 FAIL을 PASS로 바꾸지 않았다. 이전 중단 실행의 자동 닫기 방지 관찰과 구분한다.
결과 JSON SHA256은 `196cf9eddf2d6fb1f6ac19bcf8e7de001d20ace3038f35fb2ca7578c0df3272f`다.
다음 시험 전에 Reports/Evidence/Log346개·229,079,876bytes를 별도 보존하고 전체 해시를 대조했다.

실패2건은 XIPL03·06이다. XIPL03은 Apply 직후 이전 디스크 값을 판정했지만 정상 Save와
재시작 후 동일 결과 파일의 선택 XTP·10개 값이 맞았다. 저장값/Step10 비교는 정상 저장 후로
옮기고 Apply 직후 Overlay와 우측 기본값 판정은 유지했다. 빈 창 제목 때문에 Overlay를
놓친 경로는 고유 컨트롤·창 내부 위치·유일성으로 보완했다. 관련 독립 구현 시험87 passed+6 subtests다.

XIPL06 소형 진단 전 현재4DB·6개 파일 root를 새로 보존했다. 실제 Save As 파일명 칸
중앙이 다른 프로젝트의 PC 정리 창에 가려진 것을 WindowFromPoint로 확인했다.
그 창은 수정·종료하지 않았다. Studio 소유 helper 대화상자에 WM_SETTEXT로 전달하고
실제 Edit 값을 재확인하는 방식으로 수정했다. 원본 TEST PIM을 Load한 뒤 별도 파일이
생성된 것(5,404bytes)을 확인했다. 파일명 입력만 확인한 첫 Untitled 시험에서는 파일이
생성되지 않았으므로 저장 성공으로 세지 않는다. 전체 TC06 성공은 새 GUI 회귀에서 확인한다.

원시 실패는 그대로 유지한다. 설치판1.0.14와 수정 소스1.0.15를 구분한다.
새 후보의 전체 소스 검사·빌드·설치 및 기본/WU 전체 재시험, 모든 자동 닫기 취소 조건은 미완료다.

진단 후 파일·4DB 복원 status=verified와 Bellalun Service RUNNING을 재확인했다.
독립 검토에서 정상 Save를 확인하기 전에 강제 재시작할 수 있는 경로를 지적받아,
동일 검사의 신규 with save 로그1건·모달 부재를 확인하고 실패 시 후속 UI를 차단하도록 보완했다.
저장 미확인7종의 재현 시험과 재검토를 마쳤고 추가 Critical/Important 지적은 없다.
XIPL Save As는 소유 후보 유일성·실제 저장 버튼 역할·파일명 readback 모두 확인하며
외부/중복/Open 대화상자와 입력 실패 시 저장하지 않는 시험을 추가했다.

최종 소스 전체 `python -X utf8=0 -m pytest tests -q`는 실제 Inno 경로 지정으로
1469 passed+302 subtests passed, skip0,165.12초다. 직전1461개 결과는 추가 Save 경계
보완 전 결과로 분리한다. 정적4종·추적성·WU 자체검사는 실패0이다.
완료 정리는89문서/삭제0/실패0, 최종 readiness 실패0이며 기존 미확정·문장 길이 경고는 남았다.
private 운영 상세와 HTML도 갱신해 문서 동기화 검사를 통과했다.
최종 workspace gate는 failed0/gateFailures0/checkerError=false다. 앱 시험 미설정 경고는
별도 수행한 위 pytest와 구분하며 보관본·생성 캐시 경고는 유지했다.
실제 새 EXE 수용 결과로 소스 시험을 대체하지 않는다. 다음은 깨끗한1.0.15 소스의 후보 빌드다.

소스 수정은 `3275be14f009ad3eacc7ae8a3881bb8601979bb4`로 커밋·push했다.
20:05 KST에 같은 커밋의 깨끗한 분리 작업 트리에서1.0.15 후보 빌드를 OS 분리 프로세스로 시작했다.
감시 상태는 상위 `work/regression_state.135.377.json`, 결과는 Git 제외
`work/run670-build-result.json`을 따른다. 빌드·산출물 검증 성공 전에는 새 설치를 시작하지 않는다.

## run671 — 1.0.15 설치와 기본 전체 재검증 시작

분리 빌드run670은20:31 KST에 끝났다. 소스3275be1/source_dirty=false,
시험·컴파일 생략false다. 빌드 내 전체시험1469 passed+302 subtests/skip0,140.03초다.
run671에서 ZIP CRC·5항목/4payload·해제 파일과 런타임1010개 집합/크기/SHA,
EXE 버전·도움말 종료0을 독립 확인했다. 릴리스 gate는 미통과 후보로 유지한다.

| 산출물 | SHA256 |
|---|---|
| 1.0.15 Setup | `8dfe0a18041b063a7f36dbd2f963faa08571d7f9231ebf42ab852a20b2f1771a` |
| 1.0.15 EXE | `21a263dfff3aa362c7f7ebcf1ea80e5d22fda68111aecff47c0fbe8f6b42694b` |
| 1.0.15 납품 ZIP | `f2d8c40a579e978fe3e9beed21e64c55cb0820559cf1fc19f949a4763b45bad8` |

기존 반복 설치·전체 재검증 승인으로 납품 ZIP에서 해제한 동일 Setup을 Inno 공식 옵션으로
1.0.14→1.0.15 업데이트했다. Setup·자동 준비 종료0, 재부팅 요구 없음,
설치 runtime1010개 일치, 기존 작업1704개 변경/누락0, config 바이트 보존을 확인했다.
설치 마법사 화면 수용을 의미하지 않는다. 증거는 Git 제외 `work/run671/installation.json`이다.

일반 Default 입력 데스크톱 확인 후 설치된 Auto GUI를 열고 기본 전체 준비·데이터 변경 동의·
기본 원상복원=True를 확인해20:40 KST에 시작했다. 실행은
`20261113-204028-87eb3b97`, consent.source=GUI/action=run-regression/restore_after=true다.
새 GUI PID/창/EXE 해시를 확인한 별도 native 제어를 사용했고 시작 뒤 원래 창 우선순위로 되돌렸다.
제품 Viewer/Studio만 대상으로 한 창 우선순위 보조와 읽기 전용 감시는 OS 분리 프로세스다.
다른 앱의 PC 정리 창은 조작하지 않았다. 상태 파일은 상위 `work/regression_state.135.377.json`의
run671, 시작 시각20:40:48.236797+09:00을 따른다. 기본 최종 결과·WU·수정 지점 실물 PASS와
복원/정리·자동 닫기/모든 취소 조건은 아직 미완료다.


## run672 — 1.0.15 실패 증거 보존과 복구

기본 실행20261113-204028-87eb3b97은 PASS10/MANUAL1/SKIP10/FAIL15,
복원 PermissionError로 abnormal/exit3이었다. GUI는 종료되지 않았고 생성 Image 정리는0개로 차단됐다.
원본 Reports/Evidence/Log219개·23,065,334bytes를 전체 해시 대조해 별도 보존했다.
원본 보고서 SHA256은 `91175a1014416d135857f695d92c25a3260cbed5ef835863ef4cd749f587e38c`다.

WF01은 MWL 조회1건까지 진행한 뒤 클릭 전 포커스 가드에서 '새 알림' 창에 막혔다.
제목만으로 Windows 알림인지·잠시 나타난 창인지 단정하지 않는다. 후속 선행 데이터 부족 실패가
이어져 이번 결과는 전체 회귀 성공 근거가 되지 않는다. XIPL06은 새 파일 생성·Viewer 선택·
실제 적용까지6개 판정이 PASS다. XIPL03은 Apply 후 기본값·Overlay 판정을 통과했지만 재시작 후
검사 화면 재진입 오류로 전체 PASS가 아니다. 외부 창을 조작하지 않고
Viewer 자체 활성화만 최대10초 시도하며 실제 클릭 위치·컨트롤 상태를 재확인하도록 소스1.0.16을
보완한다. 지속 ForegroundError는 후속 기본/WU 입력을 중단한다.

복원 첫 미완료 작업은 ImageTemp/XIPLTemp/1.img 격리였다. 원래 errno/winerror가 기록되지 않아
권한·공유 잠금 원인을 확정할 수 없다. 재확인 시 Windows Restart Manager의 해당 파일 잠금 소유자는0명,
Studio/helper/Viewer도 없었다. 서버 종료나 전역 권한 변경은 하지 않았다.
기존 복구 CLI --apply로 격리·파일·4DB 복원을 재개해 status=verified,
Bellalun Service RUNNING과 pending 해제를 확인했다. 원래 abnormal/exit3 유지,
interrupted_recovery 별도 영수증, 이미지 정리는skipped/interrupted_run/삭제0이다.
소스에는 향후 오류의 errno/winerror와 비공개 절대경로를 제외한 첫 미완료 상대 작업을 남긴다.
이번 원인을 해결했다고 단정하거나 정상완주·전체 PASS로 승격하지 않는다.

입력 보호는 모든6종 포인터 경로에서 실제 적중 root·PID와 대상 Control 신원/위치를 확인한다.
가려진 내부 팝업은 해당 root만 활성화한다. 지속 차단은 abort 시점의 scoped 관찰자를 통해
즉시 전파하며, 뒤 정리 예외나 XIPL 묶음 내부에서 다음 TC로 넘어가지 않는다.
일반 제품 FAIL과 보통 RuntimeError는 기존처럼 처리한다. 독립 검토의 오클릭·팝업 회복·
중첩 전파·손상된 오류 기록 지적을 각각 재현 시험으로 보완했고 재검토 추가 Critical/Important는 없다.

최종 전체 소스 `python -X utf8=0 -m pytest tests -q`는 실제 Inno 경로 지정으로
1578 passed+302 subtests passed/skip0,183.95초다. 정적4종·추적성·WU 자체검사·문서 동기화 실패0,
완료 정리90문서/삭제0/실패0, readiness·workspace failed0/gateFailures0/checkerError=false다.
기존 미확정·문장 길이·보관본/캐시·앱 시험 미설정 경고는 유지하며 위 pytest를 별도 실행했다.
비정상 GUI가 계속 열린 증거를 수집한 뒤23:36에 다음 설치 준비를 위해 직접 닫았다.
이를 자동 닫기 성공으로 세지 않는다. 다음은 깨끗한1.0.16 후보 빌드·설치와 기본/WU 전체 재검증이다.

수정은 `769c5e31d709a436224882d39174d136ee3d1337`로 커밋·push했다.
23:43 KST에 같은 깨끗한 소스의1.0.16 후보 빌드를 OS 분리 프로세스로 시작했다.
상태는 상위 `work/regression_state.135.377.json`의 run672,
시작2026-11-13T23:43:08.957699+09:00, 결과는 Git 제외 `work/run672-build-result.json`을 따른다.
새 후보 설치·실물 회귀 성공은 아직 확인하지 않았다. 현재 설치판은1.0.15다.


## run673 — 1.0.16 설치·부분 실행과 메타데이터 경합 수정

1.0.16 빌드run672는00:09 KST에 완료됐다. clean769c5e3,시험/컴파일 생략false,
빌드 내 전체1578 passed+302subtests/skip0,155.64초다. run673 독립 ZIP/해제/전체runtime1010개
집합·크기·SHA 및 버전/도움말0을 확인한 뒤 같은 납품 Setup으로1.0.15→1.0.16 업데이트했다.
Setup·자동 준비0, 재부팅 없음, 기존 작업1718개 변경/누락0, 설정 바이트 보존이다.
EXE SHA는 `f80f3db387b37b07bb29ab8c40e9940ada81efe79a4356558498919c89e9502a`,
Setup은 `bdec19ed8fffb8cc4329574c53a1c36f171463823c642462a91d10e28900952c`,
ZIP은 `150dd5f75b17ac6961e4b2363209ee999c885017533868677d45070c69f987ae`다.

00:18 GUI 기본 원상복원=True로 `20261114-001810-a68bf838`을 시작했다.
사전 보존·설치 전제·DICOM 설정 뒤 WF01에서 입력 가림을 감지해 즉시 후속 시험을 차단했다.
부분 결과 PASS3/MANUAL1/FAIL1/SKIP10이며 전체36건 수행이 아니다. 복원 WinError5로
abnormal/exit3, 이미지 정리0, GUI 유지가 확인됐다. 원시10개파일·1,040,774bytes를 해시 대조해
보존했으며 보고서 SHA는 `6dc2d7fe26e72947737f85aabdd11dc25431f9855b1f3856d86000ebaa09f347`다.

종료 후 root66564의 실제 화면·UIA Title/DismissButton에서 현재 BellalunAuto 자체 비정상 종료
알림을 확인했다. 실패 당시 같은 HWND의 본문은 기록되지 않아 최초 가림 알림의 종류는 미확정이다.
현재 확인한 우리 알림만 UIA로 해제해 창 높이0·본문 없음·지점 적중 해제를 확인했다.
다른 프로젝트 창·OS 알림 설정은 바꾸지 않았다. 향후 실행 전에도 우리 알림만 식별해 정리한다.

복원 오류는 errno13/winerror5, 첫 미완료 mkdir/xipl/VAW였다. 이것만으로 실제 실패 syscall의
대상을 확정하지 않는다. 합성 파일에서 일반 읽기·공유삭제 읽기 핸들 모두 os.replace 대상 교체를
Win5로 막았고 읽기가 끝나면 성공하는 것을 두 환경에서 독립 재현했다. 공유삭제 설정만의 수정은
불충분했다. 소스1.0.17은 journal·실행 기록 metadata 교체만 같은 temp/dest로2초/.05초 재시도한다.
오류5/32/33 이외·영구 오류는 기존 실패와 원본을 유지한다. 데이터 격리·DB에는 retry를 넣지 않았다.
정확한 journal/manifest 경로 일치 시 역할 enum도 기록해 다음 오류의 대상을 구분한다.

이번 실제 복원은 기존 CLI --apply로 재개해 종료0, 파일·4DB verified,서비스 RUNNING,
pendingFalse를 확인했다. 원래 abnormal/3과 생성 파일 보존·정리skipped를 유지한다.
GUI의 비정상 유지 증거를 수집한 뒤00:38에 다음 설치 준비를 위해 수동 종료했다.
현재 설치판은1.0.16, 수정 소스는1.0.17이다. 기본/WU 전체 및 모든 취소 조건은 미완료다.

서버14문서 판 bellalun-ee80037fedfea0557f8dc2c5의 auto 지침·Release Note 검색13건과
설치TC 헤더/Step/Expected를 확인했다. 별도 Release Note는 이 목록에 없고 과거 영향평가값은
현재 기준으로 승격하지 않았다. 설치 제품 폴더의 관련 문서 검색도 일치0이다. 읽기 전용 DB 조회로
DATA.SOFTWARE_VERSION.Version의 실제1.0.12.105를 확인했으며 ReleaseVersion이라는 컬럼이나
DB 수준 확장속성은 이 검색 범위에서 없었다. 승인된 현재 모듈별 기준값은 여전히 미등록이다.

metadata writer 수정의 실제 Windows 읽기 핸들·영구 오류 시험과 독립 검토를 마쳤으며
추가 Critical/Important 지적은 없다. 최종 전체 소스 시험은 실제 Inno 경로 지정의
`python -X utf8=0 -m pytest tests -q`, 1597 passed+302 subtests passed/skip0,188.03초다.
정적4종·추적성·WU 자체검사·문서 동기화 실패0, 완료 정리91문서/삭제0/실패0,
readiness·workspace failed0/gateFailures0/checkerError=false다. 이전 버전의 현재 상태 문구도
배포·보존 안내에서 당시 기록으로 구분했다. 기존 미확정·문장 길이·보관본/캐시 경고는 유지한다.
새1.0.17 EXE의 설치·전체 기본/WU 수용 결과를 소스 시험으로 대체하지 않는다.

수정은 `f2854f74d86de7d02c291df329b136537e77fa28`로 커밋·push했다.
00:51 KST에 같은 깨끗한 소스의1.0.17 후보 빌드를 OS 분리 프로세스로 시작했다.
상태는 상위 `work/regression_state.135.377.json`의 run673,
시작2026-11-14T00:51:36.493608+09:00, 결과는 Git 제외 `work/run673-build-result.json`을 따른다.
상태 기록도 같은 메타데이터 교체 보조를 사용한다. 설치판은1.0.16이며 새 후보 수용은 미완료다.

### 같은 run673 후속 — 1.0.17 설치와 기본 GUI 재실행

빌드는00:58 KST에 끝났다. clean f2854f7, 시험·컴파일 생략false, 빌드 내 전체
1597 passed+302subtests/skip0,159.05초다. 별도 ZIP CRC·5항목/4payload·해제 파일과
runtime1010개 전체 집합/크기/SHA, EXE 버전·도움말0을 독립 확인했다.
Setup SHA는 `0211ff8ac76aec7e55576bac3a586f7f81afb479eb00b7633a39e0450d75a0de`,
EXE는 `597d66a751c56e961257a963d71347876dafb61a688a48463ad68b1d19c85f67`,
ZIP은 `87094067e71c46279f51b3c7b9e25ce57c6ef967feae6ea4177e0a2ac097892c`다.

같은 ZIP에서 해제한 Setup으로1.0.16→1.0.17 업데이트했고 설치·자동 준비0,
재부팅 없음, 기존 작업1730개 변경/누락0·설정 보존·설치runtime1010개 일치를 확인했다.
현재 우리 알림이 없는지 확인한 뒤 Default 입력 데스크톱에서 새 GUI를 열었다.
01:04에 GUI 동의·원상복원=True로 기본 전체를 시작했다. 실행 번호는
`20261114-010412-ea03691f`다. 사전 보존을 통과해01:13에는 WF01에서 후속 차단 없이 WF02로
진행했다. 당시 각 TC의 최종 판정은 미확정이었으며 아래 run674에서 종료 결과를 확인했다.
새 읽기 감시는 공유 읽기·쓰기·삭제 허용 핸들로 읽고 파싱 전 핸들을 닫는다.
감시 상태의 교체도 source metadata 보조를 사용한다. 이것을 공유삭제 옵션만으로 해결됐다는
뜻으로 쓰지 않는다. 실제 설치판17의 제한 재시도와 함께 전체 복원 결과를 확인한다.

상태 파일의 이번 감시는 run673/시작2026-11-14T01:04:50.593934+09:00을 유지한다.
증거·설치 영수증·감시 결과는 Git 제외 `work/run673-retry/`다. 설치 마법사 UI·실행 완료·
복원/정리·60초 자동 닫기·모든 취소 조건·WU 전체 수용은 당시 미완료였다.

### run674 — 설치판1.0.17 기본 종료 확인과 WU 전체 시작

기본 실행 `20261114-010412-ea03691f`는02:58에 정상 종료했고36행은
PASS25/MANUAL1/SKIP10/FAIL0이다. 수동1·제외10을 자동 PASS로 합산하지 않는다.
보고서의 source commit은 f2854f7, 버전1.0.17, chain_completed=true이며 종료 코드는0이다.
WF14는 UPS 제외·변경값 유지까지, XIPL03은 결과 생성·재시작 후 img 저장값·Overlay까지,
XIPL06은 새 Parameter의 Viewer 적용까지 PASS다. 과거 실패 원시 결과는 유지한다.

파일6범위·DB 선언 비교/VERIFYONLY·서비스 RUNNING·완료 증명 SHA를 확인했다.
생성 Image34개/4,024,502,174 logical bytes 정리 후 보존 전 파일 상태와 일치했다.
감시는 GUI가 정상 완료 약60.34초 뒤 닫힌 것을 기록했다. 모든 취소 조건 수용을 뜻하지 않는다.
보고서·증거·로그352개/230,095,643bytes를 별도 보존하고 해시를 대조했다.
결과 JSON SHA256은 `d91e1b025b6454aa0ec4d682565133d3bb2e812dbe347c63eefad0fcdf45bb1f`다.
증거는 Git 제외 `work/run674-basic-preserved/`와 `work/run673-retry/`다.

동일 설치판 GUI에서04:30 KST에 WU 전체를 시작했다. 실행 번호는
`20261114-043003-fb73fada`, GUI 동의·시험 후 복원=True다. 시험용 USB의 기존6파일/
120,148,434bytes를 먼저 별도 보존·해시 대조했다. 새 녹화는 하지 않는다.
읽기 전용 감시는 OS 분리 프로세스로 실행하며 상태 파일은 run674,
시작2026-11-14T04:30:17.260358+09:00, wrapper_pid14960이다.
감시·UI 증거는 Git 제외 `work/run674-wu/`다. WU 결과·복원·정리·자동 닫기와
모든 취소 조건은 아직 미확정이며, 전체 수용·본 작업 완료를 선언하지 않는다.

### run675 — WU 준비 단계 차단 보존·복구와 진단 재실행

앞선 WU `20261114-043003-fb73fada`는 WF01의 Scheduled 열 가로 스크롤 입력에서
ForegroundError로 중단됐다. 좌표 적중 창은 Windows 알림 host66564이며 후속 시험은
진행하지 않았다. WU 보고서13행은FAIL9/SKIP4, chain_completed=false다.
9건을 서로 독립적인 제품 결함으로 분류하지 않는다. 원시10파일/810,268bytes를
`work/run675-wu-preserved/`에 보존하고 해시를 대조했다. 결과 SHA256은
`10e3b08aef86206681b0c65724a2088a33be9ea98444ff2186e6ca0e5157d9f2`다.

자동 복원은7파일범위(USB 포함)·DB·서비스를 verified로 기록했다. 정리는
not_normal_completion으로0파일이며96.59초 이후에도 GUI가 열려 있었다.
보존 후 복구 CLI로 미완료 복구 표시를 해제했고 원래 비정상 결과를 유지했다.
당시 조회로 확인한 BellalunAuto 전체 실행 종료 알림만 닫았다. 이 알림의 내용으로
실패 당시 알림의 내용을 소급해 확정하지 않는다. 다른 알림·OS 알림 설정은 변경하지 않았다.

설치 코드 변경 없이 동일1.0.17 GUI에서 WU 전체를06:10에 다시 시작했다.
실행 번호는 `20261114-061046-24620d46`, GUI 동의·복원=True다. USB6파일은 사전 보존본과
해시가 같았다. 알림 창의 출현·크기 변화 시점에만 조회·단일 화면 증거를 남기는 진단을 더했다.
처음 UIA 직접 조회 감시는 응답이 없어 해당 작업 전용 프로세스만 종료하고,
Win32 가시성·사각형 조회 뒤 제한시간5초의 UIA 조회를 수행하는 감시로 교체했다.
녹화나 다른 앱 조작은 하지 않는다. 상태 감시는 run675,
시작2026-11-14T06:11:07.624307+09:00, wrapper_pid1152다.
증거는 `work/run675-wu/`이며 이번 WU 결과는 아직 미확정이다.

이번 문서 checkpoint는 완료 정리92문서/삭제0/실패0, readiness failed0,
workspace failed0/gateFailures0/checkerError=false를 확인했다. 기존 미확정 사양·문장·
보관 후보·생성물 경고와 앱 verify 미설정은 유지한다. 이번에는 실행 코드를 바꾸지 않아
소스 시험을 반복하지 않았으며, 직전1.0.17의1597+302 시험 결과와 구분한다.

### run676 — WU 전체 정상 종료 확인과 자동 닫기 멈춤 수용 시작

WU 재실행 `20261114-061046-24620d46`는07:44에 정상 완료됐다.13행은
PASS10/SKIP3/FAIL0, exit0/chain_completed=true다. 자동 제외3건을 PASS로 합산하지 않는다.
7파일범위(USB 포함)·DB 선언 비교/VERIFYONLY·서비스 RUNNING·완료 증명 해시를 확인했다.
생성 Image29개/2,509,800,778 logical bytes 정리 후 실행 전 파일 상태와 일치했다.
GUI는 정상 완료 약60.48초 뒤 닫혔다. 알림 진단에는 실행 중 재출현이 기록되지 않았다.
보존273파일/221,107,880bytes 해시를 검증했고 결과 JSON SHA256은
`c1a347f000a08976fc045ee988909d5ab335c16b8b29af5d39ead6b88ec1c1a6`이다.
증거는 Git 제외 `work/run676-wu-preserved/`, `work/run675-wu/`다.

완료 카운트다운 중 멈춤 버튼을 누르는 실물 수용은 별도 완료 기회가 필요하다.
09:17 KST에 동일 설치판 GUI·복원=True로 WU 전체를 시작했다. 실행 번호는
`20261114-091704-200daf7f`다. 실행 전 우리 완료 알림만 닫았고 USB6파일은 기존 보존본과
해시가 같았다. 정상 완료·복원·정리 증거 확인 뒤에만 멈춤 버튼을 누르는 전용 감시를 준비했다.
입력 전 창/PID·EXE 해시·기존 화면 크기·좌표 적중 대상을 확인한다. 화면 배치가 바뀌면 입력하지 않는다.
전후 단일 화면과75초 후 창 유지 여부를 저장하며, 화면 증거 검토 전에는 취소 PASS로 보고하지 않는다.
현재 감시는 run676/시작2026-11-14T09:17:22.921385+09:00/wrapper_pid14744이며
`work/run676-wu/`에 기록한다. 전체 수용과 본 작업 완료는 아직 아니다.

### run677 — 멈춤 취소 확인과 다른 버튼 취소 수용 시작

WU `20261114-091704-200daf7f`는PASS10/SKIP3/FAIL0, exit0/chain_completed=true로
정상 완료됐다.7파일범위·DB·서비스 복원과 생성 Image29개/2,509,800,740bytes 정리를 확인했다.
273파일/221,102,253bytes를 별도 보존·해시 대조했고 실행 전 파일 상태와 완료 증명 SHA도 확인했다.
결과 JSON SHA256은 `1f5c5d85c4ba87d437ddd952eadcf32f2f6b2823dd5fcce7d087582b86420d8a`다.
원시 증거는 Git 제외 `work/run677-wu-preserved/`다.

10:52:00에 멈춤 버튼을 누른 전후와75초 뒤 화면을 직접 확인했다.
클릭 전58초 카운트다운 문구가 있었고, 클릭 후 문구가 없어졌으며 멈춤 버튼에 포커스가 표시됐다.
75.22초 뒤에도 창이 유지됐다. 나중 화면에 다른 앱이 겹쳤으나 이를 조작하거나 닫지 않았다.
전후 단일 화면과 감시 기록은 `work/run676-wu/`에 있다. 이 조건의 실물 취소는 확인했다.

12:24 KST에 동일 설치판 GUI에서 WU 전체를 다시 시작했다. 실행 번호는
`20261114-122425-dde98afa`이며 복원=True, USB6파일은 기존 보존본과 해시가 같다.
이번에는 정상 완료·복원·정리 후 ‘버전’ 버튼을 마우스로 눌러 취소를 확인한다.
입력 전 EXE·창/PID·화면 크기·좌표 적중 대상을 확인하고, 버전 대화상자의 실제1.0.17 문구를
확인해 닫은 뒤75초 창 유지와 카운트다운 해제를 기록한다. 화면 증거 검토 전에는 PASS로 보지 않는다.
현재 상태 감시는 run677/시작2026-11-14T12:24:42.491802+09:00/wrapper_pid10260이다.
기록은 `work/run677-wu/`에 남긴다. 키보드 버튼 실행의 취소와 최종 문서·릴리스 정리는 남아 있다.

이번 문서 갱신 검증은 자동 닫기 자체 시험9 passed/0.18초, 완료 정리92문서/삭제0/실패0,
readiness failed0, workspace failed0/gateFailures0/checkerError=false다.
기존 미확정 사양·문장·보관 후보·생성물 경고와 앱 verify 미설정은 유지한다.
실행 코드 변경은 없으며 이9개 시험을 전체 소스 시험이나 실물 취소 조건의 대체로 쓰지 않는다.

### run678 — 다른 앱 가림으로 중단된 WU 보존·복구와 재실행

WU `20261114-122425-dde98afa`는 정상 완료 전 중단돼 버전 버튼 취소는 미수행이다.
원시17파일/1,106,595bytes를 `work/run678-wu-preserved/`에 보존·해시 대조했다.
결과 SHA256은 `991109604fb2e81a3e8add75405a952ae3cb2874e38f142fcc34c2dfea1754e1`다.
WF02의 Patient 화면 진입 실패가 먼저 있었고 WF04의 영상 선행조건도 없었다.
이후 WF05에서 입력 적중 root71060을 확인해 후속 TC를 차단했다. 이 HWND는 현재
다른 프로젝트의 ‘PC 정리’ 창이다. WF02까지 같은 원인이라고 소급해 확정하지 않는다.

자동 복원은 verified였으나 완료 후속 처리 표시가 남아, 보존 후 복구 CLI로 파일·DB·서비스를
재확인하고 pending을 해제했다. 원래 비정상 판정과 생성 이미지 보존을 유지했다.
다른 프로젝트 창·프로세스·설정은 변경하지 않았다. 우리 비정상 종료 알림만 닫았다.

14:10 KST에 같은 설치판 GUI에서 WU 전체를 재실행했다. 실행 번호는
`20261114-141001-89255190`, 복원=True이며 USB6파일은 기존 보존본과 해시가 같다.
기존 운영 감시는 처음 본 제품 창에만 전면 유지를 적용했다. 이번에는 Viewer/Studio의
확인된 실행 경로에 속하는 현재 가장 앞선 제품 창 하나에만 전면 유지를 재적용한다.
제품 팝업의 상대 순서를 유지하고 종료 시 원래 창 속성을 복구한다. 다른 앱에는 입력하거나
창 속성을 바꾸지 않는다. 제품 입력 가드와 판정 기준은 그대로 유지한다.

이번 버전 버튼 취소 수용은 재실행 결과와 화면 증거로 확인해야 한다.
상태 감시는 run678/시작2026-11-14T14:10:16.599127+09:00/wrapper_pid16164다.
로그·UI 증거는 `work/run678-wu/`이며 성공·해결 완료로 보고하지 않는다.

### run679 — 전면 유지 감시 수명 오류와 로그인 차단 전파 수정

WU `20261114-141001-89255190`는13행FAIL10/SKIP3, chain_completed=true로 기록됐다.
전면 유지 운영 감시가14:14:41에 사라지는 팝업의 SetWindowPos 오류87로 종료됐고,
뒤의 로그인 시도는 PC 정리 root71060에 입력 적중이 막혀 반복 실패했다.
계정 오류로 단정하거나 다른 프로젝트 창을 닫지 않는다. 버전 취소 감시도
정리 상태가 no_generated_images인 경우를 거절해 입력하지 않았고, GUI는 약60.35초 뒤 닫혔다.
따라서 버전 버튼 취소는 미수행이며 이 실행의 정상 체인 기록을 수용 성공으로 쓰지 않는다.

20파일/1,350,881bytes를 `work/run679-wu-preserved/`에 보존·해시 대조했고,
실행 전 파일 상태와 완료 증명 해시도 확인했다. 결과 SHA256은
`20d0d047a620e6621f1c5929b60f23075a4d965f609d3d2ff0982d3a9c5012c4`다.
파일·DB 복원/서비스 verified, pending=false, 생성 이미지 없음으로 정리0이다.
원시 결과를 소급 수정하지 않는다.

로그인 재시도 두 경로가 ForegroundError를 문자열로 바꿔 FlowError/RuntimeError로 던져
실행 차단 근거를 잃는 것을 재현했다. 소스1.0.18은 일시 차단의 제한 재시도를 유지하되,
마지막 로그인 시도가 입력 차단이면 원래 예외 객체를 다시 전달한다. 이후 일반 로그인 실패라면
이전 입력 차단으로 바꾸지 않는다. 사양과 입력 안전 가드는 유지한다.
재현3 failed/17 passed에서 수정 후 관련118 passed/15.90초다. 독립 리뷰는 결함 없음이며
별도35 passed/16.94초를 확인했다. 전체 소스 시험·새 후보 빌드와 설치판 전체 수용은 별도로 진행한다.

최신1.0.18 전체 소스 시험은 `python -X utf8=0 -m pytest tests -q`에 실제 Inno 경로를 지정해
1601 passed+302 subtests/skip0,170.70초다. 정적4종·추적성·WU 자체 점검은 실패0이며
상위 상세 원본/HTML을 현재 상태로 갱신한 뒤 문서 동기화도0이다.
전면 유지 운영 감시의 오류87/1400은 기록 후 창을 재열거하도록 별도 템플릿을 준비했다.
이 보조 감시는 제품 코드나 예외 타입을 바꾸지 않으며 실제 UI 재검증 전 해결 완료로 보지 않는다.

완료 정리는92문서/삭제0/실패0, readiness failed0,
workspace failed0/gateFailures0/checkerError=false다. 기존 미확정 사양·문장·보관 후보·생성물과
앱 verify 미설정 경고는 유지하며 전체 pytest를 별도로 수행했다. 새 후보는 이 검증된 소스로 빌드한다.

### run680 — 1.0.18 빌드 확인·설치와 기본 GUI 전체 시작

빌드run679는16:34 KST에 끝났다. 소스a87d94f/source_dirty=false이며 시험·컴파일 생략false다.
빌드 안 전체 시험은1601 passed+302 subtests/skip0,163.28초다. 독립 검증에서 ZIP CRC·5항목/
4payload, 해제 파일, runtime1010개 전체 집합·크기·SHA, EXE 버전·도움말 종료0을 확인했다.
Setup SHA256은 `1d83136fa29e58f9045c7dd75f14ed7524125450c422909580645941834e8a69`,
EXE는 `5e74f69c6e721b095a4c5a52182aba4b2f5a70ecf21a861019d5cdc9600a5788`,
ZIP은 `5057af3e4e3a79e0a78c9135a9ced5bfa1b762aac65952dc25fb687a77d435fd`다.

동일 ZIP에서 해제한 Setup으로1.0.17→1.0.18을 업데이트했다. 공식 무인 옵션을 사용했고
설치·자동 준비 종료0/재부팅 없음이다. 설치runtime1010개를 대조했고 기존 작업1838파일은
변경·누락0, 설정 바이트도 유지됐다. 설치 마법사 화면 수용으로 보고하지 않는다.
증거는 `work/run680-candidate-verification.json`, `work/run680/installation.json`이다.

Default 입력 데스크톱을 확인하고 우리 완료 알림만 닫은 뒤18:08 KST에 설치된GUI로
기본 전체를 시작했다. 실행 번호는 `20261114-180821-e56d2165`, GUI 동의·복원=True다.
수명 오류87/1400을 기록 후 재열거하는 제품 전면 유지 운영 감시를 적용했다.
다른 프로젝트 창·프로세스·설정은 변경하지 않는다. 이번 기본 결과와 수정 해결 여부는 미확정이다.
상태 감시는 run680/시작2026-11-14T18:08:33.033520+09:00/wrapper_pid7152이며
`work/run680/`에 기록한다. 종료 후 기본 원시 증거·복원·정리·60초 닫기를 확인하고
WU 전체와 다른 버튼·키보드 취소 수용을 이어간다. 전체 작업 완료는 아직 아니다.

### run681 — 1.0.18 기본 부분 중단 보존·복구와 읽기 진단 재실행

기본 `20261114-180821-e56d2165`는23행PASS10/MANUAL1/FAIL2/SKIP10에서 중단됐다.
WF01은 Local Sex UI 판독None, WF09는 예상Export 창과 실제Viewer 창의 입력 적중 불일치다.
후속 TC를 차단해 abnormal/chain_completed=false로 기록했고, 이미지 정리0·96.62초 이후 GUI 유지가
확인됐다.6파일범위·DB·서비스 복원 verified였고, 보존 후 복구 CLI로 pending을 해제했다.
115파일/18,377,566bytes 원시 증거를 `work/run681-basic-preserved/`에 보존·해시 대조했다.
원시 결과 SHA256은 `1da747f3bd3bb705f8720d303712ec3de800d01ff4ff8fb708cf2e25890278ce`다.

독립 진단에서 Local DB 성별은F이며 ID·이름·생년월일도 이전 성공 실행과 같았다.
UI 성별None은 실제 무선택·판독 불가·복수 선택 검출을 합친 값이고, 판독 시점 화면은 없었다.
따라서 제품 성별 결함이나 특정 판독 원인을 확정하지 않는다. DB 값으로 UI 검증을 대신하지 않는다.
전면 유지 보조 감시에 EXPORT.MANAGER.exe가 빠져 Viewer가 Export 창을 가릴 수 있었으므로,
승인 제품의 해당 실행 경로를 포함하고 현재 활성화된 제품 창을 우선하도록 운영 감시를 보완했다.
다른 앱을 조작하거나 제품 코드·판정 기준을 바꾸지 않았다.

20:30 KST에 같은1.0.18 설치판 GUI·복원=True로 기본 전체를 재실행했다.
실행 번호는 `20261114-203039-5dd30fbe`다. WF01의Local 화면에서 성별 컨트롤·좌표·픽셀 판정과
동일 시점 화면을 읽기 전용으로 수집한다. 각 화면 상태에서 제한된 단일 화면만 저장하고
WF01을 벗어나면 감시를 끝낸다. 새 녹화는 하지 않는다.
현재 상태 감시는 run681/시작2026-11-14T20:30:51.304642+09:00/wrapper_pid8632이며
로그·진단 증거는 `work/run681-retry/`다. 기본 전체·WU와 취소 조건 수용은 아직 미완료다.

### run683 — DICOM 준비 부분 실패 보존과 팝업 순서 유지 검증

재실행 `20261114-203039-5dd30fbe`는 DICOM 준비에서14행PASS2/MANUAL1/FAIL1/SKIP10으로
중단됐다. Storage 콤보 항목을 찾지 못했고 Print 입력값도 불일치했다. WF01에 도달하지 않아
읽기 진단의 성별 화면은0건이다. 이를 성별 문제 해소로 해석하지 않는다.
7파일/573,516bytes를 `work/run683-basic-preserved/`에 보존·해시 대조했다.
결과 SHA256은 `f077ffb4e289f0e30c7f8f82ad6ec7b67a41bc97387f48d1224c568a6eb6019a`다.
파일·DB·서비스 복원 확인 후 복구 CLI로 pending을 해제했고 원래 비정상 결과·이미지를 유지했다.

운영 감시가 활성 부모 창을 직접 고르면서 같은 프로세스의 더 앞선 콤보 팝업을 가릴 수 있는
규칙을 확인했다. 활성 제품 프로세스 안에서 가장 앞선 창을 고르고, 외부 앱이 활성인 경우에는
허용된 제품 창 중 가장 앞선 것을 유지하도록 보완했다. 기존 규칙을 실행한 팝업 실패 대조와
Viewer 팝업·Export Manager 전환·외부 앱·무효 창·빈 목록5개 사례를 확인했다.
다른 앱 조작·제품 코드·Expected 변경은 없다. 실제 DICOM 통과 여부로 추가 확인한다.

22:11 KST에 같은1.0.18 GUI·복원=True로 기본 전체를 시작했다.
실행 번호는 `20261114-221102-ea4d8ad6`이며 성별 읽기 전용 진단도 유지한다.
이번 상태 감시는 run683/시작 시각·wrapper_pid는 상위 진행 JSON의 실제 새 감시 값을 따른다.
증거는 `work/run683-retry/`다. WU 전체와 다른 버튼·키보드 취소 수용은 여전히 남아 있다.

새 감시의 실제 값은 run683/시작2026-11-14T22:11:21.074251+09:00/wrapper_pid10344다.
22:15에 DICOM 준비를 지나 WF01로 진행했고, 이후 WF02의 선행 보류 검사 실패 로그를 확인했다.
성별 진단은0건으로 종료돼 Local 화면 도달 여부와 최초 실패를 최종 결과로 확인해야 한다.
22:19 현재 후속 시험을 수행 중이며 새 실행 전체를 PASS로 해석하지 않는다.
이번 문서 검사에서는 완료 정리92문서/삭제0/실패0, readiness failed0,
workspace failed0/gateFailures0/checkerError=false, 문서 동기화0을 확인했다.
기존 경고는 유지하고, 실행 코드 변경이 없어 전체 소스 pytest를 반복하지 않았다.
