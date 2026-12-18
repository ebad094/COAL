"""Welcome and Login screen supporting Admin and Customer authentication."""
from __future__ import annotations

from typing import Callable
import customtkinter as ctk

from frontend.bridge import ATMBackendBridge, Account, BackendError
from frontend.icons import get_brand_logo, get_icon
from frontend.theme import COLORS, FONTS
from frontend.widgets import Card, LabeledEntry, PinEntry


class LoginView(ctk.CTkFrame):
    """Modern split-panel banking login screen."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        on_admin_login: Callable[[str], None],
        on_customer_login: Callable[[Account], None],
    ) -> None:
        super().__init__(master, fg_color=COLORS["bg_primary"])
        self.bridge = bridge
        self.on_admin_login = on_admin_login
        self.on_customer_login = on_customer_login
        self.mode = "customer"  # "customer" | "admin"

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Centered container card
        shell = Card(
            self,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border_light"],
            corner_radius=22,
        )
        shell.grid(row=0, column=0, padx=36, pady=32)
        shell.grid_columnconfigure(0, minsize=380)
        shell.grid_columnconfigure(1, minsize=430)

        self._build_brand_panel(shell)
        self._build_form_panel(shell)
        self._apply_mode("customer")

    def _build_brand_panel(self, parent: ctk.CTkFrame) -> None:
        left = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_secondary"],
            corner_radius=20,
        )
        left.grid(row=0, column=0, sticky="nsew", padx=(24, 12), pady=24)

        top = ctk.CTkFrame(left, fg_color="transparent")
        top.pack(fill="x", padx=12, pady=(12, 22))
        ctk.CTkLabel(top, text="", image=get_brand_logo(54)).pack(side="left")
        brand_txt = ctk.CTkFrame(top, fg_color="transparent")
        brand_txt.pack(side="left", padx=(14, 0))
        ctk.CTkLabel(
            brand_txt,
            text="VAULTX BANK ATM",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_txt,
            text="ATM Management System",
            font=FONTS["small_bold"],
            text_color=COLORS["cyan"],
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            left,
            text="Secure Digital Banking\nPowered by MASM x86",
            font=FONTS["hero"],
            text_color=COLORS["text_primary"],
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=12, pady=(4, 12))

        ctk.CTkLabel(
            left,
            text=(
                "Welcome to the VAULTX BANK ATM platform. Every balance check, "
                "account creation, deposit, and withdrawal is validated and "
                "persisted directly by the Irvine32 Assembly banking engine."
            ),
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            wraplength=330,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=12, pady=(0, 22))

        # Feature highlights
        highlights = [
            ("vault", "Real-Time Assembly Ledger & Vault Tracking"),
            ("lock", "Hardware-Style PIN Verification & Account Locking"),
            ("user_plus", "Instant Customer Onboarding & Unique Account IDs"),
        ]
        for icon_name, label in highlights:
            row = ctk.CTkFrame(left, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=5)
            ctk.CTkLabel(
                row,
                text="",
                image=get_icon(icon_name, COLORS["cyan"], 17),
            ).pack(side="left", padx=(0, 10))
            ctk.CTkLabel(
                row,
                text=label,
                font=FONTS["small_bold"],
                text_color=COLORS["text_primary"],
                anchor="w",
            ).pack(side="left")

        # Quick reference card for evaluation/demo
        demo_card = Card(
            left,
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            corner_radius=12,
        )
        demo_card.pack(fill="x", side="bottom", padx=12, pady=(24, 6))
        ctk.CTkLabel(
            demo_card,
            text="DEFAULT CREDENTIALS",
            font=FONTS["small_bold"],
            text_color=COLORS["cyan"],
            anchor="w",
        ).pack(fill="x", padx=14, pady=(10, 4))
        ctk.CTkLabel(
            demo_card,
            text="Admin PIN: 1234\nSample Customer: 10010001  |  PIN: 1111",
            font=FONTS["mono_sm"],
            text_color=COLORS["text_secondary"],
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 10))

    def _build_form_panel(self, parent: ctk.CTkFrame) -> None:
        right = Card(
            parent,
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            corner_radius=18,
        )
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 24), pady=24)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            right,
            text="Sign In to Your Portal",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=28, pady=(28, 4))

        ctk.CTkLabel(
            right,
            text="Select your portal role and enter your banking credentials.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=28, pady=(0, 18))

        # Role Switcher
        switch_wrap = ctk.CTkFrame(
            right,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=12,
        )
        switch_wrap.grid(row=2, column=0, sticky="ew", padx=28, pady=(0, 18))
        switch_wrap.grid_columnconfigure((0, 1), weight=1)

        self.cust_tab_btn = ctk.CTkButton(
            switch_wrap,
            text="Customer Login",
            height=38,
            corner_radius=9,
            font=FONTS["body_bold"],
            command=lambda: self._apply_mode("customer"),
        )
        self.cust_tab_btn.grid(row=0, column=0, sticky="ew", padx=4, pady=4)

        self.admin_tab_btn = ctk.CTkButton(
            switch_wrap,
            text="Admin Login",
            height=38,
            corner_radius=9,
            font=FONTS["body_bold"],
            command=lambda: self._apply_mode("admin"),
        )
        self.admin_tab_btn.grid(row=0, column=1, sticky="ew", padx=4, pady=4)

        # Account ID Input
        self.acc_input = LabeledEntry(
            right,
            label="Account ID",
            placeholder="e.g. 10010001",
            mono=True,
        )
        self.acc_input.grid(row=3, column=0, sticky="ew", padx=28, pady=(0, 14))
        self.acc_input.entry.bind("<Return>", lambda _e: self._submit())

        # PIN Input with Show/Hide toggle
        self.pin_input = PinEntry(
            right,
            label="Security PIN",
            placeholder="Enter 4-6 digit PIN",
            on_submit=self._submit,
        )
        self.pin_input.grid(row=4, column=0, sticky="ew", padx=28, pady=(0, 14))

        # Error Banner (hidden until needed)
        self.error_box = ctk.CTkFrame(
            right,
            fg_color=COLORS["error_bg"],
            border_color=COLORS["error"],
            border_width=1,
            corner_radius=10,
        )
        self.error_label = ctk.CTkLabel(
            self.error_box,
            text="",
            image=get_icon("alert", COLORS["error"], 16),
            compound="left",
            font=FONTS["small_bold"],
            text_color=COLORS["error"],
            wraplength=340,
            justify="left",
            anchor="w",
        )
        self.error_label.pack(fill="x", padx=12, pady=9)

        # Login Button
        self.login_btn = ctk.CTkButton(
            right,
            text="Sign In Securely",
            height=46,
            corner_radius=12,
            font=FONTS["h3"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color=COLORS["text_primary"],
            command=self._submit,
        )
        self.login_btn.grid(row=6, column=0, sticky="ew", padx=28, pady=(8, 18))

        # Quick-fill helper links
        quick_row = ctk.CTkFrame(right, fg_color="transparent")
        quick_row.grid(row=7, column=0, sticky="ew", padx=28, pady=(0, 26))
        ctk.CTkLabel(
            quick_row,
            text="Quick Demo:",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(side="left")
        ctk.CTkButton(
            quick_row,
            text="Fill Customer",
            height=26,
            width=100,
            corner_radius=7,
            font=FONTS["small_bold"],
            fg_color=COLORS["bg_secondary"],
            hover_color=COLORS["bg_card_alt"],
            text_color=COLORS["cyan"],
            command=self._fill_demo_customer,
        ).pack(side="left", padx=(8, 6))
        ctk.CTkButton(
            quick_row,
            text="Fill Admin",
            height=26,
            width=88,
            corner_radius=7,
            font=FONTS["small_bold"],
            fg_color=COLORS["bg_secondary"],
            hover_color=COLORS["bg_card_alt"],
            text_color=COLORS["cyan"],
            command=self._fill_demo_admin,
        ).pack(side="left")

    def _apply_mode(self, mode: str) -> None:
        self.mode = mode
        self._clear_error()
        if mode == "customer":
            self.cust_tab_btn.configure(
                fg_color=COLORS["accent"],
                text_color=COLORS["text_primary"],
                hover_color=COLORS["accent_hover"],
            )
            self.admin_tab_btn.configure(
                fg_color="transparent",
                text_color=COLORS["text_secondary"],
                hover_color=COLORS["bg_card_alt"],
            )
            self.acc_input.entry.configure(state="normal")
            self.acc_input.clear()
            self.pin_input.clear()
            self.login_btn.configure(text="Sign In as Customer")
        else:
            self.admin_tab_btn.configure(
                fg_color=COLORS["accent"],
                text_color=COLORS["text_primary"],
                hover_color=COLORS["accent_hover"],
            )
            self.cust_tab_btn.configure(
                fg_color="transparent",
                text_color=COLORS["text_secondary"],
                hover_color=COLORS["bg_card_alt"],
            )
            self.acc_input.set("ADMIN")
            self.acc_input.entry.configure(state="readonly")
            self.pin_input.clear()
            self.login_btn.configure(text="Sign In as Administrator")

    def _fill_demo_customer(self) -> None:
        self._apply_mode("customer")
        self.acc_input.set("10010001")
        self.pin_input.clear()
        self.pin_input.entry.insert(0, "1111")

    def _fill_demo_admin(self) -> None:
        self._apply_mode("admin")
        self.pin_input.clear()
        self.pin_input.entry.insert(0, "1234")

    def _show_error(self, message: str) -> None:
        self.error_label.configure(text=f"  {message}")
        self.error_box.grid(row=5, column=0, sticky="ew", padx=28, pady=(0, 10))

    def _clear_error(self) -> None:
        self.error_box.grid_forget()

    def _submit(self) -> None:
        self._clear_error()
        pin = self.pin_input.get().strip()
        if not pin:
            self._show_error("Please enter your security PIN.")
            return

        if self.mode == "admin":
            try:
                admin_name = self.bridge.login_admin(pin)
                self.on_admin_login(admin_name)
            except BackendError as exc:
                self._show_error(exc.message)
        else:
            acc_id = self.acc_input.get().strip()
            if not acc_id:
                self._show_error("Please enter your Account ID.")
                return
            if not acc_id.isdigit():
                self._show_error("Account ID must contain numeric digits only.")
                return
            try:
                account = self.bridge.login_customer(acc_id, pin)
                self.on_customer_login(account)
            except BackendError as exc:
                self._show_error(exc.message)
