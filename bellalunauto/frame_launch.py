# -*- coding: utf-8 -*-
"""사람이 여는 기본 실행 흐름을 VXvue와 같은 공용 화면으로 보인다 (REQ-FRAME-002, frame/FRAME.md 2.2).

1. 시작 → 2. 준비 점검 → 3. 실행 동의 → 4. 진행 → 5. 결과.
시험 실행·동의 검증·실행 기록은 기존 `gui.RunController`·`runplan`·`runs`를 그대로 쓴다.
PC별 설정, 수동 검토와 공유 ZIP 범위 선택은 공용 화면을 쓴다. 무인 실행(`--unattended`)도 정상 완주 뒤 공용 결과 화면을 쓴다.
"""
from __future__ import annotations

import json

import os
from pathlib import Path

from core import frame_ui as ui

TARGETS = (('run-regression', '기본기능 체크리스트'), ('run-winupdate', 'Windows Update 체크리스트'))
TARGET_LABEL = dict(TARGETS)
SELECT_TARGETS = {'select-basic': 'run-regression', 'select-wu': 'run-winupdate'}
STATUS_LABEL = {'completed': '자동 실행 완료', 'stopped': '중단', 'abnormal': '비정상 종료',
                'uac_cancelled': 'UAC 취소 — 시험 시작 안 함', 'running': '실행 중'}
HOME_LINES = (
    'Bellalun Viewer의 QA 체크리스트를 실제 화면에서 자동으로 수행합니다.',
    '각 TC의 판정(PASS·FAIL·MANUAL)과 근거 화면을 레포트로 남깁니다.',
    '시험 중에는 마우스·키보드를 쓰지 마세요. 끝나면 결과 화면이 열립니다.',
)


def product_label():
    from . import __version__
    return f'BellalunAuto {__version__}'


def _verdict_text(verdicts):
    from .completion_notice import verdict_totals
    return verdict_totals(verdicts or {})


def last_result(record):
    """시작 화면의 마지막 실행 결과 한 줄. 기록이 없으면 None."""
    if record is None:
        return None
    data = record.data
    verdicts = {k: v for k, v in (data.get('verdicts') or {}).items() if k in ui.VERDICT_LEVEL}
    level = ui.outcome_headline(verdicts, aborted=data.get('status') != 'completed')['level']
    target = TARGET_LABEL.get(data.get('action'), data.get('action', ''))
    text = (f"{data.get('run_id', '')} · {target} · {STATUS_LABEL.get(data.get('status'), data.get('status'))}"
            f" · {_verdict_text(data.get('verdicts'))}")
    return {'text': text, 'level': level}


def home_data(record=None, first_run=False):
    tips = ['처음이면 "준비 점검 시작"을 누르세요. 시험 전에 고칠 것을 표로 알려 주고, 아직 시험은 시작하지 않습니다.']
    if first_run:
        tips.insert(0, '이 PC의 설정을 자동으로 찾아 저장했습니다. 준비 점검에서 "조치 필요" 항목만 채우면 됩니다.')
    return ui.home(product_label(), '무엇을 할까요?', HOME_LINES,
                   [ui.button('inspect', '준비 점검 시작', primary=True), ui.button('settings', 'PC별 설정'),
                    ui.button('results', '결과 폴더 열기'), ui.button('review', '수동 검토'),
                    ui.button('share', '공유 ZIP'), ui.button('close', '닫기')],
                   last_result=last_result(record), tips=tips)


# PC별 설정 칸 이름 → 같은 내용을 보는 준비 점검 항목 이름(app.diagnostics). 한 줄로 합칠 때 쓴다.
SAME_CHECK = {'승인 Baseline 폴더': '승인 Baseline', '사양 / 매뉴얼 폴더': '근거 문서'}


