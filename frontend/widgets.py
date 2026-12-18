"""Reusable premium fintech UI widgets built on CustomTkinter."""
from __future__ import annotations

from typing import Callable, Optional, Sequence, Tuple
import customtkinter as ctk

from frontend.bridge import TxReceipt, format_cents
from frontend.icons import get_brand_logo, get_icon
from frontend.theme import COLORS, FONTS


class Card(ctk.CTkFrame):
    """Rounded fintech container card with subtle border."""

    def __init__(
        self,
        master,
        fg_color: str = COLORS["bg_card"],
        border_color: str = COLORS["border"],
        corner_radius: int = 16,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            fg_color=fg_color,
            border_color=border_color,
            border_width=1,
            corner_radius=corner_radius,
            **kwargs,
        )


class StatusBadge(ctk.CTkFrame):
    """Compact pill badge for account status or transaction type."""

    def __init__(
        self,
        master,
        text: str,
        variant: str = "success",
        **kwargs,
    ) -> None:
        palette = {
            "success": (COLORS["success_bg"], COLORS["success"]),
            "error": (COLORS["error_bg"], COLORS["error"]),
            "info": (COLORS["cyan_soft"], COLORS["cyan"]),
            "accent": (COLORS["accent_soft"], "#60A5FA"),
            "warning": (COLORS["warning_bg"], COLORS["warning"]),
        }
        bg, fg = palette.get(variant, (COLORS["bg_card_alt"], COLORS["text_secondary"]))
        super().__init__(
            master,
            fg_color=bg,
            border_color=fg,
            border_width=1,
            corner_radius=20,
            **kwargs,
        )
        self.label = ctk.CTkLabel(
            self,
            text=text,
            font=FONTS["small_bold"],
            text_color=fg,
        )
        self.label.pack(padx=10, pady=3)


class StatCard(Card):
    """KPI card with icon badge, large metric, and subtitle."""

    def __init__(
        self,
        master,
        title: str,
        value: str,
        subtitle: str = "",
        icon_name: str = "wallet",
        accent_color: str = COLORS["accent"],
        **kwargs,
    ) -> None:
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 6))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top,
            text=title,
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        icon_box = ctk.CTkFrame(
            top,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=10,
            width=34,
            height=34,
        )
        icon_box.grid(row=0, column=1, sticky="e")
        icon_box.grid_propagate(False)
        ctk.CTkLabel(
            icon_box,
            text="",
            image=get_icon(icon_name, color=accent_color, size=18),
        ).place(relx=0.5, rely=0.5, anchor="center")

        self.value_label = ctk.CTkLabel(
            self,
            text=value,
            font=FONTS["kpi"],
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        self.value_label.grid(row=1, column=0, sticky="ew", padx=18, pady=(2, 2))

        self.sub_label = ctk.CTkLabel(
            self,
            text=subtitle,
            font=FONTS["small"],
            text_color=accent_color if subtitle else COLORS["text_muted"],
            anchor="w",
        )
        self.sub_label.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 14))

    def update_data(self, value: str, subtitle: str = "") -> None:
        self.value_label.configure(text=value)
        self.sub_label.configure(text=subtitle)


class LabeledEntry(ctk.CTkFrame):
    """Consistent labeled input field with optional helper text."""

    def __init__(
        self,
        master,
        label: str,
        placeholder: str = "",
        helper: str = "",
        readonly: bool = False,
        mono: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text=label,
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 5))

        self.entry = ctk.CTkEntry(
            self,
            height=42,
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["bg_input"],
            text_color=COLORS["text_primary"],
            placeholder_text=placeholder,
            placeholder_text_color=COLORS["text_muted"],
            font=FONTS["mono_md"] if mono else FONTS["body"],
        )
        self.entry.grid(row=1, column=0, sticky="ew")
        if readonly:
            self.entry.configure(state="readonly")

        self.helper_label = None
        if helper:
            self.helper_label = ctk.CTkLabel(
                self,
                text=helper,
                font=FONTS["small"],
                text_color=COLORS["text_muted"],
                anchor="w",
            )
            self.helper_label.grid(row=2, column=0, sticky="w", pady=(4, 0))

    def get(self) -> str:
        return self.entry.get()

    def set(self, value: str) -> None:
        prev_state = self.entry.cget("state")
        if prev_state == "readonly":
            self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        self.entry.insert(0, value)
        if prev_state == "readonly":
            self.entry.configure(state="readonly")

    def clear(self) -> None:
        self.set("")


