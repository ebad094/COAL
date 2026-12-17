"""Admin Account Management screen: view, inspect, update, block/unblock, reset PIN."""
from __future__ import annotations

from typing import Callable, List
import customtkinter as ctk

from frontend.bridge import ATMBackendBridge, Account, BackendError, format_cents
from frontend.icons import get_icon
from frontend.theme import COLORS, FONTS
from frontend.widgets import Card, ConfirmDialog, LabeledEntry, PinEntry, StatusBadge


class CustomerDetailModal(ctk.CTkToplevel):
    """Modal for viewing and updating an individual customer's account details."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        account: Account,
        notify: Callable[[str, str], None],
        on_changed: Callable[[], None],
    ) -> None:
        super().__init__(master)
        self.bridge = bridge
        self.account = account
        self.notify = notify
        self.on_changed = on_changed

        self.title(f"Customer Profile — #{account.acc_num}")
        self.geometry("540x620")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_primary"])
        self.transient(master)
        self.grab_set()

        card = Card(self, fg_color=COLORS["bg_card"], border_color=COLORS["border_light"])
        card.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        hdr = ctk.CTkFrame(card, fg_color="transparent")
        hdr.pack(fill="x", padx=22, pady=(20, 14))
        ctk.CTkLabel(
            hdr,
            text=account.full_name,
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
        ).pack(side="left")
        StatusBadge(
            hdr,
            "ACTIVE" if account.is_active else "BLOCKED",
            variant="success" if account.is_active else "error",
        ).pack(side="right")

        # Account Summary
        summary = Card(card, fg_color=COLORS["bg_secondary"], corner_radius=12)
        summary.pack(fill="x", padx=22, pady=(0, 16))
        summary.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            summary, text="Account Number", font=FONTS["small"], text_color=COLORS["text_secondary"]
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 2))
        ctk.CTkLabel(
            summary, text="Available Balance", font=FONTS["small"], text_color=COLORS["text_secondary"]
        ).grid(row=0, column=1, sticky="e", padx=16, pady=(12, 2))

        ctk.CTkLabel(
            summary, text=str(account.acc_num), font=FONTS["mono_lg"], text_color=COLORS["cyan"]
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))
        ctk.CTkLabel(
            summary,
            text=format_cents(account.balance_cents),
            font=FONTS["mono_lg"],
            text_color=COLORS["success"],
        ).grid(row=1, column=1, sticky="e", padx=16, pady=(0, 12))

        # Edit Details Form
        self.name_entry = LabeledEntry(card, label="Full Name", placeholder="Customer full name")
        self.name_entry.set(account.full_name)
        self.name_entry.pack(fill="x", padx=22, pady=(0, 12))

        self.contact_entry = LabeledEntry(card, label="Contact Number", placeholder="Optional contact")
        self.contact_entry.set(account.contact)
        self.contact_entry.pack(fill="x", padx=22, pady=(0, 14))

        ctk.CTkButton(
            card,
            text="Save Customer Details",
            height=40,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._save_details,
        ).pack(fill="x", padx=22, pady=(0, 18))

        # Admin PIN Reset Section
        pin_box = Card(card, fg_color=COLORS["bg_secondary"], corner_radius=12)
        pin_box.pack(fill="x", padx=22, pady=(0, 14))

        ctk.CTkLabel(
            pin_box,
            text="Administrator PIN Reset",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=16, pady=(12, 6))

        pin_row = ctk.CTkFrame(pin_box, fg_color="transparent")
        pin_row.pack(fill="x", padx=16, pady=(0, 14))
        pin_row.grid_columnconfigure(0, weight=1)

        self.reset_pin_entry = PinEntry(pin_row, label="New PIN (4-6 digits)", placeholder="Enter new PIN")
        self.reset_pin_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ctk.CTkButton(
            pin_row,
            text="Reset PIN",
            height=42,
            width=120,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["cyan_soft"],
            border_color=COLORS["cyan"],
            border_width=1,
            text_color=COLORS["cyan"],
            hover_color="#133D57",
            command=self._reset_pin,
        ).grid(row=0, column=1, sticky="s")

        # Footer close
        ctk.CTkLabel(
            card,
            text=f"Opened on: {account.created_at}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(pady=(4, 0))

    def _save_details(self) -> None:
        name = self.name_entry.get().strip()
        contact = self.contact_entry.get().strip()
        if not name:
            self.notify("Customer name cannot be empty.", "error")
            return
        try:
            self.bridge.update_account(self.account.acc_num, name, contact)
            self.notify(f"Account #{self.account.acc_num} updated.", "success")
            self.on_changed()
            self.destroy()
        except BackendError as exc:
            self.notify(exc.message, "error")

    def _reset_pin(self) -> None:
        new_pin = self.reset_pin_entry.get().strip()
        if not (new_pin.isdigit() and 4 <= len(new_pin) <= 6):
            self.notify("New PIN must be 4 to 6 numeric digits.", "error")
            return
        try:
            msg = self.bridge.reset_pin_admin(self.account.acc_num, new_pin)
            self.notify(msg, "success")
            self.on_changed()
            self.destroy()
        except BackendError as exc:
            self.notify(exc.message, "error")


class AccountManagementView(ctk.CTkFrame):
    """Admin customer directory with search, filters, block/unblock, and profile editing."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        notify: Callable[[str, str], None],
        on_open_create: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.notify = notify
        self.on_open_create = on_open_create
        self._accounts: List[Account] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Account Management",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            hdr,
            text="View registered customers, inspect balances, update profiles, and manage account status.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        actions = ctk.CTkFrame(hdr, fg_color="transparent")
        actions.grid(row=0, column=1, rowspan=2, sticky="e")

        ctk.CTkButton(
            actions,
            text="  Refresh",
            image=get_icon("refresh", COLORS["text_primary"], 15),
            height=38,
            width=108,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self.refresh,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="  New Customer",
            image=get_icon("user_plus", COLORS["text_primary"], 16),
            height=38,
            width=145,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self.on_open_create,
        ).pack(side="left")

        # Search & Filter Toolbar
        bar = Card(self)
        bar.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)
        inner.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            inner,
            height=38,
            corner_radius=10,
            border_color=COLORS["border"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            placeholder_text="Search by Customer Name, Account Number, or Contact...",
            placeholder_text_color=COLORS["text_muted"],
            font=FONTS["body"],
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._render_rows())

        self.status_filter = ctk.CTkOptionMenu(
            inner,
            values=["All Accounts", "Active Only", "Blocked Only"],
            height=38,
            width=160,
            corner_radius=10,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            dropdown_fg_color=COLORS["bg_card"],
            text_color=COLORS["text_primary"],
            font=FONTS["body"],
            command=lambda _v: self._render_rows(),
        )
        self.status_filter.grid(row=0, column=1, padx=(0, 12))

        self.count_label = ctk.CTkLabel(
            inner,
            text="0 accounts",
            font=FONTS["small_bold"],
            text_color=COLORS["cyan"],
        )
        self.count_label.grid(row=0, column=2, sticky="e")

        # Table Card
        table = Card(self)
        table.grid(row=2, column=0, sticky="nsew")
        table.grid_rowconfigure(1, weight=1)
        table.grid_columnconfigure(0, weight=1)

        thead = ctk.CTkFrame(table, fg_color=COLORS["bg_secondary"], corner_radius=10)
        thead.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))

        col_defs = [
            ("ACCOUNT ID", 13),
            ("CUSTOMER NAME", 22),
            ("CONTACT", 16),
            ("BALANCE", 15),
            ("STATUS", 11),
            ("ACTIONS", 23),
        ]
        for idx, (label, w) in enumerate(col_defs):
            thead.grid_columnconfigure(idx, weight=w, uniform="acccol")
            ctk.CTkLabel(
                thead,
                text=label,
                font=FONTS["small_bold"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).grid(row=0, column=idx, sticky="w", padx=10, pady=8)

        self.scroll = ctk.CTkScrollableFrame(
            table,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border_light"],
            scrollbar_button_hover_color=COLORS["accent"],
        )
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 12))

    def refresh(self) -> None:
        try:
            self._accounts = self.bridge.list_accounts()
            self._render_rows()
        except BackendError as exc:
            self.notify(exc.message, "error")

    def _matches(self, acc: Account) -> bool:
        sf = self.status_filter.get()
        if sf == "Active Only" and not acc.is_active:
            return False
        if sf == "Blocked Only" and acc.is_active:
            return False
        q = self.search_entry.get().strip().lower()
        if q:
            hay = f"{acc.acc_num} {acc.full_name} {acc.contact}".lower()
            if q not in hay:
                return False
        return True

    def _render_rows(self) -> None:
        for child in self.scroll.winfo_children():
            child.destroy()

        filtered = [a for a in self._accounts if self._matches(a)]
        self.count_label.configure(
            text=f"{len(filtered)} account{'s' if len(filtered) != 1 else ''}"
        )

        if not filtered:
            ctk.CTkLabel(
                self.scroll,
                text="No customer accounts found.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(pady=40)
            return

        weights = [13, 22, 16, 15, 11, 23]
        for idx, acc in enumerate(filtered):
            bg = COLORS["bg_secondary"] if idx % 2 == 0 else COLORS["bg_card"]
            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=8)
            row.pack(fill="x", padx=4, pady=3)
            for c_idx, w in enumerate(weights):
                row.grid_columnconfigure(c_idx, weight=w, uniform="acccol")

            ctk.CTkLabel(
                row,
                text=str(acc.acc_num),
                font=FONTS["mono_md"],
                text_color=COLORS["cyan"],
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=10, pady=10)

            ctk.CTkLabel(
                row,
                text=acc.full_name,
                font=FONTS["body_bold"],
                text_color=COLORS["text_primary"],
                anchor="w",
            ).grid(row=0, column=1, sticky="w", padx=10, pady=10)

            ctk.CTkLabel(
                row,
                text=acc.contact or "—",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).grid(row=0, column=2, sticky="w", padx=10, pady=10)

            ctk.CTkLabel(
                row,
                text=format_cents(acc.balance_cents),
                font=FONTS["mono_sm"],
                text_color=COLORS["text_primary"],
                anchor="w",
            ).grid(row=0, column=3, sticky="w", padx=10, pady=10)

            StatusBadge(
                row,
                "ACTIVE" if acc.is_active else "BLOCKED",
                variant="success" if acc.is_active else "error",
            ).grid(row=0, column=4, sticky="w", padx=8, pady=6)

            act = ctk.CTkFrame(row, fg_color="transparent")
            act.grid(row=0, column=5, sticky="e", padx=8, pady=6)

            ctk.CTkButton(
                act,
                text="View / Edit",
                width=88,
                height=30,
                corner_radius=8,
                font=FONTS["small_bold"],
                fg_color=COLORS["accent_soft"],
                text_color="#60A5FA",
                border_color=COLORS["accent"],
                border_width=1,
                hover_color="#1E3A70",
                command=lambda a=acc: self._open_detail(a),
            ).pack(side="left", padx=(0, 6))

            if acc.is_active:
                ctk.CTkButton(
                    act,
                    text="Block",
                    width=72,
                    height=30,
                    corner_radius=8,
                    font=FONTS["small_bold"],
                    fg_color=COLORS["error_bg"],
                    text_color=COLORS["error"],
                    border_color=COLORS["error"],
                    border_width=1,
                    hover_color="#471D28",
                    command=lambda a=acc: self._toggle_status(a, False),
                ).pack(side="left")
            else:
                ctk.CTkButton(
                    act,
                    text="Unblock",
                    width=72,
                    height=30,
                    corner_radius=8,
                    font=FONTS["small_bold"],
                    fg_color=COLORS["success_bg"],
                    text_color=COLORS["success"],
                    border_color=COLORS["success"],
                    border_width=1,
                    hover_color="#123D37",
                    command=lambda a=acc: self._toggle_status(a, True),
                ).pack(side="left")

    def _open_detail(self, account: Account) -> None:
        CustomerDetailModal(self.winfo_toplevel(), self.bridge, account, self.notify, self.refresh)

    def _toggle_status(self, account: Account, activate: bool) -> None:
        action = "Unblock" if activate else "Block"
        ConfirmDialog(
            self.winfo_toplevel(),
            title=f"{action} Customer Account",
            message=(
                f"Are you sure you want to {action.lower()} account #{account.acc_num} "
                f"({account.full_name})?"
            ),
            confirm_text=f"{action} Account",
            danger=not activate,
            on_confirm=lambda: self._apply_status(account.acc_num, activate),
        )

    def _apply_status(self, acc_num: int, activate: bool) -> None:
        try:
            self.bridge.set_account_status(acc_num, activate)
            state_txt = "unblocked" if activate else "blocked"
            self.notify(f"Account #{acc_num} has been {state_txt}.", "success")
            self.refresh()
        except BackendError as exc:
            self.notify(exc.message, "error")
