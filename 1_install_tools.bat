@echo off
title Step 1 - Install tools
echo ============================================================
echo  STEP 1: Install Python 3.12, Node.js and Ollama
echo ============================================================
echo.
echo Windows may ask "Do you want to allow this app to make changes?"
echo Click YES each time. This can take 5-15 minutes.
echo.

winget --version >nul 2>nul
if errorlevel 1 (
  echo winget was not found. Please install "App Installer" from the Microsoft Store, then run this file again.
  pause
  exit /b 1
)

echo --- Installing Python 3.12 ---
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
echo.
echo --- Installing Node.js LTS (needed for n8n) ---
winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
echo.
echo --- Installing Ollama (runs the AI model locally) ---
winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
echo.
echo ============================================================
echo  STEP 1 FINISHED.
echo  Messages like "already installed" are fine.
echo  Next: close this window and double-click 2_run_project.bat
echo ============================================================
pause
