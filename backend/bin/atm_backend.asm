; ============================================================================
; PREMIUM ATM MANAGEMENT SYSTEM - MASM / IRVINE32 BACKEND ENGINE
; ============================================================================
; Handles all banking business logic, authentication, validation, account
; lifecycle, ATM vault cash tracking, transaction logging, and binary file
; persistence using Irvine32 + Win32 File/Time/Pipe APIs.
;
; Protocol: Single request line on STDIN (pipe-delimited '|'), structured
;           response written to STDOUT.
; ============================================================================

INCLUDE c:\Users\ebad\.vscode\extensions\istareatscreens.masm-runner-1.0.0\native\irvine\Irvine32.inc

CreateDirectoryA PROTO,
    lpPathName:PTR BYTE,
    lpSecurityAttributes:DWORD

; ----------------------------------------------------------------------------
; CONSTANTS
; ----------------------------------------------------------------------------
CONFIG_MAGIC        EQU 41544D31h     ; 'ATM1'
MAX_ACCOUNTS        EQU 500
MAX_TRANSACTIONS    EQU 4096
MAX_FIELDS          EQU 16
INPUT_BUF_SIZE      EQU 4096
OUTPUT_BUF_SIZE     EQU 131072

ACC_ACTIVE          EQU 1
ACC_BLOCKED         EQU 0

TX_DEPOSIT          EQU 1
TX_WITHDRAWAL       EQU 2
TX_INITIAL_DEPOSIT  EQU 3
TX_ATM_REFILL       EQU 4
TX_PIN_CHANGE       EQU 5
TX_ACCOUNT_BLOCK    EQU 6
TX_ACCOUNT_UNBLOCK  EQU 7
TX_ACCOUNT_UPDATE   EQU 8

DEFAULT_ATM_CASH    EQU 25000000      ; $250,000.00 in cents
START_ACC_NUM       EQU 10010001
MAX_SAFE_CENTS      EQU 2000000000    ; $20,000,000.00 cap to prevent DWORD overflow

; ----------------------------------------------------------------------------
; STRUCTURES
; ----------------------------------------------------------------------------
ConfigRecord STRUCT
    magic            DWORD ?
    adminPin         BYTE 16 DUP(?)
    atmCash          DWORD ?
    totalDeposits    DWORD ?
    totalWithdrawals DWORD ?
    nextAccNum       DWORD ?
    accountCount     DWORD ?
    txCount          DWORD ?
    reserved         BYTE 20 DUP(?)
ConfigRecord ENDS                     ; 64 bytes

AccountRecord STRUCT
    accNum           DWORD ?
    pin              BYTE 12 DUP(?)
    fullName         BYTE 60 DUP(?)
    contact          BYTE 24 DUP(?)
    balance          DWORD ?
    status           DWORD ?
    createdAt        BYTE 20 DUP(?)
AccountRecord ENDS                    ; 128 bytes

TxRecord STRUCT
    txId             DWORD ?
    accNum           DWORD ?
    txType           DWORD ?
    amount           DWORD ?
    balanceAfter     DWORD ?
    timestamp        BYTE 20 DUP(?)
    note             BYTE 56 DUP(?)
TxRecord ENDS                         ; 96 bytes

; ----------------------------------------------------------------------------
; INITIALIZED DATA
; ----------------------------------------------------------------------------
.data
dataDir             BYTE "data", 0
configPath          BYTE "data\atm_config.dat", 0
accountsPath        BYTE "data\accounts.dat", 0
transactionsPath    BYTE "data\transactions.dat", 0

defaultAdminPin     BYTE "1234", 0
adminDisplayName    BYTE "ATM System Administrator", 0

; Seed starter accounts (created only on first initialization)
seedName1           BYTE "MUHAMMAD Ebad", 0
seedPin1            BYTE "1111", 0
seedContact1        BYTE "+92-313-1234567", 0

seedName2           BYTE "ASIM JADOON", 0
seedPin2            BYTE "2222", 0
seedContact2        BYTE "+92-321-9845120", 0

seedName3           BYTE "SYED BILAL HAIDER SHAH", 0
seedPin3            BYTE "3333", 0
seedContact3        BYTE "+92-333-7712045", 0

; Command strings
cmdInit             BYTE "INIT", 0
cmdLoginAdmin       BYTE "LOGIN_ADMIN", 0
cmdLoginCustomer    BYTE "LOGIN_CUSTOMER", 0
cmdGetAdminStats    BYTE "GET_ADMIN_STATS", 0
cmdGetNextAcc       BYTE "GET_NEXT_ACC", 0
cmdCreateAccount    BYTE "CREATE_ACCOUNT", 0
cmdListAccounts     BYTE "LIST_ACCOUNTS", 0
cmdGetAccount       BYTE "GET_ACCOUNT", 0
cmdUpdateAccount    BYTE "UPDATE_ACCOUNT", 0
cmdSetAccStatus     BYTE "SET_ACCOUNT_STATUS", 0
cmdWithdraw         BYTE "WITHDRAW", 0
cmdDeposit          BYTE "DEPOSIT", 0
cmdChangePin        BYTE "CHANGE_PIN", 0
cmdResetPinAdmin    BYTE "RESET_PIN_ADMIN", 0
cmdRefillAtm        BYTE "REFILL_ATM", 0
cmdChangeAdminPin   BYTE "CHANGE_ADMIN_PIN", 0
cmdListTx           BYTE "LIST_TRANSACTIONS", 0

; Protocol tokens & messages
tokOK               BYTE "OK", 0
tokERR              BYTE "ERR", 0
tokACC              BYTE "ACC", 0
tokTX               BYTE "TX", 0
tokADMIN            BYTE "ADMIN", 0

errBadReq           BYTE "BAD_REQUEST", 0
errUnknownCmd       BYTE "UNKNOWN_COMMAND", 0
errInvalidPin       BYTE "INVALID_PIN", 0
errInvalidCreds     BYTE "INVALID_CREDENTIALS", 0
errAccBlocked       BYTE "ACCOUNT_BLOCKED", 0
errAccNotFound      BYTE "ACCOUNT_NOT_FOUND", 0
errDupAcc           BYTE "DUPLICATE_ACCOUNT", 0
errInvalidData      BYTE "INVALID_DATA", 0
errInsuffFunds      BYTE "INSUFFICIENT_FUNDS", 0
errInsuffAtm        BYTE "INSUFFICIENT_ATM_CASH", 0
errLimitReached     BYTE "LIMIT_REACHED", 0
errOverflow         BYTE "AMOUNT_OVERFLOW", 0

msgBadReq           BYTE "Malformed or missing request fields.", 0
msgUnknownCmd       BYTE "Unknown backend command.", 0
msgInvalidAdminPin  BYTE "Invalid administrator PIN.", 0
msgInvalidCustCreds BYTE "Invalid account number or PIN.", 0
msgAccBlocked       BYTE "This account is blocked. Contact bank administrator.", 0
msgAccNotFound      BYTE "Customer account not found.", 0
msgDupAcc           BYTE "Account number already exists.", 0
msgNameRequired     BYTE "Customer full name is required.", 0
msgPinRules         BYTE "PIN must be 4 to 6 numeric digits.", 0
msgPinMismatch      BYTE "PIN and confirmation PIN do not match.", 0
msgPinSame          BYTE "New PIN must be different from current PIN.", 0
msgOldPinWrong      BYTE "Current PIN is incorrect.", 0
msgAccNumInvalid    BYTE "Account number must be at least 10000000.", 0
msgAmountInvalid    BYTE "Amount must be a positive valid value.", 0
msgDepositInvalid   BYTE "Initial deposit must be a valid non-negative amount.", 0
msgInsuffFunds      BYTE "Insufficient account balance for this withdrawal.", 0
msgInsuffAtm        BYTE "ATM vault has insufficient cash for this withdrawal.", 0
msgMaxAccounts      BYTE "Maximum account capacity reached.", 0
msgOverflow         BYTE "Amount exceeds maximum safe banking limit.", 0
msgStatusInvalid    BYTE "Invalid account status (use 0 or 1).", 0
msgPinUpdated       BYTE "PIN updated successfully.", 0
msgPinReset         BYTE "Customer PIN reset by administrator.", 0
msgInitDone         BYTE "Backend initialized.", 0

