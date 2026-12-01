import re
import subprocess
import time

from core.result import Result
from core.logger import log
from core import config


# sc.exe выводит названия полей на языке Windows, но коды и имена
# состояний службы остаются английскими.
_STATUS_RE = re.compile(
    r":\s*(\d+)\s+"
    r"(STOPPED|START_PENDING|STOP_PENDING|RUNNING|"
    r"CONTINUE_PENDING|PAUSE_PENDING|PAUSED)\b",
    re.IGNORECASE,
)

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _run_sc(*args: str, timeout: int = 15) -> str:
    """Запускает sc.exe и возвращает вывод; ошибку Windows не скрывает."""
    command = ["sc.exe", *args]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="mbcs",
            errors="replace",
            timeout=timeout,
            creationflags=_CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"Команда {' '.join(command)} не ответила за {timeout} сек."
        ) from exc
    except OSError as exc:
        raise RuntimeError(f"Не удалось запустить sc.exe: {exc}") from exc

    output = "\n".join(
        part.strip() for part in (result.stdout, result.stderr) if part.strip()
    )

    # sc.exe иногда сообщает об ошибке также в тексте ответа.
    failed = re.search(r"\bFAILED\s+(\d+)\b", output, re.IGNORECASE)
    if result.returncode != 0 or failed:
        code = failed.group(1) if failed else str(result.returncode)
        raise RuntimeError(
            f"sc.exe {' '.join(args)}: код {code}. {output or 'Нет подробностей.'}"
        )

    return output


def _query_status(name: str) -> str:
    output = _run_sc("query", name)
    match = _STATUS_RE.search(output)
    if not match:
        raise RuntimeError(
            f"Не удалось определить состояние службы {name}. "
            f"Ответ Windows: {output or 'пустой ответ'}"
        )
    return match.group(2).lower()


def _wait_status(name: str, expected: str, timeout: int = 30) -> bool:
    deadline = time.monotonic() + timeout
    last_status = "unknown"

    while time.monotonic() < deadline:
        last_status = _query_status(name)
        if last_status == expected:
            return True
        time.sleep(0.5)

    log.warning(
        "KKT %s: timeout waiting for %s; last status=%s",
        name, expected, last_status,
    )
    return False


def _display_name(name: str) -> str:
    try:
        output = _run_sc("getdisplayname", name)
        for line in output.splitlines():
            if ":" in line and not line.lstrip().startswith("["):
                value = line.split(":", 1)[1].strip()
                if value:
                    return value
    except Exception:
        log.exception("Could not get display name for service %s", name)
    return name


def get_configured() -> list[dict]:
    names = config.load().get("kkm_services", [])
    out = []

    for name in names:
        try:
            status = _query_status(name)
            display_name = _display_name(name)
        except Exception:
            log.exception("Could not query KKT service %s", name)
            status = "not_found"
            display_name = name

        out.append({
            "name": name,
            "display_name": display_name,
            "status": status,
        })

    return out


def _restart_one(name: str) -> tuple[bool, str]:
    try:
        status = _query_status(name)
        log.info("KKT %s: initial status=%s", name, status)

        # Дожидаемся завершения уже выполняющегося перехода.
        if status == "start_pending":
            if not _wait_status(name, "running", timeout=30):
                return False, "Служба зависла при запуске (START_PENDING)."
            status = "running"
        elif status == "stop_pending":
            if not _wait_status(name, "stopped", timeout=30):
                return False, "Служба зависла при остановке (STOP_PENDING)."
            status = "stopped"

        # Останавливаем только работающую или приостановленную службу.
        if status in ("running", "paused"):
            log.info("KKT %s: sending stop command", name)
            output = _run_sc("stop", name)
            log.info("KKT %s: stop response: %s", name, output)

            if not _wait_status(name, "stopped", timeout=30):
                current = _query_status(name)
                return False, f"Не удалось остановить службу. Текущий статус: {current}."

        elif status != "stopped":
            return False, f"Невозможно перезапустить службу из состояния: {status}."

        log.info("KKT %s: sending start command", name)
        output = _run_sc("start", name)
        log.info("KKT %s: start response: %s", name, output)

        if not _wait_status(name, "running", timeout=30):
            current = _query_status(name)
            return False, f"Служба не перешла в RUNNING. Текущий статус: {current}."

        log.info("KKT %s: restart successful", name)
        return True, ""

    except Exception as exc:
        log.exception("KKT service restart failed: %s", name)
        return False, f"{type(exc).__name__}: {exc}"


def restart_all() -> Result:
    names = config.load().get("kkm_services", [])
    if not names:
        return Result(
            False,
            "Службы кассы не настроены. Откройте настройки (⚙) и укажите их один раз.",
        )

    succeeded = 0
    errors = []

    for name in names:
        success, error = _restart_one(name)
        if success:
            succeeded += 1
        else:
            errors.append(f"{name}: {error}")
            log.error("KKT restart failed: %s — %s", name, error)

    if not errors:
        return Result(True, "Служба перезапущена. Проверьте работу кассы в браузере.")

    details = "\n".join(errors)
    if succeeded == 0:
        return Result(False, f"Не удалось перезапустить службу:\n{details}")

    return Result(
        False,
        f"Перезапущено {succeeded} из {len(names)}.\n{details}",
    )