def inspection_rows(items, config_errors=()):
    """점검 표의 행. 비어 있는 PC별 설정과 같은 이름의 점검 실패는 한 줄로 합친다."""
    rows, merged = [], set()
    for error in config_errors:
        field, _, detail = str(error).partition(':')
        field = field.strip() if detail else 'PC별 설정'
        merged.add(field)
        merged.add(SAME_CHECK.get(field, field))
        rows.append({'status': '조치 필요', 'level': 'bad', 'item': field,
                     'result': (detail.strip() or str(error)) if detail else str(error),
                     'fix': '"PC별 설정"에서 값을 입력하고 "다시 점검"을 누르세요.'})
    for item in items:
        if not item.get('ok') and not item.get('notice') and item.get('name') in merged:
            continue
        if item.get('notice'):
            status, level = '안내', 'info'
        elif item.get('ok'):
            status, level = '정상', 'ok'
        else:
            status, level = '조치 필요', 'bad'
        rows.append({'status': status, 'level': level, 'item': item.get('name', ''),
                     'result': item.get('detail', ''), 'fix': '' if item.get('ok') else item.get('fix', '')})
    # 고칠 것을 먼저 보인다. 같은 상태 안에서는 점검 순서를 지킨다.
    order = {'bad': 0, 'info': 1, 'ok': 2}
    return sorted(rows, key=lambda row: order.get(row['level'], 3))


def inspect_data(items, config_errors=(), *, path_blocked=False):
    rows = inspection_rows(items, config_errors)
    problems = sum(1 for row in rows if row['level'] == 'bad')
    if config_errors:
        headline = {'text': f'시작 전에 해결할 문제 {problems}개 — PC별 설정을 먼저 채우세요.', 'level': 'bad'}
    elif path_blocked:
        headline = {'text': 'Viewer 데이터 경로를 먼저 확인하세요.', 'level': 'bad'}
    elif problems:
        headline = {'text': f'확인할 문제 {problems}개 — 해결하지 않으면 시험이 환경 점검에서 멈출 수 있습니다.',
                    'level': 'warn'}
    else:
        headline = {'text': '시작할 수 있습니다. 실행할 체크리스트를 고르세요.', 'level': 'ok'}
    blocked = bool(config_errors) or path_blocked
    targets = [ui.button(key, label, primary=(index == 0), enabled=not blocked, target=True)
               for index, (key, label) in enumerate(TARGETS)]
    targets.extend(ui.button(key, TARGET_LABEL[action] + ' TC 선택', enabled=not blocked, target=True)
                   for key, action in SELECT_TARGETS.items())
    return ui.inspect(product_label(), '준비 점검', headline, rows, targets,
                      [ui.button('reinspect', '다시 점검'), ui.button('settings', 'PC별 설정'),
                       ui.button('home', '처음으로')])


def selection_data(action, resource_dir=None):
    from core.selection import BASIC_CASE_IDS, WU_CASE_IDS
    from tests.winupdate import WU_TITLES

    wu = action == 'run-winupdate'
    cases = WU_CASE_IDS if wu else BASIC_CASE_IDS
    titles = WU_TITLES if wu else {}
    if not wu and resource_dir:
        try:
            entries = json.loads((Path(resource_dir) / 'automation_scope.json').read_text(encoding='utf-8'))
            titles = {row['tc_id']: row['title'] for row in entries if row.get('title')}
        except (OSError, ValueError, KeyError, TypeError):
            pass
    toggles = [{'key': case, 'value': False,
                'label': f"{case} · {titles[case]}" if case in titles else case}
               for case in cases]
    return ui.confirm(product_label(), TARGET_LABEL[action] + ' TC 선택',
                      ['실행할 TC를 한 개 이상 선택하세요. 필수 선행 단계는 실행 전 확인 화면에 표시합니다.'],
                      [{'key': 'selection_ack', 'label': '선택한 TC를 확인했습니다.'}],
                      '선택 확인', toggles=toggles)


def path_facts(plan):
    proof = plan.get('viewer_data_path')
    if not proof:
        return []
    root = proof['root']
    configured = proof.get('configured')
    facts = ['Viewer 데이터 경로: ' + (f'{configured} → {root}' if configured and configured != root else root)]
    evidence = proof.get('evidence') or {}
    if evidence.get('log_path') and evidence.get('event_at'):
        facts.append(f"경로 확인 근거: {evidence['event_at']} Viewer 이벤트 · {evidence['log_path']}")
    return facts


