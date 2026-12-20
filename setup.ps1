# Run once: powershell -ExecutionPolicy Bypass -File setup.ps1
# Needs Python 3.10-3.12, Node.js and Ollama. Downloads about 3 GB of AI models
# the first time; after that ClassGuard works without internet.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if ($PSScriptRoot.Length -gt 100) {
    throw "This folder's path is too long for Windows to load the speech library. Put the project somewhere short, such as C:\ClassGuard, and run setup again."
}
function Invoke-Step($Name, [scriptblock]$Command) {
    Write-Host "== $Name"
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "$Name failed" }
}
if (-not (Test-Path .venv)) { Invoke-Step "Create Python environment" { python -m venv .venv } }
$py = ".\.venv\Scripts\python.exe"
Invoke-Step "Install Python packages" { & $py -m pip install -q --disable-pip-version-check -r requirements.txt -r requirements-dev.txt }
Invoke-Step "Install dashboard packages" { npm --prefix dashboard ci --no-audit --no-fund }
Invoke-Step "Build dashboard" { npm --prefix dashboard run build }
Invoke-Step "Get speech model" { & $py -c "from classguard.transcriber import Transcriber; Transcriber('small', download=True)" }
Invoke-Step "Get notes model" { ollama pull qwen3:4b }
Invoke-Step "Run tests" { & $py -m pytest -q }
Write-Host "Ready. Start with: .\.venv\Scripts\python.exe -m classguard"
