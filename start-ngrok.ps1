# Start the Flask backend, frontend preview server and ngrok all at once.
# The ngrok address comes from FRONTEND_URL in backend/.env.
#
# Usage (from the repo root):
#   powershell -ExecutionPolicy Bypass -File .\start-ngrok.ps1
#   powershell -ExecutionPolicy Bypass -File .\start-ngrok.ps1 -SkipBuild   # skip the frontend rebuild
#
# Each server opens in its own window. Close a window to stop that server.

param(
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
# The venv lives at the repo root per AGENTS.md; backend/.venv also works.
$python = @((Join-Path $root '.venv\Scripts\python.exe'), (Join-Path $backend '.venv\Scripts\python.exe')) |
    Where-Object { Test-Path $_ } | Select-Object -First 1
$envFile = Join-Path $backend '.env'

# --- Read backend/.env ---
if (-not (Test-Path $envFile)) { throw "backend/.env not found." }
$cfg = @{}
foreach ($line in Get-Content $envFile -Encoding UTF8) {
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$') { $cfg[$Matches[1]] = $Matches[2] }
}

$url = ($cfg['FRONTEND_URL']).TrimEnd('/')
if (-not $url -or $url -notmatch '^https://[^/]+$') {
    throw "Set FRONTEND_URL in backend/.env to your ngrok address (e.g. https://abc-xyz.ngrok-free.app). Current value: '$url'"
}
if (-not $cfg['GOOGLE_CLIENT_ID'] -or -not $cfg['GOOGLE_CLIENT_SECRET']) {
    throw "GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET are empty in backend/.env."
}
foreach ($key in 'COOKIE_SECURE', 'TRUST_PROXY') {
    if ($cfg[$key] -ne 'true') { throw "$key must be true in backend/.env for ngrok. Current value: '$($cfg[$key])'" }
}

if (-not $python) { throw "No venv found (.venv or backend/.venv). Create one first (see AGENTS.md)." }
& $python -c "import importlib.util, sys; sys.exit(importlib.util.find_spec('waitress') is None)"
if ($LASTEXITCODE -ne 0) { throw "waitress is not installed. Run: & '$python' -m pip install -r backend/requirements.txt" }
if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) { throw "ngrok is not installed or not on PATH." }
if (-not (Test-Path (Join-Path $frontend 'node_modules'))) { throw "Run 'npm install' in frontend first." }

# --- Build the frontend (the build calls the API on whatever address it is opened from) ---
if (-not $SkipBuild) {
    Write-Host "Building frontend..." -ForegroundColor Cyan
    Push-Location $frontend
    try {
        npm run build
        if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
    } finally {
        Pop-Location
    }
}

# --- Start the three servers in separate windows ---
function Start-ServerWindow($title, $dir, $command) {
    $script = "`$Host.UI.RawUI.WindowTitle = '$title'; $command"
    Start-Process powershell -WorkingDirectory $dir -ArgumentList '-NoExit', '-Command', $script
}

Start-ServerWindow 'CUJR backend :5000' $backend "& '$python' serve.py"
Start-ServerWindow 'CUJR frontend :4173' $frontend 'npm run preview'
Start-ServerWindow 'CUJR ngrok' $root "ngrok http 4173 --url=$url"

Write-Host ""
Write-Host "Started. Open: $url" -ForegroundColor Green
Write-Host "Close each window to stop its server."
