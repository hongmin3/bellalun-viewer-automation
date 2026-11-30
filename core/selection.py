# -*- coding: utf-8 -*-
"""기본기능·Windows Update 선택 회귀의 선택 해석. SPEC REQ-SPEEDUP-002.

선택한 TC에 smoke·전제·선행 TC를 더해 기본 전체와 같은 체크리스트 순서로 돌려준다.
제품을 조작하지 않으므로 Context 생성 전에 입력을 거부할 수 있다.
"""
import re

#: 기본 전체 사슬의 단계 ID(`run._basic_chain_stages`와 같은 순서). 기준 상태 복원은 사슬 밖 첫 단계다.
BASIC_CHAIN_IDS = (
    "TC_Basic_Install_01", "TC_Basic_Install_02", "DICOM_Server_Setup",
    *(f"TC_Basic_WorkFlow_{i:02}" for i in range(1, 17)),
    "TC_XIPL_compatibility",
)
#: 언제나 실행하는 전제(전제 게이트, `run-regression`의 PRECONDITIONS).
PRECONDITIONS = ("DICOM_Server_Setup",)
#: 언제나 실행하는 짧은 smoke.
SMOKE = ("TC_Basic_Install_02", "TC_Basic_WorkFlow_01")
XIPL_STAGE = "TC_XIPL_compatibility"
XIPL_CASE_IDS = tuple(f"{XIPL_STAGE}_{i:02}" for i in range(1, 8))
BASIC_CASE_IDS = tuple(tc for tc in BASIC_CHAIN_IDS
                       if tc not in {"DICOM_Server_Setup", "TC_Basic_WorkFlow_16", XIPL_STAGE}) + XIPL_CASE_IDS

WU_CASE_IDS = tuple(f"TC_WindowsUpdate_{i:02}" for i in range(2, 12))
WU_TAIL_STAGES = ("WU09_USB", "TC_WindowsUpdate_10")
WU_GATES = (
    "AUTOMATION_ENVIRONMENT_RESET", "TC_Basic_Install_02", "DICOM_Server_Setup",
    "AUTOMATION_SCREEN_CONTRACT",
)
WU_STAGE_ORDER = (*WU_GATES, *(f"TC_Basic_WorkFlow_{i:02}" for i in (1, 2, 3, 4, 5, 6)),
                  *XIPL_CASE_IDS, *(f"TC_Basic_WorkFlow_{i:02}" for i in (8, 9, 14)), *WU_TAIL_STAGES)
WU_SOURCES = dict(zip(WU_CASE_IDS, (
    ("TC_Basic_WorkFlow_01", "TC_Basic_WorkFlow_02", "TC_Basic_WorkFlow_04"),
    ("TC_Basic_WorkFlow_02",),
    tuple(XIPL_CASE_IDS[i - 1] for i in (2, 4, 6)),
    tuple(XIPL_CASE_IDS[i - 1] for i in (3, 7)),
    ("TC_Basic_WorkFlow_04", "TC_Basic_WorkFlow_06"),
    ("TC_Basic_WorkFlow_05", "TC_Basic_WorkFlow_06"),
    ("TC_Basic_WorkFlow_08",),
    ("TC_Basic_WorkFlow_09", "WU09_USB"),
    ("TC_WindowsUpdate_10",),
    ("TC_Basic_WorkFlow_14",),
)))

_FIXTURE = ("TC_Basic_WorkFlow_01", "TC_Basic_WorkFlow_02")
_OVERLAY = ("TC_Basic_WorkFlow_03",)


def dependencies(stage_id):
    """선행 TC. WF_03~15·XIPL은 WF_01·02가 만든 DATA_FLOW_MWL_01을, WF_08·14·15는 WF_03의 Overlay를 쓴다.

    WF_14는 Step 7에서 Print Overlay 목록 행을 열거한다. 기준 상태에는 그 행이 없다.
    """
    if stage_id == XIPL_STAGE or stage_id in XIPL_CASE_IDS:
        return _FIXTURE
    match = re.fullmatch(r"TC_Basic_WorkFlow_(\d\d)", stage_id)
    if not match:
        return ()
    number = int(match.group(1))
    if number in (8, 14, 15):
        return _FIXTURE + _OVERLAY
    if 3 <= number <= 15:
        return _FIXTURE
    if number == 2:
        return ("TC_Basic_WorkFlow_01",)
    return ()


