import sys
import ctypes
from core.admin import is_admin, relaunch_as_admin


def _ensure_admin() -> None:
    if is_admin():
        return
    ret = ctypes.windll.user32.MessageBoxW(
        0,
        "Для работы WinToolbox нужны права администратора.\n\n"
        "Перезапустить приложение от имени администратора?",
        "WinToolbox",
        0x04 | 0x20 | 0x40,  # YES/NO + QUESTION + TOPMOST
    )
    if ret == 6:  # Yes
        if relaunch_as_admin():
            sys.exit(0)
    sys.exit(1)


def main() -> None:
    _ensure_admin()
    from core.logger import log
    log.info("===== WinToolbox started =====")
    from ui.window import MainWindow
    MainWindow().mainloop()


if __name__ == "__main__":
    main()