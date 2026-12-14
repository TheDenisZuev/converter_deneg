@echo off
setlocal

REM ===============================
REM Configure these paths/keys
REM ===============================
set "PROJECT_DIR=C:\converter_deneg"
set "PYTHON_EXE=%PROJECT_DIR%\venv\Scripts\python.exe"

set "TELEGRAM_BOT_TOKEN=PUT_YOUR_TELEGRAM_BOT_TOKEN_HERE"
set "EXCHANGE_RATE_API_KEY=PUT_YOUR_EXCHANGE_RATE_API_KEY_HERE"
set "LOG_LEVEL=INFO"

cd /d "%PROJECT_DIR%"

if not exist "%PYTHON_EXE%" (
  echo Python not found: "%PYTHON_EXE%"
  exit /b 1
)

"%PYTHON_EXE%" bot.py
set "EXIT_CODE=%ERRORLEVEL%"

echo bot.py exited with code %EXIT_CODE%
exit /b %EXIT_CODE%
