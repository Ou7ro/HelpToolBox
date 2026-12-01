from typing import Callable
import customtkinter as ctk


class ActionCard(ctk.CTkFrame):
    def __init__(
        self,
        master,
        title: str,
        description: str,
        button_text: str,
        command: Callable,
        danger: bool = False,
    ):
        super().__init__(master, corner_radius=12, fg_color=("gray90", "gray17"))
        self.grid_columnconfigure(0, weight=1)
        self._button_text = button_text

        ctk.CTkLabel(
            self, text=title, anchor="w",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 4))

        ctk.CTkLabel(
            self, text=description, anchor="w", justify="left", wraplength=580,
            font=ctk.CTkFont(size=13), text_color=("gray25", "gray70"),
        ).grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 14))

        self.button = ctk.CTkButton(
            self, text=button_text, command=command, height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#c0392b" if danger else "#1f6aa5",
            hover_color="#a93226" if danger else "#144870",
        )
        self.button.grid(row=2, column=0, sticky="w", padx=20, pady=(0, 12))

        self.result_label = ctk.CTkLabel(
            self, text="", anchor="w", justify="left", wraplength=580,
            font=ctk.CTkFont(size=13),
        )
        self.result_label.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 16))

    def set_result(self, ok: bool, text: str) -> None:
        prefix = "✅ " if ok else "❌ "
        self.result_label.configure(
            text=prefix + text,
            text_color="#2ecc71" if ok else "#e74c3c",
        )

    def set_busy(self, busy: bool, busy_text: str = "Выполняется…") -> None:
        if busy:
            self.button.configure(state="disabled", text=busy_text)
        else:
            self.button.configure(state="normal", text=self._button_text)