noteInitDeposit     BYTE "Initial account opening deposit", 0
noteDeposit         BYTE "ATM cash deposit", 0
noteWithdraw        BYTE "ATM cash withdrawal", 0
noteAtmRefill       BYTE "Admin ATM cash vault replenishment", 0
notePinChange       BYTE "Customer PIN changed", 0
notePinReset        BYTE "Admin PIN reset", 0
noteAccBlock        BYTE "Account blocked by admin", 0
noteAccUnblock      BYTE "Account unblocked by admin", 0
noteAccUpdate       BYTE "Account details updated by admin", 0

; ----------------------------------------------------------------------------
; UNINITIALIZED DATA
; ----------------------------------------------------------------------------
.data?
hStdIn              DWORD ?
hStdOut             DWORD ?
bytesRead           DWORD ?
bytesWritten        DWORD ?

inputBuf            BYTE INPUT_BUF_SIZE DUP(?)
outputBuf           BYTE OUTPUT_BUF_SIZE DUP(?)
outLen              DWORD ?

fieldPtrs           DWORD MAX_FIELDS DUP(?)
fieldCount          DWORD ?

config              ConfigRecord <>
accounts            BYTE (MAX_ACCOUNTS * SIZEOF AccountRecord) DUP(?)
transactions        BYTE (MAX_TRANSACTIONS * SIZEOF TxRecord) DUP(?)

sysTime             SYSTEMTIME <>
tempTimestamp       BYTE 24 DUP(?)
tempStr             BYTE 64 DUP(?)
tempAccNum          DWORD ?
tempAmount          DWORD ?
tempStatus          DWORD ?
tempLimit           DWORD ?

; ----------------------------------------------------------------------------
; CODE SECTION
; ----------------------------------------------------------------------------
.code

; ============================================================================
; OUTPUT BUFFER HELPERS
; ============================================================================

ResetOutput PROC
    mov outLen, 0
    mov BYTE PTR outputBuf[0], 0
    ret
ResetOutput ENDP

AppendChar PROC USES ecx
    ; AL = character to append
    mov ecx, outLen
    cmp ecx, OUTPUT_BUF_SIZE - 2
    jae @done
    mov BYTE PTR outputBuf[ecx], al
    inc ecx
    mov outLen, ecx
    mov BYTE PTR outputBuf[ecx], 0
@done:
    ret
AppendChar ENDP

AppendPipe PROC USES eax
    mov al, '|'
    call AppendChar
    ret
AppendPipe ENDP

AppendNewline PROC USES eax
    mov al, 10
    call AppendChar
    ret
AppendNewline ENDP

AppendStr PROC USES esi ecx eax
    ; ESI = pointer to null-terminated string
    test esi, esi
    jz @done
@loop:
    mov al, [esi]
    cmp al, 0
    je @done
    call AppendChar
    inc esi
    jmp @loop
@done:
    ret
AppendStr ENDP

AppendUint32 PROC USES eax ebx ecx edx
    ; EAX = unsigned 32-bit integer
    LOCAL digits[12]:BYTE
    mov ecx, 0
    mov ebx, 10
    cmp eax, 0
    jne @divLoop
    mov al, '0'
    call AppendChar
    ret
@divLoop:
    cmp eax, 0
    je @emit
    xor edx, edx
    div ebx
    add dl, '0'
    mov digits[ecx], dl
    inc ecx
    jmp @divLoop
@emit:
    cmp ecx, 0
    je @done
    dec ecx
    mov al, digits[ecx]
    call AppendChar
    jmp @emit
@done:
    ret
AppendUint32 ENDP

AppendTwoDigits PROC USES eax ebx edx
    ; EAX = value 0..99
    xor edx, edx
    mov ebx, 10
    div ebx
    add al, '0'
    push edx
    call AppendChar
    pop edx
    mov al, dl
    add al, '0'
    call AppendChar
    ret
AppendTwoDigits ENDP

FlushOutput PROC
    INVOKE WriteFile, hStdOut, ADDR outputBuf, outLen, ADDR bytesWritten, 0
    ret
FlushOutput ENDP

WriteError PROC
    ; ESI = error code ptr, EDI = error message ptr
    call ResetOutput
    push esi
    mov esi, OFFSET tokERR
    call AppendStr
    call AppendPipe
    pop esi
    call AppendStr
    call AppendPipe
    mov esi, edi
    call AppendStr
    call AppendNewline
    ret
WriteError ENDP

; ============================================================================
; STRING, PARSING & TIME HELPERS
; ============================================================================

ZeroMem PROC USES edi ecx eax
    ; EDI = ptr, ECX = byte count
    xor al, al
    rep stosb
    ret
ZeroMem ENDP

CopyStrBounded PROC USES esi edi ecx eax
    ; ESI = src, EDI = dst, ECX = max buffer size (incl null)
    cmp ecx, 0
    je @done
    dec ecx                     ; reserve space for null
@loop:
    cmp ecx, 0
    je @term
    mov al, [esi]
    cmp al, 0
    je @term
    mov [edi], al
    inc esi
    inc edi
    dec ecx
    jmp @loop
@term:
    mov BYTE PTR [edi], 0
@done:
    ret
CopyStrBounded ENDP

StrLen PROC USES esi
    ; ESI = string ptr -> returns EAX = length
    xor eax, eax
    test esi, esi
    jz @done
@loop:
    cmp BYTE PTR [esi + eax], 0
    je @done
    inc eax
    jmp @loop
@done:
    ret
StrLen ENDP

StrEqual PROC USES esi edi
    ; ESI = str1, EDI = str2 -> EAX = 1 if equal else 0
@loop:
    mov al, [esi]
    mov bl, [edi]
    cmp al, bl
    jne @notEq
    cmp al, 0
    je @eq
    inc esi
    inc edi
    jmp @loop
@eq:
    mov eax, 1
    ret
@notEq:
    xor eax, eax
    ret
StrEqual ENDP

ValidatePinFormat PROC USES esi
    ; ESI = pin string -> EAX = 1 if valid (4..6 ASCII digits), else 0
    call StrLen
    cmp eax, 4
    jb @bad
    cmp eax, 6
    ja @bad
@loop:
    mov al, [esi]
    cmp al, 0
    je @ok
    cmp al, '0'
    jb @bad
    cmp al, '9'
    ja @bad
    inc esi
    jmp @loop
@ok:
    mov eax, 1
    ret
@bad:
    xor eax, eax
    ret
ValidatePinFormat ENDP

ParseUint32Safe PROC USES esi ecx edx
    ; ESI = numeric ASCII string
    ; Returns EAX = parsed value, EBX = 1 if valid else 0
    xor eax, eax
    xor ebx, ebx
    test esi, esi
    jz @fail
    cmp BYTE PTR [esi], 0
    je @fail
