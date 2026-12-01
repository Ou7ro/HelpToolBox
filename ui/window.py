import webbrowser

import customtkinter as ctk
from ui.pages.speedup_page import SpeedupPage
from ui.pages.kkm_page import KkmPage
from ui.pages.printer_page import PrinterPage
from ui.pages.temp_page import TempPage


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("WinToolbox")
        self.geometry("1000x640")
        self.minsize(840, 560)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_content()
        self.show_page("speedup")

        # Ненавязчивая ссылка на страницу разработчика в GitHub.
        self.creator_link = ctk.CTkButton(
            self,
            text="Created by Ou7ro  ↗",
            width=150,
            height=24,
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
            ("speedup", "🐢  Компьютер тормозит"),
            ("kkm",     "🧾  Нет связи с ККТ"),
            ("printer", "🖨  Принтер не печатает"),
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