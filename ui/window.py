import webbrowser

import customtkinter as ctk
from PIL import ImageTk

from core import autostart
from core.logger import log
from core.tray import TrayIcon, make_icon_image
from ui.pages.speedup_page import SpeedupPage
from ui.pages.kkm_page import KkmPage
from ui.pages.printer_page import PrinterPage
from ui.pages.temp_page import TempPage
from core.config import __version__


class MainWindow(ctk.CTk):
    def __init__(self, start_minimized: bool = False):
        super().__init__()
        self.title(f"WinToolbox {__version__}")
        self.geometry("1000x640")
        self.minsize(840, 560)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._quitting = False
        self._tray_notified = False
        self._icon_photo = ImageTk.PhotoImage(make_icon_image(64))
        try:
            self.iconphoto(True, self._icon_photo)
        except Exception:
            pass

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content()
        self.show_page("kkm")

        self.creator_link = ctk.CTkButton(
            self,
            text="Created by Ou7ro  ↗",
            width=150, height=24,
            fg_color="transparent",
            hover_color=("gray85", "gray20"),
            text_color=("gray45", "gray65"),
            font=ctk.CTkFont(size=11),
            command=lambda: webbrowser.open("https://github.com/Ou7ro"),
        )
        self.creator_link.grid(
            row=1, column=0, columnspan=2,
            sticky="e", padx=18, pady=(0, 7),
        )

        # Трей
        self._tray = TrayIcon(on_show=self._on_tray_show, on_quit=self._on_tray_quit)
        self._tray.start()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if start_minimized:
            self.withdraw()
            self.after(200, lambda: self._tray.notify(
                "Приложение запущено в фоне. Значок — в системном трее."
            ))

    # ---------- UI ----------

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=240, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar, text="WinToolbox", anchor="w",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(pady=(22, 18), padx=20, anchor="w")

        self.nav_buttons = {}
        nav_items = [
            ("kkm",     "🧾  Нет связи с ККТ"),
            ("printer", "🖨  Принтер не печатает"),
            ("speedup", "🐢  Компьютер тормозит"),
            ("temp",    "🗑  Очистка места"),
        ]
        for key, label in nav_items:
            btn = ctk.CTkButton(
                sidebar, text=label, anchor="w", height=42,
                fg_color="transparent", text_color=("gray10", "gray90"),
                hover_color=("gray75", "gray25"),
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[key] = btn

        # Нижний блок: автозапуск + кнопка «в трей»
        bottom = ctk.CTkFrame(sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=10, pady=(10, 12))

        self.autostart_var = ctk.BooleanVar(value=autostart.is_enabled())
        ctk.CTkCheckBox(
            bottom,
            text="Запускать с Windows",
            variable=self.autostart_var,
            command=self._on_autostart_toggle,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w", pady=(0, 8))

        ctk.CTkButton(
            bottom,
            text="Свернуть в трей",
            height=32,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            hover_color=("gray75", "gray25"),
            command=self._hide_to_tray,
        ).pack(fill="x")

    def _build_content(self) -> None:
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=24, pady=24)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.pages = {
            "speedup": SpeedupPage(self.content),
            "kkm":     KkmPage(self.content),
            "printer": PrinterPage(self.content),
            "temp":    TempPage(self.content),
        }

    def show_page(self, key: str) -> None:
        for page in self.pages.values():
            page.grid_forget()
        self.pages[key].grid(row=0, column=0, sticky="nsew")
        for k, btn in self.nav_buttons.items():
            btn.configure(fg_color=("gray75", "gray30") if k == key else "transparent")

    # ---------- Автозапуск ----------

    def _on_autostart_toggle(self) -> None:
        want = bool(self.autostart_var.get())
        try:
            autostart.set_enabled(want)
            log.info("Autostart set to %s", want)
        except Exception as exc:
            log.exception("Failed to change autostart: %s", exc)
            self.autostart_var.set(not want)
            from tkinter import messagebox
            messagebox.showerror(
                "WinToolbox",
                "Не удалось изменить автозапуск.\n\n" + str(exc),
                parent=self,
            )

    # ---------- Трей / закрытие ----------

    def _hide_to_tray(self) -> None:
        self.withdraw()
        if not self._tray_notified:
            self._tray_notified = True
            self._tray.notify(
                "WinToolbox свёрнут в трей. Значок — рядом с часами."
            )

    def _on_close(self) -> None:
        if self._quitting:
            self.destroy()
            return
        self._hide_to_tray()

    def _on_tray_show(self) -> None:
        # Колбэк из потока pystray → в главный поток через after
        self.after(0, self._restore_window)

    def _restore_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def _on_tray_quit(self) -> None:
        self._quitting = True
        try:
            self._tray.stop()
        finally:
            self.after(0, self.destroy)