@loop:
    mov cl, [esi]
    cmp cl, 0
    je @success
    cmp cl, '0'
    jb @fail
    cmp cl, '9'
    ja @fail
    sub cl, '0'
    movzx ecx, cl
    ; EAX = EAX * 10 + ECX with overflow check
    mov edx, 10
    mul edx
    jc @fail
    add eax, ecx
    jc @fail
    inc esi
    jmp @loop
@success:
    mov ebx, 1
    ret
@fail:
    xor eax, eax
    xor ebx, ebx
    ret
ParseUint32Safe ENDP

WriteTwoDigitsToBuf PROC USES eax ebx edx
    ; EAX = 0..99, EDI = dst (advances EDI by 2)
    xor edx, edx
    mov ebx, 10
    div ebx
    add al, '0'
    mov [edi], al
    inc edi
    add dl, '0'
    mov [edi], dl
    inc edi
    ret
WriteTwoDigitsToBuf ENDP

FormatNowTimestamp PROC USES eax ebx ecx edx edi
    ; EDI = destination buffer (>= 20 bytes)
    INVOKE GetLocalTime, ADDR sysTime

    ; Year (4 digits)
    movzx eax, sysTime.wYear
    xor edx, edx
    mov ebx, 100
    div ebx                     ; EAX = century, EDX = year%100
    push edx
    call WriteTwoDigitsToBuf
    pop eax
    call WriteTwoDigitsToBuf

    mov BYTE PTR [edi], '-'
    inc edi
    movzx eax, sysTime.wMonth
    call WriteTwoDigitsToBuf

    mov BYTE PTR [edi], '-'
    inc edi
    movzx eax, sysTime.wDay
    call WriteTwoDigitsToBuf

    mov BYTE PTR [edi], ' '
    inc edi
    movzx eax, sysTime.wHour
    call WriteTwoDigitsToBuf

    mov BYTE PTR [edi], ':'
    inc edi
    movzx eax, sysTime.wMinute
    call WriteTwoDigitsToBuf

    mov BYTE PTR [edi], ':'
    inc edi
    movzx eax, sysTime.wSecond
    call WriteTwoDigitsToBuf

    mov BYTE PTR [edi], 0
    ret
FormatNowTimestamp ENDP

; ============================================================================
; REQUEST PARSING
; ============================================================================

ReadStdinLine PROC USES ebx ecx edx esi
    ; Reads all available bytes from STDIN up to newline or EOF
    xor esi, esi
@readMore:
    mov ecx, INPUT_BUF_SIZE - 1
    sub ecx, esi
    cmp ecx, 0
    jle @terminate
    lea edx, inputBuf[esi]
    INVOKE ReadFile, hStdIn, edx, ecx, ADDR bytesRead, 0
    cmp eax, 0
    je @terminate
    mov eax, bytesRead
    cmp eax, 0
    je @terminate
    add esi, eax
    ; Check if newline already received
    xor ebx, ebx
@scanNL:
    cmp ebx, esi
    jge @readMore
    mov al, inputBuf[ebx]
    cmp al, 10
    je @foundNL
    inc ebx
    jmp @scanNL
@foundNL:
    mov esi, ebx
@terminate:
    ; Trim trailing CR/LF/spaces
@trimLoop:
    cmp esi, 0
    jle @done
    mov al, inputBuf[esi - 1]
    cmp al, 10
    je @chop
    cmp al, 13
    je @chop
    jmp @done
@chop:
    dec esi
    jmp @trimLoop
@done:
    mov BYTE PTR inputBuf[esi], 0
    mov eax, esi
    ret
ReadStdinLine ENDP

SplitRequest PROC USES esi ebx ecx
    ; Splits inputBuf by '|' into fieldPtrs[] and sets fieldCount
    mov fieldCount, 0
    cmp BYTE PTR inputBuf[0], 0
    je @done

    mov esi, OFFSET inputBuf
    mov fieldPtrs[0], esi
    mov fieldCount, 1

@loop:
    mov al, [esi]
    cmp al, 0
    je @done
    cmp al, '|'
    jne @next
    mov BYTE PTR [esi], 0
    mov ecx, fieldCount
    cmp ecx, MAX_FIELDS
    jae @done
    lea ebx, [esi + 1]
    mov fieldPtrs[ecx * 4], ebx
    inc fieldCount
@next:
    inc esi
    jmp @loop
@done:
    ret
SplitRequest ENDP

; ============================================================================
; PERSISTENCE (IRVINE32 FILE I/O)
; ============================================================================

SaveAllState PROC USES eax ecx edx
    ; Save config
    mov edx, OFFSET configPath
    call CreateOutputFile
    cmp eax, INVALID_HANDLE_VALUE
    je @done
    push eax
    mov edx, OFFSET config
    mov ecx, SIZEOF ConfigRecord
    call WriteToFile
    pop eax
    call CloseFile

    ; Save accounts
    mov edx, OFFSET accountsPath
    call CreateOutputFile
    cmp eax, INVALID_HANDLE_VALUE
    je @saveTx
    push eax
    mov eax, config.accountCount
    mov ecx, SIZEOF AccountRecord
    mul ecx
    mov ecx, eax
    mov edx, OFFSET accounts
    pop eax
    push eax
    cmp ecx, 0
    je @closeAcc
    call WriteToFile
@closeAcc:
    pop eax
    call CloseFile

@saveTx:
    mov edx, OFFSET transactionsPath
    call CreateOutputFile
    cmp eax, INVALID_HANDLE_VALUE
    je @done
    push eax
    mov eax, config.txCount
    mov ecx, SIZEOF TxRecord
    mul ecx
    mov ecx, eax
    mov edx, OFFSET transactions
    pop eax
    push eax
    cmp ecx, 0
    je @closeTx
    call WriteToFile
@closeTx:
    pop eax
    call CloseFile
@done:
    ret
SaveAllState ENDP

AppendTxInternal PROC USES eax ebx ecx edx esi edi
    ; Inputs:
    ;   EAX = accNum
    ;   EBX = txType
    ;   ECX = amountCents
    ;   EDX = balanceAfterCents
    ;   ESI = note string ptr
    push eax
    mov eax, config.txCount
    cmp eax, MAX_TRANSACTIONS
    jb @haveSpace
    ; Ring-shift oldest transaction out if full (keep newest MAX_TRANSACTIONS - 1)
    push esi
    push edi
    push ecx
    mov esi, OFFSET transactions + SIZEOF TxRecord
    mov edi, OFFSET transactions
    mov ecx, (MAX_TRANSACTIONS - 1) * SIZEOF TxRecord
    rep movsb
    pop ecx
    pop edi
    pop esi
    mov eax, MAX_TRANSACTIONS - 1
    mov config.txCount, eax
@haveSpace:
    ; Compute target TxRecord offset: EDI = &transactions[txCount]
    push ecx
    push edx
    mov eax, config.txCount
    mov edx, SIZEOF TxRecord
    mul edx
    mov edi, OFFSET transactions
    add edi, eax
    pop edx
    pop ecx
    pop eax                     ; restore accNum

    push ecx
    push eax
    mov ecx, SIZEOF TxRecord
    push edi
    call ZeroMem
    pop edi
    pop eax
    pop ecx

    ; Assign sequential txId based on existing last txId + 1
    push eax
    mov eax, config.txCount
    cmp eax, 0
    je @firstTxId
    push edx
    dec eax
    mov edx, SIZEOF TxRecord
    mul edx
    mov edx, OFFSET transactions
    add edx, eax
    mov eax, (TxRecord PTR [edx]).txId
    inc eax
    pop edx
    jmp @storeTxId
@firstTxId:
    mov eax, 1
