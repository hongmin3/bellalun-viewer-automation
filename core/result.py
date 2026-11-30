# -*- coding: utf-8 -*-
"""판정 결과 모델과 리포트 산출물.

각 TC는 여러 개의 Check(=Expected Result 한 줄)를 갖는다.
판정은 PASS / FAIL / MANUAL / SKIP / BLOCKED 다섯 가지를 쓴다.

  PASS   : 자동 판정으로 기대 결과 충족
  FAIL   : 자동 판정으로 기대 결과 불충족
  MANUAL : 수행했지만 자동으로 확정할 근거가 부족해 사람이 확인해야 함
  SKIP   : 수행 대상이 아님이 미리 정해짐(사람 전용 TC, 설정으로 끈 범위)
  BLOCKED: 제품 밖의 이유(시험 환경·선행 단계·시간 상한·앞 Step 실패)로 수행하지 못함

판정 기준 전문과 TC 판정 순서(FAIL > BLOCKED > MANUAL > PASS > SKIP)는
SPEC REQ-VERDICT-004와 `core/report_layout.VERDICT_CRITERIA`에 있다.
"""

import html
import json
import os
import re
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime

PASS, FAIL, MANUAL, SKIP, BLOCKED = (
    "PASS", "FAIL", "MANUAL", "SKIP", "BLOCKED")
STATUSES = (PASS, FAIL, MANUAL, SKIP, BLOCKED)

_abort_observer = ContextVar('tc_abort_observer', default=None)


@contextmanager
def observe_aborts(observer):
    """현재 실행 범위의 중단을 알리고, 중첩 실행 종료 시 이전 관찰자를 복원한다."""
    token = _abort_observer.set(observer)
    try:
        yield
    finally:
        _abort_observer.reset(token)


def _report_value(value):
    """구조화된 값을 접어 표시하고 모든 값의 HTML 문자를 이스케이프한다."""
    from .report_layout import render_value
    return render_value(value)


def _note_field(note, label):
    """Markdown 비고에서 ``**label**: 값`` 한 필드를 읽는다."""
    import re

    text = str(note or "")
    match = re.search(
        r"(?:\*\*)?%s(?:\*\*)?\s*[:：]\s*(.*?)(?=(?:\s*\*\*[^*]+\*\*\s*[:：])|$)"
        % re.escape(label), text, flags=re.DOTALL)
    return " ".join(match.group(1).split()) if match else ""


