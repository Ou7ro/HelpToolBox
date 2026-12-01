import threading
import subprocess
import customtkinter as ctk
from ui.widgets import ActionCard
from core import printer


class PrinterPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Принтер не печатает?", anchor="w",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))

        ctk.CTkLabel(
            self,
            text="Если документы зависли в очереди и не выводятся на печать — нажмите кнопку.",
            anchor="w", font=ctk.CTkFont(size=13), text_color=("gray25", "gray70"),
        ).grid(row=1, column=0, sticky="ew", pady=(0, 20))

        self.card = ActionCard(
            self,
            title="Исправить печать",
            description="Перезапустит службу печати и удалит зависшие документы из очереди. "
                        "Займёт около 5 секунд.",
            button_text="Исправить печать",
            command=self._run_fix,
        )
        self.card.grid(row=2, column=0, sticky="ew", pady=(0, 16))

        ctk.CTkButton(
            self, text="Открыть настройки принтеров", height=36,
            fg_color="transparent", border_width=1,
            command=lambda: subprocess.Popen(
                "rundll32.exe shell32.dll,Control_RunDLL printers"
            ),
        ).grid(row=3, column=0, sticky="w")

    def _run_fix(self) -> None:
        self.card.set_busy(True, "Перезапускаю…")
        self.card.set_result(True, "Перезапускаю службу печати…")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        result = printer.restart_spooler()
        self.after(0, lambda: self._on_done(result))

    def _on_done(self, result) -> None:
        self.card.set_busy(False)
        self.card.set_result(result.ok, result.message)