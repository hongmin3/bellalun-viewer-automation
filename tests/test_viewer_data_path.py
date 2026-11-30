from datetime import datetime, timedelta
from pathlib import Path
import json

from core import usb_evidence


NOW = datetime(2026, 11, 29, 21, 22, 30)


def _root(tmp_path, letter):
    root = tmp_path / letter / "BellalunData"
    for marker in ("Config", "Database", "Log/Viewer"):
        (root / marker).mkdir(parents=True)
    return root


def _line(instant, body="Bellalun Viewer Initialize Start (1.0.12.105)",
          category="UI", source="CViewerApp::Initializing"):
    stamp = instant.strftime("%Y/%m/%d %H:%M:%S.%f")[:-3]
    return f"[{stamp}] [Info] [{category}] [{body}] [{source}]\r\n"


def _log(root, *lines, day=NOW):
    path = root / "Log" / "Viewer" / day.strftime("%Y_%m_%d.log")
    path.write_bytes(("\ufeff" + "".join(lines)).encode("utf-16-le"))
    return path


def _discover(configured, other, **kwargs):
    from core import viewer_data_path
    return viewer_data_path.discover(configured, drive_roots=[other.parent], timeout=0, now=NOW, **kwargs)


def test_active_log_overrides_a_stale_configured_directory(tmp_path):
    active, stale = [_root(tmp_path, name) for name in ("C", "D")]
    _log(stale, _line(NOW - timedelta(minutes=20)))
    _log(active, _line(NOW - timedelta(seconds=2)))
    result = _discover(stale, active)
    assert result["status"] == "confirmed"
    assert Path(result["root"]) == active
    assert Path(result["configured"]) == stale
    assert result["evidence"]["event"] == "viewer_start"
    assert "1.0.12.105" not in json.dumps(result)


def test_two_active_logs_block_and_a_recent_copy_time_alone_does_not_prove_activity(tmp_path):
    c, d = [_root(tmp_path, name) for name in ("C", "D")]
    _log(c, _line(NOW))
    _log(d, _line(NOW))
    assert _discover(d, c)["status"] == "ambiguous"
    _log(c, _line(NOW - timedelta(minutes=30)))
    _log(d, _line(NOW, "Unrelated generic timestamp"))
    assert _discover(d, c)["status"] == "unconfirmed"


def test_native_image_path_conflicts_with_the_log_root(tmp_path):
    c, d = [_root(tmp_path, name) for name in ("C", "D")]
    image = c / "Image" / "Study51_20261129_212119" / "Image97.img"
    _log(d, _line(NOW, f"Save Image File : {image}", "IMAGE", "IMAGE::CInstance::Save"))
    found = _discover(d, c)
    assert found["status"] == "ambiguous"
    assert not found["root"]


def test_proof_survives_json_round_trip_and_validates_the_original_record(tmp_path):
    from core import viewer_data_path
    c, d = [_root(tmp_path, name) for name in ("C", "D")]
    log = _log(c, _line(NOW))
    proof = json.loads(json.dumps(_discover(d, c)))
    assert viewer_data_path.revalidate(proof, configured_root=d, drive_roots=[c.parent],
                                       now=NOW)["status"] == "confirmed"
    moved = log.with_suffix(".old")
    log.rename(moved)
    _log(c, _line(NOW))
    assert viewer_data_path.revalidate(proof, configured_root=d, drive_roots=[c.parent],
                                       now=NOW)["status"] == "unconfirmed"


def test_running_guard_rejects_only_observed_conflicts(tmp_path):
    from core import viewer_data_path
    c, d = [_root(tmp_path, name) for name in ("C", "D")]
    _log(c, _line(NOW))
    proof = _discover(d, c)
    tomorrow = NOW + timedelta(days=1)
    assert viewer_data_path.detect_conflict(proof, drive_roots=[c.parent], now=tomorrow) is None
    _log(d, _line(tomorrow), day=tomorrow)
    error = viewer_data_path.detect_conflict(proof, drive_roots=[c.parent], now=tomorrow)
    assert error and error["status"] == "ambiguous"


