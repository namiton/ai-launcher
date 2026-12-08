# Build "dist\AI Launcher.exe" (Windows). Creates .venv-build on first run.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$exe = Join-Path $PSScriptRoot 'dist\AI Launcher.exe'
$running = Get-Process -Name 'AI Launcher' -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -eq $exe }
if ($running) {
    throw "AI Launcher.exe が起動中のため上書きできません。ウィンドウを閉じてから実行してください（PID: $($running.Id -join ', ')）"
}

$venv = Join-Path $PSScriptRoot '.venv-build'
$python = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path $python)) {
    py -3 -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed' }
}
& $python -m pip install --disable-pip-version-check --quiet -r requirements-app.txt
if ($LASTEXITCODE -ne 0) { throw 'pip install failed' }

& $python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name 'AI Launcher' `
    --icon (Join-Path $PSScriptRoot 'assets\app.ico') `
    --add-data "$(Join-Path $PSScriptRoot 'static');static" `
    --add-data "$(Join-Path $PSScriptRoot 'VERSION');." `
    --specpath (Join-Path $PSScriptRoot 'build') `
    --workpath (Join-Path $PSScriptRoot 'build') `
    --distpath (Join-Path $PSScriptRoot 'dist') `
    desktop.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }

Write-Output "Built: $(Join-Path $PSScriptRoot 'dist\AI Launcher.exe')"
