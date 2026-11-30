# -*- coding: utf-8 -*-
"""Bellalun Viewer 기본기능 자동화 독립 실행 CLI."""
import argparse
import json
import os
import platform
import re
import string
import subprocess
import sys
import time
from datetime import datetime

from core.db import BellalunDb
from core.dicom_settings import setup_all
from core.result import write_reports


def _resolve_data_dir(configured):
    """Find BellalunData's actual drive letter.

    QA PCs have installed it on different drives (observed C: and D:), and
    config.json's data_dir is PC-specific/git-ignored, so a stale value from
    a previous machine must not silently break every DB/file check that
    depends on it. Keep the configured path's tail and probe every fixed
    drive letter for it instead of trusting the configured drive letter.
    """
    if os.path.isdir(configured):
        return configured
    tail = configured[2:] if len(configured) > 1 and configured[1] == ":" else configured
    for letter in string.ascii_uppercase:
        candidate = f"{letter}:{tail}"
        if os.path.isdir(candidate):
            return candidate
    raise RuntimeError(
        f"data_dir was not found on any drive: configured={configured!r} "
        f"(looked for {tail!r} on every drive letter)")


class Context:
    def __init__(self, config_path, *, defer_data_root=False):
        self.config_path = os.path.abspath(config_path)
        with open(self.config_path, encoding="utf-8") as f:
            self.cfg = json.load(f)
        self.root = os.path.abspath(os.environ.get("BELLALUN_WORKSPACE")
                                    or os.path.dirname(self.config_path))
        self.resource_root = os.path.abspath(os.environ.get("BELLALUN_RESOURCE_DIR")
                                             or os.path.dirname(__file__))
        from bellalunauto.resources import bundled_config
        self.cfg = bundled_config(self.cfg, self.resource_root)
        xipl = self.cfg.get("xipl") or {}
        ocr_executable = xipl.get("tesseract_exe") if isinstance(xipl, dict) else None
        if isinstance(ocr_executable, str) and ocr_executable.strip():
            from core import screen, viewer_processing
            screen.configure_ocr(ocr_executable)
            viewer_processing.configure_ocr(ocr_executable)
        self.configured_data_dir = self.cfg.get("data_dir", r"D:\BellalunData")
        self.cfg["data_dir"] = (self.configured_data_dir if defer_data_root
                                else _resolve_data_dir(self.configured_data_dir))
        self.db = BellalunDb(self.cfg.get("sql_server", r".\BELLALUN"))
        self.evidence_root = os.path.join(self.root, "Evidence")
        from core.ocr_selection import set_evidence_root
        set_evidence_root(self.evidence_root)
        self.reports_root = os.path.join(self.root, "Reports")


def _command_line():
    """리포트에 실을 "그대로 다시 실행할 수 있는" 명령 문자열.

    `sys.argv[0]`(스크립트 이름 자체, 예: `run.py`)을 빼먹으면 리포트에 찍힌
    명령을 그대로 복사해 실행할 때 "run-winupdate: command not found"처럼
    실패한다(2026-09-08 실측 — 두 호출부가 나란히 같은 실수를 하고 있었다).
    """
    launched = os.environ.get("BELLALUN_LAUNCH_COMMAND")
    if launched:
        return launched
    entrypoint = os.path.abspath(sys.argv[0]) if sys.argv else os.path.abspath(__file__)
    return subprocess.list2cmdline([sys.executable, entrypoint] + sys.argv[1:])


def _source_identity_meta(ctx):
    """릴리스 게이트가 읽는 실행 소스 커밋·수정 여부. 실패해도 리포트는 만든다."""
    try:
        from core.source_identity import combine_run_identity, source_identity
        return combine_run_identity(getattr(ctx, "source_identity_at_start", None),
                                    source_identity(getattr(ctx, "resource_root", getattr(ctx, "root", "."))))
    except Exception as exc:                           # noqa: BLE001
        print(f"  source-identity: 확인 실패 — {exc}")
        return {"source_commit": None, "source_dirty": None,
                "source_identity_origin": "unknown"}


def _bind_checkpoint_source(ctx, checkpoint, resume):
    """WU 저장점과 실행 시작 소스 식별을 잇는다.

    새 체인은 시작 값을 저장점에 남기고, 재개는 저장점의 값을 시작 값으로 쓴다.
    그래서 재개 실행의 커밋이 처음 실행과 다르면 리포트의 `source_dirty`가 참이 된다.
    """
    if resume:
        first = checkpoint.extra("source_identity")
        if first:
            ctx.source_identity_at_start = first
    else:
        checkpoint.set_extra("source_identity", getattr(ctx, "source_identity_at_start", None))


#: 사용자 안전 중단으로 끝난 실행의 종료 코드(`bellalunauto.app.USER_STOP_EXIT`와 같다).
USER_STOP_EXIT = 130


def _user_stop_requested(ctx, stage_id, index, total, interrupted=False):
    """화면의 안전 중단 요청을 확인한다(REQ-QA-002).

    감독 프로세스가 넘긴 중지 파일(`BELLALUN_STOP_FILE`)이 있으면 다음 TC를 시작하지 않는다.
    진행 중인 TC는 단계 감시자(`wu_chain.run_stage`)가 몇 초 안에 끊는다. 그때는
    `interrupted=True`로 불러 도중에 멈춘 TC를 남긴다(2026-11-27: 끝날 때까지 기다리지 않는다).
    멈춘 위치를 `ctx.user_stop`에 남기고 실행을 미완료로 표시한다. 리포트와 선택한 원상복원은
    평소 마무리 경로가 그대로 한다.
    """
    from core.wu_chain import user_stop_requested
    if not interrupted and not user_stop_requested():
        return False
    path_conflict = getattr(ctx, 'viewer_path_conflict', None)
    ctx.user_stop = {'before_tc': stage_id, 'index': index, 'total': total,
                     **({'kind': 'viewer_path_conflict', 'reason': path_conflict['reason']}
                        if path_conflict else {}),
                     'completed_stages': index - 1,
                     **({'interrupted_tc': stage_id} if interrupted else {}),
                     'requested_seen': datetime.now().astimezone().isoformat(timespec='seconds')}
    ctx.execution_incomplete = True
    print()
    print('!' * 74)
    if path_conflict:
        print(f"  Viewer 경로 충돌 — {path_conflict['reason']}")
    elif interrupted:
        print(f'  사용자 안전 중단 — 진행 중이던 {stage_id}({index}/{total})를 멈췄습니다(BLOCKED로 기록).')
    else:
        print(f'  사용자 안전 중단 — {stage_id}({index}/{total})부터 실행하지 않고 멈춥니다.')
    print('  지금까지의 결과로 리포트를 만들고, 선택한 원상복원을 진행합니다.')
    print('!' * 74)
    return True


def _user_stop_trip(trip):
    """단계 감시자가 사용자 안전 중단으로 단계를 끊었는가."""
    return bool(trip) and trip.get("kind") in {"user_stop", "viewer_path_conflict"}


def user_stop_wu_rows(wu_results, live_extra=None):
    """안전 중단 리포트에서 실행하지 않은 WU TC 행을 뺀다(REQ-QA-002).

    근거 TC를 실행하기 전에 멈춘 WU 행은 "근거 TC 결과 없음" FAIL이 되는데, 제품 판정이 아니다.
    그런 행과 실행하지 않은 USB(WU_09)·Setting 화면(WU_10) 행을 빼서 체크리스트에 미수행으로 보이게 한다.
    """
    live_extra = live_extra or {}
    skipped = set()
    if live_extra.get("usb") is None:
        skipped.add("TC_WindowsUpdate_09")
    if live_extra.get("wu10") is None:
        skipped.add("TC_WindowsUpdate_10")
    return [row for row in wu_results
            if row.tc_id not in skipped
            and not any("근거 TC 결과 없음" in str(check.title) for check in row.checks)]


def _execution_meta(ctx):
    from bellalunauto import __version__
    from bellalunauto.versioning import windows_version
    plan = getattr(ctx, 'execution_plan', {})
    return {'run_id': getattr(ctx, 'run_id', os.environ.get('BELLALUN_QA_RUN')),
            'automation_version': __version__, 'windows_version': windows_version(__version__),
            'execution_mode': 'live',
            'chain_completed': not bool(getattr(ctx, 'execution_incomplete', False)),
            'plan_id': plan.get('plan_id'), 'config_fingerprint': plan.get('config_fingerprint'),
            'execution_fingerprint': getattr(ctx, 'execution_fingerprint', None),
            'viewer_identity': plan.get('viewer'), 'baseline_identity': plan.get('baseline'),
            **({'viewer_data_path': ctx.viewer_data_path}
               if getattr(ctx, 'viewer_data_path', None) else {}),
            **({'viewer_path_conflict': ctx.viewer_path_conflict}
               if getattr(ctx, 'viewer_path_conflict', None) else {}),
            'restoration': getattr(ctx, 'restoration', {'status': 'pending'}),
            'execution_block': getattr(ctx, 'execution_block', None),
            **({'environment_outages': ctx.environment_outages}
               if getattr(ctx, 'environment_outages', None) else {}),
            **({'stage_trips': ctx.stage_trips} if getattr(ctx, 'stage_trips', None) else {}),
            **({'user_stop': ctx.user_stop} if getattr(ctx, 'user_stop', None) else {}),
            **({'run_scope': ctx.run_scope} if getattr(ctx, 'run_scope', None) else {}),
            **({'selection': ctx.selection} if getattr(ctx, 'selection', None) else {}),
            'performance': (ctx.performance_recorder.snapshot()
                            if hasattr(ctx, 'performance_recorder') else []),
            **getattr(ctx, 'execution_error', {})}


def _report_meta(ctx, results):
    """HTML 리포트에 실을 부가 정보를 모은다.

    실패해도 리포트 생성 자체는 살린다 — 대신 **조용히 넘기지 않고** 이유를
    출력한다(체크리스트 기록이 죽은 코드였던 2026-08-18 사례와 같은 처리).
    """
    meta = {"command": _command_line(), **_source_identity_meta(ctx), **_execution_meta(ctx),
            **_tc_report_meta(ctx, "basic")}
    try:
        from core import sysinfo
        try:
            with open(os.path.join(getattr(ctx, "resource_root", ctx.root), "automation_scope.json"),
                      encoding="utf-8") as f:
                scope_rows = json.load(f)
            meta["scope"] = {x["tc_id"]: {"level": x.get("level"),
                                          "reason": x.get("reason")}
                             for x in scope_rows}
            # 리포트 앞머리의 "자동화 커버리지 총괄" 섹션 데이터.
            # 기준 체크리스트 TC(= SUPPORT 가 아닌 항목)만 싣는다 — 자동화 보조
            # 항목(환경 복원 / DICOM 등록 / 3D 촬영 보조)은 개정본 TC 가 아니다.
            meta["coverage"] = [
                {"tc_id": x["tc_id"], "title": x.get("title"),
                 "level": x.get("level"),
                 "category": (x.get("coverage") or {}).get("category"),
                 "gap": (x.get("coverage") or {}).get("gap"),
                 "unblock": (x.get("coverage") or {}).get("unblock")}
                for x in scope_rows
                if x.get("level") != "SUPPORT" and x.get("coverage")
                and x.get("checklist") != "windows_update"]
        except Exception as exc:                       # noqa: BLE001
            print(f"  report-meta: automation_scope.json 읽기 실패 — {exc}")
        xipl_cfg = ctx.cfg.get("xipl") or {}
        viewer_exe = ctx.cfg["viewer"]["exe"]
        # PC/OS 실측 정보. 2026-08-21 사용자 요청으로 `TC_Basic_Install_02` 의
        # "OS 정보 (참고)" MANUAL 항목을 없애고 **여기**에 싣는다. 지원 OS Build
        # 기준이 문서상 확정되지 않아 확인 항목으로 두면 영구 MANUAL 이 되는데,
        # 정작 필요한 것은 "어떤 PC 에서 돌렸는가" 라는 기록이기 때문이다.
        try:
            pc = sysinfo.pc_info()
        except Exception as exc:                       # noqa: BLE001
            print(f"  report-meta: PC 정보 수집 실패 — {exc}")
            pc = {}
        env = {
            "수행 일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "호스트": pc.get("host") or platform.node(),
            "실행 계정": pc.get("user"),
            "PC 제조사·모델": " ".join(x for x in (pc.get("manufacturer"),
                                                pc.get("model")) if x),
            "CPU": (f"{pc.get('cpu')} ({pc.get('cpu_cores')}C/"
                    f"{pc.get('cpu_threads')}T)" if pc.get("cpu") else None),
            "메모리": f"{pc.get('ram_gb')} GB" if pc.get("ram_gb") else None,
            "GPU": pc.get("gpu"),
            "BIOS": pc.get("bios"),
            "OS": (f"{pc.get('os_caption')} {pc.get('os_version')} "
                   f"(Build {pc.get('os_build')}, {pc.get('os_arch')})"
                   if pc.get("os_caption") else
                   f"{platform.system()} {platform.release()} "
                   f"(build {platform.version()})"),
            "OS 설치일 / 최근 부팅": " / ".join(
                x for x in (pc.get("os_install"), pc.get("last_boot")) if x),
            "Python": platform.python_version(),
            "Primary display": _display_summary(ctx),
            "관리자 권한(High Integrity)": sysinfo.is_elevated(),
            "Viewer 실행 파일": viewer_exe,
            "Viewer 버전": _file_version(viewer_exe),
            "data_dir": ctx.cfg.get("data_dir"),
            "SQL Server": ctx.cfg.get("sql_server"),
            "XIPL Studio": xipl_cfg.get("studio_exe"),
            "XIPL Parameter": xipl_cfg.get("parameter_dir"),
            "Tesseract": _tesseract_version(xipl_cfg.get("tesseract_exe")),
            "기준 체크리스트": meta["checklist_basis"]["file"],
            "설정 파일": ctx.config_path,
            # 제품 로그. 판정 근거로 로그를 인용한 단계(파라미터 적용 등)를
            # 리포트만 보고 되짚을 수 있게 경로를 함께 남긴다.
            "Viewer 로그": _viewer_log_path(ctx),
            "증거 폴더": ctx.evidence_root,
        }
        meta["env"] = {k: v for k, v in env.items() if v not in (None, "")}
    except Exception as exc:                           # noqa: BLE001
        print(f"  report-meta: 수집 실패 — {exc}")
    return meta


def _tc_report_meta(ctx, kind):
    from core import tc_basis, tc_modules
    basis = tc_basis.capture(ctx, kind)
    return {**tc_basis.report_meta(basis), "modules": tc_modules.as_map(trace=basis["trace"])}


def _evidence_command(args):
    from pathlib import Path
    from types import SimpleNamespace
    from bellalunauto.resources import bundled_config
    from core import evidence_evaluation, tc_basis

    config = Path(args.config).resolve()
    resources = Path(os.environ.get("BELLALUN_RESOURCE_DIR") or Path(__file__).resolve().parent)
    try:
        cfg = json.loads(config.read_text(encoding="utf-8-sig")) if config.is_file() else {}
        ctx = SimpleNamespace(cfg=bundled_config(cfg, resources), resource_root=resources,
                              root=os.environ.get("BELLALUN_WORKSPACE") or config.parent)
        basis = tc_basis.resolve(ctx, args.kind)
        if args.claim:
            reference = evidence_evaluation.reference(basis, args.tc, args.report)
            result = evidence_evaluation.grade(reference, json.loads(
                Path(args.claim).read_text(encoding="utf-8-sig")))
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["passed"] else 2
        tc = tc_basis.report_meta(basis)["tc_basis"].get(args.tc)
        print(json.dumps({"source": basis["source"], "tc_id": args.tc, "basis": tc,
                          "checklist_row": basis["rows"].get(args.tc)}, ensure_ascii=False))
        return 0 if tc else 2
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 2


def _display_summary(ctx):
    try:
        from core.display import screen_size, system_dpi
        w, h = screen_size()
        return f"{w}x{h} @ {system_dpi()}DPI"
    except Exception:                                  # noqa: BLE001
        d = ctx.cfg.get("display") or {}
        return f"{d.get('width')}x{d.get('height')} @ {d.get('expected_dpi')}DPI (설정값)"


def _viewer_log_path(ctx):
    """오늘자 Viewer 로그 경로. 없으면 None.

    경로 규칙은 `tests/xipl_flows._viewer_log_mark` 와 같다
    (`<data_dir>\\Log\\Viewer\\YYYY_MM_DD.log`).
    """
    path = os.path.join(ctx.cfg["data_dir"], "Log", "Viewer",
                        datetime.now().strftime("%Y_%m_%d.log"))
    return path if os.path.exists(path) else None


def _file_version(path):
    """실행 파일의 파일 버전. 못 읽으면 None (추측하지 않는다)."""
    if not path or not os.path.exists(path):
        return None
    from core import sysinfo
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-Item -LiteralPath {sysinfo.ps_literal(path)})"
             ".VersionInfo.FileVersion"],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return out.stdout.decode("utf-8", "replace").strip() or None
    except Exception:                                  # noqa: BLE001
        return None


