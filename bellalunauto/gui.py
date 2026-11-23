"""한국어 배포 실행 화면. 제품 엔진은 별도 CLI 감시 프로세스로만 실행한다."""
from __future__ import annotations

import copy
from datetime import datetime
from ipaddress import IPv6Address
import os
from pathlib import Path, PureWindowsPath
import queue
import re
import shutil
import subprocess
import threading
import uuid
from typing import Any
from urllib.parse import urlsplit


DICOM_SETTINGS_TAB = "DICOM 서버 설정"
# (탭, 설정 경로, 표시명, 입력 종류). 폼에 없는 설정은 그대로 보존한다.
FIELDS = (
    ("제품 / DB", "viewer.exe", "Viewer 실행파일", "file"),
    ("제품 / DB", "install_dir", "Viewer 설치 폴더", "dir"),
    ("제품 / DB", "data_dir", "Viewer 데이터 폴더", "dir"),
    ("제품 / DB", "sql_server", "SQL Server 인스턴스", "text"),
    ("제품 / DB", "sql_service_name", "SQL 서비스 이름", "text"),
    ("XIPL / OCR", "xipl.studio_exe", "XIPL Studio 실행파일", "file"),
    ("XIPL / OCR", "xipl.parameter_dir", "XIPL Parameter 폴더", "dir"),
    ("XIPL / OCR", "xipl.tesseract_exe", "Tesseract OCR 실행파일", "file"),
    (DICOM_SETTINGS_TAB, "dicom.mwl_server_url", "MWL HTTP 주소", "url"),
    (DICOM_SETTINGS_TAB, "dicom.print_server_url", "Print HTTP 주소", "url"),
    (DICOM_SETTINGS_TAB, "dicom.storage_scp.api_url", "Storage HTTP 주소", "url"),
    (DICOM_SETTINGS_TAB, "dicom.print_scp.host", "Print 확인용 호스트", "text"),
    (DICOM_SETTINGS_TAB, "dicom.print_scp.ae_title", "Print 확인용 AE Title", "text"),
    (DICOM_SETTINGS_TAB, "dicom.print_scp.port", "Print 확인용 포트", "port"),
    (DICOM_SETTINGS_TAB, "dicom.storage_scp.host", "Storage 확인용 호스트", "text"),
    (DICOM_SETTINGS_TAB, "dicom.storage_scp.ae_title", "Storage 확인용 AE Title", "text"),
    (DICOM_SETTINGS_TAB, "dicom.storage_scp.port", "Storage 확인용 포트", "port"),
    ("시험 로그인", "viewer.login.id", "시험 계정 ID", "text"),
    ("시험 로그인", "viewer.login.password", "시험 계정 비밀번호", "password"),
    ("시험 자료", "checklist_xlsx", "기본기능 체크리스트", "file"),
    ("시험 자료", "winupdate_checklist_xlsx", "Windows Update 체크리스트", "file"),
    ("시험 자료", "baseline_dir", "승인 Baseline 폴더", "dir"),
    ("시험 자료", "knowledge_dir", "사양 / 매뉴얼 폴더", "dir"),
    ("보존 / 복원", "preservation.storage_dir", "보존 저장소 경로 (선택)", "storage_dir"),
)
_ACTIONS = {"run-regression", "run-winupdate", "selfcheck", "portability-check"}
_LEGACY_STORAGE_FIELDS = {"dicom.storage_scp.host", "dicom.storage_scp.ae_title", "dicom.storage_scp.port"}


def _get(config: dict, key: str, default: Any = "") -> Any:
    value: Any = config
    for part in key.split("."):
        if isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return default
    return value


def _set(config: dict, key: str, value: Any) -> None:
    parts = key.split(".")
    target = config
    for part in parts[:-1]:
        if isinstance(target, list):
            target = target[int(part)]
            continue
        if not isinstance(target.get(part), dict):
            if not isinstance(target.get(part), list):
                target[part] = {}
        target = target[part]
    target[parts[-1]] = value


def form_fields(config: dict) -> tuple:
    """실제 등록 서버 순서와 종류를 유지하며 기존 목록도 폼에서 편집한다."""
    fields = list(FIELDS)
    servers = _get(config, "dicom.servers_to_register", [])
    if isinstance(servers, list):
        for index, server in enumerate(servers):
            if not isinstance(server, dict):
                continue
            prefix = f"{server.get('kind', 'DICOM')} 등록 서버 {index + 1}"
            for key, label, kind in (("name", "이름", "text"), ("ip", "호스트", "text"),
                                     ("ae_title", "AE Title", "text"), ("port", "포트", "port")):
                fields.append((DICOM_SETTINGS_TAB, f"dicom.servers_to_register.{index}.{key}",
                               f"{prefix} {label}", kind))
    return tuple(fields)


def settings_fields(config: dict) -> tuple:
    """저장 주소는 설정 화면에서 호스트와 웹 포트로 표시한다."""
    from core.storagescp import registered_storage

    using_registration = registered_storage(_get(config, "dicom", {})) is not None
    fields = []
    for tab, key, label, kind in form_fields(config):
        if using_registration and key in _LEGACY_STORAGE_FIELDS:
            continue
        if kind == "url":
            service = label.split()[0]
            fields.extend(((tab, f"{key}.host", f"{service} 웹 호스트", "text"),
                           (tab, f"{key}.port", f"{service} 웹 포트", "port")))
        else:
            fields.append((tab, key, label, kind))
    return tuple(fields)


def _web_address(raw):
    try:
        url = urlsplit(raw or "")
        if url.scheme in {"http", "https"} and url.hostname and url.username is None:
            return url, str(url.port if url.port is not None else (443 if url.scheme == "https" else 80))
    except (AttributeError, TypeError, ValueError):
        pass
    return urlsplit("http://"), ""


def settings_values(config: dict) -> dict[str, str]:
    values = {}
    for _, key, _, kind in form_fields(config):
        value = _get(config, key)
        if kind == "url":
            url, port = _web_address(value)
            values[f"{key}.host"] = url.hostname or ""
            values[f"{key}.port"] = port
        else:
            values[key] = "" if value is None or (kind == "storage_dir" and not isinstance(value, str)) else str(value)
    return values


