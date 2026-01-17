# AutoCoder V2.0 Installation Script for Windows

$ErrorActionPreference = "Stop"

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  AutoCoder V2.0 Installation Script" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

$InstallDir = "$env:USERPROFILE\.autocoder"
$BinDir = "$env:USERPROFILE\.local\bin"

Write-Host "Installing AutoCoder to $InstallDir..." -ForegroundColor Green

if (Test-Path $InstallDir) {
    Write-Host "Removing existing installation..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force $InstallDir
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

$PythonCmd = $null
if (Get-Command python3 -ErrorAction SilentlyContinue) {
    $PythonCmd = "python3"
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $PythonCmd = "python"
} else {
    Write-Host "Error: Python 3 is not installed" -ForegroundColor Red
    exit 1
}

Write-Host "Using Python: $PythonCmd" -ForegroundColor Green

$PythonVersion = & $PythonCmd --version 2>&1
Write-Host "Python version: $PythonVersion" -ForegroundColor Green

Write-Host "Creating virtual environment..." -ForegroundColor Green
& $PythonCmd -m venv "$InstallDir\venv"

& "$InstallDir\venv\Scripts\Activate.ps1"

Write-Host "Upgrading pip..." -ForegroundColor Green
& pip install --upgrade pip setuptools wheel

Write-Host "Installing AutoCoder..." -ForegroundColor Green
if (Test-Path "pyproject.toml") {
    & pip install -e .
} else {
    & pip install autocoder
}

Write-Host "Installing Playwright browsers..." -ForegroundColor Green
& playwright install chromium

Write-Host "Creating launcher scripts..." -ForegroundColor Green

$AutocoderScript = @"
@echo off
call "$InstallDir\venv\Scripts\activate.bat"
python -m autocoder.cli.main %*
"@

$AutocoderScript | Out-File -FilePath "$BinDir\autocoder.bat" -Encoding ASCII

$ServerScript = @"
@echo off
call "$InstallDir\venv\Scripts\activate.bat"
python -m autocoder.server.main %*
"@

$ServerScript | Out-File -FilePath "$BinDir\autocoder-server.bat" -Encoding ASCII

$CurrentPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($CurrentPath -notlike "*$BinDir*") {
    Write-Host ""
    Write-Host "=========================================" -ForegroundColor Cyan
    Write-Host "  Add to your PATH" -ForegroundColor Cyan
    Write-Host "=========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Adding $BinDir to your PATH..." -ForegroundColor Yellow
    [Environment]::SetEnvironmentVariable("Path", "$CurrentPath;$BinDir", "User")
    Write-Host "PATH updated. Please restart your terminal." -ForegroundColor Green
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  Installation Complete!" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "AutoCoder has been installed successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Install Ollama: https://ollama.ai" -ForegroundColor White
Write-Host "  2. Pull a model: ollama pull qwen2.5-coder:7b" -ForegroundColor White
Write-Host "  3. Run setup: autocoder setup" -ForegroundColor White
Write-Host "  4. Start coding: autocoder generate 'your task'" -ForegroundColor White
Write-Host ""
Write-Host "For more information, visit: https://docs.autocoder.dev" -ForegroundColor Cyan
Write-Host ""
