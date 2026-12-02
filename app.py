import sys
import ctypes
from ctypes import wintypes

from core.admin import is_admin, relaunch_as_admin


_MUTEX_NAME = "Global\\WinToolbox_SingleInstance"


def _acquire_single_instance():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    ctypes.set_last_error(0)
    handle = kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if not handle:
        return None
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        ctypes.windll.user32.MessageBoxW(
            0,
            "WinToolbox уже запущен.\nПроверьте значок в системном трее.",
            "WinToolbox", 0x40 | 0x40000,
        )
        return None
    return handle


def _ensure_admin() -> None:
    if is_admin():
        return
    ret = ctypes.windll.user32.MessageBoxW(
        0,
        "Для работы WinToolbox нужны права администратора.\n\n"
        "Перезапустить приложение от имени администратора?",
        "WinToolbox",
        0x04 | 0x20 | 0x40,
    )
    if ret == 6:
        if relaunch_as_admin():
            sys.exit(0)
    sys.exit(1)


def main() -> None:
    _ensure_admin()
    mutex = _acquire_single_instance()
    if mutex is None:
        sys.exit(1)

    from core.logger import log
    log.info("===== WinToolbox started =====")

    from ui.window import MainWindow
    start_minimized = "--minimized" in sys.argv
    MainWindow(start_minimized=start_minimized).mainloop()


if __name__ == "__main__":
    main()