def merge_settings_values(config: dict, values: dict[str, str]) -> dict:
    current = settings_values(config)
    edited = {key: value for key, value in values.items() if current.get(key) != value}
    for _, key, label, kind in form_fields(config):
        if kind != "url":
            continue
        host_key, port_key = f"{key}.host", f"{key}.port"
        if host_key not in edited and port_key not in edited:
            continue
        host = edited.pop(host_key, current[host_key]).strip()
        port = edited.pop(port_key, current[port_key]).strip()
        if not host and not port:
            edited[key] = ""
            continue
        try:
            if ":" in host:
                host = f"[{IPv6Address(host.removeprefix('[').removesuffix(']'))}]"
            elif not host or not all(char.isalnum() or char in "-._" for char in host):
                raise ValueError
            if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
                raise ValueError
        except ValueError:
            raise ValueError(f"{label.split()[0]} 웹 호스트와 웹 포트(1~65535)를 확인하세요.") from None
        url, _ = _web_address(_get(config, key))
        default_port = "443" if url.scheme == "https" else "80"
        authority = host if url.port is None and port == default_port else f"{host}:{port}"
        edited[key] = url._replace(netloc=authority).geturl()
    return merge_form_config(config, edited)


def command_arguments(layout, action: str, *, stop_file=None) -> list[str]:
    """UAC 전환과 CWD 변경에도 동일한 설정을 선택한다."""
    if action not in _ACTIONS:
        raise ValueError("지원하지 않는 실행입니다. 과거 WU 결과 변환은 CLI를 사용하세요.")
    arguments = ["--workspace", str(Path(layout.workspace).resolve()), "--config",
                 str(Path(layout.config_path).resolve())]
    if stop_file is not None:
        arguments += ["--stop-file", str(Path(stop_file).resolve())]
    return arguments + [action]


def merge_form_config(config: dict, values: dict[str, str]) -> dict:
    """검증 후 복사본에 폼 값만 반영한다. 비밀번호는 공백도 보존한다."""
    merged = copy.deepcopy(config)
    field_types = {key: kind for _, key, _, kind in form_fields(config)}
    field_labels = {key: label for _, key, label, _ in form_fields(config)}
    for key, raw in values.items():
        if key not in field_types:
            raise ValueError("지원하지 않는 설정 항목입니다.")
        if field_types[key] == "storage_dir":
            if "preservation" in config and not isinstance(config["preservation"], dict):
                raise ValueError("보존 설정 형식을 확인하세요. 기존 값은 변경하지 않았습니다.")
            _validate_storage_directory(raw)
        value: Any = raw if field_types[key] == "password" else raw.strip()
        if field_types[key] == "port" and value:
            try:
                value = int(value)
                if not 1 <= value <= 65535:
                    raise ValueError
            except (ValueError, TypeError):
                raise ValueError(f"{field_labels[key]}: 1~65535 정수가 필요합니다.") from None
        if field_types[key] == "url" and value:
            try:
                parsed = urlsplit(value)
                valid = parsed.scheme in {"http", "https"} and bool(parsed.hostname) and not parsed.username and not parsed.password
                parsed.port
            except ValueError:
                valid = False
            if not valid:
                raise ValueError(f"{field_labels[key]}: 계정 정보를 포함하지 않은 HTTP(S) 주소가 필요합니다.")
        _set(merged, key, value)
    return merged


def _validate_storage_directory(value) -> None:
    """폼에서는 형식만 확인한다. 연결·쓰기·용량 확인은 실행 준비가 맡는다."""
    if not isinstance(value, str):
        raise ValueError("보존 저장소 경로: 문자열 또는 빈 값이 필요합니다.")
    value = value.strip()
    path = PureWindowsPath(value)
    unc_drive = path.drive.removeprefix("\\\\?\\UNC\\").strip("\\")
    missing_share = path.drive.startswith("\\\\") and "\\" not in unc_drive
    if value and (any(ord(char) < 32 for char in value) or not path.is_absolute() or missing_share):
        raise ValueError("보존 저장소 경로: 절대 폴더 경로나 UNC 공유 경로를 입력하세요.")


def validate_config(config: dict) -> list[str]:
    """제품 시험 시작 전 필수 설정만 확인한다. 실제 연결 점검은 CLI gate가 한다."""
    errors = []
    fields = form_fields(config)
    from core.storagescp import registered_storage
    if registered_storage(_get(config, "dicom", {})) is not None:
        fields = tuple(field for field in fields if field[1] not in _LEGACY_STORAGE_FIELDS)
    for _, key, label, kind in fields:
        value = _get(config, key)
        if kind == "storage_dir":
            try:
                if "preservation" in config and not isinstance(config["preservation"], dict):
                    raise ValueError("보존 설정 형식을 확인하세요.")
                _validate_storage_directory(value)
            except ValueError as error:
                errors.append(str(error))
            continue
        if value is None or not str(value).strip() or "REPLACE_ME" in str(value) or "SERVER_IP" in str(value):
            errors.append(f"{label}: 값을 입력하세요.")
        elif key.startswith("dicom.servers_to_register.") and key.endswith(".ip") and any(
                char in str(value) for char in ("/", "\\", " ", "@", "?", "#")):
            errors.append(f"{label}: 웹 주소 없이 호스트 이름 또는 IP만 입력하세요.")
    try:
        merge_form_config(config, {key: str(_get(config, key)) for _, key, _, kind in fields
                                   if kind in {"port", "url"}
                                   and _get(config, key) is not None and str(_get(config, key)).strip()})
    except ValueError as error:
        errors.append(str(error))
    return errors


VIEWER_DISPLAY_NAME = "Bellalun"
_UNINSTALL_KEYS = (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                   r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall")


def _uninstall_entries() -> list[dict]:
    """Windows 프로그램 목록(HKLM)을 읽기만 한다."""
    try:
        import winreg
    except ImportError:
        return []
    entries = []
    for base in _UNINSTALL_KEYS:
        try:
            root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base)
        except OSError:
            continue
        with root:
            index = 0
            while True:
                try:
                    name = winreg.EnumKey(root, index)
                except OSError:
                    break
                index += 1
                try:
                    with winreg.OpenKey(root, name) as key:
                        entry = {}
                        for field in ("DisplayName", "InstallLocation"):
                            try:
                                entry[field] = str(winreg.QueryValueEx(key, field)[0])
                            except OSError:
                                entry[field] = ""
                        entries.append(entry)
                except OSError:
                    continue
    return entries