class PinEntry(ctk.CTkFrame):
    """PIN input field with integrated Show/Hide eye toggle."""

    def __init__(
        self,
        master,
        label: str = "PIN",
        placeholder: str = "Enter 4-6 digit PIN",
        on_submit: Optional[Callable[[], None]] = None,
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self._visible = False

        ctk.CTkLabel(
            self,
            text=label,
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 5))

        wrap = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=10,
            height=42,
        )
        wrap.grid(row=1, column=0, sticky="ew")
        wrap.grid_columnconfigure(0, weight=1)
        wrap.grid_propagate(False)

        self.entry = ctk.CTkEntry(
            wrap,
            height=38,
            border_width=0,
            fg_color="transparent",
            text_color=COLORS["text_primary"],
            placeholder_text=placeholder,
            placeholder_text_color=COLORS["text_muted"],
            font=FONTS["mono_md"],
            show="•",
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(10, 4), pady=2)
        if on_submit is not None:
            self.entry.bind("<Return>", lambda _e: on_submit())

        self.toggle_btn = ctk.CTkButton(
            wrap,
            text="",
            image=get_icon("eye", COLORS["text_secondary"], 17),
            width=36,
            height=32,
            corner_radius=8,
            fg_color="transparent",
            hover_color=COLORS["bg_card_alt"],
            command=self._toggle_visibility,
        )
        self.toggle_btn.grid(row=0, column=1, padx=(0, 5), pady=4)

    def _toggle_visibility(self) -> None:
        self._visible = not self._visible
        self.entry.configure(show="" if self._visible else "•")
        icon_name = "eye_off" if self._visible else "eye"
        self.toggle_btn.configure(image=get_icon(icon_name, COLORS["text_secondary"], 17))

    def get(self) -> str:
        return self.entry.get()

    def clear(self) -> None:
        self.entry.delete(0, "end")


