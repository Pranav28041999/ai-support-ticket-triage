# Step 2: download the model, set up Python, prepare the data and run the evaluation.
# Everything is logged to run_log.txt in this folder.

$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
Start-Transcript -Path (Join-Path $PSScriptRoot "run_log.txt") -Append | Out-Null

function Step($text) { Write-Host "`n=== $text ===" -ForegroundColor Cyan }
function Fail($text) {
    Write-Host "`nPROBLEM: $text" -ForegroundColor Red
    Write-Host "Tell Claude about this; the details are in run_log.txt."
    Stop-Transcript | Out-Null
    Read-Host "Press Enter to close"
    exit 1
}

# Make freshly installed tools findable even if PATH has not refreshed yet.
$extra = @(
    "$env:LOCALAPPDATA\Programs\Ollama",
    "$env:LOCALAPPDATA\Programs\Python\Python312",
    "$env:LOCALAPPDATA\Programs\Python\Python312\Scripts",
    "$env:ProgramFiles\Python312",
    "$env:ProgramFiles\nodejs"
)
$env:Path = ($extra -join ";") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

# --- Find Python 3.12 ---
Step "1/7 Checking Python"
$py = $null
foreach ($candidate in @("$env:LOCALAPPDATA\Programs\Python\Python312\python.exe", "$env:ProgramFiles\Python312\python.exe")) {
    if (Test-Path $candidate) { $py = $candidate; break }
}
if (-not $py) {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) { $py = (& py -3.12 -c "import sys; print(sys.executable)" 2>$null) }
}
if (-not $py) { Fail "Python 3.12 was not found. Run 1_install_tools.bat first." }
& $py --version

# --- Make sure Ollama is running ---
Step "2/7 Starting Ollama"
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { Fail "Ollama was not found. Run 1_install_tools.bat first." }
function OllamaUp { try { Invoke-WebRequest "http://localhost:11434" -UseBasicParsing -TimeoutSec 3 | Out-Null; return $true } catch { return $false } }
if (-not (OllamaUp)) {
    Start-Process ollama -ArgumentList "serve" -WindowStyle Minimized
    for ($i = 0; $i -lt 15 -and -not (OllamaUp); $i++) { Start-Sleep -Seconds 2 }
}
if (-not (OllamaUp)) { Fail "Ollama did not start. Open the Ollama app from the Start menu, then run this file again." }
Write-Host "Ollama is running."

# --- Download the model ---
Step "3/7 Downloading the AI model llama3.2:3b (about 2 GB, first time only)"
ollama pull llama3.2:3b
if ($LASTEXITCODE -ne 0) { Fail "Could not download the model. Check your internet connection." }

# --- Python environment ---
Step "4/7 Setting up the Python environment"
if (-not (Test-Path ".venv\Scripts\python.exe")) { & $py -m venv .venv }
$vpy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $vpy)) { Fail "Could not create the Python environment." }
& $vpy -m pip install --upgrade pip --quiet
& $vpy -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { Fail "Installing Python packages failed." }

# --- Data ---
Step "5/7 Downloading the support-ticket dataset"
if (-not (Test-Path "data\sample_tickets.csv")) { & $vpy prepare_data.py }
if (-not (Test-Path "data\sample_tickets.csv")) { Fail "Preparing the dataset failed." }

# --- Quick test ---
Step "6/7 Quick test with one ticket"
& $vpy triage.py "I was charged twice for my order and want my money back!"
if ($LASTEXITCODE -ne 0) { Fail "The test ticket failed." }

# --- Evaluation ---
Step "7/7 Evaluation (keyword baseline, then the LLM on all 220 tickets: 15-45 minutes)"
& $vpy evaluate.py --backend keyword
& $vpy evaluate.py --resume
if ($LASTEXITCODE -ne 0) { Fail "The evaluation stopped. Run 2_run_project.bat again; it will continue where it stopped." }

Write-Host "`n============================================================" -ForegroundColor Green
Write-Host " ALL DONE. Results are in the results folder." -ForegroundColor Green
Write-Host " Tell Claude it has finished. Next: double-click 3_start_n8n.bat" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Green
Stop-Transcript | Out-Null
Read-Host "Press Enter to close"
