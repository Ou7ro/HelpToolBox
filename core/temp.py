import os
import shutil
import ctypes
from pathlib import Path
from core.result import Result
from core.logger import log


def _get_targets() -> list[Path]:
    targets = []
    temp = os.environ.get("TEMP")
    if temp:
        targets.append(Path(temp))
    windir = os.environ.get("WINDIR", r"C:\Windows")
    targets.append(Path(windir) / "Temp")
    return [p for p in targets if p.exists()]


def _calc_size() -> int:
    total = 0
    for t in _get_targets():
        try:
            for root, _, files in os.walk(t):
                for f in files:
                    try:
                        total += os.path.getsize(os.path.join(root, f))
                    except Exception:
                        pass
        except Exception:
            pass
    return total


def _format_size(size: int) -> str:
    if size < 1024:
        return f"{size} Б"
    if size < 1024 ** 2:
        return f"{size / 1024:.0f} КБ"
    if size < 1024 ** 3:
        return f"{size / 1024 ** 2:.0f} МБ"
    return f"{size / 1024 ** 3:.1f} ГБ"


def _empty_recycle_bin() -> None:
    try:
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7)
    except Exception as e:
        log.warning("recycle bin empty failed: %s", e)


def get_preview() -> str:
    return _format_size(_calc_size())


def cleanup(include_recycle: bool = True) -> Result:
    size_before = _calc_size()

    for t in _get_targets():
        try:
            for entry in t.iterdir():
                try:
                    if entry.is_dir():
                        shutil.rmtree(entry, ignore_errors=True)
                    else:
                        entry.unlink(missing_ok=True)
                except Exception:
                    pass
        except Exception as e:
            log.warning("cleanup %s failed: %s", t, e)

    if include_recycle:
        _empty_recycle_bin()

    size_after = _calc_size()
    freed = max(0, size_before - size_after)
    return Result(True, f"Готово. Освобождено ~{_format_size(freed)}.")