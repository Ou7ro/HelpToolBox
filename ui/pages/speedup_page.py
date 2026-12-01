import threading
import customtkinter as ctk
from ui.widgets import ActionCard
from core import speedup


class SpeedupPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Компьютер тормозит?", anchor="w",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))

        ctk.CTkLabel(
            self, text="Освободим оперативную память без остановки служб Windows.",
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
            title="Очистить оперативную память",
            description="Windows освободит часть памяти, занятой рабочими наборами программ. "
                        "Службы и приложения принудительно не закрываются.",
            button_text="Очистить память",
            command=self._run,
        )
        self.card.grid(row=3, column=0, sticky="ew", pady=(0, 12))

    def _update_ram_label(self) -> None:
        info = speedup.get_ram_info()
        used = info["total_gb"] - info["avail_gb"]
        self.ram_label.configure(
            text=f"Оперативная память: занято {used:.1f} / {info['total_gb']:.1f} ГБ "
                 f"({info['percent']}%), свободно {info['avail_gb']:.1f} ГБ"
        )

    def _run(self) -> None:
        self.card.set_busy(True, "Очищаю память…")
        self.card.result_label.configure(text="")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        result = speedup.speedup()
        self.after(0, lambda: self._on_done(result))

    def _on_done(self, result) -> None:
        self.card.set_busy(False)
        self.card.set_result(result.ok, result.message)
        self._update_ram_label()
