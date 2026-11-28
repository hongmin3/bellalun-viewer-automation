"""검토 창에서 아직 저장하지 않은 입력을 TC마다 보관한다."""
import json


class ReviewDrafts:
    def __init__(self, record):
        self.record = record
        self.targets = tuple(record.review_targets())
        self.target = self.targets[0] if self.targets else ''
        self.reviewer = ''
        self.entries = {}
        try:
            saved = json.loads(record.path.with_name('review.json').read_text(encoding='utf-8'))
        except FileNotFoundError:
            return
        except (OSError, ValueError) as error:
            raise ValueError('기존 review.json을 보존합니다. 파일을 먼저 확인하세요.') from error
        if not isinstance(saved, dict):
            raise ValueError('기존 review.json을 보존합니다. 파일을 먼저 확인하세요.')
        reviewer = saved.get('reviewer', '')
        entries = saved.get('entries', {})
        if not isinstance(reviewer, str) or not isinstance(entries, dict) or any(
                not isinstance(entry, dict)
                or any(not isinstance(entry.get(key, ''), str) for key in ('result', 'comment', 'issue'))
                for entry in entries.values()):
            raise ValueError('기존 review.json을 보존합니다. 파일을 먼저 확인하세요.')
        self.reviewer = reviewer
        self.entries = entries

    @property
    def current(self):
        entry = self.entries.get(self.target, {})
        return {key: entry.get(key, '') for key in ('result', 'comment', 'issue')}

    def select(self, target):
        if target not in self.targets and (target or self.targets):
            raise ValueError('검토 대상 TC를 선택하세요.')
        self.target = target

    def edit(self, reviewer, result, comment, issue):
        self.reviewer = reviewer
        if self.target:
            self.entries[self.target] = dict(result=result, comment=comment, issue=issue)

    def save(self, *, complete=False):
        entries = {
            key: dict(result=entry['result'], comment=entry.get('comment', '').strip(),
                      issue=entry.get('issue', '').strip())
            for key, entry in self.entries.items() if entry.get('result')
        }
        self.record.save_review(self.reviewer, entries, complete=complete)
