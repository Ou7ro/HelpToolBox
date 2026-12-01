import subprocess
import psutil
from core.result import Result
from core.logger import log
from core import config


def get_configured() -> list[dict]:
    names = config.load().get("kkm_services", [])
    out = []
    for name in names:
        try:
            s = psutil.win_service_get(name)
            out.append({
                "name": name,
                "display_name": s.display_name(),
                "status": s.status(),
            })
        except Exception:
            out.append({"name": name, "display_name": name, "status": "not_found"})
    return out


def _force_kill(name: str) -> None:
    try:
        subprocess.run(
            ["taskkill", "/F", "/FI", f"SERVICES eq {name}"],
            capture_output=True, text=True, timeout=10,
        )
    except Exception as e:
        log.warning("force kill %s failed: %s", name, e)


def _restart_one(name: str) -> tuple[bool, str]:
    try:
        s = psutil.win_service_get(name)
    except Exception:
        return False, "служба не найдена"

    try:
        if s.status() == "running":
            try:
                s.stop()
                s.wait(timeout=10)
            except Exception:
                log.warning("stop %s timeout, forcing kill", name)
                _force_kill(name)
                try:
                    s.wait(timeout=5)
                except Exception:
                    pass
        s.start()
        s.wait(timeout=15)
        return True, ""
    except Exception as e:
        return False, str(e)


def restart_all() -> Result:
    names = config.load().get("kkm_services", [])
    if not names:
        return Result(
            False,
            "Службы кассы не настроены. Откройте настройки (⚙) и укажите их один раз.",
        )

    ok = fail = 0
    for name in names:
        success, err = _restart_one(name)
        if success:
            ok += 1
            log.info("kkm restarted: %s", name)
        else:
            fail += 1
            log.error("kkm restart failed: %s — %s", name, err)

    if fail == 0:
        return Result(True, "Готово. Проверьте работу кассы в браузере.")
    if ok == 0:
        return Result(False, "Не удалось перезапустить. Возможно, нужен перезапуск компьютера.")
    return Result(False, f"Частично: перезапущено {ok} из {ok + fail}. Проверьте в браузере.")