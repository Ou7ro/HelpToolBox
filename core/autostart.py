import subprocess

APP_TASK_NAME = "WinToolbox"
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        args, capture_output=True, text=True,
        encoding="mbcs", errors="replace",
        creationflags=_CREATE_NO_WINDOW,
    )


def is_enabled() -> bool:
    try:
        return _run(["schtasks", "/Query", "/TN", APP_TASK_NAME]).returncode == 0
    except Exception:
        return False


def _task_command() -> str:
    import sys
    from pathlib import Path
    if getattr(sys, "frozen", False):
        exe = f'"{sys.executable}" --minimized'
    else:
        python = Path(sys.executable)
        pythonw = python.with_name("pythonw.exe")
        launcher = pythonw if pythonw.exists() else python
        app = Path(sys.argv[0]).resolve()
        exe = f'"{launcher}" "{app}" --minimized'
    return exe


def enable() -> None:
    result = _run([
        "schtasks", "/Create",
        "/SC", "ONLOGON",
        "/TN", APP_TASK_NAME,
        "/TR", _task_command(),
        "/RL", "HIGHEST",
        "/F",
    ])
    if result.returncode != 0:
        raise RuntimeError(
            (result.stdout or "").strip() + " " + (result.stderr or "").strip()
        )


def disable() -> None:
    _run(["schtasks", "/Delete", "/TN", APP_TASK_NAME, "/F"])


def set_enabled(enabled: bool) -> None:
    if enabled:
        enable()
    else:
        disable()