@storeTxId:
    mov (TxRecord PTR [edi]).txId, eax
    pop eax

    mov (TxRecord PTR [edi]).accNum, eax
    mov (TxRecord PTR [edi]).txType, ebx
    mov (TxRecord PTR [edi]).amount, ecx
    mov (TxRecord PTR [edi]).balanceAfter, edx

    push edi
    lea edi, (TxRecord PTR [edi]).timestamp
    call FormatNowTimestamp
    pop edi

    push ecx
    lea edi, (TxRecord PTR [edi]).note
    mov ecx, 56
    call CopyStrBounded
    pop ecx

    inc config.txCount
    ret
AppendTxInternal ENDP

AddSeedAccount PROC USES eax ebx ecx edx esi edi
    ; EAX = accNum, EBX = balanceCents, ESI = fullName, EDX = pin, EDI = contact
    push eax
    push edx
    mov eax, config.accountCount
    mov ecx, SIZEOF AccountRecord
    mul ecx                     ; clobbers EDX:EAX
    mov ecx, OFFSET accounts
    add ecx, eax                ; ECX -> AccountRecord slot
    pop edx
    pop eax

    push ecx
    push eax
    push edi
    mov edi, ecx
    mov ecx, SIZEOF AccountRecord
    call ZeroMem
    pop edi
    pop eax
    pop ecx

    mov (AccountRecord PTR [ecx]).accNum, eax
    mov (AccountRecord PTR [ecx]).balance, ebx
    mov (AccountRecord PTR [ecx]).status, ACC_ACTIVE

    push esi
    push edi
    push ecx
    mov esi, edx                ; pin
    lea edi, (AccountRecord PTR [ecx]).pin
    mov ecx, 12
    call CopyStrBounded
    pop ecx
    pop edi
    pop esi

    push edi
    push ecx
    ; ESI already fullName
    lea edi, (AccountRecord PTR [ecx]).fullName
    mov ecx, 60
    call CopyStrBounded
    pop ecx
    pop edi

    push esi
    push edi
    push ecx
    mov esi, edi                ; contact
    lea edi, (AccountRecord PTR [ecx]).contact
    mov ecx, 24
    call CopyStrBounded
    pop ecx
    pop edi
    pop esi

    push edi
    lea edi, (AccountRecord PTR [ecx]).createdAt
    call FormatNowTimestamp
    pop edi

    inc config.accountCount
    add config.totalDeposits, ebx

    ; Log initial deposit tx
    push ebx
    push eax
    mov ecx, ebx                ; amount
    mov edx, ebx                ; balanceAfter
    mov ebx, TX_INITIAL_DEPOSIT
    mov esi, OFFSET noteInitDeposit
    call AppendTxInternal
    pop eax
    pop ebx
    ret
AddSeedAccount ENDP

EnsureInitialized PROC USES eax ebx ecx edx esi edi
    INVOKE CreateDirectoryA, ADDR dataDir, 0

    mov edx, OFFSET configPath
    call OpenInputFile
    cmp eax, INVALID_HANDLE_VALUE
    je @firstInit

    ; Read config
    push eax
    mov edx, OFFSET config
    mov ecx, SIZEOF ConfigRecord
    call ReadFromFile
    pop eax
    call CloseFile

    cmp config.magic, CONFIG_MAGIC
    jne @firstInit

    ; Clamp counts safely
    cmp config.accountCount, MAX_ACCOUNTS
    jbe @loadAcc
    mov config.accountCount, MAX_ACCOUNTS
@loadAcc:
    cmp config.txCount, MAX_TRANSACTIONS
    jbe @readAccFile
    mov config.txCount, MAX_TRANSACTIONS

@readAccFile:
    mov edx, OFFSET accountsPath
    call OpenInputFile
    cmp eax, INVALID_HANDLE_VALUE
    je @readTxFile
    push eax
    mov edx, OFFSET accounts
    mov ecx, MAX_ACCOUNTS * SIZEOF AccountRecord
    call ReadFromFile
    pop eax
    call CloseFile

@readTxFile:
    mov edx, OFFSET transactionsPath
    call OpenInputFile
    cmp eax, INVALID_HANDLE_VALUE
    je @done
    push eax
    mov edx, OFFSET transactions
    mov ecx, MAX_TRANSACTIONS * SIZEOF TxRecord
    call ReadFromFile
    pop eax
    call CloseFile
    jmp @done

@firstInit:
    mov edi, OFFSET config
    mov ecx, SIZEOF ConfigRecord
    call ZeroMem
    mov edi, OFFSET accounts
    mov ecx, MAX_ACCOUNTS * SIZEOF AccountRecord
    call ZeroMem
    mov edi, OFFSET transactions
    mov ecx, MAX_TRANSACTIONS * SIZEOF TxRecord
    call ZeroMem

    mov config.magic, CONFIG_MAGIC
    mov esi, OFFSET defaultAdminPin
    mov edi, OFFSET config.adminPin
    mov ecx, 16
    call CopyStrBounded

    mov config.atmCash, DEFAULT_ATM_CASH
    mov config.totalDeposits, 0
    mov config.totalWithdrawals, 0
    mov config.nextAccNum, 10010004
    mov config.accountCount, 0
    mov config.txCount, 0

    ; Seed 3 realistic starter accounts through actual data structures
    mov eax, 10010001
    mov ebx, 450000
    mov esi, OFFSET seedName1
    mov edx, OFFSET seedPin1
    mov edi, OFFSET seedContact1
    call AddSeedAccount

    mov eax, 10010002
    mov ebx, 1275000
    mov esi, OFFSET seedName2
    mov edx, OFFSET seedPin2
    mov edi, OFFSET seedContact2
    call AddSeedAccount

    mov eax, 10010003
    mov ebx, 230000
    mov esi, OFFSET seedName3
    mov edx, OFFSET seedPin3
    mov edi, OFFSET seedContact3
    call AddSeedAccount

    call SaveAllState
@done:
    ret
EnsureInitialized ENDP

; ============================================================================
; ACCOUNT LOOKUP & UNIQUE NUMBER GENERATION
; ============================================================================

FindAccountByNum PROC USES ebx ecx edx
    ; EAX = accNum -> returns ESI = ptr to AccountRecord or 0 if not found
    mov ecx, config.accountCount
    cmp ecx, 0
    je @notFound
    mov esi, OFFSET accounts
@loop:
    cmp (AccountRecord PTR [esi]).accNum, eax
    je @found
    add esi, SIZEOF AccountRecord
    dec ecx
    jnz @loop
@notFound:
    xor esi, esi
    ret
@found:
    ret
FindAccountByNum ENDP

EnsureNextAccNumUnique PROC USES eax esi
    ; Advances config.nextAccNum until it does not collide with any existing account
    cmp config.nextAccNum, 10000000
    jae @check
    mov config.nextAccNum, START_ACC_NUM
@check:
    mov eax, config.nextAccNum
    call FindAccountByNum
    test esi, esi
    jz @ok
    inc config.nextAccNum
    jmp @check
@ok:
    ret
EnsureNextAccNumUnique ENDP

; ============================================================================
; COMMAND HANDLERS
; ============================================================================

HandleInit PROC
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov esi, OFFSET msgInitDone
    call AppendStr
    call AppendNewline
    ret
HandleInit ENDP

HandleLoginAdmin PROC
    ; LOGIN_ADMIN|pin
    cmp fieldCount, 2
    jb @badReq
    mov esi, fieldPtrs[4]
    mov edi, OFFSET config.adminPin
    call StrEqual
    cmp eax, 1
    jne @badPin

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov esi, OFFSET tokADMIN
    call AppendStr
    call AppendPipe
    mov esi, OFFSET adminDisplayName
    call AppendStr
    call AppendNewline
    ret
