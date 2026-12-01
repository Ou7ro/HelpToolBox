import os
import shutil
import subprocess
import time
from pathlib import Path
from core.result import Result
from core.logger import log

PRINTERS_DIR = (
    Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "spool" / "PRINTERS"
)


def _run(cmd: list[str]) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, str(e)


def _wait_service(svc: str, state: str, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        _, out = _run(["sc", "query", svc])
        if state.upper() in out.upper():
            return True
        time.sleep(0.5)
    return False


def restart_spooler() -> Result:
    log.info("Restarting spooler")

    code, out = _run(["net", "stop", "spooler", "/y"])
    log.info("stop spooler rc=%s out=%s", code, out.strip())
    _wait_service("spooler", "STOPPED", timeout=10)

    removed = failed = 0
    if PRINTERS_DIR.exists():
        for entry in PRINTERS_DIR.iterdir():
            try:
                if entry.is_dir():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
                removed += 1
            except Exception as e:
                failed += 1
                log.warning("cannot remove %s: %s", entry, e)

    code, out = _run(["net", "start", "spooler"])
    log.info("start spooler rc=%s out=%s", code, out.strip())
    started = _wait_service("spooler", "RUNNING", timeout=10)

    if not started:
        return Result(False, "Не удалось запустить службу печати. Перезагрузите компьютер.")

    parts = ["Служба печати перезапущена."]
    if removed:
        parts.append(f"Удалено зависших документов: {removed}.")
    if failed:
        parts.append(f"{failed} файл(ов) заняты — удалятся после перезагрузки.")
    return Result(True, " ".join(parts))