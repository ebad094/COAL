"""Customer Dashboard and all customer ATM self-service operations."""
from __future__ import annotations

from typing import Callable, Dict
import customtkinter as ctk

from frontend.bridge import (
    ATMBackendBridge,
    Account,
    BackendError,
    format_cents,
    parse_dollars_to_cents,
)
from frontend.icons import get_icon
from frontend.theme import COLORS, FONTS
from frontend.views.transaction_history_view import TransactionHistoryView
from frontend.widgets import (
    Card,
    ConfirmDialog,
    LabeledEntry,
    PinEntry,
    ReceiptModal,
    SidebarNav,
    StatCard,
    StatusBadge,
)


class CustomerOverviewPanel(ctk.CTkFrame):
    """Customer home screen with virtual ATM card, stats, quick actions, and recent activity."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        get_account: Callable[[], Account],
        notify: Callable[[str, str], None],
        navigate: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.get_account = get_account
        self.notify = notify
        self.navigate = navigate
        self._show_acc = False

        self.grid_columnconfigure((0, 1, 2), weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 16))
        hdr.grid_columnconfigure(0, weight=1)

        self.greeting_lbl = ctk.CTkLabel(
            hdr,
            text="Welcome back",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        self.greeting_lbl.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            hdr,
            text="Manage your funds, withdraw or deposit cash, and inspect your real-time ledger.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            hdr,
            text="  Refresh",
            image=get_icon("refresh", COLORS["text_primary"], 15),
            height=38,
            width=112,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self.refresh,
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        # Row 1: Virtual Debit Card + 2 KPI StatCards
        self.atm_card = Card(
            self,
            fg_color="#10254A",
            border_color=COLORS["accent"],
            corner_radius=18,
        )
        self.atm_card.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 14))

        c_top = ctk.CTkFrame(self.atm_card, fg_color="transparent")
        c_top.pack(fill="x", padx=20, pady=(16, 8))
        ctk.CTkLabel(
            c_top,
            text="VAULTX BANK PLATINUM",
            font=FONTS["small_bold"],
            text_color=COLORS["cyan"],
        ).pack(side="left")
        self.status_holder = ctk.CTkFrame(c_top, fg_color="transparent")
        self.status_holder.pack(side="right")

        ctk.CTkLabel(
            self.atm_card,
            text="AVAILABLE BALANCE",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(6, 2))

        self.card_bal_lbl = ctk.CTkLabel(
            self.atm_card,
            text="$0.00",
            font=("Segoe UI", 28, "bold"),
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        self.card_bal_lbl.pack(fill="x", padx=20, pady=(0, 12))

        c_bot = ctk.CTkFrame(self.atm_card, fg_color="transparent")
        c_bot.pack(fill="x", padx=20, pady=(0, 16))
        self.card_num_lbl = ctk.CTkLabel(
            c_bot,
            text="•••• ••••",
            font=FONTS["mono_md"],
            text_color=COLORS["text_primary"],
        )
        self.card_num_lbl.pack(side="left")

        self.eye_btn = ctk.CTkButton(
            c_bot,
            text="",
            image=get_icon("eye", COLORS["cyan"], 16),
            width=30,
            height=28,
            corner_radius=8,
            fg_color=COLORS["bg_secondary"],
            hover_color=COLORS["bg_card_alt"],
            command=self._toggle_acc_visibility,
        )
        self.eye_btn.pack(side="right")

        self.card_deposits = StatCard(
            self,
            title="TOTAL ACCOUNT DEPOSITS",
            value="$0.00",
            subtitle="All-time credited funds",
            icon_name="deposit",
            accent_color=COLORS["success"],
        )
        self.card_deposits.grid(row=1, column=1, sticky="nsew", padx=8, pady=(0, 14))

        self.card_withdrawals = StatCard(
            self,
            title="TOTAL ACCOUNT WITHDRAWALS",
            value="$0.00",
            subtitle="All-time cash withdrawn",
            icon_name="withdraw",
            accent_color=COLORS["warning"],
        )
        self.card_withdrawals.grid(row=1, column=2, sticky="nsew", padx=(8, 0), pady=(0, 14))

        # Row 2: Quick Action Tiles
        qa = Card(self)
        qa.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(0, 14))
        qa.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        ctk.CTkLabel(
            qa,
            text="ATM Quick Actions",
            font=FONTS["h3"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=5, sticky="w", padx=18, pady=(14, 8))

        actions = [
            ("Withdraw Cash", "withdraw", COLORS["warning"], "withdraw"),
            ("Deposit Cash", "deposit", COLORS["success"], "deposit"),
            ("Balance Inquiry", "wallet", COLORS["cyan"], "balance"),
            ("Change PIN", "lock", COLORS["accent"], "pin"),
            ("Full History", "history", COLORS["text_primary"], "history"),
        ]
        for idx, (lbl, ico, col, target) in enumerate(actions):
            ctk.CTkButton(
                qa,
                text=f"  {lbl}",
                image=get_icon(ico, col, 17),
                height=44,
                corner_radius=10,
                font=FONTS["body_bold"],
                fg_color=COLORS["bg_secondary"],
                border_color=COLORS["border"],
                border_width=1,
                hover_color=COLORS["bg_card_alt"],
                command=lambda t=target: self.navigate(t),
            ).grid(
                row=1,
                column=idx,
                sticky="ew",
                padx=(18 if idx == 0 else 6, 6 if idx < 4 else 18),
                pady=(0, 16),
            )

        # Row 3: Recent Personal Transactions
        recent = Card(self)
        recent.grid(row=3, column=0, columnspan=3, sticky="nsew")
        recent.grid_rowconfigure(1, weight=1)
        recent.grid_columnconfigure(0, weight=1)

        rh = ctk.CTkFrame(recent, fg_color="transparent")
        rh.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 8))
        rh.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            rh,
            text="Recent Account Activity",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            rh,
            text="View All ->",
            width=95,
            height=30,
            corner_radius=8,
            font=FONTS["small_bold"],
            fg_color="transparent",
            text_color=COLORS["cyan"],
            hover_color=COLORS["bg_secondary"],
            command=lambda: self.navigate("history"),
        ).grid(row=0, column=1, sticky="e")

        self.recent_scroll = ctk.CTkScrollableFrame(
            recent, fg_color="transparent", scrollbar_button_color=COLORS["border_light"]
        )
        self.recent_scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def _toggle_acc_visibility(self) -> None:
        self._show_acc = not self._show_acc
        self._update_card_number()

    def _update_card_number(self) -> None:
        acc = self.get_account()
        s = str(acc.acc_num)
        if self._show_acc:
            self.card_num_lbl.configure(text=f"{s[:4]} {s[4:]}")
            self.eye_btn.configure(image=get_icon("eye_off", COLORS["cyan"], 16))
        else:
            self.card_num_lbl.configure(text=f"•••• {s[-4:]}")
            self.eye_btn.configure(image=get_icon("eye", COLORS["cyan"], 16))

    def refresh(self) -> None:
        acc = self.get_account()
        self.greeting_lbl.configure(text=f"Welcome back, {acc.full_name}")
        self.card_bal_lbl.configure(text=format_cents(acc.balance_cents))
        self._update_card_number()

        for w in self.status_holder.winfo_children():
            w.destroy()
        StatusBadge(
            self.status_holder,
            "ACTIVE" if acc.is_active else "BLOCKED",
            "success" if acc.is_active else "error",
        ).pack()

        try:
            txs = self.bridge.list_transactions(acc.acc_num, 50)
        except BackendError as exc:
            self.notify(exc.message, "error")
            return

        total_in = sum(t.amount_cents for t in txs if t.tx_type in (1, 3))
        total_out = sum(t.amount_cents for t in txs if t.tx_type == 2)
        in_cnt = sum(1 for t in txs if t.tx_type in (1, 3))
        out_cnt = sum(1 for t in txs if t.tx_type == 2)

        self.card_deposits.update_data(format_cents(total_in), f"{in_cnt} deposit transaction(s)")
        self.card_withdrawals.update_data(format_cents(total_out), f"{out_cnt} withdrawal(s)")

        for child in self.recent_scroll.winfo_children():
            child.destroy()

        if not txs:
            ctk.CTkLabel(
                self.recent_scroll,
                text="No transactions recorded on this account yet.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(pady=24)
            return

        for idx, tx in enumerate(txs[:8]):
            bg = COLORS["bg_secondary"] if idx % 2 == 0 else COLORS["bg_card"]
            row = ctk.CTkFrame(self.recent_scroll, fg_color=bg, corner_radius=8)
            row.pack(fill="x", padx=4, pady=2)
            row.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                row, text=f"#{tx.tx_id:04d}", font=FONTS["mono_sm"], text_color=COLORS["text_secondary"]
            ).grid(row=0, column=0, sticky="w", padx=12, pady=9)

            ctk.CTkLabel(
                row,
                text=f"{tx.type_label} — {tx.note}",
                font=FONTS["body"],
                text_color=COLORS["text_primary"],
            ).grid(row=0, column=1, sticky="w", padx=8, pady=9)

            if tx.tx_type in (1, 3):
                amt_txt, col = f"+{format_cents(tx.amount_cents)}", COLORS["success"]
            elif tx.tx_type == 2:
                amt_txt, col = f"-{format_cents(tx.amount_cents)}", COLORS["error"]
            else:
                amt_txt, col = "EVENT", COLORS["text_muted"]

            ctk.CTkLabel(row, text=amt_txt, font=FONTS["mono_sm"], text_color=col).grid(
                row=0, column=2, sticky="e", padx=10, pady=9
            )
            ctk.CTkLabel(
                row, text=tx.timestamp, font=FONTS["mono_sm"], text_color=COLORS["text_muted"]
            ).grid(row=0, column=3, sticky="e", padx=12, pady=9)


class CashTransactionPanel(ctk.CTkFrame):
    """Unified premium screen for Money Withdrawal and Money Deposit."""

    def __init__(
        self,
        master,
        mode: str,  # "withdraw" | "deposit"
        bridge: ATMBackendBridge,
        get_account: Callable[[], Account],
        on_account_updated: Callable[[Account], None],
        notify: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.mode = mode
        self.bridge = bridge
        self.get_account = get_account
        self.on_account_updated = on_account_updated
        self.notify = notify

        is_wd = mode == "withdraw"
        title = "Money Withdrawal" if is_wd else "Money Deposit"
        subtitle = (
            "Select a quick denomination or enter a custom cash withdrawal amount."
            if is_wd
            else "Deposit funds directly into your account and ATM cash vault."
        )

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(hdr, text=title, font=FONTS["h1"], text_color=COLORS["text_primary"], anchor="w").pack(anchor="w")
        ctk.CTkLabel(hdr, text=subtitle, font=FONTS["body"], text_color=COLORS["text_secondary"], anchor="w").pack(anchor="w", pady=(2, 0))

        # Left Transaction Card
        form = Card(self)
        form.grid(row=1, column=0, sticky="nsew", padx=(0, 12))

        ctk.CTkLabel(
            form,
            text="Quick Cash Presets",
            font=FONTS["h3"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=22, pady=(22, 10))

        presets_grid = ctk.CTkFrame(form, fg_color="transparent")
        presets_grid.pack(fill="x", padx=22, pady=(0, 16))
        presets_grid.grid_columnconfigure((0, 1, 2), weight=1)

        chips = ("20", "50", "100", "200", "500", "1000")
        for idx, val in enumerate(chips):
            r, c = divmod(idx, 3)
            ctk.CTkButton(
                presets_grid,
                text=f"${int(val):,}",
                height=44,
                corner_radius=10,
                font=FONTS["mono_md"],
                fg_color=COLORS["bg_secondary"],
                border_color=COLORS["border"],
                border_width=1,
                hover_color=COLORS["accent_soft"],
                text_color=COLORS["cyan"],
                command=lambda v=val: self.amount_entry.set(f"{v}.00"),
            ).grid(row=r, column=c, sticky="ew", padx=4, pady=4)

        self.amount_entry = LabeledEntry(
            form,
            label="Custom Amount (USD)",
            placeholder="e.g. 150.00",
            helper="Processed and verified in real-time by Assembly backend.",
            mono=True,
        )
        self.amount_entry.pack(fill="x", padx=22, pady=(0, 14))
        self.amount_entry.entry.bind("<Return>", lambda _e: self._submit())

        self.err_box = ctk.CTkFrame(
            form, fg_color=COLORS["error_bg"], border_color=COLORS["error"], border_width=1, corner_radius=10
        )
        self.err_lbl = ctk.CTkLabel(
            self.err_box,
            text="",
            image=get_icon("alert", COLORS["error"], 16),
            compound="left",
            font=FONTS["small_bold"],
            text_color=COLORS["error"],
            wraplength=420,
            justify="left",
        )
        self.err_lbl.pack(fill="x", padx=12, pady=8)

        btn_txt = "  Confirm Withdrawal" if is_wd else "  Confirm Deposit"
        btn_col = COLORS["accent"] if is_wd else COLORS["success"]
        btn_hov = COLORS["accent_hover"] if is_wd else COLORS["success_hover"]
        ctk.CTkButton(
            form,
            text=btn_txt,
            image=get_icon("withdraw" if is_wd else "deposit", COLORS["text_primary"], 18),
            height=48,
            corner_radius=12,
            font=FONTS["h3"],
            fg_color=btn_col,
            hover_color=btn_hov,
            command=self._submit,
        ).pack(fill="x", padx=22, pady=(6, 24))

        # Right Summary Card
        side = Card(self, fg_color=COLORS["bg_secondary"])
        side.grid(row=1, column=1, sticky="new")

        ctk.CTkLabel(
            side,
            text="Account Balance Snapshot",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(20, 12))

        bal_box = Card(side, fg_color=COLORS["bg_card"], corner_radius=12)
        bal_box.pack(fill="x", padx=20, pady=(0, 14))
        ctk.CTkLabel(
            bal_box, text="Current Balance", font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w"
        ).pack(fill="x", padx=16, pady=(12, 2))
        self.bal_lbl = ctk.CTkLabel(
            bal_box, text="$0.00", font=("Segoe UI", 26, "bold"), text_color=COLORS["cyan"], anchor="w"
        )
        self.bal_lbl.pack(fill="x", padx=16, pady=(0, 12))

        meta = Card(side, fg_color=COLORS["bg_card"], corner_radius=12)
        meta.pack(fill="x", padx=20, pady=(0, 20))
        self.holder_lbl = ctk.CTkLabel(
            meta, text="-", font=FONTS["body_bold"], text_color=COLORS["text_primary"], anchor="w"
        )
        self.holder_lbl.pack(fill="x", padx=16, pady=(12, 2))
        self.acc_lbl = ctk.CTkLabel(
            meta, text="Account #--------", font=FONTS["mono_sm"], text_color=COLORS["text_secondary"], anchor="w"
        )
        self.acc_lbl.pack(fill="x", padx=16, pady=(0, 12))

    def refresh(self) -> None:
        self.err_box.pack_forget()
        self.amount_entry.clear()
        acc = self.get_account()
        self.bal_lbl.configure(text=format_cents(acc.balance_cents))
        self.holder_lbl.configure(text=acc.full_name)
        self.acc_lbl.configure(text=f"Account #{acc.acc_num}")

    def _show_err(self, msg: str) -> None:
        self.err_lbl.configure(text=f"  {msg}")
        self.err_box.pack(fill="x", padx=22, pady=(0, 12))

    def _submit(self) -> None:
        self.err_box.pack_forget()
        try:
            cents = parse_dollars_to_cents(self.amount_entry.get(), allow_zero=False)
        except ValueError as exc:
            self._show_err(str(exc))
            return

        acc = self.get_account()
        try:
            if self.mode == "withdraw":
                receipt = self.bridge.withdraw(acc.acc_num, cents)
                tx_kind = "ATM Cash Withdrawal"
                title = "Cash Withdrawal Successful"
            else:
                receipt = self.bridge.deposit(acc.acc_num, cents)
                tx_kind = "ATM Cash Deposit"
                title = "Deposit Credited Successfully"

            updated = self.bridge.get_account(acc.acc_num)
            self.on_account_updated(updated)
            self.refresh()
            self.notify(f"{tx_kind} of {format_cents(cents)} completed.", "success")
            ReceiptModal(self.winfo_toplevel(), title, receipt, updated.full_name, tx_kind)
        except BackendError as exc:
            self._show_err(exc.message)


class BalanceInquiryPanel(ctk.CTkFrame):
    """Official Balance Inquiry screen showing live account snapshot from Assembly."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        get_account: Callable[[], Account],
        on_account_updated: Callable[[Account], None],
        notify: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.get_account = get_account
        self.on_account_updated = on_account_updated
        self.notify = notify

        self.grid_columnconfigure(0, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        hdr.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(hdr, text="Balance Inquiry", font=FONTS["h1"], text_color=COLORS["text_primary"], anchor="w").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(hdr, text="Live verified balance statement retrieved from Assembly storage.", font=FONTS["body"], text_color=COLORS["text_secondary"], anchor="w").grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            hdr,
            text="  Refresh Balance",
            image=get_icon("refresh", COLORS["text_primary"], 15),
            height=38,
            width=145,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self.refresh,
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        card = Card(self)
        card.grid(row=1, column=0, sticky="ew")
        card.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            card,
            text="AVAILABLE ACCOUNT BALANCE",
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 4))

        self.badge_wrap = ctk.CTkFrame(card, fg_color="transparent")
        self.badge_wrap.grid(row=0, column=1, sticky="e", padx=24, pady=(24, 4))

        self.balance_lbl = ctk.CTkLabel(
            card,
            text="$0.00",
            font=("Segoe UI", 38, "bold"),
            text_color=COLORS["cyan"],
            anchor="w",
        )
        self.balance_lbl.grid(row=1, column=0, columnspan=2, sticky="w", padx=24, pady=(0, 18))

        details = Card(card, fg_color=COLORS["bg_secondary"], corner_radius=14)
        details.grid(row=2, column=0, columnspan=2, sticky="ew", padx=24, pady=(0, 24))
        details.grid_columnconfigure((0, 1), weight=1)

        self.v_name = self._info_cell(details, 0, 0, "Account Holder")
        self.v_acc = self._info_cell(details, 0, 1, "Account Number", mono=True)
        self.v_contact = self._info_cell(details, 1, 0, "Registered Contact")
        self.v_opened = self._info_cell(details, 1, 1, "Account Opened", mono=True)

    @staticmethod
    def _info_cell(parent: ctk.CTkFrame, r: int, c: int, label: str, mono: bool = False) -> ctk.CTkLabel:
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=r, column=c, sticky="ew", padx=18, pady=12)
        ctk.CTkLabel(box, text=label, font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w").pack(anchor="w")
        lbl = ctk.CTkLabel(box, text="-", font=FONTS["mono_md"] if mono else FONTS["h3"], text_color=COLORS["text_primary"], anchor="w")
        lbl.pack(anchor="w", pady=(2, 0))
        return lbl

    def refresh(self) -> None:
        acc = self.get_account()
        try:
            fresh = self.bridge.get_account(acc.acc_num)
            self.on_account_updated(fresh)
            acc = fresh
        except BackendError as exc:
            self.notify(exc.message, "error")

        self.balance_lbl.configure(text=format_cents(acc.balance_cents))
        self.v_name.configure(text=acc.full_name)
        self.v_acc.configure(text=str(acc.acc_num))
        self.v_contact.configure(text=acc.contact or "Not Provided")
        self.v_opened.configure(text=acc.created_at)

        for w in self.badge_wrap.winfo_children():
            w.destroy()
        StatusBadge(
            self.badge_wrap,
            "ACTIVE" if acc.is_active else "BLOCKED",
            "success" if acc.is_active else "error",
        ).pack()


class PinManagementPanel(ctk.CTkFrame):
    """Customer PIN Management screen backed by CHANGE_PIN in Assembly."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        get_account: Callable[[], Account],
        notify: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.get_account = get_account
        self.notify = notify

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(hdr, text="PIN Management", font=FONTS["h1"], text_color=COLORS["text_primary"], anchor="w").pack(anchor="w")
        ctk.CTkLabel(hdr, text="Change your security PIN. Changes take effect immediately on next login.", font=FONTS["body"], text_color=COLORS["text_secondary"], anchor="w").pack(anchor="w", pady=(2, 0))

        card = Card(self)
        card.grid(row=1, column=0, sticky="nsew", padx=(0, 12))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=24, pady=22)

        self.old_pin = PinEntry(inner, label="Current PIN", placeholder="Enter current PIN")
        self.old_pin.pack(fill="x", pady=(0, 12))

        self.new_pin = PinEntry(inner, label="New PIN (4-6 digits)", placeholder="Enter new PIN")
        self.new_pin.pack(fill="x", pady=(0, 12))

        self.conf_pin = PinEntry(inner, label="Confirm New PIN", placeholder="Re-enter new PIN", on_submit=self._submit)
        self.conf_pin.pack(fill="x", pady=(0, 14))

        self.err_box = ctk.CTkFrame(
            inner, fg_color=COLORS["error_bg"], border_color=COLORS["error"], border_width=1, corner_radius=10
        )
        self.err_lbl = ctk.CTkLabel(
            self.err_box,
            text="",
            image=get_icon("alert", COLORS["error"], 16),
            compound="left",
            font=FONTS["small_bold"],
            text_color=COLORS["error"],
            wraplength=380,
            justify="left",
        )
        self.err_lbl.pack(fill="x", padx=12, pady=8)

        ctk.CTkButton(
            inner,
            text="  Update Security PIN",
            image=get_icon("lock", COLORS["text_primary"], 17),
            height=46,
            corner_radius=10,
            font=FONTS["h3"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._submit,
        ).pack(fill="x", pady=(4, 0))

        # Guidelines card
        tips = Card(self, fg_color=COLORS["bg_secondary"])
        tips.grid(row=1, column=1, sticky="new")
        ctk.CTkLabel(tips, text="Security Guidelines", font=FONTS["h2"], text_color=COLORS["text_primary"], anchor="w").pack(fill="x", padx=20, pady=(20, 10))
        for title, body in [
            ("Length Requirement", "Your PIN must be 4 to 6 numeric digits (0-9)."),
            ("Avoid Repetition", "Do not reuse your current PIN or trivial sequences like 1234."),
            ("Audited Update", "Every PIN change is logged in your account's transaction ledger."),
        ]:
            box = Card(tips, fg_color=COLORS["bg_card"], corner_radius=12)
            box.pack(fill="x", padx=18, pady=6)
            ctk.CTkLabel(box, text=title, font=FONTS["body_bold"], text_color=COLORS["cyan"], anchor="w").pack(fill="x", padx=14, pady=(10, 2))
            ctk.CTkLabel(box, text=body, font=FONTS["small"], text_color=COLORS["text_secondary"], wraplength=260, justify="left", anchor="w").pack(fill="x", padx=14, pady=(0, 10))
        ctk.CTkFrame(tips, fg_color="transparent", height=12).pack()

    def refresh(self) -> None:
        self.err_box.pack_forget()
        self.old_pin.clear()
        self.new_pin.clear()
        self.conf_pin.clear()

    def _show_err(self, msg: str) -> None:
        self.err_lbl.configure(text=f"  {msg}")
        self.err_box.pack(fill="x", pady=(0, 12))

    def _submit(self) -> None:
        self.err_box.pack_forget()
        old_p = self.old_pin.get().strip()
        new_p = self.new_pin.get().strip()
        conf_p = self.conf_pin.get().strip()

        if not old_p or not new_p or not conf_p:
            self._show_err("All PIN fields are required.")
            return
        if not (new_p.isdigit() and 4 <= len(new_p) <= 6):
            self._show_err("New PIN must be 4 to 6 numeric digits.")
            return
        if new_p != conf_p:
            self._show_err("New PIN and confirmation do not match.")
            return

        acc = self.get_account()
        try:
            msg = self.bridge.change_pin(acc.acc_num, old_p, new_p, conf_p)
            self.refresh()
            self.notify(msg, "success")
        except BackendError as exc:
            self._show_err(exc.message)


class CustomerDashboardView(ctk.CTkFrame):
    """Full Customer Banking Workspace with sidebar and all self-service screens."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        account: Account,
        notify: Callable[[str, str], None],
        on_logout: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=COLORS["bg_primary"])
        self.bridge = bridge
        self.account = account
        self.notify = notify
        self.on_logout = on_logout

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        nav_items = [
            ("overview", "Dashboard", "dashboard"),
            ("withdraw", "Withdraw Money", "withdraw"),
            ("deposit", "Deposit Money", "deposit"),
            ("balance", "Balance Inquiry", "wallet"),
            ("pin", "PIN Management", "lock"),
            ("history", "Transaction History", "history"),
        ]
        self.sidebar = SidebarNav(
            self,
            role_title=account.full_name,
            subtitle=f"Account #{account.acc_num}",
            nav_items=nav_items,
            on_select=self.show_section,
            on_logout=self._confirm_logout,
        )
        self.sidebar.grid(row=0, column=0, sticky="ns")

        self.stage = ctk.CTkFrame(self, fg_color="transparent")
        self.stage.grid(row=0, column=1, sticky="nsew", padx=26, pady=24)
        self.stage.grid_rowconfigure(0, weight=1)
        self.stage.grid_columnconfigure(0, weight=1)

        get_acc = lambda: self.account
        self.panels: Dict[str, ctk.CTkFrame] = {
            "overview": CustomerOverviewPanel(self.stage, bridge, get_acc, notify, self.show_section),
            "withdraw": CashTransactionPanel(self.stage, "withdraw", bridge, get_acc, self._set_account, notify),
            "deposit": CashTransactionPanel(self.stage, "deposit", bridge, get_acc, self._set_account, notify),
            "balance": BalanceInquiryPanel(self.stage, bridge, get_acc, self._set_account, notify),
            "pin": PinManagementPanel(self.stage, bridge, get_acc, notify),
            "history": TransactionHistoryView(
                self.stage,
                bridge,
                notify,
                acc_num_filter=account.acc_num,
                title="My Transaction History",
                subtitle=f"Audited ledger for Account #{account.acc_num}",
            ),
        }

        self.current_key = ""
        self.show_section("overview")

    def _set_account(self, updated: Account) -> None:
        self.account = updated

    def show_section(self, key: str) -> None:
        if self.current_key and self.current_key in self.panels:
            self.panels[self.current_key].grid_forget()
        self.current_key = key
        self.sidebar.set_active(key)
        panel = self.panels[key]
        panel.grid(row=0, column=0, sticky="nsew")
        if hasattr(panel, "refresh"):
            panel.refresh()

    def _confirm_logout(self) -> None:
        ConfirmDialog(
            self.winfo_toplevel(),
            title="Secure Logout",
            message="End your banking session and return to the Welcome screen?",
            confirm_text="Logout",
            danger=True,
            on_confirm=self.on_logout,
        )
