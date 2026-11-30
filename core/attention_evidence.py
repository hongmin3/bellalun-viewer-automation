"""실시간 판정 순간의 제품 창과 실패·수동 확인용 보고 정보를 모은다."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
import re


_capture_root = ContextVar("attention_capture_root", default=None)
_SENSITIVE = re.compile(r"계정|로그인|비밀번호|라이선스|license|account|login|password", re.I)
_SOURCE_TC = re.compile(r"^\[(TC_[a-z0-9_]+)\]\s*", re.I)
_VIEWER_LOG_ERROR = "Viewer 로그 시작 위치를 읽지 못했습니다"


@contextmanager
def capture_during(evidence_root, run_id=None):
    """제품에 연결된 단계에서만 해당 판정 시점의 증거를 남긴다."""
    root = Path(evidence_root) if evidence_root else None
    folder = root / "attention" if root is not None else None
    if folder is not None and run_id:
        folder = folder / run_id if re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", str(run_id)) else None
    token = _capture_root.set((root, folder) if folder is not None else None)
    try:
        yield
    finally:
        _capture_root.reset(token)


def _foreground_target():
    from .failure_evidence import foreground_window_info
    from .ui import ViewerUi, _EnumProc, _class_of, u32

    info = foreground_window_info()
    hwnd, pid = info.get("hwnd"), info.get("pid")
    if (info.get("error") or not hwnd or not pid
            or str(info.get("exe")).casefold() != "viewer.exe"
            or not u32.IsWindowVisible(hwnd) or u32.IsIconic(hwnd)):
        return None
    title = info.get("title") or ""
    if _SENSITIVE.search(title) or re.search(r"settings?|설정", title, re.I):
        return None

    sensitive = False

    @_EnumProc
    def inspect(child, unused):
        nonlocal sensitive
        # 문구 요청(WM_GETTEXT)은 다른 프로세스 정지 중 반환되지 않을 수 있다.
        if u32.IsWindowVisible(child) and "edit" in _class_of(child).lower():
            sensitive = (u32.GetDlgCtrlID(child) == ViewerUi.LOGIN_PW_EDIT
                         or bool(u32.GetWindowLongW(child, -16) & 0x20))
        return not sensitive

    u32.EnumChildWindows(hwnd, inspect, 0)
    return None if sensitive else (hwnd, pid)


def _grab(hwnd):
    from PIL import ImageGrab
    return ImageGrab.grab(window=hwnd)


def capture(check):
    """판정 순간의 전면 Viewer 창을 저장한다. 결과나 제품 창은 조작하지 않는다."""
    scope = _capture_root.get()
    if scope is None or check.status not in {"FAIL", "MANUAL"}:
        return None
    root, folder = scope
    record = {"kind": "at-verdict", "captured_at": datetime.now().isoformat(timespec="milliseconds")}
    if _SENSITIVE.search(str(check.title or "")) or str(check.actual).startswith("StepFailed:"):
        return dict(record, capture_error="인증 관련 단계 또는 후속 중단 기록입니다.")
    try:
        target = _foreground_target()
        if target is None:
            return dict(record, capture_error="판정 시점에 캡처 가능한 전면 Viewer 창을 확인하지 못했습니다.")
        image = _grab(target[0]).convert("RGB")
        if target != _foreground_target():
            return dict(record, capture_error="캡처 중 전면 제품 창이 바뀌었습니다.")
        if not any(low < high for low, high in image.getextrema()):
            return dict(record, capture_error="제품 창에서 단색 화면만 수집되었습니다.")
        if folder.resolve() != root.resolve() / folder.relative_to(root):
            return dict(record, capture_error="증거 폴더가 다른 경로에 연결되었습니다.")
        folder.mkdir(parents=True, exist_ok=True)
        image.thumbnail((1440, 900))
        from .frame_evidence import sha256
        with NamedTemporaryFile(dir=folder, prefix="step_", suffix=".png", delete=False) as stream:
            path = Path(stream.name)
        try:
            image.save(path, format="PNG")
            return dict(record, evidence=str(path), sha256=sha256(path))
        except BaseException:
            path.unlink(missing_ok=True)
            raise
    except Exception as error:
        return dict(record, capture_error=f"판정 시점 화면을 얻지 못했습니다({type(error).__name__}).")


def _issue(check):
    actual = check.actual
    if isinstance(actual, dict):
        if actual.get("kind") == "viewer_path_conflict":
            return (
                "viewer-path-conflict", "실행 중 Viewer 데이터 경로 불일치",
                "Viewer가 현재 쓰는 데이터 경로를 준비 점검에서 다시 감지한 뒤 새 회차로 시험하세요.",
            )
        error = str(actual.get("error") or "")
        failures = actual.get("errors")
        if isinstance(failures, dict):
            error += " " + " ".join(str(value) for value in failures.values())
    else:
        error = str(actual or "")
    if _VIEWER_LOG_ERROR in error or "Viewer 로그의 마지막 줄 기록이 끝나지 않았습니다" in error:
        return (
            "viewer-log-observation", "Viewer 로그 읽기 및 경로 확인",
            "실행 설정의 데이터 경로와 Viewer가 현재 쓰는 Log\\Viewer 경로를 대조하고, 같은 검사에 새 이벤트가 추가되는지 확인하세요.",
        )
    if "Reconstruction 영상의 .img 파일을 찾지 못했습니다" in error:
        return (
            "recon-img-observation", "3D 재구성 파일 경로 확인",
            "Viewer의 실제 영상 저장 경로에서 같은 Study/Instance Key의 .img를 찾아 ReconParam을 다시 읽으세요.",
        )
    if "선택이 Viewer 로그(Select Image" in error:
        return (
            "image-selection-observation", "영상 선택 이벤트 확인",
            "같은 Study Key에서 목표 Step을 다시 선택하고 새 Select Image 기록과 실제 선택 화면을 대조하세요.",
        )
    return None


def _checklist_step(tc_id, check, automation_tc):
    if tc_id == "TC_WindowsUpdate_07" and automation_tc in {
            "TC_Basic_WorkFlow_05", "TC_Basic_WorkFlow_06"}:
        return 1
    if tc_id == "TC_WindowsUpdate_09":
        if automation_tc == "TC_Basic_WorkFlow_09" or check.title == "USB Export":
            return 1
        if (check.title == "USB Import 되읽기"
                or "Examined 독립 재검색" in str(check.actual)):
            return 2
    if automation_tc != tc_id:
        # 재사용 원본 TC의 단계 번호를 WU 체크리스트 번호에 대입하지 않는다.
        return None
    interrupted = check.interrupted_step
    step = interrupted if interrupted is not None else check.step
    return step if isinstance(step, int) and step > 0 else None


def guidance(result, check, meta):
    source = _SOURCE_TC.match(str(check.title or ""))
    automation_tc = source.group(1) if source else result.tc_id
    document = meta.get("checklist_basis") or {}
    basis = ((meta.get("tc_basis") or {}).get(result.tc_id) or {}).get("cells") or {}
    cells = [f"{document['sheet']}!{basis[key]}" for key in ("steps", "expected")
             if document.get("sheet") and basis.get(key)]
    issue = _issue(check)
    if issue:
        code, _, action = issue
    else:
        code = None
        action = check.unblock_condition or (
            "체크리스트의 기대 결과와 이 항목에서 확보한 실제값·화면을 대조해 미확인 동작을 다시 확인하세요."
            if check.status != "BLOCKED" else "기록된 선행 조건을 확인한 뒤 이 항목을 다시 수행하세요.")
    if isinstance(check.actual, dict):
        actual = str(check.actual.get("error") or check.actual.get("errors") or "")
    else:
        actual = str(check.actual or "")
    return {
        "automation_tc": automation_tc, "automation_step": check.step,
        "checklist_step": _checklist_step(result.tc_id, check, automation_tc),
        "checklist_file": document.get("file"), "checklist_cells": cells,
        "code": code, "actual": actual[:500], "next_action": action,
    }


def common_issues(results):
    """동일한 관찰 문제만 묶고 가능한 원인이나 판정은 바꾸지 않는다."""
    groups = {}
    for result in results:
        for check in result.checks:
            if check.status not in {"FAIL", "MANUAL", "BLOCKED"} or not (issue := _issue(check)):
                continue
            code, label, action = issue
            group = groups.setdefault(code, {"code": code, "label": label, "next_action": action,
                                             "tc_ids": [], "observations": 0})
            if result.tc_id not in group["tc_ids"]:
                group["tc_ids"].append(result.tc_id)
            group["observations"] += 1
    return [group for group in groups.values() if group["observations"] > 1]