def _numbered_items(text):
    """체크리스트의 ``1. ...`` 문단을 단계 번호별로 나눈다."""
    import re

    items = {}
    current = None
    for raw in str(text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        match = re.match(r"^(\d+)\s*[.)]\s*(.*)$", line)
        if match:
            current = int(match.group(1))
            items[current] = match.group(2).strip()
        elif current is not None:
            items[current] = (items[current] + " " + line).strip()
        else:
            items[0] = (items.get(0, "") + " " + line).strip()
    return items


def _step_context(meta, tc_id, step):
    """한 판정에 대응하는 기준 체크리스트의 수행 절차와 기대 결과."""
    try:
        number = int(step)
    except (TypeError, ValueError):
        number = 0
    spec = ((meta or {}).get("checklist") or {}).get(tc_id) or {}
    procedures = _numbered_items(spec.get("steps"))
    expected = _numbered_items(spec.get("expected"))
    return {
        "step_description": procedures.get(number, procedures.get(0, "")),
        "source_expected_result": expected.get(number, expected.get(0, "")),
    }


def _results_payload(results, meta):
    """JSON 판정 바로 옆에도 사람이 읽을 기준 Step을 붙인다."""
    from . import attention_evidence

    payload = []
    for result in results:
        item = result.as_dict()
        if basis := (meta.get("tc_basis") or {}).get(result.tc_id):
            item["tc_basis"] = basis
        for check, original in zip(item["checks"], result.checks):
            if original.status in (FAIL, MANUAL, BLOCKED):
                guidance = attention_evidence.guidance(result, original, meta)
                check["attention"] = guidance
                step = guidance["checklist_step"]
            else:
                step = original.step
            if step is not None:
                check.update(_step_context(meta, result.tc_id, step))
            else:
                check.update(step_description="", source_expected_result="")
        payload.append(item)
    return payload


def step_label(step):
    """리포트에 표시할 Step 표기.

    `step = 0` 은 **기준 체크리스트의 Step 이 아닌 보조 판정**이라는 뜻이다
    (시험 파라미터 준비, 시험 전 값 기록, TC 중단 기록, 정리·원복 등).
    숫자 `0` 을 그대로 찍으면 "Step 번호가 잘못 나온 것" 처럼 보여서
    사용자가 실제로 그렇게 읽었다(2026-08-24). 그래서 문구로 바꾼다.
    """
    try:
        number = int(step)
    except (TypeError, ValueError):
        return str(step)
    return "보조" if number == 0 else str(number)


class Check:
    def __init__(self, step, title, status, expected="", actual="", note="",
                 blocks_verdict=None, reading_evidence=None, attention_evidence=None):
        self.step = step
        self.title = title
        self.status = status
        self.expected = expected
        self.actual = actual
        self.note = note
        #: SKIP 이 TC 판정을 막는지(REQ-WU-003). None 은 기존 규칙(막지 않음)이다.
        #: True 인 SKIP 이 남으면 TC 판정이 PASS 가 되지 않고 MANUAL 이 된다.
        self.blocks_verdict = blocks_verdict
        #: `TCResult.abort()` 가 남긴 중단 기록인가.
        self.interrupted = False
        #: 중단 기록일 때 자동화가 수행 중이던 기준 체크리스트 Step(`run.pad_aborted_steps`).
        #: 판정 Step(`step`)은 바꾸지 않는다. WU 변환과 게이트가 그 번호를 쓴다.
        self.interrupted_step = None
        #: 판정을 기록한 시각(REQ-SPEEDUP-008). 리포트 JSON에만 남기고 화면·문서
        #: 리포트에는 표시하지 않는다(2026-09-08 사용자 요청: Step 소요 표시 제거).
        self.recorded_at = datetime.now().isoformat(timespec="milliseconds")
        #: OCR 판독 대조표(REQ-REPORT-002): 칸별 기대 텍스트·캡처·판독. 판정에는 쓰지 않는다.
        from . import reading_evidence as _reading
        self.reading_evidence = reading_evidence if _reading.valid(reading_evidence) else None
        self.attention_evidence = attention_evidence if isinstance(attention_evidence, dict) else None
        self.observation_evidence = None

    def as_dict(self):
        data = {
            "step": self.step, "title": self.title, "status": self.status,
            "expected": str(self.expected), "actual": str(self.actual), "note": self.note,
            "unblock_condition": self.unblock_condition,
            "not_verified": self.not_verified,
        }
        for key, value in (("expected_data", self.expected), ("actual_data", self.actual)):
            if isinstance(value, (dict, list)):
                data[key] = value
        if self.blocks_verdict is not None:
            data["blocks_verdict"] = bool(self.blocks_verdict)
        if self.interrupted_step is not None:
            data["interrupted_step"] = self.interrupted_step
        if self.interrupted:
            data["interrupted"] = True
        if self.reading_evidence:
            data["reading_evidence"] = self.reading_evidence
        if self.attention_evidence:
            data["attention_evidence"] = self.attention_evidence
        if self.observation_evidence:
            data["observation_evidence"] = self.observation_evidence
        data["recorded_at"] = self.recorded_at
        return data

    @property
    def unblock_condition(self):
        return _note_field(self.note, "해제 조건")

    @property
    def not_verified(self):
        return _note_field(self.note, "이 실행으로 말할 수 없는 것")


class StepFailed(RuntimeError):
    """어떤 Step 이 FAIL 한 시점에서 **그 TC 를 중단**시키는 신호.

    2026-08-24 사용자 지시: "어떤 스텝에서 fail 이 났다면 이후 step 을 수행하지
    말고 넘어가. 어차피 그 TC 는 자동화 완료 후 내가 직접 봐야 하는 거니까 전체
    자동화 수행할 때 시간이 길어지는 걸 방지할 수 있을 것 같아."

    구현 방식: `TCResult.add()` 가 FAIL 을 기록한 직후 이 예외를 던진다. 각 TC 는
    이미 본문을 `try/except` 로 감싸고 있으므로(`abort()` 를 부른다) **TC 코드를
    하나도 고치지 않고** 중단이 걸린다. 그리고 `run.py::pad_aborted_steps` 가
    남은 Step 을 미수행(FAIL)으로 채운다.

    맞바꾼 것: 첫 FAIL 뒤의 판정 정보는 더 이상 수집되지 않는다. 예를 들어
    `TC_XIPL_compatibility_03` 은 Step 9(제품 결함)에서 멈추므로 Step 10 의
    'GPU 없음 SKIP' 기록이 사라지고 미수행으로 남는다. 시간을 아끼는 대신
    **그 TC 는 사람이 직접 본다**는 전제다.
    """


class TCResult:
    #: FAIL 이 나면 그 TC 를 즉시 중단할지. `config.json > regression.stop_tc_on_fail`
    #: 로 끌 수 있다(`run.py` 가 세운다). 끄면 예전처럼 남은 Step 도 계속 수행한다.
    stop_on_fail = True

    def __init__(self, tc_id, title):
        self.tc_id = tc_id
        self.title = title
        self.checks = []
        self.started = datetime.now()
        self.completed = None
        self.timings = []
        self._step_cursor_wall = self.started
        self._step_cursor = time.perf_counter()
        self.evidence = []
        self.cause_evidence = []
        self.reused_from_checkpoint = False
        #: 이 TC 안에서 이미 FAIL 로 중단시켰는가(중복 예외 방지).
        self._stopped = False
        #: TC 가 **중간에 중단**됐는가. `abort()` 가 True 로 세운다.
        #: 이 값이 True 인 TC 는 `run.py` 가 리포트를 쓰기 전에 **남은 Step 을
        #: FAIL(미수행)로 채운다.** 단순히 "FAIL 이 있다"로 판단하면 안 된다 —
        #: 정상 수행하면서도 Step 을 통합해 기록하는 TC 가 있어(예: XIPL_03 은
        #: Step 3·5 를 별도 판정으로 내지 않는다) 멀쩡한 리포트에 없는 FAIL 이
        #: 생긴다.
        self.aborted = False
        # 실행 가드가 예외의 실제 종류로 후속 입력 가능 여부를 판단한다.
        # 공개 리포트에는 넣지 않으며, 정리 중 두 번째 abort가 첫 예외를 지우지 않는다.
        self._abort_exceptions = []

    # --- 등록 헬퍼 -----------------------------------------------------
    def add(self, step, title, status, expected="", actual="", note="",
            stop=True, blocks_verdict=None, reading_evidence=None, capture_attention=True):
        """판정 하나를 기록한다.

        `stop=False` 는 **중단 신호를 내지 않는다.** `abort()` 와 `run.py` 의
        미수행 Step 채우기가 쓴다 — 그 둘은 이미 중단된 뒤에 부르는 것이라
        다시 예외를 던지면 안 된다.
        """
        # Step 단위 소요시간은 더 이상 재지 않는다(2026-09-08 사용자 요청 —
        # 어차피 단언(assert) 자체는 순식간이라 항상 0초에 가깝게 찍혀
        # 리포트에 의미 있는 정보를 주지 못했다). TC 전체 소요시간
        # (`duration_seconds`)만 report에 남긴다. `_step_cursor`류는
        # `finalize()`의 종료 시각 보정에 여전히 쓰이므로 갱신은 유지한다.
        now_wall = datetime.now()
        now = time.perf_counter()
        self._step_cursor_wall, self._step_cursor = now_wall, now
        self.checks.append(Check(step, title, status, expected, actual, note,
                                 blocks_verdict=blocks_verdict,
                                 reading_evidence=reading_evidence))
        check = self.checks[-1]
        if capture_attention and status in (FAIL, MANUAL):
            from .attention_evidence import capture
            check.attention_evidence = capture(check)
        if (status == FAIL and stop and self.stop_on_fail
                and not self._stopped):
            self._stopped = True
            raise StepFailed(f"Step {step} FAIL — 이후 Step 을 수행하지 않고 "
                             f"이 TC 를 중단합니다: {title}")
        return check

    def record_timing(self, name, started_wall, started_perf, outcome, detail="",
                      kind="wait"):
        """Append timing metadata without changing any PASS/FAIL assertion."""
        ended = datetime.now()
        self.timings.append({
            "kind": kind, "name": name,
            "started": started_wall.isoformat(timespec="milliseconds"),
            "ended": ended.isoformat(timespec="milliseconds"),
            "duration_seconds": round(time.perf_counter() - started_perf, 3),
            "outcome": outcome, "detail": str(detail),
        })

    def finalize(self, completed=None):
        """종료 시각을 확정한다.

        호출자(`run.py::finish`)는 보통 **다음 TC의 시작 시각**을 넘긴다. 그런데
        TCResult가 실행 순서와 다른 순서로 만들어지는 경로가 있다(예: XIPL
        `_prepare` 실패 시 01/02/03과 06의 결과 객체를 먼저 만들고 04/05를
        나중에 실행). 그때 "다음 것"의 시작이 자기 시작보다 이르면 소요시간이
        음수로 찍힌다(2026-08-18 회귀 리포트에 -301.6s). 판정에는 영향이
        없지만 리포트를 못 믿게 만든다.

        그래서 넘어온 값이 자기 시작 이전이면 신뢰하지 않고, 마지막으로 기록된
        체크 시각(`_step_cursor_wall`)을 종료로 쓴다. 체크가 없으면 시작 시각을
        그대로 써서 0초로 만든다(음수보다 정직하다).
        """
        if self.completed is not None:
            return self
        if completed is None:
            self.completed = datetime.now()
        elif completed >= self.started:
            self.completed = completed
        else:
            self.completed = max(self.started, self._step_cursor_wall)
        return self

    @property
    def duration_seconds(self):
        end = self.completed or datetime.now()
        return round((end - self.started).total_seconds(), 3)

    def assert_equal(self, step, title, expected, actual, note=""):
        ok = str(expected).strip().lower() == str(actual).strip().lower()
        return self.add(step, title, PASS if ok else FAIL, expected, actual, note)

    def assert_true(self, step, title, cond, expected="True", actual=None, note="",
                    reading_evidence=None):
        return self.add(step, title, PASS if cond else FAIL,
                        expected, actual if actual is not None else cond, note,
                        reading_evidence=reading_evidence)

    def abort(self, step, title, exc, note=""):
        """TC 가 **중간에 중단**됐음을 기록한다(예외 처리 자리).

        `add(..., FAIL, actual=str(exc))` 와 같은 FAIL 을 남기면서 `aborted` 를
        세운다. 그러면 `run.py` 가 리포트를 쓰기 전에 **체크리스트의 남은 Step 을
        FAIL(미수행)로 채운다** — "이 TC 의 어느 단계까지 갔는가"가 리포트에
        드러나야 하기 때문이다(2026-08-24 사용자 요청).

        예외 타입을 함께 남긴다. `str(exc)` 만으로는 `KeyError: 'x'` 처럼
        메시지가 비거나 모호한 경우 원인을 못 짚는다.
        """
        self.aborted = True
        if isinstance(exc, BaseException):
            self._abort_exceptions.append(exc)
        detail = exc if isinstance(exc, str) else f"{type(exc).__name__}: {exc}"
        check = self.add(step, title, FAIL, actual=detail, stop=False,
                        note=note or
                        "이 단계에서 예외가 발생해 TC 가 중단됐다. 후속 TC 수행은 "
                        "실행 가드의 안전성 판단을 따른다. 남은 Step 은 '미수행(FAIL)'로 "
                        "채워진다 — 제품 결함 판정이 아니라 수행하지 못한 것이다.")
        check.interrupted = True
        evidence = getattr(exc, "evidence", None)
        if isinstance(evidence, dict):
            check.observation_evidence = evidence
        observer = _abort_observer.get()
        if observer is not None:
            observer(self, exc)
        return check

    def cleanup(self, step, title, status, expected="", actual="", note=""):
        """**정리(원복) 결과**를 기록한다. 절대 중단 신호를 내지 않는다.

        `finally` 안에서 `add(..., FAIL)` 을 부르면 `stop_on_fail` 때문에
        **정리 블록 자체가 StepFailed 를 던져 TC 밖으로 샌다.** 단독 실행은
        통째로 죽고, 회귀에서는 `guarded()` 가 받아 "TC 가 죽었다" 로 기록해
        실제로 일어난 일("본 시험은 통과했고 정리만 실패했다")을 가린다.

        2026-08-25 WF_14 에서 실측했다 — Step 1~7 을 다 통과한 실행이 정리
        단계의 `ensure_patient_screen` 예외 때문에 리포트조차 남기지 못했다.
        같은 형태가 7개 TC 파일 17곳에 있었다.

        정리가 실패한 사실은 **FAIL 로 남긴다**(조용히 넘기지 않는다). 다만 그
        FAIL 이 흐름을 끊지는 않는다 — 이미 끝난 TC 를 중단할 것이 없다.
        """
        return self.add(step, title, status, expected, actual, note,
                        stop=False)

    def manual(self, step, title, note, expected="", actual=""):
        return self.add(step, title, MANUAL, expected, actual, note)

    def skip(self, step, title, note, expected="", actual="", blocks_verdict=None):
        """수행하지 않은 확인 항목.

        **SKIP 은 TC 판정을 MANUAL 로 끌어내리지 않는다**(`verdict` 참고).
        "확인해야 하는데 사람이 해야 한다"(MANUAL)와 "이 환경에서는 확인 대상이
        아니다"(SKIP)는 다르기 때문이다. 그래서 SKIP 을 쓸 때는 `note` 에
        **왜 대상이 아닌지**를 반드시 남긴다.

        `blocks_verdict=True` 는 "이 SKIP 때문에 확인하지 못한 범위가 판정에 필요하다"는
        뜻이다. 그런 SKIP 이 남으면 TC 는 PASS 가 아니라 MANUAL 이 된다(REQ-WU-003).
        """
        return self.add(step, title, SKIP, expected, actual, note,
                        blocks_verdict=blocks_verdict)

    def blocked(self, step, title, note, expected="", actual=""):
        """필수 선행 환경이 없어 확인 자체를 시작할 수 없는 항목."""
        return self.add(step, title, BLOCKED, expected, actual, note)

    def attach(self, path):
        self.evidence.append(path)

    # --- 집계 ----------------------------------------------------------
    @property
    def counts(self):
        c = {status: 0 for status in STATUSES}
        for chk in self.checks:
            c[chk.status] = c.get(chk.status, 0) + 1
        return c

    @property
    def verdict(self):
        """TC 단위 판정.

        정책 (2026-08-21 사용자 확정)
          FAIL 이 하나라도 있으면 FAIL.
          BLOCKED 가 남으면 BLOCKED — 제품 밖의 이유로 수행하지 못했다는 뜻이다.
          MANUAL 이 남아 있으면 MANUAL — 사람이 아직 확인할 것이 있다는 뜻이다.
          (REQ-VERDICT-004: FAIL > BLOCKED > MANUAL > PASS > SKIP)
          **SKIP 은 판정을 끌어내리지 않는다.** SKIP 은 "이 환경에서 확인 대상이
          아니다"(예: 검증 환경서가 DICOM 전용 어댑터를 지정하지 않는 PC)이고,
          MANUAL 은 "확인해야 하는데 자동으로 못 한다"이다. 둘을 같이 취급하면
          대상이 아닌 항목 때문에 TC 가 영구히 MANUAL 로 남는다.
        """
        c = self.counts
        if c[FAIL]:
            return FAIL
        if c[BLOCKED]:
            return BLOCKED
        if c[MANUAL]:
            return MANUAL
        if any(chk.status == SKIP and chk.blocks_verdict for chk in self.checks):
            # 판정에 필요한 범위를 건너뛰었다 — PASS 로 올리지 않는다(REQ-WU-003).
            return MANUAL
        if c[PASS]:
            return PASS
        return SKIP

    def as_dict(self):
        data = {
            "tc_id": self.tc_id, "title": self.title, "verdict": self.verdict,
            "started": self.started.isoformat(timespec="seconds"),
            "completed": (self.completed or datetime.now()).isoformat(timespec="seconds"),
            "duration_seconds": self.duration_seconds,
            "counts": self.counts, "evidence": self.evidence,
            "timings": self.timings,
            "reused_from_checkpoint": self.reused_from_checkpoint,
            "checks": [c.as_dict() for c in self.checks],
        }
        if getattr(self, 'cause_evidence', None):
            data['cause_evidence'] = self.cause_evidence
        return data


# ---------------------------------------------------------------------
# HTML 공통 스타일은 core.report_layout에서 관리한다.


#: 자동화 커버리지 총괄 섹션의 분류 표시 순서 (2026-08-21 사용자 요청).
#  "무엇을 자동화했고, 못 한 것은 왜 못 했는가"를 리포트 앞에서 한 번에 보여 준다.
#  분류 문구와 사유는 `automation_scope.json` 의 각 TC `coverage` 항목에서 온다 —
#  리포트가 사유를 스스로 만들지 않는다(근거 없는 설명을 만들지 않기 위해서다).
COVERAGE_ORDER = (
    "자동 판정(구현 완료)",
    "추후 자동화(이번 구현 제외)",
    "사람 전용(SKIP)",
    "부분 자동 — 남은 항목 있음",
    "미구현 — 구현 가능(다음 작업 후보)",
    "실물 장비·촬영 환경 필요",
    "OS 신규 설치 환경 필요",
    "파괴적 작업(설치·재부팅·종료)",
    "판정 기준·문서 정보 미확정",
    "사용자 지정 수동",
)

def _coverage_groups(coverage):
    """커버리지 항목을 분류별로 묶어 표시 순서대로 돌려준다."""
    buckets = {}
    for item in coverage:
        buckets.setdefault(str(item.get("category") or "(분류 미기재)"),
                           []).append(item)
    ordered = [(name, buckets.pop(name)) for name in COVERAGE_ORDER
               if name in buckets]
    ordered.extend(sorted(buckets.items()))
    return ordered


def _pct(part, whole):
    return 0 if not whole else round(part * 100.0 / whole, 1)


def _file_url(path):
    """로컬 파일을 브라우저에서 열 수 있는 링크로 만든다."""
    from urllib.parse import quote
    p = str(path or "").replace("\\", "/")
    if not p:
        return ""
    return "file:///" + quote(p, safe="/:")


def _one_line(value, limit=200):
    """리포트 상단 요약에 넣기 위해 한 줄로 줄인다.

    `actual`이 dict면 진단에 핵심인 오류 문구를 앞세운다. 그냥 dict를 문자열로
    바꾸면 기동 로그 같은 부수 정보가 글자 수를 다 먹어 정작 원인이 잘린다.
    """
    if isinstance(value, dict):
        for key in ("error", "detail", "message"):
            if value.get(key):
                value = value[key]
                break
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


#: `run.py::pad_aborted_steps` 가 채우는 미수행 Step 의 제목·실제값.
PAD_TITLE = re.compile(r"^Step \d+ 미수행$")
PAD_ACTUAL = "수행하지 않음(앞선 단계에서 TC 가 중단됨)"


def is_padded(check):
    """앞 Step 실패로 채운 미수행 Step인지. 1.0.0.007까지는 FAIL, 이후는 BLOCKED로 기록됐다(REQ-VERDICT-004)."""
    get = check.get if isinstance(check, dict) else (lambda key: getattr(check, key, None))
    return (get("status") in (FAIL, BLOCKED) and bool(PAD_TITLE.match(str(get("title") or "")))
            and str(get("actual") or "") == PAD_ACTUAL)
#: `TCResult.add(stop=True)` 가 던진 StepFailed 를 `abort()` 가 기록한 실제값 머리.
STEPFAILED_PREFIX = "StepFailed:"


def classify_fail(tc_id, check, has_known_defect, known_defects):
    """기본기능 FAIL 한 건을 분류한다: known | cascade | real.

    * known — (tc_id, title) 이 알려진 결함 목록에 있다.
    * cascade — 같은 TC 에 실제로 FAIL 난 알려진 결함이 있을 때만 인정하는 연쇄 기록.
      (a) `abort()` 가 남긴 StepFailed 기록: StepFailed 는 FAIL check 가 stop 으로
          추가될 때만 던져지므로, 그 원인은 같은 TC 의 FAIL check 다.
      (b) `pad_aborted_steps()` 의 "Step N 미수행": 제품 결함 판정이 아니라 중단 뒤
          수행하지 못한 Step 이다. 이 Step 들은 **검증되지 않았다** — 게이트는 이를
          허용하되 checks 에 미검증 Step 으로 따로 보고한다.
      StepFailed 가 아닌 예외 중단(KeyError 등)은 자동화 결함일 수 있어 real 이다.
      같은 TC 에 real FAIL 이 하나라도 있으면 연쇄 기록도 real 로 본다(evaluate 쪽).
    * real — 그 밖의 모든 FAIL.
    """
    title, actual = check.get("title"), str(check.get("actual") or "")
    if (tc_id, title) in known_defects:
        return "known"
    if has_known_defect and (actual.startswith(STEPFAILED_PREFIX) or is_padded(check)):
        return "cascade"
    return "real"


#: 사용자가 직접 확인할 Step 의 구분. 판정(FAIL/MANUAL/BLOCKED)은 바꾸지 않는다.
ACTION_INTERRUPTED = "자동화 중단 — 이 Step 부터 직접 수행"
ACTION_NOT_RUN = "미수행 — 직접 수행"
ACTION_FAIL = "실패 — 직접 재확인"
ACTION_MANUAL = "수동 확인 — 직접 확인"
ACTION_BLOCKED = "수행 불가 — 직접 수행"


def user_actions(results, checklist=None):
    """사람이 직접 확인할 **기준 체크리스트 Step** 목록(REQ-REPORT-001).

    자동화 내부 단계 이름이 아니라 체크리스트의 Step 번호·수행 절차·기대 결과를 앞에
    두고, 자동화가 남긴 원인은 참고로만 붙인다. SKIP(이 환경의 확인 대상 아님)은 넣지 않는다.
    """
    from . import attention_evidence

    actions = []
    for r in results:
        # 미수행 채움 행은 판정 기록(WU 변환·게이트)에 그대로 두고, 중단 Step 과 겹치는
        # 한 줄만 목록에서 접는다.
        interrupted = {c.interrupted_step for c in r.checks
                       if c.status == FAIL and c.interrupted and c.interrupted_step is not None}
        for c in r.checks:
            if c.status not in (FAIL, MANUAL, BLOCKED):
                continue
            if c.step in interrupted and is_padded(c):
                continue
            step = c.step
            if c.status == FAIL and c.interrupted:
                kind = ACTION_INTERRUPTED
                step = c.interrupted_step if c.interrupted_step is not None else c.step
            elif is_padded(c):
                kind = ACTION_NOT_RUN
            else:
                kind = {FAIL: ACTION_FAIL, MANUAL: ACTION_MANUAL,
                        BLOCKED: ACTION_BLOCKED}[c.status]
            document = {"checklist": checklist or {}}
            linked = attention_evidence.guidance(r, c, document)["checklist_step"]
            if r.tc_id.startswith("TC_WindowsUpdate_"):
                # WU 재사용 단계에는 별도 원본 번호가 있다. 근거가 있는 번호만 사용한다.
                step = linked if linked is not None else 0
            source = _step_context(document, r.tc_id, step)
            # 수동·수행 불가는 비고가 이유이고, 실패는 실제값이 원인이다.
            detail = (c.note if c.status != FAIL and c.note else c.actual) or c.note
            reference = "" if kind == ACTION_NOT_RUN else _one_line(
                f"{c.title}: {detail}" if str(detail) else str(c.title), 240)
            actions.append({"tc_id": r.tc_id, "step": step, "kind": kind,
                            "step_description": source["step_description"],
                            "expected_result": source["source_expected_result"],
                            "automation_reference": reference})
    return actions


def _first_sentence(text, limit=160):
    """판정 근거의 첫 문장만. 리포트가 원인을 지어내지 않고 기록된 문장을 줄인다."""
    text = " ".join(str(text or "").split())
    for mark in (". ", "다. ", "。"):
        if mark in text:
            text = text.split(mark, 1)[0] + mark.strip()
            break
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _known_defects():
    try:  # tests.winupdate imports this module; read the registered list lazily.
        from tests.winupdate import KNOWN_DEFECT_EXCLUDE
        return dict(KNOWN_DEFECT_EXCLUDE)
    except Exception:
        return None  # 읽지 못함: 결론에 그 사실을 적는다


def _registered_detail(known, tc_id, checks):
    """등록된 알려진 결함이면 사람이 적어 둔 결함 설명을 쓴다(여러 개면 이어 붙인다)."""
    details = []
    for c in checks:
        entry = known.get((tc_id, c.title)) if c.status == FAIL else None
        text = " ".join(str((entry or {}).get("detail") or "").split())
        if text and text not in details:
            details.append(text)
    return " / ".join(details)


def outcome_summary(results):
    """리포트 첫머리의 결론 한 문장과, PASS가 아닌 TC마다 원인 한 줄(사용자 요청 2026-11-05)."""
    loaded = _known_defects()
    known = loaded or {}
    counts = {status: 0 for status in STATUSES}
    rows = []
    for r in results:
        verdict = r.verdict
        if verdict in counts:
            counts[verdict] += 1
        if verdict == PASS:
            continue
        fail_checks = [c for c in r.checks if c.status == FAIL]
        fails = [{"title": c.title, "actual": str(c.actual or "")} for c in fail_checks]
        has_known = any((r.tc_id, c["title"]) in known for c in fails)
        # 릴리스 게이트와 같은 분류: 등록된 결함과 그 결함으로 중단된 기록만 '알려진 결함'이다.
        kinds = [classify_fail(r.tc_id, c, has_known, known) for c in fails]
        known_defect = bool(kinds) and "real" not in kinds
        real = [c for c, kind in zip(fail_checks, kinds) if kind == "real"]
        # 새 실패가 섞이면 그 첫 항목을 보인다. 알려진 결함이 새 실패를 가리지 않게 한다.
        focus = real or [c for c in r.checks if c.status == verdict] or [c for c in r.checks if c.status != PASS]
        first = focus[0] if focus else None
        reason = _registered_detail(known, r.tc_id, r.checks) if known_defect else ""
        if not reason and first is not None:
            reason = _first_sentence(first.note)
        rows.append({
            "tc_id": r.tc_id, "title": r.title, "verdict": verdict,
            "step": step_label(first.step) if first else "-",
            "check": first.title if first else "",
            "expected": _one_line(first.expected, 80) if first else "",
            "actual": _one_line(first.actual, 100) if first else "",
            "reason": reason or "(판정 근거 없음)",
            "known_defect": known_defect,
        })
    failed = [x for x in rows if x["verdict"] == FAIL]
    new = [x for x in failed if not x["known_defect"]]
    person = counts[MANUAL] + counts[SKIP]
    if not results:
        level, headline = "bad", "결과가 없습니다. 실행이 TC를 시작하기 전에 멈췄을 수 있으니 로그를 확인하세요."
    elif new or counts[BLOCKED]:
        level = "bad"
        parts = []
        if new:
            text = f"새 실패 TC {len(new)}개"
            if len(new) < len(failed):
                text += f"(그 밖에 알려진 제품 결함 {len(failed) - len(new)}개)"
            parts.append(text)
        elif failed:
            parts.append(f"실패 TC {len(failed)}개는 알려진 제품 결함")
        if counts[BLOCKED]:
            parts.append(f"전제 조건 때문에 수행 불가 TC {counts[BLOCKED]}개")
        headline = ", ".join(parts) + ". 아래 표의 맨 위부터 확인하세요."
    elif failed or person:
        level = "warn"
        parts = []
        if failed:
            parts.append(f"실패 TC {len(failed)}개는 모두 등록된 알려진 제품 결함입니다(새 실패 없음)")
        if person:
            parts.append(f"사람 확인이 필요한 TC {person}개(MANUAL {counts[MANUAL]}, SKIP {counts[SKIP]})")
        headline = f"통과 TC {counts[PASS]}개. " + ", ".join(parts) + "."
    else:
        level = "ok"
        headline = f"모든 TC가 통과했습니다(TC {counts[PASS]}개)."
    if loaded is None:
        headline += " (알려진 결함 목록을 읽지 못해 모든 실패를 새 실패로 표시했습니다.)"
    return {"level": level, "headline": headline, "counts": counts, "rows": rows}


SELECTED_SCOPE_LABEL = "선택 실행(영향 TC+smoke) — 전체 회귀 아님"


def scope_label(meta):
    """선택 회귀(REQ-SPEEDUP-002) 리포트의 범위 표시. 다른 실행은 None."""
    meta = meta or {}
    if meta.get("run_scope") != "selected":
        return None
    executed = (meta.get("selection") or {}).get("executed") or []
    return SELECTED_SCOPE_LABEL + (f": {', '.join(executed)}" if executed else "")


def write_reports(results, out_dir, run_name=None, meta=None):
    """JSON / HTML 리포트를 out_dir에 생성하고 경로를 반환한다(frame/FRAME.md 2.4).

    CSV·TXT는 2026-11-23부터 만들지 않는다(VXvue와 산출물 통일). `meta` 는 JSON에 그대로 실리고 HTML이 읽는다:
      {"env":      {"항목": "값"},             # 실행 환경·버전
       "checklist":{tc_id: {precondition, steps, expected, test_data, ...}},
       "modules":  {tc_id: ["tests/workflow14.py", ...]},
       "scope":    {tc_id: {"level":.., "reason":..}},
       "command":  "python run.py run-regression",
       "report_title": "...",        # HTML <h1> — 생략 시 기본기능 문구
       "source_doc": "...xlsx", "source_sheet": "..."}  # HTML 기준 문서 줄
    """
    from .attention_evidence import common_issues

    os.makedirs(out_dir, exist_ok=True)
    meta = meta or {}
    stamp = run_name or datetime.now().strftime("%Y%m%d_%H%M%S")
    base = os.path.join(out_dir, f"Result_{stamp}")

    # JSON
    json_path = base + ".json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"generated": datetime.now().isoformat(timespec="seconds"),
                   "meta": meta,
                   "user_actions": user_actions(results, meta.get("checklist")),
                   "attention_groups": common_issues(results),
                   "results": _results_payload(results, meta)}, f,
                  ensure_ascii=False, indent=2, default=str)

    # HTML
    html_path = base + ".html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(_render_html(results, meta, siblings={"json": json_path}))

    return {"json": json_path, "html": html_path}


