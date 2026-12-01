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
    stage = "получение службы"

    try:
        s = psutil.win_service_get(name)

        stage = "проверка статуса"
        status = s.status()
        log.info("KKT %s: initial status=%s", name, status)

        if status == "running":
            stage = "остановка службы"
            log.info("KKT %s: stopping", name)

            s.stop()

            stage = "ожидание остановки"
            s.wait(timeout=20)

            log.info("KKT %s: stopped", name)

        stage = "проверка остановки"
        status = s.status()

        if status != "stopped":
            return False, f"Не остановилась. Статус: {status}"

        stage = "запуск службы"
        log.info("KKT %s: starting", name)

        s.start()

        stage = "ожидание запуска"
        s.wait(timeout=30)

        stage = "проверка запуска"
        status = s.status()

        if status != "running":
            return False, f"Не запустилась. Статус: {status}"

        log.info("KKT %s: restart successful", name)
        return True, ""

    except Exception as e:
        log.exception(
            "KKTService restart failed: %s",
            name
        )
        return False, f"{type(e).__name__}: {e}"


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