def confirm_data(plan):
    from core.run_preparation import preparation_items
    from .runplan import format_plan
    action = plan['action']
    usb = plan.get('changes', {}).get('usb', {}).get('enabled')
    checks = [{'key': item['key'], 'label': item['label']}
              for item in preparation_items(action, **({'requires_usb': usb} if usb is not None else {}))]
    checks.append({'key': 'agree', 'label': '위 변경에 동의합니다'})
    facts = [f"실행할 체크리스트: {TARGET_LABEL.get(action, action)}",
             '시험 동안 Bellalun Viewer와 관련 서비스가 여러 번 다시 시작됩니다. 마우스·키보드를 쓰지 마세요.',
             'UAC 권한 승인은 아래 데이터 변경 동의를 대신하지 않습니다.']
    restore = {'key': 'restore_after', 'value': True,
               'label': '시험 종료 후 DB·변경 대상 파일을 실행 전 상태로 복원 (이번 실행만)',
               'note': '복원은 매 실행 기본 선택이며 이번 실행에서 해제할 수 있습니다. 원상복원을 해제하면 '
                       'DB의 영상 참조를 보존하기 위해 생성 이미지 자동 삭제도 하지 않습니다.'}
    toggles = [restore]
    proof = plan.get('viewer_data_path')
    if proof and proof['root'] != proof.get('configured'):
        toggles.append({'key': 'save_viewer_path', 'value': False,
                        'label': '감지된 경로를 이 PC 설정에 저장'})
    return ui.confirm(product_label(), '실행 전 확인 — 데이터 변경 동의', facts + path_facts(plan),
                      checks, '동의하고 시작', details=format_plan(plan), toggles=toggles)


def apply_consent(plan, answer):
    """동의 화면의 답을 실행 계획에 옮긴다. 모든 필수 확인이 없으면 ValueError."""
    from core.run_preparation import preparation_complete, validate_preparation
    checked = [key for key in answer.get('checked') or [] if key != 'agree']
    usb = plan.get('changes', {}).get('usb', {}).get('enabled')
    usb_options = {'requires_usb': usb} if usb is not None else {}
    if 'agree' not in (answer.get('checked') or []) or not preparation_complete(plan['action'], checked, **usb_options):
        raise ValueError('모든 확인 항목을 체크해야 시작할 수 있습니다.')
    validate_preparation(plan['action'], checked, **usb_options)
    plan['preparation_checked'] = checked
    plan['restore_after'] = bool((answer.get('toggles') or {}).get('restore_after', True))
    return plan


def progress_data(record, process_id, stop_path):
    events = (Path(record.path).parent / 'events.jsonl') if record else None
    return ui.progress(product_label(), '시험 진행 중',
                       ['끝나면 결과 화면이 자동으로 열립니다. 이 창을 닫아도 시험은 계속됩니다.',
                        '중단하려면 아래 버튼을 누르세요. 진행 중인 TC를 바로 멈추고 리포트·원상복원을 한 뒤 끝납니다.'],
                       events, process_id, stop_path=stop_path)


def _first_reason(row):
    for check in row.get('checks') or []:
        if check.get('status') != 'PASS':
            text = check.get('note') or check.get('actual') or check.get('title') or ''
            return str(text).strip().splitlines()[0][:200] if str(text).strip() else ''
    return ''


