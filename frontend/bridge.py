"""Reliable Python-to-MASM Assembly IPC Bridge for ATM Management System."""
from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_EXE = PROJECT_ROOT / "backend" / "bin" / "atm_backend.exe"
BUILD_SCRIPT = PROJECT_ROOT / "backend" / "build.ps1"

TX_TYPE_LABELS = {
    1: "Cash Deposit",
    2: "Cash Withdrawal",
    3: "Initial Deposit",
    4: "ATM Vault Refill",
    5: "PIN Change",
    6: "Account Blocked",
    7: "Account Unblocked",
    8: "Account Updated",
}


class BackendError(Exception):
    """Raised when the MASM Assembly backend returns ERR|code|message."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


@dataclass(frozen=True)
class AdminStats:
    total_customers: int
    active_customers: int
    blocked_customers: int
    atm_cash_cents: int
    total_deposits_cents: int
    total_withdrawals_cents: int
    total_customer_balance_cents: int
    tx_count: int
    next_acc_num: int


@dataclass(frozen=True)
class Account:
    acc_num: int
    full_name: str
    contact: str
    balance_cents: int
    status: int  # 1 = Active, 0 = Blocked
    created_at: str

    @property
    def is_active(self) -> bool:
        return self.status == 1


@dataclass(frozen=True)
class Transaction:
    tx_id: int
    acc_num: int
    tx_type: int
    amount_cents: int
    balance_after_cents: int
    timestamp: str
    note: str

    @property
    def type_label(self) -> str:
        return TX_TYPE_LABELS.get(self.tx_type, f"Event #{self.tx_type}")


@dataclass(frozen=True)
class TxReceipt:
    tx_id: int
    acc_num: int
    amount_cents: int
    balance_after_cents: int
    atm_cash_cents: int
    timestamp: str


def format_cents(cents: int) -> str:
    """Format integer cents into currency string e.g. $1,250.00."""
    sign = "-" if cents < 0 else ""
    abs_cents = abs(cents)
    dollars = abs_cents // 100
    rem = abs_cents % 100
    return f"{sign}${dollars:,}.{rem:02d}"


def parse_dollars_to_cents(raw: str, allow_zero: bool = False) -> int:
    """Parse user-entered dollar amount (e.g. '150', '150.50') to integer cents."""
    cleaned = raw.strip().replace(",", "").replace("$", "")
    if not cleaned:
        raise ValueError("Please enter an amount.")
    try:
        dec = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("Amount must be a valid number (e.g. 250 or 250.00).") from exc

    if dec.as_tuple().exponent < -2:
        raise ValueError("Amount cannot have more than 2 decimal places.")

    cents = int((dec * 100).to_integral_value())
    if allow_zero:
        if cents < 0:
            raise ValueError("Amount cannot be negative.")
    else:
        if cents <= 0:
            raise ValueError("Amount must be greater than $0.00.")

    if cents > 2_000_000_000:
        raise ValueError("Amount exceeds the maximum single-transaction limit ($20,000,000.00).")
    return cents


def sanitize_field(value: str) -> str:
    """Strip protocol delimiters so user input cannot break pipe framing."""
    return value.replace("|", " ").replace("\r", " ").replace("\n", " ").strip()


class ATMBackendBridge:
    """Stateless, atomic request/response bridge to atm_backend.exe."""

    def __init__(self, exe_path: Optional[Path] = None) -> None:
        self.exe_path = exe_path or BACKEND_EXE

    def ensure_backend_ready(self) -> None:
        if not self.exe_path.exists():
            if BUILD_SCRIPT.exists():
                subprocess.run(
                    [
                        "powershell",
                        "-ExecutionPolicy",
                        "Bypass",
                        "-File",
                        str(BUILD_SCRIPT),
                    ],
                    cwd=str(PROJECT_ROOT),
                    check=True,
                    capture_output=True,
                    text=True,
                )
            if not self.exe_path.exists():
                raise BackendError(
                    "BACKEND_MISSING",
                    f"Assembly backend executable not found at {self.exe_path}.",
                )
        self._execute("INIT")

    def _execute(self, command: str) -> List[str]:
        if not self.exe_path.exists():
            raise BackendError("BACKEND_MISSING", "Assembly backend executable is missing.")

        creation_flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        proc = subprocess.run(
            [str(self.exe_path)],
            input=command + "\n",
            cwd=str(PROJECT_ROOT),
            text=True,
            capture_output=True,
            timeout=10,
            creationflags=creation_flags,
            check=False,
        )
        if proc.returncode != 0:
            raise BackendError(
                "BACKEND_CRASH",
                f"Assembly backend exited unexpectedly (code {proc.returncode}).",
            )

        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        if not lines:
            raise BackendError("EMPTY_RESPONSE", "No response received from Assembly backend.")

        first = lines[0].split("|")
        if first[0] == "ERR":
            code = first[1] if len(first) > 1 else "BACKEND_ERROR"
            msg = first[2] if len(first) > 2 else "Operation failed in Assembly backend."
            raise BackendError(code, msg)

        if first[0] != "OK":
            raise BackendError("MALFORMED_RESPONSE", f"Unexpected response: {lines[0]}")

        return lines

    # ---- Authentication ----

    def login_admin(self, pin: str) -> str:
        lines = self._execute(f"LOGIN_ADMIN|{sanitize_field(pin)}")
        parts = lines[0].split("|")
        return parts[2] if len(parts) > 2 else "Administrator"

    def login_customer(self, acc_num: str, pin: str) -> Account:
        lines = self._execute(
            f"LOGIN_CUSTOMER|{sanitize_field(acc_num)}|{sanitize_field(pin)}"
        )
        return self._parse_account(lines[0].split("|")[1:])

    # ---- Admin Queries & Actions ----

    def get_admin_stats(self) -> AdminStats:
        lines = self._execute("GET_ADMIN_STATS")
        p = lines[0].split("|")
        return AdminStats(
            total_customers=int(p[1]),
            active_customers=int(p[2]),
            blocked_customers=int(p[3]),
            atm_cash_cents=int(p[4]),
            total_deposits_cents=int(p[5]),
            total_withdrawals_cents=int(p[6]),
            total_customer_balance_cents=int(p[7]),
            tx_count=int(p[8]),
            next_acc_num=int(p[9]),
        )

    def get_next_account_number(self) -> int:
        lines = self._execute("GET_NEXT_ACC")
        return int(lines[0].split("|")[1])

    def create_account(
        self,
        acc_num: int,
        full_name: str,
        pin: str,
        confirm_pin: str,
        initial_deposit_cents: int,
        contact: str = "",
    ) -> dict:
        cmd = "|".join(
            [
                "CREATE_ACCOUNT",
                str(acc_num),
                sanitize_field(full_name),
                sanitize_field(pin),
                sanitize_field(confirm_pin),
                str(initial_deposit_cents),
                sanitize_field(contact),
            ]
        )
        lines = self._execute(cmd)
        p = lines[0].split("|")
        return {
            "acc_num": int(p[1]),
            "full_name": p[2],
            "balance_cents": int(p[3]),
            "created_at": p[4] if len(p) > 4 else "",
        }

    def list_accounts(self) -> List[Account]:
        lines = self._execute("LIST_ACCOUNTS")
        accounts: List[Account] = []
        for line in lines[1:]:
            p = line.split("|")
            if p[0] == "ACC":
                accounts.append(self._parse_account(p[1:]))
        return accounts

    def get_account(self, acc_num: int) -> Account:
        lines = self._execute(f"GET_ACCOUNT|{acc_num}")
        return self._parse_account(lines[0].split("|")[1:])

    def update_account(self, acc_num: int, full_name: str, contact: str) -> None:
        self._execute(
            f"UPDATE_ACCOUNT|{acc_num}|{sanitize_field(full_name)}|{sanitize_field(contact)}"
        )

    def set_account_status(self, acc_num: int, active: bool) -> None:
        self._execute(f"SET_ACCOUNT_STATUS|{acc_num}|{1 if active else 0}")

    def reset_pin_admin(self, acc_num: int, new_pin: str) -> str:
        lines = self._execute(f"RESET_PIN_ADMIN|{acc_num}|{sanitize_field(new_pin)}")
        return lines[0].split("|")[2]

    def refill_atm(self, amount_cents: int) -> dict:
        lines = self._execute(f"REFILL_ATM|{amount_cents}")
        p = lines[0].split("|")
        return {
            "tx_id": int(p[1]),
            "atm_cash_cents": int(p[2]),
            "timestamp": p[3] if len(p) > 3 else "",
        }

    def change_admin_pin(self, old_pin: str, new_pin: str, confirm_pin: str) -> str:
        lines = self._execute(
            f"CHANGE_ADMIN_PIN|{sanitize_field(old_pin)}|{sanitize_field(new_pin)}|{sanitize_field(confirm_pin)}"
        )
        return lines[0].split("|")[2]

    # ---- Customer Operations ----

    def withdraw(self, acc_num: int, amount_cents: int) -> TxReceipt:
        lines = self._execute(f"WITHDRAW|{acc_num}|{amount_cents}")
        p = lines[0].split("|")
        return TxReceipt(
            tx_id=int(p[1]),
            acc_num=int(p[2]),
            amount_cents=int(p[3]),
            balance_after_cents=int(p[4]),
            atm_cash_cents=int(p[5]),
            timestamp=p[6] if len(p) > 6 else "",
        )

    def deposit(self, acc_num: int, amount_cents: int) -> TxReceipt:
        lines = self._execute(f"DEPOSIT|{acc_num}|{amount_cents}")
        p = lines[0].split("|")
        return TxReceipt(
            tx_id=int(p[1]),
            acc_num=int(p[2]),
            amount_cents=int(p[3]),
            balance_after_cents=int(p[4]),
            atm_cash_cents=int(p[5]),
            timestamp=p[6] if len(p) > 6 else "",
        )

    def change_pin(self, acc_num: int, old_pin: str, new_pin: str, confirm_pin: str) -> str:
        lines = self._execute(
            f"CHANGE_PIN|{acc_num}|{sanitize_field(old_pin)}|{sanitize_field(new_pin)}|{sanitize_field(confirm_pin)}"
        )
        return lines[0].split("|")[2]

    def list_transactions(self, acc_num_filter: int = 0, limit: int = 200) -> List[Transaction]:
        lines = self._execute(f"LIST_TRANSACTIONS|{acc_num_filter}|{limit}")
        txs: List[Transaction] = []
        for line in lines[1:]:
            p = line.split("|")
            if p[0] == "TX":
                txs.append(
                    Transaction(
                        tx_id=int(p[1]),
                        acc_num=int(p[2]),
                        tx_type=int(p[3]),
                        amount_cents=int(p[4]),
                        balance_after_cents=int(p[5]),
                        timestamp=p[6],
                        note=p[7] if len(p) > 7 else "",
                    )
                )
        return txs

    @staticmethod
    def _parse_account(fields: List[str]) -> Account:
        return Account(
            acc_num=int(fields[0]),
            full_name=fields[1],
            contact=fields[2],
            balance_cents=int(fields[3]),
            status=int(fields[4]),
            created_at=fields[5] if len(fields) > 5 else "",
        )
