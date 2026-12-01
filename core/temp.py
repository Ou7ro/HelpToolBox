import os
import ctypes
from pathlib import Path

from core.result import Result
from core.logger import log


def _get_targets() -> list[Path]:
    targets = []
    temp = os.environ.get("TEMP")
    if temp:
        targets.append(Path(temp))
    windir = os.environ.get("WINDIR", r"C:\\Windows")
    targets.append(Path(windir) / "Temp")
    # Не обрабатываем одну и ту же папку дважды.
    unique = list(dict.fromkeys(targets))
    return [p for p in unique if p.exists() and p.is_dir()]


def _calc_size() -> int:
    total = 0
    for target in _get_targets():
        try:
            for root, _, files in os.walk(target):
                for filename in files:
                    path = Path(root) / filename
                    try:
                        if not path.is_symlink():
                            total += path.stat().st_size
                    except OSError:
                        pass
        except OSError as exc:
            log.warning("temp size scan %s failed: %s", target, exc)
    return total


def _format_size(size: int) -> str:
    if size < 1024:
        return f"{size} Б"
    if size < 1024 ** 2:
        return f"{size / 1024:.0f} КБ"
    if size < 1024 ** 3:
        return f"{size / 1024 ** 2:.0f} МБ"
    return f"{size / 1024 ** 3:.1f} ГБ"


def _empty_recycle_bin() -> bool:
    try:
        result = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x7)
        if result == 0:
            log.info("Recycle Bin emptied")
            return True
        log.warning("Recycle Bin cleanup returned code: %s", result)
    except Exception as exc:
        log.warning("Recycle Bin cleanup failed: %s", exc)
    return False


def _remove_contents(target: Path) -> tuple[int, int, int]:
    """Return (freed_bytes, removed_files, removed_directories)."""
    freed = removed_files = removed_directories = 0

    def on_walk_error(exc: OSError) -> None:
        log.warning("temp scan failed: %s", exc)

    # Сначала удаляем содержимое, затем пустые каталоги. Ошибки отдельных
    # занятых файлов не прерывают очистку остальных элементов.
    for root, dirs, files in os.walk(target, topdown=False, onerror=on_walk_error):
        root_path = Path(root)
        for filename in files:
            path = root_path / filename
            try:
                is_link = path.is_symlink()
                size = path.lstat().st_size if not is_link else 0
                path.unlink()
                removed_files += 1
                freed += size
            except FileNotFoundError:
                continue
            except OSError as exc:
                log.info("temp file skipped %s: %s", path, exc)

        for dirname in dirs:
            path = root_path / dirname
            try:
                # Ссылки на каталоги удаляем как ссылки, не заходя в них.
                if path.is_symlink():
                    path.unlink()
                    removed_files += 1
                else:
                    path.rmdir()
                    removed_directories += 1
            except FileNotFoundError:
                continue
            except OSError as exc:
                log.info("temp directory skipped %s: %s", path, exc)

    return freed, removed_files, removed_directories


def get_preview() -> str:
    return _format_size(_calc_size())


def cleanup(include_recycle: bool = True) -> Result:
    freed = removed_files = removed_directories = 0

    for target in _get_targets():
        try:
            part_freed, part_files, part_directories = _remove_contents(target)
            freed += part_freed
            removed_files += part_files
            removed_directories += part_directories
        except OSError as exc:
            log.warning("temp cleanup %s failed: %s", target, exc)

    recycle_emptied = _empty_recycle_bin() if include_recycle else False

    details = [
        "Очистка завершена",
        f"Освобождено примерно: {_format_size(freed)}",
        f"Удалено файлов: {removed_files}",
        f"Удалено папок: {removed_directories}",
    ]
    if include_recycle:
        details.append("Корзина очищена" if recycle_emptied else "Корзина без изменений")

    log.info(
        "Temp cleanup result: freed=%s files=%s directories=%s recycle_emptied=%s",
        freed, removed_files, removed_directories, recycle_emptied,
    )
    return Result(True, "\n".join(details))
