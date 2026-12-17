$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BinDir = Join-Path $ScriptDir "bin"
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

$SrcPath = Join-Path $ScriptDir "atm_backend.asm"
$ObjPath = Join-Path $BinDir "atm_backend.obj"
$ErrPath = Join-Path $BinDir "atm_backend.err"
$ExePath = Join-Path $BinDir "atm_backend.exe"

# Locate MASM Runner's bundled JWASM / JWLINK / Irvine32
$MasmExt = Get-ChildItem -Path "$env:USERPROFILE\.vscode\extensions" -Filter "istareatscreens.masm-runner-*" -Directory -ErrorAction SilentlyContinue | Select-Object -First 1

if ($MasmExt) {
    $NativeDir = Join-Path $MasmExt.FullName "native"
    $IrvineDir = Join-Path $NativeDir "irvine"
    $JwasmExe  = Join-Path $NativeDir "JWASM\JWASM.EXE"
    $JwlinkExe = Join-Path $NativeDir "JWLINK\JWlink.exe"
} else {
    throw "Could not find masm-runner native toolchain. Please ensure JWASM/JWLINK or MASM + Irvine32 is installed."
}

Write-Host "Assembling $SrcPath..." -ForegroundColor Cyan
& $JwasmExe /Zd /coff /I"$ScriptDir" /I"$IrvineDir" /Fo"$ObjPath" /Fw"$ErrPath" "$SrcPath"
if ($LASTEXITCODE -ne 0) {
    throw "Assembly failed with exit code $LASTEXITCODE"
}

Write-Host "Linking $ExePath..." -ForegroundColor Cyan
& $JwlinkExe format windows pe LIBPATH "$IrvineDir" `
    LIBRARY "$IrvineDir\Irvine32.lib" `
    LIBRARY "$IrvineDir\Kernel32.lib" `
    LIBRARY "$IrvineDir\User32.lib" `
    file "$ObjPath" name "$ExePath"
if ($LASTEXITCODE -ne 0) {
    throw "Linking failed with exit code $LASTEXITCODE"
}

Write-Host "Build succeeded: $ExePath" -ForegroundColor Green
