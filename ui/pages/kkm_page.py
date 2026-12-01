import threading
import customtkinter as ctk
from ui.widgets import ActionCard
from core import kkm, config


class KkmPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="Ошибка: НЕТ СВЯЗИ С ККТ",
            anchor="w", font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header, text="⚙", width=34, height=34,
            fg_color="transparent", hover_color=("gray75", "gray30"),
            text_color=("gray45", "gray60"),
            font=ctk.CTkFont(size=16),
            command=self._open_settings,
        ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            self,
            text="Нажмите кнопку — служба кассы перезапустится. "
                 "Затем проверьте работу кассы в браузере.",
            anchor="w", font=ctk.CTkFont(size=13), text_color=("gray25", "gray70"),
        ).grid(row=1, column=0, sticky="ew", pady=(0, 16))

        self.status_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.status_frame.grid(row=2, column=0, sticky="ew", pady=(0, 16))

        self.card = ActionCard(
            self,
            title="Перезапустить кассу",
            description="Остановит и снова запустит службу кассы. "
                        "Займёт около 10–15 секунд.",
            button_text="Перезапустить",
            command=self._run,
        )
        self.card.grid(row=3, column=0, sticky="ew")

        self._refresh_status()

    def _refresh_status(self) -> None:
        for w in self.status_frame.winfo_children():
            w.destroy()

        services = kkm.get_configured()
        if not services:
            ctk.CTkLabel(
                self.status_frame,
                text="⚙ Служба кассы не настроена. Нажмите шестерёнку справа сверху.",
                anchor="w", text_color=("gray45", "gray60"),
                font=ctk.CTkFont(size=12),
            ).pack(anchor="w")
            return

        for svc in services:
            icon = {
                "running": "🟢", "stopped": "🔴",
                "start_pending": "🟡", "stop_pending": "🟡",
            }.get(svc["status"], "⚪")
            ctk.CTkLabel(
                self.status_frame,
                text=f'{icon}  {svc["display_name"]}',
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

    def _open_settings(self) -> None:
        SettingsDialog(self, on_save=self._refresh_status)


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, master, on_save):
        super().__init__(master)
        self.title("Службы кассы")
        self.geometry("520x420")
        self.minsize(440, 320)
        self.on_save = on_save

        ctk.CTkLabel(
            self, text="Имена служб кассы",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(18, 4))

        ctk.CTkLabel(
            self,
            text="Одно имя на строку. Например: ATOLService\n"
                 "Посмотреть точное имя: Win+R → services.msc → "
                 "свойства службы → «Имя службы».",
            anchor="w", justify="left",
            font=ctk.CTkFont(size=12), text_color=("gray40", "gray65"),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        current = "\n".join(config.load().get("kkm_services", []))
        self.textbox = ctk.CTkTextbox(self, font=ctk.CTkFont(size=13))
        self.textbox.pack(fill="both", expand=True, padx=20, pady=(0, 12))
        self.textbox.insert("1.0", current)

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 18))

        ctk.CTkButton(
            btn_row, text="Сохранить", width=140, command=self._save,
        ).pack(side="right")
        ctk.CTkButton(
            btn_row, text="Отмена", width=100,
            fg_color="transparent", border_width=1,
            command=self.destroy,
        ).pack(side="right", padx=(0, 8))

        self.transient(master)
        self.after(50, self.grab_set)
        self.textbox.focus_set()

    def _save(self) -> None:
        names = [
            line.strip()
            for line in self.textbox.get("1.0", "end").splitlines()
            if line.strip()
        ]
        cfg = config.load()
        cfg["kkm_services"] = names
        config.save(cfg)
        self.on_save()
        self.destroy()