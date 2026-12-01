import ctypes
from ctypes import wintypes

from core.result import Result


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


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


def get_ram_info() -> dict:
    """Возвращает текущую физическую память Windows."""
    status = _MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ctypes.WinError()
    return {
        "total_gb": status.ullTotalPhys / (1024 ** 3),
        "avail_gb": status.ullAvailPhys / (1024 ** 3),
        "percent": status.dwMemoryLoad,
    }


def _enum_processes() -> list[tuple[int, str]]:
    """Перечисляет PID и имена процессов; HANDLE корректен для x64 Windows."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    snapshot_fn = kernel32.CreateToolhelp32Snapshot
    snapshot_fn.argtypes = [wintypes.DWORD, wintypes.DWORD]
    snapshot_fn.restype = wintypes.HANDLE
    first_fn = kernel32.Process32FirstW
    first_fn.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    first_fn.restype = wintypes.BOOL
    next_fn = kernel32.Process32NextW
    next_fn.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    next_fn.restype = wintypes.BOOL
    close_fn = kernel32.CloseHandle
    close_fn.argtypes = [wintypes.HANDLE]
    close_fn.restype = wintypes.BOOL

    snapshot = snapshot_fn(0x00000002, 0)  # TH32CS_SNAPPROCESS
    if not snapshot or snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())

    processes: list[tuple[int, str]] = []
    entry = _PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    try:
        if first_fn(snapshot, ctypes.byref(entry)):
            while True:
                processes.append((int(entry.th32ProcessID), entry.szExeFile.lower()))
                if not next_fn(snapshot, ctypes.byref(entry)):
                    break
    finally:
        close_fn(snapshot)
    return processes


def empty_working_sets() -> int:
    """Попросить Windows вытеснить рабочие наборы доступных процессов."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)

    open_process = kernel32.OpenProcess
    open_process.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    open_process.restype = wintypes.HANDLE
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = [wintypes.HANDLE]
    close_handle.restype = wintypes.BOOL
    trim_working_set = psapi.EmptyWorkingSet
    trim_working_set.argtypes = [wintypes.HANDLE]
    trim_working_set.restype = wintypes.BOOL

    PROCESS_SET_QUOTA = 0x0100
    PROCESS_QUERY_INFORMATION = 0x0400
    processed = 0
    protected_process_markers = ("drweb", "spider", "dwark")
    for pid, process_name in _enum_processes():
        if pid <= 4:  # System/служебные PID не трогаем.
            continue
        # Не трогаем рабочие наборы компонентов Dr.Web.
        if any(marker in process_name for marker in protected_process_markers):
            continue
        handle = open_process(
            PROCESS_SET_QUOTA | PROCESS_QUERY_INFORMATION, False, pid
        )
        if not handle:
            continue
        try:
            if trim_working_set(handle):
                processed += 1
        finally:
            close_handle(handle)
    return processed


def speedup() -> Result:
    """Только мягкая очистка рабочих наборов; службы и процессы не останавливает."""
    try:
        before = get_ram_info()
        processed = empty_working_sets()
        after = get_ram_info()
    except Exception as exc:
        return Result(False, f"Не удалось обработать оперативную память: {exc}")

    delta_mb = (after["avail_gb"] - before["avail_gb"]) * 1024
    if delta_mb >= 1:
        change = f"Свободной памяти стало больше примерно на {delta_mb:.0f} МБ."
    elif delta_mb <= -1:
        change = f"Свободная память изменилась на {delta_mb:.0f} МБ."
    else:
        change = "Объём свободной памяти практически не изменился."

    message = (
        f"Обработано процессов: {processed}.\n"
        f"{change}\n"
        f"Свободно сейчас: {after['avail_gb']:.1f} из {after['total_gb']:.1f} ГБ."
    )
    return Result(True, message)