def test_usb_log_failure_retains_attempted_path_and_os_error(tmp_path):
    import pytest
    with pytest.raises(usb_evidence.ObservationError) as caught:
        usb_evidence.log_cursor(tmp_path, now=NOW)
    error = caught.value
    assert error.evidence["path"] == str(tmp_path / "Log" / "Viewer" / "2026_11_29.log")
    assert error.evidence["os_error"]["type"] == "FileNotFoundError"


def test_observer_waits_for_complete_append_and_new_file(tmp_path, monkeypatch):
    from core import viewer_data_path
    active, stale = [_root(tmp_path, name) for name in ("C", "D")]
    path = active / "Log" / "Viewer" / NOW.strftime("%Y_%m_%d.log")
    old = _line(NOW - timedelta(minutes=10)).encode("utf-16-le")
    fresh = _line(NOW).encode("utf-16-le")
    ticks = iter([0, 0, 0.2, 0.4, 0.6])
    monkeypatch.setattr(viewer_data_path.time, "monotonic", lambda: next(ticks))
    sleeps = []
    def advance_log(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 1:
            path.write_bytes(b"\xff\xfe" + old + fresh[:-3])
        else:
            with path.open("ab") as stream:
                stream.write(fresh[-3:])
    monkeypatch.setattr(viewer_data_path.time, "sleep", advance_log)
    result = viewer_data_path.discover(stale, drive_roots=[active.parent], timeout=0.5, now=NOW)
    assert result["status"] == "confirmed"
    assert result["evidence"]["offset"] == 2 + len(old)
    assert len(sleeps) == 3


def test_a_new_competing_log_after_consent_requires_another_detection(tmp_path):
    from core import viewer_data_path
    c, d = [_root(tmp_path, name) for name in ("C", "D")]
    _log(c, _line(NOW))
    accepted = _discover(d, c)
    _log(d, _line(NOW))
    assert viewer_data_path.revalidate(accepted, drive_roots=[c.parent], now=NOW)["status"] == "ambiguous"


def test_elapsed_window_and_rewritten_record_do_not_authorize_writes(tmp_path):
    from core import viewer_data_path
    c, d = [_root(tmp_path, name) for name in ("C", "D")]
    path = _log(c, _line(NOW))
    accepted = _discover(d, c)
    assert viewer_data_path.revalidate(accepted, drive_roots=[c.parent],
                                       now=NOW + timedelta(minutes=11))["status"] == "unconfirmed"
    assert viewer_data_path.revalidate(accepted, configured_root=tmp_path / "changed",
                                       drive_roots=[c.parent], now=NOW)["status"] == "unconfirmed"
    # Keep the file identity and record offsets, alter only the event payload.
    with path.open("r+b") as stream:
        stream.seek(2)
        stream.write(_line(NOW, "Bellalun Viewer Initialize Start (1.0.12.106)").encode("utf-16-le"))
    assert viewer_data_path.revalidate(accepted, drive_roots=[c.parent],
                                       now=NOW)["status"] == "unconfirmed"


def test_invalid_external_proof_has_a_blocked_diagnostic():
    from core import viewer_data_path
    for value in (None, [], {}, {"status": "unknown"}):
        result = viewer_data_path.revalidate(value)
        assert result["status"] == "unconfirmed"
        assert result["reason"]




def test_selected_root_can_be_saved_before_start_without_losing_proof_origin(tmp_path):
    from core import viewer_data_path
    c, d = [_root(tmp_path, name) for name in ("C", "D")]
    _log(c, _line(NOW))
    proof = _discover(d, c)
    verified = viewer_data_path.revalidate(proof, configured_root=c, drive_roots=[c.parent], now=NOW)
    assert verified["status"] == "confirmed"
    assert Path(verified["configured"]) == d
    assert Path(verified["root"]) == c
    assert viewer_data_path.revalidate(proof, configured_root=c, drive_roots=[d.parent],
                                       now=NOW)["status"] == "unconfirmed"
