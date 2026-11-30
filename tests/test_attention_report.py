"""Validates: REQ-REPORT-001. Failure guidance and evidence without product UI."""
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from bellalunauto.share import create_package, verify_package
from core import result, wu_chain


def test_original_checklist_location_and_shared_log_failure(tmp_path):
    rows = []
    basis = {}
    checklist = {}
    for number in (4, 7):
        tc_id = f"TC_WindowsUpdate_{number:02}"
        row = result.TCResult(tc_id, "시험")
        row.abort(0, "[TC_Basic_WorkFlow_05] Examined 검사 선택",
                  "ObservationError: Viewer 로그 시작 위치를 읽지 못했습니다.")
        rows.append(row)
        basis[tc_id] = {"cells": {"tc_id": f"B{number + 5}", "steps": f"H{number + 5}",
                                  "expected": f"I{number + 5}"},
                        "requirements": [], "reuses": []}
        checklist[tc_id] = {"steps": "1. 영상을 선택하고 전송한다.",
                            "expected": "1. 수신을 확인한다."}
    reports = result.write_reports(rows, tmp_path, meta={"tc_basis": basis, "checklist": checklist,
        "checklist_basis": {"file": "기준.xlsx", "sheet": "Checklist", "sha256": "sample"}})
    html = Path(reports["html"]).read_text(encoding="utf-8")
    payload = json.loads(Path(reports["json"]).read_text(encoding="utf-8"))
    assert html.count("공통 확인 사항") == 1
    assert "영향 TC 2개 · 기록 2건" in html
    assert "Checklist!H12" in html
    assert rows[0].verdict == rows[1].verdict == result.FAIL
    first, second = [row["checks"][0]["attention"] for row in payload["results"]]
    assert first["checklist_step"] is None
    assert second["checklist_step"] == 1
    assert second["automation_tc"] == "TC_Basic_WorkFlow_05"
    assert second["actual"] == "ObservationError: Viewer 로그 시작 위치를 읽지 못했습니다."
    assert "Viewer" in second["next_action"]


def test_capture_and_report_round_trip_respects_share_scope(tmp_path, monkeypatch):
    from core import attention_evidence as attention

    root = tmp_path / "Evidence"
    image = Image.new("RGB", (2, 2), "white")
    image.putpixel((0, 0), (0, 0, 0))
    monkeypatch.setattr(attention, "_foreground_target", lambda: (42, 12))
    monkeypatch.setattr(attention, "_grab", lambda hwnd: image)
    row = result.TCResult("TC_sample", "시험")
    with attention.capture_during(root, "sample"):
        check = row.add(4, "영상 확인", result.MANUAL)
        row.add(5, "계정 로그인", result.FAIL, stop=False)
        row.add(6, "Step 6 미수행", result.BLOCKED)
    assert check.attention_evidence["kind"] == "at-verdict"
    assert row.checks[1].attention_evidence.get("evidence") is None
    assert row.checks[2].attention_evidence is None
    restored = wu_chain.result_from_dict(row.as_dict())
    assert restored.checks[0].attention_evidence == check.attention_evidence
    reports = result.write_reports([restored], tmp_path / "Reports", meta={"run_id": "sample"})
    html = Path(reports["html"]).read_text(encoding="utf-8")
    assert "판정 시점 제품 창" in html
    assert "data:image" not in html
    for included in (False, True):
        archive = create_package(tmp_path / f"share-{included}.zip", run_id="sample",
                                 reports=list(reports.values()), include_evidence=included)
        assert verify_package(archive) == []
        with ZipFile(archive) as zipped:
            assert any(name.startswith("evidence/attention/") for name in zipped.namelist()) is included
    Path(check.attention_evidence["evidence"]).write_bytes(b"replaced")
    rejected = create_package(tmp_path / "tampered.zip", run_id="sample",
                              reports=list(reports.values()), include_evidence=True)
    assert verify_package(rejected) == []
    with ZipFile(rejected) as zipped:
        assert not any(name.startswith("evidence/attention/") for name in zipped.namelist())


