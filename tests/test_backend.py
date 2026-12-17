"""Comprehensive integration tests for the MASM/Irvine32 ATM backend."""
import os
import shutil
import subprocess
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_EXE = PROJECT_ROOT / "backend" / "bin" / "atm_backend.exe"
DATA_DIR = PROJECT_ROOT / "data"


def run_cmd(cmd: str) -> tuple[int, list[str]]:
    res = subprocess.run(
        [str(BACKEND_EXE)],
        input=cmd + "\n",
        cwd=str(PROJECT_ROOT),
        text=True,
        capture_output=True,
        check=False,
    )
    lines = [line for line in res.stdout.splitlines() if line.strip()]
    return res.returncode, lines


class TestAssemblyBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        for dat in DATA_DIR.glob("*.dat"):
            dat.unlink()

    def test_01_init_and_stats(self) -> None:
        rc, lines = run_cmd("INIT")
        self.assertEqual(rc, 0)
        self.assertEqual(lines[0], "OK|Backend initialized.")

        rc, lines = run_cmd("GET_ADMIN_STATS")
        self.assertEqual(rc, 0)
        parts = lines[0].split("|")
        self.assertEqual(parts[0], "OK")
        self.assertEqual(parts[1], "3")          # 3 seed customers
        self.assertEqual(parts[2], "3")          # 3 active
        self.assertEqual(parts[3], "0")          # 0 blocked
        self.assertEqual(parts[4], "25000000")   # $250,000.00 ATM cash
        self.assertEqual(parts[5], "1955000")    # $19,550.00 deposits
        self.assertEqual(parts[6], "0")          # $0 withdrawals
        self.assertEqual(parts[7], "1955000")    # $19,550.00 total customer balance
        self.assertEqual(parts[8], "3")          # 3 txs
        self.assertEqual(parts[9], "10010004")   # nextAccNum

    def test_02_transactions_seed_acc_nums(self) -> None:
        rc, lines = run_cmd("LIST_TRANSACTIONS|0|10")
        self.assertEqual(rc, 0)
        self.assertEqual(lines[0], "OK|3")
        tx_accs = [line.split("|")[2] for line in lines[1:]]
        self.assertEqual(tx_accs, ["10010003", "10010002", "10010001"])

    def test_03_admin_login(self) -> None:
        rc, lines = run_cmd("LOGIN_ADMIN|9999")
        self.assertEqual(rc, 0)
        self.assertTrue(lines[0].startswith("ERR|INVALID_PIN|"))

        rc, lines = run_cmd("LOGIN_ADMIN|1234")
        self.assertEqual(rc, 0)
        self.assertEqual(lines[0], "OK|ADMIN|ATM System Administrator")

    def test_04_create_account_and_validation(self) -> None:
        # Next acc
        rc, lines = run_cmd("GET_NEXT_ACC")
        self.assertEqual(lines[0], "OK|10010004")

        # Duplicate account rejected
        rc, lines = run_cmd("CREATE_ACCOUNT|10010001|Test User|1234|1234|50000|555")
        self.assertTrue(lines[0].startswith("ERR|DUPLICATE_ACCOUNT|"))

        # PIN mismatch rejected
        rc, lines = run_cmd("CREATE_ACCOUNT|10010004|Bilal Ahmed|4567|4568|50000|")
        self.assertTrue(lines[0].startswith("ERR|INVALID_PIN|"))

        # Non-digit PIN rejected
        rc, lines = run_cmd("CREATE_ACCOUNT|10010004|Bilal Ahmed|12ab|12ab|50000|")
        self.assertTrue(lines[0].startswith("ERR|INVALID_PIN|"))

        # Valid creation (with optional empty contact)
        rc, lines = run_cmd("CREATE_ACCOUNT|10010004|Bilal Ahmed|4567|4567|150000|+92-301-1112233")
        self.assertEqual(rc, 0)
        parts = lines[0].split("|")
        self.assertEqual(parts[0], "OK")
        self.assertEqual(parts[1], "10010004")
        self.assertEqual(parts[2], "Bilal Ahmed")
        self.assertEqual(parts[3], "150000")

        # Immediate login with newly created account
        rc, lines = run_cmd("LOGIN_CUSTOMER|10010004|4567")
        self.assertEqual(rc, 0)
        parts = lines[0].split("|")
        self.assertEqual(parts[0], "OK")
        self.assertEqual(parts[1], "10010004")
        self.assertEqual(parts[4], "150000")

    def test_05_deposit_withdraw_and_errors(self) -> None:
        # Deposit $500.00 -> balance $2,000.00
        rc, lines = run_cmd("DEPOSIT|10010004|50000")
        self.assertEqual(rc, 0)
        parts = lines[0].split("|")
        self.assertEqual(parts[0], "OK")
        self.assertEqual(parts[4], "200000")
        self.assertEqual(parts[5], "25050000")

        # Withdraw $250.00 -> balance $1,750.00
        rc, lines = run_cmd("WITHDRAW|10010004|25000")
        self.assertEqual(rc, 0)
        parts = lines[0].split("|")
        self.assertEqual(parts[0], "OK")
        self.assertEqual(parts[4], "175000")
        self.assertEqual(parts[5], "25025000")

        # Overdraft rejected
        rc, lines = run_cmd("WITHDRAW|10010004|999999")
        self.assertTrue(lines[0].startswith("ERR|INSUFFICIENT_FUNDS|"))

    def test_06_pin_change_block_update_refill(self) -> None:
        # Change PIN
        rc, lines = run_cmd("CHANGE_PIN|10010004|4567|7890|7890")
        self.assertEqual(lines[0], "OK|10010004|PIN updated successfully.")

        # Old PIN fails, new PIN succeeds
        rc, lines = run_cmd("LOGIN_CUSTOMER|10010004|4567")
        self.assertTrue(lines[0].startswith("ERR|INVALID_CREDENTIALS|"))
        rc, lines = run_cmd("LOGIN_CUSTOMER|10010004|7890")
        self.assertTrue(lines[0].startswith("OK|10010004|"))

        # Block account
        rc, lines = run_cmd("SET_ACCOUNT_STATUS|10010004|0")
        self.assertEqual(lines[0], "OK|10010004|0")
        rc, lines = run_cmd("LOGIN_CUSTOMER|10010004|7890")
        self.assertTrue(lines[0].startswith("ERR|ACCOUNT_BLOCKED|"))

        # Unblock & update
        rc, lines = run_cmd("SET_ACCOUNT_STATUS|10010004|1")
        self.assertEqual(lines[0], "OK|10010004|1")
        rc, lines = run_cmd("UPDATE_ACCOUNT|10010004|Bilal A. Malik|+92-301-9998877")
        self.assertEqual(lines[0], "OK|10010004|Bilal A. Malik|+92-301-9998877")

        # Refill ATM
        rc, lines = run_cmd("REFILL_ATM|1000000")
        self.assertEqual(rc, 0)
        parts = lines[0].split("|")
        self.assertEqual(parts[0], "OK")
        self.assertEqual(parts[2], "26025000")


if __name__ == "__main__":
    unittest.main(verbosity=2)