def normalize(name):
    """정식 ID나 짧은 이름(`wf08`, `install02`, `xipl`, `xipl-04`)을 사슬 단계 ID로 바꾼다."""
    text = str(name or "").strip()
    if text in BASIC_CHAIN_IDS or text in XIPL_CASE_IDS:
        return text
    key = re.sub(r"[\s_-]", "", text.lower())
    match = re.fullmatch(r"wf(\d{1,2})", key)
    if match and 1 <= int(match.group(1)) <= 16:
        return f"TC_Basic_WorkFlow_{int(match.group(1)):02}"
    match = re.fullmatch(r"install(\d{1,2})", key)
    if match and f"TC_Basic_Install_{int(match.group(1)):02}" in BASIC_CHAIN_IDS:
        return f"TC_Basic_Install_{int(match.group(1)):02}"
    if key == "xipl":
        return XIPL_STAGE
    match = re.fullmatch(r"xipl(0?[1-7])", key)
    if match:
        return XIPL_CASE_IDS[int(match.group(1)) - 1]
    if key in {"dicom", "dicomserversetup"}:
        return "DICOM_Server_Setup"
    raise ValueError(f"선택 회귀에서 알 수 없는 TC입니다: {text or '(빈 값)'}")


def _with_dependencies(needed):
    needed = set(needed)
    pending = list(needed)
    while pending:
        for dependency in dependencies(pending.pop()):
            if dependency not in needed:
                needed.add(dependency)
                pending.append(dependency)
    return needed


def _normalize_wu(name):
    text = str(name).strip()
    match = re.fullmatch(r"(?:wu|tc_windowsupdate_)[\s_-]*(\d{1,2})", text, re.I)
    tc_id = f"TC_WindowsUpdate_{int(match.group(1)):02}" if match else text
    if tc_id not in WU_CASE_IDS:
        raise ValueError(f"Windows Update 자동화 실행 대상이 아닌 TC입니다: {text}")
    return tc_id


def _resolve_wu(requested):
    picked = sorted({_normalize_wu(name) for name in requested})
    sources = {source for tc_id in picked for source in WU_SOURCES[tc_id]}
    needed = _with_dependencies(sources | set(WU_GATES))
    return {"requested": picked,
            "dependencies": [tc for tc in WU_STAGE_ORDER if tc in needed - sources - set(WU_GATES)],
            "smoke": list(WU_GATES),
            "executed": [tc for tc in WU_STAGE_ORDER if tc in needed],
            "xipl": [i for i, tc in enumerate(XIPL_CASE_IDS, 1) if tc in needed],
            "usb": "WU09_USB" in needed}


def resolve(requested, chain_ids=BASIC_CHAIN_IDS, *, action="run-regression"):
    """요청 TC의 실제 실행 대상과 공유 선행 단계를 체크리스트 순서로 정리한다."""
    requested = [name for name in requested if str(name or "").strip()]
    if not requested:
        raise ValueError("선택 회귀에 실행할 TC를 하나 이상 지정하세요.")
    if action == "run-winupdate":
        return _resolve_wu(requested)
    if action != "run-regression":
        raise ValueError(f"TC 선택을 지원하지 않는 실행입니다: {action}")
    order = {stage_id: index for index, stage_id in enumerate(chain_ids)}
    if XIPL_STAGE in order:
        order.update({tc: order[XIPL_STAGE] + i for i, tc in enumerate(XIPL_CASE_IDS, 1)})
    picked = {normalize(name) for name in requested}
    if XIPL_STAGE in picked:
        picked.difference_update(XIPL_CASE_IDS)
    unknown = sorted(picked - set(order))
    if unknown:
        raise ValueError(f"기본 사슬에 없는 단계입니다: {', '.join(unknown)}")
    needed = _with_dependencies(picked | set(SMOKE) | set(PRECONDITIONS))
    if needed == set(chain_ids):
        raise ValueError("선택 결과가 기본 전체와 같습니다. 전체 회귀는 run-regression(--select 없이)으로 실행하세요.")
    ordered = lambda ids: sorted(ids, key=order.__getitem__)
    return {"requested": ordered(picked),
            "dependencies": ordered(needed - picked - set(SMOKE) - set(PRECONDITIONS)),
            "smoke": ordered(set(SMOKE) - picked),
            "executed": ordered(needed),
            "xipl": [i for i, tc in enumerate(XIPL_CASE_IDS, 1) if tc in needed],
            "usb": False}


def scope_of_arguments(arguments):
    """명령 인수에 `--select`가 있으면 'selected'. 완료 리포트를 찾을 범위를 정한다."""
    if any(a == "--select" or str(a).startswith("--select=") for a in arguments):
        return "selected"
    return None


def from_arguments(arguments):
    """명령 인수에서 `--select` 값을 찾아 해석한다. 없으면 None."""
    arguments = list(arguments)
    action = arguments[0] if arguments else "run-regression"
    for index, value in enumerate(arguments):
        if value == "--select":
            if index + 1 >= len(arguments) or arguments[index + 1].startswith("--"):
                raise ValueError("--select 뒤에 TC 목록을 쉼표로 지정하세요.")
            return resolve(arguments[index + 1].split(","), action=action)
        if value.startswith("--select="):
            return resolve(value.split("=", 1)[1].split(","), action=action)
    return None