def test_capture_from_another_run_cannot_enter_share_zip(tmp_path):
    folder = tmp_path / "Evidence" / "attention" / "old"
    folder.mkdir(parents=True)
    image = folder / "step_1.png"
    image.write_bytes(b"past evidence")
    from core.frame_evidence import sha256

    row = result.TCResult("TC_sample", "시험")
    check = row.add(4, "영상 확인", result.MANUAL)
    check.attention_evidence = {"kind": "at-verdict", "evidence": str(image),
                                "sha256": sha256(image)}
    reports = result.write_reports([row], tmp_path / "Reports", meta={"run_id": "sample"})
    archive = create_package(tmp_path / "share.zip", run_id="sample",
                             reports=list(reports.values()), include_evidence=True)
    assert verify_package(archive) == []
    with ZipFile(archive) as zipped:
        assert not any(name.startswith("evidence/attention/") for name in zipped.namelist())


def test_changed_foreground_or_foreign_window_leaves_no_image(tmp_path, monkeypatch):
    from core import attention_evidence as attention

    window = [(42, 12), (11, 12)]
    monkeypatch.setattr(attention, "_foreground_target", lambda: window.pop(0))
    monkeypatch.setattr(attention, "_grab", lambda hwnd: Image.new("RGB", (2, 2), "red"))
    with attention.capture_during(tmp_path):
        row = result.TCResult("TC_sample", "시험")
        c = row.add(2, "영상 확인", result.FAIL, stop=False)
    assert "capture_error" in c.attention_evidence
    assert not list(tmp_path.rglob("*.png"))


def test_wu_projection_preserves_capture_time_and_structured_actual():
    from tests.winupdate import _copy_checks

    original = result.TCResult("TC_XIPL_compatibility_07", "시험")
    observed = original.add(8, "판독", result.FAIL, actual={"errors": {"3D-N": "파일 없음"}},
                            stop=False)
    observed.attention_evidence = {"kind": "at-verdict", "evidence": "test.png"}
    observed.recorded_at = "2026-11-29T21:22:53.100"
    projected = result.TCResult("TC_WindowsUpdate_05", "WU")
    _copy_checks(projected, original.as_dict(), original.tc_id)
    copied, = projected.checks
    assert copied.attention_evidence == observed.attention_evidence
    assert copied.recorded_at == observed.recorded_at
    assert copied.actual == observed.actual


def test_conflicting_active_viewer_path_blocks_before_the_next_stage(monkeypatch):
    from types import SimpleNamespace
    from core import viewer_data_path

    path_proof = {"status": "confirmed", "root": "old"}
    conflict = {"status": "ambiguous", "reason": "다른 데이터 폴더에 새 Viewer 로그가 기록됐습니다."}
    monkeypatch.setattr(viewer_data_path, "detect_conflict",
                        lambda proof: conflict if proof == path_proof else None)
    context = SimpleNamespace(viewer_data_path=path_proof)
    monitor = SimpleNamespace(start=lambda: None, stop=lambda: None)
    captured, trip = wu_chain.run_stage(
        lambda context: [], context, "TC_Example", "sample",
        guarded=lambda fn, ctx, *args: fn(ctx),
        monitor_factory=lambda *args, **kwargs: monitor,
    )
    assert trip["kind"] == "viewer_path_conflict"
    assert captured[0].verdict == result.BLOCKED
    assert context.viewer_path_conflict == conflict


def test_installed_snapshot_selects_the_same_run_digest_only(tmp_path):
    from core.frame_evidence import sha256
    from tools.run_installed_gui import _verified_attention_evidence

    def checked(folder, tag):
        folder = tmp_path / "attention" / folder
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"step_{tag}.png"
        path.write_bytes(tag.encode())
        return path, {"attention_evidence": {"kind": "at-verdict", "evidence": str(path),
                                              "sha256": sha256(path)}}

    match, correct = checked("current", "ok")
    changed, invalid = checked("current", "invalid")
    changed.write_bytes(b"tampered")
    _, other = checked("old", "past")
    rows = [{"checks": [correct, invalid, other]}]
    assert list(_verified_attention_evidence(rows, tmp_path, "current")) == [match]


def test_usb_verification_failure_retains_observed_import_completion_and_examined():
    from tests.winupdate import _wu_09

    completion = {"observed": True, "imported": 1, "evidence": "import-completion.png"}
    observed = {"completion": completion, "examined": {"searched": False}}
    original = {"error": "Examined 독립 재검색: Viewer 로그 시작 위치를 읽지 못했습니다.",
                "export": {"files": ["exam.img"]}, "import": {"evidence": observed}}
    result_row = _wu_09({}, original)
    check = next(c for c in result_row.checks if c.title == "USB Export/Import")
    assert check.status == result.FAIL
    assert check.actual["import"]["evidence"] == observed
    assert "import-completion.png" in result_row.evidence
