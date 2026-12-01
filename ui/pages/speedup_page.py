import threading
import customtkinter as ctk
from ui.widgets import ActionCard
from core import speedup, config


class SpeedupPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Компьютер тормозит?", anchor="w",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))

        ctk.CTkLabel(
            self, text="Одна кнопка: остановит обновления Windows и освободит память.",
            anchor="w", font=ctk.CTkFont(size=13), text_color=("gray25", "gray70"),
        ).grid(row=1, column=0, sticky="ew", pady=(0, 20))

        self.ram_label = ctk.CTkLabel(
            self, text="", anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.ram_label.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        self._update_ram_label()

        self.card = ActionCard(
            self,
            title="Ускорить компьютер",
            description="Остановит службы и процессы обновления Windows, "
                        "затем освободит оперативную память. "
                        "Обновления можно вернуть кнопкой ниже.",
            button_text="Ускорить компьютер",
            command=self._run,
        )
        self.card.grid(row=3, column=0, sticky="ew", pady=(0, 12))

        self.restore_card = ActionCard(
            self,
            title="Вернуть обновления Windows",
            description="Включит службы обновления обратно. "
                        "Доступно, только если вы их останавливали.",
            button_text="Вернуть как было",
            command=self._restore,
        )
        self.restore_card.grid(row=4, column=0, sticky="ew", pady=(0, 12))
        self._update_restore_state()

    def _update_ram_label(self) -> None:
        info = speedup.get_ram_info()
        used = info["total_gb"] - info["avail_gb"]
        self.ram_label.configure(
            text=f"Оперативная память: {used:.1f} / {info['total_gb']:.1f} ГБ занято ({info['percent']}%)"
        )

    def _update_restore_state(self) -> None:
        saved = config.load().get("disabled_services", {})
        state = "normal" if saved else "disabled"
        self.restore_card.button.configure(state=state)
        if not saved:
            self.restore_card.result_label.configure(
                text="Обновления сейчас в обычном режиме.",
                text_color=("gray50", "gray60"),
            )

    def _run(self) -> None:
        self.card.set_busy(True, "Ускоряю…")
        self.card.result_label.configure(text="")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        result = speedup.speedup()
        self.after(0, lambda: self._on_done(result))

    def _on_done(self, result) -> None:
        self.card.set_busy(False)
        self.card.set_result(result.ok, result.message)
        self._update_ram_label()
        self._update_restore_state()

    def _restore(self) -> None:
        self.restore_card.set_busy(True, "Возвращаю…")
        result = speedup.restore_update_services()
        self.restore_card.set_busy(False)
        self.restore_card.set_result(result.ok, result.message)
        self._update_restore_state()