def _tesseract_version(exe):
    if not exe or not os.path.exists(exe):
        return None
    try:
        out = subprocess.run([exe, "--version"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        first = (out.stdout or out.stderr).decode("utf-8", "replace").splitlines()
        return f"{first[0].strip()} ({exe})" if first else exe
    except Exception:                                  # noqa: BLE001
        return exe


#: `finish()` 가 마지막으로 생성한 리포트 경로. 완료 배너가 HTML 경로를 싣는 데
#: 쓴다(`finish()` 는 종료 코드만 돌려주므로 경로를 여기 남긴다).
LAST_REPORT_PATHS = {}


def _stage_causes(ctx, tc_id, started, log_path, log_offset):
    try:
        from core import failure_evidence
        current_log = _viewer_log_path(ctx)
        if not current_log:
            return []
        with open(current_log, 'rb') as stream:
            if current_log == log_path and os.path.getsize(current_log) >= log_offset:
                stream.seek(log_offset)
            raw = stream.read(2 * 1024 * 1024)
        text, encoding = failure_evidence.decode_log_bytes(raw)
        window = {'path': current_log, 'found': True, 'encoding': encoding,
                  'error': None, 'lines': text.splitlines(),
                  'window': [datetime.fromtimestamp(int(started)).isoformat(),
                             datetime.fromtimestamp(time.time() + 1).isoformat()]}
        return failure_evidence.log_cause_evidence(window, tc_id=tc_id)
    except (OSError, AttributeError, KeyError, ValueError):
        return []


def _drain_flow_timings():
    """`core.flows`가 모은 진단 시간. 가져오지 못해도 TC 실행을 막지 않는다."""
    try:
        from core import flows
        return flows.drain_timings()
    except Exception:                                  # noqa: BLE001
        return []


def _record_environment(ctx, tc_id, phase, status):
    """REQ-VERDICT-005: 환경 점검 기록을 결과 meta(`environment_outages`)에 남긴다."""
    outages = getattr(ctx, 'environment_outages', None)
    if outages is None:
        outages = []
        ctx.environment_outages = outages
    outages.append({'tc_id': tc_id, 'phase': phase, 'status': status})


def _environment_precheck(ctx, tc_id, title):
    """앞에서 안 된 환경이 필요한 TC면 다시 점검한다. 아직 안 되면 실행하지 않고 BLOCKED 결과를 돌려준다."""
    from core import env_health
    need = set(env_health.required(tc_id))
    known = set(getattr(ctx, 'environment_down', set()) or set())
    if not need & known:
        return None
    status = env_health.check(getattr(ctx, 'cfg', {}), sorted(need))
    _record_environment(ctx, tc_id, 'before', status)
    down = env_health.down_of(status)
    ctx.environment_down = (known - set(status)) | set(down)
    if not down:
        print(f"  [env] {tc_id}: 시험 환경이 다시 응답해 평소대로 실행합니다.")
        return None
    cause, _ = env_health.describe(down)
    print(f"  [env] {tc_id}: {cause} — 실행하지 않고 BLOCKED 로 기록합니다.")
    return env_health.blocked_result(tc_id, title, down)


def _environment_recheck(ctx, tc_id, rows):
    """FAIL 이 나온 TC의 필요한 환경을 바로 다시 점검한다. 안 되면 FAIL 을 BLOCKED 로 바꾼다."""
    from core import env_health
    need = env_health.required(tc_id)
    failed = [r for r in rows if getattr(r, 'verdict', None) == 'FAIL']
    if not need or not failed:
        return
    status = env_health.check(getattr(ctx, 'cfg', {}), need)
    _record_environment(ctx, tc_id, 'after_fail', status)
    down = env_health.down_of(status)
    if not down:
        return
    ctx.environment_down = set(getattr(ctx, 'environment_down', set()) or set()) | set(down)
    changed = sum(env_health.reclassify(result, down) for result in failed)
    cause, _ = env_health.describe(down)
    print(f"  [env] {tc_id}: {cause} — FAIL {changed}건을 BLOCKED 로 바꿨습니다.")


def guarded(fn, ctx, tc_id, title):
    """시험 환경 재점검(REQ-VERDICT-005)을 앞뒤에 두고 TC 하나를 실행한다."""
    blocked = _environment_precheck(ctx, tc_id, title)
    if blocked is not None:
        return [blocked]
    rows = _guarded_run(fn, ctx, tc_id, title)
    _environment_recheck(ctx, tc_id, rows)
    return rows


def _guarded_run(fn, ctx, tc_id, title):
    """개별 TC 예외를 기록하고, 입력 안전성이 깨졌으면 후속 TC를 차단한다.

    대부분의 TC 모듈은 스스로 `try/except` 로 감싸 `TCResult.abort()` 를 남긴다.
    그런데 감싸지 않은 진입점이 있었다 — 2026-08-24 정적 감사에서
    `tests/install.py` 의 `install_01`/`install_02` 가 `except` 없이 설정·시스템을
    읽는 것을 확인했다. 그 둘은 **회귀의 첫 단계**라 여기서 죽으면 나머지 25개
    TC 가 아예 수행되지 않는다.

    개별 파일을 하나씩 고치는 대신 **호출 지점에서 한 번에** 막는다. 새 TC 를
    붙이는 사람이 `except` 를 잊어도 일반 예외는 다음 TC로 진행한다.
    입력 대상의 포커스를 보장하지 못한 ForegroundError는 전체 입력을 멈춘다.

    반환: `TCResult` 리스트(진입 함수가 단일 객체를 주면 감싸 준다).
    """
    from core.result import TCResult, observe_aborts

    def block_foreground(errors, causes, origin_tc_id=tc_id):
        from core.ui import ForegroundError
        for error in errors:
            if isinstance(error, ForegroundError):
                if not getattr(ctx, 'execution_block', None):
                    ctx.execution_block = {
                        'tc_id': origin_tc_id, 'causes': causes,
                        'automation_exception': type(error).__name__,
                        'reason': '입력 대상의 포커스를 보장하지 못해 후속 TC 입력을 중단합니다.'}
                elif causes:
                    ctx.execution_block['causes'] = causes
                ctx.execution_incomplete = True
                return True
        return False

    started = time.time()
    _drain_flow_timings()  # 앞 TC 밖에서 쌓인 진단 시간은 이 TC에 붙이지 않는다.
    log_path, log_offset = None, 0
    try:
        log_path = _viewer_log_path(ctx)
        log_offset = os.path.getsize(log_path) if log_path else 0
    except (OSError, AttributeError, KeyError):
        pass
    try:
        with observe_aborts(lambda result, error: block_foreground(
                [error], [], origin_tc_id=result.tc_id)):
            out = fn(ctx)
    except Exception as exc:                           # noqa: BLE001
        import traceback
        r = TCResult(tc_id, title)
        causes = _stage_causes(ctx, tc_id, started, log_path, log_offset)
        if causes:
            r.blocked(0, f'{tc_id} 실행 중 제품/환경 경고 관찰',
                      '같은 실행 구간에서 제품 경고와 자동화 예외가 관찰됐습니다. 원인 귀속은 미확정입니다.')
            r.cause_evidence = causes
            if not getattr(ctx, 'execution_block', None):
                ctx.execution_block = {'tc_id': tc_id, 'causes': causes,
                                       'automation_exception': type(exc).__name__}
            else:
                ctx.execution_block['causes'] = causes
            ctx.execution_incomplete = True
            return [r]
        input_blocked = block_foreground([exc], causes) or bool(getattr(ctx, 'execution_block', None))
        action = '후속 TC 입력을 중단합니다' if input_blocked else '다음 TC 로 계속합니다'
        r.abort(0, f"{tc_id} 진입", exc,
                note="이 TC 의 진입 함수가 예외를 던졌다(모듈 자체 예외처리가 "
                     f"없거나 그보다 앞에서 발생). {action}. "
                     "남은 Step 은 미수행(FAIL)으로 채워진다.\n"
                     + traceback.format_exc(limit=8))
        print(f"  [guard] {tc_id} 예외로 중단 — {action}: "
              f"{type(exc).__name__}: {exc}")
        r.timings.extend(_drain_flow_timings())
        return [r]
    if out is None:
        _drain_flow_timings()
        return []
    rows = list(out) if isinstance(out, (list, tuple)) else [out]
    # Viewer 시작 판단·Setting 대기 합계(REQ-SPEEDUP-008)를 이 단계의 첫 결과에 붙인다.
    if rows and isinstance(getattr(rows[0], 'timings', None), list):
        rows[0].timings.extend(_drain_flow_timings())
    failed = [r for r in rows if getattr(r, 'verdict', None) in {'FAIL', 'BLOCKED'}]
    if failed:
        causes = _stage_causes(ctx, tc_id, started, log_path, log_offset)
        if causes:
            from core.failure_evidence import link_cause_evidence
            for result in failed:
                link_cause_evidence(result, causes)
            if not getattr(ctx, 'execution_block', None):
                ctx.execution_block = {'tc_id': tc_id, 'causes': causes}
            else:
                ctx.execution_block['causes'] = causes
            ctx.execution_incomplete = True
        block_foreground([error for result in failed
                          for error in getattr(result, '_abort_exceptions', [])], causes)
    return rows


def _checklist_step_count(text):
    """Step Description 원문에서 마지막 단계 번호."""
    numbers = [int(n) for n in re.findall(r"^\s*(\d+)\.", text or "", re.M)]
    return max(numbers) if numbers else 0


def pad_aborted_steps(ctx, results):
    """**중단된 TC 의 남은 Step 을 BLOCKED(미수행)로 채운다.**

    REQ-VERDICT-004(사용자 승인 2026-11-24): 앞 Step 실패로 수행하지 않은 Step 은
    제품 판정이 아니므로 BLOCKED 다. TC 판정은 앞선 FAIL 때문에 FAIL 그대로다.
    1.0.0.007 까지는 이 행을 FAIL 로 기록했다(`core.result.is_padded`가 둘 다 읽는다).

    2026-08-24 사용자 요청: "step 처리 중에 다른 버그가 발견되서 문제가 있을 수
    있자나, 이후 step 은 fail 처리하고 다음 tc 를 수행해 주면 좋겠다."

    예전에는 TC 가 중간에 죽으면 남은 Step 이 리포트에 **아예 나오지 않았다.**
    그래서 "3단계까지 갔는가, 8단계까지 갔는가"를 리포트만 보고 알 수 없었다.

    **`aborted` 가 True 인 TC 만** 채운다. 단순히 "FAIL 이 있다"로 판단하면
    정상 수행한 TC 까지 오염된다 — `TC_XIPL_compatibility_03` 은 Step 3·5 를
    별도 판정으로 내지 않으므로(다른 단계 판정에 포함) 없는 FAIL 이 생긴다.

    단계 수는 **기준 체크리스트**에서 읽는다(`AGENTS.md` 0절). 자동화가 임의로
    정하지 않는다.
    """
    from core import tc_basis
    from core.result import BLOCKED
    rows = tc_basis.capture(ctx, "basic")["rows"]
    if not rows:
        return 0
    added = 0
    for result in results:
        if not getattr(result, "aborted", False):
            continue
        row = rows.get(result.tc_id)
        total = _checklist_step_count((row or {}).get("steps"))
        if not total:
            continue
        done = {int(c.step) for c in result.checks if c.step}
        missing = [step for step in range(1, total + 1) if step not in done]
        # 중단 기록에는 자동화가 수행 중이던 기준 Step 을 따로 남긴다(REQ-REPORT-001).
        # Step 은 순서대로 기록되므로 첫 미기록 Step 이 중단 위치다. 판정 Step 은 그대로 둔다.
        for check in result.checks:
            if getattr(check, "interrupted", False) and check.interrupted_step is None:
                check.interrupted_step = missing[0] if missing else None
        for step in range(1, total + 1):
            if step in done:
                continue
            result.add(step, f"Step {step} 미수행", BLOCKED, stop=False,
                       expected="기준 체크리스트 Step Description 의 해당 단계 수행",
                       actual="수행하지 않음(앞선 단계에서 TC 가 중단됨)",
                       note="**제품 결함 판정이 아니다.** 이 TC 가 앞선 단계에서 "
                            "중단되어 수행되지 못한 단계다. 원인은 같은 TC 의 "
                            "앞선 FAIL 을 본다.\n"
                            "해제 조건: 앞선 실패 원인을 해결한 뒤 이 TC 를 다시 실행한다.")
            added += 1
    if added:
        print(f"  aborted-steps: 중단된 TC 의 미수행 Step {added}건을 "
              f"BLOCKED 로 기록했습니다.")
    return added


def shutdown_viewer(reason="회귀 종료"):
    """제품을 **안전하게** 종료한다. 열린 검사는 Suspend 로 보존한다.

    2026-08-24 사용자 요청: "회귀가 끝나면 뷰어가 종료된 다음에 결과가 출력되도록".
    결과 출력보다 **먼저** 부른다 — 리포트를 읽는 동안 제품이 화면을 점유하지
    않게 한다.

    0장 검사에서 `Close`(501) 는 Discard 다. 데이터를 잃지 않는 Suspend(502) 를
    쓴다(`flows.cold_start` 와 같은 판단).
    """
    detail = {"reason": reason}
    try:
        from core import flows
        from core.ui import ViewerUi
        ui = ViewerUi()
        if not ui.pid:
            detail["state"] = "이미 종료됨"
            return detail
        detail["pid"] = ui.pid
        try:
            if [c for c in ui.by_id(flows.EXAMINE["close"]) if c.visible]:
                flows.close_examine(ui, option="suspend", wait=8)
                detail["examine"] = "Suspend 로 보존 후 종료"
        except Exception as exc:                       # noqa: BLE001
            detail["examine"] = f"검사 종료 시도 실패(계속 진행): {exc}"
        flows._kill_viewer(ui.pid)
        time.sleep(3)
        detail["state"] = "종료됨" if not ViewerUi().pid else "종료되지 않음"
    except Exception as exc:                           # noqa: BLE001
        detail["state"] = f"종료 시도 실패: {exc}"
    return detail


def regression_label(ctx):
    """`run-regression` 완료 표시 범위. 선택 실행은 전체 회귀로 적지 않는다(REQ-SPEEDUP-002)."""
    return "선택 실행" if getattr(ctx, "run_scope", None) == "selected" else "전체 회귀"


def announce_done(results, elapsed_minutes, paths, *, label='전체 회귀'):
    """전체 회귀 완료를 터미널에 **눈에 띄게** 알린다.

    2026-08-24 사용자 요청. 긴 실행을 켜 두고 다른 일을 하다가 돌아왔을 때
    "끝났는지"를 스크롤하지 않고 알 수 있어야 한다. 콘솔 벨(`\\a`)도 함께 낸다.
    """
    from core.result import BLOCKED, FAIL, MANUAL, PASS, SKIP
    tc = {}
    checks = {}
    for r in results:
        tc[r.verdict] = tc.get(r.verdict, 0) + 1
        for c in r.checks:
            checks[c.status] = checks.get(c.status, 0) + 1
    order = (PASS, FAIL, MANUAL, SKIP, BLOCKED)
    line = " / ".join(f"{k} {tc.get(k, 0)}" for k in order)
    sub = " / ".join(f"{k} {checks.get(k, 0)}" for k in order)
    bar = "=" * 74
    print()
    print(bar)
    print(f"  {label} 완료  —  {datetime.now():%Y-%m-%d %H:%M:%S}"
          f"  ({elapsed_minutes:.1f}분)")
    print(bar)
    print(f"  TC {len(results)}건   : {line}")
    print(f"  검증 {sum(checks.values())}개 : {sub}")
    fails = [(r.tc_id, c.step, c.title) for r in results for c in r.checks
             if c.status == FAIL]
    if fails:
        print(f"  FAIL {len(fails)}건:")
        for tc_id, step, title in fails[:12]:
            print(f"    - {tc_id}  Step {step}  {title}")
        if len(fails) > 12:
            print(f"    ... 외 {len(fails) - 12}건 (리포트 참고)")
    else:
        print("  FAIL 없음")
    if paths.get("html"):
        print(f"  리포트: {paths['html']}")
    print(bar)
    try:
        sys.stdout.write("\a")
        sys.stdout.flush()
    except Exception:                                  # noqa: BLE001
        pass
    if os.environ.get("BELLALUN_EXTERNAL_GUARD") != "1":
        try:
            from core import automation_health
            automation_health.notify_windows(
                f"Bellalun {label} 완료",
                f"TC {len(results)}건 · {line} · {elapsed_minutes:.1f}분",
                "warning" if tc.get(FAIL, 0) else "info")
        except Exception as exc:                       # noqa: BLE001
            # 알림은 보조 장치다. 리포트 생성과 회귀 판정을 절대 가리지 않는다.
            print(f"  windows-notification: 표시 실패 — {exc}")


def recover_viewer_after_termination(ctx, tc_id, produced, started):
    """TC 중 Viewer가 사라졌으면 원인을 기록하고 다음 TC용으로 재기동한다.

    WER 덤프가 있으면 실제 크래시로, 없으면 원인 불명 종료로 구분한다. 단순히
    PID가 없다는 이유만으로 제품 크래시라고 단정하지 않는다.
    """
    if not produced:
        return None
    # 이 TC들은 정상적으로 끝났다면 다음 TC가 재사용할 Viewer가 살아 있어야 한다.
    expected = (tc_id.startswith("TC_Basic_WorkFlow_")
                and tc_id != "TC_Basic_WorkFlow_16") or (
                    tc_id == "TC_XIPL_compatibility")
    if not expected:
        return None
    from core.ui import ViewerUi
    if ViewerUi().pid:
        return None
    from core import automation_health, flows
    from core.result import FAIL, PASS
    info = automation_health.process_exit_message("VIEWER", started)
    target = produced[0]
    try:
        from core import failure_evidence
        evidence_path, _payload = failure_evidence.collect_failure_evidence(
            os.path.join(ctx.evidence_root, "failure"), tc_id=tc_id, reason=info.get("message"),
            event_time=time.time(), viewer_pid=None, log_path=_viewer_log_path(ctx),
            crash_since=started, result=target)
        if evidence_path:
            info = dict(info, failure_evidence=evidence_path)
            target.attach(evidence_path)
    except Exception as exc:                           # noqa: BLE001
        print(f"  failure-evidence: 기록 실패 — {exc}")
    target.cleanup(
        0, "회귀 중 Viewer 비정상 종료 감지", FAIL,
        expected="TC 수행 중 Viewer 프로세스 유지",
        actual=info,
        note=("WER 덤프로 실제 크래시를 확인했다."
              if info["kind"] == "crash" else
              "프로세스 소멸은 확인했지만 새 WER 덤프가 없어 크래시로 단정하지 "
              "않는다. 어느 경우든 이 TC 이후의 화면 판정은 신뢰할 수 없어 "
              "FAIL로 남기고 다음 TC를 위해 재기동한다."))
    try:
        ui, startup = flows.cold_start(ctx.cfg, ctx.db, force_restart=True)
        ready = flows.ensure_patient_screen(ui)
        target.cleanup(
            0, "Viewer 종료 후 다음 TC용 자동 복구", PASS if ready else FAIL,
            expected="재기동·로그인 후 Patient 화면", actual=startup)
    except Exception as exc:                           # noqa: BLE001
        target.cleanup(
            0, "Viewer 종료 후 다음 TC용 자동 복구", FAIL,
            expected="재기동·로그인 후 Patient 화면",
            actual=f"{type(exc).__name__}: {exc}")
    automation_health.notify_windows(
        "Bellalun Viewer 종료 감지", f"{tc_id}: {info['message']}", "error", 12)
    return info


def finish(ctx, results):
    completed = datetime.now()
    pad_aborted_steps(ctx, results)
    for index, result in enumerate(results):
        next_started = (results[index + 1].started
                        if index + 1 < len(results) else completed)
        result.finalize(next_started)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    paths = write_reports(results, ctx.reports_root, stamp,
                          meta=_report_meta(ctx, results))
    LAST_REPORT_PATHS.clear()
    LAST_REPORT_PATHS.update(paths)

    # 체크리스트 xlsx에 TC별 판정을 기록한다(원본은 건드리지 않고 사본 생성).
    # 이 호출이 없어서 `core/checklist.py`가 죽은 코드였고, README가 "체크리스트
    # xlsx 결과 기록"을 하고 있다고 적어둔 것과 달리 2026-08-10 이후 파일이
    # 생성되지 않았다(2026-08-18 확인). 실패해도 리포트 생성 자체는 살린다 —
    # 대신 **조용히 넘기지 않고** 이유를 출력한다.
    try:
        from core import checklist, tc_basis
        basis = tc_basis.capture(ctx, "basic")
        if "data" not in basis:
            print(f"  checklist: 기록 보류 — {basis['source']['reason']}")
        else:
            out = os.path.join(ctx.reports_root,
                               f"Checklist_Result_{stamp}.xlsx")
            info = checklist.write_results(basis["path"], results, out_path=out,
                                           sheet_name=basis["source"]["sheet"], source_bytes=basis["data"],
                                           report_path=paths.get("html"))
            paths["checklist"] = info["path"]
    except Exception as exc:
        print(f"  checklist: 기록 실패 — {exc}")

    for r in results:
        print(f"[{r.verdict}] {r.tc_id} - {r.title}")
        for c in r.checks:
            print(f"  [{c.status}] Step {c.step} {c.title}: {c.actual}")
    print("Reports:")
    for k, v in paths.items():
        print(f"  {k}: {v}")
    return 1 if any(r.verdict == "FAIL" for r in results) else 0


def _probe_preset3d(ctx):
    r"""`Setting > Procedure > Preset` 의 컨트롤을 **조회 전용**으로 실측한다.

    TC 가 아니다. 리포트를 쓰지 않고 화면에 목록만 출력한다.

    ## 왜 필요한가

    2D Preset 목록·추가·삭제 컨트롤만 실측돼 있다(`flows.PRESET_2D_LIST` = 2554 /
    `PRESET_2D_ADD` = 2548 / `PRESET_2D_DELETE` = 2549). **3D-N / 3D-W 목록의
    ID 는 아직 실측되지 않았다.** 그래서 `TC_XIPL_compatibility_07` 은 3D Preset
    행을 편집하지 않고 `Setting > Procedure > General` 의 모드별 Default 만
    조작한다(`automation_scope.json` 의 `coverage.gap` 참고).

    번호가 이어질 것이라고 **추측하지 않는다**(AGENTS.md 3·5절). 이 명령으로
    한 번 실측해 두면 다음 회차에 "새 3D Preset 을 추가하면 그 시점 Default
    파라미터를 물려받는가"(Service Manual) 까지 자동 판정할 수 있다.

    ## 안전

    누르는 것은 이미 검증된 레일 컨트롤(`open_procedure_setting`)뿐이고 목록·
    버튼은 **읽기만 한다.** Update 를 누르지 않으므로 설정이 바뀌지 않는다.
    다만 Hospital Code 화면처럼 "누르지 않아도 즉시 저장되는" 화면이 있었으므로
    (AGENTS.md 3절) 전후로 `PROCEDURE_COMMON` 과 `VIEW_POSITION_PRESET` 행 수를
    찍어 대조해 출력한다.
    """
    from core import flows, setting_values
    from core.ui import ViewerUi

    def snapshot():
        return {
            "PROCEDURE_COMMON": ctx.db.one(
                "PROCEDURE", "SELECT DefaultImgProcess,DefaultReconNarrow,"
                             "DefaultReconWide FROM PROCEDURE_COMMON"),
            "VIEW_POSITION_PRESET": {
                int(row["Type"]): int(row["n"]) for row in ctx.db.query(
                    "PROCEDURE", "SELECT Type,COUNT(*) AS n "
                                 "FROM VIEW_POSITION_PRESET GROUP BY Type")},
        }

    before = snapshot()
    cfg = ctx.cfg["viewer"]
    ui = ViewerUi()
    ui.ensure_ready(cfg["exe"], cfg["login"]["id"], cfg["login"]["password"])
    flows.ensure_patient_screen(ui)
    rail = flows.open_procedure_setting(ui, "preset")
    controls = ui.controls(max_depth=8)
    pane = setting_values.content_pane(ui, rail, controls=controls)
    print(f"콘텐츠 패널 rect = {pane}")
    print(f"{'ctrl_id':>8}  {'class':<28} {'rect(패널 상대)':<28} text")
    rows = []
    for c in controls:
        if not c.visible:
            continue
        left, top, right, bottom = c.rect
        if left < pane[0] or top < pane[1] or right > pane[2] or bottom > pane[3]:
            continue
        if right - left < 8 or bottom - top < 8:
            continue
        rows.append((top, left, c))
    for _, _, c in sorted(rows, key=lambda row: (row[0], row[1])):
        left, top, right, bottom = c.rect
        rel = (left - pane[0], top - pane[1], right - pane[0], bottom - pane[1])
        print(f"{c.ctrl_id:>8}  {c.cls:<28} {str(rel):<28} {c.text!r}")
    shot = os.path.join(ctx.evidence_root, "Probe", "preset3d_page.png")
    os.makedirs(os.path.dirname(shot), exist_ok=True)
    from core import screen
    screen.grab(pane, path=shot)
    print(f"화면 캡처: {shot}")
    after = snapshot()
    print(f"DB 전: {before}")
    print(f"DB 후: {after}")
    print("DB 변화 없음" if before == after else "*** DB 가 바뀌었다 — 확인 필요 ***")
    return 0


# ---------------------------------------------------------------------
# Windows Update 호환성 검증 체크리스트(`run-winupdate`)
#
# **신규 TC를 만들지 않는다.** 이미 검증된 기본기능/XIPL 자동화를 재사용하고,
# 그 결과를 WU 체크리스트로 매핑하는 얇은 계층이다(`tests/winupdate.py`).
# 두 진입점(전용 체인 / `--from-regression`)이 `winupdate.build_wu_results()`
# 하나를 공유한다 — 매핑 로직을 복제하지 않는다.
# ---------------------------------------------------------------------

WINUPDATE_CHECKLIST_NAME = "Windows Update 호환성 검증 Checklist_Bellalun Viewer_R-25-782.xlsx"


def _winupdate_env(ctx):
    """WU 체크리스트 상단 1~4행(OS/OS Version/OS Build Version/Viewer Version)에 실을 실측값."""
    from core import sysinfo
    try:
        pc = sysinfo.pc_info()
        upd = sysinfo.os_update_info()
        caption = str(pc.get("os_caption") or "")
        os_label = ("Win11" if "Windows 11" in caption else
                    "Win10" if "Windows 10" in caption else caption)
        return {
            "os": os_label,
            "os_version": upd.get("display_version") or "",
            "os_build": upd.get("build_full") or str(pc.get("os_build") or ""),
            "viewer_version": sysinfo.file_version(ctx.cfg["viewer"]["exe"]) or "",
        }
    except Exception as exc:
        print(f"  winupdate-env: 실측 실패 — {exc}")
        return {}


def _finish_winupdate(ctx, wu_results, elapsed_minutes=0.0, source_note="",
                      *, execution_mode="live", chain_completed=False, extra_meta=None):
    """WU 판정을 xlsx(K열 삽입 + Issues 탭)와 JSON/CSV/HTML 리포트로 남긴다."""
    from core import tc_basis, winupdate_report
    for r in wu_results:
        r.finalize()
    env = dict(_winupdate_env(ctx))
    preflight = (extra_meta or {}).get("preflight") or {}
    if preflight.get("summary"):
        env.update(preflight["summary"])
    env["실행 방식"] = ("과거 결과 변환" if execution_mode == "historical" else
                         "소스 단독 시험" if execution_mode == "single" else
                         "실시간 제품 시험(TC 선택 실행)"
                         if getattr(ctx, "run_scope", None) == "selected" else
                         "실시간 제품 시험(기본+WU 결합 실행)"
                         if (extra_meta or {}).get("run_scope") == "combined" else "실시간 제품 시험")
    update_rows, update_meta = _wu_update_evidence(ctx, execution_mode)
    from tests.winupdate import usb_unverified
    usb_flags = [r.tc_id for r in wu_results if usb_unverified(r)]
    env["체인 완료"] = ("해당 없음" if execution_mode == "historical" else
                         "해당 없음(단독 실행)" if execution_mode == "single" else
                         "완료" if chain_completed else "조기 중단")
    if (extra_meta or {}).get("resumed"):
        reused = ", ".join((extra_meta or {}).get("reused_stages") or []) or "없음"
        env["재개"] = f"저장점에서 재개(재사용 단계: {reused})"
    trips = (extra_meta or {}).get("stage_trips") or {}
    if trips:
        env["단계 중단"] = "; ".join(f"{k}: {v.get('reason')}" for k, v in trips.items())
    if source_note:
        env["근거"] = source_note
    print(f"  실행 방식: {env['실행 방식']} / 체인 완료: {env['체인 완료']}")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    result_paths = {}
    basis = tc_basis.capture(ctx, "windows_update")
    if "data" not in basis:
        print(f"  winupdate: 체크리스트 기록 보류 — {basis['source']['reason']}")
    else:
        out = os.path.join(ctx.reports_root,
                           f"WindowsUpdate_Checklist_Result_{stamp}.xlsx")
        try:
            info = winupdate_report.write_results(basis["path"], wu_results, env=env, out_path=out,
                                                  sheet_name=basis["source"]["sheet"],
                                                  update_rows=update_rows, source_bytes=basis["data"],
                                                  report_path=os.path.join(ctx.reports_root,
                                                                           f"Result_WindowsUpdate_{stamp}.html"))
            result_paths["xlsx"] = info["path"]
            print(f"  winupdate xlsx: {info['path']} "
                  f"(기록 {len(info['written'])}건, 미매칭 {len(info['unmatched'])}건, "
                  f"issues {info['issues']}건)")
        except Exception as exc:
            print(f"  winupdate: xlsx 기록 실패 — {exc}")

    json_paths = write_reports(wu_results, ctx.reports_root, f"WindowsUpdate_{stamp}",
                              meta={"command": _command_line(), "env": env,
                                    **_source_identity_meta(ctx), **_execution_meta(ctx),
                                    "usb_unverified": usb_flags,
                                    "update_evidence": update_meta,
                                    "execution_mode": execution_mode,
                                    "chain_completed": bool(chain_completed),
                                    "report_title":
                                        "Bellalun Viewer Windows Update 호환성 검증 자동화 상세 리포트",
                                    "report_title_short":
                                        "Bellalun Viewer Windows Update 호환성 검증 자동화 결과",
                                    **{k: v for k, v in (extra_meta or {}).items()
                                       if k != "chain_completed"},
                                    **_tc_report_meta(ctx, "windows_update")})
    result_paths.update(json_paths)

    for r in wu_results:
        print(f"[{r.verdict}] {r.tc_id} - {r.title}")
        for c in r.checks:
            print(f"  [{c.status}] Step {c.step} {c.title}: {c.actual}")
    print("Reports:")
    for k, v in result_paths.items():
        print(f"  {k}: {v}")
    if source_note:
        print(f"  근거: {source_note}")
    label = ('단독 시험' if execution_mode == 'single' else
             '과거 결과 변환' if execution_mode == 'historical' else regression_label(ctx))
    announce_done(wu_results, elapsed_minutes, result_paths, label=label)
    return 1 if any(r.verdict == "FAIL" for r in wu_results) else 0


def _wu_update_evidence(ctx, execution_mode):
    """실시간 실행마다 OS 빌드·KB·마지막 업데이트 설치 시각을 기록하고 직전 기록과 비교한다.

    과거 결과 변환은 이 PC의 실행이 아니므로 기록하지 않는다(REQ-WU-005).
    반환: (업데이트 전후 표 행, 리포트 meta).
    """
    if execution_mode == "historical":
        return None, {"recorded": False, "reason": "과거 결과 변환은 기록하지 않음"}
    try:
        from core import update_evidence
        work_dir = os.path.join(ctx.root, "work")
        previous = update_evidence.load_last(work_dir)
        current = update_evidence.collect()
        update_evidence.save(current, work_dir)
        comparison = update_evidence.compare(previous, current)
        rows = update_evidence.report_rows(comparison)
        print("  업데이트 전후: " + ("첫 기록(기준 없음)" if comparison.get("first_record")
                                  else "변화 있음" if comparison.get("changed") else "변화 없음"))
        return rows[1:] if rows and tuple(rows[0]) == tuple(update_evidence.REPORT_HEADER) else rows, \
            {"recorded": True, **update_evidence.meta_summary(comparison)}
    except Exception as exc:                           # noqa: BLE001
        print(f"  업데이트 근거: 기록 실패 — {exc}")
        return None, {"recorded": False, "error": f"{type(exc).__name__}: {exc}"}


def _wu_preflight(ctx):
    """실시간 WU 체인 전 사전 점검과 검증된 환경 대조(REQ-WU-004). 조회만 한다."""
    from core import env_preflight
    from core.run_preparation import requires_usb_for
    result = env_preflight.run_preflight(ctx.cfg, ctx.root)
    if not requires_usb_for('run-winupdate', getattr(ctx, 'selection', None)):
        result["items"] = [item for item in result["items"] if item.get("key") != "usb_drive"]
    for item in result["items"]:
        # 제품 조작 명령은 실행 동안 작업표시줄을 스스로 자동 숨김으로 둔다(core.ui.taskbar_autohidden).
        if item.get("key") == "taskbar_autohide":
            item.update(level=env_preflight.OK, actual="자동화가 실행 동안 자동 숨김으로 관리",
                        hint="실행이 끝나면 원래 설정으로 되돌린다.")
    result["blocked"] = any(i["level"] == env_preflight.BLOCK and i["blocks_run"]
                            for i in result["items"])
    for line in env_preflight.format_lines(result):
        print(f"  {line}")
    return result


def _wu_screen_contract_stage(ctx):
    """로그인 직후 핵심 컨트롤 화면 계약 확인. 맞지 않으면 BLOCKED로 체인을 멈춘다."""
    from core import flows, screen_contract
    from core.result import TCResult, PASS
    r = TCResult("AUTOMATION_SCREEN_CONTRACT", "로그인 직후 핵심 컨트롤 화면 계약")
    r.stop_on_fail = False
    ui, _startup = flows.cold_start(ctx.cfg, ctx.db, force_restart=False)
    flows.ensure_patient_screen(ui)
    outcome = screen_contract.check(ui)
    if outcome["ok"]:
        r.add(0, "로그인 직후 핵심 컨트롤 표시", PASS,
              expected=list(outcome["checked"]), actual=outcome)
    else:
        r.blocked(0, "로그인 직후 핵심 컨트롤 표시",
                  screen_contract.describe(outcome) + "\n해제 조건: 설치된 Viewer 판과 "
                  "자동화가 아는 화면 구성이 같은지 확인한다.\n이 실행으로 말할 수 없는 것: "
                  "이후 모든 WU TC의 제품 동작.",
                  expected=list(outcome["checked"]), actual=outcome)
    return [r]


def _run_winupdate_from_regression(ctx, path):
    """이미 끝난 전체 회귀 JSON을 재실행 없이 WU 체크리스트로 변환한다."""
    import json as _json
    from tests import winupdate

    if not os.path.isfile(path):
        print(f"[run-winupdate] 회귀 결과 파일을 찾지 못했습니다: {path}")
        return 1
    with open(path, encoding="utf-8") as f:
        data = _json.load(f)
    lookup = winupdate.lookup_from_regression_json(data)
    wu_results = winupdate.build_wu_results(lookup)
    return _finish_winupdate(ctx, wu_results, source_note=f"--from-regression {path}",
                             execution_mode="historical", chain_completed=False)


def _run_wu09_single(ctx):
    from tests import winupdate
    from tests.workflow09 import run as run_export
    from core import flows
    lookup = winupdate.lookup_from_results(run_export(ctx))
    ui, _ = flows.cold_start(ctx.cfg, ctx.db, force_restart=True)
    usb = winupdate.run_usb_export_import(ctx, ui)
    result = winupdate._wu_09(lookup, usb)
    return _finish_winupdate(ctx, [result], source_note='WU09 소스 단독',
                             execution_mode='single', chain_completed=False)


def _prepare_wu_setting_ui(ctx, ui, usb_outcome):
    """USB 실패의 판정을 보존하고 WU_10의 화면만 독립적으로 복구한다."""
    if not isinstance(usb_outcome, dict):
        return ui
    imported = usb_outcome.get("import")
    cleanup = usb_outcome.get("cleanup") or {}
    recover = bool(usb_outcome.get("error")) or cleanup.get("ok") is False
    if usb_outcome.get("drive"):
        recover = recover or not isinstance(imported, dict)
        if isinstance(imported, dict):
            recover = recover or bool(imported.get("error")) or imported.get("closed") is not True
    if not recover:
        return ui
    from core import flows
    print("  [run-winupdate] USB 오류 화면을 재시작으로 정리한 뒤 WU_10을 수행합니다.")
    return flows.cold_start(ctx.cfg, ctx.db, force_restart=True)[0]


WU_PRECONDITIONS = {"AUTOMATION_ENVIRONMENT_RESET", "DICOM_Server_Setup",
                    "AUTOMATION_SCREEN_CONTRACT"}
WU_TAIL_STAGES = ("WU09_USB", "TC_WindowsUpdate_10")


def _wu_reset_stage(ctx):
    """WU 체인 첫 단계: 기준 DB 스냅샷 복원과 제품 서비스 재기동."""
    from core.dbreset import has_baseline, restore_baseline, baseline_state
    from core.result import TCResult, FAIL
    reset = TCResult("AUTOMATION_ENVIRONMENT_RESET", "WU 체인 전 기준 상태 복원")
    reset.stop_on_fail = False
    if has_baseline(ctx):
        try:
            outcome = restore_baseline(ctx)
            services = outcome.get("services") or {}
            down = {k: v for k, v in services.items() if v != "RUNNING"}
            reset.assert_true(
                0, "DATA/ACCOUNT/CONFIGURATION/PROCEDURE 기준 스냅샷 복원 및 "
                   "제품 서비스 재기동",
                not down, expected="restore 완료 + 제품 서비스 RUNNING",
                actual={"restore": "완료", "services": services})
        except Exception as exc:
            reset.add(0, "기준 스냅샷 복원", FAIL, actual=str(exc))
    else:
        reset.manual(0, "DB 기준 스냅샷 복원",
                     "기준 스냅샷(.bak)을 찾지 못해 복원을 건너뛰었습니다.",
                     expected="기준 스냅샷 존재", actual=baseline_state(ctx))
    return [reset]


def _basic_reset_stage(ctx):
    """기본 전체의 첫 단계: 기준 DB 복원·제품 서비스 재기동·XIPL `TEST_*` 재생성."""
    from core.dbreset import has_baseline, restore_baseline, baseline_state
    from core.result import TCResult, PASS, FAIL
    from core import viewer_processing as vp
    reset = TCResult("AUTOMATION_ENVIRONMENT_RESET", "회귀 테스트 전 기준 상태 복원")
    # 전제 준비는 첫 실패에서 멈추지 않는다 — DB 복원·서비스 기동·시험 파라미터
    # 재생성 중 **무엇이 안 됐는지 전부** 보여 줘야 진단이 된다. 대신 아래
    # 전제 게이트가 회귀 자체를 중단시킨다.
    reset.stop_on_fail = False
    if has_baseline(ctx):
        try:
            outcome = restore_baseline(ctx)
            # restore는 DB 단독 접속을 위해 제품 서비스를 내린다. 다시
            # RUNNING이 되지 않으면 이후 모든 TC가 Viewer 시작 단계에서
            # 연쇄 실패하므로, 여기서 잡아 원인을 명확히 남긴다
            # (2026-08-18 실측: 이 누락으로 8개 TC가 연쇄 FAIL).
            services = outcome.get("services") or {}
            down = {k: v for k, v in services.items() if v != "RUNNING"}
            reset.assert_true(
                0, "DATA/ACCOUNT/CONFIGURATION/PROCEDURE 기준 스냅샷 복원 "
                   "및 제품 서비스 재기동",
                not down,
                expected="restore 완료 + 제품 서비스 RUNNING",
                actual={"restore": "완료", "services": services},
                note="서비스가 내려간 채로 진행하면 첫 Viewer 시작에서 "
                     "메인 메뉴(2015)를 찾지 못해 회귀가 연쇄 실패한다.")
        except Exception as exc:
            reset.add(0, "DATA/ACCOUNT/CONFIGURATION/PROCEDURE 기준 스냅샷 복원",
                      FAIL, actual=str(exc))
    else:
        reset.manual(0, "DB 기준 스냅샷 복원",
                     "기준 스냅샷(.bak 4개)을 찾지 못해 복원을 건너뛰었습니다. "
                     "저장소 상위 폴더의 Baseline 폴더에 DATA/ACCOUNT/"
                     "CONFIGURATION/PROCEDURE.bak을 넣거나 "
                     "`python run.py snapshot-baseline`으로 생성하세요.",
                     expected="기준 스냅샷 존재", actual=baseline_state(ctx))

    # 회귀는 시험 파라미터도 기준 상태에서 시작해야 한다. 이전 실행이 남긴
    # TEST_* 파일(제품이 만든 .pi 잔재, 예전 이름 규칙 포함)을 전부 지우고
    # 제품 기본 파라미터에서 새로 복사한다. 개별 TC 실행은 이와 달리
    # 없는 것만 만들어 재사용한다(vp.ensure_parameter_copies).
    param_root = (ctx.cfg.get("xipl") or {}).get(
        "parameter_dir", r"C:\XIPL\PARAMETER")
    try:
        param_reset = vp.reset_parameter_copies(param_root)
        reset.add(0, "XIPL 시험 파라미터(TEST_*) 전체 삭제 후 재생성", PASS,
                  expected=list(vp.TEST_PARAMETER_FILES),
                  actual={"removed": param_reset["removed"],
                          "created": [os.path.basename(p)
                                      for p in param_reset["created"]]})
    except Exception as exc:
        reset.add(0, "XIPL 시험 파라미터(TEST_*) 전체 삭제 후 재생성", FAIL,
                  expected=list(vp.TEST_PARAMETER_FILES), actual=str(exc))

    # Storage SCP 수신 목록은 **더 이상 자동으로 지우지 않는다**
    # (2026-08-28 사용자 확정 — 2026-08-27 결정을 뒤집음). 이 서버는 여러 PC 가
    # 함께 쓰고 개별 스터디 삭제 API 가 없어 `DELETE /api/studies` 가 전체를
    # 지운다. TC 판정은 환자 필터(`core/send_verify.received`)로 이미 정확하므로
    # 초기화 없이도 틀리지 않는다.
    return [reset]


def _basic_chain_stages():
    """기본 전체 사슬 (함수, TC ID, 제목). 개정본 TC 행 순서다(`run-regression` 주석 참고)."""
    from tests.install import install_01, install_02
    from tests.workflow01 import run as run_workflow01
    from tests.workflow02 import run as run_workflow02
    from tests.workflow03 import run as run_overlay
    from tests.workflow04 import run as run_send
    from tests.workflow05 import run as run_3d
    from tests.workflow06 import run as run_all_images
    from tests.workflow07 import run as run_emergency
    from tests.workflow08 import run as run_film_print
    from tests.workflow09 import run as run_export
    from tests.workflow10 import run as run_hospital_code
    from tests.workflow11 import run as run_reject
    from tests.workflow12 import run as run_study_reject
    from tests.workflow13 import run as run_account
    from tests.workflow14 import run as run_setting_transfer
    from tests.workflow15 import run as run_presend
    from tests.workflow16 import run as run_kiosk
    from tests.xipl_flows import run_xipl
    return [
        (install_01, "TC_Basic_Install_01", "설치 버전 및 패키지 구성 확인"),
        (install_02, "TC_Basic_Install_02", "Viewer 실행 전 필수 환경 확인"),
        (setup_all, "DICOM_Server_Setup", "MWL/Storage/Print 서버 자동 등록 및 연결"),
        (run_workflow01, "TC_Basic_WorkFlow_01", "MWL 및 Local 검사 생성"),
        (run_workflow02, "TC_Basic_WorkFlow_02", "공통 2D/3D 검사 촬영 및 Tool 적용"),
        (run_overlay, "TC_Basic_WorkFlow_03", "Image Overlay 및 Print Overlay 설정"),
        (run_send, "TC_Basic_WorkFlow_04", "2D 수동 DICOM Send"),
        (run_3d, "TC_Basic_WorkFlow_05", "3D 수동 DICOM Send"),
        (run_all_images, "TC_Basic_WorkFlow_06", "All Images 및 Dose SR 전송"),
        (run_emergency, "TC_Basic_WorkFlow_07", "Emergency 검사 Auto Send"),
        (run_film_print, "TC_Basic_WorkFlow_08", "2D/3D Film Print"),
        (run_export, "TC_Basic_WorkFlow_09", "Normal 및 Anonymous Export"),
        (run_hospital_code, "TC_Basic_WorkFlow_10", "MWL Hospital Code와 Procedure 매핑"),
        (run_reject, "TC_Basic_WorkFlow_11", "Image Reject 및 Restore"),
        (run_study_reject, "TC_Basic_WorkFlow_12", "Study Reject 및 Restore"),
        (run_account, "TC_Basic_WorkFlow_13", "계정 추가·수정 및 로그인"),
        (run_setting_transfer, "TC_Basic_WorkFlow_14", "Setting Export 및 Import"),
        (run_presend, "TC_Basic_WorkFlow_15", "Pre-send Preview 표시 및 전송"),
        (run_kiosk, "TC_Basic_WorkFlow_16", "Kiosk 및 System Launcher"),
        (run_xipl, "TC_XIPL_compatibility", "XIPL 연동 01~07"),
    ]


def _selected_chain_stages(stages, selection):
    """선택 회귀(REQ-SPEEDUP-002): 기본 사슬에서 선택·smoke·전제·선행 단계만 같은 순서로 남긴다."""
    executed = set(selection["executed"])
    numbers = selection.get("xipl")
    selected = []
    for stage in stages:
        if stage[1] in executed:
            selected.append(stage)
        elif numbers and stage[1] in {"TC_XIPL_compatibility", "TC_XIPL_compatibility_subset"}:
            fn = _xipl_runner(numbers)
            selected.append((fn, stage[1], f"XIPL 연동 {', '.join(f'{n:02}' for n in numbers)}"))
    return selected


def _xipl_runner(numbers):
    from core.wu_chain import STAGE_OUTPUTS
    from tests.xipl_flows import _prepare, run_xipl_sequence

    def execute(ctx):
        if not {1, 2, 3, 6}.intersection(numbers):
            return run_xipl_sequence(ctx, None, numbers)
        try:
            session = _prepare(ctx)
        except Exception as exc:
            from core.result import TCResult
            rows = []
            for number in numbers:
                if getattr(ctx, "execution_block", None):
                    break
                if number in {1, 2, 3, 6}:
                    tc_id, title = STAGE_OUTPUTS["TC_XIPL_compatibility"][number - 1]
                    row = TCResult(tc_id, title)
                    row.abort(0, "Viewer 시험 데이터 준비(Procedure +, F8)", exc)
                    rows.append(row)
                else:
                    rows.extend(run_xipl_sequence(ctx, None, (number,)))
            return rows
        return run_xipl_sequence(ctx, session, numbers)

    return execute


def _selected_stage_results(produced, stage_id, selected):
    """선택 XIPL 감시자가 합성한 결과에서 선택 범위의 TC만 남긴다."""
    numbers = (selected or {}).get("xipl")
    if not numbers or stage_id not in {"TC_XIPL_compatibility", "TC_XIPL_compatibility_subset"}:
        return produced
    expected = {f"TC_XIPL_compatibility_{n:02}" for n in numbers}
    return [row for row in produced if not row.tc_id.startswith("TC_XIPL_compatibility_")
            or row.tc_id in expected]


def _regression_scope_skips(ctx, results, selection):
    """기본 전체에만 사람 전용 SKIP 행을 더한다. 선택 실행은 실행한 TC만 남긴다."""
    if selection:
        return []
    from core.scope_results import regression_skips
    with open(os.path.join(getattr(ctx, "resource_root", ctx.root),
                           "automation_scope.json"), encoding="utf-8") as source:
        return regression_skips(json.load(source), results)


def _wu_chain_stages():
    """WU 체인 단계 목록 (함수, 단계 ID, 제목). 이 순서가 저장점의 체인 구성이 된다."""
    from tests.install import install_01, install_02
    from tests.workflow01 import run as run_workflow01
    from tests.workflow02 import run as run_workflow02
    from tests.workflow03 import run as run_overlay
    from tests.workflow04 import run as run_send
    from tests.workflow05 import run as run_3d
    from tests.workflow06 import run as run_all_images
    from tests.workflow08 import run as run_film_print
    from tests.workflow09 import run as run_export
    from tests.workflow14 import run as run_setting_transfer
    from tests.xipl_flows import (_prepare, compatibility_02, compatibility_03,
                                  compatibility_04, compatibility_06, compatibility_07,
                                  run_xipl_sequence)
    from core.result import TCResult

    def _run_xipl_subset(ctx):
        try:
            session = _prepare(ctx)
        except Exception as exc:
            out = []
            for tc, title in [("TC_XIPL_compatibility_02", "Viewer 2D Image Processing"),
                              ("TC_XIPL_compatibility_03", "Viewer 3D Post Reconstruction")]:
                rr = TCResult(tc, title)
                rr.abort(0, "Viewer 시험 데이터 준비(Procedure +, F8)", exc)
                out.append(rr)
            r6 = TCResult("TC_XIPL_compatibility_06", "XIPL Parameter 저장 후 Viewer 적용")
            r6.abort(0, "Viewer 시험 데이터 준비(Procedure +, F8)", exc)
            out.extend(run_xipl_sequence(ctx, None, (4,)))
            out.append(r6)
            out.extend(run_xipl_sequence(ctx, None, (7,)))
            return out
        return run_xipl_sequence(ctx, session, (2, 3, 4, 6, 7))

    return [
        (_wu_reset_stage, "AUTOMATION_ENVIRONMENT_RESET", "WU 체인 전 기준 상태 복원"),
        (install_01, "TC_Basic_Install_01", "설치 버전 및 패키지 구성 확인"),
        (install_02, "TC_Basic_Install_02", "Viewer 실행 전 필수 환경 확인"),
        (setup_all, "DICOM_Server_Setup", "MWL/Storage/Print 서버 자동 등록 및 연결"),
        (_wu_screen_contract_stage, "AUTOMATION_SCREEN_CONTRACT", "로그인 직후 핵심 컨트롤 화면 계약"),
        (run_workflow01, "TC_Basic_WorkFlow_01", "MWL 및 Local 검사 생성"),
        (run_workflow02, "TC_Basic_WorkFlow_02", "공통 2D/3D 검사 촬영 및 Tool 적용"),
        (run_overlay, "TC_Basic_WorkFlow_03", "Image Overlay 및 Print Overlay 설정"),
        (run_send, "TC_Basic_WorkFlow_04", "2D 수동 DICOM Send"),
        (run_3d, "TC_Basic_WorkFlow_05", "3D 수동 DICOM Send"),
        (run_all_images, "TC_Basic_WorkFlow_06", "All Images 및 Dose SR 전송"),
        (_run_xipl_subset, "TC_XIPL_compatibility_subset", "XIPL 연동 02/03/04/06/07"),
        (run_film_print, "TC_Basic_WorkFlow_08", "2D/3D Film Print"),
        (run_export, "TC_Basic_WorkFlow_09", "Normal 및 Anonymous Export"),
        (run_setting_transfer, "TC_Basic_WorkFlow_14", "Setting Export 및 Import"),
    ]


def _combined_chain_stages():
    """기본+WU 결합 실행 단계 (REQ-SPEEDUP-001).

    기본 전체 사슬을 개정본 순서 그대로 쓰고, DICOM 서버 설정 뒤에 WU의 화면 계약을 넣는다.
    끝의 USB 왕복·WU_10은 `WU_TAIL_STAGES`로 WU 체인과 같은 방식으로 실행한다.
    """
    stages = [(_basic_reset_stage, "AUTOMATION_ENVIRONMENT_RESET", "회귀 테스트 전 기준 상태 복원")]
    for stage in _basic_chain_stages():
        stages.append(stage)
        if stage[1] == "DICOM_Server_Setup":
            stages.append((_wu_screen_contract_stage, "AUTOMATION_SCREEN_CONTRACT",
                           "로그인 직후 핵심 컨트롤 화면 계약"))
    return stages


#: 결합 실행의 기본 리포트에 넣지 않는 결과. 화면 계약은 WU 전제 단계, WU_10은 WU 전용 결과다.
COMBINED_WU_ONLY = {"AUTOMATION_SCREEN_CONTRACT"}


def _combined_basic_rows(results):
    from tests.winupdate import _view
    rows = []
    for row in results:
        tc_id = _view(row)["tc_id"]
        if tc_id in COMBINED_WU_ONLY or tc_id.startswith("TC_WindowsUpdate_"):
            continue
        rows.append(row)
    return rows


def _finish_combined_basic(ctx, results):
    """결합 실행의 기본 리포트: 기본 TC 결과와 사람 전용 SKIP을 기본 전체와 같은 형식으로 쓴다."""
    from core.scope_results import regression_skips
    from core.wu_chain import result_from_dict
    rows = [row if hasattr(row, "finalize") else result_from_dict(row)
            for row in _combined_basic_rows(results)]
    with open(os.path.join(getattr(ctx, "resource_root", ctx.root), "automation_scope.json"),
              encoding="utf-8") as source:
        rows.extend(regression_skips(json.load(source), rows))
    return finish(ctx, rows)


def _wu_restart_after_trip(ctx, stage_id, trip):
    """감시자가 끊은 단계 뒤에는 USB 실패 뒤와 같이 Viewer를 다시 띄워 계속한다."""
    from core import flows
    print(f"  [run-winupdate] {stage_id} 중단({trip['kind']}): {trip['reason']}")
    print("  [run-winupdate] Viewer를 다시 띄운 뒤 다음 단계를 계속합니다.")
    try:
        return flows.cold_start(ctx.cfg, ctx.db, force_restart=True)[0]
    except Exception as exc:                           # noqa: BLE001
        print(f"  [run-winupdate] 재기동 실패(다음 단계가 스스로 다시 시도합니다): {exc}")
        return None


def _wu_trip_evidence(ctx, stage_id):
    """감시자가 Viewer를 끝내기 직전의 실패 증거(로그 구간·메모리·GDI/USER 핸들)."""
    def collect(monitor):
        from core import failure_evidence, wu_chain
        failure_evidence.collect_failure_evidence(
            os.path.join(ctx.evidence_root, "failure"), tc_id=stage_id,
            reason=f"{monitor.kind}: {monitor.reason}", event_time=time.time(),
            viewer_pid=wu_chain._viewer_pid(), log_path=_viewer_log_path(ctx))
    return collect


def _wu_precondition_broken(produced):
    from tests.winupdate import _view
    return [x for x in produced if _view(x).get("verdict") in ("FAIL", "BLOCKED")]


def _write_emergency_results(ctx, results, problem):
    """주 보고서 저장소가 실패해도 별도 실행 폴더에 결과 보존을 시도한다."""
    from pathlib import Path
    emergency = Path(ctx.root) / 'Runs' / 'emergency'
    emergency.mkdir(parents=True, exist_ok=True)
    target = emergency / f'results-{time.time_ns()}.json'
    payload = {'meta': {**_execution_meta(ctx), 'chain_completed': False, 'persistence_error': problem},
               'results': [r.as_dict() if hasattr(r, 'as_dict') else r for r in results]}
    with target.open('x', encoding='utf-8') as output:
        json.dump(payload, output, ensure_ascii=False, default=str)
        output.flush()
        os.fsync(output.fileno())
    return target


def _run_winupdate_chain(ctx, resume=False, with_basic=False):
    """저장 실패에도 완료된 단계 결과를 보존하고 부분 실행으로 닫는다."""
    ctx.partial_results = []
    try:
        return _run_winupdate_chain_impl(ctx, resume=resume, with_basic=with_basic)
    except OSError as error:
        from tests import winupdate
        problem = {"type": type(error).__name__, "errno": error.errno,
                   "winerror": getattr(error, "winerror", None)}
        # 예외 메시지는 계정·환자·파일 경로를 담을 수 있어 기록하지 않는다.
        print(f"[FAIL] 실행 기록 저장 실패: {problem['type']} — 부분 결과를 보존합니다.")
        try:
            shutdown_viewer("저장 실패로 WU 중단")
        except Exception as cleanup_error:
            problem['cleanup_error'] = type(cleanup_error).__name__
        rows = [r.as_dict() if hasattr(r, 'as_dict') else r
                for r in ctx.partial_results]
        meta = {"checkpoint_save_failed": problem, "partial_source_results": rows}
        try:
            selection = getattr(ctx, "selection", None)
            lookup = winupdate.lookup_from_results(rows)
            if selection:
                wu_results = winupdate.build_wu_results(lookup, selected=selection["requested"])
                wu_results = user_stop_wu_rows(wu_results)
            else:
                wu_results = winupdate.build_wu_results(lookup)
            _finish_winupdate(ctx, wu_results, source_note="저장 실패로 중단",
                             execution_mode="live", chain_completed=False, extra_meta=meta)
        except OSError:
            _write_emergency_results(ctx, rows, problem)
        return 3


def _run_winupdate_chain_impl(ctx, resume=False, with_basic=False):
    """WU 체크리스트에 필요한 TC만 순서대로 실제 실행하는 전용 체인.

    `run-regression`과 같은 전제 게이트·guarded 실행 방식을 쓰되, WU 매핑에
    없는 WF_07/10/11/12/13/15/16, XIPL_01/05는 건너뛴다. WF_03은 WU 매핑에는
    없지만 WF_08(Print)이 만드는 Print Overlay의 전제라 그대로 포함한다
    (run-regression과 같은 이유 — `run.py` chain 주석 참고).

    단계마다 시간 상한과 Viewer 응답 없음을 감시하고(REQ-WU-002), 끝난 단계는
    `work/winupdate_checkpoint.json`에 원자적으로 저장한다. `resume=True`이면 저장점의
    완료 단계 결과를 그대로 쓰고 남은 단계만 실행한다. 손상·다른 체인의 저장점은 거부한다.
    """
    from core.result import TCResult
    from core import flows, wu_chain
    from tests import winupdate

    # 사전 점검이 실행을 막으면 저장점을 만들거나 옮기지 않고 끝낸다.
    from core import env_preflight
    selection = getattr(ctx, "selection", None)
    preflight = _wu_preflight(ctx)
    preflight_meta = {"summary": env_preflight.summary_for_report(preflight),
                      "items": preflight["items"], "environment": preflight["environment"],
                      "fingerprint": preflight["fingerprint"]}
    if preflight["blocked"]:
        print("[run-winupdate] 실행 전 점검에서 실행을 막는 항목이 있어 시작하지 않습니다.")
        return 2

    if with_basic:
        # 결합 실행은 기본 TC 결과로 기본 리포트도 쓰므로 실행 기록과 리포트에 범위를 남긴다.
        ctx.run_scope = "combined"
    stages = _combined_chain_stages() if with_basic else _wu_chain_stages()
    tail_stages = WU_TAIL_STAGES
    if selection:
        ctx.run_scope = "selected"
        stages = _selected_chain_stages(stages, selection)
        tail_stages = tuple(sid for sid in WU_TAIL_STAGES if sid in selection["executed"])
    stage_ids = [sid for _, sid, _ in stages] + list(tail_stages)
    identity = wu_chain.chain_identity(stage_ids + (selection["requested"] if selection else []))
    path = wu_chain.checkpoint_path(ctx.root)
    if selection:
        path = os.path.join(os.path.dirname(path), f"winupdate_selected_{identity[:16]}.json")

    def build_rows(lookup, live_extra=None):
        if selection:
            return winupdate.build_wu_results(lookup, live_extra=live_extra,
                                              selected=selection["requested"])
        return winupdate.build_wu_results(lookup, live_extra=live_extra)
    if resume:
        try:
            checkpoint = wu_chain.Checkpoint.load(path, identity,
                execution_fingerprint=getattr(ctx, 'execution_fingerprint', None))
        except wu_chain.CheckpointError as exc:
            print(f"[run-winupdate --resume] 재개하지 않습니다: {exc}")
            print("  저장점 없이 처음부터 실행하려면 --resume 없이 다시 실행하십시오.")
            return 2
        checkpoint.mark_resumed()
        _bind_checkpoint_source(ctx, checkpoint, resume=True)
        print(f"[run-winupdate --resume] 저장점의 완료 단계 {len(checkpoint.completed_stages)}개를 "
              f"재사용하고 남은 단계만 실행합니다: {path}")
    else:
        moved = wu_chain.set_aside(path)
        if moved:
            print(f"  [run-winupdate] 이전 저장점을 보관했습니다: {moved}")
        checkpoint = wu_chain.Checkpoint(path, identity,
            execution_fingerprint=getattr(ctx, 'execution_fingerprint', None))
        _bind_checkpoint_source(ctx, checkpoint, resume=False)
        checkpoint.save()

    started = datetime.now()
    print(f"[run-winupdate] 시작 {started:%Y-%m-%d %H:%M:%S} — "
          + ("기본 전체와 WU 전용 단계를 한 번에 실행합니다(결합 실행)." if with_basic
             else "WU 체크리스트에 필요한 TC만 순서대로 실행합니다."))

    results, reused, trips = ctx.partial_results, [], {}

    def meta_extra():
        extra = {"run_scope": "combined"} if with_basic else {}
        return {**extra, "resumed": bool(resume), "resume_count": checkpoint.resume_count,
                "execution": {"started": started.isoformat(),
                              "completed": datetime.now().isoformat(),
                              "basis": "이번 WU 체인 실행 구간(재개 전 대기 제외)"},
                "reused_stages": list(reused), "stage_trips": dict(trips),
                "checkpoint": path, "preflight": preflight_meta}

    aborted_precondition = None
    interrupted, interrupted_ids = None, set()
    with wu_chain.keep_awake():
        for stage_index, (fn, stage_id, title) in enumerate(stages, start=1):
            if _user_stop_requested(ctx, stage_id, stage_index, len(stage_ids)):
                break
            from bellalunauto.runs import engine_progress
            engine_progress(ctx.root, os.environ.get('BELLALUN_QA_RUN'), stage_id, stage_index, len(stage_ids))
            if checkpoint.done(stage_id):
                produced = checkpoint.results(stage_id)
                reused.append(stage_id)
                print(f"  [재개] {stage_id}: 저장점 결과 재사용")
            else:
                tc_started = time.time()
                produced, trip = wu_chain.run_stage(fn, ctx, stage_id, title, guarded=guarded,
                                                   before_kill=_wu_trip_evidence(ctx, stage_id))
                produced = _selected_stage_results(produced, stage_id, selection)
                if _user_stop_trip(trip):
                    # 저장점에 완료로 남기지 않는다. `--resume`이 이 단계부터 다시 실행한다.
                    results.extend(produced)
                    interrupted_ids.update(row.tc_id for row in produced)
                    interrupted = wu_chain.user_stop_result(stage_id, title, stage_id, trip["reason"])
                    _user_stop_requested(ctx, stage_id, stage_index, len(stage_ids), interrupted=True)
                    break
                if trip:
                    trips[stage_id] = trip
                    if stage_id not in WU_PRECONDITIONS:
                        _wu_restart_after_trip(ctx, stage_id, trip)
                elif not getattr(ctx, 'execution_block', None):
                    recover_viewer_after_termination(ctx, stage_id, produced, tc_started)
                results.extend(produced)
                checkpoint.complete(stage_id, produced, trip=trip)
            if checkpoint.done(stage_id) and stage_id in reused:
                results.extend(produced)
            if getattr(ctx, 'execution_block', None):
                aborted_precondition = produced[0]
                break
            if stage_id in WU_PRECONDITIONS:
                broken = _wu_precondition_broken(produced)
                if broken:
                    aborted_precondition = broken[0]
                    break

        if aborted_precondition is not None:
            failed_id = winupdate._view(aborted_precondition)["tc_id"]
            print("!" * 74)
            print(f"  전제 준비 실패 — run-winupdate 를 중단합니다: {failed_id}")
            print("!" * 74)
            shutdown = shutdown_viewer("전제 준비 실패로 run-winupdate 중단")
            print(f"  viewer-shutdown: {shutdown}")
            elapsed = (datetime.now() - started).total_seconds() / 60
            if with_basic:
                ctx.execution_incomplete = True
                _finish_combined_basic(ctx, results)
            lookup = winupdate.lookup_from_results(results)
            wu_results = build_rows(lookup)
            if selection:
                wu_results = user_stop_wu_rows(wu_results)
                wu_results.append(wu_chain.result_from_dict(winupdate._view(aborted_precondition)))
            return _finish_winupdate(ctx, wu_results, elapsed,
                                     source_note=("기본+WU 결합 실행(전제 실패로 조기 중단)" if with_basic
                                                  else "전용 체인(전제 실패로 조기 중단)"),
                                     execution_mode="live", chain_completed=False,
                                     extra_meta=meta_extra())

        def finish_user_stop(live_extra=None):
            # 안전 중단(REQ-QA-002): 실행한 단계로 리포트를 만들고, 남은 WU TC는 미수행으로 남긴다.
            # 저장점은 그대로 두어 `--resume`으로 남은 단계부터 이어 갈 수 있다.
            if getattr(ctx, 'viewer_path_conflict', None):
                wu_chain.set_aside(checkpoint.path)
            stopped = shutdown_viewer("Viewer 경로 충돌로 run-winupdate 중단"
                                      if getattr(ctx, 'viewer_path_conflict', None)
                                      else "사용자 안전 중단으로 run-winupdate 중단")
            print(f"  viewer-shutdown: {stopped}")
            spent = (datetime.now() - started).total_seconds() / 60
            if with_basic:
                _finish_combined_basic(ctx, results)
            lookup = winupdate.lookup_from_results(results)
            # 중단된 단계의 합성 결과로 WU 항목을 FAIL/중복 BLOCKED로 만들지 않는다.
            for tc_id in interrupted_ids:
                lookup.pop(tc_id, None)
            stop_results = build_rows(lookup, live_extra=live_extra)
            stop_results = user_stop_wu_rows(stop_results, live_extra)
            if interrupted is not None:
                stop_results.append(interrupted)
            _finish_winupdate(ctx, stop_results, spent,
                              source_note=("기본+WU 결합 실행(사용자 안전 중단)" if with_basic
                                           else "전용 체인(사용자 안전 중단)"),
                              execution_mode="live", chain_completed=False, extra_meta=meta_extra())
            return USER_STOP_EXIT

        if getattr(ctx, 'user_stop', None):
            return finish_user_stop()

        holder = {"ui": None, "usb": checkpoint.extra("usb")}

        def _usb_stage(ctx):
            ui, _startup = flows.cold_start(ctx.cfg, ctx.db, force_restart=False)
            holder["ui"] = ui
            try:
                holder["usb"] = winupdate.run_usb_export_import(ctx, ui)
            except Exception as exc:
                holder["usb"] = {"drive": None, "error": str(exc)}
                print(f"  [run-winupdate] USB Export/Import 예외: {exc}")
            return []

        def _wu10_stage(ctx):
            ui = holder["ui"]
            if ui is None:
                ui = flows.cold_start(ctx.cfg, ctx.db, force_restart=False)[0]
            ui = _prepare_wu_setting_ui(ctx, ui, holder["usb"])
            return [winupdate.run_setting_display(ctx, ui)]

        if "WU09_USB" in tail_stages:
            usb_index = len(stages) + 1
            if _user_stop_requested(ctx, "WU09_USB", usb_index, len(stage_ids)):
                return finish_user_stop()
            engine_progress(ctx.root, os.environ.get('BELLALUN_QA_RUN'),
                            "WU09_USB", usb_index, len(stage_ids))
            if checkpoint.done("WU09_USB"):
                reused.append("WU09_USB")
                print("  [재개] WU09_USB: 저장점 결과 재사용")
            else:
                holder["usb"] = None
                _produced, trip = wu_chain.run_stage(_usb_stage, ctx, "WU09_USB",
                                                     "USB Export/Import", guarded=guarded,
                                                     before_kill=_wu_trip_evidence(ctx, "WU09_USB"))
                if _user_stop_trip(trip):
                    _user_stop_requested(ctx, "WU09_USB", usb_index, len(stage_ids), interrupted=True)
                    return finish_user_stop({"usb": {"drive": (holder["usb"] or {}).get("drive"),
                                                     "blocked": trip["reason"], "kind": trip["kind"]},
                                             "wu10": None})
                if trip:
                    trips["WU09_USB"] = trip
                    holder["usb"] = {"drive": (holder["usb"] or {}).get("drive"),
                                     "blocked": trip["reason"], "kind": trip["kind"]}
                    holder["ui"] = _wu_restart_after_trip(ctx, "WU09_USB", trip)
                elif holder["usb"] is None:
                    holder["usb"] = {"drive": None, "error": "USB 단계가 결과 없이 끝났습니다."}
                checkpoint.set_extra("usb", holder["usb"])
                checkpoint.complete("WU09_USB", [], trip=trips.get("WU09_USB"))
        usb_outcome = holder["usb"]

        wu10_result = None
        if "TC_WindowsUpdate_10" in tail_stages:
            wu10_index = len(stages) + tail_stages.index("TC_WindowsUpdate_10") + 1
            if (not checkpoint.done("TC_WindowsUpdate_10")
                    and _user_stop_requested(ctx, "TC_WindowsUpdate_10", wu10_index, len(stage_ids))):
                return finish_user_stop({"usb": usb_outcome, "wu10": None})
            engine_progress(ctx.root, os.environ.get('BELLALUN_QA_RUN'),
                            "TC_WindowsUpdate_10", wu10_index, len(stage_ids))
            if checkpoint.done("TC_WindowsUpdate_10"):
                saved = checkpoint.results("TC_WindowsUpdate_10")
                wu10_result = wu_chain.result_from_dict(saved[0]) if saved else None
                reused.append("TC_WindowsUpdate_10")
                print("  [재개] TC_WindowsUpdate_10: 저장점 결과 재사용")
            else:
                produced, trip = wu_chain.run_stage(
                    _wu10_stage, ctx, "TC_WindowsUpdate_10",
                    winupdate.WU_TITLES["TC_WindowsUpdate_10"], guarded=guarded,
                    before_kill=_wu_trip_evidence(ctx, "TC_WindowsUpdate_10"))
                if _user_stop_trip(trip):
                    _user_stop_requested(ctx, "TC_WindowsUpdate_10", wu10_index, len(stage_ids),
                                         interrupted=True)
                    return finish_user_stop({"usb": usb_outcome, "wu10": produced[0] if produced else None})
                if trip:
                    trips["TC_WindowsUpdate_10"] = trip
                wu10_result = produced[0] if produced else None
                if wu10_result is None:
                    wu10_result = TCResult("TC_WindowsUpdate_10",
                                           winupdate.WU_TITLES["TC_WindowsUpdate_10"])
                    wu10_result.abort(0, "TC_WindowsUpdate_10 실행", "결과를 만들지 못했습니다.")
                ctx.partial_results.append(wu10_result)
                checkpoint.complete("TC_WindowsUpdate_10", [wu10_result],
                                    trip=trips.get("TC_WindowsUpdate_10"))

        shutdown = shutdown_viewer("run-winupdate 종료")
        print(f"  viewer-shutdown: {shutdown}")

    elapsed = (datetime.now() - started).total_seconds() / 60
    lookup = winupdate.lookup_from_results(results)
    wu_results = build_rows(
        lookup, live_extra={"usb": usb_outcome, "wu10": wu10_result})
    note = (f"WU TC 선택 실행, {elapsed:.1f}분" if selection else
            f"기본+WU 결합 실행, {elapsed:.1f}분" if with_basic
            else f"전용 체인, {elapsed:.1f}분")
    if resume:
        note += f", 저장점에서 재개 {checkpoint.resume_count}회"
    # 완료 표식을 쓰지 못했으면 완주 리포트를 먼저 게시하지 않는다.
    checkpoint.finish()
    basic_code = _finish_combined_basic(ctx, results) if with_basic else 0
    code = _finish_winupdate(ctx, wu_results, elapsed, source_note=note,
                             execution_mode="live", chain_completed=not bool(getattr(ctx, 'execution_block', None)),
                             extra_meta=meta_extra())
    return code or basic_code


def cmd_update_watch(args):
    """빌드·KB 변화가 있을 때만 run-winupdate 를 한 번 실행한다(REQ-WU-005).

    `--install-task`/`--remove-task` 는 `--apply` 가 없으면 명령만 보여 준다. 무인 실행과
    예약 등록은 사용자 승인 뒤 `--apply` 로만 한다. 변화 감지 자체는 조회와 기록만 한다.
    """
    import subprocess
    from core import update_evidence as ue
    here = os.path.dirname(os.path.abspath(__file__))
    if args.install_task or args.remove_task:
        if args.remove_task:
            cmd = ue.remove_task_command()
            shown = subprocess.list2cmdline(cmd)
        else:
            from core import knowledge_sync as ksync
            run_py = os.path.join(here, "run.py")
            cmd = ue.install_task_command(ksync.pythonw(), run_py)
            shown = "PowerShell:\n" + ue.task_script(ksync.pythonw(), run_py)
        print("예약 작업(%s) 명령: %s" % (ue.TASK_NAME, shown))
        if not args.apply:
            print("등록·삭제하지 않았다. 확인한 뒤 --apply를 붙인다.")
            return 0
        return subprocess.call(cmd)
    config_path = args.config if os.path.isabs(args.config) else os.path.join(here, args.config)
    try:
        with open(config_path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    del cfg  # 변화 감지는 설정값을 쓰지 않는다. 설정 파일 존재만 run-winupdate 가 다시 확인한다.
    # Context.root 와 같은 규칙: BELLALUN_WORKSPACE 또는 config 파일 폴더.
    root = os.path.abspath(os.environ.get("BELLALUN_WORKSPACE") or os.path.dirname(config_path))

    def run_winupdate():
        if getattr(sys, "frozen", False):
            command = [sys.executable, "--config", config_path, "run-winupdate"]
        else:
            command = [sys.executable, os.path.join(here, "run.py"), "--config", config_path,
                       "run-winupdate"]
        print("[update-watch] 변화를 감지해 run-winupdate를 실행합니다: "
              + subprocess.list2cmdline(command))
        return subprocess.call(command, cwd=here)

    outcome = ue.watch(os.path.join(root, "work"), run_winupdate, log=print)
    print(f"[update-watch] {outcome['reason']}")
    for row in ue.report_rows(outcome["comparison"]):
        print("  " + " | ".join("" if v is None else str(v) for v in row))
    if outcome.get("error"):
        print(f"[update-watch] run-winupdate 실행 오류: {outcome['error']}")
        return 1
    return int(outcome.get("exit_code") or 0) if outcome["ran"] else 0


def cmd_sync_knowledge(args):
    """상위 `지식/`을 검증 자료 관리 서버의 최신 판으로 맞춘다(REQ-KNOW-001)."""
    import subprocess
    import time
    from core import knowledge_sync as ksync
    here = os.path.dirname(os.path.abspath(__file__))
    if args.install_task or args.remove_task:
        if args.remove_task:
            cmd = ksync.remove_task_command()
            shown = subprocess.list2cmdline(cmd)
        else:
            run_py = os.path.join(here, "run.py")
            cmd = ksync.install_task_command(ksync.pythonw(), run_py)
            shown = "PowerShell:\n" + ksync.task_script(ksync.pythonw(), run_py)
        print("예약 작업(%s) 명령: %s" % (ksync.TASK_NAME, shown))
        if not args.apply:
            print("등록·삭제하지 않았다. 확인한 뒤 --apply를 붙인다.")
            return 0
        return subprocess.call(cmd)
    lines = []

    def log(line):
        lines.append("%s %s" % (time.strftime("%H:%M:%S"), line))
        print(line)

    folder = ""
    try:
        config_path = args.config if os.path.isabs(args.config) else os.path.join(here, args.config)
        with open(config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        folder = ksync.knowledge_dir(cfg, here)
        code = ksync.run(cfg, here, dry_run=args.dry_run, log=log)["exit_code"]
    except Exception as exc:                                          # noqa: BLE001
        log("동기화 실패: %s: %s" % (type(exc).__name__, exc))
        code = 1
    if folder:
        try:
            path = ksync.log_path(folder)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write("\n".join(["== sync-knowledge%s (종료 코드 %d)" % (" --dry-run" if args.dry_run else "", code)]
                                  + lines) + "\n")
            print("기록: %s" % path)
        except OSError as exc:
            print("동기화 기록 저장 실패: %s" % type(exc).__name__)
            code = 1
    return code


def main():
    from bellalunauto.app import (historical_conversion, legacy_product_lock,
                                 requires_product_control)
    from bellalunauto.runtime import AlreadyRunning
    arguments = sys.argv[1:]
    prefix = argparse.ArgumentParser(add_help=False)
    prefix.add_argument("--config")
    _, remaining = prefix.parse_known_args(arguments)
    control = (bool(remaining) and requires_product_control(remaining[0]) and
               not historical_conversion(remaining) and
               not any(value in ("-h", "--help") for value in remaining))
    try:
        with legacy_product_lock(arguments):
            if control:
                # Hold the product lock before any foreground/taskbar mutation.
                # Restore both settings when dispatch returns or raises.
                from core.system_toasts import toasts_dismissed
                from core.ui import foreground_unlocked, taskbar_autohidden
                with foreground_unlocked(), taskbar_autohidden(), toasts_dismissed():
                    return _main()
            return _main()
    except AlreadyRunning:
        print("[FAIL] 다른 BellalunAuto가 제품을 사용 중입니다. 실행이 끝난 뒤 다시 시도하세요.")
        return 4


def _main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup-dicom", help="MWL/Storage/Print 등록, Echo, DB/TCP 검증")
    sub.add_parser("setup-storage", help="Storage 서버/옵션만 등록, Echo, DB/TCP 검증")
    sub.add_parser("setup-print", help="Print 서버만 등록, Echo, DB/TCP 검증")
    sub.add_parser("run-ui", help="Local 검사 생성 + F8 Demo 촬영 완전자동화")
    sub.add_parser("run-wf01", help="TC_Basic_WorkFlow_01 MWL + Local 9단계 완전자동화")
    sub.add_parser("run-wf02",
                   help="TC_Basic_WorkFlow_02 공통 2D/3D 촬영 및 Tool 적용 자동화")
    sub.add_parser("run-wf03",
                   help="TC_Basic_WorkFlow_03 Image Overlay 및 Print Overlay 설정")
    sub.add_parser("run-wf04", help="TC_Basic_WorkFlow_04 2D 수동 DICOM Send")
    sub.add_parser("run-wf05", help="TC_Basic_WorkFlow_05 3D 수동 DICOM Send")
    sub.add_parser("run-wf06",
                   help="TC_Basic_WorkFlow_06 All Images 및 Dose SR 전송")
    sub.add_parser("run-wf07",
                   help="TC_Basic_WorkFlow_07 Emergency 검사 Auto Send")
    sub.add_parser("run-wf08", help="TC_Basic_WorkFlow_08 2D/3D Film Print")
    sub.add_parser("run-wf09",
                   help="TC_Basic_WorkFlow_09 Normal 및 Anonymous Export")
    sub.add_parser("run-wf12",
                   help="TC_Basic_WorkFlow_12 Study Reject 및 Restore")
    sub.add_parser("run-wf13",
                   help="TC_Basic_WorkFlow_13 계정 추가·수정 및 로그인 (1~6단계 완전자동)")
    sub.add_parser("run-wf10",
                   help="TC_Basic_WorkFlow_10 MWL Hospital Code와 Procedure 매핑")
    sub.add_parser("run-wf11",
                   help="TC_Basic_WorkFlow_11 Image Reject 및 Restore")
    sub.add_parser("run-wf14",
                   help="TC_Basic_WorkFlow_14 Setting Export 및 Import")
    sub.add_parser("run-wf15",
                   help="TC_Basic_WorkFlow_15 Pre-send Preview 표시 및 전송")
    sub.add_parser("run-wf16",
                   help="TC_Basic_WorkFlow_16 Kiosk 및 System Launcher "
                        "(**사람이 직접 수행** — SKIP 판정만 기록, UI 조작 없음)")
    sub.add_parser("run-xipl", help="XIPL 01~06 실제 UI 자동화 및 Pass/Fail 판정")
    sub.add_parser("run-xipl-01", help="Viewer/XIPL Histogram, W1/W2, PIM TC01만 실행")
    sub.add_parser("run-xipl-02", help="Viewer 2D Image Processing TC02만 실행")
    sub.add_parser("run-xipl-03", help="Viewer 3D Post Reconstruction TC03만 실행")
    sub.add_parser("run-xipl-04", help="Preset별 2D Default Parameter TC04만 실행")
    sub.add_parser("run-xipl-05", help="Q.C Default Image Process Parameter TC05만 실행")
    sub.add_parser("run-xipl-06", help="XIPL Parameter 저장 후 Viewer 적용 TC06만 실행")
    sub.add_parser("run-xipl-07",
                   help="촬영 모드별 3D Default Recon Parameter TC07만 실행")
    sub.add_parser("run-sys3d", help="System 연동 3D-Narrow/3D-Wide 촬영 TC03/04 실행")
    regression_parser = sub.add_parser(
        "run-regression", help="DB 기준 스냅샷 복원→DICOM→WF01→WF02→WF03→XIPL 전체 회귀")
    regression_parser.add_argument(
        "--select", default=None, metavar="TC[,TC...]",
        help="영향받은 TC와 smoke·선행 TC만 실행하는 선택 회귀(REQ-SPEEDUP-002). "
             "예: wf08,xipl. 개발 중 확인용이며 전체 회귀로 세지 않는다.")
    winupdate_parser = sub.add_parser(
        "run-winupdate",
        help="Windows Update 호환성 검증 체크리스트(TC_WindowsUpdate_01~13) 자동화. "
             "인자 없이 실행하면 필요한 TC만 순서대로 실제 실행하는 전용 체인이다.")
    winupdate_parser.add_argument(
        "--select", default=None, metavar="TC[,TC...]",
        help="선택한 WU TC와 필요한 선행 단계만 실행합니다. 예: wu04,wu05,wu07,wu09")
    winupdate_parser.add_argument(
        "--from-regression", default=None, metavar="PATH",
        help="이미 끝난 전체 회귀 결과(Reports/Result_YYYYMMDD_HHMMSS.json)를 "
             "재실행 없이 WU 체크리스트로 변환한다. run-winupdate 전용 체인과 "
             "같은 매핑 표(tests/winupdate.py)를 공유한다.")
    winupdate_parser.add_argument(
        "--resume", action="store_true",
        help="중단된 실시간 체인을 work/winupdate_checkpoint.json 저장점에서 이어 실행한다. "
             "완료 단계 결과는 재사용하고 남은 단계만 실행한다(REQ-WU-002).")
    winupdate_parser.add_argument(
        "--with-basic", action="store_true",
        help="기본기능 전체와 WU 전용 단계를 한 번에 실행하는 결합 실행(REQ-SPEEDUP-001). "
             "개발 중 확인용이며 릴리스 수용은 run-regression과 run-winupdate를 따로 실행한다.")
    winupdate_parser.add_argument('--prepared', action='store_true',
                                  help='실행 전 준비 체크리스트를 모두 확인했음을 전달(USB 실제 점검 유지)')
    usb_parser = sub.add_parser('run-wu09', help='WU09 단독: WF09와 USB Export/Import만 실행')
    usb_parser.add_argument('--prepared', action='store_true',
                            help='실행 전 준비 체크리스트를 모두 확인했음을 전달')
    watch_parser = sub.add_parser(
        "update-watch",
        help="OS 빌드·KB가 직전 기록과 달라졌을 때만 run-winupdate를 1회 실행한다(REQ-WU-005).")
    watch_parser.add_argument("--install-task", action="store_true",
                              help="update-watch 예약 작업 등록 명령을 보여 준다(--apply 시 등록).")
    watch_parser.add_argument("--remove-task", action="store_true",
                              help="update-watch 예약 작업 삭제 명령을 보여 준다(--apply 시 삭제).")
    watch_parser.add_argument("--apply", action="store_true",
                              help="--install-task/--remove-task 명령을 실제로 실행한다.")
    sub.add_parser("run-auto", help="비파괴 정적 점검 + DICOM + UI Demo 흐름")
    sub.add_parser("portability-check", help="해상도/DPI/필수 경로 이식성 사전 점검")
    sub.add_parser("probe-preset3d",
                   help="Setting > Procedure > Preset 의 3D-N/3D-W 목록 컨트롤을 "
                        "조회 전용으로 실측(TC 아님. 판정하지 않고 목록만 출력)")
    sub.add_parser("snapshot-baseline", help="현재 4개 DB를 회귀 테스트 기준 스냅샷(.bak)으로 저장")
    sub.add_parser("reset-environment", help="기준 스냅샷(.bak)으로 4개 DB만 복원(단독 실행)")
    verify_pkg = sub.add_parser(
        "verify-install-package",
        help="신규 설치용 Install.exe 패키지를 **설치하지 않고** 점검한다 "
             "(Welcome~Summary. 회귀에 포함되지 않는 단독 실행)")
    verify_pkg.add_argument(
        "--package", default=None,
        help="Install.exe 가 있는 폴더. 생략하면 실행 중에 묻는다")
    verify_pkg.add_argument("--language", default=None,
                            help="Register Options 의 Default Language. 주면 묻지 않는다")
    verify_pkg.add_argument("--theme", default=None,
                            help="Register Options 의 Default Theme. 주면 묻지 않는다")
    verify_pkg.add_argument("--kiosk", default=None, choices=["Use", "Not Use"],
                            help="Register Options 의 KIOSK Option. 주면 묻지 않는다")
    verify_pkg.add_argument(
        "--probe-options", action="store_true",
        help="드롭다운 항목을 **전부 눌러 보며** 목록 전문을 사양과 대조한다"
             "(느리다. 기본은 한 번만 열어 개수·화면으로 확인)")
    sub.add_parser("list", help="자동화 범위와 제외 사유 표시")
    evidence_parser = sub.add_parser("evidence-basis", help="기준서와 TC 근거 조회 또는 제출한 판정 채점")
    evidence_parser.add_argument("--kind", choices=("basic", "windows_update"), default="basic")
    evidence_parser.add_argument("--tc", required=True)
    evidence_parser.add_argument("--report", help="채점에 사용할 이번 실행의 JSON 보고서")
    evidence_parser.add_argument("--claim", help="채점할 에이전트 제출 JSON")
    sync_parser = sub.add_parser(
        "sync-knowledge", help="상위 지식 폴더를 검증 자료 관리 서버의 최신 판으로 맞춘다(REQ-KNOW-001)")
    sync_parser.add_argument("--dry-run", action="store_true",
                             help="서버 문서를 받아 비교만 하고 지식 폴더는 바꾸지 않는다")
    sync_parser.add_argument("--install-task", action="store_true", help="평일 11:00 예약 작업 등록 명령을 보인다")
    sync_parser.add_argument("--remove-task", action="store_true", help="예약 작업 삭제 명령을 보인다")
    sync_parser.add_argument("--apply", action="store_true", help="--install-task/--remove-task를 실제로 실행한다")
    for name in ('run-regression', 'run-winupdate', 'run-wu09'):
        sub.choices[name].add_argument('--viewer-path-proof', help=argparse.SUPPRESS)
        sub.choices[name].add_argument('--restore-after', action=argparse.BooleanOptionalAction,
            default=None, help='이번 실행 후 원상복원 여부; --no-restore-after는 사전 백업만 보존')
    args = ap.parse_args()
    if getattr(args, "with_basic", False) and getattr(args, "from_regression", None):
        ap.error("--with-basic은 이번 실행의 실시간 결과만 씁니다. --from-regression과 함께 쓸 수 없습니다.")
    args.selection = None
    if getattr(args, "select", None) is not None:
        if getattr(args, "from_regression", None) or getattr(args, "with_basic", False):
            ap.error("--select는 과거 결과 변환이나 기본+WU 결합 실행과 함께 쓸 수 없습니다.")
        from core import selection as regression_selection
        try:
            args.selection = regression_selection.resolve(args.select.split(","), action=args.cmd)
        except ValueError as error:
            print(f"[FAIL] {error}")
            return 2

    # 지식 폴더 동기화는 제품·DB를 건드리지 않으므로 Context(BellalunData 필요) 이전에 처리한다.
    if args.cmd == "sync-knowledge":
        return cmd_sync_knowledge(args)
    if args.cmd == "evidence-basis":
        return _evidence_command(args)
    if args.cmd == "update-watch":
        return cmd_update_watch(args)

    # 설치 패키지 점검은 **설치 이전** PC 에서 돈다. `Context` 는 BellalunData 를
    # 못 찾으면 예외를 던지는데(신규 설치 전에는 없는 것이 정상) 그러면 이 명령은
    # 시작조차 못 한다. 그래서 Context 생성 **이전에** 가로챈다.
    # 이 명령은 `run-regression` 사슬에 들어 있지 않다 — 회귀는 이미 설치된
    # Viewer 를 대상으로 돌고, 이 점검은 설치 이전 패키지를 본다.
    if args.cmd == "verify-install-package":
        from tests.install_package_flow import run_interactive
        preset = {"language": args.language, "theme": args.theme,
                  "kiosk": args.kiosk}
        sys.exit(run_interactive(args.config, args.package,
                                 preset={k: v for k, v in preset.items() if v},
                                 probe_all=args.probe_options))

    live_preserved = (args.cmd in {'run-regression', 'run-winupdate', 'run-wu09'}
                      and not getattr(args, 'from_regression', None))
    ctx = Context(args.config, **({'defer_data_root': True} if live_preserved else {}))
    # 사람의 취소는 계획 해시·백업·서비스 중지보다 먼저 처리한다.
    if args.cmd in {'run-winupdate', 'run-wu09'} and not getattr(args, 'from_regression', None):
        from core.run_preparation import confirm_cli, requires_usb_for
        try:
            if not confirm_cli(args.cmd, prepared=args.prepared,
                               requires_usb=requires_usb_for(args.cmd, args.selection)):
                return 2
        except ValueError as error:
            print(error)
            return 2
        args.preparation_confirmed = True
        if args.cmd == 'run-wu09' and _wu_preflight(ctx)['blocked']:
            return 2
    if args.cmd.startswith("run-"):
        from core import tc_basis
        wu = args.cmd in {"run-winupdate", "run-wu09"}
        tc_basis.capture(ctx, "windows_update" if wu else "basic")
        if wu and getattr(args, "with_basic", False):
            tc_basis.capture(ctx, "basic")
    if live_preserved:
        if not _confirm_viewer_data_path(ctx, getattr(args, 'viewer_path_proof', None)):
            return 2
        ctx.capture_live_attention = True
        return _execute_preserved(ctx, args)
    return _dispatch(ctx, args)


def _confirm_viewer_data_path(ctx, supplied):
    from core.viewer_data_path import discover, revalidate

    configured = getattr(ctx, 'configured_data_dir', ctx.cfg.get('data_dir'))
    if supplied:
        try:
            proof = json.loads(supplied)
        except (TypeError, ValueError):
            print('[BLOCKED] Viewer 데이터 경로 확인 기록을 읽을 수 없습니다.')
            return False
        proof = revalidate(proof, configured_root=configured)
    else:
        proof = discover(configured)
    if proof['status'] != 'confirmed':
        print(f"[BLOCKED] Viewer 데이터 경로 확인 필요 — {proof['reason']}")
        return False
    if not supplied and os.path.normcase(os.path.normpath(proof['root'])) != os.path.normcase(os.path.normpath(configured or '')):
        print(f"[BLOCKED] 설정된 경로 {configured}와 감지된 경로 {proof['root']}가 다릅니다. 실행 화면에서 경로를 확인하세요.")
        return False
    ctx.cfg['data_dir'] = proof['root']
    ctx.viewer_data_path = proof
    print(f"[OK] Viewer 데이터 경로: {proof['root']}")
    return True


def _execute_preserved(ctx, args):
    from pathlib import Path
    from types import SimpleNamespace
    from core.execution_session import execution_session
    from bellalunauto.runplan import build_plan
    selected = getattr(args, 'selection', None)
    if selected:
        ctx.run_scope, ctx.selection = 'selected', selected
    ctx.execution_plan = build_plan(SimpleNamespace(workspace=Path(ctx.root),
        resource_dir=Path(ctx.resource_root)), ctx.cfg, args.cmd,
        **({'viewer_data_path': ctx.viewer_data_path} if getattr(ctx, 'viewer_data_path', None) else {}),
        **({'combined': True} if getattr(args, 'with_basic', False) else {}),
        **({'selected': selected} if selected else {}))
    ctx.execution_fingerprint = ctx.execution_plan['execution_fingerprint']
    choice = getattr(args, 'restore_after', None)
    if choice is not None:
        ctx.preservation_choice = choice
    started = time.time()
    code = 3
    preservation_session = None
    try:
        from core.performance import collect_performance
        with collect_performance() as recorder, execution_session(ctx, args.cmd) as preservation_session:
            ctx.performance_recorder = recorder
            try:
                code = _dispatch(ctx, args)
            except OSError as error:
                ctx.execution_incomplete = True
                ctx.execution_error = {'persistence_error': {'type': type(error).__name__,
                    'errno': error.errno, 'winerror': getattr(error, 'winerror', None)}}
                try:
                    shutdown_viewer('실행 기록 실패')
                except Exception as cleanup_error:
                    ctx.execution_error['cleanup_error'] = type(cleanup_error).__name__
                try:
                    finish(ctx, getattr(ctx, 'partial_results', []))
                except OSError:
                    _write_emergency_results(ctx, getattr(ctx, 'partial_results', []), ctx.execution_error)
                code = 3
    except (OSError, ValueError, RuntimeError) as error:
        # 서비스 복구 실패도 위 finally의 보고서 철회와 같은 종료3으로 연결한다.
        # KeyboardInterrupt/SystemExit는 삼키지 않으며 durable pending이 다음 실행을 막는다.
        ctx.execution_incomplete = True
        ctx.execution_error = {'type': type(error).__name__, 'phase': 'execution-session'}
        code = 3
    finally:
        # 복원 후의 최종 결과를 모든 리포트 형식에 연결한다. 이전 회차는 수정하지 않는다.
        try:
            if hasattr(ctx, 'restoration'):
                from core.wu_chain import result_from_dict
                reports = []
                reports_saved = True
                for path in Path(ctx.reports_root).glob('Result_*.json'):
                    if path.stat().st_mtime < int(started):
                        continue
                    data = json.loads(path.read_text(encoding='utf-8'))
                    if not isinstance(data, dict) or not isinstance(data.get('meta'), dict):
                        raise ValueError('최종 실행 보고서 형식을 확인하지 못했습니다.')
                    if (data.get('meta') or {}).get('run_id') != ctx.run_id:
                        continue
                    data['meta']['restoration'] = ctx.restoration
                    data['meta']['performance'] = recorder.snapshot()
                    if ctx.restoration.get('status') not in {'verified', 'preserved'}:
                        data['meta']['chain_completed'] = False
                    restored_rows = [result_from_dict(r) for r in data['results']]
                    for result, original in zip(restored_rows, data['results']):
                        result.reused_from_checkpoint = original.get('reused_from_checkpoint', False)
                        redirected = []
                        for evidence in result.evidence:
                            target = evidence
                            if isinstance(evidence, str):
                                for name, source in getattr(ctx, 'preservation_roots', {}).items():
                                    try:
                                        relative = Path(evidence).relative_to(source)
                                    except ValueError:
                                        continue
                                    from core.run_preservation import preserved_path, _check_path, _hash
                                    candidate = preserved_path(ctx.restoration, name, relative)
                                    if candidate is not None:
                                        import shutil
                                        saved = _check_path(Path(ctx.root) / 'Evidence' / 'preserved' /
                                                            ctx.run_id / name / relative)
                                        saved.parent.mkdir(parents=True, exist_ok=True)
                                        if not saved.exists():
                                            with candidate.open('rb') as source_file, saved.open('xb') as output:
                                                shutil.copyfileobj(source_file, output, 1024 * 1024)
                                        if _hash(saved) != _hash(candidate):
                                            raise OSError('보관 증거 사본 해시가 일치하지 않습니다.')
                                        target = str(saved)
                            redirected.append(target)
                        result.evidence = redirected
                    try:
                        write_reports(restored_rows, ctx.reports_root,
                                      path.stem[len('Result_'):], meta=data['meta'])
                    except OSError as error:
                        reports_saved = False
                        _write_emergency_results(ctx, restored_rows, {'type': type(error).__name__,
                                                  'phase': 'restoration-report'})
                        code = 3
                    reports.append((path, restored_rows, data['meta']))
                code = _finish_generated_image_cleanup(ctx, args, preservation_session, code,
                                                       started, reports, reports_saved)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
            code = _failed_preservation_finalization(ctx, preservation_session, error)
    return code


def _failed_preservation_finalization(ctx, session, error):
    """증거 저장이 끊기면 정리하지 않고 완료 표식을 철회한다."""
    from pathlib import Path
    from core.run_preservation import _write_json
    ctx.execution_incomplete = True
    ctx.restoration.setdefault('image_cleanup', {'status': 'skipped',
        'reason': 'final_evidence_or_report_failed', 'error_type': type(error).__name__})
    for path in Path(ctx.reports_root).glob('Result_*.json'):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if (data.get('meta') or {}).get('run_id') != ctx.run_id:
                continue
            data['meta'].update(chain_completed=False, restoration=ctx.restoration)
            _write_json(path, data)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    try:
        if session is not None:
            _write_json(session.run_dir / 'restoration.json', ctx.restoration)
        _write_emergency_results(ctx, getattr(ctx, 'partial_results', []),
                                 {'type': type(error).__name__, 'phase': 'final-preservation'})
    except OSError:
        print('증거/최종 기록 저장 실패 — 완료로 처리하지 않습니다.', file=sys.stderr)
    return 3


def _finish_generated_image_cleanup(ctx, args, session, code, started, reports, reports_saved):
    """최종 증거·보고서 저장 뒤에만 정리를 요청하고 같은 최종 상태를 재기록한다."""
    from pathlib import Path
    from bellalunauto.app import completed_report
    from core.dbreset import APP_SERVICES
    from core.run_preservation import _write_json
    services = ctx.restoration.get('services')
    services_verified = isinstance(services, dict) and all(
        services.get(name) == 'RUNNING' for name in APP_SERVICES)
    primary_meta = {}
    primary_data = None
    try:
        scope = 'selected' if getattr(ctx, 'run_scope', None) == 'selected' else None
        primary = (completed_report(ctx.reports_root, args.cmd, int(started), scope=scope)
                   if reports_saved else None)
        if primary:
            primary_data = json.loads(Path(primary['path']).read_text(encoding='utf-8'))
            primary_meta = primary_data.get('meta') or {}
    except (OSError, ValueError, RuntimeError):
        reports_saved = False
        code = 3
    normal = (code in (0, 1) and reports_saved and bool(reports)
              and primary_meta.get('run_id') == ctx.run_id
              and primary_meta.get('chain_completed') is True
              and ctx.restoration.get('status') == 'verified'
              and not getattr(ctx, 'execution_incomplete', False))
    options = ctx.cfg.get('preservation') or {}
    proof_failed = False
    if normal and session is not None and options.get('cleanup_generated_images_after', True) is True:
        try:
            locator = session.pin_cleanup_completion(primary_data, args.cmd)
            ctx.restoration['normal_completion_before_cleanup'] = locator
            _write_json(session.run_dir / 'restoration.json', ctx.restoration)
            for path, rows, meta in reports:
                meta['restoration'] = ctx.restoration
                write_reports(rows, ctx.reports_root, path.stem[len('Result_'):], meta=meta)
        except (OSError, ValueError, RuntimeError):
            proof_failed = True
            reports_saved = False
            code = 3
    if options.get('cleanup_generated_images_after', True) is not True:
        cleanup = {'status': 'skipped', 'reason': 'disabled_by_config'}
    elif proof_failed:
        cleanup = {'status': 'skipped', 'reason': 'completion_proof_not_saved'}
    elif session is None:
        cleanup = {'status': 'skipped', 'reason': 'no_preservation_session'}
    else:
        try:
            cleanup = session.cleanup_generated_images(normal_completion=normal,
                                                        services_verified=services_verified)
        except (OSError, ValueError, RuntimeError) as error:
            cleanup = {'status': 'cleanup_required', 'reason': 'cleanup_api_error',
                       'error_type': type(error).__name__}
    ctx.restoration['image_cleanup'] = cleanup
    if cleanup.get('status') == 'cleanup_required':
        ctx.restoration['restoration_status'] = ctx.restoration.get('restoration_status',
                                                                  ctx.restoration.get('status'))
        ctx.restoration['status'] = 'cleanup_required'
        ctx.execution_incomplete = True
        code = 3
    if not reports_saved:
        ctx.execution_incomplete = True
    try:
        if session is not None:
            _write_json(session.run_dir / 'restoration.json', ctx.restoration)
        for path, rows, meta in reports:
            meta['restoration'] = ctx.restoration
            if code not in (0, 1) or getattr(ctx, 'execution_incomplete', False):
                meta['chain_completed'] = False
            write_reports(rows, ctx.reports_root, path.stem[len('Result_'):], meta=meta)
    except OSError as error:
        ctx.execution_incomplete = True
        code = 3
        # 형식별 재생성이 실패해도 JSON 완료 표식은 가능한 한 즉시 철회한다.
        for path, _, meta in reports:
            meta['chain_completed'] = False
            try:
                data = json.loads(path.read_text(encoding='utf-8'))
                data['meta'] = meta
                _write_json(path, data)
            except (OSError, ValueError):
                pass
        _write_emergency_results(ctx, [row for _, rows, _ in reports for row in rows],
                                 {'type': type(error).__name__, 'phase': 'cleanup-report'})
    if (normal and code in (0, 1) and not getattr(ctx, 'execution_incomplete', False)
            and session is not None and hasattr(session, 'finish_execution_finalization')):
        session.finish_execution_finalization()
    # 마무리된 실행의 보존본은 최근 N회만 남긴다(REQ-FOLLOWUP-004). 정리 결과는 판정을 바꾸지 않는다.
    if session is not None and getattr(session, 'workspace', None) is not None:
        from core.preservation_retention import keep_runs_from_options, prune_old_runs
        retention = prune_old_runs(session.workspace, keep_runs_from_options(options),
                                   current_run_id=getattr(session, 'run_id', None))
        ctx.restoration['retention'] = retention
        try:
            if session.run_dir.exists():
                _write_json(session.run_dir / 'restoration.json', ctx.restoration)
        except OSError:
            pass
    return code


def _dispatch(ctx, args):
    # 실행 도중 커밋이 바뀐 결과를 새 커밋의 결과로 기록하지 않도록 시작 때 값을 둔다(REQ-DIST-005).
    ctx.source_identity_at_start = _source_identity_meta(ctx)
    # **FAIL 이 나면 그 TC 를 즉시 중단한다**(2026-08-24 사용자 지시). 어차피 그
    # TC 는 사람이 직접 봐야 하므로, 남은 Step 을 계속 수행해 전체 시간을 늘리지
    # 않는다. 남은 Step 은 `pad_aborted_steps` 가 미수행(FAIL)으로 채운다.
    # 예전 동작(끝까지 수행)이 필요하면 config 에서 끈다.
    from core.result import TCResult as _TCResult
    _TCResult.stop_on_fail = bool(
        (ctx.cfg.get("regression") or {}).get("stop_tc_on_fail", True))

    # `--from-regression` 은 UI/DB 를 전혀 건드리지 않는다 — 이미 끝난 전체
    # 회귀 JSON 을 읽어 WU 체크리스트로 변환만 한다. 그래서 아래 `ui_commands`
    # 게이트(해상도/DPI/관리자 권한 점검) 이전에 여기서 처리하고 끝낸다.
    if args.cmd == "run-winupdate" and getattr(args, "from_regression", None):
        return _run_winupdate_from_regression(ctx, args.from_regression)

    if args.cmd in {'run-winupdate', 'run-wu09'} and not getattr(args, 'preparation_confirmed', False):
        from core.run_preparation import confirm_cli, requires_usb_for
        try:
            if not confirm_cli(args.cmd, prepared=args.prepared,
                               requires_usb=requires_usb_for(args.cmd, getattr(args, 'selection', None))):
                return 2
        except ValueError as error:
            print(error)
            return 2
        if args.cmd == 'run-wu09' and _wu_preflight(ctx)['blocked']:
            return 2

    results = []
    ctx.partial_results = results
    if args.cmd == "list":
        scope_path = os.path.join(getattr(ctx, "resource_root", ctx.root), "automation_scope.json")
        with open(scope_path, encoding="utf-8") as f:
            scope = json.load(f)
        print(r"기준 문서: ..\Bellalun_Viewer_기본기능_Checklist_개정본.xlsx"
              "  (시트: 개정 TC)")
        print("SUPPORT = 개정본 TC가 아닌 자동화 보조 항목")
        print()
        counts, categories, wu_counts = {}, {}, {}
        for item in scope:
            if item.get("checklist") == "windows_update":
                continue
            counts[item["level"]] = counts.get(item["level"], 0) + 1
            title = item.get("title") or ""
            print(f"[{item['level']:<7}] {item['tc_id']:<32} {title}")
            print(f"{'':>10}  {item['reason']}")
            # 커버리지 분류·못 한 지점·해제 조건도 함께 보여 준다. 리포트의
            # "자동화 커버리지 총괄" 섹션과 같은 데이터다(2026-08-21 추가).
            cov = item.get("coverage") or {}
            if cov.get("category"):
                categories[cov["category"]] = categories.get(cov["category"], 0) + 1
                print(f"{'':>10}  · 분류: {cov['category']}")
                if cov.get("gap"):
                    print(f"{'':>10}  · 못 한 지점: {cov['gap']}")
                if cov.get("unblock"):
                    print(f"{'':>10}  · 해제 조건: {cov['unblock']}")
        wu_items = [x for x in scope if x.get("checklist") == "windows_update"]
        if wu_items:
            print()
            print(f"Windows Update 체크리스트({WINUPDATE_CHECKLIST_NAME}, 시트: Checklist)")
            for item in wu_items:
                wu_counts[item["level"]] = wu_counts.get(item["level"], 0) + 1
                print(f"[{item['level']:<7}] {item['tc_id']:<32} {item.get('title') or ''}")
                print(f"{'':>10}  {item['reason']}")
                reuses = ", ".join(r.get("tc_id", "") for r in item.get("reuses") or [])
                if reuses:
                    print(f"{'':>10}  · 재사용 TC: {reuses}")
                for defect in item.get("known_defect_exclude") or []:
                    print(f"{'':>10}  · 판정 제외 결함: {defect.get('tc_id')} / {defect.get('title')}")
        print()
        print("합계: " + " / ".join(f"{k} {v}" for k, v in sorted(counts.items())))
        if wu_counts:
            print("WU 합계: " + " / ".join(f"{k} {v}" for k, v in sorted(wu_counts.items()))
                  + f" (총 {sum(wu_counts.values())}건)")
        if categories:
            print("커버리지 분류(개정본 TC만):")
            for name, n in sorted(categories.items(), key=lambda x: -x[1]):
                print(f"  - {name}: {n}")
        return 0
    if args.cmd == "snapshot-baseline":
        from core.dbreset import backup_baseline
        saved = backup_baseline(ctx)
        for db, path in saved.items():
            print(f"[baseline] {db} -> {path}")
        return 0
    if args.cmd == "reset-environment":
        from core.dbreset import restore_baseline
        outcome = restore_baseline(ctx)
        print("[reset-environment] 4개 DB를 기준 스냅샷으로 복원했습니다.")
        # 환경을 고쳤으면 **무엇을 고쳤는지 말한다.** 조용히 고치면 다음 사람이
        # 같은 함정을 또 밟는다.
        service = outcome.get("db_service") or {}
        if service.get("changed"):
            print("  DB 서비스 자동 복구: " + "; ".join(service["changed"]))
        if outcome.get("recreated"):
            print("  데이터 파일이 없어 새로 만든 DB: "
                  + ", ".join(outcome["recreated"]))
        return 0
    ui_commands = {"setup-dicom", "setup-storage", "setup-print", "run-ui", "run-wf01", "run-wf02", "run-wf03", "run-wf04", "run-wf05", "run-wf06", "run-wf07",
                   "run-wf08", "run-wf09", "run-wf10", "run-wf11", "run-wf12", "run-wf13",
                   # `run-wf16` 은 2026-08-21 부터 UI 를 건드리지 않는다
                   # (사람이 직접 수행 — SKIP 판정만 기록). 그래서 관리자 권한·
                   # 해상도 게이트 대상에서 뺀다.
                   "run-wf14", "run-wf15", "run-xipl",
                   "run-xipl-01", "run-xipl-02", "run-xipl-03", "run-xipl-04", "run-xipl-05",
                   "run-xipl-06", "run-xipl-07", "run-sys3d", "run-auto",
                   "run-regression", "portability-check", "probe-preset3d",
                   "run-winupdate", "run-wu09"}
    if args.cmd in ui_commands:
        from core.display import normalize
        from core.result import TCResult, PASS, FAIL
        display = normalize(ctx.cfg)
        env = TCResult("AUTOMATION_ENVIRONMENT", "UI 자동화 실행 환경")
        # 환경 점검은 첫 FAIL에서 멈추면 안 된다. 권한·해상도·DPI·필수 경로 중
        # **무엇을 고쳐야 하는지 전부** 보여 주는 진단 명령이다. 전역
        # stop_tc_on_fail=True를 그대로 받으면 관리자 권한 False 한 건에서
        # StepFailed가 밖으로 새 리포트조차 남지 않았다(2026-08-25 실측).
        env.stop_on_fail = False
        env.add(0, "Primary display 1920x1080",
                PASS if display["actual"] == (1920, 1080) else FAIL,
                expected="1920x1080", actual=display)
        env.add(0, "Windows UI DPI 100%",
                PASS if display["dpi_ok"] else FAIL,
                expected="96 DPI (100%)", actual=f"{display['dpi']} DPI")
        from core import sysinfo
        elevated = sysinfo.is_elevated()
        env.add(0, "관리자 권한",
                PASS if elevated else FAIL,
                expected="관리자 권한 Python", actual=elevated)
        xipl_cfg = ctx.cfg.get("xipl") or {}
        required_paths = {
            "Viewer": ctx.cfg["viewer"]["exe"],
            "XIPL Studio": xipl_cfg.get("studio_exe", r"C:\XIPL\STUDIO_X64\XIPL.STUDIO.exe"),
            "XIPL Parameter": xipl_cfg.get("parameter_dir", r"C:\XIPL\PARAMETER"),
            "Tesseract OCR": xipl_cfg.get(
                "tesseract_exe", r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        }
        for label, path in required_paths.items():
            exists = os.path.exists(path)
            env.add(0, f"필수 경로 [{label}]", PASS if exists else FAIL,
                    expected=path, actual="존재" if exists else "없음")

        # DB 서비스는 회귀·UI TC 전체의 **전제**다. 꺼져 있으면 Viewer 가
        # `Database service is stopped.` 를 남기고 시작 단계에서 죽는다
        # (2026-08-26 실측 — 이전 설치가 남긴 SQL 인스턴스가 Manual/Stopped 로
        # 있는 PC 에 신규 설치를 하면 인스톨러가 MSSQL 설치를 건너뛰면서 이
        # 상태가 그대로 남는다). 그래서 실행 명령에서는 **되살리고**,
        # `portability-check` 는 진단 전용이라 **고치지 않고 알리기만** 한다.
        from core import dbreset
        sql_service = ctx.cfg.get("sql_service_name", "MSSQL$BELLALUN")
        if args.cmd == "portability-check":
            state = dbreset._service_state(sql_service)
            mode = dbreset._service_start_mode(sql_service)
            env.add(0, f"DB 서비스 [{sql_service}]",
                    PASS if state == "RUNNING" else FAIL,
                    expected="RUNNING / AUTO_START",
                    actual=f"{state} / {mode}",
                    note="정지 상태면 Viewer 가 시작 단계에서 종료된다. "
                         "실행 명령(run-*)은 이 상태를 자동으로 복구한다")
        else:
            recovered = dbreset.ensure_database_service(ctx)
            env.add(0, f"DB 서비스 [{sql_service}]",
                    PASS if recovered["after"] == "RUNNING" else FAIL,
                    expected="RUNNING",
                    actual=(recovered["after"]
                            + (f"  (자동 복구: {'; '.join(recovered['changed'])})"
                               if recovered["changed"] else "")),
                    note="꺼져 있으면 시작하고, 수동 시작이면 자동 시작으로 돌린다. "
                         "**무엇을 바꿨는지 이 줄에 남긴다** — 조용히 고치지 않는다")
            if recovered["changed"]:
                print("[환경 복구] DB 서비스: " + "; ".join(recovered["changed"]))

        if args.cmd == "portability-check":
            return finish(ctx, [env])
        if env.verdict == "FAIL":
            return finish(ctx, [env])
    if args.cmd == "probe-preset3d":
        return _probe_preset3d(ctx)
    if args.cmd == "run-regression":
        regression_started = datetime.now()
        print(f"[run-regression] 시작 {regression_started:%Y-%m-%d %H:%M:%S} — "
              "완료되면 Viewer 를 종료하고 결과 요약을 출력합니다.")
        results.extend(_basic_reset_stage(ctx))
        # **개정본 체크리스트의 TC 행 순서대로 수행한다**(사용자 요청 2026-08-20).
        # 체크리스트가 의존성 순서로 설계돼 있어서 행 순서 = 실행 순서가 된다.
        #   WF_03~15 는 DATA_FLOW_MWL_01 픽스처를 쓰고 WF_01·WF_02 가 그것을 만든다.
        #   WF_08 은 WF_03 이 만든 Print Overlay 를, WF_15 는 WF_03 이 만든
        #   Image Overlay 를 읽는다.
        # 설정을 바꾸는 TC 는 스스로 되돌리므로 순서를 미룰 필요가 없다 —
        #   WF_07 은 Auto Send 를, WF_13 은 로그인 계정을 finally 에서 원복한다
        #   (둘 다 실측으로 확인). 되돌리지 못하면 그 사실을 판정으로 남긴다.
        # **각 TC 를 `guarded()` 로 감싼다.** 진입 함수가 예외를 던져도 회귀는
        # 멈추지 않고 다음 TC 로 넘어가며, 그 TC 의 남은 Step 은 `finish()` 가
        # 미수행(FAIL)으로 채운다(2026-08-24 사용자 요청).
        #
        # 감싸지 않은 진입점이 실제로 있었다 — `install_01`/`install_02` 는
        # `except` 가 없는데 **회귀의 첫 단계**라, 거기서 죽으면 나머지 25개 TC 가
        # 아예 수행되지 않았다(2026-08-24 정적 감사).
        chain = _basic_chain_stages()
        selection = getattr(args, "selection", None)
        if selection:
            # 선택 회귀(REQ-SPEEDUP-002): 실행 기록·리포트에 범위를 남기고 고른 단계만 돈다.
            ctx.run_scope, ctx.selection = "selected", selection
            chain = _selected_chain_stages(chain, selection)
            print("  선택 실행(영향 TC+smoke) — 전체 회귀 아님: "
                  + ", ".join(selection["executed"]))
        # **전제 게이트** (2026-08-25 사용자 지시)
        #   "전제 준비부터 뻑나면 그냥 바로 전체 회귀를 종료해주라. 서버들이
        #    정상적으로 등록이 안되면 테스트의 의미가 없어."
        #
        # 21차 회귀가 정확히 그 낭비를 보여 줬다 — `DICOM_Server_Setup` 이 실패한
        # 뒤에도 80분을 더 돌며 19개 TC 를 연쇄 FAIL 로 채웠다. 전제가 깨지면
        # 이후 판정은 제품에 대해 아무것도 말해 주지 않는다.
        PRECONDITIONS = {"AUTOMATION_ENVIRONMENT_RESET", "DICOM_Server_Setup"}
        aborted_precondition = None
        # TC 단위 진행률을 work/regression_state.json 에 남긴다. 외부(Hub/Worker)가
        # Claude 를 깨우지 않고도 "지금 몇 번째 TC" 를 값싸게 읽을 수 있게 하기
        # 위함이다(2026-09-03 요청). 기록 실패가 회귀 자체를 막으면 안 된다.
        from core import automation_health as health
        total_tc = len(chain)
        for index, (fn, tc_id, title) in enumerate(chain, start=1):
            if _user_stop_requested(ctx, tc_id, index, total_tc):
                break
            from bellalunauto.runs import engine_progress
            engine_progress(ctx.root, os.environ.get('BELLALUN_QA_RUN'), tc_id, index, total_tc)
            tc_started = time.time()
            try:
                health.write_state(
                    ctx.root, "running", regression_pid=os.getpid(),
                    current_tc=tc_id, current_title=title,
                    index=index, total=total_tc,
                    tc_started=datetime.now().astimezone()
                    .isoformat(timespec="seconds"))
            except OSError:
                pass
            # REQ-VERDICT-006: WU 체인과 같은 단계 감시. 멈추면 증거를 남기고 Viewer·XIPL Studio를
            # 끝낸 뒤 이 단계를 BLOCKED 로 기록하고 다음 TC 로 간다.
            from core import wu_chain
            produced, trip = wu_chain.run_stage(fn, ctx, tc_id, title, guarded=guarded,
                                                before_kill=_wu_trip_evidence(ctx, tc_id))
            produced = _selected_stage_results(produced, tc_id, selection)
            results.extend(produced)
            if _user_stop_trip(trip):
                # 진행 중인 TC는 BLOCKED(사용자 안전 중단)로 남기고 바로 리포트·원상복원으로 간다.
                _user_stop_requested(ctx, tc_id, index, total_tc, interrupted=True)
                break
            if trip:
                trips = getattr(ctx, 'stage_trips', None) or {}
                trips[tc_id] = trip
                ctx.stage_trips = trips
                if tc_id not in PRECONDITIONS:
                    _wu_restart_after_trip(ctx, tc_id, trip)
            if getattr(ctx, 'execution_block', None):
                aborted_precondition = produced[0]
                break
            if not trip:
                recover_viewer_after_termination(
                    ctx, tc_id, produced, tc_started)
            if tc_id in PRECONDITIONS:
                broken = [x for x in produced if x.verdict in ("FAIL", "BLOCKED")]
                if broken:
                    aborted_precondition = broken[0]
                    break
        results.extend(_regression_scope_skips(ctx, results, selection))
        if aborted_precondition is None:
            # 환경 복원 결과도 전제다(사슬보다 앞에서 만들어진다).
            if any(x.tc_id == "AUTOMATION_ENVIRONMENT_RESET"
                   and x.verdict == "FAIL" for x in results):
                aborted_precondition = next(
                    x for x in results
                    if x.tc_id == "AUTOMATION_ENVIRONMENT_RESET")
        if aborted_precondition is not None:
            ctx.execution_incomplete = True
            fails = [f"Step {c.step} {c.title}: {c.actual}"
                     for c in aborted_precondition.checks if c.status == "FAIL"]
            print()
            print("!" * 74)
            print(f"  전제 준비 실패 — 전체 회귀를 중단합니다: "
                  f"{aborted_precondition.tc_id}")
            for line in fails[:6]:
                print(f"    - {str(line)[:160]}")
            print("  서버/환경이 준비되지 않으면 이후 판정은 제품에 대해 아무것도 "
                  "말해 주지 않습니다.")
            print("  조치 후 다시 실행하십시오: python run.py run-regression")
            print("!" * 74)
            shutdown = shutdown_viewer("전제 준비 실패로 회귀 중단")
            print(f"  viewer-shutdown: {shutdown}")
            elapsed = (datetime.now() - regression_started).total_seconds() / 60
            code = finish(ctx, results)
            announce_done(results, elapsed, LAST_REPORT_PATHS, label=regression_label(ctx))
            return code or 1
        if getattr(ctx, 'user_stop', None):
            # 안전 중단(REQ-QA-002): 실행한 TC만 리포트에 남긴다. 남은 TC는 체크리스트에 미수행으로 보인다.
            shutdown = shutdown_viewer("사용자 안전 중단")
            print(f"  viewer-shutdown: {shutdown}")
            elapsed = (datetime.now() - regression_started).total_seconds() / 60
            finish(ctx, results)
            announce_done(results, elapsed, LAST_REPORT_PATHS, label=regression_label(ctx))
            return USER_STOP_EXIT
        # **`AUTOMATION_3D_ACQUISITION_3DN/_3DW` 는 회귀에서 제외한다**
        # (2026-08-21 사용자 지시). 개정본 TC 가 아니고, 판정도 "장비 없이는
        # 확인 불가(MANUAL)"로 끝나 상세 결과에 실을 내용이 없다. 3D 촬영
        # 픽스처는 WF_02 가 이미 만들며, 이 보조 항목은 필요할 때
        # `python run.py run-sys3d` 로 단독 실행한다.
        #
        # **결과를 출력하기 전에 제품을 종료한다**(2026-08-24 사용자 요청).
        # 리포트를 읽는 동안 Viewer 가 화면을 점유하지 않게 하고, 다음 실행이
        # 깨끗한 콜드 스타트에서 시작하게 한다. 열린 검사는 Suspend 로 보존한다.
        shutdown = shutdown_viewer("전체 회귀 종료")
        print(f"  viewer-shutdown: {shutdown}")
        elapsed = (datetime.now() - regression_started).total_seconds() / 60
        code = finish(ctx, results)
        announce_done(results, elapsed, LAST_REPORT_PATHS, label=regression_label(ctx))
        return code
    if args.cmd == "run-winupdate":
        return _run_winupdate_chain(ctx, resume=bool(getattr(args, "resume", False)),
                                    with_basic=bool(getattr(args, "with_basic", False)))
    if args.cmd == 'run-wu09':
        return _run_wu09_single(ctx)
    if args.cmd in ("setup-dicom", "run-auto"):
        results.append(setup_all(ctx))
    elif args.cmd == "setup-storage":
        results.append(setup_all(ctx, {"Storage"}))
    elif args.cmd == "setup-print":
        results.append(setup_all(ctx, {"Print"}))
    if args.cmd in ("run-ui", "run-auto"):
        from tests.ui_flows import run_local_workflow
        results.extend(run_local_workflow(ctx))
    if args.cmd == "run-wf01":
        from tests.workflow01 import run as run_workflow01
        results.append(run_workflow01(ctx))
    if args.cmd == "run-wf02":
        from tests.workflow02 import run as run_workflow02
        results.append(run_workflow02(ctx))
    # 개정본 번호 기준. 2026-08-19에 재정렬했다 — 이전에는 Overlay가 wf04,
    # 2D Send가 wf05, Film Print가 wf03이었다(다른 체크리스트 번호였다).
    if args.cmd == "run-wf03":
        from tests.workflow03 import run as run_overlay
        results.extend(run_overlay(ctx))
    if args.cmd == "run-wf04":
        from tests.workflow04 import run as run_send
        results.extend(run_send(ctx))
    if args.cmd == "run-wf05":
        from tests.workflow05 import run as run_3d
        results.extend(run_3d(ctx))
    if args.cmd == "run-wf06":
        from tests.workflow06 import run as run_all_images
        results.extend(run_all_images(ctx))
    if args.cmd == "run-wf09":
        from tests.workflow09 import run as run_export
        results.extend(run_export(ctx))
    if args.cmd == "run-wf12":
        from tests.workflow12 import run as run_study_reject
        return finish(ctx, [run_study_reject(ctx)])

    if args.cmd == "run-wf13":
        from tests.workflow13 import run as run_account
        return finish(ctx, [run_account(ctx)])

    if args.cmd == "run-wf10":
        # 2026-08-21: 여기 있던 `from tests.workflow07 import run as run_emergency`
        # 를 지웠다. 쓰이지 않는 import 였는데, 같은 이름이 회귀 블록에도 있어
        # `main()` 전체에서 지역 이름이 되게 만들었다(자동 치환이 **첫 등장**을
        # 바꿔 놓은 흔적). 이것이 2026-08-20 에 회귀가 41분을 돌고 나서
        # `UnboundLocalError: cannot access local variable 'run_emergency'` 로
        # 죽은 원인이다. `tools/check_regression_names.py` 가 재발을 검사한다.
        from tests.workflow10 import run as run_hospital_code
        return finish(ctx, [run_hospital_code(ctx)])

    if args.cmd == "run-wf11":
        from tests.workflow11 import run as run_reject
        return finish(ctx, [run_reject(ctx)])

    if args.cmd == "run-wf14":
        from tests.workflow14 import run as run_setting_transfer
        return finish(ctx, [run_setting_transfer(ctx)])

    if args.cmd == "run-wf15":
        from tests.workflow15 import run as run_presend
        return finish(ctx, [run_presend(ctx)])

    if args.cmd == "run-wf16":
        from tests.workflow16 import run as run_kiosk
        return finish(ctx, [run_kiosk(ctx)])

    if args.cmd == "run-wf07":
        from tests.workflow07 import run as run_emergency
        return finish(ctx, [run_emergency(ctx)])

    if args.cmd == "run-wf08":
        from tests.workflow08 import run as run_film_print
        results.append(run_film_print(ctx))
    if args.cmd in ("run-xipl", "run-auto"):
        from tests.xipl_flows import run_xipl
        results.extend(run_xipl(ctx))
    elif args.cmd == "run-xipl-01":
        from tests.xipl_flows import _prepare, compatibility_01
        try:
            results.append(compatibility_01(ctx, _prepare(ctx)))
        except Exception as exc:
            from core.result import TCResult, FAIL
            r = TCResult("TC_XIPL_compatibility_01", "Viewer와 XIPL 표시값 비교")
            r.add(0, "Viewer 시험 데이터 및 Overlay 준비", FAIL, actual=str(exc), stop=False)
            results.append(r)
    elif args.cmd == "run-xipl-02":
        from tests.xipl_flows import _prepare, compatibility_02
        try:
            results.append(compatibility_02(ctx, _prepare(ctx)))
        except Exception as exc:
            from core.result import TCResult, FAIL
            r = TCResult("TC_XIPL_compatibility_02", "Viewer 2D Image Processing")
            r.add(0, "Viewer 시험 데이터 준비", FAIL, actual=str(exc), stop=False)
            results.append(r)
    elif args.cmd == "run-xipl-03":
        from tests.xipl_flows import _prepare, compatibility_03
        try:
            results.append(compatibility_03(ctx, _prepare(ctx)))
        except Exception as exc:
            from core.result import TCResult, FAIL
            r = TCResult("TC_XIPL_compatibility_03", "Viewer 3D Post Reconstruction")
            r.add(0, "Viewer 시험 데이터 준비", FAIL, actual=str(exc), stop=False)
            results.append(r)
    elif args.cmd == "run-xipl-04":
        from tests.xipl_flows import compatibility_04
        results.append(compatibility_04(ctx))
    elif args.cmd == "run-xipl-05":
        from tests.xipl_flows import compatibility_05
        results.append(compatibility_05(ctx))
    elif args.cmd == "run-xipl-07":
        from tests.xipl_flows import compatibility_07
        results.append(compatibility_07(ctx))
    elif args.cmd == "run-xipl-06":
        from tests.xipl_flows import _prepare, compatibility_06
        try:
            results.append(compatibility_06(ctx, _prepare(ctx)))
        except Exception as exc:
            from core.result import TCResult, FAIL
            r = TCResult("TC_XIPL_compatibility_06", "XIPL Parameter 저장 후 Viewer 적용")
            r.add(0, "Viewer 시험 데이터 준비", FAIL, actual=str(exc), stop=False)
            results.append(r)
    if args.cmd == "run-sys3d":
        from tests.system_compat import run as run_system_3d
        results.extend(run_system_3d(ctx))
    if args.cmd == "run-auto":
        from tests.install import install_01, install_02
        results[0:0] = [install_01(ctx), install_02(ctx)]
    return finish(ctx, results)


if __name__ == "__main__":
    sys.exit(main())
