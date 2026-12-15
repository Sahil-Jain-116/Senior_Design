param([int]$Port = 8765)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$localPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $localPython) { $runtime = $localPython; $runtimeArgs = @() }
elseif (Test-Path -LiteralPath $bundledPython) { $runtime = $bundledPython; $runtimeArgs = @() }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $runtime = 'py'; $runtimeArgs = @('-3') }
else { $runtime = 'python'; $runtimeArgs = @() }
& $runtime @runtimeArgs -c 'import numpy' 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.10+ and run: python -m pip install -r requirements.txt' }
Write-Host "Open http://127.0.0.1:$Port in your browser. Close this window or press Ctrl+C to stop."
& $runtime @runtimeArgs server.py --port $Port
