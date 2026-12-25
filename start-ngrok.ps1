# Start the Flask backend, frontend preview server and ngrok together in this window.
# Servers already started by this script are stopped first, so run it again to restart.
# The ngrok address comes from FRONTEND_URL in backend/.env.
#
# Usage (from the repo root):
#   powershell -ExecutionPolicy Bypass -File .\start-ngrok.ps1             # backend: serve.py (waitress, for public use)
#   powershell -ExecutionPolicy Bypass -File .\start-ngrok.ps1 -Dev        # backend: app.py (auto reload, debug on)
#   powershell -ExecutionPolicy Bypass -File .\start-ngrok.ps1 -SkipBuild  # skip the frontend rebuild
#
# Press Ctrl+C or close the window to stop all three servers.

param(
    [switch]$SkipBuild,
    [switch]$Dev
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
$backendPort = 5000
$previewPort = 4173
$backendScript = if ($Dev) { 'app.py' } else { 'serve.py' }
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
if (-not $Dev) {
    & $python -c "import importlib.util, sys; sys.exit(importlib.util.find_spec('waitress') is None)"
    if ($LASTEXITCODE -ne 0) { throw "waitress is not installed. Run: & '$python' -m pip install -r backend/requirements.txt" }
}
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

# --- Stop servers that are already running ---
# Only processes that belong to this project are stopped. Anything else on the port is an error.
function Stop-OldServer($processId, $pattern, $label) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$processId"
    if (-not $process) { return }
    if ($process.CommandLine -notmatch $pattern) {
        throw "$label is used by another program: $($process.Name) (PID $processId). Close it first."
    }
    # Go up to the process that started it (python launcher, npm, or a window opened by the old version of this script)
    while ($true) {
        $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($process.ParentProcessId)"
        if (-not $parent -or $parent.CreationDate -gt $process.CreationDate) { break }
        if ($parent.CommandLine -notmatch "$pattern|WindowTitle = 'CUJR ") { break }
        $process = $parent
    }
    Write-Host "Stopping old $label (PID $($process.ProcessId))" -ForegroundColor Yellow
    Stop-Tree $process.ProcessId
}

function Stop-Tree($processId) {
    # List the whole tree before stopping anything. Children found after their parent is gone would be missed,
    # and a leftover child of app.py (auto reload) keeps the port in use.
    $all = Get-CimInstance Win32_Process
    $tree = @($all | Where-Object { $_.ProcessId -eq $processId })
    for ($i = 0; $i -lt $tree.Count; $i++) {
        $parent = $tree[$i]
        $tree += @($all | Where-Object { $_.ParentProcessId -eq $parent.ProcessId -and $_.CreationDate -ge $parent.CreationDate })
    }
    foreach ($process in $tree) { Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue }
}

function Get-PortOwner($port) {
    Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
}

$frontendPattern = [regex]::Escape($frontend) + '|vite\S* preview|run preview'
foreach ($id in Get-PortOwner $backendPort) { Stop-OldServer $id '\b(app|serve)\.py\b' "backend :$backendPort" }
foreach ($id in Get-PortOwner $previewPort) { Stop-OldServer $id $frontendPattern "frontend :$previewPort" }
foreach ($old in Get-CimInstance Win32_Process -Filter "Name='ngrok.exe'") {
    if ($old.CommandLine -match "http $previewPort\b") { Stop-OldServer $old.ProcessId "http $previewPort\b" 'ngrok' }
}
foreach ($try in 1..20) {
    if (-not (Get-PortOwner $backendPort) -and -not (Get-PortOwner $previewPort)) { break }
    if ($try -eq 20) { throw "Port $backendPort or $previewPort is still in use." }
    Start-Sleep -Milliseconds 500
}

# --- Start the three servers in this window ---
$servers = @()
function Start-Server($name, $dir, $file, $arguments) {
    $process = Start-Process $file -ArgumentList $arguments -WorkingDirectory $dir -NoNewWindow -PassThru
    [pscustomobject]@{ Name = $name; Process = $process }
}

try {
    $Host.UI.RawUI.WindowTitle = "CUJR servers ($backendScript)"
    $servers += Start-Server "backend ($backendScript)" $backend $python $backendScript
    $servers += Start-Server 'frontend' $frontend 'node' 'node_modules/vite/bin/vite.js preview'
    $servers += Start-Server 'ngrok' $root 'ngrok' "http $previewPort --url=$url --log=stdout --log-level=warn --log-format=term"

    foreach ($try in 1..40) {
        if ((Get-PortOwner $backendPort) -and (Get-PortOwner $previewPort)) { break }
        if ($servers | Where-Object { $_.Process.HasExited }) { break }
        Start-Sleep -Milliseconds 500
    }
    if (-not ($servers | Where-Object { $_.Process.HasExited })) {
        Write-Host ""
        Write-Host "Started with $backendScript. Open: $url" -ForegroundColor Green
        if ($Dev) { Write-Host "Debug mode is on and reachable from the internet. Use it for short tests only." -ForegroundColor Yellow }
        Write-Host "Press Ctrl+C or close this window to stop all servers."
    }

    # If one server stops, stop the others too
    while (-not ($stopped = $servers | Where-Object { $_.Process.HasExited })) { Start-Sleep -Seconds 1 }
    Write-Host "Stopped: $($stopped.Name -join ', '). Closing the other servers. See the messages above." -ForegroundColor Red
} finally {
    foreach ($server in $servers) { if (-not $server.Process.HasExited) { Stop-Tree $server.Process.Id } }
}
