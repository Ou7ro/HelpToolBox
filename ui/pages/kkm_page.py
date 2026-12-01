import threading
import customtkinter as ctk
from ui.widgets import ActionCard
from core import kkm


class KkmPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Ошибка: НЕТ СВЯЗИ С ККТ",
            anchor="w", font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))

        ctk.CTkLabel(
            self,
            text="Перезапустит службу KKTService. Затем проверьте работу кассы в браузере.",
            anchor="w", font=ctk.CTkFont(size=13), text_color=("gray25", "gray70"),
        ).grid(row=1, column=0, sticky="ew", pady=(0, 16))

        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.grid(row=2, column=0, sticky="ew", pady=(0, 16))

        self.card = ActionCard(
            self,
            title="Перезапустить кассу",
            description="Остановит и снова запустит службу KKTService.",
            button_text="Перезапустить",
            command=self._run,
        )
        self.card.grid(row=3, column=0, sticky="ew")

        self._refresh_status()

    def _refresh_status(self) -> None:
        for widget in self.status_frame.winfo_children():
            widget.destroy()

        service = kkm.get_configured()[0]
        status = service["status"]
        if status == "running":
            icon, label = "🟢", "работает"
        elif status == "stopped":
            icon, label = "🔴", "остановлена"
        elif status == "not_found":
            icon, label = "⚪", "не найдена на этом компьютере"
        elif status in ("start_pending", "stop_pending"):
            icon, label = "🟡", "выполняется переход состояния"
        else:
            icon, label = "⚪", "состояние неизвестно"

        ctk.CTkLabel(
            self.status_frame, text=f"{icon}  KKTService — {label}",
            anchor="w", font=ctk.CTkFont(size=12),
            text_color=("gray30", "gray75"),
        ).pack(anchor="w")

    def _run(self) -> None:
        self.card.set_busy(True, "Перезапускаю…")
        self.card.result_label.configure(text="")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        result = kkm.restart_all()
        self.after(0, lambda: self._on_done(result))

    def _on_done(self, result) -> None:
        self.card.set_busy(False)
        self.card.set_result(result.ok, result.message)
        self._refresh_status()