@badPin:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgInvalidAdminPin
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleLoginAdmin ENDP

HandleLoginCustomer PROC
    ; LOGIN_CUSTOMER|accNum|pin
    cmp fieldCount, 3
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @badCreds
    call FindAccountByNum
    test esi, esi
    jz @badCreds

    ; Check status
    cmp (AccountRecord PTR [esi]).status, ACC_ACTIVE
    jne @blocked

    ; Compare PIN
    push esi
    lea edi, (AccountRecord PTR [esi]).pin
    mov esi, fieldPtrs[8]
    call StrEqual
    pop esi
    cmp eax, 1
    jne @badCreds

    ; Success: OK|accNum|fullName|contact|balance|status|createdAt
    mov edi, esi
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).fullName
    call AppendStr
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).contact
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).balance
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).status
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).createdAt
    call AppendStr
    call AppendNewline
    ret

@blocked:
    mov esi, OFFSET errAccBlocked
    mov edi, OFFSET msgAccBlocked
    call WriteError
    ret
@badCreds:
    mov esi, OFFSET errInvalidCreds
    mov edi, OFFSET msgInvalidCustCreds
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleLoginCustomer ENDP

HandleGetAdminStats PROC
    ; Iterates over actual accounts to compute active, blocked, totalCustomerBalance
    ; Output: OK|totalCustomers|active|blocked|atmCash|totalDeposits|totalWithdrawals|totalCustBalance|txCount|nextAccNum
    LOCAL activeCnt:DWORD
    LOCAL blockedCnt:DWORD
    LOCAL totalCustBal:DWORD

    mov activeCnt, 0
    mov blockedCnt, 0
    mov totalCustBal, 0

    mov ecx, config.accountCount
    cmp ecx, 0
    je @emit
    mov esi, OFFSET accounts
@loop:
    cmp (AccountRecord PTR [esi]).status, ACC_ACTIVE
    jne @isBlocked
    inc activeCnt
    jmp @addBal
@isBlocked:
    inc blockedCnt
@addBal:
    mov eax, (AccountRecord PTR [esi]).balance
    add totalCustBal, eax
    add esi, SIZEOF AccountRecord
    dec ecx
    jnz @loop

@emit:
    call EnsureNextAccNumUnique
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, config.accountCount
    call AppendUint32
    call AppendPipe
    mov eax, activeCnt
    call AppendUint32
    call AppendPipe
    mov eax, blockedCnt
    call AppendUint32
    call AppendPipe
    mov eax, config.atmCash
    call AppendUint32
    call AppendPipe
    mov eax, config.totalDeposits
    call AppendUint32
    call AppendPipe
    mov eax, config.totalWithdrawals
    call AppendUint32
    call AppendPipe
    mov eax, totalCustBal
    call AppendUint32
    call AppendPipe
    mov eax, config.txCount
    call AppendUint32
    call AppendPipe
    mov eax, config.nextAccNum
    call AppendUint32
    call AppendNewline
    ret
HandleGetAdminStats ENDP

HandleGetNextAcc PROC
    call EnsureNextAccNumUnique
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, config.nextAccNum
    call AppendUint32
    call AppendNewline
    ret
HandleGetNextAcc ENDP

HandleCreateAccount PROC
    ; CREATE_ACCOUNT|accNum|fullName|pin|confirmPin|initialDepositCents|contact
    cmp fieldCount, 6
    jb @badReq

    ; Check account capacity
    cmp config.accountCount, MAX_ACCOUNTS
    jae @maxReached

    ; Validate fullName non-empty
    mov esi, fieldPtrs[8]
    call StrLen
    cmp eax, 0
    je @nameEmpty

    ; Parse accNum (0 => auto-generate)
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @badAccNum
    cmp eax, 0
    jne @checkCustomAcc
    call EnsureNextAccNumUnique
    mov eax, config.nextAccNum
    jmp @accNumReady

@checkCustomAcc:
    cmp eax, 10000000
    jb @badAccNum
    push eax
    call FindAccountByNum
    test esi, esi
    pop eax
    jnz @dupAcc

@accNumReady:
    mov tempAccNum, eax

    ; Validate PIN (4-6 digits) & confirmPin match
    mov esi, fieldPtrs[12]
    call ValidatePinFormat
    cmp eax, 1
    jne @badPinFmt

    mov esi, fieldPtrs[12]
    mov edi, fieldPtrs[16]
    call StrEqual
    cmp eax, 1
    jne @pinMismatch

    ; Validate initialDepositCents
    mov esi, fieldPtrs[20]
    call ParseUint32Safe
    cmp ebx, 1
    jne @badDeposit
    cmp eax, MAX_SAFE_CENTS
    ja @overflow
    mov tempAmount, eax

    ; Check atmCash + initialDeposit overflow
    mov edx, config.atmCash
    add edx, eax
    jc @overflow

    ; Allocate new AccountRecord at accounts[accountCount]
    mov eax, config.accountCount
    mov ecx, SIZEOF AccountRecord
    mul ecx
    mov edi, OFFSET accounts
    add edi, eax
    push edi
    mov ecx, SIZEOF AccountRecord
    call ZeroMem
    pop edi

    mov eax, tempAccNum
    mov (AccountRecord PTR [edi]).accNum, eax
    mov eax, tempAmount
    mov (AccountRecord PTR [edi]).balance, eax
    mov (AccountRecord PTR [edi]).status, ACC_ACTIVE

    ; Copy PIN
    push edi
    mov esi, fieldPtrs[12]
    lea edi, (AccountRecord PTR [edi]).pin
    mov ecx, 12
    call CopyStrBounded
    pop edi

    ; Copy fullName
    push edi
    mov esi, fieldPtrs[8]
    lea edi, (AccountRecord PTR [edi]).fullName
    mov ecx, 60
    call CopyStrBounded
    pop edi

    ; Copy optional contact (field 6 if present)
    cmp fieldCount, 7
    jb @skipContact
    push edi
    mov esi, fieldPtrs[24]
    lea edi, (AccountRecord PTR [edi]).contact
    mov ecx, 24
    call CopyStrBounded
    pop edi
@skipContact:

    ; Timestamp
    push edi
    lea edi, (AccountRecord PTR [edi]).createdAt
    call FormatNowTimestamp
    pop edi

    inc config.accountCount

    ; Update nextAccNum if tempAccNum >= nextAccNum
    mov eax, tempAccNum
    cmp eax, config.nextAccNum
    jb @skipNextInc
    inc eax
    mov config.nextAccNum, eax
@skipNextInc:
    call EnsureNextAccNumUnique

    ; Update totals & log initial deposit if > 0
    mov ecx, tempAmount
    cmp ecx, 0
    je @saveAndReply
    add config.totalDeposits, ecx
    mov eax, tempAccNum
    mov ebx, TX_INITIAL_DEPOSIT
    mov edx, ecx
    mov esi, OFFSET noteInitDeposit
    call AppendTxInternal

@saveAndReply:
    call SaveAllState

    ; Reply: OK|accNum|fullName|balance|createdAt
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).fullName
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).balance
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).createdAt
    call AppendStr
    call AppendNewline
    ret

@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
@maxReached:
    mov esi, OFFSET errLimitReached
    mov edi, OFFSET msgMaxAccounts
    call WriteError
    ret
@nameEmpty:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgNameRequired
    call WriteError
    ret
@badAccNum:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgAccNumInvalid
    call WriteError
    ret
@dupAcc:
    mov esi, OFFSET errDupAcc
    mov edi, OFFSET msgDupAcc
    call WriteError
    ret
