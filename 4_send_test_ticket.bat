@echo off
title Step 4 - Send a test ticket to n8n
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run 2_run_project.bat first.
  pause
  exit /b 1
)
echo Sending 3 test tickets to the n8n workflow...
echo.
".venv\Scripts\python.exe" send_test_ticket.py "My account got locked and I can't log in. I need help urgently!" > n8n_test_output.txt 2>&1
".venv\Scripts\python.exe" send_test_ticket.py "Hi, I ordered a jacket 10 days ago and it still hasn't arrived. Where is it?" >> n8n_test_output.txt 2>&1
".venv\Scripts\python.exe" send_test_ticket.py "How do I unsubscribe from your newsletter?" >> n8n_test_output.txt 2>&1
type n8n_test_output.txt
echo.
echo Saved to n8n_test_output.txt. Tell Claude it has finished.
pause