def _reading_html(check, folded=False):
    """OCR 판독 대조표(REQ-REPORT-002, FRAME.md 2.9). 실패·수동 확인 카드는 펼치고 Step 표에서는 접는다.

    표를 그리지 못해도 리포트와 판정은 그대로 둔다.
    """
    evidence = getattr(check, "reading_evidence", None)
    if not evidence:
        return ""
    from .report_layout import render_reading_evidence
    from .reading_evidence import TITLE
    title = evidence.get("title") or TITLE
    try:
        table = render_reading_evidence(evidence, title=title)
    except Exception:                                   # noqa: BLE001 - 표시용 표가 리포트를 깨지 않게 한다
        return ""
    if not table or not folded:
        return table
    count = len(evidence.get("rows") or [])
    if title == TITLE:
        summary = "판독 대조표 · 칸 %d개 (기대 텍스트와 화면 캡처)" % count
    else:
        summary = "%s · %d개" % (html.escape(title), count)
    return "<details class='more'><summary>%s</summary>%s</details>" % (summary, table)


def _render_html(results, meta, siblings=None):
    """상세 HTML 리포트를 만든다.

    포함해야 하는 것(사용자 요구): 요약 대시보드 / TC별 사양과 검증 목적 /
    사전 조건 / 단계별 수행 내용과 기대 결과 / 실제 결과와 판정 근거 /
    시작·종료 시각과 소요 시간 / 로그·스크린샷 링크 / 실패 원인 /
    BLOCKED·SKIPPED 사유 / 자동화 코드 위치 / 실행 환경과 버전.
    """
    e = html.escape
    from . import report_layout as view
    total = {status: 0 for status in STATUSES}
    for r in results:
        for k, v in r.counts.items():
            total[k] += v
    checks = sum(total.values())
    tc_total = {status: 0 for status in STATUSES}
    for r in results:
        if r.verdict in tc_total:
            tc_total[r.verdict] += 1
    first_start = min((r.started for r in results), default=None)
    last_end = max(((r.completed or datetime.now()) for r in results),
                   default=None)
    wall = max(0.0, (last_end - first_start).total_seconds()) if first_start and last_end else 0.0
    execution = meta.get('execution') or {}
    if execution:
        try:
            start = datetime.fromisoformat(execution['started'])
            end = datetime.fromisoformat(execution['completed'])
            if end < start:
                raise ValueError('종료가 시작보다 빠릅니다.')
            first_start, last_end = start, end
            wall = (end - start).total_seconds()
        except (KeyError, TypeError, ValueError):
            first_start = last_end = None
            wall = None
    elif meta.get('execution_mode') in {'live', 'historical'}:
        # 과거 WU 집계 객체의 시각은 제품 시험 구간이 아니다.
        first_start = last_end = None
        wall = None

    cl = meta.get("checklist") or {}
    mods = meta.get("modules") or {}
    scope = meta.get("scope") or {}

    # 기본은 기본기능 체크리스트다. WU 리포트 등 다른 기준 문서를 쓰는
    # 호출부는 meta에 report_title/source_doc/source_sheet를 넣어 덮어쓴다
    # (2026-09-08 사용자 지적 — WU 리포트가 기본기능 문서명을 그대로 달고
    # 있었다). `_finish_winupdate`가 실제로 넣는다.
    report_title = meta.get("report_title", "Bellalun Viewer 기본기능 자동화 상세 리포트")
    source_doc = meta.get("source_doc", "Bellalun_Viewer_기본기능_Checklist_개정본.xlsx")
    source_sheet = meta.get("source_sheet", "개정 TC")
    document = meta.get("checklist_basis") or {}

    keys, seen_ids = [], {}
    for result in results:
        seen_ids[result.tc_id] = seen_ids.get(result.tc_id, 0) + 1
        count = seen_ids[result.tc_id]
        keys.append(result.tc_id if count == 1 else f'{result.tc_id}-{count}')
    result_keys = {id(result): key for result, key in zip(results, keys)}
    P = [
         "<div class='meta'>기준 문서 "
         f"<code>{e(source_doc)}</code> "
         f"(시트 <code>{e(source_sheet)}</code>) &nbsp;|&nbsp; 생성 "
         f"{datetime.now():%Y-%m-%d %H:%M:%S}"
         + (f" &nbsp;|&nbsp; 실행 명령 <code>{e(meta['command'])}</code>"
            if meta.get("command") else "") + "</div>"]
    if scope_label(meta):
        P.append(f"<div class='meta'><b>{e(scope_label(meta))}</b></div>")

    if document.get("reason"):
        P.append("<p><strong>기준서 확인 보류</strong> · " + e(document["reason"]) + "</p>")
    identity_rows = [
        ("실행 번호", meta.get("run_id")),
        ("자동화 버전", meta.get("automation_version")),
        ("소스 커밋", meta.get("source_commit")),
        ("소스 출처", meta.get("source_identity_origin")),
        ("소스 변경 여부", {True: "수정 있음", False: "변경 없음"}.get(
            meta.get("source_dirty"), "확인 불가")),
        ("계획 지문", meta.get("plan_id")),
        ("설정 지문", meta.get("config_fingerprint")),
        ("실행 지문", meta.get("execution_fingerprint")),
        ("Viewer 신원", meta.get("viewer_identity")),
        ("자료 신원", meta.get("baseline_identity")),
        ("복원 상태", meta.get("restoration")),
        *([("실행 범위", scope_label(meta))] if scope_label(meta) else []),
    ]
    if any(meta.get(key) is not None for key in (
            "run_id", "automation_version", "source_commit", "source_identity_origin",
            "plan_id", "execution_fingerprint", "restoration")):
        P.append("<details class='appendix' id='execution-identity'><summary>실행 신원과 복원 상태</summary><table>")
        for label, value in identity_rows:
            P.append(f"<tr><th>{e(label)}</th><td>{_report_value(value if value is not None else '확인 불가')}</td></tr>")
        P.append("</table></details>")

    # --- 결론: 먼저 읽을 한 문장과 TC별 원인 한 줄(사용자 요청 2026-11-05) ----
    summary = outcome_summary(results)
    colors = {"ok": ("#e7f6ec", "#1e7b3a", "성공"), "warn": ("#fff6e0", "#8a5a00", "주의"),
              "bad": ("#fdecec", "#b42318", "실패")}
    bg, fg, word = colors[summary["level"]]
    P.append("<section id='overview'><h2 style='border:0;padding:0;margin-top:6px'>결론 — 한눈에 보기</h2>")
    P.append(f"<div id='overview-headline' style='background:{bg};border-left:6px solid {fg};padding:12px 16px;"
             f"font-size:16px;margin:6px 0 12px'><b style='color:{fg}'>{word}</b> · "
             f"{e(summary['headline'])}</div>")
    manual_count = sum(c.status == MANUAL for r in results for c in r.checks)
    if manual_count:
        P.append(f"<p><a href='#manual'>수동 확인 {manual_count}건 · 기대값과 판독 증거 보기</a></p>")
    from .env_health import NOT_STARTED_NOTE
    not_started = sum(len(r.checks) == 1 and r.checks[0].status == BLOCKED
                      and NOT_STARTED_NOTE in str(r.checks[0].note or "") for r in results)
    padded = sum(is_padded(c) for r in results for c in r.checks)
    if not_started:
        P.append(f"<p>시작 전 막힌 TC {not_started}개</p>")
    if padded:
        P.append(f"<p>중단 뒤 미실행 Step {padded}개</p>")
    from . import attention_evidence
    repeated_issues = attention_evidence.common_issues(results)
    if repeated_issues:
        P.append("<aside class='failure-card'><h3>공통 확인 사항</h3><ul>")
        for item in repeated_issues:
            ids = item["tc_ids"]
            P.append(f"<li><b>{e(item['label'])}</b> · 영향 TC {len(ids)}개 · 기록 "
                     f"{item['observations']}건 · {e(', '.join(ids))}<br>{e(item['next_action'])}</li>")
        P.append("</ul></aside>")
    summary_rows_start = len(P)
    if summary["rows"]:
        P.append("<table class='fails'><tr><th>결과</th><th>TC</th><th>멈춘 곳(Step · 확인 항목)</th>"
                 "<th>기대값 → 실제값</th><th>기록된 원인(판정 근거 첫 문장)</th></tr>")
        summary_keys = [key for result, key in zip(results, keys) if result.verdict != PASS]
        for row, summary_key in zip(summary["rows"], summary_keys):
            label = row["verdict"] + (" · 알려진 제품 결함" if row["known_defect"] else "")
            values = (f"<code>{e(row['expected'])}</code> → <code>{e(row['actual'])}</code>"
                      if row["verdict"] == FAIL else "-")
            P.append(f"<tr><td><span class='s {e(row['verdict'])}'>{e(label)}</span></td>"
                     f"<td><a href='#{e(summary_key)}'>{e(row['tc_id'])}</a>"
                     f"<div class='k'>{e(row['title'])}</div></td>"
                     f"<td>Step {e(row['step'])} · {e(row['check'])}</td><td>{values}</td>"
                     f"<td class='note'>{e(row['reason'])}</td></tr>")
        P.append("</table>")
        P.append("<div class='meta'>원인 칸은 각 판정에 기록된 근거의 첫 문장이다. 리포트가 원인을 추측해 만들지 않는다. "
                 "전체 근거와 증거는 TC 이름을 눌러 상세에서 본다.</div>")

    summary_rows_html = ''.join(P[summary_rows_start:])
    del P[summary_rows_start:]
    # --- 대시보드 -----------------------------------------------------
    P.append("<h2 style='border:0;padding:0;margin-top:6px'>요약 대시보드</h2>")
    P.append("<div class='dash'>")
    P.append(f"<div class='tile'><div class='n'>{len(results)}</div>"
             "<div class='k'>수행 TC</div></div>")
    for k in STATUSES:
        P.append(f"<div class='tile'><div class='n {k}' data-status='{k}'>{tc_total[k]}</div>"
                 f"<div class='k'>TC {k}</div></div>")
    P.append(f"<div class='tile'><div class='n'>{checks}</div>"
             "<div class='k'>검증 항목(Step 단위)</div></div>")
    wall_label = f'{wall / 60:.1f}' if wall is not None else '미기록'
    P.append(f"<div class='tile'><div class='n'>{wall_label}<span "
             "style='font-size:14px'> 분</span></div>"
             "<div class='k'>총 소요 시간</div></div>")
    if wall is None:
        P.append("<div class='meta'>전체 실행 시간 미기록 · TC 집계 시간으로 대신 계산하지 않습니다.</div>")
    P.append("</div>")

    P.append("<div class='bar'>")
    for k in STATUSES:
        if total[k]:
            P.append(f"<span class='b{k}' style='width:"
                     f"{_pct(total[k], checks)}%' title='{k} {total[k]}'></span>")
    P.append("</div>")
    P.append("<div class='legend'>검증 항목 "
             + " / ".join(f"<b class='{k}'>{k} {total[k]}</b> "
                          f"({_pct(total[k], checks)}%)"
                          for k in STATUSES) + "</div>")
    if first_start and last_end:
        P.append(f"<div class='meta'>실행 구간 {first_start:%Y-%m-%d %H:%M:%S} "
                 f"~ {last_end:%Y-%m-%d %H:%M:%S}</div>")
        if execution.get('basis'):
            P.append("<div class='meta'>시간 기준: " + e(str(execution['basis'])) + "</div>")
    P.append('</section>')
    if summary_rows_html:
        P.append('<details class="appendix"><summary>확인할 TC 요약 · 판정과 기록된 원인</summary>'
                 + summary_rows_html + '</details>')

    # 환경은 실제 판정과 TC 상세 뒤에서 읽는다.
    env_start = len(P)
    # --- 실행 환경 ----------------------------------------------------
    if meta.get("env"):
        P.append("<h2>실행 환경 및 버전</h2><table>")
        for k, v in meta["env"].items():
            text = str(v)
            # 실제로 존재하는 경로는 눌러서 열 수 있게 링크로 만든다
            # (Viewer 로그·증거 폴더를 리포트에서 바로 열기 위해서다).
            cell = (f"<a href='{_file_url(text)}'><code>{e(text)}</code></a>"
                    if os.path.exists(text) else f"<code>{e(text)}</code>")
            P.append(f"<tr><th style='width:230px'>{e(str(k))}</th>"
                     f"<td>{cell}</td></tr>")
        P.append("</table>")

    environment_html = ''.join(P[env_start:])
    del P[env_start:]

    # --- 자동화 커버리지 총괄 (기준 체크리스트 전체) --------------------
    # 2026-08-21 사용자 요청: "실제 자동화 TC 를 못 만들어서 MANUAL 로 남겨 놓은
    # TC" 를 한 섹션으로 모은다. 이번 실행에서 수행한 TC 뿐 아니라 **기준
    # 체크리스트 전체 행**을 대상으로 하며, 사유는 자동으로 추측하지 않고
    # `automation_scope.json` 의 `coverage` 항목에서 읽는다.
    # 2026-09-04 사용자 요청: 리포트가 복잡하다 — 이 표는 **이번 실행 결과와
    # 무관한 정적 참고 자료**라 대시보드 바로 다음에 나오면 정작 이번 실행의
    # 실패/수동확인 결과보다 먼저 읽히게 된다. 본문에서 빼서 문서 끝 부록으로
    # 옮기고 접어 둔다(`cov` 에 모았다가 siblings 앞에서 렌더링한다).
    cov = []
    # Windows Update 체크리스트 항목(`automation_scope.json` 의 `checklist:
    # windows_update`)은 기본기능 기준 TC 총계에 섞지 않는다. 호출부가 `checklist`
    # 필드를 넘기지 않는 경우도 있어 TC ID 접두어로도 거른다.
    coverage = [x for x in (meta.get("coverage") or [])
                if x.get("checklist") != "windows_update"
                and not str(x.get("tc_id") or "").startswith("TC_WindowsUpdate_")]
    if coverage:
        groups = _coverage_groups(coverage)
        # 타일은 **자동화 등급**(`automation_scope.json` 의 `level`) 으로 센다.
        # 아래 표의 묶음은 **미자동화 사유 분류**라 기준이 다르다 — 예를 들어
        # `Install_01` 은 코드가 완성된 FULL 이지만 승인 Release Note 가 없어
        # '판정 기준 미확정' 으로 묶인다. 두 기준을 한 숫자로 섞으면 "FULL 20인데
        # 자동 판정 19"처럼 읽혀 오해가 생긴다(2026-08-21에 실제로 그랬다).
        levels = {}
        for x in coverage:
            levels[str(x.get("level"))] = levels.get(str(x.get("level")), 0) + 1
        cov.append("<div class='meta'>이번 실행 결과와 별개로, <b>기준 체크리스트의 "
                 "모든 TC</b>가 자동화됐는지와 못 한 것의 사유를 모아 둔 표다. "
                 "사유는 <code>automation_scope.json</code> 의 각 TC "
                 "<code>coverage</code> 항목에서 그대로 읽는다 — 리포트가 사유를 "
                 "만들어 내지 않는다. <b>타일은 자동화 등급</b>(FULL/PARTIAL/"
                 "SKIP)이고, <b>아래 표의 묶음은 미자동화 사유 분류</b>라 기준이 "
                 "다르다.</div>")
        cov.append("<div class='dash'>")
        cov.append(f"<div class='tile'><div class='n'>{len(coverage)}</div>"
                 "<div class='k'>기준 TC 총계</div></div>")
        cov.append(f"<div class='tile'><div class='n PASS'>"
                 f"{levels.get('FULL', 0)}</div>"
                 "<div class='k'>FULL — 전 단계 자동 판정</div></div>")
        cov.append(f"<div class='tile'><div class='n MANUAL'>"
                 f"{levels.get('PARTIAL', 0)}</div>"
                 "<div class='k'>PARTIAL — 일부 자동 판정</div></div>")
        cov.append(f"<div class='tile'><div class='n SKIP'>"
                 f"{levels.get('SKIP', 0)}</div>"
                 "<div class='k'>SKIP — 사람 전용</div></div>")
        if levels.get('MANUAL', 0):
            cov.append(f"<div class='tile'><div class='n MANUAL'>"
                       f"{levels['MANUAL']}</div>"
                       "<div class='k'>MANUAL — 수동 전용(이전 등급)</div></div>")
        cov.append("</div>")
        cov.append("<table class='cov'><colgroup><col style='width:200px'>"
                 "<col style='width:20%'><col style='width:66px'>"
                 "<col style='width:28%'><col></colgroup>"
                 "<tr><th>TC ID</th><th>Title</th><th>범위</th>"
                 "<th>자동화하지 못한 지점</th><th>해제 조건</th></tr>")
        for name, items in groups:
            cov.append(f"<tr class='gh'><td colspan='5'>{e(name)} — "
                     f"{len(items)}건</td></tr>")
            for x in items:
                tc_id = str(x.get("tc_id") or "")
                link = (f"<a href='#{e(tc_id)}'>{e(tc_id)}</a>"
                        if tc_id in {r.tc_id for r in results} else e(tc_id))
                cov.append(f"<tr><td>{link}</td><td>{e(str(x.get('title') or ''))}</td>"
                         f"<td class='s'>{e(str(x.get('level') or '-'))}</td>"
                         f"<td class='note'>{e(str(x.get('gap') or '-'))}</td>"
                         f"<td class='note'>{e(str(x.get('unblock') or '-'))}</td>"
                         "</tr>")
        cov.append("</table>")

    # --- 직접 확인할 TC Step (REQ-REPORT-001) --------------------------
    actions = user_actions(results, meta.get("checklist"))
    if actions:
        P.append(f"<section id='user-steps' class='manual-panel'><h2>직접 확인할 TC Step "
                 f"{len(actions)}건</h2><div class='meta'>기준 체크리스트의 Step 번호·수행 절차·"
                 "기대 결과입니다. 자동화 원인은 참고로만 붙입니다.</div><table><tr><th>TC</th>"
                 "<th>Step</th><th>구분</th><th>수행 절차</th><th>기대 결과</th>"
                 "<th>자동화 참고</th></tr>")
        for a in actions:
            P.append("<tr><td>" + e(a["tc_id"]) + "</td><td class='s'>"
                     + e(step_label(a["step"])) + "</td><td>" + e(a["kind"]) + "</td><td>"
                     + e(a["step_description"]) + "</td><td>" + e(a["expected_result"])
                     + "</td><td class='note'>" + e(a["automation_reference"]) + "</td></tr>")
        P.append("</table></section>")

    # --- 먼저 볼 것: FAIL 원인 ----------------------------------------
    fails = [(r, c) for r in results for c in r.checks if c.status == FAIL]
    # 사람 확인 반영(REQ-REPORT-003): 검토본을 다시 그릴 때는 입력란을 두지 않는다.
    from . import manual_review
    reviewing = (meta or {}).get('report_role') != manual_review.REVIEW_ROLE
    review_panel = [reviewing and any(manual_review.reviewable(c) for r in results for c in r.checks)]

    def review_box(r, c):
        if not reviewing or not manual_review.reviewable(c):
            return ''
        return manual_review.box_html(result_keys[id(r)], r.tc_id, c, r.checks.index(c) + 1)

    def take_panel():
        if not review_panel[0]:
            return ''
        review_panel[0] = False
        return manual_review.panel_html(results, [result_keys[id(r)] for r in results], (meta or {}).get('run_id'))

    def attention_location(r, c, guidance):
        number = guidance["checklist_step"]
        location = " · ".join(filter(None, [
            guidance["checklist_file"], ", ".join(guidance["checklist_cells"]),
            f"Step {number}" if number is not None else "대응 단계 미확정",
        ]))
        blocks = [f"<p class='k'><b>체크리스트</b> {e(location)}</p>",
                  "<p class='k'><b>자동화 기록 위치</b> " + e(guidance["automation_tc"])
                  + " · " + e(step_label(c.step)) + "</p>"]
        capture = c.attention_evidence or {}
        target = capture.get("evidence")
        if capture.get("kind") == "at-verdict" and isinstance(target, str) and target:
            url = e(_file_url(target), quote=True)
            label = "판정 시점 제품 창"
            if capture.get("captured_at"):
                label += " · " + str(capture["captured_at"])
            blocks.append(f"<figure><a href='{url}'><img src='{url}' "
                          "alt='판정 시점 제품 창' loading='lazy' style='max-width:min(560px,100%)'></a>"
                          f"<figcaption>{e(label)}</figcaption></figure>")
        else:
            if capture.get("capture_error"):
                blocks.append(f"<p class='note'>{e(capture['capture_error'])}</p>")
            if r.evidence:
                blocks.append(f"<p><a href='#{e(result_keys[id(r)])}'>판정 시점 캡처 미확보 · "
                              "TC 상세의 별도 참고 자료 확인</a></p>")
            elif c.status == FAIL:
                blocks.append("<p class='note'>판정 시점 제품 창을 확보하지 못했습니다.</p>")
        if c.observation_evidence:
            blocks.append("<p><b>원본 조회 오류</b></p>" + view.render_value(c.observation_evidence))
        blocks.append("<p><b>다음 확인</b> " + e(guidance["next_action"]) + "</p>")
        return ''.join(blocks)

    if fails:
        P.append(f"<section id='failures' class='failure-panel'><h2>실패 항목 {len(fails)}건 — 원인</h2>")
        P.append(take_panel())
        P.append("<div class='meta'>회귀는 앞 단계가 뒤 TC 의 전제다. "
                 "<b>가장 위의 FAIL 부터</b> 읽는다 — 아래 FAIL 중 일부는 그 "
                 "실패의 결과일 수 있다.</div>")
        known = _known_defects() or {}
        for r, c in fails:
            guidance = attention_evidence.guidance(r, c, meta)
            source = (_step_context(meta, r.tc_id, guidance["checklist_step"])
                      if guidance["checklist_step"] is not None else {})
            has_known = any((r.tc_id, check.title) in known for check in r.checks if check.status == FAIL)
            kind = classify_fail(r.tc_id, {'title': c.title, 'actual': c.actual}, has_known, known)
            annotation = {'known': '등록된 알려진 제품 결함', 'cascade': '앞선 실패로 미수행된 연쇄 기록',
                          'real': '기록된 FAIL · 제품 원인은 별도 확인'}[kind]
            P.append('<article class="failure-card"><h3><a href=\'#' + e(result_keys[id(r)]) + '\'>'
                     + e(r.tc_id) + '</a> · ' + e(r.title) + '</h3><p>'
                     + view.render_badge(c.status, annotation) + ' Step ' + e(step_label(c.step))
                     + ' · ' + e(c.title) + '</p>')
            P.append(attention_location(r, c, guidance))
            if source.get('step_description'):
                P.append('<p class="k">수행 절차: ' + e(source['step_description']) + '</p>')
            P.append('<div class="comparison"><div><h3>합격 기준 / 기대값</h3>'
                     + (('<p class="k">기준: ' + e(source['source_expected_result']) + '</p>')
                        if source.get('source_expected_result') else '')
                     + view.render_value(c.expected) + '</div><div class="actual"><h3>확인 결과 / 실제값</h3>'
                     + view.render_value(c.actual) + '</div></div>' + _reading_html(c)
                     + '<p><b>기록된 판정 근거</b> '
                     + view.render_note(c.note) + '</p>' + review_box(r, c) + '<p><a href="#' + e(result_keys[id(r)])
                     + '">TC 상세와 증거 확인</a></p></article>')
        P.append('</section>')

    # --- MANUAL / SKIP / BLOCKED 사유 (TC 별로 한 행) ------------------
    # 2026-08-21 사용자 요청: MANUAL Step 을 전부 행으로 펼치지 않고 **TC 별로
    # 한 행**에 모은다. 이전에는 17행이 나와 "어느 TC 가 왜 막혔는가"가 묻혔다.
    holds = []
    for r in results:
        items = [c for c in r.checks if c.status in (MANUAL, SKIP, BLOCKED)]
        if items:
            holds.append((r, items))
    if holds:
        total_items = sum(len(x) for _, x in holds)
        P.append(f"<section id='manual' class='manual-panel'><h2>수동 확인 / 미수행 / 수행 불가 — TC {len(holds)}건 "
                 f"(확인 항목 {total_items}개) — 사유와 해제 조건</h2>")
        P.append("<div class='meta'>TC 하나에 여러 항목이 걸려 있어도 "
                 "<b>한 행</b>으로 묶어 적는다. 항목별 원문 사유는 각 TC 상세의 "
                 "단계별 판정 표에 그대로 남아 있다.</div>")
        P.append(take_panel())
        for r, items in holds:
            P.append('<article class="manual-card"><h3><a href="#' + e(result_keys[id(r)]) + '">'
                     + e(r.tc_id) + ' · ' + e(r.title) + '</a> ' + view.render_badge(r.verdict) + '</h3>')
            if r.verdict == PASS:
                P.append('<p class="k">참고 정보 · TC는 통과했으며 아래 항목은 보조 미수행 기록입니다.</p>')
            for c in items:
                # Step마다 묶어 사람 확인 반영(REQ-REPORT-003)이 그 Step의 판독 카드만 바꾸게 한다.
                P.append('<div class="manual-step"><p>' + view.render_badge(c.status) + ' Step '
                         + e(step_label(c.step)) + ' · ' + e(c.title) + '</p>')
                if c.status in (MANUAL, BLOCKED):
                    guidance = attention_evidence.guidance(r, c, meta)
                    P.append(attention_location(r, c, guidance))
                    if guidance["checklist_step"] is not None:
                        source = _step_context(meta, r.tc_id, guidance["checklist_step"])
                        if source["step_description"] or source["source_expected_result"]:
                            P.append("<p class='k'>" + e(" · ".join(filter(None, source.values()))) + "</p>")
                P.append('<div class="comparison"><div><h3>확인할 기준 / 기대값</h3>'
                         + view.render_value(c.expected) + '</div><div class="actual"><h3>자동화가 확인한 것</h3>'
                         + view.render_value(c.actual) + '</div></div>' + _reading_html(c) + review_box(r, c))
                if c.status == MANUAL and not c.reading_evidence and not c.attention_evidence:
                    if r.evidence:
                        P.append(f"<p><a href='#{e(result_keys[id(r)])}'>TC 상세의 화면과 증거 파일</a></p>")
                    else:
                        P.append("<p class='note'>이 항목의 캡처나 증거 파일을 확보하지 못했습니다.</p>")
                P.append('</div>')
            # 같은 사유가 여러 Step 에 반복되는 경우가 많다(예: RDSR 전제 미충족).
            # 중복을 접어 **서로 다른 사유만** 남긴다.
            reasons, seen = [], set()
            for c in items:
                text = " ".join(str(c.note or "").split())
                if text and text not in seen:
                    seen.add(text)
                    reasons.append(text)
            body = view.render_note('\n\n'.join(reasons) or '(사유 미기재)')
            unblock = "<br>".join(e(c.unblock_condition) for c in items
                                  if c.unblock_condition)
            unverified = "<br>".join(e(c.not_verified) for c in items
                                     if c.not_verified)
            P.append('<p><b>사유</b> ' + body + '</p><p><b>해제 조건</b> '
                     + (unblock or '(비고에 별도 기재되지 않음)') + '</p><p><b>이 실행으로 말할 수 없는 것</b> '
                     + (unverified or '(비고에 별도 기재되지 않음)') + '</p></article>')
        P.append('</section>')

    # --- TC 요약 표 + 목차 ---------------------------------------------
    P.append("<section id='tc-results'><h2>전체 TC 결과 · TC 별 판정</h2>")
    P.append(view.render_tools())
    P.append("<div class='table-wrap'><table class='sum'><thead><tr><th>TC</th><th>시험</th>"
             "<th>실제 결과</th><th>검증 항목</th><th>소요</th></tr></thead><tbody>")
    for index, r in enumerate(results):
        c = r.counts
        counts = ' · '.join(f'{status} {c[status]}' for status in STATUSES if c[status])
        P.append(f"<tr data-tc='{e(r.tc_id)}' data-idx='{e(keys[index])}' data-status='{e(r.verdict)}'>"
                 f"<td><a href='#{e(keys[index])}'>{e(r.tc_id)}</a></td>"
                 f"<td>{e(r.title)}</td><td>{view.render_badge(r.verdict)}</td><td>{e(counts)}</td>"
                 f"<td>{r.duration_seconds:.1f}s</td></tr>")
    P.append("</tbody></table></div><p id='filter-empty' class='empty' hidden>검색 결과 없음</p></section>")

    # --- TC 상세 -------------------------------------------------------
    P.append("<h2 id='tc-details'>TC 상세 근거</h2>")
    for index, r in enumerate(results):
        spec = cl.get(r.tc_id) or {}
        sc = scope.get(r.tc_id) or {}
        basis = (meta.get("tc_basis") or {}).get(r.tc_id)
        end = r.completed or datetime.now()
        detail_start = len(P)
        P.append(f"<div class='meta'>시작 {r.started:%Y-%m-%d %H:%M:%S}"
                 f" &nbsp;→&nbsp; 종료 {end:%Y-%m-%d %H:%M:%S}"
                 f" &nbsp;|&nbsp; 소요 {r.duration_seconds:.1f}s</div>")
        if r.reused_from_checkpoint:
            P.append("<div class='meta'>저장점 재사용 · 이번 실행에서 다시 수행하지 않은 단계입니다.</div>")
        if getattr(r, 'cause_evidence', None):
            P.append('<h3>원인 관련 로그 관찰 (판정과 별개)</h3><table>'
                     '<tr><th>Step</th><th>출처 / 분류</th><th>원인 확정</th><th>증거</th></tr>')
            for cause in r.cause_evidence:
                P.append('<tr><td>' + e(str(cause.get('step') or 'TC')) + '</td><td>'
                         + e(str(cause.get('source', ''))) + ' / ' + e(str(cause.get('category', '')))
                         + '</td><td>' + e(str(cause.get('attribution', 'undetermined')))
                         + '</td><td>' + _report_value(cause.get('evidence', {})) + '</td></tr>')
            P.append('</table>')

        # 사양·검증 목적 (기준 문서 원문)
        if r.timings:
            P.append('<h3>단계별 소요 시간</h3><table><tr><th>단계</th><th>초</th><th>상태</th></tr>')
            for timing in r.timings:
                P.append('<tr><td>' + e(str(timing.get('name', ''))) + '</td><td>'
                         + e(str(timing.get('duration_seconds', ''))) + '</td><td>'
                         + e(str(timing.get('outcome', ''))) + '</td></tr>')
            P.append('</table>')
        cells = []
        if basis:
            positions = ", ".join(basis["cells"][key] for key in ("tc_id", "steps", "expected"))
            P.append("<p>검증 기준서 " + e(
                f"{document['file']} · {document['sheet']} · {positions} · SHA256 {document['sha256']}"
            ) + "</p>")
            references = [
                " · ".join(str(value) for value in
                           (req.get("file", req.get("doc")), req.get("srs"),
                            f"PDF {req['page']}쪽" if "page" in req else None) if value)
                for req in basis["requirements"]
            ]
            references.extend(basis["reuses"])
            if references:
                P.append("<p>사양 및 재사용 근거 " + e(" / ".join(dict.fromkeys(references))) + "</p>")
        if spec.get("precondition"):
            cells.append(("사전 조건 (Precondition)", spec["precondition"]))
        if spec.get("steps"):
            cells.append(("수행 단계 (Step Description)", spec["steps"]))
        if spec.get("expected"):
            cells.append(("기대 결과 (Expected Result)", spec["expected"]))
        if spec.get("test_data"):
            cells.append(("테스트 데이터 (Test Data)", spec["test_data"]))
        if sc.get("reason"):
            cells.append(("자동화 범위와 사유", sc["reason"]))
        if cells:
            P.append("<details class='fold'><summary>기준 문서 원문 — 이 TC 가 "
                     "무엇을 검증하는가</summary><div class='fold-body'>")
            P.append("<div class='spec'>")
            for head, body in cells:
                P.append(f"<div><h4>{e(head)}</h4><pre>{e(body)}</pre></div>")
            P.append("</div></div></details>")

        # 자동화 코드 위치
        files = mods.get(r.tc_id) or []
        if files:
            P.append("<h3>자동화 코드 위치</h3>"
                     "<div class='meta files'>"
                     + "".join(f"<code>{e(p)}</code>" for p in files)
                     + "</div>")

        # 단계별 판정
        P.append("<h3>단계별 판정 — 기대값 / 실제값 / 근거</h3>")
        # 기대값/실제값을 **같은 폭**으로 고정하고 판정 열을 좁힌다
        # (2026-08-21 사용자 요청: 표를 봤을 때 두 값이 바로 대조되어야 한다).
        step_header = ("<div class='table-wrap'><table class='steps'><colgroup>"
                       "<col style='width:6%'><col style='width:20%'><col style='width:8%'>"
                       "<col style='width:23%'><col style='width:23%'><col style='width:20%'>"
                       "</colgroup><thead><tr><th>Step</th><th>확인 항목</th><th>판정</th>"
                       "<th>기대값</th><th>실제값</th><th>판정 근거 / 비고</th></tr></thead><tbody>")
        attention_rows, pass_rows = [], []
        for order, c in enumerate(r.checks, 1):
            source = _step_context(meta, r.tc_id, c.step)
            row = view.render_step(order=order, step=step_label(c.step), title=c.title, status=c.status,
                                   expected=c.expected, actual=c.actual, note=c.note,
                                   source_description=source['step_description'],
                                   source_expected=source['source_expected_result'],
                                   unblock_condition=c.unblock_condition, not_verified=c.not_verified,
                                   evidence_html=_reading_html(c, folded=True))
            (pass_rows if c.status == PASS else attention_rows).append(row)
        if attention_rows:
            P.append(step_header + ''.join(attention_rows) + '</tbody></table></div>')
        if pass_rows:
            P.append('<details class="step-pass"><summary>PASS 검증 ' + str(len(pass_rows))
                     + '개 · 기대값·실제값 보기</summary>' + step_header + ''.join(pass_rows)
                     + '</tbody></table></div></details>')

        # 증거 (클릭 가능한 링크)
        if r.evidence:
            P.append("<h3>증거 (스크린샷·파일)</h3><table>"
                     "<tr><th style='width:46px'>#</th><th>경로</th></tr>")
            for i, p in enumerate(r.evidence, 1):
                P.append(f"<tr><td>{i}</td><td>"
                         f"<a href='{_file_url(p)}'>{e(str(p))}</a></td></tr>")
            P.append("</table>")

        detail_body = ''.join(P[detail_start:])
        del P[detail_start:]
        P.append(view.render_tc_detail(key=keys[index], tc_id=r.tc_id, title=r.title,
                                      status=r.verdict, body_html=detail_body))

    P.append("<details id='run-info' class='appendix'><summary>환경·원본·부록</summary>" + environment_html)
    # --- 부록: 자동화 커버리지 총괄 -------------------------------------
    # 위에서 모아 둔 `cov` 를 여기서 접은 상태로 렌더링한다 — 이번 실행 결과와
    # 무관한 정적 참고 자료라 본문 끝 부록으로 둔다.
    if cov:
        P.append(f"<h2>부록: 자동화 커버리지 총괄 — 기준 체크리스트 "
                 f"{len(coverage)} TC</h2>")
        P.append("<details class='fold'><summary>표 펼치기 — TC 별 자동화 등급·"
                 "미자동화 사유·해제 조건</summary>"
                 "<div class='fold-body'>" + "".join(cov) + "</div></details>")

    if siblings:
        P.append("<h2>같은 실행의 다른 산출물</h2><table>")
        for k, p in siblings.items():
            P.append(f"<tr><th style='width:80px'>{e(k)}</th>"
                     f"<td><a href='{_file_url(p)}'>{e(str(p))}</a></td></tr>")
        P.append("</table>")
    P.append("</details>")
    present = {'overview', 'tc-results', 'tc-details', 'run-info'}
    present |= {key for key, shown in (('user-steps', actions), ('failures', fails), ('manual', holds)) if shown}
    nav = view.standard_nav(present)
    return view.render_shell(title=report_title, product='BELLALUN', subtitle='체크리스트 QA 결과',
                             nav=nav, body_html='\n'.join(P),
                             overall=next((status for status in (FAIL, BLOCKED, MANUAL, PASS, SKIP)
                                           if tc_total[status]), None))
