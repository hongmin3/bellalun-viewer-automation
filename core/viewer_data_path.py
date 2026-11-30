"""읽기 전용 Viewer 로그 관찰과 이번 실행에 쓸 데이터 경로 확인."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
import os
from pathlib import Path
import re
import time

from core.usb_evidence import os_error_details


_FRESH = timedelta(seconds=30)
_MAX_TAIL = 128 * 1024
_UNSET = object()
_MARKERS = ("Config", "Database")
_RECORD = re.compile(
    r"^\ufeff?\[(\d{4}/\d\d/\d\d \d\d:\d\d:\d\d\.\d{3})\]"
    r"\s+\[(?:Info|User Action)\]\s+\[(UI|IMAGE)\]\s+\[([^\r\n]+)\]\s+\[([\w:]+)\]\s*$"
)
_START = re.compile(r"Bellalun Viewer Initialize Start \([\d.]+\)")
_SELECTED = re.compile(r"(?:Study list item Click|Select Image)\. \(.+\)")
_IMAGE = re.compile(r"Image\d+\.img", re.I)
_STUDY = re.compile(r"Study\d+_\d{8}_\d{6}", re.I)


def fixed_drive_roots():
    """이동식 드라이브와 네트워크 드라이브를 자동 후보에서 제외한다."""
    if os.name != "nt":
        return []
    import ctypes
    import string

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
    kernel.GetDriveTypeW.restype = ctypes.c_uint
    roots = [Path(f"{letter}:\\") for letter in string.ascii_uppercase]
    return [root for root in roots if kernel.GetDriveTypeW(str(root)) == 3]


def _canonical(path):
    if not path:
        return None
    try:
        path = Path(path)
        return path.resolve() if path.is_absolute() else None
    except (OSError, RuntimeError, TypeError, ValueError):
        return None


def _candidates(configured, drive_roots):
    drives = fixed_drive_roots() if drive_roots is None else drive_roots
    detected = (_canonical(Path(drive) / "BellalunData") for drive in drives)
    return tuple(dict.fromkeys(root for root in (configured, *detected) if root))


def _present(root):
    return all((root / part).is_dir() for part in _MARKERS)


def _log_path(root, day):
    return root / "Log" / "Viewer" / day.strftime("%Y_%m_%d.log")


def _identity(stat):
    return stat.st_dev, stat.st_ino


@dataclass(frozen=True)
class _Record:
    at: datetime
    event: str
    image_root: Path | None = None


def _parse(data):
    match = _RECORD.fullmatch(data.decode("utf-16-le", errors="replace").rstrip("\r\n"))
    if not match:
        return None
    stamp, topic, detail, source = match.groups()
    try:
        timestamp = datetime.strptime(stamp, "%Y/%m/%d %H:%M:%S.%f")
    except ValueError:
        return None
    if topic == "UI" and source == "CViewerApp::Initializing" and _START.fullmatch(detail):
        return _Record(timestamp, "viewer_start")
    if (topic == "UI" and source in ("CFrameExamined::OnNotify", "CFrameImageView::OnNotifySelectImage")
            and _SELECTED.fullmatch(detail)):
        return _Record(timestamp, "viewer_selection")
    if topic == "IMAGE" and source == "IMAGE::CInstance::Save" and detail.startswith("Save Image File : "):
        image = Path(detail.removeprefix("Save Image File : ").strip())
        if (image.is_absolute() and len(image.parents) >= 3 and _IMAGE.fullmatch(image.name)
                and _STUDY.fullmatch(image.parent.name) and image.parents[1].name.lower() == "image"):
            return _Record(timestamp, "viewer_image_saved", image.parents[2])
    return None


def _evidence(path, identity, offset, data, record):
    result = {"log_path": str(path), "identity": list(identity), "offset": offset,
              "length": len(data), "sha256": sha256(data).hexdigest(),
              "event_at": record.at.isoformat(timespec="milliseconds"), "event": record.event}
    if record.image_root is not None:
        result["image_root"] = str(record.image_root)
    return result


class _ViewerLog:
    """파일이 늘어나면 앞서 읽은 완전한 줄의 끝부터 읽는다."""
    def __init__(self):
        self.identity = None
        self.stamp = None
        self.offset = 0
        self.anchor = b""
        self.events = []

    def read(self, path, now):
        with path.open("rb") as stream:
            stat = os.fstat(stream.fileno())
            identity = _identity(stat)
            stamp = identity, stat.st_size, stat.st_mtime_ns
            if stamp == self.stamp:
                return
            stream.seek(max(0, self.offset - len(self.anchor)))
            append = (identity == self.identity and stat.st_size >= self.offset and self.anchor
                      and stream.read(len(self.anchor)) == self.anchor)
            if not append:
                self.events.clear()
                self.offset = 0
            if self.offset == 0:
                stream.seek(0)
                if stream.read(2) != b"\xff\xfe":
                    self.stamp = stamp
                    return
                self.offset = 2
            read_from = max(self.offset, (stat.st_size - _MAX_TAIL) // 2 * 2)
            stream.seek(read_from)
            chunk = stream.read(min(_MAX_TAIL, max(0, stat.st_size - read_from)))
            position = read_from
            day = datetime.strptime(path.stem, "%Y_%m_%d").date()
            # Seek and split only at UTF-16 code-unit boundaries, including mid-file tails.
            for index in range(0, len(chunk) - 1, 2):
                if chunk[index:index + 2] != b"\n\x00":
                    continue
                end = read_from + index + 2
                if read_from == self.offset or position > read_from:
                    data = chunk[position - read_from:index + 2]
                    record = _parse(data)
                    if record and now - _FRESH <= record.at and record.at.date() == day:
                        self.events.append(_evidence(path, identity, position, data, record))
                position = end
            # Same file and data must still be present after the read.
            final = path.stat()
            if _identity(final) != identity or final.st_size < position:
                raise OSError("Viewer 로그가 읽는 동안 교체되거나 잘렸습니다.")
            self.offset = position
            stream.seek(max(0, position - 64))
            self.anchor = stream.read(min(64, position))
            self.identity, self.stamp = identity, stamp


def _inspect(root, now, states):
    row = {"root": str(root), "state": "idle"}
    paths = [_log_path(root, day) for day in dict.fromkeys(((now - _FRESH).date(), now.date()))]
    events = []
    target = paths[-1]
    try:
        if not _present(root):
            row["state"] = "missing_layout"
            return row, events
        for path in paths:
            target = path
            # Keep each file's cursor across a short observation.
            sample = states.setdefault(path, _ViewerLog())
            try:
                if path.resolve() != path:
                    raise OSError("Viewer 로그 경로가 다른 위치를 가리킵니다.")
                sample.read(path, now)
            except FileNotFoundError:
                states.pop(path, None)
                continue
            recent = [(event, datetime.fromisoformat(event["event_at"])) for event in sample.events]
            sample.events = [event for event, at in recent if now - _FRESH <= at]
            events.extend(event for event, at in recent if now - _FRESH <= at <= now)
    except (OSError, RuntimeError) as error:
        row.update(state="unreadable", log_path=str(target), os_error=os_error_details(error))
        return row, events
    if events:
        row["state"] = "active"
        row["evidence"] = events[-1]
    return row, events


def _resolve(configured, roots, now, states):
    rows, active, mismatched = [], [], []
    for root in roots:
        row, events = _inspect(root, now, states)
        rows.append(row)
        if events:
            best = next((item for item in reversed(events) if item.get("image_root")), events[-1])
            active.append((root, best))
            mismatched.extend(item for item in events if item.get("image_root")
                              and _canonical(item["image_root"]) != root)
    result = {"status": "unconfirmed", "configured": str(configured or ""), "root": "",
              "reason": "현재 Viewer 활동을 확인하지 못했습니다. Viewer를 열거나 화면을 조작한 뒤 다시 감지하세요.",
              "checked_at": now.isoformat(timespec="milliseconds"), "candidates": rows, "evidence": None}
    if len(active) > 1 or mismatched:
        result.update(status="ambiguous",
                      reason="여러 Viewer 경로에 활동이 있거나 영상 저장 경로가 로그 경로와 다릅니다.",
                      evidence=mismatched[-1] if mismatched else None)
    elif any(row["state"] == "unreadable" for row in rows):
        result["reason"] = "Viewer 로그 후보 중 읽을 수 없는 경로가 있습니다. 설치 경로와 접근 권한을 확인하세요."
    elif active:
        root, proof = active[0]
        try:
            if (root / "Image").resolve() != root / "Image":
                result["reason"] = "Viewer 영상 폴더가 다른 경로를 가리킵니다. PC 설정을 확인하세요."
                return result
            identity = list(_identity(root.stat()))
        except (OSError, RuntimeError) as error:
            result["os_error"] = os_error_details(error)
            return result
        result.update(status="confirmed", root=str(root), root_identity=identity, evidence=proof,
                      reason="실제 Viewer 로그에서 이 데이터 경로를 확인했습니다.")
    return result


def discover(configured_root, *, timeout=3.0, drive_roots=None, now=None):
    """최근 Viewer 활동과 관찰 중 추가된 이벤트로 유일한 경로를 찾는다."""
    configured = _canonical(configured_root)
    roots = _candidates(configured, drive_roots)
    states = {}
    deadline = time.monotonic() + max(0, timeout)
    while True:
        current = now if now is not None else datetime.now()
        result = _resolve(configured, roots, current, states)
        remaining = deadline - time.monotonic()
        if result["status"] == "ambiguous" or remaining <= 0:
            return result
        time.sleep(min(0.2, remaining))


def _proof_error(result, reason):
    return {**result, "status": "unconfirmed", "root": "", "reason": reason}


def revalidate(result, *, configured_root=_UNSET, drive_roots=None, max_age=600, now=None):
    """GUI 동의 뒤에도 같은 파일·같은 이벤트인지 확인한다. 불일치 시 다른 경로를 적용하지 않는다."""
    if not isinstance(result, dict) or result.get("status") not in ("confirmed", "unconfirmed", "ambiguous"):
        return {"status": "unconfirmed", "root": "", "reason": "경로 감지 기록의 형식을 확인할 수 없습니다."}
    if result["status"] != "confirmed":
        return {"reason": "현재 Viewer 활동을 확인하지 못했습니다. 다시 감지하세요.", **result}
    current = now if now is not None else datetime.now()
    original = _canonical(result.get("configured"))
    configured = original if configured_root is _UNSET else _canonical(configured_root)
    root = _canonical(result.get("root"))
    # Saving the confirmed candidate is allowed, with the original candidates still checked.
    if (str(original or "") != result.get("configured") or configured not in (original, root)
            or not root or str(root) != result.get("root") or root not in _candidates(original, drive_roots)):
        return _proof_error(result, "경로를 감지한 뒤 PC 설정이나 경로가 바뀌었습니다. 다시 감지하세요.")
    proof = result.get("evidence")
    if not isinstance(proof, dict):
        return _proof_error(result, "Viewer 경로 감지 증거가 없습니다. 다시 감지하세요.")
    try:
        when = datetime.fromisoformat(proof["event_at"])
        age = (current - when).total_seconds()
        path = _log_path(root, when)
        offset, length = proof["offset"], proof["length"]
        if (age < 0 or age > max_age or str(path) != proof["log_path"] or type(offset) is not int
                or type(length) is not int or offset < 2 or offset % 2 or not 0 < length <= _MAX_TAIL
                or length % 2 or not _present(root)
                or list(_identity(root.stat())) != result["root_identity"] or path.resolve() != path
                or (root / "Image").resolve() != root / "Image"):
            return _proof_error(result, "경로 감지 결과의 유효 시간이 지났거나 로그 위치가 바뀌었습니다. 다시 감지하세요.")
        with path.open("rb") as stream:
            identity = _identity(os.fstat(stream.fileno()))
            stream.seek(offset)
            data = stream.read(length)
        record = _parse(data)
        if (list(identity) != proof["identity"] or _identity(path.stat()) != identity
                or not data.endswith(b"\n\x00") or not record or record.at != when
                or _evidence(path, identity, offset, data, record) != proof
                or (record.image_root is not None and _canonical(record.image_root) != root)):
            return _proof_error(result, "감지에 사용한 Viewer 로그가 바뀌었습니다. 다시 감지하세요.")
    except (KeyError, ValueError, TypeError, OSError, OverflowError, RuntimeError):
        return _proof_error(result, "감지에 사용한 Viewer 로그를 다시 확인할 수 없습니다. 다시 감지하세요.")
    conflict = detect_conflict(result, drive_roots=drive_roots, now=current)
    return conflict if conflict is not None else result


def detect_conflict(result, *, drive_roots=None, now=None):
    """실행 중 새 활동으로 확인된 경로 충돌만 반환한다."""
    current = now if now is not None else datetime.now()
    observed = discover(result.get("configured"), drive_roots=drive_roots, timeout=0, now=current)
    if observed["status"] == "ambiguous":
        return observed
    if observed["status"] == "confirmed" and observed["root"] != result.get("root"):
        return {**observed, "status": "ambiguous", "root": "",
                "reason": "이 회차에 확정한 경로와 다른 경로에서 새 Viewer 활동이 확인됐습니다."}
    return None

