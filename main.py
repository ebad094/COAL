"""Entry point for the Premium ATM Management System (Python CustomTkinter + MASM Assembly)."""
from __future__ import annotations

import sys
from tkinter import messagebox
import customtkinter as ctk

from frontend.bridge import ATMBackendBridge, Account, BackendError
from frontend.theme import COLORS
from frontend.views.admin_dashboard_view import AdminDashboardView
from frontend.views.customer_dashboard_view import CustomerDashboardView
from frontend.views.login_view import LoginView
from frontend.widgets import LoadingOverlay, ToastNotification


class ATMApp(ctk.CTk):
    """Main responsive application window managing authentication and workspace views."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("VAULTX BANK ATM — Premium ATM Management System (MASM + CustomTkinter)")
        self.geometry("1280x800")
        self.minsize(1080, 680)
        self.configure(fg_color=COLORS["bg_primary"])
        self._center_window(1280, 800)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.bridge = ATMBackendBridge()
        self.current_view: ctk.CTkFrame | None = None

        self.toast = ToastNotification(self)
        self.loading = LoadingOverlay(self)

        try:
            self.bridge.ensure_backend_ready()
        except Exception as exc:
            messagebox.showerror(
                "Backend Initialization Error",
                f"Failed to initialize MASM Assembly backend:\n{exc}",
            )
            self.destroy()
            sys.exit(1)

        self.show_login()

    def _center_window(self, w: int, h: int) -> None:
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def notify(self, message: str, kind: str = "success") -> None:
        self.toast.show(message, kind=kind)

    def _swap_view(self, view: ctk.CTkFrame) -> None:
        if self.current_view is not None:
            self.current_view.destroy()
        self.current_view = view
        self.current_view.grid(row=0, column=0, sticky="nsew")

    def show_login(self) -> None:
        view = LoginView(
            self,
            bridge=self.bridge,
            on_admin_login=self._on_admin_login,
            on_customer_login=self._on_customer_login,
        )
        self._swap_view(view)

    def _on_admin_login(self, admin_name: str) -> None:
        view = AdminDashboardView(
            self,
            bridge=self.bridge,
            admin_name=admin_name,
            notify=self.notify,
            on_logout=self.show_login,
        )
        self._swap_view(view)
        self.notify("Signed in as Administrator.", "success")

    def _on_customer_login(self, account: Account) -> None:
        view = CustomerDashboardView(
            self,
            bridge=self.bridge,
            account=account,
            notify=self.notify,
            on_logout=self.show_login,
        )
        self._swap_view(view)
        self.notify(f"Welcome back, {account.full_name}.", "success")


def main() -> None:
    app = ATMApp()
    app.mainloop()


if __name__ == "__main__":
    main()
