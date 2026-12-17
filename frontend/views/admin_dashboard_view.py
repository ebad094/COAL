"""Administrator Dashboard container with Overview, Vault Monitoring, and Admin Views."""
from __future__ import annotations

from typing import Callable, Dict
import customtkinter as ctk

from frontend.bridge import (
    ATMBackendBridge,
    AdminStats,
    BackendError,
    format_cents,
    parse_dollars_to_cents,
)
from frontend.icons import get_icon
from frontend.theme import COLORS, FONTS
from frontend.views.account_creation_view import AccountCreationView
from frontend.views.account_management_view import AccountManagementView
from frontend.views.transaction_history_view import TransactionHistoryView
from frontend.widgets import (
    Card,
    ConfirmDialog,
    LabeledEntry,
    PinEntry,
    SidebarNav,
    StatCard,
    StatusBadge,
)


class AdminOverviewPanel(ctk.CTkFrame):
    """Executive overview showing real-time Assembly-backed ATM metrics."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        notify: Callable[[str, str], None],
        navigate: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.notify = notify
        self.navigate = navigate

        self.grid_columnconfigure((0, 1, 2, 3), weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 16))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text="Administrator Dashboard",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            hdr,
            text="Live operational telemetry aggregated from MASM Assembly data records.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        ctk.CTkButton(
            hdr,
            text="  Refresh Metrics",
            image=get_icon("refresh", COLORS["text_primary"], 15),
            height=38,
            width=145,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self.refresh,
        ).grid(row=0, column=1, rowspan=2, sticky="e")

        # Row 1: 4 KPI StatCards
        self.card_customers = StatCard(
            self,
            title="TOTAL REGISTERED CUSTOMERS",
            value="0",
            subtitle="0 Active • 0 Blocked",
            icon_name="users",
            accent_color=COLORS["cyan"],
        )
        self.card_customers.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(0, 14))

        self.card_atm_cash = StatCard(
            self,
            title="TOTAL ATM VAULT CASH",
            value="$0.00",
            subtitle="Physical Dispenser Reserve",
            icon_name="vault",
            accent_color=COLORS["accent"],
        )
        self.card_atm_cash.grid(row=1, column=1, sticky="ew", padx=8, pady=(0, 14))

        self.card_deposits = StatCard(
            self,
            title="TOTAL CUSTOMER DEPOSITS",
            value="$0.00",
            subtitle="Cumulative Inflows",
            icon_name="deposit",
            accent_color=COLORS["success"],
        )
        self.card_deposits.grid(row=1, column=2, sticky="ew", padx=8, pady=(0, 14))

        self.card_withdrawals = StatCard(
            self,
            title="TOTAL WITHDRAWALS",
            value="$0.00",
            subtitle="Cumulative Cash Dispensed",
            icon_name="withdraw",
            accent_color=COLORS["warning"],
        )
        self.card_withdrawals.grid(row=1, column=3, sticky="ew", padx=(8, 0), pady=(0, 14))

        # Row 2: Account Statistics + Quick Actions
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(0, 14))
        mid.grid_columnconfigure(0, weight=3)
        mid.grid_columnconfigure(1, weight=2)

        # Account Statistics Card
        stats_card = Card(mid)
        stats_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        stats_card.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkLabel(
            stats_card,
            text="Account & Liquidity Statistics",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=20, pady=(16, 10))

        self.stat_total_bal = self._mini_stat(stats_card, 1, 0, "Total Customer Balances", "$0.00", COLORS["text_primary"])
        self.stat_avg_bal = self._mini_stat(stats_card, 1, 1, "Average Balance", "$0.00", COLORS["cyan"])
        self.stat_next_acc = self._mini_stat(stats_card, 1, 2, "Next Account ID", "10010001", COLORS["accent"])

        # Active ratio bar
        bar_wrap = ctk.CTkFrame(stats_card, fg_color="transparent")
        bar_wrap.grid(row=2, column=0, columnspan=3, sticky="ew", padx=20, pady=(8, 18))
        bar_top = ctk.CTkFrame(bar_wrap, fg_color="transparent")
        bar_top.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(
            bar_top,
            text="Active Account Ratio",
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
        ).pack(side="left")
        self.active_ratio_label = ctk.CTkLabel(
            bar_top,
            text="100% Active",
            font=FONTS["small_bold"],
            text_color=COLORS["success"],
        )
        self.active_ratio_label.pack(side="right")

        self.active_bar = ctk.CTkProgressBar(
            bar_wrap,
            height=10,
            corner_radius=6,
            fg_color=COLORS["bg_input"],
            progress_color=COLORS["success"],
        )
        self.active_bar.pack(fill="x")
        self.active_bar.set(1.0)

        # Quick Actions Card
        qa_card = Card(mid)
        qa_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        qa_card.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            qa_card,
            text="Quick Operations",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(16, 10))

        qa_items = [
            ("Create Account", "user_plus", COLORS["accent"], "create_account", 1, 0),
            ("Manage Accounts", "users", COLORS["cyan"], "accounts", 1, 1),
            ("ATM Cash Vault", "vault", COLORS["success"], "vault", 2, 0),
            ("Full Ledger", "history", COLORS["warning"], "history", 2, 1),
        ]
        for label, icon, color, target, r, c in qa_items:
            ctk.CTkButton(
                qa_card,
                text=f"  {label}",
                image=get_icon(icon, color, 17),
                height=44,
                corner_radius=10,
                font=FONTS["body_bold"],
                fg_color=COLORS["bg_secondary"],
                border_color=COLORS["border"],
                border_width=1,
                hover_color=COLORS["bg_card_alt"],
                anchor="w",
                command=lambda t=target: self.navigate(t),
            ).grid(row=r, column=c, sticky="ew", padx=(18 if c == 0 else 6, 6 if c == 0 else 18), pady=5)

        ctk.CTkFrame(qa_card, fg_color="transparent", height=10).grid(row=3, column=0)

        # Row 3: Recent Transactions
        recent_card = Card(self)
        recent_card.grid(row=3, column=0, columnspan=4, sticky="nsew")
        recent_card.grid_rowconfigure(1, weight=1)
        recent_card.grid_columnconfigure(0, weight=1)

        r_hdr = ctk.CTkFrame(recent_card, fg_color="transparent")
        r_hdr.grid(row=0, column=0, sticky="ew", padx=20, pady=(14, 8))
        r_hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            r_hdr,
            text="Recent System Transactions",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            r_hdr,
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
            recent_card,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border_light"],
        )
        self.recent_scroll.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    @staticmethod
    def _mini_stat(
        parent: ctk.CTkFrame, row: int, col: int, label: str, val: str, color: str
    ) -> ctk.CTkLabel:
        box = Card(parent, fg_color=COLORS["bg_secondary"], corner_radius=12)
        box.grid(row=row, column=col, sticky="ew", padx=(20 if col == 0 else 6, 6 if col < 2 else 20), pady=4)
        ctk.CTkLabel(
            box, text=label, font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w"
        ).pack(fill="x", padx=14, pady=(10, 2))
        lbl = ctk.CTkLabel(box, text=val, font=FONTS["mono_lg"], text_color=color, anchor="w")
        lbl.pack(fill="x", padx=14, pady=(0, 10))
        return lbl

    def refresh(self) -> None:
        try:
            stats: AdminStats = self.bridge.get_admin_stats()
            txs = self.bridge.list_transactions(0, 8)
        except BackendError as exc:
            self.notify(exc.message, "error")
            return

        self.card_customers.update_data(
            str(stats.total_customers),
            f"{stats.active_customers} Active • {stats.blocked_customers} Blocked",
        )
        vault_status = "Healthy Reserve" if stats.atm_cash_cents >= 5000000 else "Low Cash Warning"
        self.card_atm_cash.update_data(format_cents(stats.atm_cash_cents), vault_status)
        self.card_deposits.update_data(
            format_cents(stats.total_deposits_cents), f"{stats.tx_count} total ledger events"
        )
        self.card_withdrawals.update_data(
            format_cents(stats.total_withdrawals_cents), "Dispensed across all terminals"
        )

        self.stat_total_bal.configure(text=format_cents(stats.total_customer_balance_cents))
        avg_cents = (
            stats.total_customer_balance_cents // stats.total_customers
            if stats.total_customers > 0
            else 0
        )
        self.stat_avg_bal.configure(text=format_cents(avg_cents))
        self.stat_next_acc.configure(text=str(stats.next_acc_num))

        ratio = (
            stats.active_customers / stats.total_customers
            if stats.total_customers > 0
            else 1.0
        )
        self.active_bar.set(ratio)
        self.active_ratio_label.configure(
            text=f"{round(ratio * 100)}% Active ({stats.active_customers}/{stats.total_customers})"
        )

        # Render recent transactions
        for child in self.recent_scroll.winfo_children():
            child.destroy()

        if not txs:
            ctk.CTkLabel(
                self.recent_scroll,
                text="No transactions recorded yet.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(pady=24)
            return

        for idx, tx in enumerate(txs):
            bg = COLORS["bg_secondary"] if idx % 2 == 0 else COLORS["bg_card"]
            row = ctk.CTkFrame(self.recent_scroll, fg_color=bg, corner_radius=8)
            row.pack(fill="x", padx=4, pady=2)
            row.grid_columnconfigure(1, weight=1)

            acc_str = "ATM VAULT" if tx.acc_num == 0 else f"Acct #{tx.acc_num}"
            ctk.CTkLabel(
                row,
                text=f"#{tx.tx_id:04d}  •  {acc_str}",
                font=FONTS["mono_sm"],
                text_color=COLORS["text_primary"],
            ).grid(row=0, column=0, sticky="w", padx=12, pady=8)

            ctk.CTkLabel(
                row,
                text=f"{tx.type_label} — {tx.note}",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).grid(row=0, column=1, sticky="w", padx=10, pady=8)

            if tx.tx_type in (1, 3, 4):
                amt_txt, col = f"+{format_cents(tx.amount_cents)}", COLORS["success"]
            elif tx.tx_type == 2:
                amt_txt, col = f"-{format_cents(tx.amount_cents)}", COLORS["error"]
            else:
                amt_txt, col = "EVENT", COLORS["text_muted"]

            ctk.CTkLabel(
                row, text=amt_txt, font=FONTS["mono_sm"], text_color=col
            ).grid(row=0, column=2, sticky="e", padx=10, pady=8)

            ctk.CTkLabel(
                row,
                text=tx.timestamp,
                font=FONTS["mono_sm"],
                text_color=COLORS["text_muted"],
            ).grid(row=0, column=3, sticky="e", padx=12, pady=8)


class ATMVaultPanel(ctk.CTkFrame):
    """Admin screen for monitoring ATM cash availability and vault replenishment."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        notify: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.notify = notify

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(
            hdr,
            text="ATM Cash Vault Monitor",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            hdr,
            text="Monitor physical dispenser reserves and replenish cash via Assembly backend.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        # Left Status Card
        left = Card(self)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 10))

        ctk.CTkLabel(
            left,
            text="AVAILABLE VAULT CASH",
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", padx=22, pady=(22, 4))

        self.cash_lbl = ctk.CTkLabel(
            left,
            text="$0.00",
            font=("Segoe UI", 34, "bold"),
            text_color=COLORS["cyan"],
            anchor="w",
        )
        self.cash_lbl.pack(fill="x", padx=22, pady=(0, 10))

        self.badge_holder = ctk.CTkFrame(left, fg_color="transparent")
        self.badge_holder.pack(fill="x", padx=22, pady=(0, 16))

        self.vault_bar = ctk.CTkProgressBar(
            left,
            height=12,
            corner_radius=6,
            fg_color=COLORS["bg_input"],
            progress_color=COLORS["cyan"],
        )
        self.vault_bar.pack(fill="x", padx=22, pady=(0, 8))

        self.cap_lbl = ctk.CTkLabel(
            left,
            text="Benchmark Capacity: $500,000.00",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.cap_lbl.pack(fill="x", padx=22, pady=(0, 22))

        # Right Replenish Card
        right = Card(self)
        right.grid(row=1, column=1, sticky="nsew", padx=(10, 0))

        ctk.CTkLabel(
            right,
            text="Replenish ATM Dispenser Cash",
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=22, pady=(22, 12))

        chips = ctk.CTkFrame(right, fg_color="transparent")
        chips.pack(fill="x", padx=22, pady=(0, 14))
        for amt in ("10000", "25000", "50000", "100000"):
            ctk.CTkButton(
                chips,
                text=f"+${int(amt):,}",
                height=34,
                corner_radius=8,
                font=FONTS["small_bold"],
                fg_color=COLORS["bg_secondary"],
                border_color=COLORS["border"],
                border_width=1,
                hover_color=COLORS["bg_card_alt"],
                command=lambda a=amt: self.amount_entry.set(a),
            ).pack(side="left", expand=True, fill="x", padx=3)

        self.amount_entry = LabeledEntry(
            right,
            label="Replenishment Amount (USD)",
            placeholder="e.g. 25000.00",
            mono=True,
        )
        self.amount_entry.pack(fill="x", padx=22, pady=(0, 16))

        ctk.CTkButton(
            right,
            text="Add Cash to ATM Vault",
            height=44,
            corner_radius=10,
            font=FONTS["h3"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._refill,
        ).pack(fill="x", padx=22, pady=(0, 22))

    def refresh(self) -> None:
        try:
            stats = self.bridge.get_admin_stats()
        except BackendError as exc:
            self.notify(exc.message, "error")
            return

        self.cash_lbl.configure(text=format_cents(stats.atm_cash_cents))
        for w in self.badge_holder.winfo_children():
            w.destroy()

        if stats.atm_cash_cents >= 10_000_000:
            StatusBadge(self.badge_holder, "OPTIMAL RESERVE", "success").pack(side="left")
        elif stats.atm_cash_cents >= 2_500_000:
            StatusBadge(self.badge_holder, "MODERATE RESERVE", "warning").pack(side="left")
        else:
            StatusBadge(self.badge_holder, "LOW CASH ALERT", "error").pack(side="left")

        ratio = min(1.0, stats.atm_cash_cents / 50_000_000)
        self.vault_bar.set(ratio)

    def _refill(self) -> None:
        try:
            cents = parse_dollars_to_cents(self.amount_entry.get(), allow_zero=False)
            res = self.bridge.refill_atm(cents)
            self.amount_entry.clear()
            self.notify(
                f"Added {format_cents(cents)} to ATM vault. New total: {format_cents(res['atm_cash_cents'])}",
                "success",
            )
            self.refresh()
        except (ValueError, BackendError) as exc:
            self.notify(str(exc), "error")


class AdminSecurityPanel(ctk.CTkFrame):
    """Change Administrator PIN via Assembly backend."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        notify: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.notify = notify

        ctk.CTkLabel(
            self,
            text="Administrator Security",
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            self,
            text="Update the master administrator PIN stored in atm_config.dat.",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(anchor="w", pady=(2, 18))

        card = Card(self)
        card.pack(anchor="w", fill="x", ipadx=10)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=24, pady=22)

        self.old_pin = PinEntry(inner, label="Current Admin PIN", placeholder="Enter current PIN")
        self.old_pin.pack(fill="x", pady=(0, 12))

        self.new_pin = PinEntry(inner, label="New Admin PIN (4-6 digits)", placeholder="Enter new PIN")
        self.new_pin.pack(fill="x", pady=(0, 12))

        self.conf_pin = PinEntry(inner, label="Confirm New Admin PIN", placeholder="Re-enter new PIN")
        self.conf_pin.pack(fill="x", pady=(0, 18))

        ctk.CTkButton(
            inner,
            text="Update Administrator PIN",
            height=44,
            corner_radius=10,
            font=FONTS["h3"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._submit,
        ).pack(fill="x")

    def refresh(self) -> None:
        self.old_pin.clear()
        self.new_pin.clear()
        self.conf_pin.clear()

    def _submit(self) -> None:
        try:
            msg = self.bridge.change_admin_pin(
                self.old_pin.get().strip(),
                self.new_pin.get().strip(),
                self.conf_pin.get().strip(),
            )
            self.refresh()
            self.notify(msg, "success")
        except BackendError as exc:
            self.notify(exc.message, "error")


class AdminDashboardView(ctk.CTkFrame):
    """Full Administrator Workspace with sidebar and switchable sub-screens."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        admin_name: str,
        notify: Callable[[str, str], None],
        on_logout: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=COLORS["bg_primary"])
        self.bridge = bridge
        self.notify = notify
        self.on_logout = on_logout

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        nav_items = [
            ("overview", "Overview", "dashboard"),
            ("accounts", "Account Management", "users"),
            ("create_account", "Create Account", "user_plus"),
            ("vault", "ATM Cash Vault", "vault"),
            ("history", "Transaction History", "history"),
            ("security", "Admin Security", "lock"),
        ]
        self.sidebar = SidebarNav(
            self,
            role_title="Administrator",
            subtitle=admin_name,
            nav_items=nav_items,
            on_select=self.show_section,
            on_logout=self._confirm_logout,
        )
        self.sidebar.grid(row=0, column=0, sticky="ns")

        self.stage = ctk.CTkFrame(self, fg_color="transparent")
        self.stage.grid(row=0, column=1, sticky="nsew", padx=26, pady=24)
        self.stage.grid_rowconfigure(0, weight=1)
        self.stage.grid_columnconfigure(0, weight=1)

        self.panels: Dict[str, ctk.CTkFrame] = {
            "overview": AdminOverviewPanel(self.stage, bridge, notify, self.show_section),
            "accounts": AccountManagementView(
                self.stage, bridge, notify, lambda: self.show_section("create_account")
            ),
            "create_account": AccountCreationView(
                self.stage,
                bridge,
                notify,
                on_view_accounts=lambda: self.show_section("accounts"),
                on_test_customer_login=on_logout,
            ),
            "vault": ATMVaultPanel(self.stage, bridge, notify),
            "history": TransactionHistoryView(self.stage, bridge, notify, acc_num_filter=0),
            "security": AdminSecurityPanel(self.stage, bridge, notify),
        }

        self.current_key = ""
        self.show_section("overview")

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
            message="End your Administrator session and return to the Welcome screen?",
            confirm_text="Logout",
            danger=True,
            on_confirm=self.on_logout,
        )
