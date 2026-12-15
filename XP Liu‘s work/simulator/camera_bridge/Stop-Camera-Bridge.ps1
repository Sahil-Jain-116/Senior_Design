$ErrorActionPreference = 'Stop'
$pidFile = Join-Path $PSScriptRoot 'bridge.pid'
if (-not (Test-Path -LiteralPath $pidFile)) { Write-Host 'No bridge started from this folder.'; exit 0 }
$expected = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'camera-bridge.exe'))
$bridgeProcesses = @(Get-Process -Name camera-bridge -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $expected })
if ($bridgeProcesses.Count) {
    $session = Invoke-RestMethod 'http://127.0.0.1:8767/api/session' -TimeoutSec 3
    Invoke-RestMethod 'http://127.0.0.1:8767/api/disconnect' -Method Post -ContentType 'application/json' -Headers @{'X-Camera-Token'=$session.token} -Body '{}' -TimeoutSec 25 | Out-Null
    # PyInstaller onefile starts a parent and child with the same executable path.
    $bridgeProcesses | Stop-Process
}
Remove-Item -LiteralPath $pidFile
Write-Host 'Camera bridge stopped.'