@badPinFmt:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinRules
    call WriteError
    ret
@pinMismatch:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinMismatch
    call WriteError
    ret
@badDeposit:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgDepositInvalid
    call WriteError
    ret
@overflow:
    mov esi, OFFSET errOverflow
    mov edi, OFFSET msgOverflow
    call WriteError
    ret
HandleCreateAccount ENDP

HandleListAccounts PROC
    ; Output:
    ; OK|<count>\n
    ; ACC|accNum|fullName|contact|balance|status|createdAt\n ...
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, config.accountCount
    call AppendUint32
    call AppendNewline

    mov ecx, config.accountCount
    cmp ecx, 0
    je @done
    mov edi, OFFSET accounts
@loop:
    mov esi, OFFSET tokACC
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).fullName
    call AppendStr
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).contact
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).balance
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).status
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).createdAt
    call AppendStr
    call AppendNewline

    add edi, SIZEOF AccountRecord
    dec ecx
    jnz @loop
@done:
    ret
HandleListAccounts ENDP

HandleGetAccount PROC
    ; GET_ACCOUNT|accNum
    cmp fieldCount, 2
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @notFound
    call FindAccountByNum
    test esi, esi
    jz @notFound

    mov edi, esi
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).fullName
    call AppendStr
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).contact
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).balance
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).status
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).createdAt
    call AppendStr
    call AppendNewline
    ret
@notFound:
    mov esi, OFFSET errAccNotFound
    mov edi, OFFSET msgAccNotFound
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleGetAccount ENDP

HandleUpdateAccount PROC
    ; UPDATE_ACCOUNT|accNum|fullName|contact
    cmp fieldCount, 3
    jb @badReq

    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @notFound
    call FindAccountByNum
    test esi, esi
    jz @notFound
    mov edi, esi

    ; Validate name
    mov esi, fieldPtrs[8]
    call StrLen
    cmp eax, 0
    je @nameEmpty

    push edi
    lea edi, (AccountRecord PTR [edi]).fullName
    mov ecx, 60
    call CopyStrBounded
    pop edi

    cmp fieldCount, 4
    jb @clearContact
    push edi
    mov esi, fieldPtrs[12]
    lea edi, (AccountRecord PTR [edi]).contact
    mov ecx, 24
    call CopyStrBounded
    pop edi
    jmp @logUpdate
@clearContact:
    mov BYTE PTR (AccountRecord PTR [edi]).contact[0], 0

@logUpdate:
    mov eax, (AccountRecord PTR [edi]).accNum
    mov ebx, TX_ACCOUNT_UPDATE
    mov ecx, 0
    mov edx, (AccountRecord PTR [edi]).balance
    mov esi, OFFSET noteAccUpdate
    call AppendTxInternal

    call SaveAllState

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).fullName
    call AppendStr
    call AppendPipe
    lea esi, (AccountRecord PTR [edi]).contact
    call AppendStr
    call AppendNewline
    ret

@notFound:
    mov esi, OFFSET errAccNotFound
    mov edi, OFFSET msgAccNotFound
    call WriteError
    ret
@nameEmpty:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgNameRequired
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleUpdateAccount ENDP

HandleSetAccountStatus PROC
    ; SET_ACCOUNT_STATUS|accNum|status (0 or 1)
    cmp fieldCount, 3
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @notFound
    call FindAccountByNum
    test esi, esi
    jz @notFound
    mov edi, esi

    mov esi, fieldPtrs[8]
    call ParseUint32Safe
    cmp ebx, 1
    jne @badStatus
    cmp eax, 1
    ja @badStatus
    mov (AccountRecord PTR [edi]).status, eax

    cmp eax, ACC_ACTIVE
    je @unblockLog
    mov ebx, TX_ACCOUNT_BLOCK
    mov esi, OFFSET noteAccBlock
    jmp @doLog
@unblockLog:
    mov ebx, TX_ACCOUNT_UNBLOCK
    mov esi, OFFSET noteAccUnblock
@doLog:
    mov eax, (AccountRecord PTR [edi]).accNum
    mov ecx, 0
    mov edx, (AccountRecord PTR [edi]).balance
    call AppendTxInternal

    call SaveAllState

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).status
    call AppendUint32
    call AppendNewline
    ret

@notFound:
    mov esi, OFFSET errAccNotFound
    mov edi, OFFSET msgAccNotFound
    call WriteError
    ret
@badStatus:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgStatusInvalid
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleSetAccountStatus ENDP

HandleWithdraw PROC
    ; WITHDRAW|accNum|amountCents
    cmp fieldCount, 3
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @notFound
    call FindAccountByNum
    test esi, esi
    jz @notFound
    mov edi, esi

    cmp (AccountRecord PTR [edi]).status, ACC_ACTIVE
    jne @blocked

    mov esi, fieldPtrs[8]
    call ParseUint32Safe
    cmp ebx, 1
    jne @badAmt
    cmp eax, 0
    je @badAmt
    mov tempAmount, eax

    ; Check account balance
    cmp eax, (AccountRecord PTR [edi]).balance
    ja @insuffFunds

    ; Check ATM vault cash
    cmp eax, config.atmCash
    ja @insuffAtm

    ; Perform debit
    sub (AccountRecord PTR [edi]).balance, eax
    sub config.atmCash, eax
    add config.totalWithdrawals, eax

    mov eax, (AccountRecord PTR [edi]).accNum
    mov ebx, TX_WITHDRAWAL
    mov ecx, tempAmount
    mov edx, (AccountRecord PTR [edi]).balance
    mov esi, OFFSET noteWithdraw
    call AppendTxInternal

    call SaveAllState

    ; Reply: OK|txId|accNum|amount|balanceAfter|atmCash|timestamp
    ; Latest tx is at transactions[txCount - 1]
    mov eax, config.txCount
    dec eax
    mov edx, SIZEOF TxRecord
    mul edx
    mov esi, OFFSET transactions
    add esi, eax
    mov ebx, esi                ; EBX -> latest TxRecord

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (TxRecord PTR [ebx]).txId
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    mov eax, tempAmount
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).balance
    call AppendUint32
    call AppendPipe
    mov eax, config.atmCash
    call AppendUint32
    call AppendPipe
    lea esi, (TxRecord PTR [ebx]).timestamp
    call AppendStr
    call AppendNewline
    ret

@notFound:
    mov esi, OFFSET errAccNotFound
    mov edi, OFFSET msgAccNotFound
    call WriteError
    ret
@blocked:
    mov esi, OFFSET errAccBlocked
    mov edi, OFFSET msgAccBlocked
    call WriteError
    ret
@badAmt:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgAmountInvalid
    call WriteError
    ret
@insuffFunds:
    mov esi, OFFSET errInsuffFunds
    mov edi, OFFSET msgInsuffFunds
    call WriteError
    ret
@insuffAtm:
    mov esi, OFFSET errInsuffAtm
    mov edi, OFFSET msgInsuffAtm
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleWithdraw ENDP

