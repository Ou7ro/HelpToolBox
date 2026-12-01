import threading
import customtkinter as ctk
from tkinter import messagebox
from ui.widgets import ActionCard
from core import temp as temp_mod


class TempPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Мало места на диске?", anchor="w",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))

        ctk.CTkLabel(
            self,
            text="Удаляет временные файлы Windows и очищает корзину. "
                 "Безопасно — рабочие документы не затрагиваются.",
            anchor="w", font=ctk.CTkFont(size=13), text_color=("gray25", "gray70"),
        ).grid(row=1, column=0, sticky="ew", pady=(0, 16))

        self.info_label = ctk.CTkLabel(
            self, text="", anchor="w",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.info_label.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        self._refresh_preview()

        self.card = ActionCard(
            self,
            title="Очистить временные файлы",
            description="Удалит мусор из временных папок и корзины. "
                        "Перед удалением спросим подтверждение.",
            button_text="Очистить",
            command=self._run,
        )
        self.card.grid(row=3, column=0, sticky="ew", pady=(0, 12))

        ctk.CTkButton(
            self, text="Пересчитать", width=140, height=32,
            fg_color="transparent", border_width=1,
            command=self._refresh_preview,
        ).grid(row=4, column=0, sticky="w")

    def _refresh_preview(self) -> None:
        size = temp_mod.get_preview()
        self.info_label.configure(text=f"Сейчас занято: {size}")

    def _run(self) -> None:
        size = temp_mod.get_preview()
        if not messagebox.askyesno(
            "WinToolbox",
            f"Очистить временные файлы и корзину?\n\n"
            f"Освободится примерно {size}.\n"
            f"Рабочие документы не затрагиваются.",
        ):
            return
        self.card.set_busy(True, "Очищаю…")
        self.card.result_label.configure(text="")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        result = temp_mod.cleanup()
        self.after(0, lambda: self._on_done(result))

    def _on_done(self, result) -> None:
        self.card.set_busy(False)
        self.card.set_result(result.ok, result.message)
        self._refresh_preview()