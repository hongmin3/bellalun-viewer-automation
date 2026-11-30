
from bellalunauto import frame_launch
from core.selection import resolve


def test_selected_window_has_individual_wu_and_basic_cases():
    wu = frame_launch.selection_data("run-winupdate")
    assert [item["key"] for item in wu["checks"]] == ["selection_ack"]
    assert any(row["key"] == "TC_WindowsUpdate_09" for row in wu["toggles"])
    assert not any(row["key"] == "TC_WindowsUpdate_12" for row in wu["toggles"])
    basic = frame_launch.selection_data("run-regression")
    assert any(row["key"] == "TC_XIPL_compatibility_04" for row in basic["toggles"])


def test_confirmation_describes_detected_root_and_selected_preparation():
    plan = {"viewer_data_path": {"configured": "D:/BellalunData", "root": "C:/BellalunData"}}
    assert frame_launch.path_facts(plan)[0] == "Viewer 데이터 경로: D:/BellalunData → C:/BellalunData"



def test_unapproved_cli_path_change_cannot_reach_preservation(monkeypatch):
    from types import SimpleNamespace
    import run

    ctx = SimpleNamespace(cfg={"data_dir": "D:/BellalunData"})
    monkeypatch.setattr("core.viewer_data_path.discover",
                        lambda _: {"status": "confirmed", "root": "C:/BellalunData"})
    assert not run._confirm_viewer_data_path(ctx, None)
    assert ctx.cfg["data_dir"] == "D:/BellalunData"


def test_revalidated_path_changes_only_run_config(monkeypatch):
    import json
    from types import SimpleNamespace
    import run

    ctx = SimpleNamespace(cfg={"data_dir": "D:/BellalunData"})
    proof = {"status": "confirmed", "root": "C:/BellalunData", "configured": "D:/BellalunData"}
    monkeypatch.setattr("core.viewer_data_path.revalidate", lambda supplied, **_: supplied)
    assert run._confirm_viewer_data_path(ctx, json.dumps(proof))
    assert ctx.cfg["data_dir"] == "C:/BellalunData"
    assert ctx.viewer_data_path == proof



def test_non_usb_wu_consent_never_probes_usb(monkeypatch):
    def unexpected_usb():
        raise AssertionError("선택한 TC는 USB를 사용하지 않습니다.")

    monkeypatch.setattr("core.usb_media.find_usb_drive", unexpected_usb)
    plan = {"action": "run-winupdate", "changes": {"usb": {"enabled": False}}}
    frame_launch.apply_consent(plan, {"checked": ["agree", "desktop_free", "backup"]})
    assert plan["preparation_checked"] == ["desktop_free", "backup"]


def test_wu09_does_not_write_to_a_different_usb_after_backup(monkeypatch):
    from types import SimpleNamespace
    from pathlib import Path
    from tests.winupdate import run_usb_export_import

    monkeypatch.setattr("core.usb_media.find_usb_drive", lambda: "G:\\")
    def unexpected_write(_):
        raise AssertionError("보존하지 않은 드라이브에 접근했습니다.")
    monkeypatch.setattr("core.usb_paths.prepare_export_folder", unexpected_write)
    ctx = SimpleNamespace(preservation_roots={"usb": Path("F:/BellalunWU09")})
    result = run_usb_export_import(ctx, None)
    assert result["kind"] == "usb_changed"
    assert result["blocked"]