HandleDeposit PROC
    ; DEPOSIT|accNum|amountCents
    cmp fieldCount, 3
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @notFound
    call FindAccountByNum
    test esi, esi
    jz @notFound
    mov edi, esi

    cmp (AccountRecord PTR [edi]).status, ACC_ACTIVE
    jne @blocked

    mov esi, fieldPtrs[8]
    call ParseUint32Safe
    cmp ebx, 1
    jne @badAmt
    cmp eax, 0
    je @badAmt
    cmp eax, MAX_SAFE_CENTS
    ja @overflow
    mov tempAmount, eax

    ; Overflow checks on balance & atmCash & totalDeposits
    mov edx, (AccountRecord PTR [edi]).balance
    add edx, eax
    jc @overflow
    cmp edx, MAX_SAFE_CENTS
    ja @overflow

    mov edx, config.atmCash
    add edx, eax
    jc @overflow

    ; Credit
    add (AccountRecord PTR [edi]).balance, eax
    add config.atmCash, eax
    add config.totalDeposits, eax

    mov eax, (AccountRecord PTR [edi]).accNum
    mov ebx, TX_DEPOSIT
    mov ecx, tempAmount
    mov edx, (AccountRecord PTR [edi]).balance
    mov esi, OFFSET noteDeposit
    call AppendTxInternal

    call SaveAllState

    mov eax, config.txCount
    dec eax
    mov edx, SIZEOF TxRecord
    mul edx
    mov ebx, OFFSET transactions
    add ebx, eax

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (TxRecord PTR [ebx]).txId
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    mov eax, tempAmount
    call AppendUint32
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).balance
    call AppendUint32
    call AppendPipe
    mov eax, config.atmCash
    call AppendUint32
    call AppendPipe
    lea esi, (TxRecord PTR [ebx]).timestamp
    call AppendStr
    call AppendNewline
    ret

@notFound:
    mov esi, OFFSET errAccNotFound
    mov edi, OFFSET msgAccNotFound
    call WriteError
    ret
@blocked:
    mov esi, OFFSET errAccBlocked
    mov edi, OFFSET msgAccBlocked
    call WriteError
    ret
@badAmt:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgAmountInvalid
    call WriteError
    ret
@overflow:
    mov esi, OFFSET errOverflow
    mov edi, OFFSET msgOverflow
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleDeposit ENDP

HandleChangePin PROC
    ; CHANGE_PIN|accNum|oldPin|newPin|confirmPin
    cmp fieldCount, 5
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @notFound
    call FindAccountByNum
    test esi, esi
    jz @notFound
    mov edi, esi

    cmp (AccountRecord PTR [edi]).status, ACC_ACTIVE
    jne @blocked

    ; Check oldPin
    push edi
    mov esi, fieldPtrs[8]
    lea edi, (AccountRecord PTR [edi]).pin
    call StrEqual
    pop edi
    cmp eax, 1
    jne @wrongOld

    ; Validate newPin format
    mov esi, fieldPtrs[12]
    call ValidatePinFormat
    cmp eax, 1
    jne @badPinFmt

    ; Check confirmPin
    push edi
    mov esi, fieldPtrs[12]
    mov edi, fieldPtrs[16]
    call StrEqual
    pop edi
    cmp eax, 1
    jne @mismatch

    ; Ensure newPin != oldPin
    push edi
    mov esi, fieldPtrs[8]
    mov edi, fieldPtrs[12]
    call StrEqual
    pop edi
    cmp eax, 1
    je @samePin

    ; Update PIN
    push edi
    mov esi, fieldPtrs[12]
    lea edi, (AccountRecord PTR [edi]).pin
    mov ecx, 12
    call CopyStrBounded
    pop edi

    mov eax, (AccountRecord PTR [edi]).accNum
    mov ebx, TX_PIN_CHANGE
    mov ecx, 0
    mov edx, (AccountRecord PTR [edi]).balance
    mov esi, OFFSET notePinChange
    call AppendTxInternal

    call SaveAllState

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    mov esi, OFFSET msgPinUpdated
    call AppendStr
    call AppendNewline
    ret

@notFound:
    mov esi, OFFSET errAccNotFound
    mov edi, OFFSET msgAccNotFound
    call WriteError
    ret
@blocked:
    mov esi, OFFSET errAccBlocked
    mov edi, OFFSET msgAccBlocked
    call WriteError
    ret
@wrongOld:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgOldPinWrong
    call WriteError
    ret
@badPinFmt:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinRules
    call WriteError
    ret
@mismatch:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinMismatch
    call WriteError
    ret
@samePin:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinSame
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleChangePin ENDP