def result_data(record, workspace, *, auto_close_seconds=None):
    from .completion_notice import primary_report
    data = record.data
    verdicts = {k: v for k, v in (data.get('verdicts') or {}).items() if k in ui.VERDICT_LEVEL}
    status = data.get('status')
    if status == 'uac_cancelled':
        headline = {'text': '시험을 시작하지 않았습니다. UAC 권한 요청을 취소했습니다.', 'level': 'info'}
    elif status == 'stopped' and data.get('reports'):
        headline = {'text': '요청에 따라 시험을 중단했습니다. 진행 중이던 TC는 BLOCKED(사용자 안전 중단), 시작하지 않은 TC는 미수행으로 남습니다.', 'level': 'warn'}
    elif status == 'stopped':
        headline = {'text': '요청에 따라 시험을 중단했지만 레포트가 없습니다. 원상복원 여부를 확인하세요.', 'level': 'warn'}
    else:
        headline = ui.outcome_headline(verdicts, aborted=status != 'completed')
    rows = [{'status': row.get('verdict', ''), 'level': ui.VERDICT_LEVEL.get(row.get('verdict'), 'info'),
             'item': f"{row.get('tc_id', '')} {row.get('title', '')}".strip(), 'reason': _first_reason(row)}
            for row in record.result_rows() if row.get('verdict') != 'PASS']
    lines = [f"실행 번호 {data.get('run_id', '')} · {TARGET_LABEL.get(data.get('action'), '')} · "
             f"{STATUS_LABEL.get(status, status)}",
             f"판정: {_verdict_text(data.get('verdicts'))}",
             str(data.get('summary') or ''),
             f"다음 할 일: {data.get('next_action', '')}"]
    report = primary_report(data.get('reports'))
    buttons = []
    if report:
        buttons.append(ui.button('report', '레포트 열기', primary=True, open_path=report))
    buttons += [ui.button('folder', '결과 폴더 열기', open_path=Path(workspace) / 'Reports'),
                ui.button('review', '수동 검토'), ui.button('share', '공유 ZIP'), ui.button('home', '처음으로')]
    if auto_close_seconds is not None:
        buttons.append(ui.button('close', '닫기'))
    return ui.result(product_label(), '결과', headline, [line for line in lines if line.strip()], rows,
                     buttons, auto_close_seconds=auto_close_seconds)


def unattended_result_data(record, workspace):
    from .auto_close import AUTO_CLOSE_SECONDS, completed_checklist
    if completed_checklist(record.data):
        return result_data(record, workspace, auto_close_seconds=AUTO_CLOSE_SECONDS)
    return None


#: 공유 ZIP 범위 선택(REQ-QA-004)의 선택 항목. 공용 확인 화면의 토글로 보인다(`frame/FRAME.md` 4절 3-후속).
SHARE_TOGGLES = (('include_evidence', '증거 스크린샷 (시험 환자 정보 포함)'),
                 ('include_dicom', 'DICOM (시험 환자 정보 포함)'),
                 ('include_logs', 'Viewer 로그 구간'))


def share_target(workspace, record):
    """공유 ZIP 저장 위치: `Reports/Share/<실행 번호>.zip`. 이미 있으면 덮어쓰지 않고 번호를 붙인다."""
    folder = Path(workspace) / 'Reports' / 'Share'
    run_id = record.data['run_id']
    target, number = folder / f'{run_id}.zip', 2
    while target.exists():
        target, number = folder / f'{run_id}-{number}.zip', number + 1
    return target


def share_data(record, target):
    """공유 범위 선택 화면. 공용 확인 화면(2.2의 3단계 모양)으로 보인다."""
    facts = [f"실행 번호 {record.data['run_id']}",
             '보고서(HTML·JSON)·체크리스트 결과·검토 기록(review.json)을 ZIP 하나로 묶습니다. 설정·비밀번호는 넣지 않습니다.',
             '아래 추가 자료는 시험 환자 정보를 포함할 수 있습니다. 필요한 것만 켜세요.',
             f'저장 위치: {target}']
    toggles = [{'key': key, 'label': label, 'value': False, 'note': ''} for key, label in SHARE_TOGGLES]
    checks = [{'key': 'scope', 'label': '공유 범위와 시험 환자 정보 포함 여부를 확인했습니다'}]
    return ui.confirm(product_label(), '결과 공유 ZIP 만들기', facts, checks, 'ZIP 만들기', toggles=toggles)


def create_share(record, target, answer, create=None, verify=None):
    """확인 화면의 답으로 공유 ZIP을 만들고 무결성을 검증한다. 반환 `(경로, 문제 목록)`. 취소면 None."""
    if answer.get('action') != 'start' or 'scope' not in (answer.get('checked') or []):
        return None
    from .share import create_package, verify_package
    create, verify = create or create_package, verify or verify_package
    flags = answer.get('toggles') or {}
    target.parent.mkdir(parents=True, exist_ok=True)
    review = record.path.with_name('review.json')
    create(str(target), run_id=record.data['run_id'], reports=record.data['reports'],
           review=review if review.exists() else None,
           **{key: bool(flags.get(key, False)) for key, _ in SHARE_TOGGLES})
    return target, list(verify(str(target)) or [])


