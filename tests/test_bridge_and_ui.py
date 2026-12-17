"""End-to-end tests for Python-Assembly bridge and CustomTkinter UI views."""
import unittest
from pathlib import Path

from frontend.bridge import (
    ATMBackendBridge,
    BackendError,
    format_cents,
    parse_dollars_to_cents,
)
from main import ATMApp

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


class TestBridgeAndGUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        for dat in DATA_DIR.glob("*.dat"):
            dat.unlink()

    def test_01_currency_helpers(self) -> None:
        self.assertEqual(format_cents(125050), "$1,250.50")
        self.assertEqual(parse_dollars_to_cents("250.75"), 25075)
        self.assertEqual(parse_dollars_to_cents("$1,000"), 100000)
        with self.assertRaises(ValueError):
            parse_dollars_to_cents("-5")
        with self.assertRaises(ValueError):
            parse_dollars_to_cents("0", allow_zero=False)

    def test_02_bridge_end_to_end(self) -> None:
        bridge = ATMBackendBridge()
        bridge.ensure_backend_ready()

        # Admin login & stats
        self.assertEqual(bridge.login_admin("1234"), "ATM System Administrator")
        stats = bridge.get_admin_stats()
        self.assertEqual(stats.total_customers, 3)

        # Create account through bridge -> Assembly
        next_acc = bridge.get_next_account_number()
        created = bridge.create_account(
            acc_num=next_acc,
            full_name="Omar Farooq",
            pin="5678",
            confirm_pin="5678",
            initial_deposit_cents=85000,
            contact="+92-345-5550199",
        )
        self.assertEqual(created["acc_num"], next_acc)
        self.assertEqual(created["balance_cents"], 85000)

        # Immediate login with newly created account
        acc = bridge.login_customer(str(next_acc), "5678")
        self.assertEqual(acc.full_name, "Omar Farooq")
        self.assertEqual(acc.balance_cents, 85000)

        # Deposit & Withdraw
        dep = bridge.deposit(next_acc, 15000)
        self.assertEqual(dep.balance_after_cents, 100000)
        wd = bridge.withdraw(next_acc, 25000)
        self.assertEqual(wd.balance_after_cents, 75000)

        # PIN change
        msg = bridge.change_pin(next_acc, "5678", "9090", "9090")
        self.assertIn("updated", msg.lower())
        with self.assertRaises(BackendError):
            bridge.login_customer(str(next_acc), "5678")
        acc2 = bridge.login_customer(str(next_acc), "9090")
        self.assertEqual(acc2.balance_cents, 75000)

    def test_03_gui_smoke_all_screens(self) -> None:
        app = ATMApp()
        try:
            app.update()
            # Switch to Admin Dashboard & traverse all panels
            app._on_admin_login("ATM System Administrator")
            admin_view = app.current_view
            for key in ("overview", "accounts", "create_account", "vault", "history", "security"):
                admin_view.show_section(key)
                app.update()

            # Switch to Customer Dashboard & traverse all panels
            cust = app.bridge.login_customer("10010001", "1111")
            app._on_customer_login(cust)
            cust_view = app.current_view
            for key in ("overview", "withdraw", "deposit", "balance", "pin", "history"):
                cust_view.show_section(key)
                app.update()

            # Return to Login screen
            app.show_login()
            app.update()
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main(verbosity=2)
