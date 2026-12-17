"""Dedicated Customer Account Creation screen with Assembly backend integration."""
from __future__ import annotations

from typing import Callable, Optional
import customtkinter as ctk

from frontend.bridge import (
    ATMBackendBridge,
    BackendError,
    format_cents,
    parse_dollars_to_cents,
)
from frontend.icons import get_icon
from frontend.theme import COLORS, FONTS
from frontend.widgets import Card, LabeledEntry, PinEntry, StatusBadge


class AccountCreationView(ctk.CTkFrame):
    """Dedicated screen for creating and validating new customer accounts via MASM."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        notify: Callable[[str, str], None],
        on_view_accounts: Callable[[], None],
        on_test_customer_login: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.notify = notify
        self.on_view_accounts = on_view_accounts
        self.on_test_customer_login = on_test_customer_login

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()

        self.content_holder = ctk.CTkFrame(self, fg_color="transparent")
        self.content_holder.grid(row=1, column=0, sticky="nsew")
        self.content_holder.grid_columnconfigure(0, weight=1)

        self.form_container = ctk.CTkFrame(self.content_holder, fg_color="transparent")
        self.success_container = ctk.CTkFrame(self.content_holder, fg_color="transparent")

        self._build_form()
        self._build_success_panel()
        self.refresh()

    def _build_header(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Create Customer Account",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            hdr,
            text="Generate a unique account ID, assign security PIN, and persist directly in the MASM backend.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

    def _build_form(self) -> None:
        self.form_container.grid_columnconfigure(0, weight=3)
        self.form_container.grid_columnconfigure(1, weight=2)

        # Left Form Card
        form_card = Card(self.form_container)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        form_card.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            form_card,
            text="Customer Onboarding Details",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=22, pady=(20, 14))

        # Full Name
        self.name_input = LabeledEntry(
            form_card,
            label="Customer Full Name *",
            placeholder="e.g. Sara Mahmood",
        )
        self.name_input.grid(row=1, column=0, columnspan=2, sticky="ew", padx=22, pady=(0, 14))

        # Generated Unique Account Number + Refresh button
        acc_wrap = ctk.CTkFrame(form_card, fg_color="transparent")
        acc_wrap.grid(row=2, column=0, sticky="ew", padx=(22, 8), pady=(0, 14))
        acc_wrap.grid_columnconfigure(0, weight=1)

        self.acc_num_input = LabeledEntry(
            acc_wrap,
            label="Unique Account Number (Auto-Generated)",
            readonly=True,
            mono=True,
            helper="Assigned & verified unique by Assembly backend",
        )
        self.acc_num_input.grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            acc_wrap,
            text="",
            image=get_icon("refresh", COLORS["cyan"], 16),
            width=40,
            height=42,
            corner_radius=10,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self._load_next_account_number,
        ).grid(row=0, column=1, sticky="n", padx=(8, 0), pady=(23, 0))

        # Contact Number (optional)
        self.contact_input = LabeledEntry(
            form_card,
            label="Contact Number (Optional)",
            placeholder="e.g. +92-300-1234567",
            helper="Optional phone number for customer records",
        )
        self.contact_input.grid(row=2, column=1, sticky="ew", padx=(8, 22), pady=(0, 14))

        # Initial PIN & Confirm PIN
        self.pin_input = PinEntry(
            form_card,
            label="Initial PIN *",
            placeholder="4 to 6 numeric digits",
        )
        self.pin_input.grid(row=3, column=0, sticky="ew", padx=(22, 8), pady=(0, 14))

        self.confirm_pin_input = PinEntry(
            form_card,
            label="Confirm PIN *",
            placeholder="Re-enter PIN",
        )
        self.confirm_pin_input.grid(row=3, column=1, sticky="ew", padx=(8, 22), pady=(0, 14))

        # Initial Deposit
        self.deposit_input = LabeledEntry(
            form_card,
            label="Initial Deposit (USD) *",
            placeholder="e.g. 1000.00",
            helper="Minimum $0.00. Credited immediately upon account creation.",
            mono=True,
        )
        self.deposit_input.grid(row=4, column=0, columnspan=2, sticky="ew", padx=22, pady=(0, 14))

        # Inline Validation Error Box
        self.error_box = ctk.CTkFrame(
            form_card,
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
            wraplength=460,
            justify="left",
            anchor="w",
        )
        self.error_label.pack(fill="x", padx=12, pady=9)

        # Action Buttons
        actions = ctk.CTkFrame(form_card, fg_color="transparent")
        actions.grid(row=6, column=0, columnspan=2, sticky="ew", padx=22, pady=(6, 22))
        actions.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            actions,
            text="Clear Form",
            height=44,
            width=130,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self._reset_form,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            actions,
            text="  Create & Activate Account",
            image=get_icon("user_plus", COLORS["text_primary"], 18),
            height=44,
            corner_radius=10,
            font=FONTS["h3"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._submit,
        ).grid(row=0, column=1, sticky="ew", padx=(12, 0))

        # Right Guidance & Rules Card
        guide = Card(self.form_container, fg_color=COLORS["bg_secondary"])
        guide.grid(row=0, column=1, sticky="new")

        ctk.CTkLabel(
            guide,
            text="Account Issuance Policy",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(20, 10))

        rules = [
            ("Unique Account Sequence", "Account numbers are sequentially allocated and verified collision-free inside `atm_backend.exe`."),
            ("PIN Security Standard", "Customer PINs must contain 4 to 6 numeric digits (0-9) and match confirmation."),
            ("Immediate Activation", "Once saved to `accounts.dat`, the customer can sign in immediately from the Welcome screen."),
            ("Opening Ledger Entry", "Any positive initial deposit generates an audited `INITIAL_DEPOSIT` transaction record."),
        ]
        for title, desc in rules:
            item = Card(guide, fg_color=COLORS["bg_card"], corner_radius=12)
            item.pack(fill="x", padx=18, pady=6)
            ctk.CTkLabel(
                item,
                text=title,
                font=FONTS["body_bold"],
                text_color=COLORS["cyan"],
                anchor="w",
            ).pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(
                item,
                text=desc,
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
                wraplength=280,
                justify="left",
                anchor="w",
            ).pack(fill="x", padx=14, pady=(0, 10))

        ctk.CTkFrame(guide, fg_color="transparent", height=12).pack()

    def _build_success_panel(self) -> None:
        self.success_container.grid_columnconfigure(0, weight=1)
        card = Card(
            self.success_container,
            fg_color=COLORS["bg_card"],
            border_color=COLORS["success"],
        )
        card.grid(row=0, column=0, sticky="n", pady=16, ipadx=12)

        ctk.CTkLabel(
            card,
            text="",
            image=get_icon("check", COLORS["success"], 56),
        ).pack(pady=(28, 10))

        StatusBadge(card, "ACCOUNT ACTIVATED", variant="success").pack(pady=(0, 8))

        ctk.CTkLabel(
            card,
            text="Customer Account Created Successfully",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
        ).pack(padx=32)

        ctk.CTkLabel(
            card,
            text="Persisted to Assembly binary storage and ready for immediate ATM login.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
        ).pack(padx=32, pady=(4, 20))

        # Summary Card
        summary = Card(card, fg_color=COLORS["bg_secondary"], corner_radius=14)
        summary.pack(fill="x", padx=36, pady=(0, 22))
        summary.grid_columnconfigure(1, weight=1)

        self.suc_name_val = self._add_summary_row(summary, 0, "Account Holder")
        self.suc_acc_val = self._add_summary_row(summary, 1, "Generated Account Number", mono=True, color=COLORS["cyan"])
        self.suc_bal_val = self._add_summary_row(summary, 2, "Initial Balance", mono=True, color=COLORS["success"])
        self.suc_time_val = self._add_summary_row(summary, 3, "Created Timestamp", mono=True)

        # Action Buttons
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=36, pady=(0, 28))

        ctk.CTkButton(
            btn_row,
            text="Create Another Account",
            height=42,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._show_form_again,
        ).pack(side="left", expand=True, fill="x", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="View All Accounts",
            height=42,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self.on_view_accounts,
        ).pack(side="left", expand=True, fill="x", padx=(4, 4))

        ctk.CTkButton(
            btn_row,
            text="Login as Customer",
            height=42,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["cyan_soft"],
            border_color=COLORS["cyan"],
            border_width=1,
            text_color=COLORS["cyan"],
            hover_color="#133D57",
            command=self.on_test_customer_login,
        ).pack(side="left", expand=True, fill="x", padx=(8, 0))

    @staticmethod
    def _add_summary_row(
        parent: ctk.CTkFrame,
        row: int,
        label: str,
        mono: bool = False,
        color: str = COLORS["text_primary"],
    ) -> ctk.CTkLabel:
        ctk.CTkLabel(
            parent,
            text=label,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=row, column=0, sticky="w", padx=20, pady=10)
        val = ctk.CTkLabel(
            parent,
            text="-",
            font=FONTS["mono_lg"] if mono else FONTS["h3"],
            text_color=color,
            anchor="e",
        )
        val.grid(row=row, column=1, sticky="e", padx=20, pady=10)
        return val

    def refresh(self) -> None:
        self._show_form_again()

    def _show_form_again(self) -> None:
        self.success_container.grid_forget()
        self.form_container.grid(row=0, column=0, sticky="nsew")
        self._reset_form()
        self._load_next_account_number()

    def _load_next_account_number(self) -> None:
        try:
            next_acc = self.bridge.get_next_account_number()
            self.acc_num_input.set(str(next_acc))
        except BackendError as exc:
            self._show_error(exc.message)

    def _reset_form(self) -> None:
        self._clear_error()
        self.name_input.clear()
        self.contact_input.clear()
        self.pin_input.clear()
        self.confirm_pin_input.clear()
        self.deposit_input.set("500.00")

    def _show_error(self, message: str) -> None:
        self.error_label.configure(text=f"  {message}")
        self.error_box.grid(row=5, column=0, columnspan=2, sticky="ew", padx=22, pady=(0, 12))

    def _clear_error(self) -> None:
        self.error_box.grid_forget()

    def _submit(self) -> None:
        self._clear_error()

        full_name = self.name_input.get().strip()
        acc_str = self.acc_num_input.get().strip()
        pin = self.pin_input.get().strip()
        confirm_pin = self.confirm_pin_input.get().strip()
        deposit_raw = self.deposit_input.get().strip()
        contact = self.contact_input.get().strip()

        if not full_name:
            self._show_error("Customer full name is required.")
            return
        if not acc_str.isdigit() or int(acc_str) < 10000000:
            self._show_error("Generated account number is invalid. Click refresh to regenerate.")
            return
        if not (pin.isdigit() and 4 <= len(pin) <= 6):
            self._show_error("Initial PIN must be 4 to 6 numeric digits.")
            return
        if pin != confirm_pin:
            self._show_error("PIN and Confirm PIN do not match.")
            return

        try:
            deposit_cents = parse_dollars_to_cents(deposit_raw, allow_zero=True)
        except ValueError as exc:
            self._show_error(str(exc))
            return

        try:
            created = self.bridge.create_account(
                acc_num=int(acc_str),
                full_name=full_name,
                pin=pin,
                confirm_pin=confirm_pin,
                initial_deposit_cents=deposit_cents,
                contact=contact,
            )
        except BackendError as exc:
            self._show_error(exc.message)
            return

        # Display beautiful success screen
        self.suc_name_val.configure(text=created["full_name"])
        self.suc_acc_val.configure(text=str(created["acc_num"]))
        self.suc_bal_val.configure(text=format_cents(created["balance_cents"]))
        self.suc_time_val.configure(text=created["created_at"])

        self.form_container.grid_forget()
        self.success_container.grid(row=0, column=0, sticky="nsew")
        self.notify(f"Account #{created['acc_num']} created for {created['full_name']}.", "success")
