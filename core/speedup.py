import ctypes
import subprocess
from ctypes import wintypes
from core.result import Result
from core.logger import log
from core import config

SERVICES = ["wuauserv", "bits", "dosvc"]
UPDATE_PROCESSES = ["MoUsoCoreWorker.exe", "usoclient.exe", "TiWorker.exe"]


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class _PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]


def get_ram_info() -> dict:
    m = _MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {
        "total_gb": m.ullTotalPhys / (1024 ** 3),
        "avail_gb": m.ullAvailPhys / (1024 ** 3),
        "percent": m.dwMemoryLoad,
    }


def _sc(args: list[str]) -> tuple[int, str]:
    try:
        r = subprocess.run(["sc"] + args, capture_output=True, text=True, timeout=20)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, str(e)


def _parse_start_type(out: str) -> str | None:
    for line in out.splitlines():
        if "START_TYPE" in line:
            tokens = line.split(":", 1)[1].strip().split()
            if len(tokens) >= 2:
                name = tokens[1].lower()
                if "auto" in name:
                    return "auto"
                if "demand" in name:
                    return "manual"
                if "disabled" in name:
                    return "disabled"
    return None


def stop_update_services() -> list[str]:
    cfg = config.load()
    saved = cfg.setdefault("disabled_services", {})
    stopped = []
    for svc in SERVICES:
        _, out = _sc(["qc", svc])
        start = _parse_start_type(out)
        if start and start != "disabled":
            saved[svc] = start
        _sc(["stop", svc])
        _sc(["config", svc, "start=", "disabled"])
        stopped.append(svc)
    config.save(cfg)
    log.info("stopped update services=%s saved=%s", stopped, saved)
    return stopped


def restore_update_services() -> Result:
    cfg = config.load()
    saved = cfg.get("disabled_services", {})
    if not saved:
        return Result(False, "Вы не останавливали обновления — нечего возвращать.")
    restored = []
    for svc, start_type in list(saved.items()):
        _sc(["config", svc, "start=", start_type])
        _sc(["start", svc])
        restored.append(svc)
    cfg["disabled_services"] = {}
    config.save(cfg)
    log.info("restored update services=%s", restored)
    return Result(True, f"Службы обновления вернулись в работу ({len(restored)}).")


def kill_update_processes() -> int:
    killed = 0
    for proc in UPDATE_PROCESSES:
        try:
            r = subprocess.run(
                ["taskkill", "/F", "/IM", proc],
                capture_output=True, text=True, timeout=10,
            )
            if r.returncode == 0:
                killed += 1
                log.info("killed %s", proc)
        except Exception as e:
            log.warning("kill %s failed: %s", proc, e)
    return killed


def _enum_pids() -> list[int]:
    TH32CS_SNAPPROCESS = 0x00000002
    kernel32 = ctypes.windll.kernel32
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == -1:
        return []
    entry = _PROCESSENTRY32()
    entry.dwSize = ctypes.sizeof(_PROCESSENTRY32)
    pids = []
    try:
        if kernel32.Process32First(snap, ctypes.byref(entry)):
            while True:
                pids.append(entry.th32ProcessID)
                if not kernel32.Process32Next(snap, ctypes.byref(entry)):
                    break
    finally:
        kernel32.CloseHandle(snap)
    return pids


def empty_working_sets() -> int:
    PROCESS_SET_QUOTA = 0x0100
    PROCESS_QUERY_INFORMATION = 0x0400
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi
    count = 0
    for pid in _enum_pids():
        if pid == 0:
            continue
        h = kernel32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_QUERY_INFORMATION, False, pid)
        if not h:
            continue
        try:
            if psapi.EmptyWorkingSet(h):
                count += 1
        finally:
            kernel32.CloseHandle(h)
    return count


def speedup() -> Result:
    before = get_ram_info()
    stopped = stop_update_services()
    killed = kill_update_processes()
    empty_working_sets()
    after = get_ram_info()

    freed_mb = max(0.0, (after["avail_gb"] - before["avail_gb"]) * 1024)
    msg = (
        f"Обновления остановлены ({len(stopped)}). "
        f"Завершено процессов: {killed}. "
        f"Освобождено ~{freed_mb:.0f} МБ. "
        f"Свободно: {after['avail_gb']:.1f} / {after['total_gb']:.1f} ГБ."
    )
    return Result(True, msg)