def settings_flow(layout, config, show):
    from . import gui
    from .runtime import save_config

    fields = gui.form_fields(config)
    sections = list(dict.fromkeys(item[0] for item in fields))
    section = sections[0]
    values = {}
    for _, key, _, kind in fields:
        initial = gui._get(config, key) or ''
        values[key] = '' if kind == 'storage_dir' and not isinstance(initial, str) else str(initial)
    headline = {'text': '설정 저장을 누르면 이 PC의 설정에 반영합니다.', 'level': 'info'}
    buttons = [ui.button('save', '설정 저장', primary=True),
               ui.button('detect', '자동 탐지 / 입력 확인'), ui.button('close', '취소')]

    while True:
        editors = [{'key': 'section', 'label': '설정 항목', 'kind': 'choice', 'value': section,
                    'choices': sections, 'change_action': 'section'}]
        visible = {key for group, key, _, _ in fields if group == section}
        for group, key, label, kind in fields:
            if key not in visible:
                continue
            editor_kind = kind if kind in {'password', 'file', 'dir', 'storage_dir'} else 'text'
            editors.append({'key': key, 'label': label, 'kind': editor_kind, 'value': values[key],
                            'browse_label': '찾기'})
        answer = show(ui.form(product_label(), 'PC별 설정', headline, editors, buttons))
        action = answer.get('action')
        if action not in {'section', 'save', 'detect'}:
            return None
        edits = answer.get('fields') or {}
        values.update({key: value for key, value in edits.items() if key in visible})
        if action == 'section':
            if edits.get('section') in sections:
                section = edits['section']
            continue
        try:
            draft = gui.merge_form_config(config, values)
            if action == 'detect':
                values.update(gui.detect_settings(draft))
                headline = {'text': '찾은 로컬 경로를 입력했습니다. 저장을 누르면 반영됩니다.', 'level': 'info'}
                continue
            errors = gui.validate_config(draft)
            if errors and show(ui.confirm(product_label(), '미완성 설정 저장', errors, [],
                                          '현재 설정 저장', '입력 계속')).get('action') != 'start':
                continue
            save_config(layout, draft)
            return draft
        except (OSError, ValueError) as error:
            headline = {'text': gui.secret_redactor(config)(str(error)), 'level': 'bad'}


def review_flow(record, show):
    from .qa_dialogs import review_report
    from .review_drafts import ReviewDrafts

    review = ReviewDrafts(record)
    headline = {'text': record.data['review_status'], 'level': 'info'}
    report = review_report(record)
    buttons = [ui.button('save', '검토 중 저장'), ui.button('complete', '검수 완료', primary=True),
               ui.button('report', '리포트에서 PASS/FAIL 반영(브라우저)', enabled=bool(report), open_path=report),
               ui.button('close', '닫기')]

    def field(key, label, value, kind='text', **options):
        return dict(key=key, label=label, value=value, kind=kind, **options)

    while True:
        fields = [field('reviewer', '검토자 이름', review.reviewer)]
        entry = review.current
        if review.targets:
            results = ('확인 완료', '결함 등록', '재시험 필요')
            fields += [
                field('tc', '검토 대상 TC', review.target, 'choice',
                      choices=list(review.targets), change_action='select'),
                field('result', '검토 결과', entry['result'], 'choice', choices=['', *results]),
                field('comment', '의견', entry['comment'], 'multiline'),
                field('issue', '결함 번호', entry['issue']),
            ]
        answer = show(ui.form(product_label(), f"수동 검토 · {record.data['run_id']}",
                              headline, fields, buttons))
        action = answer.get('action')
        if action not in {'select', 'save', 'complete'}:
            return
        values = answer['fields']
        review.edit(values.get('reviewer', ''), values.get('result', ''),
                    values.get('comment', ''), values.get('issue', ''))
        try:
            if action == 'select':
                review.select(values['tc'])
            else:
                review.save(complete=action == 'complete')
            headline = {'text': record.data['review_status'], 'level': 'info'}
        except (OSError, ValueError) as error:
            headline = {'text': str(error), 'level': 'bad'}


