"""수동 검토 입력과 기존 검수 저장 계약 (REQ-QA-003)."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from bellalunauto.review_drafts import ReviewDrafts
from bellalunauto.frame_launch import review_flow


def record_at(folder):
    return SimpleNamespace(path=folder / 'run.json',
                           review_targets=lambda: ['WF_01', 'WF_02'],
                           save_review=Mock())


def test_target_changes_keep_unfinished_fields_and_validation_failure(tmp_path):
    record = record_at(tmp_path)
    review = ReviewDrafts(record)
    review.edit('검토자', '', '  근거 초안  ', ' #42 ')
    review.select('WF_02')
    review.edit('검토자', '재시험 필요', '두 번째', '')
    record.save_review.side_effect = ValueError('검토 결과가 필요합니다.')
    with pytest.raises(ValueError, match='검토 결과'):
        review.save(complete=True)
    record.save_review.assert_called_once_with('검토자', {
        'WF_02': {'result': '재시험 필요', 'comment': '두 번째', 'issue': ''},
    }, complete=True)
    review.select('WF_01')
    assert review.current == {'result': '', 'comment': '  근거 초안  ', 'issue': ' #42 '}


def test_open_restores_saved_values_and_never_overwrites_invalid_record(tmp_path):
    record = record_at(tmp_path)
    path = tmp_path / 'review.json'
    saved = {'reviewer': '기존 검토자',
             'entries': {'WF_02': {'result': '결함 등록', 'comment': '기존 의견', 'issue': '51'}}}
    path.write_text(json.dumps(saved, ensure_ascii=False), encoding='utf-8')
    review = ReviewDrafts(record)
    review.select('WF_02')
    assert review.reviewer == saved['reviewer']
    assert review.current == saved['entries']['WF_02']
    review.save()
    record.save_review.assert_called_once_with(saved['reviewer'], saved['entries'], complete=False)

    path.write_text('[]', encoding='utf-8')
    with pytest.raises(ValueError, match='기존 review.json'):
        ReviewDrafts(record)
    assert path.read_text(encoding='utf-8') == '[]'


def test_review_screen_preserves_drafts_after_choose_and_save_error(tmp_path):
    record = record_at(tmp_path)
    record.data = {'run_id': '20261128-abc', 'review_status': '검토 전', 'reports': []}
    record.save_review.side_effect = ValueError('검토 결과가 필요합니다.')
    answers = iter([
        {'action': 'select', 'fields': {'tc': 'WF_02', 'reviewer': '검토자', 'comment': '근거 초안'}},
        {'action': 'complete', 'fields': {'tc': 'WF_02', 'reviewer': '검토자',
                                         'result': '결함 등록', 'comment': '다른 의견', 'issue': '51'}},
        {'action': 'select', 'fields': {'tc': 'WF_01', 'reviewer': '검토자',
                                       'result': '결함 등록', 'comment': '다른 의견', 'issue': '51'}},
        {'action': 'close'},
    ])
    screens = []

    def show(data):
        screens.append(data)
        return next(answers)

    review_flow(record, show)
    assert screens[2]['headline'] == {'level': 'bad', 'text': '검토 결과가 필요합니다.'}
    fields = {field['key']: field['value'] for field in screens[3]['fields']}
    assert fields['tc'] == 'WF_01'
    assert fields['comment'] == '근거 초안'
    assert fields['reviewer'] == '검토자'