class SidebarNav(ctk.CTkFrame):
    """Fixed fintech sidebar navigation with active indicator and secure logout."""

    def __init__(
        self,
        master,
        role_title: str,
        subtitle: str,
        nav_items: Sequence[Tuple[str, str, str]],  # (key, label, icon_name)
        on_select: Callable[[str], None],
        on_logout: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=0,
            width=250,
        )
        self.grid_propagate(False)
        self._on_select = on_select
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._items = list(nav_items)

        # Brand Header
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(22, 14))
        ctk.CTkLabel(brand, text="", image=get_brand_logo(40)).pack(side="left")
        titles = ctk.CTkFrame(brand, fg_color="transparent")
        titles.pack(side="left", padx=(12, 0))
        ctk.CTkLabel(
            titles,
            text="VAULTX BANK ATM",
            font=FONTS["h3"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            titles,
            text="MASM Core Engine",
            font=FONTS["small"],
            text_color=COLORS["cyan"],
            anchor="w",
        ).pack(anchor="w")

        # Session Badge Card
        session_card = Card(
            self,
            fg_color=COLORS["bg_card"],
            border_color=COLORS["border"],
            corner_radius=12,
        )
        session_card.pack(fill="x", padx=16, pady=(4, 18))
        ctk.CTkLabel(
            session_card,
            text=role_title,
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=12, pady=(10, 1))
        ctk.CTkLabel(
            session_card,
            text=subtitle,
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).pack(fill="x", padx=12, pady=(0, 10))

        # Section Label
        ctk.CTkLabel(
            self,
            text="NAVIGATION",
            font=FONTS["small_bold"],
            text_color=COLORS["text_muted"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 6))

        # Nav Items
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, padx=12)

        for key, label, icon_name in self._items:
            btn = ctk.CTkButton(
                nav_frame,
                text=f"  {label}",
                image=get_icon(icon_name, COLORS["text_secondary"], 18),
                anchor="w",
                height=42,
                corner_radius=10,
                font=FONTS["body_bold"],
                fg_color="transparent",
                text_color=COLORS["text_secondary"],
                hover_color=COLORS["bg_card"],
                command=lambda k=key: self._handle_click(k),
            )
            btn.pack(fill="x", pady=3)
            self._buttons[key] = btn

        # Footer & Secure Logout
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", side="bottom", padx=14, pady=18)

        ctk.CTkButton(
            footer,
            text="  Secure Logout",
            image=get_icon("logout", COLORS["error"], 18),
            anchor="w",
            height=42,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["error_bg"],
            text_color=COLORS["error"],
            border_color=COLORS["error"],
            border_width=1,
            hover_color="#471D28",
            command=on_logout,
        ).pack(fill="x")

    def _handle_click(self, key: str) -> None:
        self.set_active(key)
        self._on_select(key)

    def set_active(self, active_key: str) -> None:
        for key, _label, icon_name in self._items:
            btn = self._buttons[key]
            if key == active_key:
                btn.configure(
                    fg_color=COLORS["accent"],
                    text_color=COLORS["text_primary"],
                    hover_color=COLORS["accent_hover"],
                    image=get_icon(icon_name, COLORS["text_primary"], 18),
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_secondary"],
                    hover_color=COLORS["bg_card"],
                    image=get_icon(icon_name, COLORS["text_secondary"], 18),
                )


class ToastNotification(ctk.CTkFrame):
    """Floating non-blocking notification banner."""

    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_card"],
            border_color=COLORS["accent"],
            border_width=1,
            corner_radius=12,
        )
        self._after_id: Optional[str] = None
        self.icon_label = ctk.CTkLabel(self, text="")
        self.icon_label.pack(side="left", padx=(14, 8), pady=10)
        self.msg_label = ctk.CTkLabel(
            self,
            text="",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            wraplength=360,
            justify="left",
        )
        self.msg_label.pack(side="left", padx=(0, 16), pady=10)

    def show(self, message: str, kind: str = "success", duration_ms: int = 3800) -> None:
        palette = {
            "success": (COLORS["success_bg"], COLORS["success"], "check"),
            "error": (COLORS["error_bg"], COLORS["error"], "alert"),
            "info": (COLORS["cyan_soft"], COLORS["cyan"], "check"),
        }
        bg, fg, icon_name = palette.get(kind, palette["info"])
        self.configure(fg_color=bg, border_color=fg)
        self.icon_label.configure(image=get_icon(icon_name, fg, 19))
        self.msg_label.configure(text=message, text_color=COLORS["text_primary"])

        self.place(relx=0.98, rely=0.03, anchor="ne")
        self.lift()

        if self._after_id is not None:
            self.after_cancel(self._after_id)
        self._after_id = self.after(duration_ms, self.hide)

    def hide(self) -> None:
        self._after_id = None
        self.place_forget()


class LoadingOverlay(ctk.CTkFrame):
    """Centered loading pill displayed while Assembly backend processes a request."""

    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_card"],
            border_color=COLORS["cyan"],
            border_width=1,
            corner_radius=14,
        )
        self.bar = ctk.CTkProgressBar(
            self,
            width=210,
            height=6,
            mode="indeterminate",
            progress_color=COLORS["cyan"],
            fg_color=COLORS["bg_input"],
        )
        self.label = ctk.CTkLabel(
            self,
            text="Processing in MASM Backend...",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        )
        self.label.pack(padx=24, pady=(16, 8))
        self.bar.pack(padx=24, pady=(0, 18))

    def show(self, text: str = "Processing in MASM Backend...") -> None:
        self.label.configure(text=text)
        self.place(relx=0.5, rely=0.5, anchor="center")
        self.lift()
        self.bar.start()

    def hide(self) -> None:
        self.bar.stop()
        self.place_forget()