HandleResetPinAdmin PROC
    ; RESET_PIN_ADMIN|accNum|newPin
    cmp fieldCount, 3
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @notFound
    call FindAccountByNum
    test esi, esi
    jz @notFound
    mov edi, esi

    mov esi, fieldPtrs[8]
    call ValidatePinFormat
    cmp eax, 1
    jne @badPinFmt

    push edi
    mov esi, fieldPtrs[8]
    lea edi, (AccountRecord PTR [edi]).pin
    mov ecx, 12
    call CopyStrBounded
    pop edi

    mov eax, (AccountRecord PTR [edi]).accNum
    mov ebx, TX_PIN_CHANGE
    mov ecx, 0
    mov edx, (AccountRecord PTR [edi]).balance
    mov esi, OFFSET notePinReset
    call AppendTxInternal

    call SaveAllState

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (AccountRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    mov esi, OFFSET msgPinReset
    call AppendStr
    call AppendNewline
    ret

@notFound:
    mov esi, OFFSET errAccNotFound
    mov edi, OFFSET msgAccNotFound
    call WriteError
    ret
@badPinFmt:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinRules
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleResetPinAdmin ENDP

HandleRefillAtm PROC
    ; REFILL_ATM|amountCents
    cmp fieldCount, 2
    jb @badReq
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @badAmt
    cmp eax, 0
    je @badAmt
    cmp eax, MAX_SAFE_CENTS
    ja @overflow
    mov tempAmount, eax

    mov edx, config.atmCash
    add edx, eax
    jc @overflow
    cmp edx, MAX_SAFE_CENTS
    ja @overflow

    add config.atmCash, eax

    mov eax, 0
    mov ebx, TX_ATM_REFILL
    mov ecx, tempAmount
    mov edx, config.atmCash
    mov esi, OFFSET noteAtmRefill
    call AppendTxInternal

    call SaveAllState

    mov eax, config.txCount
    dec eax
    mov edx, SIZEOF TxRecord
    mul edx
    mov ebx, OFFSET transactions
    add ebx, eax

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, (TxRecord PTR [ebx]).txId
    call AppendUint32
    call AppendPipe
    mov eax, config.atmCash
    call AppendUint32
    call AppendPipe
    lea esi, (TxRecord PTR [ebx]).timestamp
    call AppendStr
    call AppendNewline
    ret

@badAmt:
    mov esi, OFFSET errInvalidData
    mov edi, OFFSET msgAmountInvalid
    call WriteError
    ret
@overflow:
    mov esi, OFFSET errOverflow
    mov edi, OFFSET msgOverflow
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleRefillAtm ENDP

HandleChangeAdminPin PROC
    ; CHANGE_ADMIN_PIN|oldPin|newPin|confirmPin
    cmp fieldCount, 4
    jb @badReq

    mov esi, fieldPtrs[4]
    mov edi, OFFSET config.adminPin
    call StrEqual
    cmp eax, 1
    jne @wrongOld

    mov esi, fieldPtrs[8]
    call ValidatePinFormat
    cmp eax, 1
    jne @badPinFmt

    mov esi, fieldPtrs[8]
    mov edi, fieldPtrs[12]
    call StrEqual
    cmp eax, 1
    jne @mismatch

    mov esi, fieldPtrs[8]
    mov edi, OFFSET config.adminPin
    mov ecx, 16
    call CopyStrBounded

    call SaveAllState

    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov esi, OFFSET tokADMIN
    call AppendStr
    call AppendPipe
    mov esi, OFFSET msgPinUpdated
    call AppendStr
    call AppendNewline
    ret

@wrongOld:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgOldPinWrong
    call WriteError
    ret
@badPinFmt:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinRules
    call WriteError
    ret
@mismatch:
    mov esi, OFFSET errInvalidPin
    mov edi, OFFSET msgPinMismatch
    call WriteError
    ret
@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    ret
HandleChangeAdminPin ENDP

HandleListTransactions PROC
    ; LIST_TRANSACTIONS|accNumFilter|limit
    ; accNumFilter=0 => all transactions; limit=0 => up to 500
    LOCAL matchCount:DWORD
    LOCAL idx:DWORD

    mov tempAccNum, 0
    mov tempLimit, 500

    cmp fieldCount, 2
    jb @countMatches
    mov esi, fieldPtrs[4]
    call ParseUint32Safe
    cmp ebx, 1
    jne @countMatches
    mov tempAccNum, eax

    cmp fieldCount, 3
    jb @countMatches
    mov esi, fieldPtrs[8]
    call ParseUint32Safe
    cmp ebx, 1
    jne @countMatches
    cmp eax, 0
    je @countMatches
    cmp eax, 500
    jbe @setLim
    mov eax, 500
@setLim:
    mov tempLimit, eax

@countMatches:
    mov matchCount, 0
    mov ecx, config.txCount
    cmp ecx, 0
    je @emitHeader
    mov idx, ecx
@countLoop:
    dec idx
    mov eax, idx
    mov edx, SIZEOF TxRecord
    mul edx
    mov edi, OFFSET transactions
    add edi, eax
    mov eax, tempAccNum
    cmp eax, 0
    je @countInc
    cmp (TxRecord PTR [edi]).accNum, eax
    jne @countNext
@countInc:
    inc matchCount
    mov eax, matchCount
    cmp eax, tempLimit
    jae @emitHeader
@countNext:
    cmp idx, 0
    jg @countLoop

@emitHeader:
    call ResetOutput
    mov esi, OFFSET tokOK
    call AppendStr
    call AppendPipe
    mov eax, matchCount
    call AppendUint32
    call AppendNewline

    cmp matchCount, 0
    je @done

    mov ecx, config.txCount
    mov idx, ecx
    xor ebx, ebx                ; emitted counter
@emitLoop:
    dec idx
    mov eax, idx
    mov edx, SIZEOF TxRecord
    mul edx
    mov edi, OFFSET transactions
    add edi, eax

    mov eax, tempAccNum
    cmp eax, 0
    je @emitRow
    cmp (TxRecord PTR [edi]).accNum, eax
    jne @emitNext

@emitRow:
    mov esi, OFFSET tokTX
    call AppendStr
    call AppendPipe
    mov eax, (TxRecord PTR [edi]).txId
    call AppendUint32
    call AppendPipe
    mov eax, (TxRecord PTR [edi]).accNum
    call AppendUint32
    call AppendPipe
    mov eax, (TxRecord PTR [edi]).txType
    call AppendUint32
    call AppendPipe
    mov eax, (TxRecord PTR [edi]).amount
    call AppendUint32
    call AppendPipe
    mov eax, (TxRecord PTR [edi]).balanceAfter
    call AppendUint32
    call AppendPipe
    lea esi, (TxRecord PTR [edi]).timestamp
    call AppendStr
    call AppendPipe
    lea esi, (TxRecord PTR [edi]).note
    call AppendStr
    call AppendNewline

    inc ebx
    cmp ebx, tempLimit
    jae @done
@emitNext:
    cmp idx, 0
    jg @emitLoop
@done:
    ret
HandleListTransactions ENDP

; ============================================================================
; MAIN DISPATCHER
; ============================================================================
main PROC
    INVOKE GetStdHandle, STD_INPUT_HANDLE
    mov hStdIn, eax
    INVOKE GetStdHandle, STD_OUTPUT_HANDLE
    mov hStdOut, eax

    call EnsureInitialized

    call ReadStdinLine
    call SplitRequest
    cmp fieldCount, 0
    je @badReq

    mov esi, fieldPtrs[0]

    mov edi, OFFSET cmdInit
    call StrEqual
    cmp eax, 1
    je @doInit

    mov edi, OFFSET cmdLoginAdmin
    call StrEqual
    cmp eax, 1
    je @doLoginAdmin

    mov edi, OFFSET cmdLoginCustomer
    call StrEqual
    cmp eax, 1
    je @doLoginCustomer

    mov edi, OFFSET cmdGetAdminStats
    call StrEqual
    cmp eax, 1
    je @doGetAdminStats

    mov edi, OFFSET cmdGetNextAcc
    call StrEqual
    cmp eax, 1
    je @doGetNextAcc

    mov edi, OFFSET cmdCreateAccount
    call StrEqual
    cmp eax, 1
    je @doCreateAccount

    mov edi, OFFSET cmdListAccounts
    call StrEqual
    cmp eax, 1
    je @doListAccounts

    mov edi, OFFSET cmdGetAccount
    call StrEqual
    cmp eax, 1
    je @doGetAccount

    mov edi, OFFSET cmdUpdateAccount
    call StrEqual
    cmp eax, 1
    je @doUpdateAccount

    mov edi, OFFSET cmdSetAccStatus
    call StrEqual
    cmp eax, 1
    je @doSetAccStatus

    mov edi, OFFSET cmdWithdraw
    call StrEqual
    cmp eax, 1
    je @doWithdraw

    mov edi, OFFSET cmdDeposit
    call StrEqual
    cmp eax, 1
    je @doDeposit

    mov edi, OFFSET cmdChangePin
    call StrEqual
    cmp eax, 1
    je @doChangePin

    mov edi, OFFSET cmdResetPinAdmin
    call StrEqual
    cmp eax, 1
    je @doResetPinAdmin

    mov edi, OFFSET cmdRefillAtm
    call StrEqual
    cmp eax, 1
    je @doRefillAtm

    mov edi, OFFSET cmdChangeAdminPin
    call StrEqual
    cmp eax, 1
    je @doChangeAdminPin

    mov edi, OFFSET cmdListTx
    call StrEqual
    cmp eax, 1
    je @doListTx

    mov esi, OFFSET errUnknownCmd
    mov edi, OFFSET msgUnknownCmd
    call WriteError
    jmp @finish

@badReq:
    mov esi, OFFSET errBadReq
    mov edi, OFFSET msgBadReq
    call WriteError
    jmp @finish

@doInit:
    call HandleInit
    jmp @finish
@doLoginAdmin:
    call HandleLoginAdmin
    jmp @finish
@doLoginCustomer:
    call HandleLoginCustomer
    jmp @finish
@doGetAdminStats:
    call HandleGetAdminStats
    jmp @finish
@doGetNextAcc:
    call HandleGetNextAcc
    jmp @finish
@doCreateAccount:
    call HandleCreateAccount
    jmp @finish
@doListAccounts:
    call HandleListAccounts
    jmp @finish
@doGetAccount:
    call HandleGetAccount
    jmp @finish
@doUpdateAccount:
    call HandleUpdateAccount
    jmp @finish
@doSetAccStatus:
    call HandleSetAccountStatus
    jmp @finish
@doWithdraw:
    call HandleWithdraw
    jmp @finish
@doDeposit:
    call HandleDeposit
    jmp @finish
@doChangePin:
    call HandleChangePin
    jmp @finish
@doResetPinAdmin:
    call HandleResetPinAdmin
    jmp @finish
@doRefillAtm:
    call HandleRefillAtm
    jmp @finish
@doChangeAdminPin:
    call HandleChangeAdminPin
    jmp @finish
@doListTx:
    call HandleListTransactions

@finish:
    call FlushOutput
    INVOKE ExitProcess, 0
main ENDP

END main
