# VAULTX BANK ATM Management System

A full-stack **Computer Organization & Assembly Language (COAL)** university project featuring a **MASM x86 Assembly + Irvine32** banking backend and a modern **Python CustomTkinter** fintech interface.

## Architecture

- **Backend (`backend/atm_backend.asm`):**
  - Built with MASM-compatible `JWASM` + `JWlink` + `Irvine32.lib`.
  - Handles all core banking business logic: authentication (Admin & Customer), unique account number generation, account creation & validation, deposits, withdrawals, ATM vault cash tracking, account blocking/unblocking, profile updates, PIN management, dynamic dashboard statistics, and transaction logging.
  - Persists structured binary records in `data/atm_config.dat`, `data/accounts.dat`, and `data/transactions.dat`.
- **IPC Bridge (`frontend/bridge.py`):**
  - Stateless pipe-delimited request/response communication over Windows `STD_INPUT_HANDLE` / `STD_OUTPUT_HANDLE`.
- **Frontend (`frontend/` + `main.py`):**
  - Modern dark navy fintech UI built with CustomTkinter and custom supersampled Pillow vector icons.
  - Complete Admin & Customer portals covering all 10 application sections.

## Build & Run

1. **Assemble & Link the MASM Backend:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\backend\build.ps1
   ```
2. **Install Python Dependencies (if needed):**
   ```powershell
   python -m pip install -r requirements.txt
   ```
3. **Run the Application:**
   ```powershell
   python main.py
   ```
4. **Run Backend & Bridge Tests:**
   ```powershell
   python -m unittest discover -s tests -v
   ```

## Default Credentials

- **Administrator PIN:** `1234`
- **Starter Customer Accounts (seeded on initial run):**
  - `10010001` | PIN `1111` (MUHAMMAD EBAD)
  - `10010002` | PIN `2222` (ASIM JADOON)
  - `10010003` | PIN `3333` (BILAL HAIDER SHAH)
