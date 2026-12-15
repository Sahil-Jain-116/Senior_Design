$ErrorActionPreference = 'Stop'
$bridgeAddress = 'http://127.0.0.1:8767'
$bridgeRoot = $PSScriptRoot
try {
    $health = $null
    try { $health = Invoke-RestMethod "$bridgeAddress/api/health" -TimeoutSec 2 } catch {}
    if ($health -and $health.app -ne 'ece445-camera-bridge') {
        throw 'Port 8767 is occupied by another application.'
    }
    if (-not $health) {
        $bridgeProcess = Start-Process -FilePath (Join-Path $bridgeRoot 'camera-bridge.exe') -WorkingDirectory $bridgeRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $bridgeRoot 'bridge.log') -RedirectStandardError (Join-Path $bridgeRoot 'bridge-error.log')
        for ($attempt = 0; $attempt -lt 40; $attempt++) {
            Start-Sleep -Milliseconds 250
            try { $health = Invoke-RestMethod "$bridgeAddress/api/health" -TimeoutSec 1 } catch {}
            if ($health -and $health.app -eq 'ece445-camera-bridge') { break }
            if ($bridgeProcess.HasExited) { throw 'Camera bridge exited. Read bridge-error.log in this folder.' }
        }
        if (-not $health) { throw 'Camera bridge did not start. Read bridge-error.log in this folder.' }
        $bridgeProcess.Id | Set-Content -LiteralPath (Join-Path $bridgeRoot 'bridge.pid')
    }
    Start-Process 'https://ece445.xpsxp.org/camera/?mode=wifi'
    Write-Host 'Camera bridge is ready. Select Wi-Fi on the camera webpage.'
} catch {
    Write-Host $_ -ForegroundColor Red
    exit 1
}