def registered_viewer_locations() -> list[Path]:
    """이름이 정확히 Bellalun인 설치 항목의 위치. 비슷한 이름(BellalunAuto)은 제외한다."""
    return [Path(entry["InstallLocation"]) for entry in _uninstall_entries()
            if entry.get("DisplayName", "").strip() == VIEWER_DISPLAY_NAME
            and entry.get("InstallLocation", "").strip()]


def _single_viewer_location() -> Path | None:
    found = {}
    for location in registered_viewer_locations():
        if location.is_dir():
            resolved = location.resolve()
            found[os.path.normcase(str(resolved))] = resolved
    # 위치가 둘 이상이면 고르지 않는다. 사람이 PC별 설정에서 선택한다.
    return next(iter(found.values())) if len(found) == 1 else None


def detect_settings(config: dict) -> dict[str, str]:
    """읽기 전용 파일 탐지. 저장 없이 확인 폼에만 후보를 채운다."""
    values = {key: str(_get(config, key) or "") for _, key, _, _ in form_fields(config)}
    if not values["install_dir"]:
        location = _single_viewer_location()
        if location is not None:
            values["install_dir"] = str(location)
    candidates = {
        "viewer.exe": [Path(values["install_dir"]) / "VIEWER.exe"] if values["install_dir"] else [],
        "xipl.studio_exe": [Path("C:/XIPL/STUDIO_X64/XIPL.STUDIO.exe")],
        "xipl.parameter_dir": [Path("C:/XIPL/PARAMETER")],
        "xipl.tesseract_exe": [Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Tesseract-OCR/tesseract.exe"],
    }
    try:
        from core import product_env
        xipl_root = product_env.lookup(product_env.product_environment(), "XIPL_PATH")
    except Exception:
        xipl_root = None
    if xipl_root:
        candidates["xipl.studio_exe"].insert(0, Path(xipl_root) / "STUDIO_X64/XIPL.STUDIO.exe")
        candidates["xipl.parameter_dir"].insert(0, Path(xipl_root) / "PARAMETER")
    found_ocr = shutil.which("tesseract")
    if found_ocr:
        candidates["xipl.tesseract_exe"].insert(0, Path(found_ocr))
    for key, paths in candidates.items():
        if values[key] and Path(values[key]).exists():
            continue
        # Explicit values are kept even when a device is currently disconnected.
        if values[key]:
            continue
        for path in paths:
            if path.exists():
                values[key] = str(path.resolve())
                break
    return values


PRODUCT_DATA_MARKERS = ("Config", "Database")
SQL_INSTANCE = "BELLALUN"
# 이 PC의 기존 설정에서 가져오는 값. 경로는 다시 찾는다.
_CARRIED_KINDS = ("text", "url", "port", "password")


def _fixed_drive_roots() -> list[Path]:
    """고정 디스크만. USB(이동식)에 같은 이름 폴더가 있어도 제품 데이터로 보지 않는다."""
    if os.name != "nt":
        return []
    import ctypes
    import string
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
    kernel.GetDriveTypeW.restype = ctypes.c_uint
    return [Path(f"{letter}:\\") for letter in string.ascii_uppercase
            if kernel.GetDriveTypeW(f"{letter}:\\") == 3]


def _is_product_data_dir(path) -> bool:
    return bool(path) and all((Path(path) / name).is_dir() for name in PRODUCT_DATA_MARKERS)


def _detected_data_dir() -> Path | None:
    found = [root / "BellalunData" for root in _fixed_drive_roots()
             if _is_product_data_dir(root / "BellalunData")]
    return found[0].resolve() if len(found) == 1 else None


def _sql_instances() -> list[str]:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Microsoft SQL Server\Instance Names\SQL") as key:
            names, index = [], 0
            while True:
                try:
                    names.append(winreg.EnumValue(key, index)[0])
                except OSError:
                    return names
                index += 1
    except (ImportError, OSError):
        return []


def team_settings() -> dict | None:
    """사내 배포본에 들어 있는 팀 공통 서버·계정 설정(`resources/team-settings.json`)."""
    from .resources import load_team_settings
    from .runtime import _resources
    return load_team_settings(_resources())


def previous_config() -> dict | None:
    """이 PC에서 쓰던 BellalunAuto 설정. 기억한 폴더 → 예전 기본 폴더 → 예전 설치판 순서. 없으면 None."""
    from . import runtime
    base = runtime._preferences_dir()
    candidates = []
    try:
        saved = runtime._read_object(base / "preferences.json").get("workspace")
        if isinstance(saved, str) and Path(saved).is_absolute():
            candidates.append(Path(saved) / "config.json")
    except (OSError, ValueError):
        pass
    candidates.append(base / "workspace" / "config.json")
    # 2026-11-23 이전 설치판의 데이터 폴더(REQ-FRAME-003). 설치 프로그램이 못 옮긴 경우에도 설정을 잇는다.
    for program_files in {os.environ.get("ProgramW6432"), os.environ.get("ProgramFiles")} - {None}:
        candidates.append(Path(program_files) / "BellalunAuto" / runtime.LEGACY_INSTALL_WORKSPACE / "config.json")
    for path in candidates:
        try:
            if path.is_file():
                return runtime._read_object(path)
        except (OSError, ValueError):
            continue
    return None


def first_run_config(config: dict) -> dict:
    """첫 실행 폼을 열기 전에 찾은 로컬 경로만 반영한다. 서버·계정은 건드리지 않는다.

    첫 실행 설정은 배포 기본값뿐이다. 기본값의 예시 경로가 이 PC에 없으면 비운 뒤 탐지한다.
    """
    # 팀 공통 설정(배포본) 다음에 이 PC의 기존 설정을 적용한다. 이 PC 값이 이긴다.
    for previous in (team_settings(), previous_config()):
        if not previous:
            continue
        carried = {}
        for _, key, _, kind in form_fields(previous):
            value = _get(previous, key, None)
            if kind in _CARRIED_KINDS and value not in (None, "", "REPLACE_ME"):
                carried[key] = value if kind == "password" else str(value)
        servers = _get(previous, "dicom.servers_to_register", None)
        config = copy.deepcopy(config)
        if isinstance(servers, list) and servers:
            _set(config, "dicom.servers_to_register", copy.deepcopy(servers))
        known_keys = {key for _, key, _, _ in form_fields(config)}
        for key, value in carried.items():
            if key not in known_keys:
                continue
            try:
                # 값마다 따로 검증한다. 형식이 틀린 값 하나 때문에 첫 실행이 막히지 않게 건너뛴다.
                config = merge_form_config(config, {key: value})
            except ValueError:
                continue
    kinds = {key: kind for _, key, _, kind in form_fields(config)}
    blank = {}
    for key, kind in kinds.items():
        value = str(_get(config, key) or "")
        if kind in ("file", "dir") and value and not Path(value).exists():
            blank[key] = ""
    data_dir = str(_get(config, "data_dir") or "")
    if data_dir and not _is_product_data_dir(data_dir):
        blank["data_dir"] = ""
    if blank:
        config = merge_form_config(config, blank)
    found_data = _detected_data_dir() if not _get(config, "data_dir") else None
    if found_data is not None:
        config = merge_form_config(config, {"data_dir": str(found_data)})
    if SQL_INSTANCE in [name.upper() for name in _sql_instances()]:
        config = merge_form_config(config, {"sql_server": f".\\{SQL_INSTANCE}",
                                            "sql_service_name": f"MSSQL${SQL_INSTANCE}"})
    detected = detect_settings(config)
    changed = {key: value for key, value in detected.items()
               if value != str(_get(config, key) or "")}
    return merge_form_config(config, changed)


def prepare_first_run(layout) -> dict:
    """첫 실행: 찾은 값으로 설정을 저장하고 작업 폴더를 기억한다. 폼은 열지 않는다."""
    from . import runtime
    config = first_run_config(load_gui_config(layout))
    runtime.save_config(layout, config)
    if not runtime._compiled():
        # 설치판은 설치 폴더의 `작업`을 쓰므로 기억 파일을 덮어쓰지 않는다(이전 작업 폴더 설정을 보존).
        runtime.remember_workspace(layout.workspace)
    return config


def load_gui_config(layout) -> dict:
    """설치 자료 기본값을 폼과 실행 검증에도 동일하게 제공한다. 저장하지 않는다."""
    from .resources import bundled_config
    from .runtime import load_config
    return bundled_config(load_config(layout), layout.resource_dir)


def secret_redactor(config: dict):
    secrets = set()

    def visit(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if any(word in key.lower() for word in ("password", "passwd", "secret", "token", "api_key")) and isinstance(item, str) and item:
                    secrets.add(item)
                else:
                    visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)
    visit(config)

    def scrub(text: str) -> str:
        for secret in sorted(secrets, key=len, reverse=True):
            text = text.replace(secret, "[비공개]")
        return re.sub(r'(?i)((?:password|passwd|secret|token|api_key)[\"\']?\s*[:=]\s*)(?:"[^"\r\n]*"|\'[^\'\r\n]*\'|[^\s,;}]+)',
                      r"\1[비공개]", text)
    return scrub


class RunController:
    """Tk와 독립적인 단일 자식 수명/로그 관리. PC 전역 잠금은 CLI가 소유한다."""

    def __init__(self, layout, config: dict):
        self.layout = layout
        self.config = config
        self.process = None
        self.reader = None
        self.log_path = None
        self.stop_path = None
        self.record = None
        self.lines: queue.Queue[str] = queue.Queue()

    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def start(self, action: str, *, consent=False, plan=None) -> None:
        from .runtime import child_command
        if self.running:
            raise RuntimeError("이미 실행 중입니다. 현재 작업 종료 후 실행하세요.")
        if action in {"run-regression", "run-winupdate"} and consent is not True:
            raise ValueError("시험 시작 전에 변경 범위에 직접 동의해야 합니다.")
        self.record = None
        if action in {"run-regression", "run-winupdate"}:
            from core.run_preparation import validate_preparation
            validate_preparation(action, (plan or {}).get('preparation_checked', []),
                                 without_usb=(plan or {}).get('without_usb') is True)
            from .runs import RunRecord
            self.record = RunRecord.create(self.layout.workspace, action, plan or {}, consent=True)
        self.stop_path = Path(self.layout.workspace) / "work" / f"stop-{uuid.uuid4().hex}.json"
        try:
            arguments = command_arguments(self.layout, action, stop_file=self.stop_path)
            if action == 'run-winupdate':
                arguments.append('--prepared')
                if (plan or {}).get('without_usb') is True:
                    arguments.append('--without-usb')
            if self.record:
                arguments = ['--run-id', self.record.data['run_id']] + arguments
            self.start_argv(child_command(arguments))
        except (OSError, ValueError, RuntimeError):
            if self.record:
                self.record.finish(-1)
            raise

    def start_argv(self, argv: list[str]) -> None:
        if self.running:
            raise RuntimeError("이미 실행 중입니다. 현재 작업 종료 후 실행하세요.")
        if self.reader is not None and self.reader.is_alive():
            raise RuntimeError("이전 실행 로그를 마무리하고 있습니다.")
        log_dir = Path(self.layout.workspace) / "Log"
        log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = log_dir / ("BellalunAuto-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".log")
        environment = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        if self.record:
            environment['BELLALUN_QA_RUN'] = self.record.data['run_id']
        self.process = subprocess.Popen(
            argv, cwd=str(self.layout.workspace), env=environment,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        scrub = secret_redactor(self.config)
        stream = self.process.stdout
        path = self.log_path

        def read_output():
            try:
                with path.open("w", encoding="utf-8", newline="\n") as output:
                    for line in stream:
                        safe_line = scrub(line)
                        output.write(safe_line)
                        output.flush()
                        # Tk Text의 줄바꿈 계산은 수십만 자의 한 줄에서 오래 멈춘다.
                        # 파일에는 원문을 보존하고 화면으로 보내는 길이만 제한한다.
                        notice = ' … [화면 표시 생략 · 전체 로그는 로그 파일에서 확인]\n'
                        shown = (safe_line[:4096 - len(notice)] + notice
                                 if len(safe_line) > 4096 else safe_line)
                        self.lines.put(shown)
            except OSError:
                self.lines.put("로그 파일을 기록하지 못했습니다. 작업 폴더 권한과 디스크 공간을 확인하세요.\n")
            finally:
                stream.close()
        self.reader = threading.Thread(target=read_output, daemon=True)
        self.reader.start()

    def drain(self) -> list[str]:
        lines = []
        while True:
            try:
                lines.append(self.lines.get_nowait())
            except queue.Empty:
                return lines

    def stop(self) -> None:
        if not self.running:
            return
        if self.record:
            self.record.request_stop()
        process = self.process
        if self.stop_path is not None:
            self.stop_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.stop_path.with_suffix(".tmp")
            temporary.write_text('{"stop": true}\n', encoding="utf-8")
            os.replace(temporary, self.stop_path)
            try:
                # Guardian cleans its worker tree and Viewer before returning.
                process.wait(timeout=20)
                return
            except subprocess.TimeoutExpired:
                pass
        # Last resort targets only this child's tree, never a global image name.
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=10,
                           check=False)
        else:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def _settings_dialog(root, layout, config: dict, *, first_run=False):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from .runtime import save_config

    dialog = tk.Toplevel(root)
    dialog.title("BellalunAuto · PC별 설정")
    dialog.geometry("850x650")
    dialog.transient(root)
    dialog.grab_set()
    result = []
    ttk.Label(dialog, text="설정은 이 PC의 작업 폴더에만 저장합니다. 저장 전에는 파일을 변경하지 않습니다.", padding=10).pack(anchor="w")
    if first_run:
        ttk.Label(dialog, text="처음 실행입니다. 경로와 시험 계정을 확인하고 설정 저장을 누르세요. 시험은 자동 시작하지 않습니다.").pack(anchor="w", padx=10)
    notebook = ttk.Notebook(dialog)
    notebook.pack(fill="both", expand=True, padx=10, pady=8)
    tabs = {}
    variables = {}
    status = {}
    rows = {}
    fields = settings_fields(config)
    initial = settings_values(config)
    host_keys = [key for tab, key, _, _ in fields
                 if tab == DICOM_SETTINGS_TAB and key.endswith((".ip", ".host"))]

    def browse(key, kind):
        selected = (filedialog.askdirectory(parent=dialog) if kind in {"dir", "storage_dir"}
                    else filedialog.askopenfilename(parent=dialog))
        if selected:
            variables[key].set(selected)

    def refresh_status():
        for _, key, _, kind in fields:
            value = variables[key].get()
            if kind == "storage_dir":
                status[key].set("준비 시 확인" if value.strip() else "로컬 보존")
            elif kind in {"file", "dir"}:
                status[key].set("확인됨" if value and Path(value).exists() else "미확인")
            else:
                status[key].set("입력됨" if value else "미입력")

    def apply_common_host():
        host = common_host.get().strip()
        if host:
            for key in host_keys:
                variables[key].set(host)
            refresh_status()

    for tab_name, key, label, kind in fields:
        if tab_name not in tabs:
            panel = ttk.Frame(notebook, padding=12)
            notebook.add(panel, text=tab_name)
            rows[tab_name] = 0
            if tab_name == DICOM_SETTINGS_TAB:
                canvas = tk.Canvas(panel, highlightthickness=0)
                scrollbar = ttk.Scrollbar(panel, orient="vertical", command=canvas.yview)
                canvas.configure(yscrollcommand=scrollbar.set)
                scrollbar.pack(side="right", fill="y")
                canvas.pack(side="left", fill="both", expand=True)
                panel = ttk.Frame(canvas)
                window = canvas.create_window((0, 0), window=panel, anchor="nw")
                panel.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
                canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
                hosts = {initial[host_key] for host_key in host_keys}
                common_host = tk.StringVar(value=hosts.pop() if len(hosts) == 1 else "")
                ttk.Label(panel, text="공통 호스트").grid(row=0, column=0, sticky="w", padx=4, pady=8)
                ttk.Entry(panel, textvariable=common_host).grid(row=0, column=1, sticky="ew", padx=4)
                ttk.Button(panel, text="전체 호스트에 적용", command=apply_common_host).grid(row=0, column=2, columnspan=2, padx=4)
                rows[tab_name] = 1
            tabs[tab_name] = panel
            panel.columnconfigure(1, weight=1)
        tab = tabs[tab_name]
        row = rows[tab_name]
        rows[tab_name] += 1
        ttk.Label(tab, text=label).grid(row=row, column=0, sticky="w", padx=4, pady=8)
        variables[key] = tk.StringVar(value=initial[key])
        ttk.Entry(tab, textvariable=variables[key], show="●" if kind == "password" else "").grid(row=row, column=1, sticky="ew", padx=4, pady=8)
        if kind in {"file", "dir", "storage_dir"}:
            ttk.Button(tab, text="찾기", command=lambda k=key, t=kind: browse(k, t)).grid(row=row, column=2, padx=4)
        status[key] = tk.StringVar()
        ttk.Label(tab, textvariable=status[key], width=9).grid(row=row, column=3, padx=4)

    ttk.Label(tabs["보존 / 복원"], text="비우면 기존 로컬 보존을 사용합니다. 입력하면 공용 보존과 차이 복원을 사용합니다.\n"
              "저장 시 연결하지 않으며 시험 준비에서 연결·용량을 별도로 확인합니다.",
              wraplength=700).grid(row=1, column=0, columnspan=4, sticky="w", padx=4, pady=12)

    def detect():
        try:
            draft = merge_settings_values(config, {key: value.get() for key, value in variables.items()})
        except ValueError as error:
            messagebox.showerror("입력 확인", str(error), parent=dialog)
            return
        detected = detect_settings(draft)
        for _, key, _, kind in fields:
            if kind in {"file", "dir"}:
                variables[key].set(detected[key])
        refresh_status()
        messagebox.showinfo("자동 탐지", "로컬 파일 후보를 폼에 채웠습니다. 서버·계정·SQL 서비스 값은 직접 확인하세요. 저장을 눌러야 반영됩니다.", parent=dialog)

    def save():
        try:
            updated = merge_settings_values(config, {key: value.get() for key, value in variables.items()})
            errors = validate_config(updated)
            if errors and not messagebox.askyesno("미완성 설정 저장", "아래 항목을 나중에 입력할 수 있습니다. 현재 설정을 저장할까요?\n\n" + "\n".join(errors), parent=dialog):
                return
            save_config(layout, updated)
        except (ValueError, OSError) as error:
            messagebox.showerror("설정 저장 실패", secret_redactor(config)(str(error)), parent=dialog)
            return
        result.append(updated)
        dialog.destroy()

    actions = ttk.Frame(dialog, padding=10)
    actions.pack(fill="x")
    ttk.Button(actions, text="자동 탐지 / 입력 확인", command=detect).pack(side="left")
    ttk.Button(actions, text="취소", command=dialog.destroy).pack(side="right")
    ttk.Button(actions, text="설정 저장", command=save).pack(side="right", padx=8)
    refresh_status()
    root.wait_window(dialog)
    return result[0] if result else None


def config_error_text(layout, error) -> str:
    """손상된 설정의 위치와 원인을 알린다. 파일은 바꾸지 않는다."""
    return (f"설정 파일을 읽지 못했습니다.\n\n위치: {layout.config_path}\n원인: {type(error).__name__}: {error}\n\n"
            "파일은 바꾸지 않았습니다. JSON 형식을 고치거나 파일 이름을 바꾼 뒤 다시 여세요. "
            "이름을 바꾸면 처음 실행처럼 이 PC의 값을 다시 찾아 저장합니다.")


def recover_start(error, unattended=None) -> int:
    """화면 시작 전 경로 오류. 작업 폴더 기억이 손상되면 다시 고르게 하고, 취소하면 아무것도 바꾸지 않는다."""
    import tkinter as tk
    from tkinter import filedialog, messagebox
    from .runtime import PreferencesError, replace_corrupt_preferences, resolve_layout

    root = tk.Tk()
    root.withdraw()
    try:
        if not isinstance(error, PreferencesError):
            messagebox.showerror("BellalunAuto 시작 실패", f"{error}\n\n설치를 다시 하거나 작업 폴더 접근 권한을 확인하세요.", parent=root)
            return 2
        if not messagebox.askokcancel(
                "작업 폴더 기억 손상",
                f"{error}\n\n작업 폴더를 다시 선택하세요. 기존 파일은 '손상-날짜' 이름으로 보관합니다.\n"
                "취소하면 아무것도 바꾸지 않고 종료합니다.", parent=root):
            return 2
        while True:
            chosen = filedialog.askdirectory(parent=root, title="BellalunAuto 작업 폴더 다시 선택 (설정·결과·증거·로그)", mustexist=False)
            if not chosen:
                return 2
            try:
                # 먼저 검증한다. 쓸 수 없는 폴더면 기억 파일을 바꾸지 않고 다시 고르게 한다.
                layout = resolve_layout(workspace=chosen)
                replace_corrupt_preferences(chosen)
                break
            except (OSError, ValueError) as problem:
                messagebox.showerror("작업 폴더를 쓸 수 없음", f"{chosen}\n\n{problem}\n\n다른 폴더를 고르세요. 기존 파일은 바꾸지 않았습니다.", parent=root)
    finally:
        root.destroy()
    return launch(layout, workspace_chosen=True, unattended=unattended)


def workspace_error_text(workspace, error) -> str:
    return (f"작업 폴더를 사용할 수 없습니다.\n\n위치: {workspace}\n원인: {type(error).__name__}: {error}\n\n"
            "설치판은 설치 폴더 아래 '작업' 폴더를 씁니다. 쓰기 권한이 없으면 Setup을 다시 실행해 권한을 복구하세요. "
            "포터블은 쓰기 가능한 폴더(예: D:\\BellalunAuto)에 풀어 실행하세요. 기존 파일은 바꾸지 않았습니다.")


def launch(layout, workspace_chosen=False, unattended=None) -> int:
    """Tk 이벤트 루프. 호출만으로 제품 시험이나 DB 복원을 시작하지 않는다.

    `unattended`는 무인 신호의 출처(`option`·`environment`)이고 없으면 사람 실행이다(REQ-FOLLOWUP-003).
    """
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk
    from . import __version__
    from .auto_close import CompletionAutoClose, mode_label
    from .runtime import resolve_layout

    root = tk.Tk()
    root.withdraw()
    def set_title(seconds=None):
        root.title(f"BellalunAuto {__version__} · {mode_label(unattended, seconds)}")
    set_title()
    root.geometry("960x720")
    first_run = not Path(layout.config_path).exists()
    # 설치판은 설치 폴더 아래 `작업`을 쓰므로 고르지 않는다. 소스 실행만 처음 한 번 고른다.
    from .runtime import _compiled
    if first_run and not workspace_chosen and not _compiled():
        chosen = filedialog.askdirectory(parent=root, title="BellalunAuto 작업 폴더 선택 (설정·결과·증거·로그)", initialdir=str(layout.workspace), mustexist=False)
        if not chosen:
            root.destroy()
            return 0
        try:
            layout = resolve_layout(workspace=chosen, resource_dir=layout.resource_dir)
        except (OSError, ValueError) as error:
            messagebox.showerror("작업 폴더 확인", workspace_error_text(chosen, error), parent=root)
            root.destroy()
            return 1
    try:
        # 첫 실행은 폼 없이 이 PC에서 찾은 값을 저장한다(사용자 결정 2026-11-05).
        config = prepare_first_run(layout) if first_run else load_gui_config(layout)
    except (OSError, ValueError) as error:
        text = workspace_error_text(layout.workspace, error) if first_run else config_error_text(layout, error)
        messagebox.showerror("작업 폴더 확인" if first_run else "설정 불러오기 실패", text, parent=root)
        root.destroy()
        return 1
    controller = RunController(layout, config)
    root.deiconify()
    ttk.Label(root, text=f"BellalunAuto {__version__}", font=("맑은 고딕", 19, "bold"), padding=12).pack(anchor="w")
    ttk.Label(root, text=f"작업 폴더: {layout.workspace}", wraplength=920).pack(anchor="w", padx=12)
    ttk.Label(root, text="체크리스트를 선택하면 해당 자동화만 실행합니다. 제품 시험 중에는 마우스·키보드 사용을 피하세요.", padding=12).pack(anchor="w")
    toolbar = ttk.Frame(root, padding=10)
    toolbar.pack(fill="x")
    buttons = []
    status = tk.StringVar(value="대기 중 · 수행할 체크리스트를 선택하세요.")
    ttk.Label(root, textvariable=status, padding=10, wraplength=960).pack(anchor="w")
    countdown = tk.StringVar(value=mode_label(unattended))
    ttk.Label(root, textvariable=countdown, padding=6).pack(anchor='w', padx=4)

    def show_countdown(seconds):
        countdown.set(mode_label(unattended) if seconds is None
                      else f'체크리스트 실행이 끝났습니다. {seconds}초 후 이 창을 닫습니다.')
        set_title(seconds)
        auto_close_button.configure(state='disabled' if seconds is None else 'normal')

    finished_run = [None]
    unseen_run = [None]

    def close_after_countdown():
        # 창을 먼저 숨긴 뒤 알린다. 알림·기록 실패는 창 닫기를 막지 않는다.
        from .completion_notice import show
        record = finished_run[0]
        try:
            root.withdraw()
        except tk.TclError:
            pass
        if record is not None:
            notification = show(record.data)
            try:
                record.record_auto_close({'mode': 'unattended', 'signal': unattended, 'notification': notification})
            except (OSError, ValueError):
                pass
        root.destroy()

    def mark_seen(record):
        try:
            record.mark_result_seen()
        except (OSError, ValueError):
            status.set('결과 확인 표시를 저장하지 못했습니다. 작업 폴더 권한을 확인하세요.')

    def on_input(event=None):
        # 카운트다운 중 사람의 클릭·스크롤·키 입력은 그 회차의 자동 닫기를 취소한다.
        if auto_close.interaction() and finished_run[0] is not None:
            mark_seen(finished_run[0])
        # 무인 화면은 에이전트 클릭과 사람 입력을 가릴 수 없어 확인 표시를 바꾸지 않는다.
        if not unattended and unseen_run[0] is not None:
            mark_seen(unseen_run[0])
            unseen_run[0] = None

    auto_close = CompletionAutoClose(root, close_after_countdown, show_countdown, unattended=bool(unattended))
    for sequence in ('<ButtonPress>', '<KeyPress>', '<MouseWheel>'):
        root.bind(sequence, on_input, add='+')
    progress = ttk.Progressbar(root, mode="indeterminate")
    progress.pack(fill="x", padx=12)
    output = scrolledtext.ScrolledText(root, wrap="word", height=22, state="disabled", font=("Consolas", 10))
    output.pack(fill="both", expand=True, padx=12, pady=10)
    active = [False]
    stopping = threading.Event()
    close_requested = [False]

    def append(text):
        output.configure(state="normal")
        output.insert("end", text)
        if int(output.index("end-1c").split(".")[0]) > 2000:
            output.delete("1.0", "500.0")
        output.see("end")
        output.configure(state="disabled")

    def set_busy(value):
        for button in buttons:
            button.configure(state="disabled" if value else "normal")
        stop_button.configure(state="normal" if value else "disabled")
        if value:
            progress.start(15)
        else:
            progress.stop()

    def run(action):
        if controller.running:
            return
        if action in {"run-regression", "run-winupdate"}:
            errors = validate_config(controller.config)
            if errors:
                messagebox.showerror("PC별 설정 확인", "시험 전 아래 항목을 입력하세요.\n\n" + "\n".join(errors), parent=root)
                return
        plan = None
        try:
            if action in {"run-regression", "run-winupdate"}:
                from .runplan import build_plan
                from .qa_dialogs import confirm_plan
                status.set('실행 계획과 Baseline 해시를 확인하고 있습니다…')
                root.update_idletasks()
                plan = build_plan(layout, controller.config, action)
                if not confirm_plan(root, plan, layout=layout, open_config=settings):
                    status.set('실행 전 확인을 취소했습니다. 시험을 시작하지 않았습니다.')
                    return
            controller.start(action, consent=plan is not None, plan=plan)
        except (OSError, ValueError, RuntimeError) as error:
            messagebox.showerror("실행 실패", secret_redactor(controller.config)(str(error)), parent=root)
            return
        active[0] = True
        set_busy(True)
        status.set(f"실행 중: {action} · 로그: {controller.log_path.name}")
        append(f"\n실행 시작: {action}\n")

    def prepare():
        from .qa_dialogs import show_diagnostics
        show_diagnostics(root, layout, settings)

    # selfcheck와 portability-check는 같은 점검이라 화면에는 하나만 둔다(REQ-DIST-002).
    for label, action in (("준비 점검", "selfcheck"), ("기본기능 체크리스트 자동화 수행", "run-regression"), ("Windows Update 체크리스트 자동화 수행", "run-winupdate")):
        callback = prepare if action == 'selfcheck' else lambda selected=action: run(selected)
        button = ttk.Button(toolbar, text=label, command=auto_close.command(callback))
        button.pack(side="left", padx=4)
        buttons.append(button)

    def settings():
        updated = _settings_dialog(root, layout, controller.config)
        if updated is not None:
            controller.config = updated
            status.set("PC별 설정을 저장했습니다. 시험을 선택하세요.")

    footer = ttk.Frame(root, padding=10)
    footer.pack(fill="x")
    settings_button = ttk.Button(footer, text="PC별 설정", command=auto_close.command(settings))
    settings_button.pack(side="left", padx=4)
    buttons.append(settings_button)

    def open_results():
        folder = Path(layout.workspace) / "Reports"
        folder.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(str(folder))
        except OSError:
            messagebox.showerror("결과 폴더", "결과 폴더를 열 수 없습니다. 작업 폴더의 Reports를 확인하세요.", parent=root)
    ttk.Button(footer, text="결과 폴더 열기", command=auto_close.command(open_results)).pack(side="left", padx=4)

    def open_execution_log():
        path = controller.log_path
        try:
            if path and path.is_file():
                os.startfile(str(path))
            else:
                logs = layout.workspace / "Log"
                logs.mkdir(exist_ok=True)
                os.startfile(str(logs))
        except OSError:
            messagebox.showerror("실행 로그 열기", f"작업 폴더의 Log에 접근할 수 없습니다.\n{layout.workspace}", parent=root)

    ttk.Button(footer, text="실행 로그 열기", command=auto_close.command(open_execution_log)).pack(side="left", padx=4)
    def selected_record():
        from .runs import latest_run
        return controller.record or latest_run(layout.workspace)

    def review():
        from .qa_dialogs import review_run
        record = selected_record()
        if record:
            review_run(root, record)
        else:
            messagebox.showinfo('수동 검토', '저장된 실행 기록이 없습니다.', parent=root)

    def share():
        from .qa_dialogs import share_run
        record = selected_record()
        if record:
            share_run(root, record)
        else:
            messagebox.showinfo('공유 ZIP', '저장된 실행 기록이 없습니다.', parent=root)
    results_bar = ttk.Frame(root, padding=8)
    results_bar.pack(fill='x')
    for label, callback in (('수동 검토', review), ('공유 ZIP', share)):
        button = ttk.Button(results_bar, text=label, command=auto_close.command(callback))
        button.pack(side='left', padx=4)
        buttons.append(button)
    ttk.Button(footer, text="버전", command=auto_close.command(
        lambda: messagebox.showinfo("버전", f"BellalunAuto {__version__}", parent=root))).pack(side="left", padx=4)
    auto_close_button = ttk.Button(results_bar, text='자동 닫기 멈춤', command=auto_close.cancel, state='disabled')
    auto_close_button.pack(side='left', padx=4)
    ttk.Label(footer, text="과거 WU 결과 변환은 CLI 명령을 사용하세요.").pack(side="left", padx=12)

    def stop():
        if stopping.is_set():
            return
        stopping.set()
        status.set("실행 중단 및 자식 프로세스 정리 중…")
        stop_button.configure(state="disabled")

        def request_stop():
            try:
                controller.stop()
            except (OSError, subprocess.TimeoutExpired):
                controller.lines.put("자식 프로세스 종료를 확인하지 못했습니다. 로그를 확인하세요.\n")
            finally:
                stopping.clear()
        threading.Thread(target=request_stop, daemon=True).start()
    stop_button = ttk.Button(footer, text="실행 중단", command=auto_close.command(stop), state="disabled")
    stop_button.pack(side="right")

    def poll():
        for line in controller.drain():
            append(line)
        if active[0] and not controller.running and (controller.reader is None or not controller.reader.is_alive()):
            for line in controller.drain():
                append(line)
            code = controller.process.returncode
            finished_record = None
            if controller.record:
                try:
                    controller.record.finish(code)
                    data = controller.record.data
                    counts = ' / '.join(f'{key} {value}' for key, value in data.get('verdicts', {}).items())
                    labels = {'completed': '자동 실행 완료', 'stopped': '중단', 'abnormal': '비정상 종료', 'uac_cancelled': 'UAC 취소 — 시험 시작 안 함'}
                    status.set(f"{data['run_id']} · {labels.get(data['status'], data['status'])} · {counts}\n"
                               f"{data.get('summary', '')}\n{data['review_status']} · 다음 행동: {data['next_action']}")
                    append(f"\n실행 기록: {controller.record.path}\n보고서: " + '\n'.join(data['reports']) + '\n')
                    finished_record = data
                except (OSError, ValueError) as error:
                    status.set(f'실행 기록 저장 실패: {type(error).__name__} · 작업 폴더 권한과 보고서를 확인하세요.')
            elif code == 1223:
                status.set("시험을 시작하지 않았습니다 · UAC를 취소했습니다. 제품·DB는 바뀌지 않았습니다.")
            else:
                status.set(f"실행 종료 · 종료 코드 {code} · 새 리포트의 TC별 판정을 확인하세요.")
            active[0] = False
            set_busy(False)
            if controller.record is not None and finished_record is None:
                # 앞서 받은 닫기 요청으로 저장 오류 화면을 없애지 않는다.
                close_requested[0] = False
            if close_requested[0]:
                auto_close.cancel()
                root.destroy()
                return
            if finished_record is not None:
                finished_run[0] = controller.record
                armed = auto_close.start(finished_record)
                try:
                    controller.record.annotate(launch_mode={'mode': 'unattended' if unattended else 'human',
                                                            'signal': unattended})
                    if not armed and not unattended:
                        # 사람 실행은 결과 창이 사람이 닫을 때까지 남는다.
                        controller.record.mark_result_seen()
                except (OSError, ValueError):
                    status.set('실행 방식 기록을 저장하지 못했습니다. 작업 폴더 권한을 확인하세요.')
        if not stopping.is_set() and controller.running:
            stop_button.configure(state="normal")
            if controller.record:
                try:
                    detail = controller.record.refresh_progress()
                    data = controller.record.data
                    status.set(f"{data['run_id']} · 현재 {detail.get('current_tc', '준비 중')} · "
                               f"완료 {detail.get('completed', 0)}/{detail.get('total') or '?'} · "
                               f"경과 {detail['elapsed_seconds']}초 · 중단 요청 {data['stop_requested']}")
                except (OSError, ValueError):
                    status.set('진행 기록을 읽거나 저장하지 못했습니다. 로그와 작업 폴더 권한을 확인하세요.')
        root.after(200, poll)

    def close():
        auto_close.cancel()
        if controller.running:
            if not messagebox.askyesno("실행 중 종료", "시험을 중단하고 이 실행의 자식 프로세스를 정리한 뒤 종료할까요?", parent=root):
                return
            close_requested[0] = True
            stop()
            return
        if active[0]:
            close_requested[0] = True
            status.set('로그와 최종 실행 기록을 마무리한 뒤 창을 닫습니다…')
            return
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(200, poll)
    try:
        from .completion_notice import primary_report, verdict_totals
        from .runs import latest_unseen
        unseen_run[0] = latest_unseen(layout.workspace)
    except (OSError, ValueError):
        unseen_run[0] = None
    if unseen_run[0] is not None:
        data = unseen_run[0].data
        notice = (f"확인하지 않은 마지막 실행 결과 · {data['run_id']} · {verdict_totals(data.get('verdicts'))}\n"
                  f"리포트: {primary_report(data.get('reports')) or '없음'}")
        status.set(notice)
        append(notice + '\n')
    if first_run:
        status.set("PC별 설정을 자동으로 찾아 저장했습니다. 준비 점검의 [FAIL] 행만 PC별 설정에서 채우세요.")
        # 조회 전용 점검이라 바로 보여 준다. 시험·DB 복원은 시작하지 않는다.
        root.after(300, prepare)
    root.mainloop()
    return 0