class ReceiptModal(ctk.CTkToplevel):
    """Sleek digital ATM receipt modal after financial transactions."""

    def __init__(
        self,
        master,
        title: str,
        receipt: TxReceipt,
        holder_name: str,
        tx_kind: str,
    ) -> None:
        super().__init__(master)
        self.title("Digital ATM Receipt")
        self.geometry("420x470")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_primary"])
        self.transient(master)
        self.grab_set()

        card = Card(self, fg_color=COLORS["bg_card"], border_color=COLORS["border_light"])
        card.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            card,
            text="",
            image=get_icon("check", COLORS["success"], 42),
        ).pack(pady=(22, 8))

        ctk.CTkLabel(
            card,
            text=title,
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
        ).pack()

        ctk.CTkLabel(
            card,
            text=format_cents(receipt.amount_cents),
            font=("Segoe UI", 28, "bold"),
            text_color=COLORS["cyan"],
        ).pack(pady=(6, 14))

        details = ctk.CTkFrame(
            card,
            fg_color=COLORS["bg_secondary"],
            corner_radius=12,
            border_color=COLORS["border"],
            border_width=1,
        )
        details.pack(fill="x", padx=20, pady=(0, 18))

        rows = [
            ("Transaction ID", f"#{receipt.tx_id:06d}"),
            ("Transaction Type", tx_kind),
            ("Account Holder", holder_name),
            ("Account Number", str(receipt.acc_num)),
            ("Updated Balance", format_cents(receipt.balance_after_cents)),
            ("Timestamp", receipt.timestamp),
        ]
        for idx, (k, v) in enumerate(rows):
            r = ctk.CTkFrame(details, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=(8 if idx == 0 else 4, 8 if idx == len(rows) - 1 else 4))
            ctk.CTkLabel(
                r,
                text=k,
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).pack(side="left")
            ctk.CTkLabel(
                r,
                text=v,
                font=FONTS["mono_sm"] if k in ("Transaction ID", "Account Number", "Updated Balance", "Timestamp") else FONTS["small_bold"],
                text_color=COLORS["text_primary"],
            ).pack(side="right")

        ctk.CTkButton(
            card,
            text="Done",
            height=42,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self.destroy,
        ).pack(fill="x", padx=20, pady=(0, 18))


class ConfirmDialog(ctk.CTkToplevel):
    """Styled confirmation dialog for critical administrative actions."""

    def __init__(
        self,
        master,
        title: str,
        message: str,
        confirm_text: str = "Confirm",
        danger: bool = False,
        on_confirm: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(master)
        self.title(title)
        self.geometry("410x230")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_primary"])
        self.transient(master)
        self.grab_set()
        self._on_confirm = on_confirm

        card = Card(self, fg_color=COLORS["bg_card"], border_color=COLORS["border_light"])
        card.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            card,
            text=title,
            font=FONTS["h2"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(fill="x", padx=20, pady=(18, 8))

        ctk.CTkLabel(
            card,
            text=message,
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            wraplength=330,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=20, pady=(0, 20))

        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(fill="x", side="bottom", padx=20, pady=(0, 18))

        ctk.CTkButton(
            btns,
            text="Cancel",
            height=38,
            width=110,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            hover_color=COLORS["bg_card_alt"],
            command=self.destroy,
        ).pack(side="left")

        btn_color = COLORS["error"] if danger else COLORS["accent"]
        btn_hover = COLORS["error_hover"] if danger else COLORS["accent_hover"]
        ctk.CTkButton(
            btns,
            text=confirm_text,
            height=38,
            width=140,
            corner_radius=10,
            font=FONTS["body_bold"],
            fg_color=btn_color,
            hover_color=btn_hover,
            command=self._confirm,
        ).pack(side="right")

    def _confirm(self) -> None:
        self.destroy()
        if self._on_confirm:
            self._on_confirm()
