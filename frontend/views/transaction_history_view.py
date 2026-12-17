"""Reusable Transaction History screen for both Admin and Customer portals."""
from __future__ import annotations

import csv
from tkinter import filedialog
from typing import Callable, List, Optional
import customtkinter as ctk

from frontend.bridge import ATMBackendBridge, BackendError, Transaction, format_cents
from frontend.icons import get_icon
from frontend.theme import COLORS, FONTS
from frontend.widgets import Card, StatusBadge


class TransactionHistoryView(ctk.CTkFrame):
    """Filterable, searchable banking transaction ledger backed by Assembly."""

    def __init__(
        self,
        master,
        bridge: ATMBackendBridge,
        notify: Callable[[str, str], None],
        acc_num_filter: int = 0,
        title: str = "Transaction History",
        subtitle: str = "Complete audited ledger persisted by the MASM backend.",
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.bridge = bridge
        self.notify = notify
        self.acc_num_filter = acc_num_filter
        self._transactions: List[Transaction] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr,
            text=title,
            font=FONTS["h1"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            hdr,
            text=subtitle,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        btn_group = ctk.CTkFrame(hdr, fg_color="transparent")
        btn_group.grid(row=0, column=1, rowspan=2, sticky="e")

        ctk.CTkButton(
            btn_group,
            text="Export CSV",
            height=38,
            width=115,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self._export_csv,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_group,
            text="  Refresh",
            image=get_icon("refresh", COLORS["text_primary"], 15),
            height=38,
            width=110,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self.refresh,
        ).pack(side="left")

        # Filter Toolbar
        bar = Card(self, fg_color=COLORS["bg_card"])
        bar.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        bar.grid_columnconfigure(0, weight=1)

        inner_bar = ctk.CTkFrame(bar, fg_color="transparent")
        inner_bar.pack(fill="x", padx=16, pady=12)
        inner_bar.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            inner_bar,
            height=38,
            corner_radius=10,
            border_color=COLORS["border"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            placeholder_text="Search by Account ID, Tx ID, or description...",
            placeholder_text_color=COLORS["text_muted"],
            font=FONTS["body"],
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._render_rows())

        self.type_filter = ctk.CTkOptionMenu(
            inner_bar,
            values=[
                "All Types",
                "Deposits",
                "Withdrawals",
                "Initial Deposits",
                "ATM Vault Refills",
                "Security & Account Events",
            ],
            height=38,
            width=210,
            corner_radius=10,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            dropdown_fg_color=COLORS["bg_card"],
            text_color=COLORS["text_primary"],
            font=FONTS["body"],
            command=lambda _v: self._render_rows(),
        )
        self.type_filter.grid(row=0, column=1, padx=(0, 12))

        self.count_label = ctk.CTkLabel(
            inner_bar,
            text="0 records",
            font=FONTS["small_bold"],
            text_color=COLORS["cyan"],
        )
        self.count_label.grid(row=0, column=2, sticky="e")

        # Ledger Table Card
        table_card = Card(self)
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_rowconfigure(1, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        # Table Header
        thead = ctk.CTkFrame(
            table_card,
            fg_color=COLORS["bg_secondary"],
            corner_radius=10,
            height=40,
        )
        thead.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        cols = [
            ("TX ID", 0.09),
            ("ACCOUNT", 0.13),
            ("TYPE", 0.18),
            ("AMOUNT", 0.14),
            ("BALANCE AFTER", 0.16),
            ("TIMESTAMP", 0.18),
            ("NOTE", 0.12),
        ]
        for idx, (text, weight) in enumerate(cols):
            thead.grid_columnconfigure(idx, weight=int(weight * 100), uniform="txcol")
            ctk.CTkLabel(
                thead,
                text=text,
                font=FONTS["small_bold"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).grid(row=0, column=idx, sticky="w", padx=10, pady=8)

        self.scroll = ctk.CTkScrollableFrame(
            table_card,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border_light"],
            scrollbar_button_hover_color=COLORS["accent"],
        )
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 12))
        self.scroll.grid_columnconfigure(0, weight=1)

    def set_account_filter(self, acc_num: int) -> None:
        self.acc_num_filter = acc_num
        self.refresh()

    def refresh(self) -> None:
        try:
            self._transactions = self.bridge.list_transactions(self.acc_num_filter, 300)
            self._render_rows()
        except BackendError as exc:
            self.notify(exc.message, "error")

    def _matches_filter(self, tx: Transaction) -> bool:
        sel = self.type_filter.get()
        if sel == "Deposits" and tx.tx_type != 1:
            return False
        if sel == "Withdrawals" and tx.tx_type != 2:
            return False
        if sel == "Initial Deposits" and tx.tx_type != 3:
            return False
        if sel == "ATM Vault Refills" and tx.tx_type != 4:
            return False
        if sel == "Security & Account Events" and tx.tx_type not in (5, 6, 7, 8):
            return False

        query = self.search_entry.get().strip().lower()
        if query:
            haystack = f"{tx.tx_id} {tx.acc_num} {tx.type_label} {tx.note} {tx.timestamp}".lower()
            if query not in haystack:
                return False
        return True

    def _render_rows(self) -> None:
        for child in self.scroll.winfo_children():
            child.destroy()

        filtered = [t for t in self._transactions if self._matches_filter(t)]
        self.count_label.configure(text=f"{len(filtered)} record{'s' if len(filtered) != 1 else ''}")

        if not filtered:
            empty = ctk.CTkLabel(
                self.scroll,
                text="No transactions match the current filter.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            )
            empty.pack(pady=42)
            return

        weights = [9, 13, 18, 14, 16, 18, 12]
        for idx, tx in enumerate(filtered):
            bg = COLORS["bg_secondary"] if idx % 2 == 0 else COLORS["bg_card"]
            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=8)
            row.pack(fill="x", padx=4, pady=2)
            for c_idx, w in enumerate(weights):
                row.grid_columnconfigure(c_idx, weight=w, uniform="txcol")

            ctk.CTkLabel(
                row,
                text=f"#{tx.tx_id:05d}",
                font=FONTS["mono_sm"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=10, pady=9)

            acc_txt = "ATM VAULT" if tx.acc_num == 0 else str(tx.acc_num)
            ctk.CTkLabel(
                row,
                text=acc_txt,
                font=FONTS["mono_sm"],
                text_color=COLORS["cyan"] if tx.acc_num == 0 else COLORS["text_primary"],
                anchor="w",
            ).grid(row=0, column=1, sticky="w", padx=10, pady=9)

            variant = {
                1: "success",
                2: "error",
                3: "info",
                4: "accent",
                6: "error",
                7: "success",
            }.get(tx.tx_type, "warning")
            badge = StatusBadge(row, tx.type_label, variant=variant)
            badge.grid(row=0, column=2, sticky="w", padx=8, pady=6)

            if tx.tx_type in (1, 3, 4):
                amt_txt = f"+{format_cents(tx.amount_cents)}"
                amt_col = COLORS["success"]
            elif tx.tx_type == 2:
                amt_txt = f"-{format_cents(tx.amount_cents)}"
                amt_col = COLORS["error"]
            else:
                amt_txt = "—"
                amt_col = COLORS["text_muted"]

            ctk.CTkLabel(
                row,
                text=amt_txt,
                font=FONTS["mono_sm"],
                text_color=amt_col,
                anchor="w",
            ).grid(row=0, column=3, sticky="w", padx=10, pady=9)

            ctk.CTkLabel(
                row,
                text=format_cents(tx.balance_after_cents),
                font=FONTS["mono_sm"],
                text_color=COLORS["text_primary"],
                anchor="w",
            ).grid(row=0, column=4, sticky="w", padx=10, pady=9)

            ctk.CTkLabel(
                row,
                text=tx.timestamp,
                font=FONTS["mono_sm"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).grid(row=0, column=5, sticky="w", padx=10, pady=9)

            ctk.CTkLabel(
                row,
                text=tx.note,
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).grid(row=0, column=6, sticky="w", padx=10, pady=9)

    def _export_csv(self) -> None:
        filtered = [t for t in self._transactions if self._matches_filter(t)]
        if not filtered:
            self.notify("No transactions to export.", "error")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            initialfile="atm_transactions.csv",
            title="Export Transaction History",
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["TxID", "Account", "Type", "Amount", "BalanceAfter", "Timestamp", "Note"])
            for t in filtered:
                writer.writerow(
                    [
                        t.tx_id,
                        "ATM_VAULT" if t.acc_num == 0 else t.acc_num,
                        t.type_label,
                        format_cents(t.amount_cents),
                        format_cents(t.balance_after_cents),
                        t.timestamp,
                        t.note,
                    ]
                )
        self.notify(f"Exported {len(filtered)} transactions to CSV.", "success")
