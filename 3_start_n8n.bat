@echo off
title Step 3 - n8n (keep this window open)
echo ============================================================
echo  STEP 3: Starting n8n with a private copy of Node.js 22
echo  The first start takes 10-20 minutes. Quiet periods are normal.
echo  Wait for: "Editor is now accessible via: http://localhost:5678"
echo  KEEP THIS WINDOW OPEN while you use n8n.
echo ============================================================
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_n8n_node22.ps1"