def _with_tk(callback):
    """기존 Tk 보조 창을 연다. 부모 창은 투명하게 두어 보조 창이 가려지지 않게 한다."""
    import tkinter as tk
    root = tk.Tk()
    root.geometry('1x1+0+0')
    root.attributes('-alpha', 0.0)
    try:
        value = callback(root)
        for child in list(root.winfo_children()):
            if isinstance(child, tk.Toplevel) and child.winfo_exists():
                root.wait_window(child)
        return value
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def launch(layout, workspace_chosen=False, show=ui.show):
    """공용 화면 흐름. 호출만으로 제품 시험이나 DB 복원을 시작하지 않는다."""
    from . import gui
    from .app import diagnostics
    from .runs import latest_run

    # 데이터 위치를 묻지 않는다. 설치판은 설치 폴더, 소스 실행은 C:\BellalunAuto를 쓴다(REQ-FRAME-003).
    first_run = not Path(layout.config_path).exists()
    try:
        config = gui.prepare_first_run(layout) if first_run else gui.load_gui_config(layout)
    except (OSError, ValueError) as error:
        text = gui.workspace_error_text(layout.workspace, error) if first_run else gui.config_error_text(layout, error)
        show(ui.result(product_label(), '시작할 수 없습니다', {'text': text, 'level': 'bad'}, [], [],
                       [ui.button('close', '닫기', primary=True)]))
        return 1
    controller = gui.RunController(layout, config)
    screen = 'inspect' if first_run else 'home'
    notice = None

    def notify(title, text, level='bad'):
        show(ui.result(product_label(), title, {'text': text, 'level': level}, [], [],
                       [ui.button('back', '확인', primary=True)]))

    def secondary(action, record=None):
        if action == 'settings':
            try:
                updated = settings_flow(layout, controller.config, show)
            except RuntimeError:
                updated = _with_tk(lambda root: gui._settings_dialog(root, layout, controller.config))
            if updated is not None:
                controller.config = updated
        elif action in ('review', 'share'):
            record = record or controller.record or latest_run(layout.workspace)
            if record is None:
                notify('실행 기록 없음', '저장된 실행 기록이 없습니다. 먼저 체크리스트를 실행하세요.', 'info')
                return
            if action == 'share':
                # 공유 범위 선택은 공용 확인 화면으로 옮겼다(`frame/FRAME.md` 4절 3-후속, 2026-11-27).
                target = share_target(layout.workspace, record)
                try:
                    made = create_share(record, target, show(share_data(record, target)))
                except (OSError, ValueError) as error:
                    notify('공유 ZIP 실패', str(error))
                    return
                if made is not None:
                    path, problems = made
                    if problems:
                        notify('공유 ZIP 검증 실패', ' / '.join(problems))
                    else:
                        show(ui.result(product_label(), '공유 ZIP', {'text': '생성과 무결성 검증을 완료했습니다.',
                                                                      'level': 'ok'}, [f'저장 위치: {path}'], [],
                                       [ui.button('folder', '폴더 열기', open_path=path.parent),
                                        ui.button('back', '확인', primary=True)]))
                return
            try:
                review_flow(record, show)
            except RuntimeError:
                from .qa_dialogs import review_run
                _with_tk(lambda root: review_run(root, record))
            except (OSError, ValueError) as error:
                notify('검토 읽기 실패', str(error))
        elif action == 'results':
            folder = Path(layout.workspace) / 'Reports'
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))

    while True:
        if screen == 'home':
            record = latest_run(layout.workspace)
            answer = show(home_data(record, first_run=False))
            if record is not None and record.data.get('result_seen') is False:
                try:
                    record.mark_result_seen()
                except (OSError, ValueError):
                    pass
            action = answer.get('action', 'close')
            if action == 'close':
                return 0
            if action == 'inspect':
                screen = 'inspect'
            else:
                secondary(action)
            continue
        if screen == 'inspect':
            from core.viewer_data_path import discover

            proof = discover(controller.config.get('data_dir'))
            path_ok = proof['status'] == 'confirmed'
            config = ({**controller.config, 'data_dir': proof['root']}
                      if path_ok else controller.config)
            path_row = {'name': 'Viewer 데이터 경로', 'ok': path_ok,
                        'detail': ' · '.join(path_facts({'viewer_data_path': proof})) if path_ok else proof['reason'],
                        'fix': 'Viewer를 열고 다시 점검하세요. 경로 후보에 접근할 수 있는지도 확인하세요.'}
            items = [*diagnostics(layout), path_row]
            data = inspect_data(items, gui.validate_config(config), path_blocked=not path_ok)
            if first_run:
                data['heading'] = '준비 점검 — 이 PC의 설정을 자동으로 찾아 저장했습니다'
                first_run = False
            answer = show(data)
            action = answer.get('action', 'close')
            if action == 'close':
                return 0
            if action == 'home':
                screen = 'home'
            elif action in TARGET_LABEL:
                screen = 'confirm'
                notice, selected = action, None
            elif action in SELECT_TARGETS:
                from core.selection import resolve
                notice = SELECT_TARGETS[action]
                picked = show(selection_data(notice, layout.resource_dir))
                if picked.get('action') == 'start':
                    choices = [key for key, enabled in (picked.get('toggles') or {}).items() if enabled]
                    try:
                        selected = resolve(choices, action=notice)
                    except ValueError as error:
                        notify('TC 선택을 확인하세요', str(error))
                    else:
                        screen = 'confirm'
            elif action != 'reinspect':
                secondary(action)
            continue
        if screen == 'confirm':
            from .runplan import build_plan
            try:
                if proof['status'] != 'confirmed':
                    screen = 'inspect'
                    continue
                plan = build_plan(layout, config, notice, selected=selected, viewer_data_path=proof)
            except (OSError, ValueError, RuntimeError) as error:
                notify('실행 계획을 만들지 못했습니다', gui.secret_redactor(controller.config)(str(error)))
                screen = 'inspect'
                continue
            answer = show(confirm_data(plan))
            if answer.get('action') != 'start':
                screen = 'inspect'
                continue
            try:
                apply_consent(plan, answer)
                if (answer.get('toggles') or {}).get('save_viewer_path'):
                    from core.viewer_data_path import revalidate
                    from .runtime import save_config
                    checked_proof = revalidate(proof, configured_root=controller.config.get('data_dir'))
                    if checked_proof['status'] != 'confirmed':
                        raise ValueError(checked_proof['reason'])
                    save_config(layout, config)
                    controller.config = config
                controller.start(notice, consent=True, plan=plan)
            except (OSError, ValueError, RuntimeError) as error:
                notify('시험을 시작하지 못했습니다', gui.secret_redactor(controller.config)(str(error)))
                screen = 'inspect'
                continue
            if controller.record:
                ui.append_event(Path(controller.record.path).parent / 'events.jsonl', '',
                                f'{TARGET_LABEL[notice]} 시작')
            screen = 'progress'
            continue
        if screen == 'progress':
            # 진행 창을 닫아도 시험은 계속된다. 끝날 때까지 다시 연다.
            while controller.running:
                show(progress_data(controller.record, controller.process.pid, controller.stop_path))
            if controller.reader is not None:
                controller.reader.join(timeout=30)
            record = controller.record
            if record is None:
                screen = 'home'
                continue
            try:
                if controller.stop_path is not None and Path(controller.stop_path).exists():
                    record.request_stop()
                record.finish(controller.process.returncode)
                record.annotate(launch_mode={'mode': 'human', 'signal': None})
            except (OSError, ValueError) as error:
                notify('실행 기록 저장 실패', f'{type(error).__name__} · 작업 폴더 권한과 보고서를 확인하세요.')
            screen = 'result'
            continue
        if screen == 'result':
            record = controller.record or latest_run(layout.workspace)
            if record is None:
                screen = 'home'
                continue
            answer = show(result_data(record, layout.workspace))
            try:
                record.mark_result_seen()
            except (OSError, ValueError):
                pass
            action = answer.get('action', 'close')
            if action == 'close':
                return 0
            if action == 'home':
                screen = 'home'
            else:
                secondary(action, record)
